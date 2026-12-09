# Etapa 6 · Senhas e calibração Argon2id

O cadastro gera um salt novo e salva o hash Argon2id em formato PHC.
No login, a biblioteca lê os parâmetros e o salt do hash armazenado para
verificar a senha candidata. Um benchmark mede esse percurso localmente.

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

Com o Nginx e a aplicação em execução, meça também a duração de vinte
logins completos, incluindo a conexão TLS e a resposta HTTP.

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

**Hipótese sugerida.** A combinação selecionada aproxima o tempo-alvo e
duas contas com a mesma senha sintética têm hashes diferentes.

**Registro.** Use a tabela abaixo com as medições da sua máquina. Anote
hardware e condições do teste usando o [modelo](00-modelo.md).

| t | m (MiB) | p | Repetições | Mediana em ms |
| --- | --- | --- | --- | --- |
| | | 2 | ≥ 20 | |
