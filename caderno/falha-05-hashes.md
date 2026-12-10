# Falha 5 · Hash rápido e sem salt

Foram comparados MD5, SHA-256 e Argon2id verificando a mesma entrada
sintética. Também foram feitos dois cadastros com a mesma senha
para conferir o efeito do salt aleatório.

```mermaid
flowchart LR
    S["Senhas iguais"] --> H["Hash rápido sem salt"]
    H --> R["Resultados iguais"]
    S --> A["Argon2id com salts independentes"]
    A --> D["Resultados distintos e custo por verificação"]
```

**Hipótese.** Salt e custo são proteções independentes. Os sais impedem a
comparação direta de hashes entre contas com senhas iguais. O custo de
memória e tempo eleva o trabalho de verificar cada hipótese de senha.

O teste do cofre usou o Argon2id com salt aleatório. A comparação
de custo abaixo usou duas iterações, 64 MiB e duas threads no
Argon2id. [Calibração do login](06-login.md)

```bash
uv run --locked python tests/comparar_hashes.py --iteracoes 2 --memoria 64
```

## Registro de execução

Pendente: falha ainda não executada no ambiente da equipe.
