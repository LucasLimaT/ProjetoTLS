# Falha 3 · Certificado de cliente revogado

O teste usou dois certificados. Um descartável foi revogado
e o do administrador ficou como controle do acesso a `/admin`.

**Hipótese.** O cliente descartável começa com acesso e perde a autorização
depois que o Nginx carrega a CRL que contém seu serial.

O PKCS#12 do descartável foi usado no curl antes e depois da
revogação. O tempo foi contado do início da revogação até a
primeira recusa em uma conexão nova.
[Emissão](03-certificados.md) · [Teste com curl](05-servidor.md)

```bash
openssl x509 -in "$TLS_ESTADO/pki/emitidos/descartavel.cert.pem" -noout -serial
date --iso-8601=seconds
bash ca/pki.sh revogar descartavel
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" -noout -text
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

## Resultado

| Certificado | Antes da revogação | Após recarregar o Nginx |
| --- | --- | --- |
| Descartável, serial `1002` | HTTP 200 | HTTP 400 |
| Administrador | HTTP 200 | HTTP 200 |

A primeira recusa levou **2,05 s** nessa execução. O tempo inclui a
publicação da CRL, o recarregamento e o intervalo entre as chamadas.
Em outro teste, com o cliente e a CA em diretórios separados,
o mesmo procedimento levou **1,71 s** até a rejeição.
[Resultados das duas execuções](verificacoes-adicionais.md)

A revogação tornou aquele certificado inutilizável para o acesso
administrativo. Para devolver o acesso, é preciso emitir outro
certificado com um identificador distinto.
