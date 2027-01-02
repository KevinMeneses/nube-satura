#!/bin/zsh
# Un proyecto guardado con la 2.1 (26bff0f) o la 2.2 (tests/compat.sh db7373a) suena igual en esta version: render con la vieja, su estado pasa a la nueva, render y resta.
cd "$(dirname "$0")/.."; PY=${NUBE_PY:-python3}; mkdir -p tests/out
DEV="$HOME/Library/Application Support/REAPER/Effects/Nube Satura Dev"
git show ${1:-26bff0f}:nube_satura.jsfx > tests/out/satura_21.jsfx
until mkdir /tmp/nube-reaper.lock 2>/dev/null; do sleep 2; done
mkdir -p "$DEV"; ln -sf "$PWD/tests/out/satura_21.jsfx" "$DEV/satura_21.jsfx"; ln -sf "$PWD/nube_satura.jsfx" "$DEV/nube_satura.jsfx"
trap 'rmdir /tmp/nube-reaper.lock; rm -f "$DEV/satura_21.jsfx" "$DEV/nube_satura.jsfx"; rmdir "$DEV" 2>/dev/null' EXIT
rm -f tests/out/compat.txt
/Applications/REAPER.app/Contents/MacOS/REAPER -newinst -nosplash "$PWD/tests/compat.lua" > tests/out/compat_r.txt 2>&1 & R=$!
for i in {1..120}; do grep -q done tests/out/compat.txt 2>/dev/null && break; ps -p $R >/dev/null || break; sleep 1; done
sleep 1; ps -o command= -p $R | grep -q "REAPER -newinst" && kill $R
grep -q "activating running" tests/out/compat_r.txt && { echo ABORTADO; exit 3; }
$PY - <<'P'
import soundfile as sf, numpy as np, re, sys
t = open("tests/out/compat.txt").read(); mal = "ERROR" in t or "done" not in t
for n in re.findall(r"^caso (\S+)", t, re.M):
    a, b = (sf.read(f"tests/out/_c_{n}_{v}.wav")[0] for v in ("21", "nueva")); e = 20 * np.log10(np.abs(a - b).max() + 1e-20)
    m = e > -140 or np.abs(a).max() < .01; mal += m; print("MAL" if m else "OK ", n, f"{e:.0f} dB")
print(t if "ERROR" in t else re.findall(r"^caso ms4.*", t, re.M)); print("FALLAS:", int(mal)); sys.exit(bool(mal))
P
