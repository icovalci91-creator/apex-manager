#!/bin/bash
# Costruisce l'app per l'iPad vero, la firma e la carica su TestFlight.
#
# Non serve un certificato fatto a mano: l'archivio nasce con una firma finta, e
# al momento di esportarlo Xcode chiede ad Apple quella vera, con la chiave di
# App Store Connect. Per questo la chiave deve avere il ruolo Admin.
set -euo pipefail
cd "$(dirname "$0")"
: "${APPLE_API_KEY_P8:?}" "${APPLE_API_KEY_ID:?}" "${APPLE_API_ISSUER_ID:?}"
APPLE_API_KEY_ID="$(printf %s "$APPLE_API_KEY_ID" | tr -d '[:space:]')"
APPLE_API_ISSUER_ID="$(printf %s "$APPLE_API_ISSUER_ID" | tr -d '[:space:]')"
CHIAVE="$(mktemp -d)/AuthKey_$APPLE_API_KEY_ID.p8"
trap 'rm -f "$CHIAVE"' EXIT
umask 077
# va bene il testo del file .p8 cosi' com'e', o il suo base64
case "$APPLE_API_KEY_P8" in
  *"BEGIN PRIVATE KEY"*) printf '%s\n' "$APPLE_API_KEY_P8" > "$CHIAVE" ;;
  *) printf %s "$APPLE_API_KEY_P8" | base64 --decode > "$CHIAVE" ;;
esac
SQUADRA="$(python controlla_apple.py "$CHIAVE" "$APPLE_API_KEY_ID" "$APPLE_API_ISSUER_ID")"

./archivio.sh

cat > prodotti/opzioni.plist <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>method</key><string>app-store-connect</string>
  <key>destination</key><string>upload</string>
  <key>signingStyle</key><string>automatic</string>
  <key>teamID</key><string>$SQUADRA</string>
  <key>testFlightInternalTestingOnly</key><true/>
  <key>manageAppVersionAndBuildNumber</key><false/>
  <key>uploadSymbols</key><false/>
</dict></plist>
PLIST
xcodebuild -exportArchive -archivePath prodotti/ApexManager.xcarchive \
  -exportOptionsPlist prodotti/opzioni.plist -exportPath prodotti/esportato \
  -allowProvisioningUpdates -authenticationKeyPath "$CHIAVE" \
  -authenticationKeyID "$APPLE_API_KEY_ID" -authenticationKeyIssuerID "$APPLE_API_ISSUER_ID"
echo "Caricata: fra qualche minuto compare in TestFlight"
