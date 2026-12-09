# Etapa 8 · Dados cifrados em repouso

Cada upload tem uma chave de dados de 256 bits, chamada DEK. O AES-GCM
cifra o arquivo e autentica seu contexto. A chave mestra cifra a DEK,
também com AES-GCM e um nonce independente.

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
A DEK cifrada ocupa 60 bytes: 12 de nonce, 32 de dados e 16 de tag. O
conteúdo gravado ocupa o tamanho do original mais 28 bytes. O aplicativo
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

Com o Compose em execução, rode também o teste de passagem pelo Nginx.
Ele envia 768 KiB em dois modos HTTP, compara cada download com o
original e procura avisos de gravação temporária dos quatro pedidos.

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

**Hipótese sugerida.** Dois uploads iguais geram cifrados distintos.
A troca de um byte impede a entrega do arquivo e outro usuário recebe 404.

**Registro.** Anote o tamanho, o código HTTP e o resultado do controle
positivo usando o [modelo](00-modelo.md).
