#!/usr/bin/env bash
# Atualiza esta cópia com a última versão do google-maps-leads-br
# (github.com/Liga-da-I-A/google-maps-leads-br, branch main). Os seus próprios commits ficam:
# o git junta a atualização com eles.
#
#   bash scripts/update.sh
#
# Modificado em 2026-12-03 (Liga da I.A): atualiza pelo repo da Liga, não pelo kit original, e as
# mensagens estão em português. A migração de histórico reescrito do kit original saiu.
set -euo pipefail

UPSTREAM="https://github.com/Liga-da-I-A/google-maps-leads-br.git"
BRANCH="main"

KIT_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$KIT_DIR"

# Um ZIP baixado não tem histórico do git. Confere também a raiz, para nunca mexer num repo de fora
# que tenha esta pasta dentro (um ~/.claude versionado, por exemplo).
TOP="$(git rev-parse --show-toplevel 2>/dev/null || true)"
# Comparado pelos dois lados com pwd -P: no Git Bash o git escreve C:/... e o pwd escreve /c/...
if [ -z "$TOP" ] || [ "$(cd "$TOP" && pwd -P)" != "$KIT_DIR" ]; then
  echo "Esta pasta não é um clone do git, então não consegue se atualizar sozinha."
  echo "Baixe de novo: git clone $UPSTREAM"
  exit 1
fi

if ! git diff --quiet HEAD --; then
  echo "Você tem mudanças não salvas. Guarde com 'git stash' (ou faça commit) e rode de novo."
  exit 1
fi

git remote get-url upstream >/dev/null 2>&1 || git remote add upstream "$UPSTREAM"
git fetch --quiet upstream "$BRANCH"

if ! git merge-base HEAD "upstream/$BRANCH" >/dev/null; then
  echo "Esta cópia não tem histórico em comum com a versão da Liga (veio de um ZIP, de 'Use this"
  echo "template' ou de um clone raso), então o git não consegue juntar as atualizações."
  echo "Baixe de novo: git clone $UPSTREAM"
  exit 1
fi

BEFORE="$(git rev-parse HEAD)"
if ! git merge --no-edit --quiet "upstream/$BRANCH"; then
  echo
  echo "A atualização bate com mudanças suas nos arquivos listados acima."
  echo "Resolva e rode: git add -A && git commit --no-edit"
  echo "Ou desfaça a atualização: git merge --abort"
  exit 1
fi

if [ "$BEFORE" = "$(git rev-parse HEAD)" ]; then
  echo "Já está na última versão."
else
  echo "Atualizado. O que mudou:"
  git log --oneline --no-merges -n 20 "$BEFORE..HEAD"
fi

# Uma versão nova pode mudar o motor. Se ele roda no Docker, reconstrói e reinicia.
if [ "$BEFORE" != "$(git rev-parse HEAD)" ] && command -v docker >/dev/null 2>&1 \
  && [ -n "$(docker compose ps -q 2>/dev/null)" ]; then
  docker compose up -d --build --remove-orphans
fi
if [ "$BEFORE" != "$(git rev-parse HEAD)" ] && [ -f .engine/state.json ]; then
  echo "Reinicie o motor para a atualização valer: python3 scripts/engine.py restart (Windows: py scripts/engine.py restart)"
fi
