# Verificações complementares da Ficha 02

As medições de referência foram feitas em 9 de dezembro de 2026,
em Linux com Intel Core i5-7200U e quatro CPUs lógicas. Cada
etapa do caderno traz o resultado relacionado a ela. As
evidências da dupla vêm da execução nas próprias máquinas.

## Resultado dos testes automatizados

A suíte do FastAPI terminou com **8 testes aprovados em 4,595 s**.

| Caso | Resultado observado |
| --- | --- |
| Mesma senha em dois cadastros | Hashes Argon2id distintos |
| Atributos do cookie | `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/` e expiração de 900 s |
| Sessão tentada por HTTP | Cookie retido pelo cliente e HTTP 401 |
| Assinatura alterada | HTTP 401 |
| Token vencido | HTTP 401 |
| Dados de cadastro inválidos | HTTP 422 sem expor a senha |
| Acesso ao arquivo por outro usuário | HTTP 404 |
| Cifrado adulterado | HTTP 409 sem entregar o arquivo |

## Falhas e retestes

| Falha | O que o exemplo verifica |
| --- | --- |
| Certificado inválido | curl, OpenSSL e Firefox aceitaram o certificado válido e rejeitaram os dois certificados de teste. O Firefox mostrou `SEC_ERROR_EXPIRED_CERTIFICATE` e `SSL_ERROR_BAD_CERT_DOMAIN`. [Reproduzir](falha-01-certificado.md) |
| Intermediária sem restrições | O OpenSSL mostrou `pathLen:0` e os usos de assinatura de certificados e CRLs na intermediária da ficha. A cadeia HTTPS foi validada. [Reproduzir](falha-02-intermediaria.md) |
| Cliente revogado | O descartável foi de HTTP 200 para HTTP 400 em cerca de 2,05 s, incluindo a regeneração da CRL e o recarregamento. O administrador de controle continuou com HTTP 200. [Reproduzir](falha-03-revogacao.md) |
| TLS antigo | `testssl.sh` confirmou apenas TLS 1.3 e as duas suítes AES-GCM da ficha. O OpenSSL confirmou os dois grupos permitidos. [Reproduzir](falha-04-tls.md) |
| Hashes sem salt | A comparação mede a verificação repetida do mesmo valor sintético. O teste de cadastro confirma hashes Argon2id distintos para duas contas com senha igual. [Reproduzir](falha-05-hashes.md) |
| Nonce em AEAD | O teste observa quatro nonces distintos nos dois uploads e recusa a entrega após alteração do cifrado. A ficha explica a relação de XOR quando a combinação de chave e nonce se repete. [Reproduzir](falha-06-nonce.md) |
| Sessão desprotegida | O teste confirma o envio do cookie por HTTPS, sua retenção por HTTP e a rejeição de tokens alterados ou expirados. A ficha inclui a inspeção opcional do tráfego TLS no Wireshark. [Reproduzir](falha-07-cookie.md) |

As falhas 2, 4, 5, 6 e 7 têm resultados da verificação das
proteções. Os ensaios específicos que ficaram pendentes estão
indicados nas respectivas páginas.

## Custo de verificação da entrada fixa

A medição abaixo usou `t=2`, 64 MiB e duas threads no Argon2id.
Cada hash rápido teve cinco lotes de 100.000 operações. O Argon2id
teve 20 verificações cronometradas, uma por lote.

| Algoritmo | Mediana por verificação | Verificações por segundo |
| --- | ---: | ---: |
| MD5 | 0,003208 ms | 311.683,66 |
| SHA-256 | 0,003136 ms | 318.878,91 |
| Argon2id | 345,74 ms | 2,89 |

As taxas são equivalentes calculados a partir da mediana por operação.
O caso de entrada fixa mede custo computacional. No cadastro real, o salt
é aleatório e o resultado inclui os parâmetros no formato PHC.

## Login completo pelo HTTPS

Foram medidos 20 logins válidos em cada execução. A medição do curl inclui
o handshake TLS, a verificação da senha e a resposta HTTP.

| Configuração | Mediana Argon2id | Mediana do login HTTPS |
| --- | ---: | ---: |
| Primeira medição com `t=2`, 64 MiB, `p=2` | 345,74 ms | 409,70 ms |
| Após recalibrar para `t=1`, 64 MiB, `p=2` | 233,18 ms | 274,16 ms |

Na execução depois da recalibração, os tempos do login foram de
178,24 ms a 894,94 ms. Use a mediana para comparar as duas execuções e
registre a faixa para mostrar a variação observada. O roteiro está na
[etapa 06](06-login.md).

## Arquivos temporários do proxy

O teste de ponta a ponta enviou 768 KiB de duas maneiras, com o
comprimento do corpo informado e com transferência em blocos. Em
cada caso, o cliente baixou o arquivo em seguida e comparou os bytes
com a entrada sintética.

| Execução no Nginx | Comparação dos arquivos | Avisos de gravação temporária |
| --- | --- | ---: |
| Configuração inicial com buffering | Os dois downloads coincidiram com os uploads | 3 |
| Após desativar o buffering de uploads e downloads | Os dois downloads coincidiram com os uploads | 0 |

No reteste, a configuração do Nginx passou na validação. Os volumes
de chaves e CRL estavam em modo somente leitura. TLS, HSTS, assinatura
da CRL e recusa do acesso anônimo a `/admin` também foram confirmados.
[Reproduzir o teste de arquivos](08-dados.md)

## Certificado emitido com estado do cliente separado

O teste simulou cliente e CA com dois diretórios privados no mesmo
Linux. Apenas a CSR pública passou do cliente para a CA. A CA devolveu
o certificado do cliente e as cópias públicas da cadeia e da raiz.
O OpenSSL confirmou que a chave no PKCS#12 estava protegida por senha.

O PKCS#12 foi usado no `/admin`, que respondeu **HTTP 200** antes da
revogação. Após regenerar a CRL e recarregar o Nginx, o mesmo cliente
recebeu **HTTP 400 em 1,71 s**. A medição começa na chamada de revogação
e termina na primeira rejeição observada.
[Reproduzir a emissão em máquinas separadas](03-certificados.md)
