"""Exercita as rotas HTTPS simuladas com o FastAPI, SQLite e as bibliotecas reais.
Cada caso inicia um banco descartável. Os testes conferem hash, sessão,
isolamento entre usuários e integridade após uma alteração local no banco.
"""

from contextlib import closing
import secrets
import sqlite3
from http.cookies import SimpleCookie
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


BASE = "https://cofre.juridico-lima.lab"
SENHA = "senha de teste sintetica"


class CofreTest(TestCase):
    """Prepara um cliente HTTPS e um diretório privado independentes por teste."""

    def setUp(self):
        diretorio = self.enterContext(TemporaryDirectory())
        self.banco = Path(diretorio) / "cofre.sqlite3"
        self.enterContext(patch.dict("os.environ", {
            "COFRE_DB": str(self.banco),
            "SESSAO_CHAVE": secrets.token_hex(32),
            "COFRE_CHAVE": secrets.token_hex(32),
            "ARGON_T": "1", "ARGON_M": "32768", "ARGON_P": "2",
        }))
        self.cliente = self.enterContext(TestClient(app, base_url=BASE))

    def conta(self, usuario):
        """Cadastra e autentica uma conta sintética pelas rotas públicas."""
        dados = {"usuario": usuario, "senha": SENHA}
        self.assertEqual(self.cliente.post("/cadastro", json=dados).status_code, 201)
        resposta = self.cliente.post("/login", json=dados)
        self.assertEqual(resposta.status_code, 200)
        return resposta

    def enviar(self, dados):
        """Envia os bytes pela rota de upload e retorna a URL do objeto."""
        resposta = self.cliente.post(
            "/arquivos", content=dados, headers={"Content-Type": "application/octet-stream"}
        )
        self.assertEqual(resposta.status_code, 201)
        return "/arquivos/" + resposta.json()["id"]

    def test_mesma_senha_produz_hashes_argon2id_distintos(self):
        for usuario in ("ana", "bia"):
            dados = {"usuario": usuario, "senha": SENHA}
            self.assertEqual(self.cliente.post("/cadastro", json=dados).status_code, 201)
        with closing(sqlite3.connect(self.banco)) as banco, banco:
            hashes = [linha[0] for linha in banco.execute("SELECT senha_hash FROM usuarios")]
        self.assertEqual(len(hashes), 2)
        self.assertEqual(len(set(hashes)), 2)
        for valor in hashes:
            self.assertTrue(valor.startswith("$argon2id$"))
            self.assertIn("m=32768,t=1,p=2", valor)

    def test_cookie_tem_atributos_de_protecao(self):
        resposta = self.conta("ana")
        cookie = SimpleCookie(resposta.headers["set-cookie"])["__Host-sessao"]
        self.assertTrue(cookie["secure"])
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "strict")
        self.assertEqual(cookie["path"], "/")
        self.assertEqual(cookie["max-age"], "900")
        self.assertTrue(cookie["expires"])
        self.assertEqual(self.cliente.get("/sessao").json(), {"usuario": "ana"})

    def test_cookie_secure_nao_e_enviado_por_http(self):
        self.conta("ana")
        self.assertEqual(self.cliente.get("/sessao").status_code, 200)
        resposta = self.cliente.get("http://cofre.juridico-lima.lab/sessao")
        self.assertEqual(resposta.status_code, 401)
        self.assertNotIn("cookie", resposta.request.headers)  # O cliente retém o cookie Secure.

    def test_sessao_rejeita_assinatura_alterada(self):
        self.conta("ana")
        token = self.cliente.cookies["__Host-sessao"]
        corpo, assinatura = token.split(".")
        primeiro = "a" if assinatura[0] != "a" else "b"
        self.cliente.cookies.clear()
        resposta = self.cliente.get(
            "/sessao", headers={"Cookie": f"__Host-sessao={corpo}.{primeiro}{assinatura[1:]}"}
        )
        self.assertEqual(resposta.status_code, 401)

    def test_sessao_rejeita_token_vencido(self):
        with patch("app.main.time", return_value=1_800_000_000):
            self.conta("ana")
        with patch("app.main.time", return_value=1_800_000_901):
            self.assertEqual(self.cliente.get("/sessao").status_code, 401)

    def test_validacao_nao_devolve_senha(self):
        resposta = self.cliente.post("/cadastro", json={"usuario": "!", "senha": SENHA})
        self.assertEqual(resposta.status_code, 422)
        self.assertNotIn(SENHA, resposta.text)

    def test_outro_usuario_nao_acessa_arquivo(self):
        self.conta("ana")
        url = self.enviar(b"arquivo privado")
        self.assertEqual(self.cliente.get(url).content, b"arquivo privado")
        self.conta("bia")
        self.assertEqual(self.cliente.get(url).status_code, 404)

    def test_arquivo_cifrado_rejeita_adulteracao(self):
        self.conta("ana")
        dados = b"conteudo sintetico reservado"
        url = self.enviar(dados)
        self.enviar(dados)
        self.assertEqual(self.cliente.get(url).content, dados)
        with closing(sqlite3.connect(self.banco)) as banco, banco:
            linhas = banco.execute("SELECT id, conteudo, dek FROM arquivos").fetchall()
            self.assertEqual(len(linhas), 2)
            nonces = set()
            for _, conteudo, dek in linhas:
                nonces.update((conteudo[:12], dek[:12]))
                self.assertNotIn(dados, conteudo)
                self.assertEqual(len(dek), 12 + 32 + 16)     # Nonce, DEK de 256 bits e tag.
            self.assertEqual(len(nonces), 4)                    # Duas operações por upload.
            for id_arquivo, conteudo, _ in linhas:
                if url.endswith(id_arquivo):
                    alterado = conteudo[:-1] + bytes([conteudo[-1] ^ 1])
                    banco.execute("UPDATE arquivos SET conteudo = ? WHERE id = ?", (alterado, id_arquivo))
        resposta = self.cliente.get(url)
        self.assertEqual(resposta.status_code, 409)
        self.assertNotIn(dados, resposta.content)
