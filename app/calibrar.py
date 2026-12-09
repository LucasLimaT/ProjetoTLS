"""Mede verificações Argon2id com duas threads e até 128 MiB.
Uma sondagem estima duas contagens de iterações por memória. Cada finalista
é medido em pelo menos vinte verificações. A mediana mais próxima de 250 ms
pode ser gravada, junto com duas chaves aleatórias, no ambiente privado.
"""

import argparse
import os
import platform
import secrets
from pathlib import Path
from statistics import median
from time import perf_counter

from argon2 import PasswordHasher

ALVO_MS = 250
MEMORIAS_MIB = (32, 64, 96, 128)
THREADS = 2
SENHA_SINTETICA = "calibracao local com senha sintetica"


def medir(iteracoes: int, memoria_mib: int, rodadas: int) -> float:
    """Aquece a biblioteca e cronometra o mesmo verify usado no login."""
    argon = PasswordHasher(time_cost=iteracoes, memory_cost=memoria_mib * 1024, parallelism=THREADS)
    referencia = argon.hash(SENHA_SINTETICA)
    duracoes = []
    for _ in range(rodadas):
        inicio = perf_counter()
        argon.verify(referencia, SENHA_SINTETICA)
        duracoes.append((perf_counter() - inicio) * 1000)
    return median(duracoes)


def gravar(destino: Path, iteracoes: int, memoria_mib: int) -> None:
    """Cria um arquivo privado e preserva configurações e chaves já existentes."""
    modo = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descritor = os.open(destino, modo, 0o600)                     # A criação falha se o arquivo já existe.
    with os.fdopen(descritor, "w") as arquivo:
        arquivo.write(f"ARGON_T={iteracoes}\nARGON_M={memoria_mib * 1024}\nARGON_P={THREADS}\n")
        arquivo.write(f"SESSAO_CHAVE={secrets.token_hex(32)}\n")
        arquivo.write(f"COFRE_CHAVE={secrets.token_hex(32)}\n")


def executar() -> None:
    """Imprime a tabela de calibração e opcionalmente prepara o ambiente."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rodadas", type=int, default=20)
    parser.add_argument("--gravar", action="store_true", help="cria TLS_ESTADO/app.env")
    opcoes = parser.parse_args()
    if opcoes.rodadas < 20:
        parser.error("Escolha pelo menos 20 rodadas por combinação.")

    destino = None
    if opcoes.gravar:
        estado = Path(os.environ["TLS_ESTADO"]).resolve()
        raiz_projeto = Path(__file__).resolve().parents[1]
        if estado.is_relative_to(raiz_projeto):
            parser.error("TLS_ESTADO precisa ficar fora do repositório.")
        estado.mkdir(parents=True, exist_ok=True, mode=0o700)
        metadados = estado.stat()
        if metadados.st_uid != os.getuid() or metadados.st_mode & 0o777 != 0o700:
            parser.error("TLS_ESTADO deve pertencer ao operador e ter permissões 700.")
        destino = estado / "app.env"

    cpu = platform.processor() or platform.machine()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for linha in cpuinfo.read_text().splitlines():
            if linha.startswith("model name"):
                cpu = linha.partition(":")[2].strip()
                break
    print(f"# {cpu} | CPUs lógicas: {os.cpu_count()} | Python {platform.python_version()}", flush=True)
    print("t,m_MiB,p,rodadas,mediana_ms", flush=True)
    resultados = []
    for memoria in MEMORIAS_MIB:
        sondagem = medir(1, memoria, 3)
        estimativa = max(1, int(ALVO_MS / sondagem))
        for iteracoes in (estimativa, estimativa + 1):
            tempo = medir(iteracoes, memoria, opcoes.rodadas)
            resultados.append((iteracoes, memoria, tempo))
            print(f"{iteracoes},{memoria},{THREADS},{opcoes.rodadas},{tempo:.2f}", flush=True)

    iteracoes, memoria, tempo = min(resultados, key=lambda resultado: abs(resultado[2] - ALVO_MS))
    print(f"# Seleção: t={iteracoes}, m={memoria} MiB, p={THREADS}, mediana={tempo:.2f} ms")
    if destino is not None:
        try:
            gravar(destino, iteracoes, memoria)
        except FileExistsError:
            parser.error("app.env já existe. Preserve as chaves ao alterar a calibração.")
        print(f"# Parâmetros e chaves locais gravados em {destino}")


if __name__ == "__main__":
    executar()
