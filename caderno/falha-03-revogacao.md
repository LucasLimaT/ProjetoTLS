# Falha 3 · Certificado de cliente revogado

O teste usou dois certificados de administrador. O `admin-plantao`
foi revogado e o `admin` ficou como controle do acesso a `/admin`.

**Hipótese.** O cliente `admin-plantao` começa com acesso e perde a autorização
depois que o Nginx carrega a CRL que contém seu serial.

O PKCS#12 do `admin-plantao` foi usado no curl antes e depois da
revogação. O tempo foi contado do início da revogação até a
primeira recusa em uma conexão nova.
[Emissão](03-certificados.md) · [Teste com curl](05-servidor.md)

```bash
openssl x509 -in "$TLS_ESTADO/pki/emitidos/admin-plantao.cert.pem" -noout -serial
date --iso-8601=seconds
bash ca/pki.sh revogar admin-plantao
openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" -noout -text
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 3 · Certificado de cliente revogado |
| Data, hora e fuso | 11/12/2026, emissão iniciada às 05:32 e revogação às 06:08 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, OpenSSL 3.0.13; Nginx da pilha Compose |
| Hipótese antes do teste | O `admin-plantao` acessa `/admin` (200). Depois de revogado e com a CRL publicada, continua aceito até o reload do Nginx. Após o reload, é rejeitado (400 ou 403), e o `admin` principal continua com 200. |
| Comandos executados | `bash ca/pki.sh pedido admin-plantao`, `emitir` e `exportar` · (2º terminal) laço com `curl --cert-type P12 --cert "cliente.p12:****" .../admin` a cada ~0,5 s · `bash ca/pki.sh revogar admin-plantao` · `sleep 15` · `docker compose exec nginx nginx -s reload` · `openssl crl -in "$TLS_ESTADO/pki/intermediaria/lista.pem" -noout -text` · `curl` em `/admin` com o `.p12` do `admin` |
| Saída sanitizada | `serial=1005`, `subject=CN = admin-plantao`. Revogação: `Revoking Certificate 1005.` CRL: `Serial Number: 1005`, `Revocation Date: Dec 11 10:08:43 2026 GMT`, `Cessation Of Operation`. Monitor: `06:09:31.600 /admin -> 200`, `06:09:32.134 /admin -> 400`. Controle: `admin principal: HTTP 200`. |
| Conclusão | Hipótese confirmada. O certificado revogado continuou aceito por cerca de 43,5 s depois da publicação da CRL, porque o Nginx só lê a lista ao iniciar ou recarregar. Após o reload, a rejeição veio em cerca de 0,6 s, com HTTP 400. O `admin` não foi afetado. |
| Correção e reteste | Correção: carregar a nova CRL com `nginx -s reload`. Reteste: todas as tentativas seguintes do `admin-plantao` receberam 400 e o `admin` recebeu 200. Para eliminar a espera, a publicação e o reload devem ser encadeados: `bash ca/pki.sh revogar NOME && docker compose exec nginx nginx -s reload`. |

### Linha do tempo

| Instante | Evento | Desde T0 |
| --- | --- | ---: |
| 06:08:34.241 | T0 · início da revogação (inclui a digitação das senhas) | 0 s |
| 06:08:48.142 | T1 · CRL publicada | 13,90 s |
| 06:09:31.511 | T2 · reload do Nginx | 57,27 s |
| 06:09:31.600 | Última resposta 200 | 57,36 s |
| 06:09:32.134 | Primeira resposta 400 | **57,89 s** |

O tempo total entre revogar e rejeitar foi de **57,89 s**, dos quais 43,37 s
foram a espera manual entre T1 e T2 (15 s propositais e o restante até
executar o comando). A precisão é limitada pelo intervalo de ~0,5 s do monitor.

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 3 · Certificado de cliente revogado |
| Data, hora e fuso | 10/12/2026 às 13:00:39 (UTC-04:00, horário de revogação registrado na CRL). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, OpenSSL 4.1.0, Nginx 1.30.8. |
| Hipótese antes do teste | Depois da revogação e da atualização da CRL, o descartável deve ser recusado em `/admin` e o certificado `lucas` deve continuar aceito. |
| Comandos executados | `bash ca/pki.sh pedido descartavel-lucas` · emissão e exportação do PKCS#12 · `bash ca/pki.sh revogar descartavel-lucas` · consulta da CRL com `openssl crl -noout -text` · `curl` por HTTPS com os certificados descartável e de controle. |
| Saída sanitizada | A CRL registrou `serial=1002` às `17:00:39 UTC`. `CN=descartavel-lucas`: `400 The SSL certificate error`. Controle `CN=lucas`, serial `1001`: `HTTP 200` com acesso autorizado por mTLS. |
| Conclusão | O Nginx recusou o descartável revogado. O certificado de controle permaneceu válido. O print do acesso inicial mostra `HTTP 200`, mas o recorte omite a identificação do certificado. O intervalo até a recusa não foi cronometrado nesta rodada. |
| Correção e reteste | A recusa do descartável e o acesso com o certificado de controle foram conferidos após a revogação. |
| Evidências | [Acesso autorizado](img/falha03-lucas-acesso-autorizado.png) · [descartável recusado](img/falha03-lucas-revogado.png) · [controle](img/falha03-lucas-controle.png). |
