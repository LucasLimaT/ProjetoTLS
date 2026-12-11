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

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 2 · Intermediária sem pathLen e keyUsage |
| Data, hora e fuso | 10/12/2026 18:16 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, OpenSSL 3.0.13, curl, Python 3.12.3 (host) e 3.14.7 (contêiner), Firefox |
| Hipótese antes do teste | Uma intermediária com só `CA:TRUE`, sem pathLen e sem keyUsage, assinada pela raiz, emitirá um certificado de servidor aceito por clientes tolerantes (curl, `openssl verify`/`s_client` padrão, Python 3.12, Firefox) e rejeitado por clientes estritos (`-x509_strict`, Python 3.14). Se ela criar uma sub-CA, o `pathlen:1` da raiz faz todos rejeitarem. Restaurando a cadeia correta, os estritos voltam a aceitar. |
| Comandos executados (injeção) | `livre.cnf` com `basicConstraints = CA:TRUE` (sem pathlen, sem keyUsage) · `openssl genpkey ... rsa_keygen_bits:3072 -out falha2/livre.key` · `openssl req -new ... -subj "/CN=Intermediaria Livre Falha 2"` · `openssl ca -config ca/openssl.cnf -name raiz -batch -notext -days 30 -extfile falha2/livre.cnf -extensions ext ...` · `openssl x509 -req -in "$PKI/https.csr.pem" -CA falha2/livre.pem -CAkey falha2/livre.key -days 30 -sha256 -extfile ca/openssl.cnf -extensions extensoes_servidor -out falha2/servidor-livre.pem` · `cat servidor-livre.pem livre.pem > "$PKI/servidor/cadeia-https.pem"` · `nginx -s reload` |
| Comandos executados (evidência) | `openssl x509 -noout -ext basicConstraints,keyUsage` (correta e livre) · `openssl verify` com e sem `-x509_strict` · `openssl s_client ... -verify_return_error -brief` com e sem `-x509_strict` · `curl --cacert raiz.pem` · script Python com `ssl.create_default_context(cadata=raiz)` no host (`uv run`) e no contêiner (`docker compose exec app`, alvo `nginx:443`, SNI `cofre.juridico-lima.lab`) · Firefox, visualizador de certificado · extra: livre assina uma sub-CA, sub-CA assina o servidor, `openssl verify` da cadeia de 4 níveis |
| Saída sanitizada | Extensões — correta: `Basic Constraints: critical CA:TRUE, pathlen:0`, `Key Usage: critical Certificate Sign, CRL Sign`; livre: `Basic Constraints: CA:TRUE` (não crítica) e sem Key Usage. Resultado por cliente: |

| Cliente | Resultado com a intermediária livre |
| --- | --- |
| `openssl verify` (padrão) | **Aceitou**: `servidor-livre.pem: OK` |
| `openssl verify -x509_strict` | **Rejeitou**: `error 89 at 1 depth lookup: Basic Constraints of CA cert not marked critical` e `error 92 at 1 depth lookup: CA cert does not include key usage extension` |
| `openssl s_client` (padrão) | **Aceitou**: `Verification: OK` |
| `openssl s_client -x509_strict` | **Rejeitou**: `verify error:num=89:Basic Constraints of CA cert not marked critical` |
| curl 8 (OpenSSL 3.0.13) | **Aceitou**: `HTTP 200` |
| Python 3.12.3 (host), `VERIFY_X509_STRICT: False` | **Aceitou**: `TLSv1.3` |
| Python 3.14.7 (contêiner), `VERIFY_X509_STRICT: True` | **Rejeitou**: `Basic Constraints of CA cert not marked critical` |
| Firefox | **Aceitou**: abriu o site; visualizador mostra a cadeia `cofre.juridico-lima.lab` → `Intermediaria Livre Falha 2` → `Raiz Juridico Lima Ficha 02`, com "Restrições básicas: Autoridade certificadora: Sim" e sem uso de chave nem limite de caminho ([print](img/falha02-gitvinidev-firefox-livre.png), [extensões](img/falha02-gitvinidev-firefox-livre-extensoes.png)) |
| Extra: raiz → livre → sub-CA → servidor | **Rejeitou** (padrão): `error 25 at 3 depth lookup: path length constraint exceeded` (o `pathlen:1` da raiz) |

| Campo | Registro |
| --- | --- |
| Conclusão | Hipótese confirmada: clientes diferentes validam de formas diferentes. curl, OpenSSL padrão, Python 3.12 e Firefox aceitaram uma CA que a RFC 5280 considera malformada; `-x509_strict` e Python 3.14 (estrito por padrão desde 3.13) rejeitaram. O modo estrito apontou dois defeitos: keyUsage ausente (92) e basicConstraints não crítico (89), que o perfil `livre.cnf` também omitiu. A falta de pathLen na intermediária foi contida pelo `pathlen:1` da raiz (defesa em profundidade): a sub-CA criada pela livre foi recusada até pelo OpenSSL padrão. |
| Correção e reteste | Correção: `cp falha2/cadeia-boa.pem "$PKI/servidor/cadeia-https.pem"` e `nginx -s reload`. Reteste: `s_client -x509_strict` → `Verification: OK`; Python 3.12 e Python 3.14 → `ACEITOU: TLSv1.3`; Firefox: "Verificado por Intermediaria Juridico Lima Ficha 02" ([print](img/falha02-gitvinidev-reteste.png)). |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 2 · Restrições da intermediária (verificação da cadeia válida) |
| Data, hora e fuso | 09/12/2026 15:30 (UTC-04:00). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, OpenSSL 4.1.0. |
| Hipótese antes do teste | A cadeia da Ficha 02 deve passar no modo estrito e a intermediária deve exibir as restrições de CA. |
| Comandos executados | `openssl verify -x509_strict -purpose sslserver` com a raiz e a intermediária da ficha · `openssl x509 -noout -ext basicConstraints,keyUsage` para a intermediária. |
| Saída sanitizada | O OpenSSL aceitou a cadeia no modo estrito e exibiu as restrições da intermediária. |
| Conclusão | A cadeia válida passou na verificação. Esta rodada registra a configuração protegida. |
| Correção e reteste | Não se aplica à verificação da cadeia válida. |
| Evidências | [Print do OpenSSL](img/falha02-lucas-cadeia-valida.png). |
