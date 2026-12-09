"""Compara o custo de verificar uma senha sintética conhecida.
As medições usam MD5, SHA-256 e Argon2id numa entrada fixa deste arquivo.
Nenhum hash ou senha é carregado de fora. O resultado exibe a mediana
por verificação e a taxa equivalente de verificações por segundo.
"""

import argparse
import hashlib
import hmac
from statistics import median
from timeit import repeat

from argon2 import PasswordHasher

SENHA = "entrada sintetica fixa de calibracao"


def medir(nome: str, verificar, operacoes: int, lotes: int) -> None:
    """Exibe o tempo mediano por operação entre lotes de mesmo tamanho."""
    if not verificar():
        raise RuntimeError(f"A verificação da entrada fixa falhou em {nome}.")
    segundos = median(repeat(verificar, number=operacoes, repeat=lotes)) / operacoes
    print(f"{nome},{operacoes},{lotes},{segundos * 1000:.6f},{1 / segundos:.2f}")


def executar() -> None:
    """Roda as medições com a configuração Argon2id calibrada da dupla."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iteracoes", type=int, required=True)
    parser.add_argument("--memoria", type=int, choices=range(32, 129), metavar="MiB", required=True)
    opcoes = parser.parse_args()
    if opcoes.iteracoes < 1:
        parser.error("O número de iterações precisa ser positivo.")

    entrada = SENHA.encode()
    md5_conhecido = hashlib.md5(entrada, usedforsecurity=False).digest()
    sha256_conhecido = hashlib.sha256(entrada).digest()
    argon = PasswordHasher(time_cost=opcoes.iteracoes, memory_cost=opcoes.memoria * 1024, parallelism=2)
    argon_conhecido = argon.hash(SENHA)

    print("algoritmo,operacoes_por_lote,lotes,mediana_ms,verificacoes_por_segundo", flush=True)
    medir("MD5", lambda: hmac.compare_digest(hashlib.md5(entrada, usedforsecurity=False).digest(), md5_conhecido),
          operacoes=100_000, lotes=5)
    medir("SHA-256", lambda: hmac.compare_digest(hashlib.sha256(entrada).digest(), sha256_conhecido),
          operacoes=100_000, lotes=5)
    medir("Argon2id", lambda: argon.verify(argon_conhecido, SENHA), operacoes=1, lotes=20)


if __name__ == "__main__":
    executar()
