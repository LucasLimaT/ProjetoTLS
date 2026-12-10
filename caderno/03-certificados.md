# Etapa 3 · Identidade do servidor e do cliente

Nesta etapa confiro as duas identidades. No HTTPS, verifico o nome do
servidor pelos SANs. No mTLS, o servidor também verifica o certificado
de cliente. Cada lado prova que tem a própria chave privada durante o TLS.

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

Faço o pedido na máquina do cliente. Quando uso máquinas separadas,
envio à CA só a CSR pública indicada na saída do comando. No emissor,
confiro a identidade da pessoa antes de assinar o pedido. Neste cofre,
os certificados com `clientAuth` são para os administradores do
laboratório ou para o teste descartável.

```bash
bash ca/pki.sh pedido admin
bash ca/pki.sh emitir admin "$TLS_ESTADO/clientes/admin/cliente.csr.pem"
bash ca/pki.sh exportar admin "$TLS_ESTADO/pki/emitidos/admin.cert.pem" \
  "$TLS_ESTADO/pki/servidor/confianca-clientes.pem"
```

Os comandos acima usam os caminhos de uma única máquina. Com máquinas
separadas, levo de volta o material público. Guardo no cliente o
`cliente.p12` protegido com senha, pois ele inclui a chave privada,
o certificado e a cadeia intermediária.

### Cliente e CA em máquinas separadas

Defino `TLS_ESTADO` com o diretório privado de cada máquina e rodo
os comandos na raiz do repositório.

1. No cliente, rodo `bash ca/pki.sh pedido admin`. Transfiro o arquivo
   `cliente.csr.pem` indicado na saída. A chave privada cifrada
   `cliente.key.pem` fica com o cliente.
2. Na máquina da CA, guardo a CSR recebida em
   `$TLS_ESTADO/entradas-publicas/admin.csr.pem` e faço a emissão.

   ```bash
   bash ca/pki.sh emitir admin "$TLS_ESTADO/entradas-publicas/admin.csr.pem"
   ```

   Devolvo `pki/emitidos/admin.cert.pem`,
   `pki/servidor/confianca-clientes.pem` e `pki/raiz.pem`.
3. De volta ao cliente, guardo os três arquivos junto à CSR. Com
   essas cópias, monto o PKCS#12 e instalo a raiz no navegador de teste.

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

**Minha hipótese.** Os três nomes da ficha passam na verificação HTTPS.
O certificado pessoal passa na verificação para uso como cliente.

**Registro.** Anoto os SANs, as datas e o resultado de cada verificação. [Modelo](00-modelo.md)
