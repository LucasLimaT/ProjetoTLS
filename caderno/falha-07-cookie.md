# Falha 7 · Cookie ou token desprotegido

A sessão foi verificada pelo navegador e pela API. No navegador,
foram conferidos os atributos do cookie. A API também foi testada
com tokens alterados e vencidos.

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

## Resultado

O Firefox mostrou `Secure`, `HttpOnly` e `SameSite=Strict`.
No teste de HTTP, o cliente reteve o cookie e a API respondeu
**401**. A assinatura alterada e o token vencido também retornaram
**401**. [Verificação da sessão](07-sessao.md)

A captura do cookie em claro e a comparação com um token sem HMAC
ficaram pendentes. O Wireshark estava indisponível no ambiente de
referência.

## Roteiro de captura da sessão protegida

Para observar a sessão normal no Wireshark, capture na interface de
loopback (`lo` no Linux) com o filtro de captura `tcp port 8443`.
Faça login no cofre com uma conta sintética e encerre a captura.
Use o filtro de exibição `tls && tcp.port == 8443` para identificar
o handshake e os registros protegidos. Confira os atributos do cookie
no painel de armazenamento do navegador, com o valor oculto.
