# Falha 6 · Nonce reutilizado em AEAD

O experimento fixa o nonce em uma cópia de `app/seguranca.py` e cifra
dois textos conhecidos com a mesma chave. No AES-GCM, repetir o par chave e nonce pode
comprometer a confidencialidade e a autenticação.

```mermaid
flowchart LR
    D["DEK do upload"] --> G["AES-GCM do conteúdo"]
    N1["Nonce do conteúdo"] --> G
    M["Chave mestra"] --> E["AES-GCM que protege a DEK"]
    N2["Novo nonce do envelope"] --> E
```

**Hipótese.** Reutilizar a máscara das duas mensagens faz o XOR entre os
cifrados cancelar a máscara e revelar uma relação entre os textos. Fixar
só o nonce com chaves diferentes não produz a mesma condição. O risco
também vale para o uso repetido da chave mestra.

```text
C₁ = P₁ ⊕ S     C₂ = P₂ ⊕ S
C₁ ⊕ C₂ = P₁ ⊕ P₂, porque S ⊕ S = 0
```

## Registro de execução

| Campo | Registro |
| --- | --- |
| Falha | 6 · Nonce reutilizado no AEAD |
| Data, hora e fuso | 11/12/2026 06:39 (UTC-04) |
| Autor e máquina | gitvinidev · Intel Core 5 120U, Linux 7.0.0-44, Python 3.12.3, cryptography 51.0.1 |
| Hipótese antes do teste | Com a mesma chave e o nonce fixo, o XOR dos cifrados será igual ao dos textos claros, e P2 será recuperado a partir de c1, c2 e P1, sem a chave. Com nonce aleatório, isso deixa de funcionar. |
| Comandos executados | cópia de `app/seguranca.py` com `nonce = b"\x00" * TAMANHO_NONCE` (via `sed`) · `PYTHONPATH=".:$F" uv run --locked python "$F/xor.py" falha` · `PYTHONPATH=".:$F" uv run --locked python "$F/xor.py" correto` |
| Textos conhecidos | P1 = `Pagar R$ 100,00 para Ana Souza` · P2 = `Senha do cofre: sintetica-4821` (30 bytes cada, sintéticos) |
| Conclusão | Hipótese confirmada. Com chave e nonce repetidos, a sequência gerada pelo AES-GCM se cancelou no XOR, e P2 foi lido sem a chave, conhecendo apenas P1 e os dois cifrados. |
| Correção e reteste | Correção: `app/seguranca.py` original, com `secrets.token_bytes(12)` a cada cifragem. Reteste: nonces distintos, XOR dos cifrados diferente do XOR dos textos claros e P2 não recuperado. |

| Item | Nonce fixo (falha) | Nonce aleatório (reteste) |
| --- | --- | --- |
| Nonce 1 | `000000000000000000000000` | `6c1705825c065774e7043645` |
| Nonce 2 | `000000000000000000000000` | `ccfd0bce43c940f88044deb8` |
| XOR dos cifrados | `030409091300364b00525f565e550a0003081c1545350702417e5b4d4850` | `72597e35b8bc20c0904a0975f81cec690fa26f6144d148cc59b6caf077da` |
| XOR dos textos claros | `030409091300364b00525f565e550a0003081c1545350702417e5b4d4850` | `030409091300364b00525f565e550a0003081c1545350702417e5b4d4850` |
| São iguais? | **Sim** | Não |
| P2 recuperado | `Senha do cofre: sintetica-4821` | Bytes sem sentido |

### Lucas Taveira de Lima

| Campo | Registro |
| --- | --- |
| Falha | 6 · Nonce reutilizado em AEAD (verificação de integridade) |
| Data, hora e fuso | 10/12/2026 (UTC-04:00, horário de execução não anotado). |
| Autor e máquina | Lucas Taveira de Lima · Intel Core i5-7200U, Linux 7.3.4-1-cachyos, Python 3.14.10. |
| Hipótese antes do teste | Dois uploads do mesmo arquivo devem usar nonces distintos. A adulteração dos bytes cifrados deve impedir o download. |
| Comandos executados | `uv run --locked python -m unittest discover -s tests -k arquivo_cifrado -v`. |
| Saída sanitizada | `test_arquivo_cifrado_rejeita_adulteracao` → `ok`. `Ran 1 test in 0.649s`. |
| Conclusão | O teste confirmou nonces distintos e recusa do download após a adulteração do cifrado. |
| Correção e reteste | Não se aplica. A rodada registrada verificou o comportamento protegido. |
| Evidências | [Print do teste](img/falha06-lucas-integridade.png). |
