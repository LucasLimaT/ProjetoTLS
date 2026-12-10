# Etapa 4 · Revogação e CRL

Uso a CRL para acompanhar quais certificados foram revogados pelo
número de série. O OpenSSL assina a lista. O Nginx usa as listas da
intermediária e da raiz para validar o cliente. A CRL pública da
intermediária fica disponível por HTTP.

```mermaid
flowchart LR
    I["Índice da intermediária"] -->|"Revogar por serial"| R["CRL assinada"]
    R -->|"DER"| H["Publicação HTTP"]
    R -->|"PEM, mais CRL da raiz"| N["Nginx · ssl_crl"]
    N -->|"Recarregar"| V["Validação em novas conexões"]
```

A CRL da intermediária vence em um dia. Renovo antes de `nextUpdate`
e publico logo após revogar um certificado. Neste laboratório, a lista
da raiz tem acesso restrito e vence em 365 dias.

O tempo até a rejeição depende da publicação e do recarregamento do
Nginx. Ele lê o PEM local. Com os tickets TLS desativados, as novas
conexões usam a lista carregada.

```bash
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" \
  -noout -issuer -lastupdate -nextupdate
bash ca/pki.sh atualizar-crl
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Gero um certificado com o nome `descartavel` pela etapa 03 e confirmo
que ele acessa `/admin`. Depois da revogação, confiro o serial na CRL
e testo o acesso com os dois certificados.
[Teste de revogação](falha-03-revogacao.md)

**Minha hipótese.** A CRL assinada e publicada por HTTP traz a mesma
revogação que o Nginx aplica depois de recarregar.

**Registro.** Anoto o emissor, o intervalo de atualização e as saídas. [Modelo](00-modelo.md)
