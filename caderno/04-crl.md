# Etapa 4 · Revogação e CRL

Depois da emissão, o OpenSSL assinou a CRL da intermediária.
O Nginx carregou as listas da intermediária e da raiz para validar
os clientes. O endereço HTTP serviu a lista pública da intermediária.

**Hipótese.** Depois de publicar a nova CRL e recarregar o Nginx,
um certificado com serial revogado deve perder acesso a `/admin`.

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

## Resultado

O OpenSSL verificou a assinatura da CRL obtida por HTTP. A lista
examinada indicava emissão em **09/12/2026 às 14:26:49 UTC**
e próxima atualização em **10/12/2026 às 14:26:49 UTC**, um intervalo
de 24 horas. O serial `1002` apareceu entre os revogados.

Ao validar o descartável com a CRL, o OpenSSL retornou o erro
23, `certificate revoked`. No teste de `/admin`, o certificado perdeu
o acesso após a atualização da lista. [Resultado da revogação](falha-03-revogacao.md)
