# Etapa 6 · Senhas e calibração Argon2id

O cadastro gerou um salt novo para cada senha e salvou o hash
Argon2id no formato PHC. A verificação do Argon2id foi cronometrada
em separado. Depois, o curl mediu a duração completa do login.

**Hipótese.** Uma das configurações deve se aproximar dos 250 ms da
ficha. Cadastros com a mesma senha devem produzir hashes diferentes.

```mermaid
flowchart LR
    S["Senha sintética"] --> H["Argon2id · t, m, p"]
    A["Salt aleatório"] --> H
    H --> P["PHC · tipo, versão, parâmetros, salt e hash"]
    P --> D["SQLite"]
    D --> V["verify no login"]
    S --> V
```

`t` controla as iterações, `m` é memória em KiB e `p` é paralelismo.
A ficha usa duas threads e limita a memória a 128 MiB. O calibrador sonda
quatro valores de memória e mede pelo menos 20 verificações de cada um dos
oito pares candidatos de memória e iterações. A seleção usa a mediana
mais próxima de 250 ms entre eles. O tempo HTTP inclui outras etapas do
login. Compare o benchmark e o tempo completo separadamente no caderno.

```bash
uv run --locked python -m app.calibrar
uv run --locked python -m unittest discover -s tests -k mesma_senha -v
```

Com o Nginx e a aplicação em execução, foram medidos vinte logins
completos. O tempo incluiu a conexão TLS e a resposta HTTP.

```bash
bash servidor/medir_login.sh
```

O script cadastra uma conta sintética por execução. A tabela registra a
duração total do curl em segundos. Converta para milissegundos e compare
a mediana HTTP com a mediana da verificação Argon2id.

Na primeira configuração, `--gravar` cria `app.env`. Para recalibrar,
rode sem `--gravar`, atualize exclusivamente `ARGON_T`, `ARGON_M` e
`ARGON_P` no arquivo privado e recrie o serviço com `docker compose up
-d --force-recreate app nginx`. Valores PHC antigos continuam trazendo
seus próprios parâmetros. Use contas novas ao medir a calibração nova.
Reinicie o laboratório apontando para o mesmo volume e preserve a chave
mestra para abrir os arquivos já guardados.

## Resultado da calibração

| t | m (MiB) | p | Repetições | Mediana em ms |
| --- | --- | --- | --- | --- |
| 1 | 32 | 2 | 20 | 286,04 |
| 2 | 32 | 2 | 20 | 276,84 |
| **1** | **64** | **2** | **20** | **233,18** |
| 2 | 64 | 2 | 20 | 335,89 |
| 1 | 96 | 2 | 20 | 388,79 |
| 2 | 96 | 2 | 20 | 503,54 |
| 1 | 128 | 2 | 20 | 422,43 |
| 2 | 128 | 2 | 20 | 656,36 |

A mediana mais próxima de 250 ms foi **233,18 ms**, com uma
iteração, 64 MiB e duas threads. Dois cadastros com a mesma senha
sintética produziram hashes Argon2id diferentes.

## Resultado do login por HTTPS

Após a recalibração, os 20 logins completos tiveram mediana
de **274,16 ms**, com mínimo de 178,24 ms e máximo de 894,94 ms.
Antes da recalibração, a mediana do login havia sido 409,70 ms.
[Ambiente e condições da medição](verificacoes-adicionais.md)
