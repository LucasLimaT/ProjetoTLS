# Falha 6 · Nonce reutilizado em AEAD

Nonce é um valor que deve ser único no contexto da chave. Em AES-GCM,
repetir a combinação chave e nonce repete a parte do fluxo que mascara o
texto e pode comprometer a confidencialidade e a autenticação.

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

**Correção e reteste.** Crie uma DEK por upload e use a fonte aleatória do
sistema para cada nonce em `app/seguranca.py`. O teste da
[etapa 08](08-dados.md) verifica que duas cópias do mesmo arquivo geram
cifrados e envelopes distintos, inspeciona os quatro nonces gravados e
verifica a rejeição do conteúdo alterado.
Resultados distintos são uma verificação funcional, sem provar por si só
a unicidade para todos os futuros uploads.

**Registro.** Anote o que cada nonce protege e as saídas no [modelo](00-modelo.md).
