#!/bin/bash
# pygame-ce per iPad, compilato dai sorgenti ufficiali con cibuildwheel (lo
# stesso attrezzo con cui pygame-ce e numpy fanno i loro pacchetti).
#
#   ipad/pygame.sh DOVE        # DOVE e' la cartella riempita da librerie.sh
#
# Ne escono due .whl in DOVE/ruote, iPad vero e simulato.
set -euo pipefail
DOVE="$(cd "$1" && pwd)"
SORGENTI="$(mktemp -d)/pygame-ce"
git -c advice.detachedHead=false clone -q --depth 1 -b 2.5.9 \
  https://github.com/pygame-community/pygame-ce "$SORGENTI"

# Ninja per iOS non esiste come pacchetto (si usa quello del Mac), e gli
# attrezzi della documentazione non servono: via dalle richieste.
python - "$SORGENTI/pyproject.toml" <<'P'
import re, sys
f = sys.argv[1]
s = open(f, encoding="utf-8").read()
prima = s
s = re.sub(r'^  "(ninja|sphinx|astroid|sphinx-autoapi)[<>=].*",\n', "", s, flags=re.M)
assert s != prima, "pyproject di pygame-ce cambiato: da rivedere"
open(f, "w", encoding="utf-8").write(s)
P

export CIBW_BUILD='cp314-*' CIBW_BUILD_FRONTEND=build CIBW_TEST_COMMAND='' CIBW_TEST_REQUIRES=''
export CIBW_XBUILD_TOOLS='ninja' CIBW_ENVIRONMENT='IPHONEOS_DEPLOYMENT_TARGET=17.0'
export CIBW_BUILD_VERBOSITY=1
for sdk in iphoneos iphonesimulator; do
  export CIBW_ARCHS="arm64_$sdk"
  # niente MIDI (portmidi non c'e' per iOS) e niente pygame.freetype: il gioco
  # scrive con pygame.font, che passa da SDL2_ttf
  export CIBW_CONFIG_SETTINGS="setup-args=--cross-file=$DOVE/cross-$sdk.txt setup-args=-Dstripped=true setup-args=-Dmidi=disabled setup-args=-Dfreetype=disabled"
  python -m cibuildwheel --platform ios --output-dir "$DOVE/ruote" "$SORGENTI"
done
ls -l "$DOVE/ruote"
