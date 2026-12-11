# Etapa 7 · Cookie de sessão e HMAC

O login emitiu um cookie com o usuário e o prazo de validade da
sessão. O FastAPI conferiu a assinatura HMAC-SHA-256 antes de
usar os dados do token.

**Hipótese.** O cookie deve levar os atributos de proteção. Uma
assinatura alterada ou um token vencido deve resultar em HTTP 401.

```mermaid
sequenceDiagram
    participant B as Navegador
    participant F as FastAPI
    B->>F: POST login por HTTPS
    F->>F: Valida Argon2id e calcula HMAC
    F-->>B: Set-Cookie com token e prazo
    B->>F: Cookie na próxima requisição HTTPS
    F->>F: Confere HMAC e expiração
    F-->>B: Sessão válida ou 401
```

O conteúdo do token é legível quando decodificado. O HMAC confirma a
integridade, enquanto o HTTPS protege o trânsito. `Secure` exige HTTPS,
`HttpOnly` restringe o acesso por JavaScript, e `SameSite=Strict` limita
o envio em contextos de outros sites. O prefixo `__Host-` mantém o cookie
vinculado ao host, com `Path=/` e sem atributo `Domain`. O servidor
sempre verifica a expiração de 15 minutos, inclusive se outro cliente
enviar um cookie expirado manualmente.

No navegador, foram feitos cadastro e login. Os atributos e a
expiração foram conferidos no armazenamento de cookies. As
saídas do caderno registram apenas os atributos públicos.

```bash
uv run --locked python -m unittest discover -s tests -k sessao -v
uv run --locked python -m unittest discover -s tests -k cookie -v
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Etapa | 7 · Sessão (cookie e token HMAC) |
| Data, hora e fuso | 10/12/2026 17:38 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, Firefox |
| Hipótese antes do teste | O login devolve o cookie `__Host-sessao` com Secure, HttpOnly, SameSite=Strict e expiração de 15 min. O corpo do token é legível (base64) e contém usuário e expiração. Com o token original `/sessao` responde 200; trocar o usuário sem refazer o HMAC, ou alterar 1 caractere da assinatura, leva a 401. |
| Comandos executados | `curl -s -D - -o /dev/null --cacert raiz.pem -c "$TLS_ESTADO/sessao.cookies" --json '{"usuario":"usuario-ana",...}' $URL/login \| grep -i set-cookie` (assinatura ocultada com `sed`) · extração de `TOKEN`, `CORPO`, `ASSIN` do cookie jar · `printf '%s==' "$CORPO" \| tr '_-' '/+' \| base64 -d` · `curl -b "__Host-sessao=$TOKEN" $URL/sessao` · corpo reescrito com `sed 's/usuario-ana/usuario-bia/'` e reenviado com a assinatura antiga · último caractere da assinatura trocado e reenviado · `grep -c '^SESSAO_CHAVE=' app.env` · `docker compose exec app sh -c 'test -n "$SESSAO_CHAVE" && echo ...'` · `uv run --locked python -m unittest discover -s tests -k cookie -k token -v` · `rm -f sessao.cookies` |
| Saída sanitizada | `set-cookie: __Host-sessao=eyJzdWIiOiJ1c3VhcmlvLWFuYSIsImV4cCI6MTc5NjkzOTY4Mn0.<assinatura-ocultada>; expires=Thu, 10 Dec 2026 21:54:42 GMT; HttpOnly; Max-Age=900; Path=/; SameSite=strict; Secure`. Corpo decodificado: `{"sub":"usuario-ana","exp":1796939682}`. Token original: `{"usuario":"usuario-ana"} HTTP 200`. Corpo falso `{"sub":"usuario-bia","exp":1796939682}` com assinatura antiga: `{"detail":"Sessão inválida ou expirada."} HTTP 401`. Assinatura com 1 caractere alterado: `HTTP 401`. `SESSAO_CHAVE`: 1 linha no `app.env`, definida no contêiner com 64 caracteres hex (256 bits; valor não registrado). Testes: `test_cookie_secure_nao_e_enviado_por_http`, `test_cookie_tem_atributos_de_protecao`, `test_sessao_rejeita_token_vencido` → `Ran 3 tests ... OK`. |
| Navegador | Firefox (F12 → Armazenamento → Cookies): `__Host-sessao`, Domain `cofre.juridico-lima.lab`, Path `/`, expiração em 10/12/2026, HttpOnly `true`, Secure `true`, SameSite `Strict` ([print](img/07-gitvinidev-cookie.png)). Console: `document.cookie` → `""` ([print](img/07-gitvinidev-document-cookie.png)). |
| Conclusão | Hipótese confirmada. O token é legível, mas o HMAC-SHA-256 com a chave secreta do ambiente impede alterá-lo: mudar o usuário ou 1 caractere da assinatura gera 401, e a comparação usa `hmac.compare_digest` (tempo constante). O cookie expira em 15 min (900 s, `exp` = emissão + 900) e tem Secure, HttpOnly e SameSite=Strict; o HttpOnly foi confirmado pelo `document.cookie` vazio. Token vencido rejeitado no teste automatizado. |
| Correção e reteste | Não se aplica. |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Etapa | 7 · Cookie de sessão e HMAC |
| Data, hora e fuso | `2026-12-09` (UTC-04:00), na rodada registrada na [Etapa 6](06-login.md#lucas-taveira-de-lima). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, Python 3.14.10 |
| Hipótese antes do teste | A sessão deve ter atributos de proteção no cookie. Assinatura alterada ou expiração devem resultar em `401`. |
| Comandos executados | `uv run --locked python -m unittest discover -s tests -v` |
| Saída sanitizada | `test_cookie_tem_atributos_de_protecao`, `test_cookie_secure_nao_e_enviado_por_http`, `test_sessao_rejeita_assinatura_alterada` e `test_sessao_rejeita_token_vencido` passaram. |
| Conclusão | O cliente de teste recebeu `__Host-sessao` com `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/` e `Max-Age=900`. O cookie ficou retido no teste por HTTP, e a API retornou `401` para assinatura alterada ou sessão vencida. |
| Navegador | Firefox (F12 → Armazenamento → Cookies): `__Host-sessao`, `Path=/`, `HttpOnly=true`, `Secure=true`, `SameSite=Strict` ([print](img/07-lucas-cookie-firefox.png)). Console: `document.cookie` → `""` ([print](img/07-lucas-console-firefox.png)). |
| Correção e reteste | O cookie apareceu no painel depois de fazer login pelo formulário Conta. |
