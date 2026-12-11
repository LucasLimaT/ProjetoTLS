"""Falha 5: ensaio de dicionário contra uma base sintética em três esquemas.
As quatro contas e o dicionário são gerados aqui; nada é lido de fora.
MD5 e SHA-256 sem sal percorrem o dicionário inteiro. O Argon2id testa só
o começo dele, e o tempo do dicionário completo é estimado pela taxa medida.
"""

import argparse
import hashlib
import secrets
from time import perf_counter

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

TAMANHO_DICIONARIO = 1_000_000


def palavra(indice: int) -> str:
    """Devolve a senha sintética que ocupa a posição dada no dicionário."""
    return f"senha-{indice:06d}"


CONTAS = {
    "ana": palavra(15),                                          # Fraca, no começo do dicionário.
    "bia": palavra(15),                                          # Igual à da ana.
    "caio": palavra(765_432),                                    # Fraca, no fim do dicionário.
    "duda": secrets.token_urlsafe(16),                           # Forte, fora do dicionário.
}


def resumir(tentativas: int, segundos: float, achadas: dict) -> float:
    """Imprime as contas descobertas e devolve a taxa de tentativas."""
    taxa = tentativas / segundos
    print(f"  {tentativas} tentativas em {segundos:.2f} s = {taxa:,.1f} tentativas/s")
    print(f"  descobertas: {achadas or 'nenhuma'}\n")
    return taxa


def atacar_sem_sal(nome: str, resumo) -> float:
    """Calcula cada palavra uma vez e a compara com todas as contas."""
    base = {usuario: resumo(senha.encode()).hexdigest() for usuario, senha in CONTAS.items()}
    print(f"[{nome} sem sal]")
    for usuario, valor in base.items():
        print(f"  {usuario}: {valor[:20]}...")
    alvos: dict[str, list[str]] = {}
    for usuario, valor in base.items():
        alvos.setdefault(valor, []).append(usuario)

    achadas = {}
    inicio = perf_counter()
    for indice in range(TAMANHO_DICIONARIO):
        tentativa = palavra(indice)
        for usuario in alvos.get(resumo(tentativa.encode()).hexdigest(), ()):
            achadas[usuario] = tentativa
    return resumir(TAMANHO_DICIONARIO, perf_counter() - inicio, achadas)


def atacar_argon2id(iteracoes: int, memoria_mib: int, limite: int) -> float:
    """Repete cada palavra para cada conta, pois cada hash tem o próprio sal."""
    argon = PasswordHasher(time_cost=iteracoes, memory_cost=memoria_mib * 1024, parallelism=2)
    base = {usuario: argon.hash(senha) for usuario, senha in CONTAS.items()}
    print(f"[Argon2id t={iteracoes}, m={memoria_mib} MiB, p=2] só as {limite} primeiras palavras")
    for usuario, valor in base.items():
        print(f"  {usuario}: ...{valor.split('$', 4)[4][:30]}...")

    achadas, tentativas = {}, 0
    inicio = perf_counter()
    for usuario, valor in base.items():
        for indice in range(limite):
            tentativas += 1
            try:
                argon.verify(valor, palavra(indice))
            except VerifyMismatchError:
                continue
            achadas[usuario] = palavra(indice)
            break
    return resumir(tentativas, perf_counter() - inicio, achadas)


def executar() -> None:
    """Roda os três ensaios e compara o custo do dicionário completo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iteracoes", type=int, default=7)
    parser.add_argument("--memoria", type=int, default=96, metavar="MiB")
    parser.add_argument("--limite", type=int, default=20, help="palavras testadas por conta no Argon2id")
    opcoes = parser.parse_args()

    md5 = atacar_sem_sal("MD5", lambda dados: hashlib.md5(dados, usedforsecurity=False))
    sha = atacar_sem_sal("SHA-256", hashlib.sha256)
    argon = atacar_argon2id(opcoes.iteracoes, opcoes.memoria, opcoes.limite)

    print(f"Dicionário completo ({TAMANHO_DICIONARIO:,} palavras, {len(CONTAS)} contas):")
    print(f"  MD5       {TAMANHO_DICIONARIO / md5:.2f} s (uma passada serve para todas as contas)")
    print(f"  SHA-256   {TAMANHO_DICIONARIO / sha:.2f} s (uma passada serve para todas as contas)")
    dias = TAMANHO_DICIONARIO * len(CONTAS) / argon / 86400
    print(f"  Argon2id  {dias:.1f} dias no pior caso (estimado: uma passada por conta)")
    print(f"MD5 foi {md5 / argon:,.0f}x e SHA-256 {sha / argon:,.0f}x mais rápido de atacar que Argon2id.")


if __name__ == "__main__":
    executar()
