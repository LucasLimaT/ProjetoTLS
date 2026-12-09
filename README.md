# ProjetoTLS · Ficha 02

Este é meu projeto de Segurança de Sistemas para a Ficha 02. O objetivo
é montar um cofre web seguro e entender o que acontece quando cada
proteção falha.

Para a aplicação, escolhi FastAPI com uv. O OpenSSL gera os certificados
e a lista de revogação. O Nginx recebe as conexões HTTPS e exige o
certificado de cliente para acessar a área administrativa. O SQLite
guarda os hashes das senhas e os arquivos cifrados.

## Dados da ficha

| Item | Valor |
| --- | --- |
| Domínio | `cofre.juridico-lima.lab` |
| SANs | `cofre.juridico-lima.lab`, `api.juridico-lima.lab`, `admin.juridico-lima.lab` |
| Raiz e intermediária | RSA 3072, 15 e 7 anos |
| Servidor e cliente | RSA 2048, 1 ano e 6 meses |
| Protocolo | TLS 1.3 |
| Grupos | X25519 e secp384r1 |
| Suítes | `TLS_AES_128_GCM_SHA256` e `TLS_AES_256_GCM_SHA384` |
| Argon2id | Cerca de 250 ms, até 128 MiB, 2 threads |

## Como o servidor funciona

```mermaid
flowchart LR
    R["Raiz privada"] -->|"Assina"| I["CA intermediária"]
    I --> T["Certificado HTTPS"]
    I --> C["Certificado de cliente"]
    I --> L["CRL publicada por HTTP"]
    B["Navegador ou curl"] -->|"TLS 1.3"| N["Nginx"]
    T --> N
    C --> N
    L --> N
    N -->|"/admin com mTLS"| A["Resposta administrativa"]
    N -->|"Rotas do cofre"| F["FastAPI"]
    F --> D["SQLite · hashes e cifrados"]
```

## Como rodar

No Linux, o projeto usa Bash, GNU coreutils, OpenSSL 3 ou posterior,
curl, uv com Python 3.12 a 3.14, Docker e Compose. Os testes usam contas
e arquivos sintéticos.

1. Na raiz do projeto, configure a pasta local das chaves e instale
   as dependências.

   ```bash
   export TLS_ESTADO="$HOME/.local/state/projetotls-ficha02"
   uv sync --locked
   ```

2. Gere os certificados e calibre o Argon2id na máquina que vai rodar
   o cofre. O OpenSSL pede as senhas das chaves no terminal. O comando
   com `--gravar` cria o `app.env` com os parâmetros e as chaves do
   cofre, fora do Git.

   ```bash
   bash ca/pki.sh iniciar
   uv run --locked python -m app.calibrar --gravar
   ```

3. Suba o servidor e rode os testes.

   ```bash
   docker compose up -d --build
   docker compose ps
   bash servidor/verificar.sh
   uv run --locked python -m unittest discover -s tests -v
   ```

4. Configure os nomes locais e importe a raiz no perfil de teste do
   navegador. Abra `https://cofre.juridico-lima.lab:8443/`. Para acessar
   `/admin`, importe também o certificado de cliente.
   [Certificados](caderno/03-certificados.md) · [Servidor](caderno/05-servidor.md)

5. Ao terminar, pare os contêineres com `docker compose down`. Na próxima
   sessão, use o mesmo `TLS_ESTADO` para carregar os certificados e as
   chaves do cofre. O SQLite fica no volume do Docker.

## Onde está cada parte do código

| Arquivo | O que ele faz |
| --- | --- |
| [Certificados e CRL](ca/pki.sh) | A raiz assina a intermediária. A intermediária emite as identidades HTTPS e mTLS e publica a lista de revogação. |
| [TLS e administração](servidor/nginx.conf) | O Nginx negocia TLS 1.3 e checa o certificado de cliente antes de atender `/admin`. |
| [Cadastro e login](app/main.py) | O cadastro grava o hash Argon2id. O login verifica a senha e envia o cookie de sessão. |
| [Sessão e cifragem](app/seguranca.py) | O HMAC detecta alterações no token. Cada upload usa uma DEK própria, protegida pela chave mestra. |
| [SQLite](app/repositorio.py) | O banco concentra os hashes das senhas e os dois cifrados de cada arquivo. A busca de um arquivo exige também o dono. |

## Caderno do laboratório

| Etapa | Assunto |
| --- | --- |
| 1 | [Ambiente e ficha](caderno/01-ambiente.md) |
| 2 | [Raiz e CA intermediária](caderno/02-ca.md) |
| 3 | [Certificados e PKCS#12](caderno/03-certificados.md) |
| 4 | [CRL e revogação](caderno/04-crl.md) |
| 5 | [Nginx, TLS e navegador](caderno/05-servidor.md) |
| 6 | [Login e calibração Argon2id](caderno/06-login.md) |
| 7 | [Cookie e sessão HMAC](caderno/07-sessao.md) |
| 8 | [Dados em repouso](caderno/08-dados.md) |

O caderno também reúne os sete roteiros de falha. Cada um ajuda a
formular a hipótese e a registrar o que aconteceu durante o teste.

- [Certificado expirado ou nome incorreto](caderno/falha-01-certificado.md)
- [Restrições da intermediária](caderno/falha-02-intermediaria.md)
- [Revogação do certificado de cliente](caderno/falha-03-revogacao.md)
- [Versões antigas do TLS](caderno/falha-04-tls.md)
- [Hashes de senha sem salt](caderno/falha-05-hashes.md)
- [Reutilização de nonce](caderno/falha-06-nonce.md)
- [Proteção do cookie de sessão](caderno/falha-07-cookie.md)

Os resultados do ambiente de referência ficam registrados à parte.
Para a entrega e a arguição, a dupla registra os comandos e as
evidências da própria execução.
[Resultados de referência](caderno/verificacoes-adicionais.md) · [Modelo do caderno](caderno/00-modelo.md) · [Relatório e arguição](RELATORIO-ROTEIRO.md)

Enunciado fornecido pela disciplina em `Projeto_Servidor_Web_Seguro.pdf`.
