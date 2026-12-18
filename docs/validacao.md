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
- O primeiro ambiente Linux não tinha Docker Engine. O build e a execução em contêiner foram verificados depois no Mac, conforme a seção abaixo. O teste em Docker com a rede do computador inteiramente desconectada não foi feito.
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

[Captura real do navegador (37 s)](evidencias/demo-tecnica.mp4), sem narração. O áudio que se ouve é o WAV produzido pelo próprio serviço de voz. A sequência inclui upload novo, legenda, tradução, edição, áudio, troca de contexto e consulta sem ficha. [Marcações de tempo](evidencias/demo-timeline.json). A captura é evidência técnica, não substitui o pitch acadêmico.

## Docker no Mac Apple Silicon

Em 18/12/2026, Docker Desktop 4.103.0, Engine 29.10.2 e Compose 5.8.1.
O build das três imagens foi executado no Mac e os serviços de aplicação
e voz rodaram em Linux aarch64 dentro do Docker. O volume dos modelos
foi populado na primeira execução; o preparador saiu com código 0.
O comando `docker compose up --build -d --wait` foi verificado na cópia
limpa do commit no disco interno, com o cache do primeiro build.

O [registro da API](evidencias/mac-docker-smoke.json) mostra duas fotos
distintas, tradução EN → PT-BR, síntese WAV em PT-BR, catálogo contextual
com SQLite e os casos de erro esperados. A primeira descrição com tradução
levou 13,62 s na API, a mesma foto levou 1,16 s na repetição e a segunda
levou 0,98 s. O WAV foi retornado em 1,23 s. Não são metas de desempenho.

## Biblioteca, guia e upload temporário

A interface atualizada foi testada em Chromium no Mac, com o app rodando
em Docker e os modelos reais. Exercitei os seis exemplos, o botão para
pular o guia no primeiro acesso, a reabertura manual, o fechamento por
Escape e o retorno do foco ao botão do guia. A foto enviada substituiu
o exemplo, gerou outra descrição e não apareceu após recarregar. Só o
marcador do guia foi gravado no armazenamento do navegador. O teste
passou também em largura de 390 px, sem rolagem horizontal, e não
registrou chamadas externas feitas pela página.

[Resultado do teste](evidencias/browser-biblioteca.json) ·
[Guia](evidencias/guia-primeiro-acesso.png) ·
[Desktop](evidencias/interface-biblioteca.png) ·
[Celular](evidencias/mobile-biblioteca.png)

## Áudio em português e inglês

Em Docker no Mac, o teste HTTP gerou dois arquivos WAV distintos, mono a
22.050 Hz, via Piper. A API mantém português como padrão e recusa idiomas
fora da lista. No navegador, conferi que o botão **Português** envia o
texto revisado e que **Inglês** envia a descrição original. Os dois áudios
carregaram e os downloads foram decodificados; não houve chamada externa
da página. [Registro do teste](evidencias/browser-audio-bilingue.json) ·
[Captura dos dois botões](evidencias/interface-audio-bilingue.png).

## Áudio em inglês a partir da revisão

No navegador, confirmei que o botão Português lê o campo atual e que o
botão Inglês envia esse campo ao tradutor local PT-BR → EN. O texto
traduzido aparece num campo editável. Ao corrigi-lo, uma nova síntese
lê a revisão inglesa, sem mudar o português nem a legenda original.
Mudar o texto em português invalida o áudio e o rascunho inglês anteriores.

O teste verificou os três envios (português, inglês automático e inglês
revisado) e carregou os WAVs reais em Docker. O teste de API também
recusou texto vazio ou acima do limite para a tradução.
[Registro do navegador](evidencias/browser-audio-texto-revisado.json).

## Cobertura de todas as combinações no SQLite

O [teste de interface e API](../scripts/sqlite-matrix.py) percorreu as
nove combinações sem enviar foto, verificou o status HTTP e a presença,
o código e a fonte das fichas, e capturou a tela real a cada consulta.
O [registro da matriz](evidencias/sqlite-matriz/matriz.json) identifica
cada print pelo nome do arquivo. As opções de posição/cor em apoio e
decoração retornaram HTTP 200 sem ficha e com a referência geral do W3C.
Já duas entradas fora dos valores aceitos, uma no contexto e outra na
pergunta, retornaram HTTP 400 em teste direto de API. Não foram tratadas
como lacunas do catálogo.

## Instalação a partir do ZIP público

Baixei o ZIP do commit `779c34d` sem login, extraí em pasta nova e usei
um projeto Docker separado, com volume vazio para os modelos. O teste no
Mac Apple Silicon passou com duas fotos, descrição, tradução nas duas
direções, WAV nos dois idiomas e consulta ao SQLite. O Docker reaproveitou
o cache local de build; o volume de modelos foi preparado do zero.
[Saída do teste](evidencias/download-publico-smoke.json).

## Nova identidade do ViraFrase

Validei o novo título, a logo e o favicon no app executado com Docker no Mac Apple Silicon. Repeti o fluxo da biblioteca e do upload, a revisão nos dois idiomas, a geração dos dois WAVs, as nove combinações do SQLite e o teste em tela estreita. A demonstração técnica e os prints foram recapturados nesta versão. Os testes automatizados da API e da validação de imagens também passaram.
