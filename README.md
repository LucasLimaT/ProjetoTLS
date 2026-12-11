# ProjetoTLS · Ficha 02

Exemplo de estudo baseado no projeto de Servidor Web Seguro.
O OpenSSL emite os certificados e as CRLs. O Nginx atende HTTPS e mTLS.
O FastAPI, gerenciado com uv, autentica usuários e cifra arquivos no SQLite.
Os cadernos mostram o fluxo, os comandos e o que observar em cada etapa.

## Ficha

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

## Executar o exemplo

Requisitos no Linux: Bash, GNU coreutils, OpenSSL 3 ou posterior, curl, uv com Python 3.12 a 3.14, Docker e Compose. Use somente contas e arquivos sintéticos.

1. Abra o terminal na raiz do repositório. Defina o diretório privado que vai guardar o estado local e instale as dependências.

   ```bash
   export TLS_ESTADO="$HOME/.local/state/projetotls-ficha02"
   uv sync --locked
   ```

2. Gere a cadeia e calibre o Argon2id no seu hardware. O OpenSSL solicita as senhas das chaves no terminal. Na calibração, a opção `--gravar` cria `app.env` com parâmetros e chaves aleatórias. O arquivo é privado e fica fora do Git.

   ```bash
   bash ca/pki.sh iniciar
   uv run --locked python -m app.calibrar --gravar
   ```

   A emissão grava a cadeia pública servida pelo Nginx em
   `ca/certificados/https.*/cadeia-https.pem` e imprime o caminho exato.
   Use `realpath "$TLS_ESTADO/pki/servidor/cadeia-https.pem"` para
   localizar o arquivo da sua PKI. A chave HTTPS fica em `TLS_ESTADO`.
   Para ler uma alteração no arquivo durante o ensaio, recrie o Nginx
   com `docker compose up -d --force-recreate nginx`.

3. Suba o servidor e execute as verificações.

   ```bash
   docker compose up -d --build
   docker compose ps
   bash servidor/verificar.sh
   uv run --locked python -m unittest discover -s tests -v
   ```

4. Para abrir a página em `https://cofre.juridico-lima.lab:8443/`, adicione o mapeamento local e importe a raiz no perfil de teste do navegador. Para entrar em `/admin`, gere e importe também o certificado pessoal. Os cadernos 03 e 05 têm os passos e os testes por linha de comando.

5. Pare a pilha com `docker compose down`. O volume do SQLite e o diretório privado ficam disponíveis para a próxima sessão. Antes de abrir outra sessão, exporte `TLS_ESTADO` com o mesmo caminho.

## Por onde ler o código

| Fluxo | O que explicar na arguição |
| --- | --- |
| [Certificados e CRL](ca/pki.sh) | A raiz assina a intermediária. A intermediária emite as identidades HTTPS e mTLS e publica a lista de revogação. |
| [TLS e administração](servidor/nginx.conf) | O Nginx negocia TLS 1.3 e checa o certificado de cliente antes de atender `/admin`. |
| [Cadastro e login](app/main.py) | O cadastro grava o hash Argon2id. O login verifica a senha e envia o cookie de sessão. |
| [Sessão e cifragem](app/seguranca.py) | O HMAC detecta alterações no token. Cada upload usa uma DEK própria, protegida pela chave mestra. |
| [SQLite](app/repositorio.py) | O banco concentra os hashes das senhas e os dois cifrados de cada arquivo. A busca de um arquivo exige também o dono. |

## Caderno de estudo

Cada arquivo segue o [modelo do caderno](caderno/00-modelo.md): explicação, hipótese, comandos e uma seção **Registro de execução** com as evidências obtidas no ambiente da equipe. As capturas de tela ficam em [`caderno/img/`](caderno/img).

### Parte 1 · Construção

| Etapa | Assunto | Situação |
| --- | --- | --- |
| 1 | [Ambiente e ficha](caderno/01-ambiente.md) | Executada |
| 2 | [Raiz e CA intermediária](caderno/02-ca.md) | Executada |
| 3 | [Certificados e PKCS#12](caderno/03-certificados.md) | Executada |
| 4 | [CRL e revogação](caderno/04-crl.md) | Executada |
| 5 | [Nginx, TLS e navegador](caderno/05-servidor.md) | Executada |
| 6 | [Login e calibração Argon2id](caderno/06-login.md) | Executada · t=7, m=96 MiB, p=2, login em 252,65 ms |
| 7 | [Cookie e sessão HMAC](caderno/07-sessao.md) | Executada |
| 8 | [Dados em repouso](caderno/08-dados.md) | Executada |

### Parte 2 · Falhas controladas

| Falha | Assunto | Situação |
| --- | --- | --- |
| 1 | [Certificado expirado ou SAN errado](caderno/falha-01-certificado.md) | Executada, corrigida e retestada |
| 2 | [Intermediária sem pathLen e keyUsage](caderno/falha-02-intermediaria.md) | Executada, corrigida e retestada |
| 3 | [Certificado de cliente revogado](caderno/falha-03-revogacao.md) | Executada, corrigida e retestada |
| 4 | [Versões antigas de TLS ou suítes fracas](caderno/falha-04-tls.md) | Executada, corrigida e retestada |
| 5 | [Hashes MD5 ou SHA-256 sem sal](caderno/falha-05-hashes.md) | Executada, corrigida e retestada |
| 6 | [Nonce reutilizado no AEAD](caderno/falha-06-nonce.md) | Executada, corrigida e retestada |
| 7 | [Cookie ou token desprotegido](caderno/falha-07-cookie.md) | Executada, corrigida e retestada |


Enunciado fornecido pela disciplina em `Projeto_Servidor_Web_Seguro.pdf`.
