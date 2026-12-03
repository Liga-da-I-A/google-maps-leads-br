#!/usr/bin/env bash
# Confere o scripts/update.sh do google-maps-leads-br: um clone recebe a versão nova, um clone com
# commit próprio junta os dois, mudança não salva e cópia sem histórico param sem mexer em nada.
#
#   bash scripts/test_update.sh
#
# Modificado em 2026-12-03 (Liga da I.A): reescrito para o update.sh simplificado (branch main).
set -euo pipefail

KIT="$(cd "$(dirname "$0")/.." && pwd -P)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
G=(git -c user.name=test -c user.email=test@example.com -c init.defaultBranch=main)
fail() { echo "FAIL: $*"; exit 1; }
# o update.sh roda git puro e pode criar um commit de merge: o CI não tem identidade de git configurada
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com

# O repo da Liga como está hoje e dois clones dele, como o membro teria.
"${G[@]}" init -q --bare "$T/up.git"
"${G[@]}" -C "$KIT" push -q "$T/up.git" HEAD:refs/heads/main
for c in user own dirty; do
  "${G[@]}" clone -q -b main "$T/up.git" "$T/$c"
  "${G[@]}" -C "$T/$c" remote add upstream "$T/up.git"
done
echo "minha mudança" >> "$T/own/LIGA.md"
"${G[@]}" -C "$T/own" commit -q -am "minha mudança"

# Uma release nova publicada no repo.
"${G[@]}" clone -q -b main "$T/up.git" "$T/rel"
echo "versão nova" >> "$T/rel/CHANGELOG-test.md"
"${G[@]}" -C "$T/rel" add CHANGELOG-test.md
"${G[@]}" -C "$T/rel" commit -q -m "versão nova"
"${G[@]}" -C "$T/rel" push -q origin main
NEW_TIP="$(git -C "$T/rel" rev-parse HEAD)"

# 1. Um clone simples chega na versão nova.
out="$(bash "$T/user/scripts/update.sh")" || fail "clone simples: update.sh falhou: $out"
[ "$(git -C "$T/user" rev-parse HEAD)" = "$NEW_TIP" ] || fail "clone simples não chegou na versão nova"
case "$out" in *"Atualizado"*) ;; *) fail "clone simples: mensagem errada: $out" ;; esac
out="$(bash "$T/user/scripts/update.sh")" || fail "segunda rodada falhou: $out"
case "$out" in *"Já está na última versão"*) ;; *) fail "segunda rodada: mensagem errada: $out" ;; esac

# 2. Um clone com commit próprio junta a versão nova e mantém o commit.
OWN_TIP="$(git -C "$T/own" rev-parse HEAD)"
out="$(bash "$T/own/scripts/update.sh")" || fail "commit próprio: update.sh falhou: $out"
git -C "$T/own" merge-base --is-ancestor "$OWN_TIP" HEAD || fail "commit próprio perdido"
git -C "$T/own" merge-base --is-ancestor "$NEW_TIP" HEAD || fail "commit próprio: versão nova não entrou"

# 3. Mudança não salva: para e não mexe.
echo "rascunho" >> "$T/dirty/LIGA.md"
DIRTY_TIP="$(git -C "$T/dirty" rev-parse HEAD)"
if out="$(bash "$T/dirty/scripts/update.sh")"; then fail "mudança não salva: update.sh deveria parar"; fi
[ "$(git -C "$T/dirty" rev-parse HEAD)" = "$DIRTY_TIP" ] || fail "mudança não salva: HEAD andou"
case "$out" in *"mudanças não salvas"*) ;; *) fail "mudança não salva: mensagem errada: $out" ;; esac

# 4. Cópia de 'Use this template' (sem histórico em comum): para e não mexe.
mkdir "$T/tpl"
git -C "$KIT" archive HEAD | tar -x -C "$T/tpl"
"${G[@]}" -C "$T/tpl" init -q
"${G[@]}" -C "$T/tpl" add -A
"${G[@]}" -C "$T/tpl" commit -q -m "Initial commit"
"${G[@]}" -C "$T/tpl" remote add upstream "$T/up.git"
TPL_TIP="$(git -C "$T/tpl" rev-parse HEAD)"
if out="$(bash "$T/tpl/scripts/update.sh")"; then fail "cópia de template: update.sh deveria parar"; fi
[ "$(git -C "$T/tpl" rev-parse HEAD)" = "$TPL_TIP" ] || fail "cópia de template: HEAD andou"
case "$out" in *"Use this"*) ;; *) fail "cópia de template: mensagem errada: $out" ;; esac

# 5. Uma pasta sem git (ZIP) para com a instrução de clonar.
mkdir "$T/zip"
git -C "$KIT" archive HEAD | tar -x -C "$T/zip"
if out="$(bash "$T/zip/scripts/update.sh")"; then fail "ZIP: update.sh deveria parar"; fi
case "$out" in *"git clone"*) ;; *) fail "ZIP: mensagem errada: $out" ;; esac

echo "OK: update.sh"
