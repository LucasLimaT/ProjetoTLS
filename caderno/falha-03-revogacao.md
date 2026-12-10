# Falha 3 · Certificado de cliente revogado

Uso dois certificados para comparar o acesso ao `/admin`. Revogo
um certificado descartável e mantenho o do administrador como
controle. Assim vejo se o servidor bloqueia só o cliente revogado.

**Minha hipótese.** Espero que o descartável tenha acesso no início
e seja recusado assim que o Nginx carregar a CRL com seu serial.

Gero o PKCS#12 de `descartavel` e rodo o `curl` com os dois
certificados. Anoto os códigos iniciais. Para medir o tempo da
revogação, marco o início e a primeira rejeição numa conexão nova.
[Emissão](03-certificados.md) · [Teste com curl](05-servidor.md)

```bash
openssl x509 -in "$TLS_ESTADO/pki/emitidos/descartavel.cert.pem" -noout -serial
date --iso-8601=seconds
bash ca/pki.sh revogar descartavel
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" -noout -text
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Repito o `curl` com o descartável e anoto a hora da primeira rejeição.
Faço outra chamada com o administrador para confirmar que ele ainda
tem acesso. O intervalo inclui a emissão da CRL, o recarregamento
e o tempo entre as chamadas.

A revogação é permanente. Se o cliente precisar acessar novamente,
emito um novo certificado com outro identificador.

**Registro.** Anoto o serial, os horários e as respostas do
descartável e do administrador. [Modelo](00-modelo.md)
