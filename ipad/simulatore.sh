#!/bin/bash
# Costruisce l'app per l'iPad simulato, la installa, e la fa giocare da sola
# (game/ui/prova_ipad.py). Foto e resoconto finiscono in ipad/prodotti/prova.
set -euo pipefail
cd "$(dirname "$0")"
ID=io.github.icovalci91creator.apexmanager
F=prodotti/prova
mkdir -p "$F"
xcodebuild -project progetto/ApexManager.xcodeproj -scheme ApexManager -configuration Release \
  -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' -derivedDataPath prodotti/dd \
  CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual build > prodotti/simulatore.log 2>&1 \
  || { grep -E "error:|rror " prodotti/simulatore.log | head -40; tail -60 prodotti/simulatore.log; exit 1; }
APP=prodotti/dd/Build/Products/Release-iphonesimulator/ApexManager.app
du -sh "$APP"
ls "$APP"

# l'iPad Air da 11 pollici, o il primo iPad che c'e'
xcrun simctl list devices available > prodotti/dispositivi.txt
UDID=$( { grep 'iPad Air 11' prodotti/dispositivi.txt || grep iPad prodotti/dispositivi.txt; } \
  | grep -oE '[0-9A-F-]{36}' | tail -1)
grep "$UDID" prodotti/dispositivi.txt
xcrun simctl boot "$UDID" || true
xcrun simctl bootstatus "$UDID" -b > /dev/null
xcrun simctl install "$UDID" "$APP"
xcrun simctl launch --console-pty --terminate-running-process "$UDID" $ID --prova-ipad > "$F/uscita.txt" 2>&1 &
PID=$!
for i in $(seq 1 60); do        # al massimo cinque minuti
  sleep 5
  xcrun simctl io "$UDID" screenshot --type=jpeg "$F/schermo-$(printf %02d "$i").jpg" > /dev/null 2>&1 || true
  if grep -q "PROVA IPAD:" "$F/uscita.txt" || ! kill -0 $PID 2>/dev/null; then break; fi
done
sleep 2
CASA=$(xcrun simctl get_app_container "$UDID" $ID data)
cp -R "$CASA/Documents" "$F/documenti" 2>/dev/null || true
cat "$F/uscita.txt"
if ! grep -q "PROVA IPAD: tutto bene" "$F/uscita.txt"; then
  find ~/Library/Logs/DiagnosticReports -name 'ApexManager*' -exec cp {} "$F/" \; 2>/dev/null || true
  for r in "$F"/ApexManager*.ips; do [ -f "$r" ] && head -c 6000 "$r"; done
  xcrun simctl spawn "$UDID" log show --last 6m --style compact \
    --predicate 'process == "ApexManager"' | tail -60 || true
  exit 1
fi
