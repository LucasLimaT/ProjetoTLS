"""Protege sessões e arquivos do cofre com as primitivas HMAC e AES-GCM.
O token autentica o JSON de usuário e expiração. Cada arquivo ganha uma DEK
independente e ambos os cifrados ficam vinculados ao dono e ao identificador.
"""

import base64
import hmac
import json
import re
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

TAMANHO_NONCE = 12
TAMANHO_TAG = 16


def criar_token(usuario: str, expira: int, chave: bytes) -> str:
    """Codifica o JSON para o cookie e autentica essa representação com SHA-256."""
    corpo = json.dumps({"sub": usuario, "exp": expira}, separators=(",", ":")).encode()
    corpo_codificado = base64.urlsafe_b64encode(corpo).rstrip(b"=")
    assinatura = hmac.digest(chave, corpo_codificado, "sha256")
    return f"{corpo_codificado.decode()}.{assinatura.hex()}"


def validar_token(token: str, agora: int, chave: bytes) -> str | None:
    """Devolve o usuário se a assinatura e a expiração forem válidas."""
    partes = re.fullmatch(r"([A-Za-z0-9_-]{1,192})\.([0-9a-f]{64})", token)
    if partes is None:
        return None

    corpo_codificado, assinatura_hex = partes.groups()
    assinatura_esperada = hmac.digest(chave, corpo_codificado.encode(), "sha256")
    if not hmac.compare_digest(assinatura_esperada, bytes.fromhex(assinatura_hex)):
        return None                                             # O JSON só é lido após validar o HMAC.

    preenchimento = "=" * (-len(corpo_codificado) % 4)             # Repõe o padding do Base64.
    try:
        corpo = base64.urlsafe_b64decode(corpo_codificado + preenchimento)
        dados = json.loads(corpo)
    except ValueError:
        return None

    if not isinstance(dados, dict):
        return None
    usuario = dados.get("sub")
    expiracao = dados.get("exp")
    if type(expiracao) is not int or expiracao <= agora or not isinstance(usuario, str):
        return None
    return usuario


def cifrar(chave: bytes, dados: bytes, contexto: bytes) -> bytes:
    """Gera um nonce de 96 bits e guarda nonce, cifrado e tag em um único BLOB."""
    nonce = secrets.token_bytes(TAMANHO_NONCE)
    cifrado_com_tag = AESGCM(chave).encrypt(nonce, dados, contexto)
    return nonce + cifrado_com_tag


def decifrar(chave: bytes, pacote: bytes, contexto: bytes) -> bytes:
    """Valida o pacote e entrega os bytes apenas se o AES-GCM autenticar a tag."""
    if len(pacote) < TAMANHO_NONCE + TAMANHO_TAG:
        raise ValueError("Pacote cifrado truncado.")
    nonce = pacote[:TAMANHO_NONCE]
    cifrado_com_tag = pacote[TAMANHO_NONCE:]
    return AESGCM(chave).decrypt(nonce, cifrado_com_tag, contexto)


def proteger_arquivo(
    dados: bytes, usuario: str, identificador: str, chave_mestra: bytes
) -> tuple[bytes, bytes]:
    """Devolve o conteúdo cifrado e a DEK cifrada para persistência conjunta."""
    contexto = f"{usuario}/{identificador}".encode()
    dek = AESGCM.generate_key(bit_length=256)                      # Uma chave aleatória por upload.
    conteudo_cifrado = cifrar(dek, dados, b"arquivo:" + contexto)
    dek_cifrada = cifrar(chave_mestra, dek, b"dek:" + contexto)     # A chave fica protegida no banco.
    return conteudo_cifrado, dek_cifrada


def recuperar_arquivo(
    conteudo: bytes, dek_cifrada: bytes, usuario: str, identificador: str, chave_mestra: bytes
) -> bytes:
    """Abre o envelope e autentica o conteúdo para o mesmo dono e identificador."""
    contexto = f"{usuario}/{identificador}".encode()
    dek = decifrar(chave_mestra, dek_cifrada, b"dek:" + contexto)
    return decifrar(dek, conteudo, b"arquivo:" + contexto)
