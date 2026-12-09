# Falha 5 · Hash rápido e sem salt

MD5 e SHA-256 são hashes de propósito geral. Na verificação de senhas,
o custo de execução baixo facilita muitas tentativas. O salt aleatório
separa o resultado de cada cadastro mesmo quando duas senhas são iguais.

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

**Correção e reteste.** Use o Argon2id calibrado e verifique dois cadastros
com a mesma senha sintética usando a [etapa 06](06-login.md).

```bash
uv run --locked python tests/comparar_hashes.py --iteracoes 2 --memoria 64
```

Use o valor calibrado de `t` e a memória em MiB da sua máquina. O comando
mede verificações por segundo com uma única entrada sintética fixa.
Ele calcula todos os valores de referência em memória. A taxa compara
o custo dos algoritmos no hardware usado e não mede uma busca por senha.

**Registro.** Anote os parâmetros PHC e as medianas no [modelo](00-modelo.md),
com os hashes mascarados se forem copiados.
