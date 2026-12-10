# Etapa 1 · Ambiente e ficha

A preparação começou pela conferência dos parâmetros da Ficha 02.
O código ficou no Git. As chaves, os certificados privados e a
configuração ficaram no diretório de estado local.

**Hipótese.** Manter o estado privado fora do repositório deve evitar
que o Git inclua as chaves e as senhas do laboratório.

```mermaid
flowchart LR
    PDF["Ficha 02 do PDF"] --> G["Git · ca, servidor, app, caderno"]
    G --> E["OpenSSL, uv e Docker"]
    E --> L["Estado privado externo ao Git"]
```

Os comandos foram executados na raiz do repositório após a conferência
da ficha. [Parâmetros da Ficha 02](../README.md)

```bash
openssl version
uv --version
docker compose version
git status --short
git check-ignore exemplo.key exemplo.p12 .env
```

## Resultado

O ambiente de referência rodou em Linux, com Intel Core i5-7200U e
quatro CPUs lógicas. A conferência identificou OpenSSL 4.1.0,
Docker Compose 5.8.0, uv 0.12.5 e Python 3.14.10.

O `git check-ignore` listou `exemplo.key`, `exemplo.p12` e `.env`.
A lista de arquivos versionados também foi conferida e não continha
chaves privadas, PKCS#12, bancos locais ou imagens da VM.
[Ambiente das medições](verificacoes-adicionais.md)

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
