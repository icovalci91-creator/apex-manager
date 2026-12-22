"""Il test di velocita' della vista 3D: `ApexManager.exe --misura-3d`.

Mette in fila i quattro livelli di grafica sulla stessa scena pesante - la
partenza di un gran premio nei boschi, con venti macchine e la ripresa che le
insegue - e scrive quanti fotogrammi al secondo fa questa scheda video. Il
risultato finisce in misura3d.txt, nella cartella dei dati del gioco e in
quella da cui lo si lancia, e si apre da solo su Windows.

Si misura il fotogramma intero come lo vive il gioco: scegliere che cosa si
vede, disegnare, e riportare l'immagine in memoria.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

PISTA = "spa"
MISURE = ((1280, 720), (1920, 1080), (2560, 1440))
SECONDI = 4.0               # quanto si insiste su ogni prova


def _insegui(geo, frazione: float) -> tuple:
    from . import regia
    lungo = regia.lunghezza(geo)
    (x, y, z), _ = geo.sul_giro(frazione - 12.0 / lungo, 0.0)
    (a, b, c), _ = geo.sul_giro(frazione + 20.0 / lungo, 0.0)
    return (x, y + 2.8, z), (a, b + 0.5, c), 1.0, geo.span * 5 + 4000, 46.0, (0.0, 0.3)


def _prova(v, misura, secondi: float) -> list:
    from . import regia
    from .vista_viva import _Ferma
    lungo = regia.lunghezza(v.geo)
    tempi, inizio, t = [], time.perf_counter(), 0.0
    while time.perf_counter() - inizio < secondi or len(tempi) < 6:
        f = 0.12 + t * 70.0 / lungo
        v.auto = [((f + k * 14.0 / lungo) % 1.0, (-1.6, 1.4)[k % 2], (190, 20, 30),
                   (240, 240, 240), k % 4) for k in range(20)]
        v.camera = _Ferma(_insegui(v.geo, f))
        a = time.perf_counter()
        v.disegna(misura)
        tempi.append(time.perf_counter() - a)
        v.aggiorna(1 / 60)
        t += 1 / 60
        if len(tempi) >= 6 and time.perf_counter() - inizio > secondi * 3:
            break
    return sorted(tempi[3:])            # i primi caricano le tele


def misura(secondi: float = SECONDI, misure=MISURE, livelli=None, dice=print) -> str:
    """Il rapporto, una riga per livello e per risoluzione."""
    from ..core.state import GameState
    from . import hd, motore_panda, qualita, vista3d
    righe = ["Apex Manager - test di velocita' della vista 3D"]
    if vista3d.motore() != "panda":
        return "\n".join(righe + [f"Panda3D non si accende: {motore_panda.errore() or '-'}"]) + "\n"
    righe.append(f"Scheda video: {motore_panda.scheda()}")
    gs = GameState.new_game("ferrari", True, seed=1)
    track = next(t for t in gs.tracks if t.id == PISTA)
    prima, salva = dict(hd.IMPOSTAZIONI), hd.salva
    hd.salva = lambda: None             # le prove non toccano le impostazioni
    try:
        for livello in livelli or qualita.LIVELLI:
            hd.IMPOSTAZIONI["qualita"] = livello
            a = time.perf_counter()
            v = vista3d.crea(track)
            getattr(v, "prepara", lambda: None)()
            nome = {"VistaViva": "realistica", "VistaPanda": "semplice"}.get(
                type(v).__name__, type(v).__name__)
            righe.append(f"{qualita.NOMI[livello]} ({nome}), caricata in "
                         f"{time.perf_counter() - a:.1f} s")
            for m in misure:
                tempi = _prova(v, m, secondi)
                meta = tempi[len(tempi) // 2]
                lento = tempi[min(len(tempi) - 1, int(len(tempi) * 0.95))]
                righe.append(f"  {m[0]}x{m[1]}: {1 / meta:6.1f} fotogrammi al secondo "
                             f"({meta * 1000:.1f} ms; i piu' lenti {lento * 1000:.1f} ms)")
                dice(righe[-1])
            v.rilascia()
    except Exception as ex:
        righe.append(f"ERRORE {type(ex).__name__}: {ex}")
    finally:
        hd.salva = salva
        hd.IMPOSTAZIONI.clear()
        hd.IMPOSTAZIONI.update(prima)
    righe.append(f"Scelta automatica: {qualita.NOMI[qualita.automatica()]}")
    return "\n".join(righe) + "\n"


def lancia() -> bool:
    """Dal menu: il test gira in un programma a parte, cosi' la partita resta
    dov'e'. Dice se e' partito."""
    import subprocess
    comando = [sys.executable, "--misura-3d"]
    if not getattr(sys, "frozen", False):
        from .. import config as C
        comando.insert(1, str(C.ROOT / "main.py"))
    try:
        subprocess.Popen(comando)
    except OSError:
        return False
    return True


def da_riga_di_comando() -> int:
    import pygame
    from .. import config as C
    pygame.init()
    schermo = pygame.display.set_mode((560, 120))
    pygame.display.set_caption("Apex Manager - test di velocita', circa un minuto")
    schermo.fill((20, 22, 28))
    pygame.display.flip()

    def dice(riga):
        pygame.event.pump()             # se no Windows lo da' per bloccato
        pygame.display.set_caption(riga.strip())
        if sys.stdout is not None:
            print(riga, flush=True)
    testo = misura(dice=dice)
    scritti = []
    for cartella in (Path(C.UTENTE), Path.cwd()):
        try:
            cartella.mkdir(parents=True, exist_ok=True)
            (cartella / "misura3d.txt").write_text(testo, encoding="utf-8")
            scritti.append(cartella / "misura3d.txt")
        except OSError:
            pass
    if scritti and hasattr(os, "startfile"):
        os.startfile(str(scritti[0]))
    return 0 if "ERRORE" not in testo else 1
