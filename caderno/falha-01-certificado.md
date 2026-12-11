# Falha 1 · Certificado fora da validade ou do nome

A verificação começou com a cadeia válida. Depois foram testados
o vencimento e o nome incorreto, um de cada vez. O teste pela rede
usou três serviços HTTPS no loopback e uma CA descartável.

**Hipótese.** Um instante posterior ao vencimento gera erro de validade.
Um nome ausente dos SANs gera erro de identidade.

```mermaid
flowchart LR
    C["Certificado HTTPS legítimo"] --> N{"Nome consta nos SANs?"}
    N -->|"Sim"| D{"Instante dentro da validade?"}
    N -->|"Não"| I["Erro de nome"]
    D -->|"Sim"| V["Validação passa"]
    D -->|"Não"| E["Erro de validade"]
```

```bash
folha="$TLS_ESTADO/pki/https.cert.pem"
confianca=(-CAfile "$TLS_ESTADO/pki/raiz.pem" -untrusted "$TLS_ESTADO/pki/intermediaria.pem")
openssl verify "${confianca[@]}" -verify_hostname fora-da-ficha.juridico-lima.lab "$folha"
fim=$(openssl x509 -in "$folha" -noout -enddate)
fim_epoch=$(date -u -d "${fim#notAfter=}" +%s)
openssl verify "${confianca[@]}" -attime "$((fim_epoch + 1))" \
  -verify_hostname cofre.juridico-lima.lab "$folha"
openssl verify "${confianca[@]}" -verify_hostname cofre.juridico-lima.lab "$folha"
```

Os dois primeiros `verify` retornaram erros diferentes. A chamada
com o nome correto e a data atual passou no controle.

## Verificação pela rede

```bash
uv run --locked python tests/certificados_negativos.py --navegador
```

Alternativa automatizada, não usada no registro abaixo: o script cria
uma CA descartável e três serviços HTTPS em portas locais temporárias
(válido, expirado e SAN incorreto). O registro desta falha foi feito
com a PKI da equipe e o Nginx do projeto.

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 1 · Certificado expirado ou SAN errado |
| Data, hora e fuso | 10/12/2026 17:59 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, OpenSSL 3.0.13, curl, Firefox; Nginx da pilha Compose |
| Hipótese antes do teste | Com o certificado vencido, o s_client dá erro 10 (`certificate has expired`), o curl falha com código 60 citando expiração e o Firefox mostra `SEC_ERROR_EXPIRED_CERTIFICATE`. Com SAN errado, o s_client dá erro 62 (`hostname mismatch`), o curl falha com código 60 citando o nome e o Firefox mostra `SSL_ERROR_BAD_CERT_DOMAIN`. Por causa do HSTS, o Firefox não oferece exceção. Restaurando o certificado original, os três voltam a aceitar. |
| Comandos executados (injeção) | `export PKI="$TLS_ESTADO/pki"` · backup `cp "$PKI/servidor/cadeia-https.pem" "$TLS_ESTADO/falha1/cadeia-boa.pem"` · **vencido:** `openssl ca -config ca/openssl.cnf -name intermediaria -batch -notext -extensions extensoes_servidor -startdate 20250101000000Z -enddate 20250201000000Z -in "$PKI/https.csr.pem" -out falha1/vencido.pem` · **SAN errado:** extfile com `subjectAltName = DNS:www.outro-escritorio.lab` e `openssl ca ... -extfile falha1/san-errado.cnf -extensions ext -days 30 -in "$PKI/https.csr.pem" -out falha1/san-errado.pem` · para cada um: `cat <cert> "$PKI/intermediaria.pem" > "$PKI/servidor/cadeia-https.pem"` e `docker compose exec nginx nginx -s reload` |
| Comandos executados (evidência) | `openssl s_client -connect 127.0.0.1:8443 -servername cofre.juridico-lima.lab -CAfile raiz.pem -verify_hostname cofre.juridico-lima.lab -verify_return_error -brief` · `curl -sS --cacert raiz.pem https://cofre.juridico-lima.lab:8443/ -o /dev/null; echo $?` · Firefox em `https://cofre.juridico-lima.lab:8443/` |
| Saída sanitizada | **Vencido:** emissão `certified until Feb  1 00:00:00 2025 GMT (-677 days)`, SANs corretos. s_client: `verify error:num=10:certificate has expired`, `notAfter=Feb  1 00:00:00 2025 GMT`, `certificate verify failed`. curl: `(60) SSL certificate problem: certificate has expired`, código 60. **SAN errado:** `notAfter=Jan  9 22:00:44 2027 GMT` (dentro da validade), `DNS:www.outro-escritorio.lab`. s_client: `verify error:num=62:hostname mismatch`. curl: `(60) SSL: no alternative certificate subject name matches target host name 'cofre.juridico-lima.lab'`, código 60. Firefox (SAN errado, 18:03): "Tenha cautela. Algo não parece estar certo." e "tem uma diretiva de segurança chamada HTTP Strict Transport Security (HSTS) ... Você não pode adicionar uma exceção para acessar este site." ([print](img/falha01-gitvinidev-san-hsts.png)). Firefox com "Avançado" (certificados reinstalados às 18:07 e 18:08 sem nova emissão): **vencido** "parece que o certificado expirou em 31/01/2025", `Código de erro: SEC_ERROR_EXPIRED_CERTIFICATE` ([print](img/falha01-gitvinidev-vencido.png)); **SAN errado** "seu certificado não é válido para cofre.juridico-lima.lab:8443. O certificado só é válido para: www.outro-escritorio.lab", `Código de erro: SSL_ERROR_BAD_CERT_DOMAIN` ([print](img/falha01-gitvinidev-san-errado.png)). |
| Conclusão | Hipótese confirmada nos três clientes: o OpenSSL diferencia a falha pelo código (10 = validade, 62 = nome) e o curl usa o mesmo código de saída 60 nos dois casos, mas mensagens diferentes. Nos dois casos a cadeia e a assinatura eram válidas (emitidas pela própria intermediária): o que falhou foi só o tempo ou só a identidade. No Firefox, o HSTS recebido na Etapa 5 impediu criar exceção. |
| Correção e reteste | Correção: `cp falha1/cadeia-boa.pem "$PKI/servidor/cadeia-https.pem"` e `nginx -s reload`. Reteste: s_client `Protocol version: TLSv1.3`, `Verification: OK`, `Verified peername: cofre.juridico-lima.lab`; curl `HTTP 200`; Firefox volta a abrir o cofre com cadeado e login normal às 18:12 ([print](img/falha01-gitvinidev-reteste.png)). |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 1 · Certificado fora da validade ou do nome |
| Data, hora e fuso | 09/12/2026 15:06 (UTC-04:00). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, Firefox; pilhas locais descartáveis. |
| Hipótese antes do teste | O Firefox deve recusar um certificado vencido ou um nome fora do SAN. Uma alteração na assinatura também deve ser recusada. |
| Comandos executados | Acesso HTTPS pelo Firefox com certificado vencido e com nome fora do SAN. Ensaio complementar assistido com cadeia HTTPS alterada em um caractere e recriação do Nginx. |
| Saída sanitizada | O Firefox bloqueou o [nome fora do SAN](img/falha01-lucas-san-errado.png), o [certificado vencido](img/falha01-lucas-vencido.png) e a [cadeia com assinatura alterada](img/falha01-lucas-assinatura-invalida.png). |
| Conclusão | O navegador recusou os três casos testados. Os prints registram a tela de bloqueio. |
| Correção e reteste | Após restaurar o certificado e recriar o Nginx, o [cofre voltou a abrir](img/falha01-lucas-assinatura-reteste.png). |
