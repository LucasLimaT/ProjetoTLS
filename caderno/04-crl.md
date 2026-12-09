# Etapa 4 · Revogação e CRL

A CRL reúne os números de série que o emissor revogou. O OpenSSL assina
a lista e o Nginx carrega as listas da intermediária e da raiz para validar
a cadeia do cliente. O endpoint HTTP entrega a CRL pública da intermediária.

```mermaid
flowchart LR
    I["Índice da intermediária"] -->|"Revogar por serial"| R["CRL assinada"]
    R -->|"DER"| H["Publicação HTTP"]
    R -->|"PEM, mais CRL da raiz"| N["Nginx · ssl_crl"]
    N -->|"Recarregar"| V["Validação em novas conexões"]
```

A CRL da intermediária vence em um dia. Renove antes do campo `nextUpdate`
e publique imediatamente após revogar. A CRL da raiz, que tem acesso
restrito, vence em 365 dias neste exemplo. A validade determina por quanto
tempo uma lista pode ser aceita. O tempo de rejeição após uma revogação
depende da publicação e do recarregamento. O Nginx lê o PEM local e não
consulta a URL a cada conexão. As novas conexões usam o resultado do
recarregamento e os tickets TLS estão desativados.

```bash
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" \
  -noout -issuer -lastupdate -nextupdate
bash ca/pki.sh atualizar-crl
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Gere um certificado descartável seguindo a etapa 03, com o nome
`descartavel`. Confirme acesso ao `/admin` antes da revogação. A
[ficha de falha 03](falha-03-revogacao.md) mostra como conferir o serial,
a rejeição e a continuidade do acesso por outro certificado.

**Hipótese sugerida.** A CRL assinada publicada por HTTP coincide com a
revogação usada no Nginx após recarregar.

**Registro.** Anote o emissor, o intervalo e as saídas usando o [modelo](00-modelo.md).
