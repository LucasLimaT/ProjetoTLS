#!/usr/bin/env bash
# Cria a hierarquia RSA da Ficha 02 e mantém as listas de revogação.
# A raiz e a intermediária são protegidas por senha. O cliente cria sua
# própria chave e entrega só a CSR ao emissor. O servidor recebe a chave
# HTTPS e os certificados e CRLs necessários para o mTLS.
# Execute com Bash, OpenSSL e GNU coreutils em um diretório local privado.

set -euo pipefail
umask 077                                                        # Chaves e índices nascem privados.

base_ca=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repositorio=$(realpath -- "$base_ca/..")
estado=$(realpath -m -- "${TLS_ESTADO:?Defina TLS_ESTADO fora do repositório.}")

case "$estado/" in
    "$repositorio/"*) echo "Escolha um diretório de estado fora do Git." >&2; exit 1 ;;
esac

mkdir -p -- "$estado"
if [[ ! -O "$estado" || $(stat -c '%a' -- "$estado") != 700 ]]; then
    echo "TLS_ESTADO deve pertencer ao operador e ter permissões 700." >&2
    exit 1
fi

exec 9>"$estado/pki.lock"
flock --exclusive --nonblock 9                                   # Protege os índices de emissão.
export PKI="$estado/pki"
config="$base_ca/openssl.cnf"

validar_nome() {
    # Os nomes viram identificadores locais e o CN do certificado de cliente.
    if [[ ! $1 =~ ^[a-z][a-z0-9-]{2,29}$ ]]; then
        echo "Use nome de 3 a 30 caracteres minúsculos, dígitos ou hífen." >&2
        exit 1
    fi
}

dias_de_calendario() {
    # Converte o prazo da ficha em dias para a opção -days do OpenSSL.
    local prazo=$1
    local hoje mes_alvo dia ultimo_dia inicio fim
    hoje=$(date -u +%F)
    inicio=$(date -u -d "$hoje" +%s)
    mes_alvo=$(date -u -d "${hoje:0:7}-01 +$prazo" +%Y-%m)       # Soma o prazo a partir do dia 1.
    dia=$((10#${hoje:8:2}))
    ultimo_dia=$(date -u -d "$mes_alvo-01 +1 month -1 day" +%d)
    if (( dia > 10#$ultimo_dia )); then
        dia=$((10#$ultimo_dia))                                 # Limita ao último dia do mês de destino.
    fi
    fim=$(date -u -d "$(printf '%s-%02d' "$mes_alvo" "$dia")" +%s)
    printf '%s\n' "$(( (fim - inicio) / 86400 ))"
}

openssl_ca() {
    openssl ca -config "$config" -batch -notext "$@"
}

chave_rsa() {
    local bits=$1 destino=$2
    shift 2
    openssl genpkey -algorithm RSA -pkeyopt "rsa_keygen_bits:$bits" "$@" -out "$destino"
}

publicar_crl() {
    # Gera os arquivos completos antes da troca, inclusive o PEM combinado do Nginx.
    openssl_ca -name intermediaria -gencrl -out "$PKI/intermediaria/lista.tmp"
    openssl crl -in "$PKI/intermediaria/lista.tmp" -outform DER -out "$PKI/publico/intermediaria.tmp"
    cat "$PKI/intermediaria/lista.tmp" "$PKI/raiz/lista.pem" > "$PKI/servidor/revogacao.tmp"
    chmod 644 "$PKI/publico/intermediaria.tmp"
    mv -f -- "$PKI/publico/intermediaria.tmp" "$PKI/publico/intermediaria.crl"
    mv -f -- "$PKI/servidor/revogacao.tmp" "$PKI/servidor/revogacao.pem"
    mv -f -- "$PKI/intermediaria/lista.tmp" "$PKI/intermediaria/lista.pem"
}

inicializar() (
    if [[ -e "$PKI" ]]; then
        echo "Já existe uma PKI. Preserve a cadeia e use outro TLS_ESTADO para um novo laboratório." >&2
        exit 1
    fi

    # O diretório temporário só vira a PKI ativa depois de emitir toda a cadeia.
    PKI=$(mktemp -d "$estado/pki-construcao.XXXXXX")
    printf 'Preparando PKI em %s\n' "$PKI"
    local autoridade
    for autoridade in raiz intermediaria; do
        mkdir -p "$PKI/$autoridade/emitidos"
        touch "$PKI/$autoridade/index.txt"
        printf '1000\n' > "$PKI/$autoridade/serial"
        printf '1000\n' > "$PKI/$autoridade/crlnumber"
    done
    mkdir "$PKI/servidor" "$PKI/emitidos"
    mkdir -m 755 "$PKI/publico"

    chave_rsa 3072 "$PKI/raiz/ca.key.pem" -aes-256-cbc
    openssl req -new -x509 -sha256 -config "$config" -extensions extensoes_raiz \
        -key "$PKI/raiz/ca.key.pem" -subj '/CN=Raiz Juridico Lima Ficha 02' \
        -days "$(dias_de_calendario '15 years')" -out "$PKI/raiz/ca.cert.pem"

    chave_rsa 3072 "$PKI/intermediaria/ca.key.pem" -aes-256-cbc
    openssl req -new -sha256 -key "$PKI/intermediaria/ca.key.pem" \
        -subj '/CN=Intermediaria Juridico Lima Ficha 02' -out "$PKI/intermediaria/ca.csr.pem"
    openssl_ca -name raiz -extensions extensoes_intermediaria -days "$(dias_de_calendario '7 years')" \
        -in "$PKI/intermediaria/ca.csr.pem" -out "$PKI/intermediaria/ca.cert.pem"
    openssl_ca -name raiz -gencrl -out "$PKI/raiz/lista.pem"       # A CRL cobre o emissor da intermediária.

    chave_rsa 2048 "$PKI/servidor/https.key.pem"
    openssl req -new -sha256 -config "$config" -reqexts pedido_servidor \
        -key "$PKI/servidor/https.key.pem" -subj '/CN=cofre.juridico-lima.lab' -out "$PKI/https.csr.pem"

    mkdir -p -- "$base_ca/certificados"
    publicacao=$(mktemp -d "$base_ca/certificados/https.XXXXXX")
    cadeia="$publicacao/cadeia-https.pem"
    trap 'rm -f -- "$cadeia"; rmdir -- "$publicacao"' EXIT         # Limpa só a publicação desta tentativa.
    openssl_ca -name intermediaria -extensions extensoes_servidor -days "$(dias_de_calendario '1 year')" \
        -in "$PKI/https.csr.pem" -out "$cadeia"
    cp "$PKI/raiz/ca.cert.pem" "$PKI/raiz.pem"
    cp "$PKI/intermediaria/ca.cert.pem" "$PKI/intermediaria.pem"
    cat "$PKI/intermediaria.pem" >> "$cadeia"
    ln -s -- "$cadeia" "$PKI/https.cert.pem"
    ln -s -- "$cadeia" "$PKI/servidor/cadeia-https.pem"
    cat "$PKI/intermediaria.pem" "$PKI/raiz.pem" > "$PKI/servidor/confianca-clientes.pem"
    publicar_crl
    mv -T -- "$PKI" "$estado/pki"
    trap - EXIT
    printf 'Certificado HTTPS e intermediária: %s\n' "$cadeia"
)

pedido_cliente() {
    local nome=$1 cliente="$estado/clientes/$1"
    validar_nome "$nome"
    mkdir -p "$estado/clientes"
    mkdir "$cliente"                                             # Preserva chaves geradas antes.
    chave_rsa 2048 "$cliente/cliente.key.pem" -aes-256-cbc
    openssl req -new -sha256 -key "$cliente/cliente.key.pem" \
        -subj "/CN=$nome" -out "$cliente/cliente.csr.pem"
    printf 'CSR pública: %s/cliente.csr.pem\n' "$cliente"
}

emitir_cliente() {
    local nome=$1 destino="$PKI/emitidos/$1.cert.pem"
    local csr_recebida=$2
    validar_nome "$nome"
    if [[ -e "$destino" ]]; then
        echo "Já existe um certificado com esse identificador. Use um novo nome." >&2
        exit 1
    fi
    openssl_ca -name intermediaria -extensions extensoes_cliente -days "$(dias_de_calendario '6 months')" \
        -in "$csr_recebida" -subj "/CN=$nome" -out "$destino"
    printf 'Certificado público: %s\n' "$destino"
}

exportar_cliente() {
    local nome=$1 cliente="$estado/clientes/$1"
    local certificado=$2 cadeia=$3
    validar_nome "$nome"
    if [[ -e "$cliente/cliente.p12" ]]; then
        echo "Já existe um PKCS#12 para esse cliente." >&2
        exit 1
    fi
    openssl pkcs12 -export -inkey "$cliente/cliente.key.pem" -in "$certificado" \
        -certfile "$cadeia" -name "$nome" -out "$cliente/cliente.p12"  # Solicita a senha de exportação.
}

revogar_cliente() {
    validar_nome "$1"
    openssl_ca -name intermediaria -revoke "$PKI/emitidos/$1.cert.pem" -crl_reason cessationOfOperation
    publicar_crl                                                 # A revogação é definitiva nesta PKI.
}

case "${1:-}" in
    iniciar) [[ $# == 1 ]] && inicializar ;;
    pedido) [[ $# == 2 ]] && pedido_cliente "$2" ;;
    emitir) [[ $# == 3 ]] && emitir_cliente "$2" "$3" ;;
    exportar) [[ $# == 4 ]] && exportar_cliente "$2" "$3" "$4" ;;
    revogar) [[ $# == 2 ]] && revogar_cliente "$2" ;;
    atualizar-crl) [[ $# == 1 ]] && publicar_crl ;;
    *)
        printf 'Uso: %s iniciar | pedido NOME | emitir NOME CSR | exportar NOME CERT CA_PEM | revogar NOME | atualizar-crl\n' "$0" >&2
        exit 2
        ;;
esac
