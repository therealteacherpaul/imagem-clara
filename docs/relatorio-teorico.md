# Imagem Clara: descrição de imagens didáticas

**IA Generativa Avançada · Inteligência Artificial e Automação · UniFECAF**  
**Paulo Ricardo Takara Stefens**

## O problema que identifiquei

Quando preparo uma aula de inglês e escolho uma foto para trabalhar vocabulário, ainda preciso transformar o que está na imagem numa frase curta que a turma consiga entender. Saber que é uma xícara não resolve tudo: às vezes basta dizer *a cup of coffee*; em outra atividade, a cor ou a posição do objeto é o que o aluno precisa observar. A dificuldade que identifiquei foi criar esse primeiro texto no idioma-alvo sem usar palavras mais difíceis do que o necessário, nem perder o detalhe que dá sentido à atividade.

Meu objetivo com o Imagem Clara foi ajudar o professor a sair da página em branco: gerar uma descrição de partida em inglês, oferecer uma tradução em português para conferência e permitir que a descrição seja ouvida. A decisão sobre quais palavras usar e o que destacar continua com quem conhece a turma. O app não mede o nível do aluno nem garante que a legenda automática use o vocabulário adequado.

## O que a pesquisa mudou no projeto

Consultei a documentação do [Seeing AI, da Microsoft](https://blogs.microsoft.com/accessibility/seeing-ai-app-launches-on-android-including-new-and-updated-features-and-new-languages/), que descreve imagens em voz, e do [Lookout, do Google](https://support.google.com/accessibility/android/answer/9031274?hl=en), que aceita imagens e devolve descrições. Usei os dois como referências de interação. Eles são voltados à acessibilidade; o meu recorte é outro: a preparação de material pelo professor, com o original e a tradução visíveis, a revisão da tradução antes do áudio e uma consulta separada sobre o uso da imagem na aula.

Num estudo com crianças aprendendo inglês, [Emirmustafaoğlu e Gökmen (2015)](https://doi.org/10.1016/j.sbspro.2015.07.559) observaram que as imagens serviram como pistas para lembrar palavras. Isso sustenta usar a foto como ponto de partida, não afirmar que meu app melhora a aprendizagem. [Rohrbach e colegas (2018)](https://aclanthology.org/D18-1437/) documentaram que modelos de descrição podem mencionar objetos ausentes. Por isso, deixei a legenda como rascunho e não como resposta pronta. O [W3C WAI](https://www.w3.org/WAI/tutorials/images/) orienta a considerar a finalidade e o contexto da imagem; usei esse princípio para separar o que a IA vê do que o professor precisa destacar.

## Como planejei e montei o app

Organizei a experiência em dois blocos. No primeiro, escolho um dos seis exemplos ou envio uma foto JPEG/PNG. O app gera a descrição em inglês e a tradução em português. O botão **Português** lê o texto atual do campo editável, já com as minhas correções. O botão **Inglês** traduz o mesmo texto revisado para inglês antes de gerar o áudio e mostra a frase num campo editável, para eu poder revisar o inglês e gerar de novo. A legenda original fica na tela para comparação e não é usada pelos botões de áudio. As fotos enviadas ficam só na sessão e não são arquivadas. Um guia rápido, que pode ser pulado e reaberto, explica o fluxo e seus limites.

No React, mostro a prévia e os resultados. No Node.js, preparo a imagem com Sharp e uso Transformers.js com modelos ONNX quantizados: ViT-GPT2 para a descrição, Marian OPUS-MT EN→ROMANCE para o rascunho em português e Marian OPUS-MT ROMANCE→EN para traduzir a revisão. No Flask, o Piper gera o WAV com as vozes faber (PT-BR) e lessac (EN-US). Mantive apenas o par inglês e português do Brasil, com execução local em CPU para não depender de GPU nem de uma API paga.

![Figura 1. Tela real do Imagem Clara: biblioteca, descrição editável, áudio e consulta de orientação.](evidencias/interface-audio-bilingue.png)

## O que a consulta ao SQLite faz

No segundo bloco, escolho como a imagem será usada e o que quero saber. O SQLite busca uma ficha pela combinação **contexto + pergunta**, e não pela foto ou pela legenda. As sete fichas foram escritas com base no tutorial de imagens do W3C. Há três contextos e três perguntas; **sete das nove combinações têm ficha e duas não têm**. Quando encontra uma, o app mostra a orientação, o código da ficha e a fonte. Quando não encontra, informa a ausência e oferece a referência geral; não chama a IA para inventar uma resposta.

**Com registro:** na pergunta “O que incluir na descrição?”, o contexto “A imagem é parte da atividade” retorna **ATV-01**: destacar o que o aluno precisa observar. Sem trocar a pergunta nem a foto, mudar para “A imagem só enfeita o material” retorna **DEC-01**: se a imagem não comunica conteúdo necessário, não precisa de descrição para a versão final do material.

**Sem registro:** “A imagem complementa uma explicação” + “Preciso mencionar posição ou cor?” não tem ficha. A mesma pergunta também não tem ficha no contexto decorativo. Isso não quer dizer que posição e cor nunca importem; quer dizer que a base não tem uma orientação cadastrada para essas combinações. Testei as nove combinações no navegador e incluí a matriz e os prints no apêndice.

![Figura 2. Consultas reais: à esquerda, orientação encontrada; à direita, combinação sem registro e referência geral.](evidencias/sqlite-comparacao.png)

## Validação, limites e próximos passos

Repeti o teste no navegador com os dois arquivos originais. Na primeira foto, o modelo reconheceu a xícara preta com café, mas a frase deixou a entender que a flor estava nela, quando aparece atrás da xícara. Na cena mais ampla, descreveu a foto da xícara branca e azul como um prato de comida. Nos dois casos, a imprecisão já vinha do inglês. Na segunda foto, corrigi o português para “Uma xícara branca e azul com café, sobre um pires” e gerei o áudio a partir da frase revisada. O áudio em inglês também partiu dessa revisão, mas o tradutor devolveu “A white and blue cup with coffee, over a pyres.” O apêndice mostra essa saída antes de qualquer ajuste, seguida da revisão. Ajustei a frase em inglês para “A white and blue cup of coffee on a saucer” e gerei o áudio novamente. Mantive a legenda inicial visível para mostrar de onde partiu a correção. Esses casos mostram por que a revisão é necessária; não medem a precisão geral do modelo.

O Docker Compose empacota a aplicação e o serviço de voz. Um terceiro serviço baixa os pesos fixados em um volume que pode ser reaproveitado. Verifiquei a execução real em ARM64 no Mac: na rodada de referência, a primeira descrição mais tradução levou 13,6 s, e repetir a mesma foto levou 1,2 s. Em outra rodada, validei os dois áudios, os downloads e as consultas no navegador. São resultados de testes técnicos, não de um estudo em sala de aula.

Antes de disponibilizar o app para outros professores, eu testaria o fluxo com turmas de níveis diferentes e mediria quanto texto os professores precisam corrigir. Depois, ampliaria as fichas do SQLite. Em uma versão futura, o professor também poderia escolher salvar algumas das próprias fotos e montar uma biblioteca reutilizável para as próximas aulas. Esse salvamento seria opcional; na versão atual, a biblioteca contém só os seis exemplos fixos e as fotos enviadas não são guardadas. O protótipo não certifica acessibilidade nem substitui a preparação da atividade.

## Referências e documentação

[Emirmustafaoğlu & Gökmen (2015). The Effects of Picture vs. Translation Mediated Instruction on L2 Vocabulary Learning.](https://doi.org/10.1016/j.sbspro.2015.07.559)

[Rohrbach et al. (2018). Object Hallucination in Image Captioning. EMNLP.](https://aclanthology.org/D18-1437/)

[W3C WAI. Images Tutorial.](https://www.w3.org/WAI/tutorials/images/) · [Microsoft. Seeing AI.](https://blogs.microsoft.com/accessibility/seeing-ai-app-launches-on-android-including-new-and-updated-features-and-new-languages/) · [Google. Lookout.](https://support.google.com/accessibility/android/answer/9031274?hl=en)

[Transformers.js](https://huggingface.co/docs/transformers.js/index) · [ViT-GPT2](https://huggingface.co/Xenova/vit-gpt2-image-captioning) · [Marian OPUS-MT](https://huggingface.co/Helsinki-NLP/opus-mt-en-ROMANCE) · [Piper](https://github.com/OHF-Voice/piper1-gpl) · [Docker Compose](https://docs.docker.com/compose/)

[README e código do projeto (GitHub, acesso restrito).](https://github.com/therealteacherpaul/imagem-clara/tree/feat/biblioteca-e-guia)
