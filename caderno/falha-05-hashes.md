# Falha 5 · Hash rápido e sem salt

Comparo o custo de verificar uma senha sintética com MD5, SHA-256 e
Argon2id. Um hash rápido permite muitas verificações em pouco tempo.
O salt aleatório faz duas contas com senhas iguais terem hashes
diferentes.

```mermaid
flowchart LR
    S["Senhas iguais"] --> H["Hash rápido sem salt"]
    H --> R["Resultados iguais"]
    S --> A["Argon2id com salts independentes"]
    A --> D["Resultados distintos e custo por verificação"]
```

**Minha hipótese.** Espero hashes diferentes para dois cadastros com
a mesma senha. Também espero que o Argon2id custe mais tempo e
memória por verificação que os hashes rápidos.

**Correção e reteste.** Uso o Argon2id calibrado e confiro os hashes
de dois cadastros com a mesma senha sintética. [Calibração](06-login.md)

```bash
uv run --locked python tests/comparar_hashes.py --iteracoes 2 --memoria 64
```

No comando, uso o `t` e a memória em MiB que medi na minha máquina.
O teste calcula os valores de referência em memória e repete a
verificação de uma entrada sintética fixa. Uso as taxas para comparar
o custo dos algoritmos nesse mesmo hardware.

**Registro.** Anoto os parâmetros PHC e as medianas. Se copiar os
hashes, oculto o valor completo. [Modelo](00-modelo.md)
