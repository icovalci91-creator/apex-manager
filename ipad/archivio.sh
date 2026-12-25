#!/bin/bash
# L'app per l'iPad vero, con una firma finta: quella buona la mette
# ipad/testflight.sh. Si fa a ogni corsa, anche senza chiavi, perche' un errore
# che c'e' solo sul dispositivo si veda subito.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p prodotti
[ -d prodotti/ApexManager.xcarchive ] && { echo "l'archivio c'e' gia'"; exit 0; }
xcodebuild -project progetto/ApexManager.xcodeproj -scheme ApexManager -configuration Release \
  -sdk iphoneos -destination 'generic/platform=iOS' -derivedDataPath prodotti/dd \
  -archivePath prodotti/ApexManager.xcarchive \
  CODE_SIGN_IDENTITY=- AD_HOC_CODE_SIGNING_ALLOWED=YES CODE_SIGN_STYLE=Manual \
  archive > prodotti/archivio.log 2>&1 \
  || { grep -E "error:|rror " prodotti/archivio.log | head -40; tail -60 prodotti/archivio.log; exit 1; }
APP=prodotti/ApexManager.xcarchive/Products/Applications/ApexManager.app
du -sh "$APP"
codesign --verify --deep --strict "$APP"
# niente librerie sciolte: Apple boccerebbe l'app dopo il caricamento
if find "$APP" \( -name '*.so' -o -name '*.dylib' -o -name '*.a' \) | grep .; then
  echo "::error::librerie sciolte dentro all'app"; exit 1
fi
