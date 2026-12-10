# Etapa 5 · Nginx, HTTPS e mTLS

Uso o Nginx para receber as conexões TLS 1.3 e encaminhar as rotas
do cofre ao FastAPI. No `/admin`, o próprio Nginx só libera a rota
quando a verificação mTLS retorna `SUCCESS`.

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

Para acessar o cofre no navegador de teste, coloco os nomes da ficha
no arquivo `/etc/hosts` da máquina Linux.

```text
127.0.0.1 cofre.juridico-lima.lab api.juridico-lima.lab admin.juridico-lima.lab crl.juridico-lima.lab
```

No Firefox, importo `raiz.pem` em **Autoridades** e autorizo a
identificação de sites. Para testar o mTLS, também importo
`cliente.p12` em **Seus certificados**.

O navegador pode oferecer a seleção do certificado já na página
inicial, pois o pedido acontece na negociação TLS. A exigência vale
para acessar `/admin`. No terminal, informo a raiz e o endereço do
servidor só para aquela chamada.

```bash
curl --noproxy '*' --cacert "$TLS_ESTADO/pki/raiz.pem" \
  --resolve cofre.juridico-lima.lab:8443:127.0.0.1 \
  --cert-type P12 --cert "$TLS_ESTADO/clientes/admin/cliente.p12" \
  -i https://cofre.juridico-lima.lab:8443/admin
```

Uso o `testssl.sh`, quando disponível, para conferir versões e suítes
no servidor local. Para conferir os grupos, rodo `servidor/verificar.sh`.

```bash
testssl.sh --add-ca "$TLS_ESTADO/pki/raiz.pem" --ip 127.0.0.1 \
  --protocols --cipher-per-proto https://cofre.juridico-lima.lab:8443
```

**Minha hipótese.** O servidor só negocia TLS com os parâmetros da
ficha. Espero receber 200 em `/admin` com certificado válido e
rejeição ao tentar acessar sem o certificado.

**Registro.** Guardo os trechos do handshake e a inspeção do navegador.
[Modelo](00-modelo.md) · [Diretivas TLS do Nginx](https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
