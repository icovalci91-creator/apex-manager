"""Salvataggi: file su desktop, localStorage nel browser.

La build web gira su un filesystem in memoria che sparisce a ogni ricarica
della pagina, quindi li' i salvataggi passano da localStorage. Il resto del
gioco non deve sapere quale dei due e' in uso: parla solo di nomi e di dict.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time

from . import config as C

IS_WEB = sys.platform == "emscripten"
_PREFIX = "apexmanager/save/"
_QUANDO = "apexmanager/quando"      # nel browser: quando si e' salvato cosa

# Il salvataggio automatico sta in coda al nome della carriera, in tre copie che
# girano: se l'ultima e' stata scritta un attimo prima di uno sbaglio, ce ne
# sono altre due. Nel browser una sola, che li' lo spazio e' di pochi megabyte.
COPIE_AUTO = 1 if IS_WEB else 3
_AUTO = re.compile(r" - auto \d+$")


def _window():
    import platform          # iniettato da pygbag, non la stdlib
    return platform.window


# ------------------------------------------------------------------ elenco
def list_saves() -> list[str]:
    """Nomi dei salvataggi disponibili, dal piu' recente al piu' vecchio.

    Viene chiamata mentre si costruisce il menu, prima del primo frame: se
    fallisse trascinerebbe giu' tutto il gioco. Meglio dire che non ci sono
    salvataggi e lasciar giocare.
    """
    if IS_WEB:
        try:
            store = _window().localStorage
            names = []
            for i in range(int(store.length)):
                key = store.key(i)
                if key and key.startswith(_PREFIX):
                    names.append(key[len(_PREFIX):])
            # nel browser non c'e' la data del file: la si segna a parte. Chi
            # non ce l'ha e' di prima, e va in fondo in ordine alfabetico
            quando = _date_web()
            return sorted(names, key=lambda n: (quando.get(n, 0.0), n), reverse=True)
        except Exception:
            return []
    if not C.SAVES.is_dir():
        return []
    paths = sorted(C.SAVES.glob("*.json"), key=os.path.getmtime, reverse=True)
    return [p.stem for p in paths]


# ------------------------------------------------------------- lettura e scrittura
def read_save(name: str) -> dict:
    if IS_WEB:
        raw = _window().localStorage.getItem(_PREFIX + name)
        if raw is None:
            raise FileNotFoundError(name)
        return json.loads(raw)
    try:
        with open(C.SAVES / f"{name}.json", encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError):
        # rovinato, o sparito a meta' di una scrittura: c'e' ancora quello prima
        copia = C.SAVES / "copie" / f"{name}.json"
        if not copia.is_file():
            raise
        with open(copia, encoding="utf-8") as f:
            return json.load(f)


def _date_web() -> dict:
    try:
        return json.loads(_window().localStorage.getItem(_QUANDO) or "{}")
    except Exception:
        return {}


def write_save(name: str, data: dict) -> str:
    """Scrive il salvataggio e restituisce una descrizione di dove e' finito."""
    raw = json.dumps(data, ensure_ascii=False)
    if IS_WEB:
        store = _window().localStorage
        store.setItem(_PREFIX + name, raw)
        store.setItem(_QUANDO, json.dumps({**_date_web(), name: time.time()}))
        return "memoria del browser"
    # parents=True: dentro a un eseguibile la cartella dell'utente non c'e'
    # ancora, e sta due livelli sotto quella dei dati di sistema
    C.SAVES.mkdir(parents=True, exist_ok=True)
    path = C.SAVES / f"{name}.json"
    # Mai scrivere sopra alla partita buona: se il disco si riempie o il computer
    # si spegne a meta', restava mezzo file e la carriera era persa. Si scrive
    # accanto, e solo quando e' tutto sul disco si scambiano i nomi. Quello di
    # prima resta in copie/, e lo si riprende da solo se questo non si legge.
    nuovo = path.with_suffix(".tmp")
    try:
        with open(nuovo, "w", encoding="utf-8") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if path.is_file():
            copie = C.SAVES / "copie"
            try:
                copie.mkdir(exist_ok=True)
                shutil.copy2(path, copie / path.name)
            except OSError:
                pass              # la copia e' un di piu': la partita si salva lo stesso
        os.replace(nuovo, path)
    except OSError:
        nuovo.unlink(missing_ok=True)
        raise
    return path.name


# -------------------------------------------------------------- nomi e automatico
def nome_carriera(name: str) -> str:
    """Il nome della carriera dal nome del file: senza la coda dell'automatico."""
    return _AUTO.sub("", name)


def nome_libero(base: str) -> str:
    """Un nome che nessuna carriera usa ancora: `ferrari`, `ferrari 2`...

    Prima il nome era squadra e stagione, e due carriere con la stessa squadra
    nello stesso anno si scrivevano addosso senza che nessuno lo dicesse.
    """
    presi = {nome_carriera(n).lower() for n in list_saves()}
    nome, k = base, 2
    while nome.lower() in presi:
        nome, k = f"{base} {k}", k + 1
    return nome


def nome_di(gs) -> str:
    """Come si chiama questa carriera; se non ha ancora un nome glielo si da'."""
    if not getattr(gs, "nome_partita", ""):
        gs.nome_partita = nome_libero(str(gs.player_team))
    return gs.nome_partita


def autosalva(gs) -> bool:
    """Il salvataggio che si fa da solo, dopo ogni gara e quando si esce.

    Non deve mai fermare il gioco: se non riesce lo dice chi lo chiama, e la
    carriera va avanti.
    """
    try:
        nome = nome_di(gs)
        dati = gs.to_dict()
        if not IS_WEB:
            # il piu' vecchio si riscrive, gli altri restano dove sono: niente
            # giro di nomi, che a meta' lascerebbe un buco
            posti = [C.SAVES / f"{nome} - auto {k}.json" for k in range(1, COPIE_AUTO + 1)]
            liberi = [p for p in posti if not p.is_file()]
            scelto = liberi[0] if liberi else min(posti, key=os.path.getmtime)
            write_save(scelto.stem, dati)
        else:
            write_save(f"{nome} - auto 1", dati)
        return True
    except Exception:
        return False
