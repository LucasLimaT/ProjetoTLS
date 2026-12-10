# Etapa 7 · Cookie de sessão e HMAC

Depois do login, confiro o cookie que contém o token de sessão.
O token leva o usuário e o prazo de validade. O FastAPI compara o
HMAC-SHA-256 em tempo constante antes de confiar nesses dados.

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

No navegador, faço cadastro e login. Abro o armazenamento de cookies
nas ferramentas de desenvolvimento para ver os atributos e a expiração.
Oculto o valor do token ao registrar a tela.

```bash
uv run --locked python -m unittest discover -s tests -k sessao -v
uv run --locked python -m unittest discover -s tests -k cookie -v
```

**Minha hipótese.** Espero ver os atributos no cabeçalho. Se o token
expirar ou a assinatura for alterada, o FastAPI deve responder 401.

**Registro.** Anoto os atributos públicos do cookie e os códigos que
receber nos testes. [Modelo](00-modelo.md)
