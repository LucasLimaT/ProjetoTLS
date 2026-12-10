# Falha 7 · Cookie ou token desprotegido

Quero conferir o que protege a sessão no navegador e no servidor.
HTTPS e os atributos do cookie limitam a exposição. O HMAC protege
o token que volta ao servidor a cada requisição autenticada.

```mermaid
flowchart LR
    C["Cookie no navegador"] --> T["HTTPS e atributos de envio"]
    T --> V["Servidor calcula e compara HMAC"]
    V --> E["Verifica expiração"]
    E --> S["Usa a identidade autenticada"]
```

**Minha hipótese.** Espero que `Secure` impeça o envio por HTTP e
que `HttpOnly` impeça scripts da origem de ler o cookie. Se o
token for alterado, a verificação do HMAC deve recusar a sessão.

**Correção e reteste.** Confiro `Secure`, `HttpOnly` e
`SameSite=Strict` no navegador ou nos cabeçalhos. Rodo os testes
para ver a rejeição por assinatura alterada ou por token vencido.
O teste `test_cookie_secure_nao_e_enviado_por_http` verifica que
a sessão recebe 401 em HTTP porque o cliente retém o cookie.
[Verificação da sessão](07-sessao.md)

Para observar a sessão segura no Wireshark, uso a interface de
loopback (`lo` no Linux) com o filtro de captura `tcp port 8443`.
Faço login com uma conta sintética e encerro a captura. Procuro
o handshake e os registros protegidos com `tls && tcp.port == 8443`.
No navegador, confiro os atributos do cookie com o valor oculto.

**Registro.** Anoto os atributos do cookie e os códigos HTTP
observados. [Modelo](00-modelo.md)
