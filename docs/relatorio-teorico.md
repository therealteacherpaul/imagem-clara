# Imagem Clara: descrição acessível de imagens didáticas

**IA Generativa Avançada · Inteligência Artificial e Automação · UniFECAF**  
**Paulo Ricardo Takara Stefens**

## O problema

Quando preparo uma atividade, nem toda imagem cumpre a mesma função. Uma foto pode ser o que o aluno precisa observar, pode complementar minha explicação ou pode só preencher um espaço no slide. Escolhi trabalhar com essa diferença porque uma legenda automática, por si só, não sabe qual é a intenção da aula. O Imagem Clara cria um primeiro rascunho e dá ao autor um critério para revisar o texto.

## Como montei a aplicação

Comecei pelo fluxo que precisava aparecer na avaliação: subir uma foto nova, gerar a descrição, traduzir e ouvir. O React mostra a imagem e envia os bytes para o Node.js. O servidor corrige a orientação, redimensiona o arquivo e executa dois modelos com Transformers.js. Depois que o usuário revisa o português, o Node repassa o texto ao Flask. O Piper cria um WAV, que volta ao player no navegador. Os serviços foram separados porque o fluxo de visão e tradução usa a biblioteca JavaScript, enquanto a síntese de fala foi implementada em Python.

Usei a versão ONNX quantizada do **ViT-GPT2** para gerar a descrição em inglês e a do **Marian OPUS-MT** para a tradução EN→PT-BR. Para áudio, usei **Piper** com as vozes faber, em português brasileiro, e lessac, em inglês dos EUA. Mantive uma direção de tradução para isolar o problema técnico e evitar que o protótipo dependesse de uma API paga ou de uma GPU. Executei a visão no Node com CPU para reduzir a variação entre navegadores. Os [cards e versões dos modelos](modelos-e-fontes.md) estão separados da documentação de instalação.

## Conhecimento que não vem da foto

A base SQLite guarda orientações escritas a partir do [tutorial de imagens do W3C](https://www.w3.org/WAI/tutorials/images/). O usuário informa o contexto da imagem e escolhe uma pergunta. O Node recupera a ficha correspondente e devolve a orientação, o identificador e a fonte. Na demonstração, mantive a foto e a pergunta e mudei apenas o uso da imagem de “parte da atividade” para “decorativa”; o resultado mudou de **ATV-01** para **DEC-01**. Quando a base não tem uma combinação, o sistema informa a ausência em vez de inventar uma resposta.

![Consulta e descrição na mesma tela](evidencias/interface.png)

## Desempenho, limites e containerização

Na execução em CPU, a primeira foto levou aproximadamente 3,7 segundos para passar por visão e tradução, usando modelos que já estavam no disco. A segunda execução da mesma foto caiu para aproximadamente 0,7 segundo. O Node registrou pico de cerca de 1,60 GiB de memória residente; o worker de áudio, cerca de 205 MiB. São medidas desta execução, não médias de várias máquinas. O [registro de validação](validacao.md) descreve o ambiente e inclui as saídas.

Na foto do café, o modelo de tradução produziu uma frase literal. Revisei para “Uma xícara de café sobre uma mesa” antes de gerar o áudio. Em outro teste, a legenda atribuiu à foto de uma gata uma faixa que não estava lá. Esses dois casos justificam a revisão humana; o app não certifica acessibilidade.

A configuração Docker Compose define o serviço de aplicação, o de voz e um preparador que baixa os arquivos fixados em um volume. O fluxo já foi exercitado em ambiente Linux nativo e a estrutura do Compose foi conferida. Também testei o fluxo com conexões não locais bloqueadas no ambiente de teste e confirmei que, se o serviço de áudio cair, a consulta à base continua disponível. No Mac Apple Silicon, fiz o build completo em ARM64 e testei duas fotos com a aplicação em Docker. A primeira descrição com tradução levou 13,6 segundos e a repetição, 1,16 segundo. Também conferi a geração do áudio e as respostas da base SQLite. Esses tempos são de uma execução, não uma garantia de desempenho.

## Como pode evoluir

Se eu levar o projeto para um ambiente real de produção de materiais, começaria testando o fluxo com quem revisa as descrições e com quem usa tecnologias assistivas. Depois, ampliaria as fichas de orientação e a revisão entre professores. Acesso público, novos idiomas e áudio em mais vozes entrariam só depois de medir desempenho e confirmar licenças. A prioridade é que o autor consiga entender por que uma orientação foi mostrada e corrigir o que a IA errou, antes de publicar o material.
