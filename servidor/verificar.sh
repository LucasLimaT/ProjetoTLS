#!/usr/bin/env bash
# Verifica a configuração defensiva da Ficha 02 contra o Nginx no loopback.
# As sondagens validam a raiz privada, variam versão, grupo e suíte e
# verificam HSTS, a área administrativa sem certificado e a CRL por HTTP.

set -euo pipefail
raiz="${TLS_ESTADO:?Defina TLS_ESTADO.}/pki/raiz.pem"
servidor=cofre.juridico-lima.lab
url="https://$servidor:8443"
tls=(openssl s_client -connect 127.0.0.1:8443 -servername "$servidor"
    -CAfile "$raiz" -verify_hostname "$servidor" -verify_return_error -brief)

aceitar() {
    # Exige saída positiva além do código de retorno da conexão.
    local saida
    if ! saida=$(timeout 8 "${tls[@]}" "$@" </dev/null 2>&1); then
        printf '%s\n' "$saida" >&2
        return 1
    fi
    if ! [[ $saida == *"Protocol version: TLSv1.3"* && $saida == *"Verification: OK"* ]]; then
        printf '%s\n' "$saida" >&2
        return 1
    fi
    printf 'Aceito: %s\n' "$*"
}

rejeitar() {
    # Um timeout ou erro local de argumentos não demonstra rejeição pelo servidor.
    local saida codigo=0
    saida=$(timeout 8 "${tls[@]}" "$@" </dev/null 2>&1) || codigo=$?
    if (( codigo == 0 )) || [[ $saida != *"alert"* ]]; then
        printf 'Rejeição TLS não confirmada para %s\n%s\n' "$*" "$saida" >&2
        return 1
    fi
    printf 'Rejeitado: %s\n' "$*"
}

aceitar -tls1_3 -groups X25519 -ciphersuites TLS_AES_128_GCM_SHA256
aceitar -tls1_3 -groups secp384r1 -ciphersuites TLS_AES_256_GCM_SHA384
rejeitar -tls1 -cipher 'DEFAULT:@SECLEVEL=0'
rejeitar -tls1_1 -cipher 'DEFAULT:@SECLEVEL=0'
rejeitar -tls1_2
rejeitar -tls1_3 -groups secp256r1
rejeitar -tls1_3 -ciphersuites TLS_CHACHA20_POLY1305_SHA256

web=(curl --noproxy '*' --silent --show-error --max-time 8 --cacert "$raiz"
    --resolve "$servidor:8443:127.0.0.1")
cabecalhos=$("${web[@]}" --fail --dump-header - --output /dev/null "$url/")
grep -qi '^strict-transport-security: max-age=31536000' <<< "$cabecalhos"
codigo=$("${web[@]}" -o /dev/null -w '%{http_code}' "$url/admin")
[[ $codigo == 403 ]]

curl --noproxy '*' --silent --show-error --fail --max-time 8 \
    --resolve crl.juridico-lima.lab:8080:127.0.0.1 \
    http://crl.juridico-lima.lab:8080/intermediaria.crl |
    openssl crl -inform DER -CAfile "$TLS_ESTADO/pki/intermediaria.pem" -verify -noout
printf 'HSTS, /admin sem certificado e assinatura da CRL conferidos.\n'
