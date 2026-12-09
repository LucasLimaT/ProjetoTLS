# Falha 1 · Certificado fora da validade ou do nome

A validação de um certificado cruza a cadeia, a data e o nome solicitado.
Este roteiro usa a cadeia legítima e muda somente o instante de referência
ou o nome da verificação local. O teste complementar abre três serviços
HTTPS vazios no loopback com uma CA descartável.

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

Os dois primeiros `verify` devem retornar erro. O último é o reteste de
controle.

## Verificação pela rede

```bash
uv run --locked python tests/certificados_negativos.py --navegador
```

O script mostra três URLs com portas locais temporárias e a localização
da raiz descartável. Use um perfil temporário do Firefox, importe essa
raiz e abra as três URLs. O nome `cofre.juridico-lima.lab` deve apontar
para `127.0.0.1`, como na [etapa 05](05-servidor.md).
As mensagens automatizadas do curl foram verificadas com backend OpenSSL.

| Certificado apresentado | Controle no Firefox | Controle no terminal |
| --- | --- | --- |
| Válido para o nome | Página de controle | curl e `s_client` aceitam |
| Expirado | Erro de validade | curl erro 60, OpenSSL erro 10 |
| SAN diferente | Erro de nome de domínio | curl erro 60, OpenSSL erro 62 |

Após verificar as três URLs, pressione Enter no terminal. O script encerra
os serviços e remove a PKI descartável. Descarte também o perfil de teste.
Uma correção de emissão exige os SANs da ficha e uma janela de validade
adequada. Em seguida, reconfirme os três nomes da ficha.

**Registro.** Anote os erros distintos e o controle positivo no [modelo](00-modelo.md).
