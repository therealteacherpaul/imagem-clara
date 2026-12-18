# ViraFrase

<img src="web/brand/virafrase-mark.svg" width="72" alt="Ícone do ViraFrase">

Webapp local que transforma uma imagem didática em **descrição em inglês, tradução editável em português e áudio em PT-BR ou inglês dos EUA**. Uma segunda área consulta orientações de acessibilidade de acordo com a função da imagem no material.

[Como testar](#como-testar) · [Arquitetura](#arquitetura) · [Modelos e fontes](docs/modelos-e-fontes.md) · [Evidências e limites](docs/validacao.md) · [Demo técnica (37 s)](docs/evidencias/demo-tecnica.mp4) · [Levar pro Mac](docs/migracao-mac.md)

![ViraFrase em execução: foto do café, descrição em inglês, revisão em português, player de áudio e consulta de orientação com fonte](docs/evidencias/interface-audio-bilingue.png)

## Por que fiz este projeto

Uma imagem pode servir pra ensinar algo, complementar uma explicação ou só decorar uma página. Uma legenda automática descreve o que o modelo percebe, mas não sabe quais detalhes importam para a atividade. Separei a **descrição gerada da foto** da **orientação consultada na base**, com fonte e espaço pra revisão humana.

## Como testar

### Primeiro acesso

O guia rápido explica como escolher uma imagem, revisar o rascunho e ouvir o áudio. Ele pode ser pulado e reaberto. A [biblioteca inclui seis exemplos](examples/README.md): duas fotos e quatro ilustrações. Também podes usar uma foto tua sem guardá-la na biblioteca; a foto desaparece ao recarregar. O navegador guarda apenas a indicação de que o guia foi visto.

[Ver o guia de primeiro acesso](docs/evidencias/guia-primeiro-acesso.png) · [Ver a tela no celular](docs/evidencias/mobile-biblioteca.png)

Em **Sobre e como usar**, explico os limites: o modelo pode errar ou inventar detalhes. A consulta ao catálogo depende do contexto e da pergunta, não de um objeto identificado na imagem.

### Docker Compose

[Baixe o ZIP da versão de entrega](https://github.com/therealteacherpaul/virafrase/archive/refs/heads/feat/biblioteca-e-guia.zip), extraia no disco interno e abra o terminal na pasta extraída. Não precisa de login no GitHub nem de chave de API.

Requisitos: Docker Engine com Compose v2, espaço para build e conexão à internet **na primeira preparação**. Os modelos não vão para um provedor de inferência. A interface abre apenas no próprio computador.

```sh
docker compose up --build
```

Abra **http://localhost:3000**. O primeiro serviço, `models`, baixa os pesos no volume `models` e termina. Depois sobem `tts` e `app`. Em outra execução, os pesos já presentes são reaproveitados. Se a porta 3000 estiver ocupada, use `IMAGEM_PORT=3001 docker compose up --build` e abra `http://localhost:3001`. Para parar, use `docker compose down`; não use `-v` se quiser manter o volume de modelos.

> Validei o fluxo completo com Docker Compose em um Mac Apple Silicon e em modo nativo no Linux. Veja [os resultados do teste](docs/validacao.md#docker-no-mac-apple-silicon). Se o código estiver num disco exFAT, [compile de uma cópia limpa no disco interno](docs/migracao-mac.md#quando-o-repositório-estiver-em-um-disco-exfat).

### Modo nativo

Requisitos: Node 22.13+ (linha 22 ou 24), npm, Python 3.12, curl e Bash. Comandos para macOS/Linux:

```sh
ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm ci --no-audit --no-fund
python3 -m venv .runtime/venv
.runtime/venv/bin/python -m pip install -r tts/requirements.txt
python3 scripts/download-models.py
npm run build
scripts/start-native.sh
```

Abra **http://127.0.0.1:3000**. A interface e a API ficam no Node (3000); o Gunicorn serve Flask no endereço local de áudio (5001). O script encerra os dois processos ao parar. É possível configurar `MODEL_DIR` nos dois serviços e `TTS_URL`, `HOST` e `PORT` no Node quando executados diretamente.

### Qual texto cada botão lê?

- **Português:** lê o conteúdo atual do campo editável, incluindo as correções feitas antes de gerar o áudio.
- **Inglês:** traduz localmente o texto atual do campo editável para inglês e gera o áudio com essa tradução. A frase narrada aparece abaixo dos botões. Se a tradução errar, edite esse campo e clique em **Gerar áudio com este inglês**. A legenda original fica visível para comparação e não é usada pelo botão.

[Por que os dois textos ficaram editáveis: teste da xícara e decisão de implementação](docs/decisoes/01-revisao-nos-dois-idiomas.md).

### Experiência de avaliação

1. Escolha **Xícara de café** na biblioteca ou envie uma foto JPEG ou PNG de até 8 MB. Clique em **Gerar descrição e tradução**.
2. Compare inglês e português. Na amostra, a tradução automática ficou literal; revise para **“Uma xícara de café sobre uma mesa.”** e clique em **Português** sob **Gerar áudio em:**. O botão **Inglês** traduz e lê o texto revisado. [Escutar ou baixar a amostra WAV](docs/evidencias/descricao-revisada.wav).
3. Sem trocar a foto, escolha **A imagem é parte da atividade → O que incluir na descrição?**. A consulta apresenta a orientação `ATV-01`.
4. Troque só o contexto para **A imagem só enfeita o material**. A mesma pergunta retorna `DEC-01`, com outra resposta e fonte. Nesse contexto, **Preciso mencionar posição ou cor?** demonstra a mensagem de ausência de registro.
5. Suba [a foto da gata Chelsea](examples/chelsea.png) para testar que a legenda muda. Não trate detalhes inventados pelo modelo como fatos.

```sh
npm test
scripts/native-smoke.sh --image examples/cafe.png --image2 examples/chelsea.png
```

O smoke usa os serviços e os modelos reais. Gera JSON e WAV em `.runtime/smoke/`. Há também [um teste de interface](scripts/browser-smoke.py) para Chromium com Playwright, [um teste de falhas](scripts/resilience-smoke.py) e [um teste com saídas de rede bloqueadas](scripts/loopback-smoke.sh) no Linux. Os resultados ficam em `docs/evidencias/`.

## Arquitetura

```text
Navegador · React
   └── Node.js · Express, arquivos React e API
       ├── Transformers.js · ViT-GPT2 → descrição EN
       ├── Transformers.js · Marian → tradução EN ↔ PT-BR
       ├── SQLite · consulta parametrizada por contexto e pergunta
       └── Flask/Gunicorn · Piper → WAV devolvido ao navegador (PT-BR ou EN-US)
```

- `POST /api/describe`: valida e normaliza a imagem com Sharp, gera a legenda e traduz. A imagem fica em memória; não é arquivada.
- `POST /api/translate-to-english`: traduz localmente o texto revisado em português.
- `POST /api/speak`: envia o texto escolhido ao serviço Python, que devolve áudio WAV. A interface não usa voz do navegador como substituto do modelo.
- `GET /api/guidance/options` e `POST /api/guidance`: consultam opções e buscam uma das sete orientações no SQLite, incluindo fonte e código da ficha. O corpus é inicializado em memória a partir de dados versionados; não precisa de cadastro nem de serviço externo. Não usamos um LLM para inventar respostas.
- `GET /api/health`: verifica arquivos essenciais e comunicação com o serviço de voz. Não substitui o teste de inferência de ponta a ponta.

O Compose roda dois serviços de aplicação e um preparador que sai após baixar os pesos. A escolha por Transformers.js no Node reduz diferenças de navegador e concentra a medição em CPU. A rubrica prefere inferência de visão no navegador, mas não a exige. Usamos arquivos quantizados, limite de imagem, carregamento sob demanda e um processamento de visão por vez.

## Evidências do aplicativo

Capturas do ViraFrase em execução na versão de entrega.

### Guia de primeiro acesso

![Guia rápido aberto sobre a biblioteca do ViraFrase](docs/evidencias/guia-primeiro-acesso.png)

### Consulta ao SQLite: ficha encontrada

![Consulta válida no contexto atividade, com orientação ATV-01 e fonte W3C](docs/evidencias/sqlite-matriz/atividade-incluir.png)

### Consulta ao SQLite: combinação válida sem ficha

![Consulta válida no contexto decoração, sem registro e com referência geral do W3C](docs/evidencias/sqlite-matriz/decorativa-posicao.png)

A [demonstração técnica](docs/evidencias/demo-tecnica.mp4) mostra o fluxo em movimento. A [validação documentada](docs/validacao.md) explica os testes e seus limites.

## Limites e fase seguinte

O app não certifica acessibilidade; a descrição automática precisa de revisão. A versão inicial cobre inglês e português do Brasil, com as duas direções de tradução e duas vozes locais. Fotos escuras, imagens com texto e cenas com vários objetos podem gerar legendas incompletas ou imprecisas. Não há câmera ao vivo, microfone, contas de usuário nem hospedagem pública. Veja o [roteiro do pitch](docs/roteiro-pitch.md) e o [registro da decisão de identidade](docs/decisoes/02-identidade-virafrase.md).
