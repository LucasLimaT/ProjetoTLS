# Falha 6 · Nonce reutilizado em AEAD

Quero entender por que cada cifragem precisa de um nonce novo para
a mesma chave. No AES-GCM, repetir o par chave e nonce faz a máscara
do texto se repetir e pode comprometer a confidencialidade e a
autenticação.

```mermaid
flowchart LR
    D["DEK do upload"] --> G["AES-GCM do conteúdo"]
    N1["Nonce do conteúdo"] --> G
    M["Chave mestra"] --> E["AES-GCM que protege a DEK"]
    N2["Novo nonce do envelope"] --> E
```

**Minha hipótese.** Se as duas mensagens tiverem a mesma máscara, o XOR
entre os cifrados cancela essa máscara e revela uma relação entre os
textos. O efeito depende de repetir o par chave e nonce, inclusive
quando a chave usada é a chave mestra.

```text
C₁ = P₁ ⊕ S     C₂ = P₂ ⊕ S
C₁ ⊕ C₂ = P₁ ⊕ P₂, porque S ⊕ S = 0
```

**Correção e reteste.** Uso uma DEK por upload e um nonce aleatório
por cifragem em `app/seguranca.py`. Envio duas cópias do mesmo
arquivo e confiro os quatro nonces, os cifrados e os envelopes.
Também verifico a rejeição depois de alterar o conteúdo cifrado.
O resultado demonstra o que ocorreu nos dois uploads testados.
[Teste dos arquivos](08-dados.md)

**Registro.** Anoto o que cada nonce protege e guardo as saídas dos
testes. [Modelo](00-modelo.md)
