# Etapa 4 · Revogação e CRL

Depois da emissão, o OpenSSL assinou a CRL da intermediária.
O Nginx carregou as listas da intermediária e da raiz para validar
os clientes. O endereço HTTP serviu a lista pública da intermediária.

**Hipótese.** Depois de publicar a nova CRL e recarregar o Nginx,
um certificado com serial revogado deve perder acesso a `/admin`.

```mermaid
flowchart LR
    I["Índice da intermediária"] -->|"Revogar por serial"| R["CRL assinada"]
    R -->|"DER"| H["Publicação HTTP"]
    R -->|"PEM, mais CRL da raiz"| N["Nginx · ssl_crl"]
    N -->|"Recarregar"| V["Validação em novas conexões"]
```

A CRL da intermediária vence em um dia. Renove antes do campo `nextUpdate`
e publique imediatamente após revogar. A CRL da raiz, que tem acesso
restrito, vence em 365 dias neste exemplo. A validade determina por quanto
tempo uma lista pode ser aceita. O tempo de rejeição após uma revogação
depende da publicação e do recarregamento. O Nginx lê o PEM local e não
consulta a URL a cada conexão. As novas conexões usam o resultado do
recarregamento e os tickets TLS estão desativados.

```bash
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" \
  -noout -issuer -lastupdate -nextupdate
bash ca/pki.sh atualizar-crl
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Etapa | 4 · CRL e revogação |
| Data, hora e fuso | 10/12/2026 16:46 (UTC-04) |
| Autor e máquina | gitvinidev · Linux 7.0.0-44, Intel Core 5 120U, OpenSSL 3.0.13, Python 3.12.3 |
| Hipótese antes do teste | Os certificados trazem a URL da CRL em CRL Distribution Points. A CRL da intermediária é assinada por ela, vale 24 h e é obtida por HTTP. O certificado descartável passa no `openssl verify -crl_check` antes da revogação; depois, seu serial aparece em `openssl crl -text` e a verificação falha com `certificate revoked`. |
| Comandos executados | `openssl x509 -in https.cert.pem -noout -ext crlDistributionPoints` (e em `admin.cert.pem`) · `openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" -noout -text` · (2º terminal) `python3 -m http.server 8080 --bind 127.0.0.1 --directory "$TLS_ESTADO/pki/publico"` · `curl -s -o /tmp/crl-baixada.crl -w "HTTP %{http_code}\n" http://127.0.0.1:8080/intermediaria.crl` · `openssl crl -inform DER -in /tmp/crl-baixada.crl -noout -CAfile intermediaria.pem -issuer -lastupdate -nextupdate` · `bash ca/pki.sh pedido descartavel` · `bash ca/pki.sh emitir descartavel ".../clientes/descartavel/cliente.csr.pem"` · `openssl x509 ... -serial` · `openssl verify -crl_check -CAfile raiz.pem -untrusted intermediaria.pem -CRLfile intermediaria/lista.pem descartavel.cert.pem` (antes) · `bash ca/pki.sh revogar descartavel` · `openssl crl ... -text` (depois) · mesmo `verify -crl_check` (depois, e no `admin.cert.pem`) · `curl -s http://127.0.0.1:8080/intermediaria.crl \| openssl crl -inform DER -noout -text \| grep -A3 "Revoked"` |
| Saída sanitizada | CDP: `URI:http://crl.juridico-lima.lab:8080/intermediaria.crl` (servidor e admin). CRL inicial: `Issuer: CN = Intermediaria Juridico Lima Ficha 02`, `Last Update: Dec 10 19:38:46 2026 GMT`, `Next Update: Dec 11 19:38:46 2026 GMT`, `CRL Number: 4096`, `No Revoked Certificates`. HTTP: `HTTP 200`, `verify OK` (assinatura da CRL conferida com a intermediária); log do servidor: `"GET /intermediaria.crl HTTP/1.1" 200`. Descartável: `serial=1002`, válido até Jun 10 2027 (182 dias); verify antes: `OK`. Revogação: `Revoking Certificate 1002.` `Database updated`. CRL nova: `Last Update: Dec 10 20:52:11 2026 GMT`, `Next Update: Dec 11 20:52:11 2026 GMT`, `CRL Number: 4097`, `Serial Number: 1002`, `Revocation Date: Dec 10 20:52:05 2026 GMT`, `CRL Reason Code: Cessation Of Operation`. Verify depois: `error 23 at 0 depth lookup: certificate revoked`. Admin: `OK`. CRL baixada por HTTP após revogar já lista o serial 1002. |
| Conclusão | Hipótese confirmada. A CRL é assinada pela intermediária, publicada por HTTP e referenciada nos certificados. Revogar o serial 1002 gerou nova lista (CRL Number 4096 → 4097) e a verificação passou de `OK` para `certificate revoked`, sem afetar o certificado do admin. A revogação (20:52:05) e a nova lista (20:52:11) saíram em 6 s; a rejeição no servidor depende ainda do recarregamento do Nginx (falha 3). |
| Correção e reteste | Não se aplica. (Um `curl` digitado sem URL gerou `no URL specified`; repetido com a URL.) |

**Intervalo de atualização (para o relatório).** A CRL da intermediária vale 24 h (`default_crl_days = 1`): um cliente que guardou uma lista antiga aceita um certificado revogado por no máximo um dia, e um certificado de administrador desligado ou com chave vazada perde validade rapidamente. O custo é regenerar a lista diariamente (`bash ca/pki.sh atualizar-crl`) e logo após cada revogação; se a lista expirar, o Nginx passa a recusar todos os clientes mTLS. A CRL da raiz vale 365 dias porque a raiz fica offline e só revogaria a intermediária, evento raro.

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Etapa | 4 · CRL e revogação |
| Data, hora e fuso | 09/12/2026 10:39 (UTC-04). Revogação na PKI de teste assistida em `12-11-09T10:44:56-04:00`. |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, OpenSSL 4.1.0. Conferência dos certificados públicos e da CRL da minha instalação. Ensaio de revogação em uma PKI descartável, com execução assistida por Codex. |
| Hipótese antes do teste | A CRL baixada por HTTP terá a assinatura da intermediária. O certificado descartável passará antes da revogação e será recusado depois, enquanto o certificado de controle continuará válido. |
| Comandos executados | `bash ca/pki.sh iniciar` em diretório temporário · `bash ca/pki.sh pedido` e `emitir` para `crl-teste` e `crl-controle` · `openssl verify -x509_strict -purpose sslclient -crl_check -CAfile raiz.pem -untrusted intermediaria.pem -CRLfile intermediaria/lista.pem` para os certificados de teste · `bash ca/pki.sh revogar crl-teste` · `openssl crl -inform DER -noout -text` para conferir o serial · GET `/intermediaria.crl` servido por `http.server` no loopback · `openssl crl -inform DER -CAfile intermediaria.pem -verify -noout -crlnumber` sobre os bytes baixados. |
| Saída sanitizada | Os certificados do servidor e de Lucas apontaram para `http://crl.juridico-lima.lab:8080/intermediaria.crl`. A CRL da instalação de Lucas retornou `verify OK` e tinha intervalo de 24 h. No teste descartável, `crl-teste.cert.pem: OK` antes da revogação e `error 23 at 0 depth lookup: certificate revoked` depois. `crl-controle.cert.pem: OK`. A lista passou de `0x1000` para `0x1001`, incluiu o serial `1001` e foi baixada com `HTTP 200` e `verify OK`. |
| Conclusão | A hipótese se confirmou. A lista assinada rejeitou o certificado revogado e aceitou o certificado de controle. A CRL da intermediária vale 24 h e deve ser publicada novamente após cada revogação. A revogação do meu certificado descartável no Nginx ficou na [Falha 3](falha-03-revogacao.md#lucas-taveira-de-lima). |
| Correção e reteste | Não se aplica. A comparação antes e depois foi parte do teste de revogação. |
