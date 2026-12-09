# Falha 2 · Restrições da intermediária

Uma intermediária é uma autoridade delegada. A Ficha 02 usa
`pathLen:0` e usos críticos de chave para delimitar a delegação.
A ausência de uma restrição pode ampliar o que a cadeia autoriza.

**Hipótese.** A validação de uma cadeia que termina em folha e a conferência
das restrições de emissão respondem a perguntas diferentes.

```mermaid
flowchart LR
    R["Raiz"] --> I["Intermediária · CA:TRUE e pathLen 0"]
    I --> S["Pode emitir folha"]
    I --> C["Cadeia com outra CA abaixo é recusada"]
```

A falta de `pathLen` retira o limite explícito de profundidade.
`keyUsage` enumera as operações daquela chave. O comportamento concreto
de um cliente depende do perfil que aplica, inclusive quando uma extensão
esperada está ausente. O laboratório inspeciona as extensões, pois um
verificador pode aceitar uma cadeia curta mesmo que ela dê à intermediária
mais autoridade que o projeto pretendia.

```bash
openssl x509 -in "$TLS_ESTADO/pki/intermediaria.pem" \
  -noout -ext basicConstraints,keyUsage
openssl verify -x509_strict -CAfile "$TLS_ESTADO/pki/raiz.pem" \
  -untrusted "$TLS_ESTADO/pki/intermediaria.pem" "$TLS_ESTADO/pki/https.cert.pem"
```

**Correção e reteste.** Use o perfil `extensoes_intermediaria` do exemplo,
confira os limites e valide a cadeia HTTPS de referência. Registre as
versões dos clientes e quais critérios cada saída realmente avaliou.

**Registro.** Copie as extensões observadas e a conclusão no [modelo](00-modelo.md).
