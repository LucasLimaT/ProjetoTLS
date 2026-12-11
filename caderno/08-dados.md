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

O teste de transferência exige o Compose em execução. Depois de subir
o Compose, confira em `docker compose logs app` que apareceu a mensagem
`Uvicorn running on http://0.0.0.0:8000`. O script envia 768 KiB em dois
modos HTTP, compara cada download com o original e procura avisos de
gravação temporária nos quatro pedidos.

```bash
uv run --locked python tests/proxy_arquivos.py
```

A confidencialidade em repouso depende de a chave mestra estar fora do
armazenamento que se quer proteger. Registre essa separação na entrega.
O teste protege o cenário em que apenas o volume de dados é copiado.

Na configuração atual, a chave mestra vem do `app.env` e entra no
ambiente declarado no Compose, e por isso também aparece nos
metadados do contêiner (`docker inspect`). Se o banco e esses
metadados estiverem no mesmo disco, uma cópia integral pode conter
tanto os dados cifrados quanto a chave. Para testar a perda desse disco,
use uma configuração em que o disco copiado contenha só os dados.
[Segredos no Docker Compose](https://docs.docker.com/compose/how-tos/use-secrets/)

## Registro de execução

| Campo | Registro |
| --- | --- |
| Etapa | 8 · Dados em repouso (DEK, AES-GCM, chave mestra) |
| Data, hora e fuso | 10/12/2026 17:52 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, pilha Compose da Ficha 02 |
| Hipótese antes do teste | Cada upload gera uma DEK e nonces novos: dois uploads do mesmo arquivo terão cifrados e nonces diferentes. O banco guarda só bytes ilegíveis, com 28 bytes a mais que o original (nonce 12 + tag 16), e a DEK cifrada com 60 bytes. O download devolve o arquivo idêntico; alterar 1 byte do cifrado no banco faz o download falhar (409); outro usuário recebe 404. |
| Comandos executados | login `usuario-ana` (`curl -c etapa8.cookies --json ... /login`) · arquivo sintético `original.txt` (55 bytes) · 2× `curl -b ... -H 'Content-Type: application/octet-stream' --data-binary @original.txt $URL/arquivos` · `docker compose exec app /cofre/.venv/bin/python -c "... SELECT id, conteudo, dek FROM arquivos ..."` (tamanhos, nonces, início do cifrado, busca por `SEGREDO`) · `curl ... -o baixado.txt $URL/arquivos/$ID1` + `cmp` · `docker compose exec app ... c[20] ^= 0x01; UPDATE arquivos ...` · download de `$ID1` e `$ID2` · login `usuario-bia` e download de `$ID2` · `grep -c '^COFRE_CHAVE=' app.env` · `git ls-files \| xargs grep -l "COFRE_CHAVE="` · `docker compose exec app ls -la /dados` · `uv run --locked python -m unittest discover -s tests -k arquivo -v` · remoção dos arquivos temporários |
| Saída sanitizada | `ID1=86b948a34cdf4fb79ed10f0ee48e7fbd`, `ID2=1c16f49dc3d044bb9ecf8e3db69e065f`. Banco: ambos `conteudo 83 bytes \| dek 60 bytes`; nonces conteúdo `e181cb1490a9c3fca33ebc07` (ID1) e `c83ebbafed28b0ab09f187da` (ID2); nonces DEK `f5cca5cb6e23803e3b4d9f79` e `e49e86359bb79805c3451801`; início dos cifrados `7de92ed17b24dbde...` e `8f50a7ba8bbd4277...`; `texto SEGREDO visível no banco? False` nos dois. Download ID1: `HTTP 200`, `IDÊNTICO ao original`. Adulteração: `byte 20 antes: 0x21`, `depois: 0x20` → `{"detail":"O arquivo falhou na verificação de integridade."} HTTP 409`. ID2 (não alterado): conteúdo original, `HTTP 200`. `usuario-bia` em ID2: `{"detail":"Arquivo indisponível."} HTTP 404`. `COFRE_CHAVE`: 1 linha no `app.env` (valor não registrado); no repositório, só `app/calibrar.py`, que contém o código gerador `COFRE_CHAVE={secrets.token_hex(32)}`, não um valor. `/dados` com `drwx------ 10001 10001` contendo apenas `cofre.sqlite3`. Testes: `test_arquivo_cifrado_rejeita_adulteracao`, `test_outro_usuario_nao_acessa_arquivo` → `OK`. |
| Conclusão | Hipótese confirmada. O mesmo arquivo enviado duas vezes gerou 4 nonces distintos e cifrados diferentes (DEK nova por upload). Em disco o conteúdo é ilegível e mede 55 + 28 = 83 bytes; a DEK cifrada mede 12 + 32 + 16 = 60 bytes. A alteração de 1 bit invalidou a tag GCM e nenhum byte foi entregue (409); os dados associados `dono/id` e a consulta por dono impediram o acesso da bia (404). A chave mestra fica no `app.env`, fora do Git e fora do volume `/dados`. Limitação: ela entra no contêiner como variável de ambiente, logo uma cópia do disco que contenha banco e metadados do Docker exporia ambos. |
| Correção e reteste | Não se aplica. |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Etapa | 8 · Dados cifrados em repouso |
| Data, hora e fuso | `2026-12-09` 14:59 (UTC-04:00), na rodada registrada na [Etapa 6](06-login.md#lucas-taveira-de-lima). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, Python 3.14.10 |
| Hipótese antes do teste | Dois uploads iguais devem usar nonces distintos. O download válido deve devolver os bytes originais. Um arquivo adulterado deve receber `409` e uma conta diferente deve receber `404`. |
| Comandos executados | `uv run --locked python -m unittest discover -s tests -v` · `uv run --locked python tests/proxy_arquivos.py` (reteste assistido) · upload sintético no Firefox. |
| Saída sanitizada | `test_arquivo_cifrado_rejeita_adulteracao` e `test_outro_usuario_nao_acessa_arquivo` passaram. |
| Conclusão | Com SQLite temporário, dois uploads iguais geraram quatro nonces distintos entre conteúdo e DEKs. O conteúdo original ficou ausente do campo cifrado e o download válido retornou os bytes originais. O arquivo adulterado recebeu `409`, sem devolver o conteúdo, e a segunda conta recebeu `404`. |
| Evidência no Compose | Com o servidor pronto, `uv run --locked python tests/proxy_arquivos.py` confirmou que os downloads vieram iguais aos uploads, tanto em tamanho fixo quanto em blocos (786.432 bytes por transferência). Os quatro pedidos apareceram nos logs sem aviso de gravação temporária. |
| Correção e reteste | O primeiro cadastro retornou `502` às `14:59:01 UTC`. O Nginx registrou `Connection refused` ao tentar conectar ao FastAPI. O Uvicorn passou a aceitar conexões às `14:59:04 UTC`. O teste foi repetido depois da inicialização e passou. |
| Navegador | Depois do [envio do arquivo de teste no Firefox](img/08-lucas-upload.png), a página confirmou que o arquivo foi armazenado e mostrou o link para baixar. |
