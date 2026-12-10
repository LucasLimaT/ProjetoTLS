# Falha 2 · Restrições da intermediária

A checagem começou pelo certificado da intermediária da Ficha 02.
Foram conferidos o limite de profundidade da cadeia e os usos
permitidos para sua chave.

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

## Resultado

O OpenSSL mostrou `CA:TRUE, pathlen:0`. As extensões críticas de
uso de chave permitiam a assinatura de certificados e de CRLs.
Com o perfil `extensoes_intermediaria`, a validação estrita da
cadeia HTTPS retornou `OK`.

A comparação entre clientes usando uma cadeia sem as restrições
ficou pendente.
