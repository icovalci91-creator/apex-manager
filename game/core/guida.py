"""La guida alla prima stagione: nove cose da fare, nell'ordine in cui servono.

Il gioco ha diciotto pagine e nessuna dice da dove cominciare. Qui non si
spiega tutto: si dice la prossima cosa utile, perche' conviene farla adesso e
dove si fa. Un passo si spunta da solo quando la cosa e' stata fatta davvero, e
chi la sa gia' lunga la chiude e non la vede piu'.
"""
from __future__ import annotations


def _visto(pagina: str):
    return lambda gs: pagina in gs.guida.get("visti", [])


def _gara_fatta(gs) -> bool:
    return bool(gs.results) or gs.round > 0


# (chiave, titolo, perche', pagina dove si fa, quando e' fatto)
PASSI = [
    ("macchina", "Guarda dove va forte la macchina",
     "La tacca su ogni barra e' la media della griglia: sotto la tacca c'e' il lavoro da fare.",
     "car", _visto("car")),
    ("sviluppo", "Avvia il primo pacchetto di sviluppo",
     "Un pacchetto ci mette qualche gara ad arrivare: ogni settimana ferma e' prestazione persa.",
     "officina", lambda gs: bool(gs.player.dev_projects) or bool(gs.player.spec_trials)),
    ("soldi", "Leggi il bilancio e il tetto di spesa",
     "Sforare il tetto costa punti e ore di galleria. Gli sponsor si firmano nella stessa pagina.",
     "finance", _visto("finance")),
    ("simulatore", "Fai una sessione al simulatore",
     "Un assetto preparato prima vale decimi gia' dal venerdi', e costa poco.",
     "car", lambda gs: gs.guida.get("simulatore", False)),
    ("gara", "Corri il primo Gran Premio",
     "Prove, qualifica, gara. Prima del via puoi confrontare le strategie; in gara comandi soste, "
     "passo e ordini.", "", _gara_fatta),
    ("analisi", "Riguarda la gara nell'analisi",
     "Dice dove hai guadagnato o perso: al via, ai box o sul passo. La trovi a fine gara "
     "e nello Storico.", "history", lambda gs: gs.guida.get("analisi", False)),
    ("piloti", "Controlla quando scadono i contratti",
     "I rinnovi li fa il direttore sportivo, se non gli togli il compito. Chi scade si muove "
     "prima della fine dell'anno.", "drivers", _visto("drivers")),
    ("strutture", "Scegli una struttura da migliorare",
     "Galleria e simulatore non pagano subito: decidono quanto rende lo sviluppo fra due anni.",
     "facilities", _visto("facilities")),
    ("regole", "Leggi cosa si vota in Commissione",
     "A fine stagione le regole cambiano, e il tuo voto conta: meglio sapere prima cosa conviene.",
     "rules", _visto("rules")),
]


def attiva(gs) -> bool:
    return not gs.guida.get("chiusa", True)


def comincia(gs) -> None:
    gs.guida = {"chiusa": False, "visti": []}


def stato(gs) -> list:
    """[(chiave, titolo, perche', pagina, fatto)], con quello che si e' gia'
    fatto una volta che resta fatto: un pacchetto finito non riapre il passo."""
    fatti = gs.guida.setdefault("fatti", [])
    out = []
    for chiave, titolo, perche, pagina, quando in PASSI:
        if chiave not in fatti and quando(gs):
            fatti.append(chiave)
        out.append((chiave, titolo, perche, pagina, chiave in fatti))
    return out


def conta(gs) -> tuple:
    s = stato(gs)
    return sum(1 for x in s if x[4]), len(s)


def visita(gs, pagina: str) -> None:
    if attiva(gs) and pagina not in gs.guida.setdefault("visti", []):
        gs.guida["visti"].append(pagina)


def segna(gs, cosa: str) -> None:
    if attiva(gs):
        gs.guida[cosa] = True
