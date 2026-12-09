# Falha 4 · Protocolo antigo ou suíte fraca

A negociação TLS depende de versão, grupo e suíte. O perfil da ficha
restringe as opções aceitas pelo servidor. As sondagens isolam uma
escolha por vez para identificar a origem de uma rejeição.

**Hipótese.** Nenhum cliente restrito ao TLS 1.0, 1.1 ou 1.2 negocia
com o perfil da ficha. A suíte ChaCha20 e o grupo secp256r1 também são
recusados no TLS 1.3 deste laboratório.

| O que o cliente oferece | Resultado previsto |
| --- | --- |
| TLS 1.3, X25519, AES-128-GCM | Aceito |
| TLS 1.3, secp384r1, AES-256-GCM | Aceito |
| TLS 1.0, 1.1 ou 1.2 | Alerta TLS |
| TLS 1.3 só com ChaCha20 | Alerta TLS |
| TLS 1.3 só com secp256r1 | Alerta TLS |

```bash
bash servidor/verificar.sh
```

**Correção e reteste.** Use a configuração de referência da
[etapa 05](05-servidor.md). Compare a lista de versões e cifras do
`testssl.sh` com a tabela e use as sondagens OpenSSL para os grupos.
Uma evidência de recusa mostra que a conexão chegou ao servidor e
recebeu um alerta TLS. Erro de DNS ou porta indisponível mede outra coisa.

**Registro.** Anote versões, comandos, alertas e controles no [modelo](00-modelo.md).
