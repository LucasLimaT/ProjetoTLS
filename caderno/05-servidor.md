# Etapa 5 · Nginx, HTTPS e mTLS

O Nginx termina o TLS 1.3 e repassa as rotas do cofre ao FastAPI.
Para atender a rota administrativa, o próprio Nginx exige resultado
`SUCCESS` na verificação mTLS da conexão.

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

No navegador de estudo, mapeie os nomes no arquivo `hosts` da máquina.
No Linux, adicione esta linha ao `/etc/hosts`.

```text
127.0.0.1 cofre.juridico-lima.lab api.juridico-lima.lab admin.juridico-lima.lab crl.juridico-lima.lab
```

No Firefox, abra as configurações de certificados. Importe `raiz.pem`
em **Autoridades** e autorize a identificação de sites. Importe
`cliente.p12` em **Seus certificados** quando for testar o mTLS. Como o
certificado é solicitado na negociação TLS, o navegador pode oferecer a
seleção já na página inicial. O certificado é obrigatório para a rota
`/admin`, embora seja solicitado na conexão inteira. Para chamada por
terminal, use a raiz explicitamente e resolva o nome só naquela chamada.

```bash
curl --noproxy '*' --cacert "$TLS_ESTADO/pki/raiz.pem" \
  --resolve cofre.juridico-lima.lab:8443:127.0.0.1 \
  --cert-type P12 --cert "$TLS_ESTADO/clientes/admin/cliente.p12" \
  -i https://cofre.juridico-lima.lab:8443/admin
```

Se `testssl.sh` estiver instalado, rode a verificação local de versão e
suítes. Confira separadamente os grupos com `servidor/verificar.sh`.

```bash
testssl.sh --add-ca "$TLS_ESTADO/pki/raiz.pem" --ip 127.0.0.1 \
  --protocols --cipher-per-proto https://cofre.juridico-lima.lab:8443
```

**Hipótese sugerida.** Só os parâmetros da ficha negociam TLS. O
`/admin` devolve 200 com um certificado válido e recusa acesso sem ele.

**Registro.** Guarde os trechos do handshake e a inspeção do navegador
conforme o [modelo](00-modelo.md). [Diretivas TLS do Nginx](https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
