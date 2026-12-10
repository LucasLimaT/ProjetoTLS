# Falha 1 · Certificado fora da validade ou do nome

Começo pela cadeia válida e testo separadamente a data e o nome.
Faço uma verificação local com outra data ou outro nome. Para
conferir também pelo navegador, o script abre três serviços HTTPS
vazios no loopback com uma CA descartável.

**Minha hipótese.** Espero um erro de validade depois do vencimento
e um erro de identidade quando o nome estiver fora dos SANs.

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

Espero erro nos dois primeiros `verify`. Uso o último como controle,
com a data atual e o nome correto.

## Verificação pela rede

```bash
uv run --locked python tests/certificados_negativos.py --navegador
```

O script mostra três URLs com portas temporárias e o caminho da raiz
descartável. Importo a raiz num perfil temporário do Firefox e
abro as três URLs. Confiro se `cofre.juridico-lima.lab` aponta para
`127.0.0.1`. [Configuração do nome local](05-servidor.md)

As mensagens do curl na referência vieram da versão com OpenSSL.

| Certificado apresentado | Controle no Firefox | Controle no terminal |
| --- | --- | --- |
| Válido para o nome | Página de controle | curl e `s_client` aceitam |
| Expirado | Erro de validade | curl erro 60, OpenSSL erro 10 |
| SAN diferente | Erro de nome de domínio | curl erro 60, OpenSSL erro 62 |

Depois das três URLs, pressiono Enter. O script encerra os serviços
e remove a PKI descartável. Descarto o perfil de teste. Na correção,
confiro o prazo de validade e verifico de novo os três nomes da ficha.

**Registro.** Anoto o erro de cada cliente e o resultado com o
certificado válido. [Modelo](00-modelo.md)
