# Etapa 1 · Ambiente e ficha

A preparação fixa os parâmetros do laboratório antes da emissão das chaves.
O código fica no Git e os certificados privados, as chaves e a configuração
gerada ficam no diretório de estado local.

```mermaid
flowchart LR
    PDF["Ficha 02 do PDF"] --> G["Git · ca, servidor, app, caderno"]
    G --> E["OpenSSL, uv e Docker"]
    E --> L["Estado privado externo ao Git"]
```

Registre a tabela de parâmetros do [README](../README.md), o sistema
operacional e as versões observadas.

```bash
openssl version
uv --version
docker compose version
git status --short
git check-ignore exemplo.key exemplo.p12 .env
```

Execute os comandos Git na raiz do repositório. Inspecione a lista de arquivos
antes de adicionar alterações ao Git. A saída de `git check-ignore` deve
listar os três nomes fictícios. A ficha 02 fixa o ambiente lógico e o
benchmark da etapa 6 determina os parâmetros que dependem da máquina.

## Opção em máquina virtual

Use uma VM Linux com navegador para rodar o Docker e executar as
verificações no mesmo sistema convidado. Copie o repositório para a VM,
crie o `TLS_ESTADO` privado dentro dela e siga o [README](../README.md).
Configure os nomes da ficha e importe a CA no navegador da VM. As portas
do exemplo usam o loopback do convidado, e o navegador da VM acessa esses
endereços diretamente.

Ao concluir a construção e registrar a revisão estável no Git, faça um
snapshot com a VM desligada. Use uma cópia isolada para cada experimento
da dupla. Guarde o disco virtual e os snapshots em `.local/` ou fora
do repositório, pois eles podem conter as chaves do laboratório.
Registre vCPUs, memória da VM e CPU física ao medir o Argon2id.
[Snapshots do libvirt](https://libvirt.org/formatsnapshot.html)

O disco virtual ajuda a delimitar a prova de perda de armazenamento.
Guardar a chave mestra no mesmo disco virtual que o banco permite que uma
cópia desse disco inclua os dois. Descreva de onde o servidor obtém a chave
e qual volume a dupla está tratando como o disco perdido.

**Hipótese sugerida.** A organização do Git e a localização do estado privado
evitam que a execução normal introduza chaves ou senhas na área versionada.

**Registro.** Preencha a data, a máquina e as saídas conforme o [modelo](00-modelo.md).
