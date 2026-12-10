# Etapa 1 · Ambiente e ficha

Começo conferindo a Ficha 02, antes de emitir os certificados.
Deixo o código no Git e guardo os certificados privados, as chaves
e a configuração no diretório de estado local.

```mermaid
flowchart LR
    PDF["Ficha 02 do PDF"] --> G["Git · ca, servidor, app, caderno"]
    G --> E["OpenSSL, uv e Docker"]
    E --> L["Estado privado externo ao Git"]
```

Anoto os parâmetros da ficha, o sistema operacional e as versões
das ferramentas. [Tabela de parâmetros](../README.md)

```bash
openssl version
uv --version
docker compose version
git status --short
git check-ignore exemplo.key exemplo.p12 .env
```

Rodo os comandos Git na raiz do repositório. Antes de adicionar
arquivos, procuro os três nomes fictícios na saída de `git check-ignore`.
Deixo a calibração dos parâmetros que dependem da máquina para a etapa 6.

## Opção em máquina virtual

Se usar uma VM Linux, rodo o Docker e o navegador dentro dela. Copio o
repositório e crio o `TLS_ESTADO` privado na própria VM. Configuro os
nomes da ficha e importo a CA no navegador da VM, que acessa o cofre
pelo loopback do convidado. [Instruções de execução](../README.md)

Depois de salvar a versão estável no Git, faço um snapshot com a VM
desligada e uso uma cópia isolada para cada experimento. Guardo o disco
virtual e os snapshots em `.local/` ou fora do repositório, pois podem
conter as chaves. Na calibração, anoto as vCPUs, a memória da VM e a CPU
física.
[Snapshots do libvirt](https://libvirt.org/formatsnapshot.html)

Na prova de perda de armazenamento, anoto qual volume representa o
disco perdido e de onde vem a chave mestra. Se ela estiver no mesmo
disco virtual que o banco, a cópia pode levar os dois.

**Minha hipótese.** Com o estado privado fora do Git, os comandos
do projeto deixam senhas e chaves fora dos arquivos versionados.

**Registro.** Anoto a data, a máquina e as saídas. [Modelo](00-modelo.md)
