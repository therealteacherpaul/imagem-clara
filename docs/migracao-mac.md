# Levar o Imagem Clara para o Mac

## O que já está preparado

As imagens-base do Docker estão fixadas por **digest do índice multiplataforma**, não pelo digest de uma arquitetura só. Conferi no registro oficial que **Node e Python oferecem linux/amd64 e linux/arm64**. A resolução binária do Python 3.12 para ARM64 baixou todas as dependências, incluindo Piper e ONNX Runtime. Também vi o binário aarch64 do ONNX em Node e as dependências ARM64 de Sharp, libvips, Rollup e esbuild. [Registro do pré-teste ARM64](evidencias/arm64-preflight.json)

Isso reduz o risco de descobrir uma dependência sem pacote ARM no primeiro build. **É verificação de disponibilidade dos arquivos, não de execução no Mac.**

## Quando o Mac estiver disponível

1. Clone o repositório do GitHub depois que ele for publicado, ou use o arquivo `.git.bundle` do projeto com `git clone caminho/Imagem-Clara.git.bundle Imagem-Clara`. O bundle preserva os commits, diferente do ZIP que serve para leitura.
2. Confirme a arquitetura com `uname -m`. Se a resposta for `arm64`, deixe o Docker usar a arquitetura nativa; não force `linux/amd64` antes de testar.
3. Tenha Docker Engine/Compose v2 disponível. Em caso de instalação pendente, faça a configuração do Docker para Mac antes dos passos seguintes.
4. Na pasta do projeto, rode `docker compose config --quiet` e depois `docker compose up --build`. O primeiro preparo precisa de rede e espaço para as imagens e os modelos.
5. Abra `http://127.0.0.1:3000` e rode, em outro terminal, `python3 scripts/smoke.py --image examples/cafe.png --image2 examples/chelsea.png`.
6. Registre arquitetura, versões do Docker e do Compose, primeira execução e repetição. Desligue o Wi‑Fi **só depois de baixar tudo** e repita o teste local. Não removas o volume `models`.
7. Se o teste passar, faça um novo commit com resultado e correções. O relatório e o pitch só podem tratar o Docker no Mac como validado depois disso.

Nenhuma publicação, instalação no computador do usuário ou liberação de acesso pela internet faz parte deste pré-teste.

## Validação nativa em Apple Silicon

O código foi restaurado no disco Blue sem reescrever o histórico. Como o
volume usa exFAT, o Git mantém seus metadados no disco interno do Mac; no Blue
ficam os arquivos do projeto e o apontador `.git`. Para mover o projeto para
outro computador, exporte um bundle atualizado em vez de copiar apenas a pasta.
Os arquivos auxiliares `._*` do macOS ficam fora do contexto de construção.

O fluxo foi validado em modo [nativo](evidencias/mac-nativo.md) e [com Docker](evidencias/mac-docker-smoke.json).

## Quando o repositório estiver em um disco exFAT

O BuildKit pode rejeitar o caminho externo ou metadados AppleDouble. Mantenha
o código e os commits no lugar e prepare a saída de build a partir do último
commit, no disco interno. Rode na raiz do repositório, com Docker aberto:

```bash
stage="$(mktemp -d "$HOME/imagem-clara-build.XXXXXXXX")"
git archive HEAD | tar -xf - -C "$stage"
cd "$stage"
docker compose up --build -d --wait
python3 scripts/smoke.py --image examples/cafe.png --image2 examples/chelsea.png
```

A cópia contém apenas arquivos versionados. Mudanças não commitadas não
entram no build. Abra http://127.0.0.1:3000 no próprio Mac.
