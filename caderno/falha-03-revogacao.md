# Falha 3 · Certificado de cliente revogado

A revogação encerra a autorização antes do vencimento. Um certificado
descartável serve como controle. Outro certificado válido deve continuar
com acesso depois da publicação e do recarregamento.

**Hipótese.** O cliente descartável começa com acesso e perde a autorização
depois que o Nginx carrega a CRL que contém seu serial.

Gere o PKCS#12 para `descartavel` seguindo a [etapa 03](03-certificados.md).
Faça a chamada `curl` da [etapa 05](05-servidor.md) com esse PKCS#12 e
depois com o do administrador. Registre os dois códigos iniciais. Para
medir o tempo operacional, anote o início da revogação e depois a hora
da primeira rejeição observada em uma conexão nova.

```bash
openssl x509 -in "$TLS_ESTADO/pki/emitidos/descartavel.cert.pem" -noout -serial
date --iso-8601=seconds
bash ca/pki.sh revogar descartavel
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" -noout -text
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Repita o curl com o descartável e registre a primeira rejeição e a hora
correspondente. Rode outra chamada com o administrador para confirmar
que a rota permanece disponível a um certificado válido. O tempo inclui
a emissão da CRL, o recarregamento e o intervalo entre sondagens. A
revogação é permanente. Se o cliente ainda precisa de acesso, emita outro
certificado com um identificador distinto.

**Registro.** Use os campos do [modelo](00-modelo.md) para serial, horários,
rejeição do descartável e resposta do controle.
