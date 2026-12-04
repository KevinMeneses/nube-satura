#!/bin/zsh
# Para probar a mano esta version sin tocar la instalada: enlaza este nube_satura.jsfx en Effects/Nube Satura Dev.
# En REAPER: FX browser -> carpeta "Nube Satura Dev" (o busca "Nube Satura Dev/nube_satura"). Al terminar:
# tests/probar.sh limpiar
cd "$(dirname "$0")/.."
DEV="$HOME/Library/Application Support/REAPER/Effects/Nube Satura Dev"
if [ "$1" = limpiar ]; then
  rm -f "$DEV/nube_satura.jsfx"; rmdir "$DEV" 2>/dev/null; echo "Borrado Nube Satura Dev"
else
  mkdir -p "$DEV"; ln -sf "$PWD/nube_satura.jsfx" "$DEV/nube_satura.jsfx"
  echo "Listo: en REAPER, FX browser -> JS -> Nube Satura Dev. Para quitarlo: tests/probar.sh limpiar"
fi
