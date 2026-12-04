#!/bin/zsh
# Renderiza los casos en un REAPER PROPIO (-newinst: instancia aparte, no toca el REAPER del usuario) y verifica la
# respuesta. NUBE_CASE=patron,patron corre solo algunos. Desde un worktree prueba un enlace aparte
# (Effects/Nube Satura Dev) para no cambiar el plugin instalado; lo borra al terminar.
cd "$(dirname "$0")/.."
PY=${NUBE_PY:-python3}   # necesita numpy, scipy y soundfile
[ -f tests/signals/s50_m6.wav ] || $PY tests/make_signals.py
# tests/run.sh perf = CPU (tests/perf.lua, 10 instancias por configuracion; escribe tests/out/perf.txt)
mkdir -p tests/out
if [ "$1" = perf ]; then SCRIPT=perf.lua; LOG=tests/out/perf.txt; else SCRIPT=render_cases.lua; LOG=tests/out/log.txt; fi
rm -f $LOG tests/out/only.txt
[ -n "$NUBE_CASE" ] && echo "$NUBE_CASE" > tests/out/only.txt
DEV="$HOME/Library/Application Support/REAPER/Effects/Nube Satura Dev"
if [ "$(git rev-parse --git-dir)" != "$(git rev-parse --git-common-dir)" ]; then
  mkdir -p "$DEV"; ln -sf "$PWD/nube_satura.jsfx" "$DEV/nube_satura.jsfx"
  echo "JS:Nube Satura Dev/nube_satura.jsfx" > tests/out/fx.txt
  trap 'rm -f "$DEV/nube_satura.jsfx"; rmdir "$DEV" 2>/dev/null' EXIT
else
  echo "JS:Nube Satura/nube_satura.jsfx" > tests/out/fx.txt
fi
until mkdir /tmp/nube-reaper.lock 2>/dev/null; do sleep 5; done
trap 'rmdir /tmp/nube-reaper.lock 2>/dev/null; rm -f "$DEV/nube_satura.jsfx"; rmdir "$DEV" 2>/dev/null' EXIT
OUTR=$(mktemp)
/Applications/REAPER.app/Contents/MacOS/REAPER -newinst -nosplash "$PWD/tests/$SCRIPT" >"$OUTR" 2>&1 & RPID=$!
sleep 3
if grep -q "activating running instance" "$OUTR" || ! ps -p $RPID >/dev/null; then
  echo "ABORTADO: REAPER no abrió una instancia propia"; cat "$OUTR"; exit 3
fi
for i in $(seq 1 1800); do grep -q done $LOG 2>/dev/null && break; ps -p $RPID >/dev/null || break; sleep 1; done
sleep 2; ps -o command= -p $RPID 2>/dev/null | grep -q "REAPER -newinst" && kill $RPID
[ "$1" = perf ] && { cat $LOG; exit 0; }
grep -q done tests/out/log.txt || { echo "REAPER no terminó (¿diálogo abierto?)"; exit 1; }
grep -i error tests/out/log.txt
$PY tests/check.py
