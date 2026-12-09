# Relatório e arguição · Ficha 02

Roteiro para a dupla preparar a entrega com base no enunciado. Contém
critérios de conferência, justificativas técnicas e campos para os
resultados medidos pela equipe. O código e os resultados de referência
orientam o estudo. As saídas da entrega vêm da execução da própria dupla.

## 1. Identificação e configuração

| Campo | Preencher |
| --- | --- |
| Integrantes | |
| Máquinas e sistema operacional | |
| Versões de OpenSSL, Nginx, Docker, Python e uv | |
| Referência Git da implementação estável | |
| Período de execução e fuso | |

O servidor da ficha usa o domínio `cofre.juridico-lima.lab`, com
`cofre.juridico-lima.lab`, `api.juridico-lima.lab` e
`admin.juridico-lima.lab` nos SANs.

| Componente | Configuração exigida |
| --- | --- |
| Raiz | RSA 3072 com validade de 15 anos |
| Intermediária | RSA 3072 com validade de 7 anos e `pathLen:0` |
| Servidor | RSA 2048 com validade de 1 ano e `serverAuth` |
| Cliente | RSA 2048 com validade de 6 meses e `clientAuth` |
| TLS | TLS 1.3, grupos X25519 e secp384r1 |
| Suítes | `TLS_AES_128_GCM_SHA256` e `TLS_AES_256_GCM_SHA384` |
| Argon2id | Meta de cerca de 250 ms, até 128 MiB de memória, duas threads |

Ao terminar as verificações da construção, registre a revisão estável
no Git. Identifique essa revisão no relatório e registre, em cada
entrada de falha, a cópia isolada do laboratório em que a dupla trabalhou.
O enunciado exige um Markdown por etapa ou falha, com hipótese anterior
ao teste, comandos, evidência, conclusão e reteste quando aplicável.
Os requisitos da entrega estão em `Projeto_Servidor_Web_Seguro.pdf`.

## 2. Construção e evidências da dupla

| Etapa | Evidência a incluir | Roteiro |
| --- | --- | --- |
| 1. Ambiente | Estrutura do repositório, parâmetros da ficha e verificação de que chaves e senhas ficam fora do Git | [Ambiente](caderno/01-ambiente.md) |
| 2. CA | Extensões públicas da raiz e da intermediária e resultado de `openssl verify` | [CA](caderno/02-ca.md) |
| 3. Identidades | Três SANs, validade e tamanho de chave de cada certificado, cadeia HTTPS e verificação de cliente com PKCS#12 | [Certificados](caderno/03-certificados.md) |
| 4. Revogação | URL pública da CRL, `thisUpdate`, `nextUpdate`, serial descartável e efeito da atualização | [CRL](caderno/04-crl.md) |
| 5. Servidor | Volumes de chaves somente leitura, negociação TLS, rejeição de TLS 1.2, saída do `testssl.sh`, HSTS e mTLS no navegador com a raiz instalada | [Servidor](caderno/05-servidor.md) |
| 6. Login | Hardware, tabela de parâmetros com pelo menos 20 verificações por combinação, tempo do login e dois cadastros com salts distintos | [Login](caderno/06-login.md) |
| 7. Sessão | Atributos e expiração do cookie no navegador, rejeição de token alterado e vencido | [Sessão](caderno/07-sessao.md) |
| 8. Armazenamento | Round-trip de arquivo sintético, conteúdo cifrado no banco e download recusado após alterar um byte | [Dados em repouso](caderno/08-dados.md) |

### Justificativas a registrar

- **CRL.** No exemplo, a CRL da intermediária vale 24 horas. Atualize
  antes de `nextUpdate` e regenere imediatamente após revogar. Publique
  a nova lista em HTTP e recarregue o Nginx, que consulta o arquivo
  local. Registre o intervalo realmente adotado e o tempo observado
  até a rejeição. A validade de 365 dias da CRL da raiz cobre a
  intermediária e exige manutenção separada.
- **Argon2id.** Escolha a combinação cuja mediana de verificação fica
  mais próxima da meta, usando o hardware da dupla. Registre também a
  mediana do login HTTPS, que inclui a conexão, o processamento do
  servidor e o tempo de resposta.
- **Chaves.** Descreva onde ficam a chave da raiz, a chave privada do
  cliente, os segredos da aplicação e o banco. Identifique qual
  armazenamento está sob o cenário de perda de disco. A chave mestra
  precisa permanecer fora desse armazenamento para que uma cópia do
  disco sozinho preserve a confidencialidade.

## 3. Falhas controladas

Complete uma entrada por falha. Em cada entrada, registre o resultado
antes da mudança, a observação durante o experimento autorizado,
a correção aplicada e o reteste da configuração estável.

| Falha | Evidência que o enunciado pede | O que foi verificado na referência |
| --- | --- | --- |
| 1. Certificado expirado ou SAN incorreto | Rejeição dos dois certificados em curl, navegador e `s_client` | Controles de aceitação e rejeição HTTPS nos três clientes |
| 2. Intermediária sem as restrições | Comparação entre clientes usando uma cadeia emitida pela intermediária de teste | Inspeção das extensões da intermediária da ficha e validação da cadeia com OpenSSL |
| 3. Cliente revogado | Acesso antes da revogação, rejeição depois e tempo transcorrido | Revogação real de certificado descartável que tinha acesso ao `/admin`, com administrador válido como controle |
| 4. TLS antigo ou suíte fraca | Comparar resultados do `testssl.sh` antes e depois de introduzir a falha e após corrigir | Varredura e sondagens de rejeição do perfil TLS 1.3 |
| 5. Hash sem salt | Comparar tentativas por segundo mediante dicionário sintético | Custo por verificação de uma entrada fixa e verificação do uso de salt |
| 6. Nonce repetido | Relação entre XOR dos textos e dos cifrados sob reutilização | Explicação da relação, teste dos nonces do armazenamento e rejeição por integridade |
| 7. Cookie ou token desprotegido | Visibilidade em captura controlada e aceitação ou rejeição de token alterado | Retenção do cookie `Secure` em HTTP, inspeção no navegador e rejeição de token inválido |

A comparação entre clientes da falha 2, o perfil inseguro da falha 4,
o ensaio por dicionário da falha 5, a reutilização efetiva da falha 6
e a captura do cookie desprotegido e o token sem HMAC da falha 7
continuam pendentes na leitura literal do enunciado. Confirme com o
professor quais verificações defensivas a disciplina aceita para esses itens.
[Resultados da referência](caderno/verificacoes-adicionais.md)

## 4. Ensaio individual para a arguição

Cada integrante pratica a sequência. Antes de cada comando, diga
qual saída espera e de qual arquivo ou configuração ela depende.

1. **Identidade.** Inspecione a cadeia, localize os três SANs e explique
   como o cliente usa o certificado da raiz para validar o servidor.
   Mostre o caso válido e uma rejeição do teste de certificados.
2. **Revogação.** Use um certificado descartável, anote a hora da
   revogação e mostre a primeira rejeição. Confirme que o certificado
   de controle ainda alcança `/admin`.
3. **Argon2id.** Explique o que muda ao variar a memória. Preveja um
   efeito, faça a medição e compare as medianas com o hardware anotado.
4. **Sessão e arquivo.** Mostre os atributos do cookie e explique o
   papel do HMAC. Mostre no teste por que o AES-GCM rejeita o
   download quando o conteúdo armazenado foi alterado.

## 5. Declaração de uso de IA

Descreva o uso efetivo da ferramenta, quais partes da referência foram
consultadas e quais verificações foram executadas pessoalmente pela
dupla. O PDF prevê uso de IA para dúvidas conceituais e requer os prompts
principais e uma análise crítica do resultado.

| Campo | Registro da dupla |
| --- | --- |
| Ferramenta e data da consulta | |
| Prompts principais | |
| Explicações ou materiais consultados | |
| Erro ou limitação identificada | |
| Como cada integrante verificou e corrigiu | |
| Entradas do caderno que contêm a evidência própria | |

Os pedidos abaixo fazem parte da conversa que produziu a referência.
Registre aqueles que a dupla efetivamente consultou e os prompts das
próprias consultas.

- `Faça o que fala no Projeto_Servidor_Web_Seguro.pdf, o meu é a ficha 2`
- `No lugar do Flask use FastAPI com UV`
- `faça o que ficou faltando também, não sei como iremos fazer isso`

Um exemplo de análise crítica é a diferença entre medir só a
verificação Argon2id e medir a duração HTTP completa. O complemento
da referência acrescentou a segunda medição e registrou a diferença
observada.

Outro ponto é o armazenamento temporário do Nginx. A referência
inicial cifrava o conteúdo no SQLite, mas o teste de arquivos maiores
mostrou que o proxy ainda escrevia dados em arquivos temporários.
A configuração foi corrigida e o teste foi repetido. Use as ocorrências
efetivamente verificadas pela dupla para preencher esta análise.

Antes de entregar, confira se os anexos mostram somente dados sintéticos
e se senhas, chaves privadas e valores completos de cookies foram ocultados.
[Modelo de entrada do caderno](caderno/00-modelo.md)
