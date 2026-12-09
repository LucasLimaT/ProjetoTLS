# Falha 7 · Cookie ou token desprotegido

A sessão depende de duas fronteiras. HTTPS e os atributos do cookie
restringem a exposição. O HMAC protege o conteúdo do token que volta
ao servidor em cada requisição autenticada.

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

**Correção e reteste.** Confirme `Secure`, `HttpOnly` e
`SameSite=Strict` pelo navegador ou pelos cabeçalhos da
[etapa 07](07-sessao.md). Rode os testes do exemplo e observe os códigos
de rejeição por assinatura alterada e por prazo vencido. O teste
`test_cookie_secure_nao_e_enviado_por_http` também verifica que uma sessão
válida em HTTPS recebe 401 por HTTP porque o cliente retém o cookie.

Para observar a sessão normal no Wireshark, capture na interface de
loopback (`lo` no Linux) com o filtro de captura `tcp port 8443`.
Faça login no cofre com uma conta sintética e encerre a captura.
Use o filtro de exibição `tls && tcp.port == 8443` para identificar
o handshake e os registros protegidos. Confira os atributos do cookie
no painel de armazenamento do navegador, com o valor oculto.

**Registro.** Inclua os atributos e os status HTTP no [modelo](00-modelo.md).
