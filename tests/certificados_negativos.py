"""Testa a rejeição de validade e de nome por conexões HTTPS reais.
Cria uma CA temporária e três serviços inertes no loopback. curl e
OpenSSL usam a mesma raiz explícita para o controle válido e os dois
casos negativos. A opção --navegador mantém o cenário para inspeção.
"""

import argparse
import ssl
import subprocess
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

DOMINIO = "cofre.juridico-lima.lab"


def nome_certificado(comum: str) -> x509.Name:
    """Representa o nome comum usado no titular e no emissor."""
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, comum)])


def base_certificado(chave, nome, emissor, inicio, fim) -> x509.CertificateBuilder:
    """Preenche os campos comuns da raiz de teste e dos certificados HTTPS."""
    return (
        x509.CertificateBuilder()
        .subject_name(nome)
        .issuer_name(emissor)
        .public_key(chave.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(inicio)
        .not_valid_after(fim)
    )


class RespostaControle(BaseHTTPRequestHandler):
    """Entrega conteúdo público fixo apenas se o handshake terminar."""

    def handle(self):
        """Aceita que clientes encerrem o socket ao rejeitar um certificado."""
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            return                                               # O cliente já encerrou a conexão.

    def do_GET(self):  # noqa: N802
        corpo = b"Controle HTTPS de certificados\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))       # Delimita a resposta de controle.
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, _formato, *_argumentos):
        """Evita misturar registros HTTP ao resultado da validação TLS."""


def iniciar_servidor(
    recursos: ExitStack, diretorio: Path, rotulo: str, chave, certificado: x509.Certificate,
) -> int:
    """Abre uma porta livre no loopback e registra o encerramento no ExitStack."""
    arquivo_certificado = diretorio / f"{rotulo}.pem"
    arquivo_chave = diretorio / f"{rotulo}.key"
    arquivo_certificado.write_bytes(certificado.public_bytes(serialization.Encoding.PEM))
    arquivo_chave.touch(mode=0o600)
    arquivo_chave.write_bytes(chave.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ))

    servidor = recursos.enter_context(HTTPServer(("127.0.0.1", 0), RespostaControle))
    contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    contexto.minimum_version = ssl.TLSVersion.TLSv1_3
    contexto.load_cert_chain(arquivo_certificado, arquivo_chave)
    servidor.socket = contexto.wrap_socket(servidor.socket, server_side=True)
    thread = Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    recursos.callback(thread.join)
    recursos.callback(servidor.shutdown)
    return servidor.server_port


def sondar(raiz: Path, porta: int, rotulo: str) -> None:
    """Confere os códigos e as causas de falha observadas por cada cliente."""
    curl = subprocess.run(
        ["curl", "--silent", "--show-error", "--fail", "--noproxy", "*",
         "--cacert", str(raiz), "--resolve", f"{DOMINIO}:{porta}:127.0.0.1",
         f"https://{DOMINIO}:{porta}/"],
        capture_output=True, text=True, timeout=8,
    )
    openssl = subprocess.run(
        ["openssl", "s_client", "-brief", "-tls1_3", "-connect", f"127.0.0.1:{porta}",
         "-servername", DOMINIO, "-verify_hostname", DOMINIO, "-verify_return_error",
         "-CAfile", str(raiz)],
        capture_output=True, text=True, input="", timeout=8,
    )

    if rotulo == "valido":
        if curl.returncode != 0 or openssl.returncode != 0 or "Verification: OK" not in openssl.stderr:
            raise RuntimeError(f"Controle válido falhou. curl: {curl.stderr} OpenSSL: {openssl.stderr}")
        print("Válido | curl aceitou | OpenSSL Verification: OK", flush=True)
        return

    causa_curl, causa_openssl = {
        "expirado": ("expired", "certificate has expired"),
        "san": ("subject name", "hostname mismatch"),
    }[rotulo]
    if curl.returncode != 60 or openssl.returncode == 0:
        raise RuntimeError(f"Rejeição não confirmada. curl: {curl.stderr} OpenSSL: {openssl.stderr}")
    if causa_curl not in curl.stderr.lower() or causa_openssl not in openssl.stderr.lower():
        raise RuntimeError(f"Motivo inesperado. curl: {curl.stderr} OpenSSL: {openssl.stderr}")
    erro_curl = curl.stderr.splitlines()[0]
    erro_openssl = next(linha for linha in openssl.stderr.splitlines() if causa_openssl in linha.lower())
    print(f"{rotulo} | {erro_curl} | {erro_openssl}", flush=True)


def executar() -> None:
    """Gera a PKI descartável, testa os casos e remove os arquivos ao sair."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--navegador", action="store_true", help="aguarda a conferência no navegador")
    opcoes = parser.parse_args()

    agora = datetime.now(UTC)
    chave_raiz = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    titular = nome_certificado("Raiz descartável para testes de rejeição")
    raiz = (
        base_certificado(chave_raiz, titular, titular, agora - timedelta(days=3), agora + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(chave_raiz.public_key()), critical=False)
        .sign(chave_raiz, hashes.SHA256())
    )
    cenarios = (
        ("valido", DOMINIO, agora + timedelta(hours=1)),
        ("expirado", DOMINIO, agora - timedelta(days=1)),
        ("san", "fora-da-ficha.juridico-lima.lab", agora + timedelta(hours=1)),
    )
    with ExitStack() as recursos:
        diretorio = Path(recursos.enter_context(TemporaryDirectory(prefix="cofre-certificados-")))
        caminho_raiz = diretorio / "raiz.pem"
        caminho_raiz.write_bytes(raiz.public_bytes(serialization.Encoding.PEM))
        for rotulo, san, fim in cenarios:
            chave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            certificado = (
                base_certificado(chave, nome_certificado(san), titular, agora - timedelta(days=2), fim)
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(x509.KeyUsage(True, False, False, False, False, False, False, False, False), critical=True)
                .add_extension(x509.SubjectAlternativeName([x509.DNSName(san)]), critical=False)
                .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(chave_raiz.public_key()), critical=False)
                .sign(chave_raiz, hashes.SHA256())
            )
            porta = iniciar_servidor(recursos, diretorio, rotulo, chave, certificado)
            if opcoes.navegador:
                print(f"{rotulo}: https://{DOMINIO}:{porta}/", flush=True)
            sondar(caminho_raiz, porta, rotulo)

        if opcoes.navegador:
            print(f"Raiz descartável: {caminho_raiz}", flush=True)
            input("Pressione Enter após terminar a conferência no navegador. ")


if __name__ == "__main__":
    executar()
