# Falha 7 · Cookie ou token desprotegido

O experimento usa uma cópia da aplicação na porta 9080, servida por HTTP,
com cookie sem `Secure` e `HttpOnly` e token sem HMAC. O servidor
estável, na porta 8443, serve de reteste.

```mermaid
flowchart LR
    C["Cookie no navegador"] --> T["HTTPS e atributos de envio"]
    T --> V["Servidor calcula e compara HMAC"]
    V --> E["Verifica expiração"]
    E --> S["Usa a identidade autenticada"]
```

**Hipótese.** Sem `Secure`, o navegador pode enviar um cookie por HTTP.
Sem `HttpOnly`, scripts da origem podem ler o cookie. Sem autenticação de
mensagem, o servidor não tem como distinguir dados próprios de dados
alterados pelo cliente.

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 7 · Cookie ou token desprotegido |
| Data, hora e fuso | 11/12/2026 06:43 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, Firefox, tcpdump e Wireshark 4.2.2; contêiner `falha7` com a imagem da aplicação, banco e chaves descartáveis |
| Hipótese antes do teste | Sem Secure e HttpOnly, por HTTP, o cookie e a senha aparecem em texto claro no Wireshark, e o JavaScript lê o cookie. Sem HMAC, trocar usuario-ana por usuario-bia é aceito (200). No servidor correto, o tráfego aparece cifrado e o mesmo token é rejeitado (401). |
| Comandos executados | cópia de `app/` alterada com `sed` · `docker run -d --rm --name falha7 -p 127.0.0.1:9080:8000 ... cofre-ficha02-app` · `sudo tcpdump -i lo -U -Z "$USER" -w "$HOME/falha7.pcap" 'tcp port 9080 or tcp port 8443'` · `curl` em `/cadastro`, `/login` e `/sessao` por HTTP · token com o usuário trocado enviado às portas 9080 e 8443 · `wireshark "$HOME/falha7.pcap"` |
| Saída sanitizada | Login por HTTP: `set-cookie: sessao=eyJzdWIi....0000...0000; ... SameSite=strict`, sem `Secure` nem `HttpOnly`. Reteste por HTTPS: `set-cookie: __Host-sessao=<oculto>; HttpOnly; Max-Age=900; Path=/; SameSite=strict; Secure`. Comparação na tabela abaixo. |
| Conclusão | Hipótese confirmada. Por HTTP, quem captura o tráfego lê o cookie e a senha sintética. Sem `HttpOnly`, o JavaScript lê o cookie. Sem HMAC, bastou reescrever o nome do usuário para assumir a sessão de outra conta. |
| Correção e reteste | Correção: aplicação original, com HTTPS, `Secure`, `HttpOnly` e HMAC. Reteste na porta 8443: o tráfego aparece apenas como `Application Data` cifrado, e o mesmo token alterado recebe `HTTP 401`. |

| Teste | Com a falha (HTTP, 9080) | Reteste (HTTPS, 8443) |
| --- | --- | --- |
| Cookie na captura | Visível em claro ([captura](img/falha07-gitvinidev-wireshark-http.png)) | Cifrado pelo TLS 1.3 ([captura](img/falha07-gitvinidev-wireshark-tls.png)) |
| `document.cookie` | Mostra `sessao=...` ([captura](img/falha07-gitvinidev-document-cookie.png)) | Vazio, conferido na [etapa 7](07-sessao.md) |
| Token original | `usuario-ana`, HTTP 200 | Não repetido aqui, conferido na [etapa 7](07-sessao.md) |
| Token alterado para `usuario-bia` | **Aceito**: `{"usuario":"usuario-bia"} HTTP 200` | **Rejeitado**: `Sessão inválida ou expirada. HTTP 401` |

Na captura do `document.cookie`, cookies de outras aplicações locais foram
cobertos. Eles aparecem porque cookies não são separados por porta.

Alteração injetada na cópia:

```diff
-COOKIE = "__Host-sessao"
+COOKIE = "sessao"
-        secure=True,
-        httponly=True,
+        secure=False,
+        httponly=False,
-    assinatura = hmac.digest(chave, corpo_codificado, "sha256")
+    assinatura = bytes(32)
-    if not hmac.compare_digest(assinatura_esperada, bytes.fromhex(assinatura_hex)):
+    if False:
```

O prefixo `__Host-` foi retirado porque obriga o uso de `Secure`.

## Roteiro de captura da sessão protegida

Para observar a sessão normal no Wireshark, capture na interface de
loopback (`lo` no Linux) com o filtro de captura `tcp port 8443`.
Faça login no cofre com uma conta sintética e encerre a captura.
Use o filtro de exibição `tls && tcp.port == 8443` para identificar
o handshake e os registros protegidos. Confira os atributos do cookie
no painel de armazenamento do navegador, com o valor oculto.

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 7 · Cookie ou token desprotegido (verificação da sessão protegida) |
| Data, hora e fuso | 10/12/2026 (UTC-04:00, horário de execução não anotado). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, Firefox, OpenSSL 4.1.0. |
| Hipótese antes do teste | A conexão deve usar TLS 1.3 e o JavaScript da página não deve ler o cookie de sessão. |
| Comandos executados | Consulta HTTPS com `openssl s_client -brief -tls1_3` · login no Firefox · F12 → Armazenamento → Cookies · `document.cookie` no Console. |
| Saída sanitizada | OpenSSL: `TLSv1.3` e `Verification: OK`. No Firefox, `__Host-sessao` mostrou `HttpOnly=true`, `Secure=true` e `SameSite=Strict`, com o valor oculto. `document.cookie` retornou `""`. |
| Conclusão | O transporte usou TLS 1.3 e o cookie ficou protegido contra leitura pelo JavaScript da página. |
| Correção e reteste | Não se aplica. A rodada registrada verificou a sessão protegida. |
| Evidências | [Print do TLS](img/falha07-lucas-tls-protegido.png) · [prints da sessão](07-sessao.md#lucas-taveira-de-lima). |
