# Validação técnica inicial

Execução registrada em **17/12/2026 UTC (18/12 no Japão)**, em **Debian 13 / x86_64, Node 24.24.0 e Python 3.12.16**, sem GPU. Os pesos, dependências e binários já estavam no disco. Os números não incluem download ou instalação e não são uma promessa de desempenho no Mac.

| Etapa | Medição observada |
| --- | ---: |
| Foto de café, primeira inferência + tradução | 3.710 ms |
| Mesma foto, segunda inferência + tradução | 666 ms |
| Segunda foto, inferência + tradução | 840 ms |
| Primeira síntese em PT-BR, incluindo carregamento da voz | 382 ms no Flask |
| Pico RSS observado no processo Node | 1,60 GiB |
| Pico RSS observado no worker Flask | 205 MiB |
| Pesos e configurações dos modelos em disco | aprox. 415 MiB |

Os tempos vêm de uma execução, com duas imagens; use-os como linha de base, não como estatística populacional. A memória é a máxima residente por processo, não a soma de todo o computador, e não inclui o navegador.

## O que passou

- React compilado e aberto em Chromium headless. Upload, legenda real, tradução real, correção do texto, WAV reproduzível e download exercitados pela interface.
- O caminho HTTP real gerou descrições diferentes para fotos diferentes e áudio WAV de 22.050 Hz. Entrada corrompida, formato não permitido, imagem acima de 8 MB, pergunta inválida e texto de áudio inválido foram recusados.
- Mesma foto e mesma pergunta, dois contextos selecionados: a consulta SQLite retornou **ATV-01** e **DEC-01**, com fontes. Uma combinação sem ficha apresentou a mensagem correspondente.
- Uma cópia limpa do commit de validação foi clonada em nova pasta, com `npm ci`, novo ambiente Python, build e smoke reais. Reaproveitamos só caches de pacotes e os pesos já baixados. A primeira foto levou 3,93 s; a repetição, 0,78 s. O [registro do clone](evidencias/clone-smoke.json) guarda a segunda bateria.
- Quatro testes de regras e normalização executados com `npm test`. A viewport de 390 px não apresentou rolagem horizontal na abertura.
- `compose.yaml` passou pela validação de estrutura com o schema da [Compose Specification](https://github.com/compose-spec/compose-spec/blob/main/schema/compose-spec.json).

## Limitações registradas

- A foto da xícara resultou em *a cup of coffee sitting on a table* e a tradução literal foi “uma xícara de café sentado numa mesa”. O teste do navegador revisou para “Uma xícara de café sobre uma mesa.” antes de pedir áudio.
- O modelo inventou uma faixa verde e branca na foto de Chelsea. O sistema não trata a legenda como fato verificado; o rascunho fica editável.
- Docker Engine não estava disponível no ambiente de teste. **Build e execução completos em containers**, teste físico no Mac e teste com a rede integralmente desconectada permanecem pendentes. A inferência do Node foi configurada para usar apenas pesos locais; isso não equivale a certificar isolamento de rede.
- Não há hospedagem ou gravação de pitch final nesta validação.

### Evidências

- [Captura do desktop](evidencias/interface.png) · [captura de viewport mobile](evidencias/mobile.png)
- [WAV em português, com texto revisado](evidencias/descricao-revisada.wav)
- [Registro do teste real da API](evidencias/api-smoke.json) · [registro do teste no navegador](evidencias/browser-smoke.json)

## Bateria complementar antes de levar ao Mac

| Cenário | Resultado |
| --- | --- |
| Serviço Flask indisponível | Health em 503 e síntese em 502; a interface mostrou erro com recuperação e a consulta SQLite continuou em 200. |
| Pesos ausentes | A descrição respondeu em 503 e a orientação continuou funcionando. |
| Duas solicitações de foto ao mesmo tempo | Uma processou normalmente (200); a outra recebeu 429 e instrução para tentar novamente. |
| Rede externa interceptada no Linux | Controle externo bloqueado. O smoke pela API e o fluxo visual real passaram com a proteção ativa. Nenhuma tentativa não local foi registrada no smoke da API. O Chromium registrou duas tentativas de processo bloqueadas, mas nenhuma requisição externa da página. |

O teste de bloqueio usa um interceptador de sockets em espaço de usuário e roteamento do Playwright. Confirma que a primeira preparação é suficiente para esse fluxo sem endpoints de inferência, mas **não substitui** o teste físico com a rede desligada em Docker no Mac. Registros: [falhas](evidencias/resilience.json), [rede](evidencias/loopback-guard.json), [navegador](evidencias/browser-loopback.json).

A disponibilidade binária dos serviços em **ARM64** foi conferida à parte, sem executar containers: [migração](migracao-mac.md) e [manifests e wheels](evidencias/arm64-preflight.json).

## Gravação técnica

[Captura real do navegador (34 s)](evidencias/demo-tecnica.mp4), sem narração. O áudio que se ouve é o WAV produzido pelo próprio serviço de voz. A sequência inclui upload novo, legenda, tradução, edição, áudio, troca de contexto e consulta sem ficha. [Marcações de tempo](evidencias/demo-timeline.json). A captura é evidência técnica, não substitui o pitch acadêmico.
