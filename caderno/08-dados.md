# Etapa 8 · Dados cifrados em repouso

Nesta etapa acompanho o arquivo do upload até o download. Cada upload
recebe uma chave de dados de 256 bits, chamada DEK. O AES-GCM cifra o
arquivo e autentica seu contexto. A chave mestra cifra a DEK com
AES-GCM e um nonce independente.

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
Dos 60 bytes da DEK cifrada, 12 são do nonce, 32 dos dados e 16 da tag.
O conteúdo gravado tem 28 bytes a mais que o original. O aplicativo
descriptografa e autentica o pacote inteiro antes de iniciar a resposta.
Se o pacote for alterado, a API encerra a requisição com 409.

O Nginx encaminha o corpo do upload diretamente ao FastAPI e transmite
o download sem acumular a resposta em arquivo temporário. O HTTP/1.1 na
conexão com o FastAPI preserva esse comportamento quando o cliente
envia o corpo em blocos. [Documentação do proxy Nginx](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

```bash
uv run --locked python -m unittest discover -s tests -k arquivo -v
```

Uso um teste com SQLite temporário. Ele envia conteúdo sintético,
confere o download e então altera um byte do cifrado para verificar
a rejeição. Também posso testar o caso válido pela interface
com um arquivo de até 1 MiB.

Com o Compose rodando, executo o teste pelo Nginx. Ele envia 768 KiB
em dois modos HTTP, compara cada download com o original e checa
se os quatro pedidos geraram avisos de gravação temporária.

```bash
uv run --locked python tests/proxy_arquivos.py
```

Na entrega, registro onde ficam a chave mestra e o volume do banco.
O teste cobre a cópia do volume de dados. A chave mestra precisa
ficar fora do armazenamento que quero proteger.

Na configuração atual, a chave mestra vem do `app.env` e entra no
ambiente declarado no Compose. A inspeção do contêiner confirmou a
presença da variável nos metadados do Docker. Se o banco e esses
metadados estiverem no mesmo disco, uma cópia integral pode conter
tanto os dados cifrados quanto a chave. Para testar a perda desse disco,
preciso de uma configuração em que a cópia contenha só os dados.
[Segredos no Docker Compose](https://docs.docker.com/compose/how-tos/use-secrets/)

**Minha hipótese.** Espero obter cifrados distintos ao enviar o mesmo
arquivo duas vezes. Alterar um byte deve impedir o download. Se outra
conta tentar acessar o arquivo, espero receber 404.

**Registro.** Anoto o tamanho do arquivo e o código HTTP de cada caso,
incluindo o download válido. [Modelo](00-modelo.md)
