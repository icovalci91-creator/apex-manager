"""Il diario di bordo: quello che va storto senza fermare il gioco.

Certe cose, se falliscono, si saltano: una foto dell'asfalto che manca, un
rapporto degli ingegneri che non si riesce a scrivere. E' giusto che il gioco
vada avanti, ma prima spariva anche la notizia, e sull'eseguibile di Windows
non c'e' una finestra nera dove leggerla. Qui ogni guaio finisce una volta
sola in `diario.txt`, accanto ai salvataggi e a `errore.txt`.
"""
from __future__ import annotations

import sys
import traceback

TETTO = 200_000                  # oltre questi byte si ricomincia da capo
_GIA: set = set()


def guaio(dove: str) -> None:
    """Da chiamare dentro un `except`: annota l'errore in corso.

    Lo stesso errore nello stesso posto si scrive una volta per partita: ce ne
    sono che tornano a ogni fotogramma. Non solleva mai niente.
    """
    tipo, exc, _tb = sys.exc_info()
    chiave = (dove, getattr(tipo, "__name__", ""), str(exc)[:80])
    if chiave in _GIA:
        return
    _GIA.add(chiave)
    if sys.platform == "emscripten":
        return
    try:
        import datetime
        from . import config as C
        from .version import etichetta
        file = C.UTENTE / "diario.txt"
        file.parent.mkdir(parents=True, exist_ok=True)
        modo = "w" if file.exists() and file.stat().st_size > TETTO else "a"
        with open(file, modo, encoding="utf-8") as f:
            f.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M} {etichetta()} - {dove}\n"
                    f"{traceback.format_exc()}\n")
    except Exception:
        pass                     # il diario non deve mai fare danni lui
