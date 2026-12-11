# Falha 5 · Hash rápido e sem salt

Uma base sintética de quatro contas é guardada em MD5, SHA-256 sem sal
e Argon2id. Um script próprio percorre um dicionário gerado por ele mesmo.
Duas contas têm a mesma senha, para mostrar o efeito do sal.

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

O Argon2id usa os parâmetros do login: sete iterações, 96 MiB e duas
threads. [Calibração do login](06-login.md)

```bash
uv run --locked python tests/dicionario_sintetico.py
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 5 · Hashes MD5 ou SHA-256 sem sal |
| Data, hora e fuso | 11/12/2026 06:35 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, 12 CPUs lógicas, Linux 7.0.0-44, Python 3.12.3, argon2-cffi 25.1.0 |
| Hipótese antes do teste | Em MD5 e SHA-256 sem sal, ana e bia terão hashes idênticos e as três senhas fracas serão achadas em segundos, a centenas de milhares ou mais de tentativas por segundo. No Argon2id, todos os hashes serão diferentes e a taxa será de poucas tentativas por segundo. A senha da duda não será achada em nenhum. |
| Comandos executados | `uv run --locked python tests/dicionario_sintetico.py` |
| Saída sanitizada | Taxas e contas descobertas na tabela abaixo. MD5: ana e bia `c948535d884997350dc5...`. SHA-256: ana e bia `a23ed9bdf9fa8b1f8770...`. Argon2id: ana `GrU8ZIFawI0n...` e bia `/k0qJeJDNGWC...`. |
| Conclusão | Hipótese confirmada. Sem sal, senhas iguais geraram hashes iguais, e uma única passada serviu para todas as contas. O MD5 foi 391.825 vezes e o SHA-256 415.651 vezes mais rápido de atacar que o Argon2id. O Argon2id não protegeu as senhas muito fracas: ana e bia foram achadas, por estarem entre as primeiras palavras. A conta duda não foi achada em nenhum esquema. |
| Correção e reteste | Correção: Argon2id com sal aleatório e os parâmetros do login. Reteste: a mesma base em Argon2id gerou hashes distintos e reduziu o ataque a 4,3 tentativas/s. |

| Esquema | Tentativas | Tempo | Tentativas/s | Contas descobertas | Dicionário completo |
| --- | ---: | ---: | ---: | --- | ---: |
| MD5 sem sal | 1.000.000 | 0,60 s | 1.671.793,0 | ana, bia e caio | 0,60 s |
| SHA-256 sem sal | 1.000.000 | 0,56 s | 1.773.447,6 | ana, bia e caio | 0,56 s |
| Argon2id (t=7, m=96 MiB, p=2) | 72 | 16,87 s | 4,3 | ana e bia | 10,9 dias (estimado) |

**Limites da medição.** No Argon2id foram testadas só as 20 primeiras palavras
por conta. O caio não foi achado porque sua senha está na posição 765.432,
fora desse trecho. O tempo do dicionário completo é uma estimativa de pior
caso pela taxa medida. Ferramentas de ataque em GPU seriam muito mais rápidas
que este script em Python, sobretudo contra MD5 e SHA-256.

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 5 · Hash rápido e sem salt (verificação do Argon2id) |
| Data, hora e fuso | 10/12/2026 (UTC-04:00, horário de execução não anotado). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, Python 3.14.10. |
| Hipótese antes do teste | Duas contas com a mesma senha sintética devem gerar hashes Argon2id diferentes. |
| Comandos executados | `uv run --locked python -m unittest discover -s tests -k mesma_senha -v`. |
| Saída sanitizada | `test_mesma_senha_produz_hashes_argon2id_distintos` → `ok`. `Ran 1 test in 0.823s`. |
| Conclusão | O cadastro gerou hashes distintos para as duas contas de teste. |
| Correção e reteste | Não se aplica. A rodada registrada verificou o armazenamento com Argon2id. |
| Evidências | [Print do teste](img/falha05-lucas-argon2id.png). |
