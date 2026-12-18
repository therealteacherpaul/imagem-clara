# Revisão do texto para áudio em português e inglês

**Data:** 18/12/2026
**Decisão:** editável nos dois idiomas, mantendo a legenda original para comparação.

## O problema apareceu no teste

Na foto da xícara branca e azul, a legenda original em inglês foi “a plate of food on a table”. Corrigi o português para “Uma xícara branca e azul com café, sobre um pires.” A primeira implementação do botão Inglês lia a legenda original e repetia o erro mesmo depois de eu corrigir o texto em português.

Testei a tradução local da revisão para o inglês. O objeto passou a ser identificado, mas a tradução devolveu “A white and blue cup with coffee, over a pyres.” O termo “pires” não foi traduzido corretamente. Usar a revisão como ponto de partida resolveu a repetição da legenda original, mas não eliminou os erros de tradução.

## A decisão e como foi feita

1. Manter a legenda original em inglês visível, sem reescrevê-la.
2. Fazer o botão **Português** ler o texto do campo editável em português.
3. Fazer o botão **Inglês** traduzir esse mesmo texto em português no servidor local, mostrar a frase em um campo editável em inglês e gerar o áudio dessa frase.
4. Se o professor ajustar o inglês, **Gerar áudio com este inglês** usa a nova frase sem traduzir novamente nem mexer no português. Se o português mudar, o rascunho em inglês e o áudio anteriores são descartados.

Usei o Marian OPUS-MT ROMANCE→EN em ONNX quantizado e reaproveitei o Piper para a voz. A tradução e a síntese continuam no computador, sem chamada a uma API paga. O texto do campo não vira cadastro nem muda os modelos.

## Como conferi

No navegador com o app em Docker no Mac, conferi os textos enviados ao tradutor e à síntese. No teste da xícara, corrigi o inglês para “A white and blue cup of coffee on a saucer.” e gerei um novo WAV em inglês, sem mudar a descrição original ou o campo em português. O apêndice do PDF de entrega mostra o resultado dessa revisão.

O [teste automatizado no navegador](../evidencias/browser-audio-texto-revisado.json) comprova o mesmo fluxo com a foto do café da biblioteca. Os commits `2bc3ee8`, `78f7966`, `183a2b9` e `8f7b3b9` registram, respectivamente, a tradução local, a ligação com o botão, a revisão do inglês e a validação.
