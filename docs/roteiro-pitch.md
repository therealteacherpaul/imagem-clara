# ViraFrase | Roteiro do pitch

Duração: 3min48s. A edição com falas é o guia; a versão limpa recebe a própria narração. Deixe os trechos de áudio real do app sem fala por cima.

**0:00–0:07** · Olá, eu sou [nome do apresentador].

**0:07–0:15** · Este é o ViraFrase, meu projeto de IA Generativa Avançada na UniFECAF.

**0:15–0:24** · Quando preparo uma aula de inglês, a foto já está ali. A frase que o aluno vai entender, não.

**0:24–0:34** · Pra descrever um objeto, preciso escolher palavras simples e incluir só o detalhe que faz diferença na atividade.

**0:34–0:43** · A ideia foi dar ao professor um rascunho, não uma resposta pronta.

**0:43–0:52** · Ele pode conferir o inglês, revisar o português e ouvir a frase nos dois idiomas.

**0:52–1:03** · Comecei pelo fluxo principal: receber uma foto, gerar uma descrição, traduzir o texto e devolver o áudio.

**1:03–1:14** · O React monta a tela. No Node, rodam o ViT-GPT2 e o Marian. No Flask, o Piper gera o áudio.

**1:14–1:22** · No app, posso usar um exemplo ou enviar minha própria foto. Escolhi começar pela xícara preta.

**1:22–1:30** · O modelo acertou a xícara e o café, mas descreveu mal a posição da flor.

**1:30–1:39** · Na segunda foto, mais aberta, o modelo chamou a xícara de um prato de comida.

**1:39–1:50** · O erro já estava na descrição em inglês. A tradução para o português só repetiu o problema.

**1:50–1:59** · Eu mantenho o original na tela e corrijo o campo em português: uma xícara branca e azul com café.

**1:59–2:09** · Acrescento que ela está sobre um pires. Agora o áudio em português vai ler a frase que revisei.

**2:09–2:14** · [Pausa na narração. Ouve o áudio em português.]

**2:14–2:24** · No começo, o botão Inglês lia a legenda errada. Mudei o fluxo: agora ele traduz o português revisado.

**2:24–2:35** · A tradução ainda errou pires. Corrijo para saucer no campo em inglês e gero o áudio de novo, sem mexer no português.

**2:35–2:40** · [Pausa na narração. Ouve o áudio em inglês.]

**2:40–2:48** · A consulta ao SQLite é separada: escolho o contexto da aula e a pergunta.

**2:48–2:57** · Quando a foto faz parte da atividade, a ficha diz pra destacar o que o aluno precisa observar.

**2:57–3:05** · Mudo só o contexto pra decoração e a orientação muda, com a referência do W3C.

**3:05–3:13** · Quando não existe ficha, o app avisa que não encontrou. Ele não inventa uma resposta.

**3:13–3:21** · Usei modelos quantizados para rodar em CPU. O Docker empacota o app e baixa os modelos.

**3:21–3:29** · Baixei o ZIP público e testei a instalação no Mac. O README mostra como reproduzir o teste.

**3:29–3:39** · O principal aprendizado foi que uma frase fluente pode estar errada. Por isso, deixei o professor no controle da revisão.

**3:39–3:48** · Numa próxima versão, eu testaria com turmas reais e permitiria guardar fotos autorizadas pra montar uma biblioteca própria.
