# Etapa 3 · Identidade do servidor e do cliente

A emissão do servidor usou os três SANs da ficha. Para o mTLS,
o pedido do cliente foi assinado pela intermediária. Cada lado
apresentou seu certificado durante a negociação TLS.

**Hipótese.** Os três nomes devem passar na verificação HTTPS e
o certificado pessoal deve passar na verificação para uso como cliente.

```mermaid
sequenceDiagram
    participant C as Máquina do administrador
    participant I as CA intermediária
    participant N as Nginx
    C->>C: Gera chave RSA 2048 e CSR
    C->>I: Envia a CSR pública
    I-->>C: Entrega certificado clientAuth
    C->>C: Exporta PKCS#12 com senha
    C->>N: TLS com certificado de cliente
    N->>N: Valida cadeia, uso e revogação
```

O pedido é criado no diretório do cliente, e só a CSR pública
é enviada à CA. Neste cofre,
os certificados emitidos com `clientAuth` servem aos administradores
do laboratório e ao teste com um certificado descartável.

```bash
bash ca/pki.sh pedido admin
bash ca/pki.sh emitir admin "$TLS_ESTADO/clientes/admin/cliente.csr.pem"
bash ca/pki.sh exportar admin "$TLS_ESTADO/pki/emitidos/admin.cert.pem" \
  "$TLS_ESTADO/pki/servidor/confianca-clientes.pem"
```

Os dois últimos caminhos mostram o caso de uma máquina só. Com máquinas
separadas, leve de volta o certificado público e a cadeia pública. O
`cliente.p12` inclui a chave do usuário, o certificado e a cadeia
intermediária. Guarde-o no cliente com sua senha de exportação.

### Cliente e CA em máquinas separadas

Em cada máquina, defina `TLS_ESTADO` com o diretório privado daquela
máquina e execute os comandos a partir da raiz do repositório.

1. No cliente, execute `bash ca/pki.sh pedido admin`. Transfira o arquivo
   `cliente.csr.pem` indicado na saída. A chave privada cifrada
   `cliente.key.pem` fica com o cliente.
2. Na máquina da CA, coloque a CSR recebida em
   `$TLS_ESTADO/entradas-publicas/admin.csr.pem`, execute o comando
   abaixo e devolva os três arquivos públicos indicados.

   ```bash
   bash ca/pki.sh emitir admin "$TLS_ESTADO/entradas-publicas/admin.csr.pem"
   ```

   Entregue `pki/emitidos/admin.cert.pem`,
   `pki/servidor/confianca-clientes.pem` e `pki/raiz.pem`.
3. De volta ao cliente, guarde os três arquivos recebidos junto à
   CSR. Use as mesmas cópias públicas para montar o PKCS#12 e
   instalar a raiz no navegador de teste.

   ```bash
   pasta="$TLS_ESTADO/clientes/admin"
   bash ca/pki.sh exportar admin "$pasta/admin.cert.pem" "$pasta/confianca-clientes.pem"
   ```

### Verificação pública dos certificados

```bash
for nome in cofre api admin; do
  openssl verify -x509_strict -purpose sslserver \
    -verify_hostname "$nome.juridico-lima.lab" \
    -CAfile "$TLS_ESTADO/pki/raiz.pem" \
    -untrusted "$TLS_ESTADO/pki/intermediaria.pem" "$TLS_ESTADO/pki/https.cert.pem"
done
openssl x509 -in "$TLS_ESTADO/pki/https.cert.pem" -noout -dates -ext subjectAltName,extendedKeyUsage
openssl verify -x509_strict -purpose sslclient -CAfile "$TLS_ESTADO/pki/raiz.pem" \
  -untrusted "$TLS_ESTADO/pki/intermediaria.pem" "$TLS_ESTADO/pki/emitidos/admin.cert.pem"
```

O arquivo `cadeia-https.pem` entrega primeiro o certificado HTTPS e depois
a intermediária. A raiz é instalada como âncora de confiança no cliente.
Os perfis das folhas habilitam `serverAuth` para HTTPS e `clientAuth` para mTLS.

## Registro de execução

| Campo | Registro |
| --- | --- |
| Etapa | 3 · Certificados do servidor e do cliente (mTLS) |
| Data, hora e fuso | 10/12/2026 16:05 (UTC-04) |
| Autor e máquina | gitvinidev · Linux 7.0.0-44, Intel Core 5 120U, OpenSSL 3.0.13 |
| Hipótese antes do teste | O certificado do servidor será RSA 2048, 1 ano, serverAuth e com os três SANs da ficha, passando no `openssl verify` para os três nomes; um nome fora dos SANs será rejeitado. O certificado do cliente admin será RSA 2048, 6 meses, clientAuth, e passará na verificação como cliente (e falhará como servidor). |
| Comandos executados | `openssl x509 -in "$TLS_ESTADO/pki/https.cert.pem" -noout -subject -issuer -dates` · `... -text \| grep "Public-Key"` · `... -ext subjectAltName,extendedKeyUsage,basicConstraints` · laço `openssl verify -x509_strict -purpose sslserver -verify_hostname "$nome.juridico-lima.lab" -CAfile raiz.pem -untrusted intermediaria.pem https.cert.pem` para cofre, api e admin · o mesmo com `www.juridico-lima.lab` · `grep -c "BEGIN CERTIFICATE" cadeia-https.pem` · `openssl crl2pkcs7 -nocrl -certfile cadeia-https.pem \| openssl pkcs7 -print_certs -noout` · `bash ca/pki.sh pedido admin` · `bash ca/pki.sh emitir admin "$TLS_ESTADO/clientes/admin/cliente.csr.pem"` · `bash ca/pki.sh exportar admin "$TLS_ESTADO/pki/emitidos/admin.cert.pem" "$TLS_ESTADO/pki/servidor/confianca-clientes.pem"` · `openssl x509` (subject, dates, Public-Key, extendedKeyUsage) em `admin.cert.pem` · `openssl verify ... -purpose sslclient` e `-purpose sslserver` em `admin.cert.pem` · `ls -l "$TLS_ESTADO/clientes/admin/"` · `openssl pkcs12 -in cliente.p12 -noout -info` |
| Saída sanitizada | Servidor: `subject=CN = cofre.juridico-lima.lab`, `issuer=CN = Intermediaria Juridico Lima Ficha 02`, `notBefore=Dec 10 19:38:27 2026 GMT`, `notAfter=Dec 10 19:38:27 2027 GMT`, `Public-Key: (2048 bit)`, `CA:FALSE` (critical), `TLS Web Server Authentication`, `DNS:cofre.juridico-lima.lab, DNS:api.juridico-lima.lab, DNS:admin.juridico-lima.lab`. Verify nos 3 nomes: `OK` ×3. `www.juridico-lima.lab`: `error 62 at 0 depth lookup: hostname mismatch`. Cadeia: 2 certificados (servidor → intermediária). Cliente: `CSR pública: .../clientes/admin/cliente.csr.pem`; emissão `Signature ok`, `certified until Jun 10 20:22:30 2027 GMT (182 days)`; `subject=CN = admin`, `Public-Key: (2048 bit)`, `TLS Web Client Authentication`; verify sslclient `OK`; verify sslserver `error 26 at 0 depth lookup: unsuitable certificate purpose`. Arquivos do cliente com `-rw-------`. PKCS#12: `MAC: sha256`, `PBES2, PBKDF2, AES-256-CBC`, 3 Certificate bags (admin, intermediária, raiz) e `Shrouded Keybag` (chave cifrada). |
| Conclusão | Hipótese confirmada. A cadeia servidor → intermediária → raiz valida para os três SANs da ficha e rejeita nome fora deles. A chave do cliente foi gerada no diretório do cliente e só a CSR foi entregue à CA. O EKU separa os papéis: o certificado do admin vale como cliente e é recusado como servidor. O `.p12` protege chave e certificados com senha (senhas não registradas). |
| Correção e reteste | Não se aplica. (Um `-ext` digitado sem valor gerou `Option -ext needs a value`; repetido com o valor correto.) |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Etapa | 3 · Certificados do servidor e do cliente (mTLS) |
| Data, hora e fuso | 09/12/2026 14:24 (UTC-04) |
| Autor e máquina | Lucas Taveira de Lima · Linux 7.3.4-1-cachyos, Intel Core i5-7200U, OpenSSL 4.1.0 |
| Hipótese antes do teste | Os três nomes da ficha devem passar na verificação HTTPS. O certificado `lucas` deve validar para `sslclient` e liberar o `/admin` com o `.p12`. |
| Comandos executados | `bash ca/pki.sh pedido lucas` · `bash ca/pki.sh emitir lucas "$TLS_ESTADO/clientes/lucas/cliente.csr.pem"` · `bash ca/pki.sh exportar lucas "$TLS_ESTADO/pki/emitidos/lucas.cert.pem" "$TLS_ESTADO/pki/servidor/confianca-clientes.pem"` · `openssl verify -x509_strict -purpose sslserver -verify_hostname "$nome.juridico-lima.lab" -CAfile "$TLS_ESTADO/pki/raiz.pem" -untrusted "$TLS_ESTADO/pki/intermediaria.pem" "$TLS_ESTADO/pki/https.cert.pem"` para `cofre`, `api` e `admin` · `openssl verify -x509_strict -purpose sslclient -CAfile "$TLS_ESTADO/pki/raiz.pem" -untrusted "$TLS_ESTADO/pki/intermediaria.pem" "$TLS_ESTADO/pki/emitidos/lucas.cert.pem"` |
| Saída sanitizada | O pedido gerou `cliente.csr.pem`. A intermediária retornou `Signature ok` e `Database updated` para `CN=lucas`, com validade de `2026-12-09T14:24:54Z` a `2027-06-09T14:24:54Z` (182 dias). A conferência do arquivo mostrou `cliente.p12` gravado em `2026-12-09T10:26:03-04:00`, com permissão `600`. O OpenSSL retornou `https.cert.pem: OK` para `cofre.juridico-lima.lab`, `api.juridico-lima.lab` e `admin.juridico-lima.lab`, e `lucas.cert.pem: OK` para `sslclient`. |
| Conclusão | Os três nomes da ficha passaram na verificação do certificado do servidor. Meu certificado validou como cliente e o Nginx respondeu `200 OK` em `/admin` quando usei o `.p12`. |
| Correção e reteste | O [reteste do mTLS](05-servidor.md#lucas-taveira-de-lima) confirmou o acesso com o `.p12`. |
