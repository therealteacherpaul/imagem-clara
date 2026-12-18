# Imagem Clara | Guia de gravação do pitch

**Meta:** aproximadamente 3min30s, abaixo dos 4 minutos. Grave a interface de verdade e narre com tua voz. Não apresente medições novas ou execução Docker como comprovadas enquanto não forem testadas no ambiente final.

| Janela | Mostrar | Fala-guia |
| --- | --- | --- |
| 0:00–0:23 | Nome, curso e tela inicial | Olá, eu sou Paulo Ricardo Takara Stefens, do curso de Inteligência Artificial e Automação da UniFECAF. Quando preparo um material de aula, uma foto pode ser importante para a atividade ou só decorar a página. A descrição precisa levar essa diferença em conta. |
| 0:23–0:48 | Duas áreas do app | No Imagem Clara, separei o que o modelo vê na foto da orientação sobre como revisar a descrição. Assim dá pra ouvir o rascunho em português e decidir o que realmente interessa pro material. |
| 0:48–1:16 | Diagrama do README | O React envia o arquivo ao Node. O Transformers.js executa ViT-GPT2 pra descrever a imagem e Marian pra traduzir. O Node consulta SQLite e, quando eu peço áudio, encaminha ao Flask o texto revisado em português ou a tradução dele para inglês. O Piper gera um WAV, que volta ao navegador. |
| 1:16–2:15 | Enviar foto, gerar, revisar, tocar áudio | Vou enviar uma foto que não vem com legenda pronta. O modelo descreveu uma xícara numa mesa e a tradução ficou literal. Vou trocar a expressão por “uma xícara de café sobre uma mesa”. Agora o Flask gera o áudio com o texto revisado. [Deixe tocar o WAV, sem falar por cima.] |
| 2:15–2:58 | Consultar atividade → decorativa → sem registro | Agora mantenho a mesma foto. Quando a imagem faz parte de uma atividade, a base orienta que eu descreva o que ajuda o aluno a resolver a tarefa. Quando marco como decorativa, o resultado muda. Se essa combinação ainda não está cadastrada, o app avisa em vez de inventar um resultado. |
| 2:58–3:31 | Voltar ao README, evidências e limites | Usei modelos públicos quantizados e processei em CPU. A documentação separa a primeira execução da repetida e registra onde o modelo falhou. O projeto inclui os serviços em Docker, as instruções e os exemplos. Quero evoluir a base depois, sem deixar a revisão humana de lado. |
| 3:31–3:40 | Fechamento | Obrigado. O código, o README e as evidências estão no repositório da entrega. |

O Docker já foi validado em Apple Silicon. Se couber, mostre o teste limpo brevemente. Acrescente o link do GitHub só depois da publicação.

**Na demonstração da correção:** gere o áudio em Português. O botão Inglês traduz a mesma correção e mostra a frase em inglês. Se a tradução errar, revise o texto inglês e gere o áudio novamente. A legenda inicial permanece como referência.
