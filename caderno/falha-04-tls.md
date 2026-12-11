# Falha 4 · Protocolo antigo ou suíte fraca

O experimento libera TLS 1.0, 1.1 e 1.2 com suítes CBC em uma cópia do
Nginx na porta 9443. O servidor estável, na porta 8443, não é alterado.

**Hipótese.** Antes, só o TLS 1.3 é aceito. Com a falha, o `testssl.sh`
mostra TLS 1.0, 1.1 e 1.2 com suítes CBC. Restaurada a configuração,
tudo abaixo do TLS 1.3 volta a ser recusado.

O perfil estável da porta 8443 é conferido com:

```bash
bash servidor/verificar.sh
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 4 · Versões antigas de TLS ou suítes fracas |
| Data, hora e fuso | 11/12/2026 06:25 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, OpenSSL 3.0.13, testssl.sh 3.3dev; contêiner `falha4` com a mesma imagem do Nginx do projeto |
| Hipótese antes do teste | Antes, só TLS 1.3 é aceito. Com a falha, o `testssl.sh` mostra TLS 1.0, 1.1 e 1.2 com suítes CBC, e um cliente antigo conecta. O TLS 1.3 continua disponível, e clientes modernos o escolhem. Restaurada a configuração, tudo abaixo do 1.3 volta a ser recusado com alerta 70. |
| Comandos executados | `docker run -d --rm --name falha4 ... -p 127.0.0.1:9443:443` com cópia de `nginx.conf` · nas três fases: `openssl s_client -connect 127.0.0.1:9443 ... -<versão> -cipher 'DEFAULT:@SECLEVEL=0' -brief` e `testssl.sh --color 0 --warnings off --ip 127.0.0.1 -p -E https://cofre.juridico-lima.lab:9443` · injeção com `sed` na cópia, `nginx -t` e `nginx -s reload` · `docker stop falha4` |
| Saída sanitizada | Resultados por fase na tabela abaixo. Cliente moderno, sem restrição de versão e com a falha ativa: `Protocol version: TLSv1.3`, `TLS_AES_256_GCM_SHA384`. |
| Conclusão | Hipótese confirmada. A falha abriu as três versões antigas com suítes CBC, aceitas por um cliente configurado para usá-las. O cliente moderno continuou negociando TLS 1.3. O `testssl.sh` classifica o TLS 1.2 como `offered (OK)`, mas ele é um desvio da Ficha 02, que permite somente TLS 1.3. |
| Correção e reteste | Correção: `cp servidor/nginx.conf "$F/conf/default.conf"` e `nginx -s reload`. Reteste: TLS 1.0, 1.1 e 1.2 recusados com `alert protocol version` (alerta 70); `testssl.sh` volta a listar só TLS 1.3 e as duas suítes da ficha. |

Alteração injetada:

```diff
-    ssl_protocols TLSv1.3;
+    ssl_protocols TLSv1 TLSv1.1 TLSv1.2 TLSv1.3;
+    ssl_ciphers "ECDHE-RSA-AES128-SHA:ECDHE-RSA-AES256-SHA:ECDHE-RSA-AES128-SHA256:@SECLEVEL=0";
```

| Versão (`testssl.sh`) | Antes (06:26) | Com a falha (06:27) | Reteste (06:28) |
| --- | --- | --- | --- |
| TLS 1.0 | not offered | **offered (deprecated)** · AES-256-CBC-SHA e AES-128-CBC-SHA | not offered |
| TLS 1.1 | not offered | **offered (deprecated)** · AES-256-CBC-SHA e AES-128-CBC-SHA | not offered |
| TLS 1.2 | not offered | **offered (OK)** · AES-256-CBC-SHA, AES-128-CBC-SHA256 e AES-128-CBC-SHA | not offered |
| TLS 1.3 | offered (OK) · suítes da ficha | offered (OK) · suítes da ficha | offered (OK) · suítes da ficha |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 4 · Versões antigas de TLS ou suítes fracas (verificação da configuração protegida) |
| Data, hora e fuso | 10/12/2026 (UTC-04:00, horário de execução não anotado). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, OpenSSL 4.1.0; Nginx no Compose. |
| Hipótese antes do teste | O servidor deve aceitar os parâmetros TLS 1.3 da ficha e recusar as versões anteriores. |
| Comandos executados | `bash servidor/verificar.sh`. |
| Saída sanitizada | Aceitos TLS 1.3 com X25519 + AES-128-GCM e secp384r1 + AES-256-GCM. Recusados TLS 1.0, 1.1 e 1.2, `secp256r1` e ChaCha20-Poly1305. HSTS, CRL e recusa de `/admin` sem certificado também foram conferidos. |
| Conclusão | A configuração protegida aceitou os perfis previstos na ficha e recusou as versões antigas sondadas. |
| Correção e reteste | Não se aplica. A rodada registrada verificou a configuração protegida. |
| Evidências | [Print do verificador](img/falha04-lucas-tls-protegido.png). |
