"""Le invenzioni viste sulla macchina.

Ogni principio di `core/invenzioni.py` ha la sua forma, e ogni pezzo il suo
posto: messi insieme fanno vedere cosa cambia, anche per un accostamento che
nessuno ha mai disegnato. Le misure sono abbondanti apposta: un condotto vero e'
grande come un dito e nel riquadro non lo troverebbe nessuno.
"""
from __future__ import annotations

import math

from . import monoposto_viva as V, officina3d
from .monoposto import CARBONIO

try:
    import numpy as np
except Exception:
    np = None

# Dove si appoggia: (dietro, davanti, altezza, distanza dal centro, larghezza)
POSTI = {
    "front_wing": (2.20, 2.72, .27, .50, .30), "rear_wing": (-2.42, -2.02, .99, .24, .30),
    "floor": (-1.25, .65, .10, .80, .12), "sidepods": (-.75, .45, .69, .52, .16),
    "suspension": (1.42, 1.98, .56, .34, .18), "gearbox": (-1.98, -1.25, .47, .17, .14),
    "brakes": (1.55, 2.02, .62, .56, .10), "chassis": (1.66, 2.36, .53, .10, .12),
    "active_aero": (-2.46, -2.10, 1.01, .30, .22), "cooling": (-1.45, -.45, .84, .17, .14),
}


def _soffio(m, a, b, y, z, w, s) -> None:
    m.tubo([(b, y - .06, s * (z - w * .3)), (b - .06, y + .02, s * z),
            ((a + b) / 2, y + .05, s * z), (a + .10, y + .04, s * z)], .034, CARBONIO)
    for k in (-1, 0, 1):              # le bocche da cui esce
        m.tubo([(a + .11, y + .04, s * z), (a + .03, y + .03, s * (z + k * w * .30)),
                (a - .05, y + .02, s * (z + k * w * .42))], .020, CARBONIO, 10)


def _stallo(m, a, b, y, z, w, s) -> None:
    m.tubo([(b + .05, y + .10, s * z), (b - .02, y + .10, s * z), (b - .08, y + .05, s * z),
            ((a + b) / 2, y + .03, s * z), (a + .04, y + .03, s * z)], .036, CARBONIO)
    m.trave((a + .03, y + .02, s * (z - w * .5)), (a + .03, y + .02, s * (z + w * .5)), .030,
            CARBONIO, 10)             # la fessura che stacca il flusso


def _flette(m, a, b, y, z, w, s) -> None:
    # la stessa lamina ferma, a meta' e in velocita'
    for k in range(3):
        cala = .055 * k
        righe = [[(b - (b - a) * t, y + .10 - cala * (.3 + t * t), s * (z + w * (u - .5)))
                  for u in (0.0, .5, 1.0)] for t in (0.0, .25, .5, .75, 1.0)]
        m.pelle(righe, .008, CARBONIO)


def _massa(m, a, b, y, z, w, s) -> None:
    if s < 0:
        return                        # ce n'e' una sola, in mezzo
    c, corsa = (a + b) / 2, min(.22, (b - a) / 2)
    m.sfera((c, y + .08, 0.0), .085, .085, .085, CARBONIO, 14, 20)
    m.trave((c - corsa, y + .08, 0.0), (c + corsa, y + .08, 0.0), .018, CARBONIO, 10)
    for lato in (-1, 1):
        n = 40
        m.tubo([(c + lato * (.08 + (corsa - .08) * k / n), y + .08 + .042 * math.cos(k * .9),
                 .042 * math.sin(k * .9)) for k in range(n + 1)], .008, CARBONIO, 6)


def _lega(m, a, b, y, z, w, s) -> None:
    m.tubo([(1.62, .52, s * .26), (1.10, .60, s * .37), (.55, .70, s * .44), (-.20, .80, s * .40),
            (-.95, .72, s * .32), (-1.62, .46, s * .20)], .020, CARBONIO, 12)
    for x, yy, zz in ((1.62, .52, .26), (-1.62, .46, .20)):
        m.trave((x - .10, yy, s * zz), (x + .10, yy, s * zz), .042, CARBONIO, 14)
    c = (a + b) / 2                   # e l'attacco sul pezzo che comanda
    m.trave((c - .07, y + .04, s * z), (c + .07, y + .04, s * z), .040, CARBONIO, 14)


def _doppio(m, a, b, y, z, w, s) -> None:
    righe = [[(b - (b - a) * t, y + .085 + .05 * t * t, s * (z + w * (u - .5) * 1.25))
              for u in (0.0, .25, .5, .75, 1.0)] for t in (0.0, .2, .4, .6, .8, 1.0)]
    m.pelle(righe, .014, CARBONIO)
    for u in (-.55, .55):
        m.vela([((b - (b - a) * t, y - .01, s * (z + w * u)),
                 (b - (b - a) * t, y + .09 + .05 * t * t, s * (z + w * u)))
                for t in (.15, .5, .9)], .008, CARBONIO)


def _vortice(m, a, b, y, z, w, s) -> None:
    n = 7
    for k in range(n):
        x = a + (b - a) * (k + .5) / n
        m.vela([((x + .045, y - .01, s * (z - w * .25)), (x + .040, y + .02, s * (z - w * .25))),
                ((x, y - .01, s * z), (x - .015, y + .125, s * (z + .01))),
                ((x - .045, y - .01, s * (z + w * .30)), (x - .06, y + .17, s * (z + w * .36)))],
               .007, CARBONIO)


def _calore(m, a, b, y, z, w, s) -> None:
    n = 6
    for k in range(n):                # branchie che si aprono scaldandosi
        x, apre = a + (b - a) * (k + .6) / n, .02 + .012 * k
        m.pelle([[(x + .06 - .11 * t, y + .015 + apre * 1.8 * t, s * (z + w * (u - .5) * 1.1))
                  for u in (0.0, .5, 1.0)] for t in (0.0, .5, 1.0)], .008, CARBONIO)


def _guida(m, a, b, y, z, w, s) -> None:
    c = (a + b) / 2
    if s > 0:                         # l'asta parte dal volante
        m.tubo([(.52, .66, .02), (.85, .70, .06), ((c + .85) / 2, max(.72, y + .10), z * .6),
                (c, y + .07, z)] if c > 0 else
               [(.40, .66, .06), (.10, .86, .18), (-.50, 1.02, .20), ((c - .5) / 2 - .3,
                max(.90, y + .06), z * .7), (c, y + .07, z)], .014, CARBONIO, 10)
        m.sfera((.52, .66, .02), .035, .035, .035, CARBONIO)
    m.sfera((c, y + .07, s * z), .045, .045, .045, CARBONIO)
    m.trave((c, y + .07, s * z), (c - .06, y - .03, s * (z + w * .5)), .018, CARBONIO, 10)


def _aspira(m, a, b, y, z, w, s) -> None:
    if s < 0:
        return
    # soffia sempre all'indietro: la ventola sta in coda, o in cima al suo pezzo
    x, cy, r = ((-2.34, .42, .21) if a < -1.0 and y < .60 else
                ((a + b) / 2, y + .17, .15))
    giro = [(2 * math.pi * k / 36) for k in range(37)]
    for xx in (x, x + .10):
        m.tubo([(xx, cy + r * math.cos(t), r * math.sin(t)) for t in giro], .014, CARBONIO, 8)
    m.loft([(xx, [(cy + r * math.cos(t), r * math.sin(t)) for t in giro[:-1]])
            for xx in (x, x + .10)], CARBONIO)
    m.sfera((x + .02, cy, 0.0), .05, .045, .045, CARBONIO)
    for k in range(9):
        t = 2 * math.pi * k / 9
        m.lama((x + .04, cy + .03 * math.cos(t), .03 * math.sin(t)),
               (x + .04, cy + r * .96 * math.cos(t), r * .96 * math.sin(t)), .06, .012, CARBONIO)


_FORME = {"soffio": _soffio, "stallo": _stallo, "flette": _flette, "massa": _massa,
          "lega": _lega, "doppio": _doppio, "vortice": _vortice, "calore": _calore,
          "guida": _guida, "aspira": _aspira}


def _rialza(pr: list, i: int, posto: tuple) -> tuple:
    """Due principi sullo stesso pezzo si dividono lo spazio, uno davanti all'altro."""
    if len(pr) < 2:
        return posto
    a, b, y, z, w = posto
    meta = (a + b) / 2
    return (meta + .02, b, y, z, w) if i == 0 else (a, meta - .02, y, z, w)


def pezzi(pr: list, part: str):
    """I vertici di un'invenzione, pronti da mettere sulla macchina."""
    m = V._Fine(2)
    for i, p in enumerate(pr):
        a, b, y, z, w = _rialza(pr, i, POSTI[part])
        for s in (-1, 1):
            _FORME[p](m, a, b, y, z, w, s)
    return officina3d._numeri(m)


def scena(squadra: str, disegni: dict, idee: list, scelta, tinta, spenta) -> list:
    """La macchina montata con sopra le invenzioni: [(id, principi, pezzo)]. Quella
    scelta e' accesa, le altre prendono il colore di quelle che ci sono gia'."""
    fuori = officina3d.scena_auto(squadra, disegni, "", False, tinta)
    for iid, pr, part in idee:
        v = pezzi(pr, part)
        col = tinta if iid == scelta else spenta
        loc = v.copy()
        # la parte dipinta legge il colore al posto della posizione
        loc[:, :3] = [(c / 255.0) ** 2.2 for c in col[:3]]
        fuori.append({"v": v, "loc": loc, "scelto": 1.0 if iid == scelta else 0.0,
                      "tinta": tinta, "dipinta": 1.15})
    return fuori
