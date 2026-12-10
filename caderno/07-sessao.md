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

## Resultado

O navegador mostrou o cookie `__Host-sessao` com `Secure`,
`HttpOnly` e `SameSite=Strict`. O teste automatizado confirmou
`Path=/`, o atributo de expiração e `Max-Age=900`.

| Caso | Resposta |
| --- | --- |
| Sessão válida pelo HTTPS | HTTP 200 |
| Cookie retido pelo cliente em HTTP | HTTP 401 |
| Assinatura alterada | HTTP 401 |
| Token vencido | HTTP 401 |

[Resultado da suíte](verificacoes-adicionais.md)
