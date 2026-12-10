# Falha 2 · Restrições da intermediária

Quero saber até onde vai a autoridade da intermediária. Na Ficha 02,
`pathLen:0` limita a profundidade da cadeia e o uso de chave é uma
extensão crítica. Se uma restrição faltar, a cadeia pode autorizar
mais operações que o previsto.

**Minha hipótese.** Espero que a cadeia da ficha passe na validação
HTTPS. Ainda preciso ler as extensões para saber quais permissões
foram dadas à intermediária.

```mermaid
flowchart LR
    R["Raiz"] --> I["Intermediária · CA:TRUE e pathLen 0"]
    I --> S["Pode emitir folha"]
    I --> C["Cadeia com outra CA abaixo é recusada"]
```

A falta de `pathLen` retira o limite explícito de profundidade.
`keyUsage` enumera as operações daquela chave. O comportamento concreto
de um cliente depende do perfil que aplica, inclusive quando uma extensão
esperada está ausente. Por isso, confiro as extensões diretamente.
Um cliente pode aceitar uma cadeia curta que dê à intermediária
mais autoridade que o projeto pretendia.

```bash
openssl x509 -in "$TLS_ESTADO/pki/intermediaria.pem" \
  -noout -ext basicConstraints,keyUsage
openssl verify -x509_strict -CAfile "$TLS_ESTADO/pki/raiz.pem" \
  -untrusted "$TLS_ESTADO/pki/intermediaria.pem" "$TLS_ESTADO/pki/https.cert.pem"
```

**Correção e reteste.** Uso o perfil `extensoes_intermediaria`,
confiro os limites do certificado e valido a cadeia HTTPS da ficha.
Anoto a versão do cliente e o que cada saída verificou.

**Registro.** Copio as extensões observadas e escrevo minha conclusão.
[Modelo](00-modelo.md)
