# Etapa 6 · Senhas e calibração Argon2id

Quero medir o custo de verificar uma senha no cofre. O cadastro gera
um salt novo e salva o hash Argon2id em formato PHC. No login, a
biblioteca usa o salt e os parâmetros desse hash para verificar a senha.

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
oito pares candidatos de memória e iterações. Escolho a configuração
com mediana mais próxima de 250 ms. No caderno, anoto o tempo do
Argon2id e o tempo completo do login HTTP em campos separados.

```bash
uv run --locked python -m app.calibrar
uv run --locked python -m unittest discover -s tests -k mesma_senha -v
```

Com o Nginx e a aplicação rodando, meço vinte logins completos.
Essa duração inclui a conexão TLS e a resposta HTTP.

```bash
bash servidor/medir_login.sh
```

O script cadastra uma conta sintética por execução e mede a duração
total do curl em segundos. Converto os valores para milissegundos e
comparo a mediana do login com a mediana da verificação Argon2id.

Na primeira configuração, uso `--gravar` para criar `app.env`.
Quando recalibro, rodo sem essa opção e atualizo apenas `ARGON_T`,
`ARGON_M` e `ARGON_P` no arquivo privado. Recrio os serviços com
`docker compose up -d --force-recreate app nginx`.

Uso contas novas para medir os novos valores. Os hashes PHC antigos
carregam seus próprios parâmetros. Preservo o volume e a chave mestra
para abrir os arquivos já guardados.

**Minha hipótese.** Espero encontrar uma combinação próxima da meta.
Duas contas com a mesma senha sintética devem ter hashes diferentes.

**Registro.** Preencho a tabela com as medições da minha máquina e
anoto o hardware e as condições do teste. [Modelo](00-modelo.md)

| t | m (MiB) | p | Repetições | Mediana em ms |
| --- | --- | --- | --- | --- |
| | | 2 | ≥ 20 | |
