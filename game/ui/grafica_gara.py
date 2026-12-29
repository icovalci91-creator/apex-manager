"""I pezzi della grafica di gara che servono a piu' di una schermata: i cognomi
come si scrivono in televisione, i distacchi, i colori della cronaca.

Le schermate del weekend stanno nei tre muretti (`muretto_f1`, `muretto_fe`,
`muretto_wec`), quelle della regia in `mappa3d`.
"""
from __future__ import annotations


import pygame

from . import segnali
from . import theme as T

VIOLA = (183, 96, 255)
ROSSO_TV = (225, 6, 0)
CARBONE = (21, 21, 30)          # il nero della grafica ufficiale
GRIGIO = (150, 160, 178)


def cognome(nome: str) -> str:
    """Il cognome in maiuscolo, con il Jr. attaccato se c'e'."""
    parti = nome.split()
    if len(parti) >= 3 and (parti[-1].isdigit()
                            or parti[-1].lower().rstrip(".") in ("jr", "sr", "ii", "iii")):
        return f"{parti[-2]} {parti[-1]}".upper()
    return (parti[-1] if parti else nome).upper()


def distacco(metri: float, giro_m: float, passo: float) -> str:
    """"+1.4", oppure "+1 GIRO" quando e' un giro o piu'."""
    giri = int(metri // giro_m)
    if giri >= 1:
        return f"+{giri} GIRO" if giri == 1 else f"+{giri} GIRI"
    return f"+{metri / max(1.0, passo):.1f}"


def distacco_fra(sim, rif, e, passo: float) -> str:
    """Il distacco di `e` da `rif`, che sa anche della bandiera a scacchi.

    Finche' si corre sono metri. Quando chi sta davanti si e' gia' fermato i
    metri non dicono piu' niente: vale il tempo, o i giri se ne manca qualcuno.
    """
    if rif.status != "finished":
        return distacco(rif.dist - e.dist, sim.track_len, passo)
    if e.status == "finished":
        giri, quando = e.lap, e.finished_time
    else:
        # chi gira ancora si ferma alla fine di questo giro
        giri = min(rif.lap, e.lap + 1)
        quando = sim.time + max(0.0, (e.lap + 1) * sim.track_len - e.dist) / max(1.0, passo)
    if giri < rif.lap:
        meno = rif.lap - giri
        return f"+{meno} GIRO" if meno == 1 else f"+{meno} GIRI"
    return f"+{max(0.0, quando - rif.finished_time):.1f}"


# -------------------------------------------------------- la riga di cronaca
TIPI = {"pass": ("SORPASSO", (53, 196, 106)), "team": ("SQUADRA", (0, 200, 255)),
        "dnf": ("RITIRO", (229, 72, 77)), "pit": ("BOX", (0, 200, 255)),
        "sc": ("SAFETY CAR", (245, 196, 80)), "warn": ("ATTENZIONE", (255, 150, 60)),
        "flag": ("BANDIERA", (240, 244, 250)), "pen": ("PENALITA'", (255, 120, 90)),
        "attack": ("ATTACK MODE", VIOLA), "gialla": ("GIALLA", segnali.GIALLO),
        "olio": ("SCIVOLOSA", segnali.ARANCIO), "verde": ("VERDE", (60, 210, 120)),
        "rossa": ("BANDIERA ROSSA", (255, 90, 90)), "nera": ("NERA", (200, 204, 214)),
        "bianconera": ("BIANCONERA", (226, 230, 238)), "arancio": ("NERA E ARANCIO",
                                                                 segnali.ARANCIO)}


def gomma(surf, centro, raggio: int, colore, lettera: str) -> None:
    x, y = centro
    pygame.draw.circle(surf, (16, 18, 24), (x, y), raggio + 2)
    pygame.draw.circle(surf, colore, (x, y), raggio + 1, 3)
    T.text(surf, lettera, (x, y - 7), 11, T.WHITE, bold=True, align="center")
