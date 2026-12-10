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

O pedido foi criado no diretório do cliente. Na verificação com
estados separados, só a CSR pública foi enviada à CA. Neste cofre,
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

## Resultado

O OpenSSL retornou `OK` nos três nomes da ficha e na verificação
do certificado de cliente para uso mTLS.

| Certificado | Chave | Início da validade | Vencimento |
| --- | --- | --- | --- |
| Servidor | RSA 2048 | 09/12/2026 | 09/12/2027 |
| Cliente | RSA 2048 | 09/12/2026 | 09/06/2027 |

O PKCS#12 ficou protegido por senha no estado do cliente. A emissão
com cliente e CA separados foi demonstrada com dois diretórios
privados na mesma máquina Linux. [Registro da execução](verificacoes-adicionais.md)
