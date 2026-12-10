# Falha 6 · Nonce reutilizado em AEAD

O teste acompanhou os nonces usados para cifrar o conteúdo e
proteger a DEK. No AES-GCM, repetir o par chave e nonce pode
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

## Resultado

Os dois uploads do mesmo arquivo usaram quatro nonces distintos,
dois para o conteúdo e dois para as DEKs. A alteração de um byte
no pacote fez o download retornar **HTTP 409**.
[Teste de armazenamento](08-dados.md)

A demonstração de XOR com reutilização real do par chave e nonce
ficou pendente. A expressão acima descreve a hipótese dessa falha.
