# Etapa 8 · Dados cifrados em repouso

O upload foi cifrado com AES-GCM usando uma DEK de 256 bits.
A chave mestra protegeu essa DEK com outro nonce. O download
verificou a integridade antes de entregar o arquivo.

**Hipótese.** Duas cópias do mesmo arquivo devem usar nonces
distintos. A alteração de um byte deve impedir o download.

```mermaid
flowchart LR
    A["Bytes do upload"] --> C["AES-GCM com DEK aleatória"]
    D["DEK de 256 bits"] --> C
    D --> E["AES-GCM com chave mestra"]
    K["COFRE_CHAVE no ambiente privado"] --> E
    C --> S["SQLite · nonce + cifrado + tag"]
    E --> S
    S --> V["Download · dono, DEK, conteúdo e tags"]
    V --> R["Bytes se a integridade for confirmada"]
```

O SQL busca o identificador do arquivo junto com o dono obtido da sessão.
Os dados associados do AES-GCM também vinculam os cifrados a esse par.
Dos 60 bytes da DEK cifrada, 12 são do nonce, 32 dos dados e 16 da
tag. O conteúdo gravado tem 28 bytes a mais que o original. O aplicativo
descriptografa e autentica o pacote inteiro antes de iniciar a resposta.
Se o pacote for alterado, a API encerra a requisição com 409.

O Nginx encaminha o corpo do upload diretamente ao FastAPI e transmite
o download sem acumular a resposta em arquivo temporário. O HTTP/1.1 na
conexão com o FastAPI preserva esse comportamento quando o cliente
envia o corpo em blocos. [Documentação do proxy Nginx](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

```bash
uv run --locked python -m unittest discover -s tests -k arquivo -v
```

O teste usa um SQLite temporário. Guarda o conteúdo sintético, confere o
download, ajusta um byte do cifrado local e mede a resposta da aplicação.
A interface permite conferir o caso válido com um arquivo de até 1 MiB.

O teste de transferência rodou com o Compose em execução. O script
enviou 768 KiB em dois modos HTTP, comparou cada download com o
original e procurou avisos de gravação temporária nos quatro pedidos.

```bash
uv run --locked python tests/proxy_arquivos.py
```

A confidencialidade em repouso depende de a chave mestra estar fora do
armazenamento que se quer proteger. Registre essa separação na entrega.
O teste protege o cenário em que apenas o volume de dados é copiado.

Na configuração atual, a chave mestra vem do `app.env` e entra no
ambiente declarado no Compose. A inspeção do contêiner confirmou a
presença da variável nos metadados do Docker. Se o banco e esses
metadados estiverem no mesmo disco, uma cópia integral pode conter
tanto os dados cifrados quanto a chave. Para testar a perda desse disco,
use uma configuração em que o disco copiado contenha só os dados.
[Segredos no Docker Compose](https://docs.docker.com/compose/how-tos/use-secrets/)

## Resultado

Os dois uploads do mesmo arquivo geraram **quatro nonces distintos**
entre conteúdo e DEK. O download válido reproduziu o conteúdo
original. Após alterar um byte no banco, o download retornou
**HTTP 409**. Outra conta recebeu **HTTP 404**.

O teste pelo Nginx usou **768 KiB por upload**, com tamanho fixo
e em blocos. Os dois downloads coincidiram com os originais.
Os avisos de gravação em arquivo temporário caíram de **3 para 0**
depois do ajuste no proxy. [Comparação antes e depois](verificacoes-adicionais.md)
