"""Prima di spedire a TestFlight: la chiave funziona, e l'app esiste?

Senza questo controllo, uno sbaglio nei segreti si vedrebbe solo dopo dieci
minuti di Xcode, e in un inglese che non dice che cosa fare. Stampa la squadra
Apple (serve a Xcode per firmare); gli errori vanno su stderr, in italiano.

    python ipad/controlla_apple.py chiave.p8 ID_CHIAVE ID_EMITTENTE
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt

APP = "io.github.icovalci91creator.apexmanager"


def fermo(testo):
    # la forma ::error:: la mette GitHub in cima alla pagina della corsa
    print(f"::error::{testo}", file=sys.stderr)
    sys.exit(1)


def chiedi(percorso, gettone, **filtri):
    url = f"https://api.appstoreconnect.apple.com/v1/{percorso}?" + urllib.parse.urlencode(filtri)
    r = urllib.request.Request(url, headers={"Authorization": f"Bearer {gettone}"})
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            return json.load(f)["data"]
    except urllib.error.HTTPError as e:
        if e.code == 401:
            fermo("Apple non riconosce la chiave: controlla che APPLE_API_KEY_ID, "
                  "APPLE_API_ISSUER_ID e APPLE_API_KEY_P8 siano della stessa chiave.")
        if e.code == 403:
            fermo("La chiave e' giusta ma Apple non la fa entrare: deve avere il ruolo "
                  "Admin, e i contratti su App Store Connect devono essere accettati.")
        fermo(f"Apple risponde {e.code}: {e.read()[:400]!r}")


def main():
    file, kid, iss = sys.argv[1], sys.argv[2].strip(), sys.argv[3].strip()
    ora = int(time.time())
    try:
        gettone = jwt.encode({"iss": iss, "iat": ora, "exp": ora + 600,
                              "aud": "appstoreconnect-v1"},
                             open(file).read(), algorithm="ES256", headers={"kid": kid})
    except Exception as e:
        # solo il tipo: il messaggio potrebbe portarsi dietro un pezzo di chiave
        fermo("APPLE_API_KEY_P8 non e' una chiave leggibile: va incollato tutto il "
              f"testo del file .p8, righe BEGIN e END comprese ({type(e).__name__}).")
    # il filtro di Apple prende anche le targhe che cominciano uguale
    targhe = [t for t in chiedi("bundleIds", gettone, **{"filter[identifier]": APP})
              if t["attributes"]["identifier"] == APP]
    if not targhe:
        fermo(f"Manca il Bundle ID {APP} (passo 1 della guida).")
    app = [a for a in chiedi("apps", gettone, **{"filter[bundleId]": APP})
           if a["attributes"]["bundleId"] == APP]
    if not app:
        fermo("Manca l'app su App Store Connect (passo 2 della guida).")
    print(targhe[0]["attributes"]["seedId"])


if __name__ == "__main__":
    main()
