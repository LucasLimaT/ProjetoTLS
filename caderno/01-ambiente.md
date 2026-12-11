# Etapa 1 · Ambiente e ficha

A preparação começou pela conferência dos parâmetros da Ficha 02.
O código ficou no Git. As chaves, os certificados privados e a
configuração ficaram no diretório de estado local.

**Hipótese.** Manter o estado privado fora do repositório deve evitar
que o Git inclua as chaves e as senhas do laboratório.

```mermaid
flowchart LR
    PDF["Ficha 02 do PDF"] --> G["Git · ca, servidor, app, caderno"]
    G --> E["OpenSSL, uv e Docker"]
    E --> L["Estado privado externo ao Git"]
```

Os comandos foram executados na raiz do repositório após a conferência
da ficha. [Parâmetros da Ficha 02](../README.md)

```bash
openssl version
uv --version
docker compose version
git status --short
git check-ignore exemplo.key exemplo.p12 .env
```

## Registro de execução

### gitvinidev

| Campo | Registro |
| --- | --- |
| Etapa | 1 · Ambiente e ficha |
| Data, hora e fuso | 10/12/2026 15:06 (UTC-04) |
| Autor e máquina | gitvinidev · Linux 7.0.0-44, Intel Core 5 120U, 12 CPUs lógicas, 15 GiB RAM |
| Hipótese antes do teste | O `.gitignore` deve ignorar chaves, PKCS#12 e `.env`, e nenhum arquivo sensível deve estar versionado. |
| Comandos executados | `date` · `ls` · `head -20 README.md` · `openssl version` · `docker compose version` · `lscpu \| grep "Nome do modelo"` · `git status --short` · `git check-ignore -v exemplo.key exemplo.p12 .env` · `git ls-files \| grep -Ei '\.(key\|pem\|p12\|pfx\|crt\|crl\|csr\|env\|sqlite3)$'` |
| Saída sanitizada | OpenSSL 3.0.13 · Docker Compose v5.8.0 · Core 5 120U · README com a Ficha 02 (domínio cofre.juridico-lima.lab) · `git status`: só `M caderno/01-ambiente.md` (edição deste registro) · `.gitignore:238:*.key exemplo.key`, `.gitignore:240:*.p12 exemplo.p12`, `.gitignore:234:*.env .env` · busca em `git ls-files`: nenhum arquivo sensível |
| Conclusão | Hipótese confirmada: as três regras casaram e o repositório não versiona chaves nem senhas. Ficha 02 conferida no README. |
| Correção e reteste | Não se aplica. |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Etapa | 1 · Ambiente e ficha |
| Data, hora e fuso | 09/12/2026 13:40 (UTC-04) |
| Autor e máquina | Lucas Taveira de Lima · Linux 7.3.4-1-cachyos (x86_64), Intel Core i5-7200U, 4 CPUs lógicas |
| Hipótese antes do teste | Sem anotação prévia. |
| Comandos executados | `export TLS_ESTADO="$HOME/.local/state/projetotls-ficha02-lucas"` · `export COMPOSE_PROJECT_NAME=cofre-ficha02-lucas` · `mkdir -p -m 700 "$TLS_ESTADO"` · `date '+%d/%m/%Y %H:%M (UTC%:z)'` · `git rev-parse --short HEAD` · `uname -sr` · `openssl version` · `uv --version` · `docker compose version` · `docker info --format '{{.ServerVersion}}'` · `uv sync --locked` |
| Saída sanitizada | Dados fornecidos para conferência do ambiente da execução informada de 09/12/2026 · commit `bc882bf` · OpenSSL 4.1.0 · uv 0.12.5 · Docker Compose 5.8.0 · Docker Engine 29.10.0 · `uv sync --locked` resolveu 23 pacotes e conferiu 22, em 7 ms cada. |
| Conclusão | O Docker respondeu à consulta de versão, o OpenSSL e o uv estavam disponíveis e a sincronização das dependências foi concluída. |
| Correção e reteste | Não se aplica. |
