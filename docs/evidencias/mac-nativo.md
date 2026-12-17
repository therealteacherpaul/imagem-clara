# Imagem Clara: teste nativo no Mac

Ambiente: macOS arm64 (Apple Silicon), Node v24.11.1 e Python 3.14.3.
Execução local, em CPU, com modelos reais e sem Docker.

- `npm ci`, `npm run build` e os quatro testes de `npm test` passaram.
- As dependências Python fixadas foram instaladas em um ambiente isolado
  a partir de pacotes binários do macOS.
- O teste HTTP da aplicação usou duas fotos distintas. A foto da xícara
  levou 3,36 s na primeira chamada e 0,66 s na repetição; a foto da gata
  levou 0,83 s. São tempos desta execução, não uma garantia de desempenho.
- Piper gerou WAV em PT-BR, com 2,35 s e taxa de 22.050 Hz.
- A mesma pergunta retornou respostas diferentes conforme o contexto.
  A combinação não cadastrada retornou a mensagem esperada.
- Formato inválido, arquivo inválido, contexto inválido, áudio vazio,
  texto de áudio longo demais e upload acima do limite foram rejeitados.
- A legenda da gata inventou uma faixa verde e branca, e a tradução da
  xícara ficou pouco natural. A revisão humana continua necessária.

Procedimento: baixar os modelos fixados com `scripts/download-models.py`
e rodar `bash scripts/native-smoke.sh --image examples/cafe.png --image2 examples/chelsea.png`.
Ainda falta executar o Docker Compose e validar o app em container.
