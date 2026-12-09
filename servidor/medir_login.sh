#!/usr/bin/env bash
# Mede vinte logins HTTPS válidos na instância local da Ficha 02.
# Cadastra uma conta sintética aleatória, usa a raiz privada na conexão
# e imprime as durações totais do curl. O intervalo respeita o Nginx.

set -euo pipefail
dominio=cofre.juridico-lima.lab
raiz="${TLS_ESTADO:?Defina TLS_ESTADO.}/pki/raiz.pem"
web=(curl --noproxy '*' --silent --show-error --fail --max-time 10 --cacert "$raiz"
    --resolve "$dominio:8443:127.0.0.1")
conta="medicao-$(openssl rand -hex 6)"
senha=$(openssl rand -hex 16)
dados=$(printf '{"usuario":"%s","senha":"%s"}' "$conta" "$senha")

printf '%s' "$dados" | "${web[@]}" --json @- --output /dev/null "https://$dominio:8443/cadastro"
printf 'rodada,tempo_total_segundos\n'
for rodada in {1..20}; do
    sleep 0.55                                                   # Evita o limite de duas requisições por segundo.
    printf '%s' "$dados" | "${web[@]}" --json @- --output /dev/null \
        --write-out "$rodada,%{time_total}\n" "https://$dominio:8443/login"
done
