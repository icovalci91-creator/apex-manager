#!/bin/bash
# SDL e i suoi tre aiutanti (immagini, suoni, caratteri), compilati per iPad.
#
# pygame e' un vestito attorno a SDL, e per iPad nessuno dei due si trova gia'
# pronto da una fonte ufficiale: si prendono i sorgenti di libsdl-org, alle
# versioni scritte qui sotto, e si compilano. Si fanno due copie di tutto, una
# per l'iPad vero (iphoneos) e una per quello simulato (iphonesimulator),
# perche' per Apple sono due macchine diverse.
#
#   ipad/librerie.sh DOVE
#
# In DOVE restano SDL2.xcframework e compagni, gli header, e i file .pc e
# cross-*.txt con cui la compilazione di pygame li trova.
set -euo pipefail

DOVE="$(mkdir -p "$1" && cd "$1" && pwd)"
LAVORO="$(mktemp -d)"
MINIMO=17.0        # la stessa di numpy per iOS: sotto non si puo' scendere

prendi() {         # nome, versione
  git -c advice.detachedHead=false clone -q --depth 1 -b "release-$2" \
    "https://github.com/libsdl-org/$1" "$LAVORO/$1"
}
prendi SDL 2.32.10
prendi SDL_image 2.8.12
prendi SDL_mixer 2.8.2
prendi SDL_ttf 2.24.0
# solo i caratteri hanno bisogno di roba in piu' (FreeType e HarfBuzz): le
# immagini le legge iOS, e i suoni il gioco se li sintetizza da solo
git -C "$LAVORO/SDL_ttf" submodule update -q --init --recursive --depth 1

mkdir -p "$DOVE/include"
cp "$LAVORO"/SDL/include/*.h "$DOVE/include/"
cp "$LAVORO/SDL_image/include/SDL_image.h" "$LAVORO/SDL_mixer/include/SDL_mixer.h" \
   "$LAVORO/SDL_ttf/SDL_ttf.h" "$DOVE/include/"

compila() {        # progetto, bersaglio, framework
  local progetto=$1 bersaglio=$2 nome=$3 sdk pezzi=()
  for sdk in iphoneos iphonesimulator; do
    echo "== $nome per $sdk"
    # gli aiutanti cercano SDL2 in Xcode/iOS: gli si mette li' quella giusta.
    # PLATFORM=iOS va detto a mano, da soli lo sanno per l'iPad vero ma non per
    # il simulatore
    if [ "$nome" != SDL2 ]; then
      local posto; posto="$(dirname "$progetto")/iOS"
      mkdir -p "$posto"
      rm -rf "${posto:?}/SDL2.framework"
      ln -s "$DOVE/$sdk/SDL2.framework" "$posto/SDL2.framework"
    fi
    if ! xcodebuild -project "$progetto" -target "$bersaglio" -configuration Release -sdk "$sdk" \
        PLATFORM=iOS ARCHS=arm64 ONLY_ACTIVE_ARCH=NO IPHONEOS_DEPLOYMENT_TARGET=$MINIMO \
        SYMROOT="$LAVORO/prodotti-$nome" OBJROOT="$LAVORO/oggetti-$nome" \
        CONFIGURATION_BUILD_DIR="$DOVE/$sdk" \
        CODE_SIGNING_ALLOWED=NO build > "$LAVORO/$nome-$sdk.log" 2>&1; then
      grep -E "error:|warning: .*not found" "$LAVORO/$nome-$sdk.log" | head -40 || true
      tail -40 "$LAVORO/$nome-$sdk.log"
      exit 1
    fi
    otool -D "$DOVE/$sdk/$nome.framework/$nome"
    pezzi+=(-framework "$DOVE/$sdk/$nome.framework")
  done
  rm -rf "$DOVE/$nome.xcframework"
  xcodebuild -create-xcframework "${pezzi[@]}" -output "$DOVE/$nome.xcframework"
}
compila "$LAVORO/SDL/Xcode/SDL/SDL.xcodeproj" Framework-iOS SDL2
compila "$LAVORO/SDL_image/Xcode/SDL_image.xcodeproj" Framework SDL2_image
compila "$LAVORO/SDL_mixer/Xcode/SDL_mixer.xcodeproj" Framework SDL2_mixer
compila "$LAVORO/SDL_ttf/Xcode/SDL_ttf.xcodeproj" Framework SDL2_ttf

# Come si presentano a Meson, che compila pygame: un file .pc per libreria, e
# un "cross file" per macchina che gli dice dove cercarli. `-framework` passa
# dal linker con -Wl perche' pkg-config, che toglie i doppioni, altrimenti
# separa l'opzione dal suo nome.
for sdk in iphoneos iphonesimulator; do
  mkdir -p "$DOVE/pc-$sdk"
  for voce in sdl2:SDL2:2.32.10 SDL2_image:SDL2_image:2.8.12 \
              SDL2_mixer:SDL2_mixer:2.8.2 SDL2_ttf:SDL2_ttf:2.24.0; do
    IFS=: read -r pc nome versione <<< "$voce"
    cat > "$DOVE/pc-$sdk/$pc.pc" <<PC
Name: $nome
Description: $nome per iPad
Version: $versione
Cflags: -I$DOVE/include
Libs: -F$DOVE/$sdk -Wl,-framework,$nome
PC
  done
  cat > "$DOVE/cross-$sdk.txt" <<X
[binaries]
pkg-config = '$(command -v pkg-config)'

[properties]
pkg_config_libdir = '$DOVE/pc-$sdk'
X
done
rm -rf "$LAVORO"
