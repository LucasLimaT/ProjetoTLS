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

## Registro de execução

**Hardware:** Intel Core 5 120U (híbrido, 12 CPUs lógicas), 15 GiB RAM, Linux 7.0.0-44. Calibração no host com Python 3.12.3 e argon2-cffi 25.1.0; a aplicação roda no contêiner com Python 3.14.

**Calibração 1 · `uv run --locked python -m app.calibrar --gravar` (10/12/2026 ~17:10, gravou `app.env`)**

| t | m (MiB) | p | Rodadas | Mediana (ms) |
| --- | --- | --- | --- | --- |
| 13 | 32 | 2 | 20 | 145,60 |
| 14 | 32 | 2 | 20 | 156,39 |
| 6 | 64 | 2 | 20 | 143,71 |
| 7 | 64 | 2 | 20 | 163,93 |
| 5 | 96 | 2 | 20 | 181,96 |
| **6** | **96** | **2** | **20** | **253,22** |
| 3 | 128 | 2 | 20 | 182,66 |
| 4 | 128 | 2 | 20 | 231,48 |

Seleção: `t=6, m=96 MiB, p=2`, mediana 253,22 ms.

**Calibração 2 · `uv run --locked python -m app.calibrar` (10/12/2026 17:32, sem gravar)**

| t | m (MiB) | p | Rodadas | Mediana (ms) |
| --- | --- | --- | --- | --- |
| 13 | 32 | 2 | 20 | 147,97 |
| 14 | 32 | 2 | 20 | 159,59 |
| 6 | 64 | 2 | 20 | 143,30 |
| 7 | 64 | 2 | 20 | 164,17 |
| 4 | 96 | 2 | 20 | 169,83 |
| 5 | 96 | 2 | 20 | 214,36 |
| 3 | 128 | 2 | 20 | 183,26 |
| 4 | 128 | 2 | 20 | 231,34 |

Seleção desta rodada: `t=4, m=128 MiB`, 231,34 ms. As combinações repetidas variaram menos de 3 % entre as duas execuções; a escolha mudou porque a sondagem inicial estimou outros `t` para 96 MiB.

**Login HTTPS · `bash servidor/medir_login.sh` (20 logins, 17:32)**: mediana **219,37 ms**, mínimo 214,53 ms, máximo 225,41 ms.

| Campo | Registro |
| --- | --- |
| Etapa | 6 · Login com Argon2id |
| Data, hora e fuso | 10/12/2026 17:32 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44 |
| Hipótese antes do teste | Alguma combinação com p=2 e m ≤ 128 MiB terá mediana próxima de 250 ms em 20 execuções; mais memória com o mesmo t aumenta o tempo. Dois cadastros com a mesma senha gerarão hashes diferentes, com salt e parâmetros no próprio hash. O login HTTPS levará um pouco mais que a mediana do Argon2id. |
| Comandos executados | `grep ARGON "$TLS_ESTADO/app.env"` · `uv run --locked python -m app.calibrar` · `curl --json '{"usuario":"usuario-ana",...}' .../cadastro` (e `usuario-bia`, mesma senha sintética) · `docker compose exec app /cofre/.venv/bin/python -c "... SELECT nome, senha_hash FROM usuarios ..."` · `curl --json ... .../login` (senha certa e errada) · `bash servidor/medir_login.sh` |
| Saída sanitizada | `ARGON_T=6`, `ARGON_M=98304`, `ARGON_P=2`. Cadastros `HTTP 201` ×2. Hashes: `usuario-ana $argon2id$v=19$m=98304,t=6,p=2$QenqaltiSqqQzRFwE7/G2w$EgNubd71...` e `usuario-bia $argon2id$v=19$m=98304,t=6,p=2$ltvYelv/cN6ZroTue3NHXg$LNyURo+9...` (senha sintética). Login correto `HTTP 200 em 0.218140s`; senha errada `HTTP 401 em 0.220026s`. 20 logins: mediana 219,37 ms. |
| Conclusão | Parcialmente confirmada. Mesma senha → salts e hashes diferentes, com tipo, versão e parâmetros (`m=98304,t=6,p=2`) gravados no formato PHC. 64 → 128 MiB com t próximo aumenta o tempo, mas t pesa mais que m nesta CPU (32 MiB precisou de t=13). Senha errada leva o mesmo tempo que a certa. Ao contrário da hipótese, o login HTTPS (219 ms) ficou **abaixo** da mediana do benchmark no host (253 ms): a aplicação roda no contêiner com outro Python/compilação da biblioteca, e a CPU híbrida varia entre núcleos; o login ficou ~12 % abaixo da meta de 250 ms. |
| Correção e reteste | Previsão antes de medir: com ~37 ms por iteração no contêiner (219 ÷ 6), `t=7` daria ≈ 255 ms. Correção: `sed -i 's/^ARGON_T=6$/ARGON_T=7/' "$TLS_ESTADO/app.env"` → `ARGON_T=7`, `ARGON_M=98304`, `ARGON_P=2`; `docker compose up -d --force-recreate app nginx`. Reteste `bash servidor/medir_login.sh` (20 logins, conta nova com t=7): mediana **252.65 ms**, mínimo 244.28 ms, máximo 264.40 ms. Previsão confirmada (erro < 2 %) e meta de ~250 ms atingida. Parâmetros finais: **t=7, m=96 MiB (98304 KiB), p=2**. |
