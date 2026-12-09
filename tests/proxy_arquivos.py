"""Confere transferências grandes pelo Nginx e pelo FastAPI da Ficha 02.
Cria uma conta sintética, envia e baixa bytes por HTTPS e busca nos logs
da sua pilha Compose sinais de gravação temporária durante os pedidos.
O teste usa uma marca única por execução para isolar seus próprios logs.
"""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from secrets import token_hex
from subprocess import run
from tempfile import TemporaryDirectory

DOMINIO = "cofre.juridico-lima.lab"
COMPOSE = Path(__file__).resolve().parents[1] / "compose.yaml"


def executar() -> None:
    """Testa upload com tamanho fixo e com transferência em blocos."""
    raiz = Path(os.environ["TLS_ESTADO"]) / "pki" / "raiz.pem"
    agora = datetime.now(UTC).isoformat(timespec="seconds")
    marca = "verificacao-" + token_hex(8)
    corpo = (marca.encode() + b"\n").ljust(768 * 1024, b"x")       # Maior que o buffer padrão do proxy.
    base = f"https://{DOMINIO}:8443"
    web = [
        "curl", "--http1.1", "--noproxy", "*", "--silent", "--show-error", "--fail",
        "--max-time", "25", "--cacert", str(raiz), "--resolve", f"{DOMINIO}:8443:127.0.0.1",
    ]

    with TemporaryDirectory(prefix="cofre-proxy-") as diretorio:
        cookie = str(Path(diretorio) / "sessao.cookies")
        credenciais = json.dumps({"usuario": marca, "senha": token_hex(16)}).encode()
        run([*web, "--json", "@-", "--output", "/dev/null", f"{base}/cadastro"], input=credenciais, check=True)
        run([*web, "--json", "@-", "--cookie-jar", cookie, "--output", "/dev/null", f"{base}/login"],
            input=credenciais, check=True)

        for rotulo, extras in (("tamanho-fixo", []), ("em-blocos", ["-H", "Transfer-Encoding: chunked"])):
            envio = run(
                [*web, "--cookie", cookie, "-H", "Content-Type: application/octet-stream",
                 *extras, "--data-binary", "@-", f"{base}/arquivos?verificacao={marca}-{rotulo}"],
                input=corpo, capture_output=True, check=True,
            )
            arquivo = json.loads(envio.stdout)["id"]
            resposta = run(
                [*web, "--cookie", cookie, "--limit-rate", "192k",
                 f"{base}/arquivos/{arquivo}?verificacao={marca}-{rotulo}"],
                capture_output=True, check=True,
            )
            if resposta.stdout != corpo:
                raise SystemExit(f"O download {rotulo} divergiu do upload.")
            print(f"{rotulo}: upload e download idênticos ({len(corpo)} bytes).", flush=True)

    registros = run(
        ["docker", "compose", "-f", str(COMPOSE), "logs", "--no-color", "--since", agora, "nginx"],
        capture_output=True, check=True, text=True,
    )
    transferencias = [
        linha for linha in (registros.stdout + registros.stderr).splitlines() if marca in linha
    ]
    if len(transferencias) < 4:
        raise SystemExit("Acesso aos quatro pedidos de arquivo não encontrado nos logs.")
    gravacoes = [linha for linha in transferencias if "buffered to a temporary file" in linha]
    if gravacoes:
        raise SystemExit(f"Nginx gravou conteúdo em arquivos temporários ({len(gravacoes)} avisos).")
    print("Os quatro pedidos foram registrados sem aviso de gravação temporária.", flush=True)


if __name__ == "__main__":
    executar()
