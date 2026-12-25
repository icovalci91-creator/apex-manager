#!/bin/bash
# Mette insieme il progetto Xcode dell'iPad in ipad/progetto: il gioco, Python,
# le librerie di ipad/librerie e l'icona. Va lanciato con Python 3.14, lo
# stesso che finisce nell'app, perche' qui si precompila tutto.
set -euo pipefail
cd "$(dirname "$0")/.."
LIB=ipad/librerie
P=ipad/progetto
rm -rf ipad/progetto
mkdir -p "$P/Support" "$P/app"
cp ipad/app/* "$P/"
TMP="$(mktemp -d)"

# --- Python per iOS, da BeeWare: la stessa build contro cui cibuildwheel ha
# compilato pygame
PY_URL=https://github.com/beeware/Python-Apple-support/releases/download/3.14-b15/Python-3.14-iOS-support.b15.tar.gz
PY_SHA=543c275cf92687e6a89d11e30ffe864ce2cddfd66329103d692dc7aec2fb1a47
curl -fsSL --retry 3 -o "$TMP/python.tgz" "$PY_URL"
echo "$PY_SHA  $TMP/python.tgz" | shasum -a 256 -c -
tar -xzf "$TMP/python.tgz" -C "$P/Support" Python.xcframework
cp -R "$LIB"/*.xcframework "$P/Support/"

# --- le librerie: pygame lo compiliamo noi, numpy (serve al suono) e' quello
# ufficiale, che per iOS esiste dalla 2.6
numpy() {      # sdk, indirizzo, impronta
  curl -fsSL --retry 3 -o "$TMP/numpy-$1.whl" "$2"
  echo "$3  $TMP/numpy-$1.whl" | shasum -a 256 -c -
}
numpy iphoneos https://files.pythonhosted.org/packages/9f/6d/4902360230fd58409c55a7bbc97e2bb98f0c211f0273743231f7700fc467/numpy-2.6.0rc1-cp314-cp314-ios_17_0_arm64_iphoneos.whl 61124788b98be4b92e364f8b01772c30f79d2dcb3fb8ee6d1d5356c4010dd0f5
numpy iphonesimulator https://files.pythonhosted.org/packages/30/4a/be6a8fd9fe48cd158d11aae942472c37c7f3d99ed29aca48c9e44b5d873c/numpy-2.6.0rc1-cp314-cp314-ios_17_0_arm64_iphonesimulator.whl 7a48e09cfeae0b6fe9216cab15dfca32b3f73ea4f7cbd48232212c6161bf67f0
for sdk in iphoneos iphonesimulator; do
  D="$P/app_packages.$sdk"
  mkdir -p "$D"
  unzip -q "$TMP/numpy-$sdk.whl" -d "$D"
  unzip -q "$LIB"/ruote/pygame_ce-*_"$sdk".whl -d "$D"
  # Apple rifiuta librerie sciolte dentro all'app
  find "$D" \( -name '*.a' -o -name '*.dylib' \) -delete
done

# --- il gioco. Restano fuori grafica/ e dintorni/, che servono solo al 3D
cp -R main.py game data assets "$P/app/"
git log -1 --format='%h %cd' --date=format:'%d/%m %H:%M' > "$P/app/data/build.txt"
# l'app non e' scrivibile: senza i .pyc gia' pronti Python ricompilerebbe tutto
# a ogni avvio
python -c 'import sys; assert sys.version_info[:2] == (3, 14), sys.version'
python -m compileall -q -f -j 0 --invalidation-mode unchecked-hash \
  "$P/app" "$P"/app_packages.* "$P/Support/Python.xcframework/lib/python3.14" \
  || echo "(qualche file non si compila: si va avanti)"

# --- l'icona: Apple la vuole da 1024 e senza trasparenza
A="$P/Assets.xcassets"
mkdir -p "$A/AppIcon.appiconset"
python - "$A/AppIcon.appiconset/icona.png" <<'PY'
import sys
from PIL import Image
i = Image.open("assets/apex.png").convert("RGBA").resize((1024, 1024), Image.LANCZOS)
fondo = Image.new("RGBA", i.size, (11, 15, 23, 255))
fondo.alpha_composite(i)
fondo.convert("RGB").save(sys.argv[1])
PY
echo '{"info":{"author":"xcode","version":1}}' > "$A/Contents.json"
echo '{"images":[{"filename":"icona.png","idiom":"universal","platform":"ios","size":"1024x1024"}],"info":{"author":"xcode","version":1}}' > "$A/AppIcon.appiconset/Contents.json"

export APEX_VERSIONE="${APEX_VERSIONE:-0.1.0}" APEX_BUILD="${APEX_BUILD:-1}"
(cd "$P" && xcodegen generate)
