# Falha 4 · Protocolo antigo ou suíte fraca

Testo versão, grupo e suíte separadamente para saber qual escolha
levou à rejeição. A configuração do servidor segue o perfil da ficha.

**Minha hipótese.** Espero que o servidor recuse clientes limitados
a TLS 1.0, 1.1 ou 1.2. No TLS 1.3, espero também a recusa de
ChaCha20 e secp256r1, que estão fora desta ficha.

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

**Correção e reteste.** Volto à configuração da ficha. Comparo a
saída do `testssl.sh` com a tabela e uso o OpenSSL para conferir
os grupos. Para registrar uma recusa, procuro um alerta TLS do
servidor. Também verifico se o endereço e a porta estão acessíveis.
[Configuração do servidor](05-servidor.md)

**Registro.** Anoto versões, comandos, alertas e conexões aceitas.
[Modelo](00-modelo.md)
