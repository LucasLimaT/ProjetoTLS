# Etapa 7 · Cookie de sessão e HMAC

O FastAPI envia um token com o usuário e o prazo de validade.
Um HMAC-SHA-256 protege o token contra alterações. O código confere
a assinatura em tempo constante antes de usar os dados internos.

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

No navegador, faça cadastro e login. Na área de armazenamento de cookies
das ferramentas de desenvolvimento, confira os atributos e a expiração.
Ao registrar a tela, oculte o valor completo do token.

```bash
uv run --locked python -m unittest discover -s tests -k sessao -v
uv run --locked python -m unittest discover -s tests -k cookie -v
```

**Hipótese sugerida.** O cabeçalho contém os atributos pedidos e o
FastAPI retorna 401 para uma sessão expirada ou com assinatura alterada.

**Registro.** Inclua os atributos públicos e os códigos observados
usando o [modelo](00-modelo.md).
