"""La qualita' grafica della vista 3D: Bassa, Media, Alta, Ultra.

Ogni livello dice quanto lavora la scheda video:

  * `scala3d` - a che frazione della risoluzione si disegna la scena (le
    scritte restano sempre a risoluzione piena), e `massimo` quanti punti al piu';
  * `msaa` - quanti campioni per pixel contro i bordi a scalini;
  * `ombre` - quanto e' fine la mappa delle ombre;
  * `texture` - a che misura si caricano i materiali fotografici (0: niente,
    si dipinge con il calcolo come prima);
  * `cielo` - quanto e' larga la foto del cielo (0: il cielo sfumato);
  * `dettaglio` - i modelli dettagliati: le monoposto con le ali a profilo
    vero, i cerchi a razze e le curve morbide (quattro volte i triangoli), e
    attorno alla pista alberi con il tronco, gradinate, box con i garage,
    cartelloni e postazioni dei commissari;
  * `viva` - la vista realistica (`vista_viva`), che c'e' da Media in su: a che
    scale si disegna (dalla piu' grande: se la scheda arranca si passa alla dopo),
    e per ognuna quanto e' grande l'immagine finita (`uscite`, che poi si ingrandisce) e
    oltre quanti punti non si va (`massimo`), quanto sono fini le ombre, il buio negli angoli (1 a
    mezza misura, 2 intera), quanti raggi per i riflessi sul bagnato, quanti
    campioni per il mosso della ripresa, fino a
    quanti metri cresce l'erba e quanti ciuffi al metro, quanti alberi al
    massimo e a che distanze si semplificano, oltre quanti metri si diradano;
    `vicine` quante macchine, le piu' vicine, hanno il modello da vicino;
    `leggera` usa gli shader ridotti per le schede integrate. Senza, o se la scheda video la
    rifiuta, resta la vista di prima con le altre voci.

La scelta sta nelle impostazioni video (`hd.IMPOSTAZIONI["qualita"]`); vuota
vuol dire automatica: il gioco guarda che scheda video c'e' e sceglie da
solo - Bassa per le schede senza accelerazione, Media per quelle integrate,
Alta per le altre. Se poi i fotogrammi arrivano troppo lenti scende da solo
di un livello, e se lo ricorda (`hd.IMPOSTAZIONI["qualita_auto"]`).
"""
from __future__ import annotations

import re

from . import hd

LIVELLI = ("bassa", "media", "alta", "ultra")
NOMI = {"bassa": "Bassa", "media": "Media", "alta": "Alta", "ultra": "Ultra"}
PRESET = {
    "bassa": dict(scala3d=0.6, massimo=0.6e6, msaa=0, ombre=1024, texture=0, cielo=0,
                  dettaglio=False),
    "media": dict(scala3d=0.8, msaa=2, ombre=2048, texture=1024, cielo=1024,
                  dettaglio=False,
                  viva=dict(vicine=2, scale=(0.8, 0.65, 0.5), uscite=(1.0, 0.8, 0.65),
                            massimo=2.1e6, leggera=True, ombre=2048, ao=0, riflessi=0,
                            erba=0, densita=0, piante=16000, lod=(32, 100, 260), rada=420)),
    "alta": dict(scala3d=1.0, msaa=4, ombre=2048, texture=2048, cielo=2048,
                 dettaglio=True,
                 viva=dict(vicine=8, scale=(1.3,), ombre=3072, ao=1, riflessi=8, mosso=6, erba=45, densita=11,
                           piante=30000, lod=(70, 240, 650))),
    "ultra": dict(scala3d=1.0, msaa=8, ombre=4096, texture=2048, cielo=2048,
                  dettaglio=True,
                  viva=dict(vicine=14, scale=(2.0,), ombre=4096, ao=2, riflessi=18, mosso=10, erba=60, densita=14,
                            piante=42000, lod=(110, 380, 900))),
}

# Cambia ogni volta che cambia la qualita': la vista 3D la confronta con la sua
# e, se e' diversa, si ricarica con i nuovi materiali e le nuove ombre.
VERSIONE = [0]
_SCHEDA = [""]


def scheda(nome: str) -> None:
    """Il nome della scheda video, detto dalla vista 3D quando si accende."""
    _SCHEDA[0] = str(nome or "")


LENTA = 0.036          # secondi a fotogramma oltre i quali si scende


def troppo_lenta(quale: str, media: float) -> None:
    """La vista 3D dice quanto ci mette: se la scelta e' automatica e il tempo
    e' troppo, si passa al livello sotto."""
    if media < LENTA or str(hd.IMPOSTAZIONI.get("qualita") or "") in PRESET:
        return
    i = LIVELLI.index(quale)
    if i == 0:
        return
    hd.IMPOSTAZIONI["qualita_auto"] = LIVELLI[i - 1]
    hd.salva()
    VERSIONE[0] += 1


def automatica() -> str:
    """Il livello per questa scheda, o quello piu' basso a cui si e' scesi."""
    base = _dalla_scheda()
    sceso = str(hd.IMPOSTAZIONI.get("qualita_auto") or "")
    if sceso in PRESET and LIVELLI.index(sceso) < LIVELLI.index(base):
        return sceso
    return base


def _dalla_scheda() -> str:
    # i driver ci infilano i marchi: "AMD Radeon(TM) Vega 8 Graphics"
    s = _SCHEDA[0].lower().replace("(tm)", "").replace("(r)", "")
    if not s or any(k in s for k in ("llvmpipe", "softpipe", "swrast", "basic render",
                                     "gdi generic")):
        return "bassa"
    # le Vega dei processori hanno un numero piccolo, quelle vere il 56 e il 64
    if (any(k in s for k in ("intel", "uhd", "iris", "radeon graphics", "adreno", "mali"))
            or re.search(r"vega ?\d{1,2} graphics|vega ?(3|6|7|8|9|10|11)\b|radeon \d{3}m\b", s)):
        return "media"
    return "alta"


def livello() -> str:
    scelta = str(hd.IMPOSTAZIONI.get("qualita") or "")
    return scelta if scelta in PRESET else automatica()


def attuale() -> dict:
    return PRESET[livello()]


def etichetta() -> str:
    scelta = str(hd.IMPOSTAZIONI.get("qualita") or "")
    if scelta in PRESET:
        return f"Grafica: {NOMI[scelta]}"
    return f"Grafica: auto ({NOMI[automatica()]})"


def prossima() -> None:
    """Passa al livello dopo: automatica, Bassa, Media, Alta, Ultra."""
    giro = [""] + list(LIVELLI)
    ora = str(hd.IMPOSTAZIONI.get("qualita") or "")
    i = giro.index(ora) if ora in giro else 0
    hd.IMPOSTAZIONI["qualita"] = giro[(i + 1) % len(giro)]
    if not hd.IMPOSTAZIONI["qualita"]:
        hd.IMPOSTAZIONI["qualita_auto"] = ""        # si riprova da capo
    hd.salva()
    VERSIONE[0] += 1
