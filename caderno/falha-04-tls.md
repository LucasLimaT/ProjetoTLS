# Falha 4 · Protocolo antigo ou suíte fraca

A checagem do servidor estável variou uma opção por vez. Assim foi
possível identificar a recusa por versão, grupo ou suíte.

**Hipótese.** Nenhum cliente restrito ao TLS 1.0, 1.1 ou 1.2 negocia
com o perfil da ficha. A suíte ChaCha20 e o grupo secp256r1 também são
recusados no TLS 1.3 deste laboratório.

```bash
bash servidor/verificar.sh
```

## Resultado

| O que o cliente ofereceu | Resultado observado |
| --- | --- |
| TLS 1.3, X25519, AES-128-GCM | Aceito |
| TLS 1.3, secp384r1, AES-256-GCM | Aceito |
| TLS 1.0, 1.1 ou 1.2 | Alerta TLS |
| TLS 1.3 só com ChaCha20 | Alerta TLS |
| TLS 1.3 só com secp256r1 | Alerta TLS |

As versões antigas receberam um alerta de versão do protocolo.
O `testssl.sh` listou TLS 1.3 e apenas as duas suítes da ficha.
[Configuração verificada](05-servidor.md)

A comparação com um servidor que aceitasse protocolo antigo
e a varredura depois da remoção desse perfil ficaram pendentes.
