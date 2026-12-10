# Falha 4 · Protocolo antigo ou suíte fraca

A checagem do servidor estável variou uma opção por vez. Assim foi
possível identificar a recusa por versão, grupo ou suíte.

**Hipótese.** Nenhum cliente restrito ao TLS 1.0, 1.1 ou 1.2 negocia
com o perfil da ficha. A suíte ChaCha20 e o grupo secp256r1 também são
recusados no TLS 1.3 deste laboratório.

```bash
bash servidor/verificar.sh
```

## Registro de execução

Pendente: falha ainda não executada no ambiente da equipe.
