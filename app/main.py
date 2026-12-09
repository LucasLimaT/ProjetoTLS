"""Expõe a página de estudo e as rotas do cofre com FastAPI.
Na inicialização carrega chaves independentes e o Argon2id calibrado.
As rotas autenticam o usuário, protegem a sessão e acessam o SQLite via
repositório. O Nginx oferece HTTPS e a área administrativa com mTLS.
"""

import os
import re
import secrets
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from time import time
from typing import Annotated
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.exceptions import InvalidTag
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, SecretStr
from starlette.concurrency import run_in_threadpool

from app.repositorio import Repositorio
from app.seguranca import criar_token, proteger_arquivo, recuperar_arquivo, validar_token

COOKIE = "__Host-sessao"
TEMPO_SESSAO = 900
MAXIMO_ARQUIVO = 1024 * 1024
TIPO_ARQUIVO = "application/octet-stream"
PAGINA = Path(__file__).with_name("web")


class Credenciais(BaseModel):
    """Limita nomes e senhas antes do acesso ao banco ou de cálculos Argon2id."""

    usuario: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    senha: SecretStr = Field(min_length=12, max_length=128)


@dataclass(frozen=True)
class Estado:
    """Reúne as dependências privadas carregadas na inicialização."""

    repositorio: Repositorio
    argon: PasswordHasher
    hash_auxiliar: str
    chave_sessao: bytes
    chave_mestra: bytes


def chave_do_ambiente(nome: str) -> bytes:
    """Lê uma chave de 256 bits em hexadecimal sem expô-la nos erros."""
    valor = os.environ[nome]
    if not re.fullmatch(r"[0-9a-fA-F]{64}", valor):
        raise RuntimeError(f"Defina {nome} com 64 dígitos hexadecimais.")
    return bytes.fromhex(valor)


@asynccontextmanager
async def iniciar(aplicacao: FastAPI):
    """Valida a configuração antes de aceitar requisições."""
    chave_sessao = chave_do_ambiente("SESSAO_CHAVE")
    chave_mestra = chave_do_ambiente("COFRE_CHAVE")
    if chave_sessao == chave_mestra:
        raise RuntimeError("Use chaves independentes para sessão e armazenamento.")

    iteracoes = int(os.environ["ARGON_T"])
    memoria = int(os.environ["ARGON_M"])
    threads = int(os.environ["ARGON_P"])
    if iteracoes < 1 or not 32768 <= memoria <= 131072 or threads != 2:
        raise RuntimeError("Os parâmetros Argon2id estão fora dos limites da Ficha 02.")

    argon = PasswordHasher(time_cost=iteracoes, memory_cost=memoria, parallelism=threads)
    aplicacao.state.cofre = Estado(
        repositorio=Repositorio(Path(os.environ["COFRE_DB"])),
        argon=argon,
        hash_auxiliar=argon.hash(secrets.token_hex(32)),           # Ajuda a uniformizar o custo do login.
        chave_sessao=chave_sessao,
        chave_mestra=chave_mestra,
    )
    yield


app = FastAPI(lifespan=iniciar, docs_url=None, redoc_url=None, openapi_url=None)


def estado(pedido: Request) -> Estado:
    """Obtém as dependências da aplicação dentro da requisição."""
    return pedido.app.state.cofre


Configuracao = Annotated[Estado, Depends(estado)]


def exigir_sessao(pedido: Request, cofre: Configuracao) -> str:
    """Autentica o cookie e devolve o dono usado em toda consulta de arquivos."""
    usuario = validar_token(pedido.cookies.get(COOKIE, ""), int(time()), cofre.chave_sessao)
    if usuario is None:
        raise HTTPException(401, "Sessão inválida ou expirada.")
    return usuario


Usuario = Annotated[str, Depends(exigir_sessao)]


def exigir_json(pedido: Request) -> None:
    """Restringe alterações JSON à mídia que exige preflight entre origens."""
    tipo = pedido.headers.get("content-type", "").partition(";")[0].strip().lower()
    if tipo != "application/json":
        raise HTTPException(415, "Use application/json.")


@app.exception_handler(RequestValidationError)
async def dados_invalidos(_pedido: Request, _erro: RequestValidationError):
    """Mantém a senha e os demais dados enviados fora da resposta de erro."""
    return JSONResponse({"detail": "Confira os dados informados."}, status_code=422)


@app.get("/")
def inicio():
    """Serve a página HTML do laboratório."""
    return FileResponse(PAGINA / "index.html")


@app.get("/interface.js")
def interface():
    """Entrega o JavaScript local usado pelos formulários."""
    return FileResponse(PAGINA / "interface.js", media_type="text/javascript")


@app.post("/cadastro", status_code=201, dependencies=[Depends(exigir_json)])
def cadastrar(dados: Credenciais, cofre: Configuracao):
    """Cadastra usando o salt aleatório gerado pela biblioteca Argon2."""
    senha_hash = cofre.argon.hash(dados.senha.get_secret_value())
    if not cofre.repositorio.criar_usuario(dados.usuario, senha_hash):
        raise HTTPException(409, "Usuário já cadastrado.")
    return {"usuario": dados.usuario}


@app.post("/login", dependencies=[Depends(exigir_json)])
def entrar(dados: Credenciais, resposta: Response, cofre: Configuracao):
    """Verifica o hash e emite um cookie por quinze minutos."""
    senha_hash = cofre.repositorio.buscar_hash(dados.usuario)
    hash_para_verificar = senha_hash or cofre.hash_auxiliar       # Mantém o custo para conta inexistente.
    senha = dados.senha.get_secret_value()
    try:
        cofre.argon.verify(hash_para_verificar, senha)
    except VerificationError:
        raise HTTPException(401, "Credenciais inválidas.") from None
    if senha_hash is None:
        raise HTTPException(401, "Credenciais inválidas.")

    expira = int(time()) + TEMPO_SESSAO
    token = criar_token(dados.usuario, expira, cofre.chave_sessao)
    resposta.set_cookie(
        COOKIE,
        token,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
        max_age=TEMPO_SESSAO,
        expires=datetime.fromtimestamp(expira, UTC),
    )
    return {"usuario": dados.usuario}


@app.get("/sessao")
def sessao(usuario: Usuario):
    """Confirma a identidade da sessão para a interface de estudo."""
    return {"usuario": usuario}


@app.post("/arquivos", status_code=201)
async def enviar(pedido: Request, usuario: Usuario, cofre: Configuracao):
    """Recebe até 1 MiB, cifra os bytes e grava o envelope em uma transação."""
    if pedido.headers.get("content-type", "").lower() != TIPO_ARQUIVO:
        raise HTTPException(415, "Use application/octet-stream.")

    dados = bytearray()
    async for bloco in pedido.stream():
        if len(dados) + len(bloco) > MAXIMO_ARQUIVO:
            raise HTTPException(413, "O arquivo pode ter até 1 MiB.")
        dados.extend(bloco)
    if not dados:
        raise HTTPException(422, "Selecione um arquivo com conteúdo.")

    id_arquivo = uuid4().hex
    conteudo_cifrado, dek_cifrada = proteger_arquivo(bytes(dados), usuario, id_arquivo, cofre.chave_mestra)
    await run_in_threadpool(
        cofre.repositorio.guardar_arquivo, id_arquivo, usuario, conteudo_cifrado, dek_cifrada,
    )
    return {"id": id_arquivo}


@app.get("/arquivos/{id_arquivo}")
def baixar(id_arquivo: UUID, usuario: Usuario, cofre: Configuracao):
    """Valida a propriedade e autentica as tags antes de iniciar a resposta."""
    pacote = cofre.repositorio.buscar_arquivo(id_arquivo.hex, usuario)
    if pacote is None:
        raise HTTPException(404, "Arquivo indisponível.")
    conteudo_cifrado, dek_cifrada = pacote
    try:
        dados = recuperar_arquivo(conteudo_cifrado, dek_cifrada, usuario, id_arquivo.hex, cofre.chave_mestra)
    except (InvalidTag, ValueError):
        raise HTTPException(409, "O arquivo falhou na verificação de integridade.") from None
    return Response(
        dados, media_type=TIPO_ARQUIVO,
        headers={"Content-Disposition": f'attachment; filename="{id_arquivo.hex}.bin"'},
    )
