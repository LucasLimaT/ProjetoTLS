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

```bash
curl --noproxy '*' --cacert "$TLS_ESTADO/pki/raiz.pem" \
  --resolve cofre.juridico-lima.lab:8443:127.0.0.1 \
  --cert-type P12 --cert "$TLS_ESTADO/clientes/admin/cliente.p12" \
  -i https://cofre.juridico-lima.lab:8443/admin
```

O `testssl.sh` conferiu as versões e suítes. Os grupos foram
testados separadamente pelo script `servidor/verificar.sh`.

```bash
testssl.sh --add-ca "$TLS_ESTADO/pki/raiz.pem" --ip 127.0.0.1 \
  --protocols --cipher-per-proto https://cofre.juridico-lima.lab:8443
```

## Resultado

O `testssl.sh` registrou apenas TLS 1.3 e as duas suítes da ficha.
O OpenSSL confirmou os grupos em sondagens separadas.

| Parâmetros oferecidos | Saída observada |
| --- | --- |
| TLS 1.3, X25519, `TLS_AES_128_GCM_SHA256` | Conexão aceita |
| TLS 1.3, secp384r1, `TLS_AES_256_GCM_SHA384` | Conexão aceita |
| TLS 1.0, 1.1 ou 1.2 | Alerta de versão do protocolo |

O HTTPS retornou `Strict-Transport-Security: max-age=31536000`.
Sem certificado, `/admin` devolveu **403**. O cliente válido
recebeu **200**. O Firefox acessou o cofre com a raiz privada
instalada no perfil de teste.
[Diretivas TLS do Nginx](https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
