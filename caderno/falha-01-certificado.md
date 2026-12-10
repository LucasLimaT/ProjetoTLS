# Falha 1 · Certificado fora da validade ou do nome

A verificação começou com a cadeia válida. Depois foram testados
o vencimento e o nome incorreto, um de cada vez. O teste pela rede
usou três serviços HTTPS no loopback e uma CA descartável.

**Hipótese.** Um instante posterior ao vencimento gera erro de validade.
Um nome ausente dos SANs gera erro de identidade.

```mermaid
flowchart LR
    C["Certificado HTTPS legítimo"] --> N{"Nome consta nos SANs?"}
    N -->|"Sim"| D{"Instante dentro da validade?"}
    N -->|"Não"| I["Erro de nome"]
    D -->|"Sim"| V["Validação passa"]
    D -->|"Não"| E["Erro de validade"]
```

```bash
folha="$TLS_ESTADO/pki/https.cert.pem"
confianca=(-CAfile "$TLS_ESTADO/pki/raiz.pem" -untrusted "$TLS_ESTADO/pki/intermediaria.pem")
openssl verify "${confianca[@]}" -verify_hostname fora-da-ficha.juridico-lima.lab "$folha"
fim=$(openssl x509 -in "$folha" -noout -enddate)
fim_epoch=$(date -u -d "${fim#notAfter=}" +%s)
openssl verify "${confianca[@]}" -attime "$((fim_epoch + 1))" \
  -verify_hostname cofre.juridico-lima.lab "$folha"
openssl verify "${confianca[@]}" -verify_hostname cofre.juridico-lima.lab "$folha"
```

Os dois primeiros `verify` retornaram erros diferentes. A chamada
com o nome correto e a data atual passou no controle.

## Verificação pela rede

```bash
uv run --locked python tests/certificados_negativos.py --navegador
```

O script apresentou três URLs em portas locais temporárias.
As três foram abertas num perfil temporário do Firefox com a
raiz descartável instalada. O nome `cofre.juridico-lima.lab`
apontou para `127.0.0.1`. O curl usou OpenSSL.
[Configuração do nome local](05-servidor.md)

## Resultado

| Certificado | curl | OpenSSL `s_client` | Firefox |
| --- | --- | --- | --- |
| Válido | Conexão aceita | `Verification: OK` | Página de controle |
| Expirado | Erro 60 | Erro 10, `certificate has expired` | `SEC_ERROR_EXPIRED_CERTIFICATE` |
| SAN incorreto | Erro 60 | Erro 62, `hostname mismatch` | `SSL_ERROR_BAD_CERT_DOMAIN` |

Depois das três verificações, o script encerrou os serviços e
removeu a PKI descartável. A emissão válida foi conferida com os
três nomes da ficha e a janela correta de validade.

O controle com certificado válido passou nos três clientes. No
terminal, o OpenSSL diferenciou o vencimento do erro no nome.
