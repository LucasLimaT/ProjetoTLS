# Etapa 5 · Nginx, HTTPS e mTLS

O Nginx foi executado no Docker e recebeu as conexões TLS 1.3.
As rotas do cofre foram encaminhadas ao FastAPI. O próprio Nginx
verificou o certificado de cliente antes de liberar `/admin`.

**Hipótese.** Só os parâmetros da ficha devem negociar TLS. O
`/admin` deve aceitar um certificado válido e recusar acesso
sem o certificado.

```mermaid
flowchart TD
    V["Conexão TLS 1.3 e suíte da ficha"] --> P{"Rota solicitada"}
    P -->|"/admin"| C{"Certificado validado pela cadeia e CRL?"}
    C -->|"Sim"| S["200 · resposta administrativa"]
    C -->|"Ausente"| D["403"]
    C -->|"Inválido ou revogado"| E["Conexão ou requisição recusada"]
    P -->|"Outras rotas do cofre"| F["FastAPI"]
```

TLS escolhe uma versão e uma suíte comuns aos dois lados. O grupo de troca
de chaves é uma escolha distinta. `ssl_protocols`, `ssl_conf_command
Ciphersuites` e `ssl_ecdh_curve` fixam as três escolhas. HSTS instrui o
navegador a usar HTTPS depois de receber o cabeçalho numa conexão confiável.
O nome separado da CRL mantém a distribuição HTTP acessível.

```bash
docker compose up -d --build
docker compose exec nginx nginx -t
bash servidor/verificar.sh
openssl s_client -connect 127.0.0.1:8443 -servername cofre.juridico-lima.lab \
  -CAfile "$TLS_ESTADO/pki/raiz.pem" -verify_hostname cofre.juridico-lima.lab \
  -verify_return_error -tls1_3 -brief </dev/null
```

No teste com navegador, os nomes da ficha apontaram para o loopback.
No Linux, o mesmo mapeamento pode ser feito no arquivo `/etc/hosts`.

```text
127.0.0.1 cofre.juridico-lima.lab api.juridico-lima.lab admin.juridico-lima.lab crl.juridico-lima.lab
```

No Firefox, o arquivo `raiz.pem` foi importado em **Autoridades**.
Para o mTLS, o `cliente.p12` foi importado em **Seus certificados**.
O navegador pode oferecer a seleção já na página inicial porque o
pedido de certificado ocorre durante a negociação TLS. A exigência
vale para o acesso a `/admin`.

No terminal, o curl recebeu a raiz e o endereço local explicitamente.
Com curl 8.3 ou posterior, `--variable` lê a senha de exportação pela
entrada padrão e `--expand-pass` a fornece ao carregar o `.p12`.

```bash
(
  printf 'Senha de exportação do .p12: ' >&2
  IFS= read -rs senha_p12 || exit
  printf '\n' >&2
  printf '%s' "$senha_p12" | curl --noproxy '*' \
    --cacert "$TLS_ESTADO/pki/raiz.pem" \
    --resolve cofre.juridico-lima.lab:8443:127.0.0.1 \
    --cert-type P12 --cert "$TLS_ESTADO/clientes/admin/cliente.p12" \
    --variable 'senha@-' --expand-pass '{{senha}}' \
    -i https://cofre.juridico-lima.lab:8443/admin
)
```

O `testssl.sh` conferiu as versões e suítes. Os grupos foram
testados separadamente pelo script `servidor/verificar.sh`.

```bash
testssl.sh --add-ca "$TLS_ESTADO/pki/raiz.pem" --ip 127.0.0.1 \
  --protocols --cipher-per-proto https://cofre.juridico-lima.lab:8443
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Etapa | 5 · Servidor web (Nginx, TLS 1.3, HSTS, mTLS) |
| Data, hora e fuso | 10/12/2026 17:16 (UTC-04) |
| Autor e máquina | gitvinidev · Linux 7.0.0-44, Intel Core 5 120U, OpenSSL 3.0.13, Docker Compose v5.8.0, nginx 1.30.8 (contêiner), testssl.sh 3.3dev |
| Hipótese antes do teste | O Nginx negocia apenas TLS 1.3, com X25519 ou secp384r1 e as suítes TLS_AES_128_GCM_SHA256 ou TLS_AES_256_GCM_SHA384; TLS 1.0, 1.1 e 1.2, o grupo secp256r1 e a suíte ChaCha20 são recusados. O HTTPS envia HSTS. `/admin` devolve 403 sem certificado de cliente e 200 com o certificado do admin. |
| Comandos executados | `/etc/hosts` com os nomes da ficha → 127.0.0.1 · `docker compose up -d --build` · `docker compose ps` · `docker compose exec nginx nginx -t` · `openssl s_client -connect 127.0.0.1:8443 -servername cofre.juridico-lima.lab -CAfile raiz.pem -verify_hostname cofre.juridico-lima.lab -verify_return_error -brief` · o mesmo com `-tls1_2` · `testssl.sh --add-ca raiz.pem --ip 127.0.0.1 --protocols --cipher-per-proto https://cofre.juridico-lima.lab:8443` · `bash servidor/verificar.sh` · `curl -sI --cacert raiz.pem https://cofre.juridico-lima.lab:8443/ \| grep -i strict` · `curl ... -w "%{http_code}" .../admin` (sem certificado) · `curl -i --cacert raiz.pem --cert-type P12 --cert "cliente.p12:****" .../admin` (senha lida com `read -s`) |
| Saída sanitizada | Contêineres `cofre-ficha02-app-1` e `cofre-ficha02-nginx-1` Up, portas `127.0.0.1:8443->443` e `127.0.0.1:8080->80`; `nginx -t`: `syntax is ok`, `test is successful`. s_client: `Protocol version: TLSv1.3`, `Ciphersuite: TLS_AES_256_GCM_SHA384`, `Peer certificate: CN = cofre.juridico-lima.lab`, `Signature type: RSA-PSS`, `Verification: OK`, `Verified peername: cofre.juridico-lima.lab`, `Server Temp Key: X25519, 253 bits`. `-tls1_2`: `tlsv1 alert protocol version ... SSL alert number 70`. testssl.sh: SSLv2, SSLv3, TLS 1, TLS 1.1, TLS 1.2 `not offered`; `TLS 1.3 offered (OK)`; suítes `x1302 TLS_AES_256_GCM_SHA384` e `x1301 TLS_AES_128_GCM_SHA256` apenas. verificar.sh: aceitos X25519+AES_128_GCM e secp384r1+AES_256_GCM; rejeitados TLS 1.0, 1.1, 1.2, secp256r1 e CHACHA20_POLY1305; `HSTS, /admin sem certificado e assinatura da CRL conferidos.` HSTS: `Strict-Transport-Security: max-age=31536000`. `/admin` sem certificado: `403`. Com o `.p12` do admin: `HTTP/1.1 200 OK`, `Área administrativa autorizada por mTLS.` |
| Conclusão | Hipótese confirmada. O servidor só oferece o que a Ficha 02 permite (testssl.sh sem desvios): TLS 1.3, as duas suítes AES-GCM e os grupos X25519/secp384r1; qualquer outra versão, grupo ou suíte recebe alerta. HSTS está ativo e o `/admin` só responde com certificado de cliente válido pela cadeia e pela CRL. |
| Navegador | Raiz importada em Autoridades e `cliente.p12` em Seus certificados no Firefox, sem desativar verificações. Página inicial com cadeado "Conexão segura" e `/admin` exibindo `Área administrativa autorizada por mTLS.` (17:25). Prints: [cadeado](img/05-gitvinidev-cadeado.png) · [/admin](img/05-gitvinidev-admin.png) · [/admin com cadeado](img/05-gitvinidev-admin-cadeado.png) |
| Correção e reteste | O 1º `docker compose up` falhou com `required variable TLS_ESTADO is missing a value` (terminal novo, sem o `export`); após `export TLS_ESTADO=...` subiu normalmente. |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Etapa | 5 · Nginx, HTTPS e mTLS |
| Data, hora e fuso | 09/12/2026 14:39 (UTC-04) |
| Autor e máquina | Lucas Taveira de Lima · Linux 7.3.4-1-cachyos, Intel Core i5-7200U, OpenSSL 4.1.0, Docker Compose 5.8.0 |
| Hipótese antes do teste | O Nginx deve aceitar os parâmetros TLS 1.3 da Ficha 02, enviar HSTS e devolver `403` em `/admin` sem certificado de cliente. |
| Comandos executados | `docker compose up -d --build` · `docker compose ps` · `docker compose exec nginx nginx -t` · `bash servidor/verificar.sh` · comando de mTLS acima com `--cert "$TLS_ESTADO/clientes/lucas/cliente.p12"` |
| Saída sanitizada | `app` e `nginx` ficaram `Up`, com as portas `8443` e `8080` publicadas em `127.0.0.1`. O `nginx -t` retornou `syntax is ok` e `test is successful`. O verificador aceitou TLS 1.3 com X25519 + AES-128-GCM e secp384r1 + AES-256-GCM. Recusou TLS 1.0, 1.1 e 1.2, secp256r1 e ChaCha20-Poly1305. Resultado do script: `verify OK` e `HSTS, /admin sem certificado e assinatura da CRL conferidos.` Com o `.p12`, o Nginx 1.30.8 respondeu `HTTP/1.1 200 OK`, enviou `Strict-Transport-Security: max-age=31536000` e exibiu `Área administrativa autorizada por mTLS.` O cabeçalho `Date` registrou `Fri, 09 Dec 2026 14:40:16 GMT`. |
| Conclusão | O servidor passou nas verificações TLS do roteiro. O `/admin` retornou `403` sem certificado de cliente e `200` quando apresentei o meu certificado. |
| Navegador | No Firefox, o [cofre abriu por HTTPS](img/05-lucas-https.png) e o [`/admin` abriu com o certificado de cliente](img/05-lucas-admin.png). O menu mostrou **Conexão segura** na [página inicial](img/05-lucas-cadeado.png) e na [área administrativa](img/05-lucas-admin-cadeado.png). |
| Correção e reteste | O Docker informou que o Buildx estava ausente e usou o construtor clássico. A construção terminou na mesma tentativa. No primeiro teste de mTLS, o `curl` retornou `curl: (58)` e `mac verify failure` ao abrir o `.p12`. No reteste, forneci a senha de exportação pela entrada padrão e recebi `200 OK`. |
