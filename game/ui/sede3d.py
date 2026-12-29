"""La sede vista dall'alto: un plastico che cresce con quello che si costruisce.

Gli edifici sono dieci, uno per struttura, e non sono figurine: l'ufficio
tecnico ha tanti piani quanto vale, la fabbrica si allunga, il cluster si riempie
di torri di raffreddamento, e ogni tecnologia comprata lascia qualcosa sul tetto
o in cortile. Dove c'e' un cantiere c'e' la gru.

La scena la fotografa la giostra dell'officina (`officina3d`), con lo stesso
shader: qui i vertici si portano dietro il loro colore al posto della livrea.
Unita': una vale una decina di metri, poi si rimpicciolisce tutto.
"""
from __future__ import annotations

import math
import random

from . import monoposto_viva as V
from .officina3d import _numeri, np

SCALA = 0.42
ALZATO = 0.12               # il prato sta sopra al pavimento dello studio
SGUARDO = {"centro": (0.0, 0.15, 0.0), "lontano": 9.9, "alto": 34.0, "fov": 28.0,
           "raggio": 4.6}

BIANCO = (.62, .66, .72)
SCURO = (.10, .12, .16)
VETRO = (.10, .27, .40)
LUCE = (1.0, .78, .42)
GRIGIO = (.36, .40, .46)
PRATO = (.055, .10, .065)
ASFALTO = (.050, .055, .066)
ALBERO = (.045, .125, .055)
GIALLO = (.85, .55, .03)
AZZURRO = (.02, .50, .72)

# dove sta l'etichetta di ogni struttura, in cima all'edificio
CIMA = {
    "factory": (-3.7, 1.5, -.7), "windtunnel": (2.1, 1.3, -2.6), "aero_dept": (5.5, 1.2, -2.9),
    "design_office": (-4.8, 2.3, 2.4), "cfd": (-1.6, 1.2, 2.4), "simulator": (1.95, 1.2, 2.5),
    "pit_crew": (5.1, 1.0, 2.3), "academy": (-5.6, 1.0, -3.4), "logistics": (-2.2, .9, -3.6),
    "private_track": (5.6, .3, .1),
}


class _Plastico:
    def __init__(self):
        self.pezzi = []

    def add(self, fac, colore, fai) -> None:
        m = V._Fine(1)
        fai(m)
        if not m.tris:
            return
        v = _numeri(m)
        self.pezzi.append((fac, colore, v))

    def scatola(self, fac, colore, *q) -> None:
        self.add(fac, colore, lambda m: m.scatola(*q, 0))


def _quota(lvl: float) -> float:
    return max(0.0, min(1.0, (lvl - 50.0) / 49.0))


def _finestre(p, fac, x0, x1, z, piani, da=.18, passo=.40, accese=3) -> None:
    n = max(2, int((x1 - x0) / .30))
    for colore, resto in ((LUCE, True), (VETRO, False)):
        p.add(fac, colore, lambda m: [
            m.scatola(x0 + .08 + (x1 - x0 - .1) * k / n, x0 + .08 + (x1 - x0 - .1) * k / n + .18,
                      da + passo * j, da + passo * j + .20, z, z + .015, 0)
            for k in range(n) for j in range(piani)
            if ((k * 7 + j * 5) % accese != 0) == resto])


def _gru(p, fac, x, z, h) -> None:
    def fai(m):
        m.trave((x, 0, z), (x, h, z), .05, 0, 4)
        m.trave((x - .5, h, z), (x + 1.3, h, z), .035, 0, 4)
        m.trave((x, h + .3, z), (x + 1.2, h, z), .012, 0, 4)
        m.trave((x + 1.0, h, z), (x + 1.0, h * .55, z), .010, 0, 4)
        m.scatola(x - .55, x - .35, h - .16, h, z - .07, z + .07, 0)
    p.add(fac, GIALLO, fai)
    p.add(fac, GIALLO, lambda m: [m.scatola(x - .7 + .35 * k, x - .45 + .35 * k, 0, .10,
                                            z + .45, z + .48, 0) for k in range(5)])


def scena(livelli: dict, tecno: set, cantieri: set, squadra, scelto: str, tinta) -> list:
    """Il plastico come lista di pezzi per la giostra. `squadra` e' il colore della
    scuderia, da 0 a 255."""
    p = _Plastico()
    sq = tuple((c / 255.0) ** 2.2 for c in squadra[:3])
    L = {k: _quota(float(v)) for k, v in livelli.items()}
    ha = tecno.__contains__

    p.scatola("", PRATO, -7.2, 7.2, -.25, 0, -5, 5)
    p.add("", ASFALTO, lambda m: [m.scatola(*q, 0) for q in (
        (-7, 7, 0, .012, .62, 1.12), (-.25, .25, 0, .013, -4.8, 4.8),
        (3.6, 4.0, 0, .013, -4.8, .7), (-7, -.2, 0, .0125, -2.30, -2.0))])
    p.add("", (.6, .6, .6), lambda m: [m.scatola(-6.8 + k * .63, -6.55 + k * .63, .012, .016,
                                                 .86, .88, 0) for k in range(22)])

    # la fabbrica: un capannone a denti di sega, piu' lungo quanto piu' vale
    q = L["factory"]
    n = 4 + int(round(3 * q))
    x1 = -6.4 + n * .785
    p.scatola("factory", BIANCO, -6.4, x1, 0, 1.0, -1.7, .3)
    p.add("factory", GRIGIO, lambda m: [m.piastra(
        [(-6.4 + k * .785, 1.0), (-6.4 + (k + 1) * .785, 1.0), (-6.4 + (k + 1) * .785, 1.34)],
        2.0, 0, -.7) for k in range(n)])
    _finestre(p, "factory", -6.35, x1, .30, 1, .35)
    p.scatola("factory", sq, -6.42, x1 + .02, .80, .90, .30, .32)
    if ha("robot"):
        p.scatola("factory", BIANCO, x1, x1 + .55, 0, .62, -1.5, -.2)
    if ha("stampa"):
        p.add("factory", GRIGIO, lambda m: [m.tubo([(-6.0 + .35 * k, 1.1, -1.4),
                                                    (-6.0 + .35 * k, 1.75, -1.4)], .06, 0, 12)
                                            for k in range(2)])
    if ha("banchi"):
        p.add("factory", (.7, .7, .72), lambda m: [m.tubo([(-3.4 + .4 * k, 1.1, -1.4),
                                                           (-3.4 + .4 * k, 1.95, -1.4)], .09, 0,
                                                          14) for k in range(3)])

    # la galleria: un anello di tubi, piu' grosso col livello
    r = .24 + .12 * L["windtunnel"]

    def anello(m):
        def giro(cx, cz, a0, a1, k=9):
            return [(cx + .42 * math.cos(math.radians(a0 + (a1 - a0) * i / k)), .62,
                     cz + .42 * math.sin(math.radians(a0 + (a1 - a0) * i / k)))
                    for i in range(k + 1)]
        X0, X1, Z0, Z1 = .9, 3.3, -4.2, -2.5
        pt = (giro(X1 - .42, Z1 - .42, 90, 0) + giro(X1 - .42, Z0 + .42, 0, -90)
              + giro(X0 + .42, Z0 + .42, -90, -180) + giro(X0 + .42, Z1 - .42, 180, 90))
        m.tubo(pt + [pt[0]], r, 0, 26)
    p.add("windtunnel", (.68, .72, .78), anello)
    p.scatola("windtunnel", sq, 1.55, 2.65, 0, 1.12, -2.98, -1.95)
    p.scatola("windtunnel", VETRO, 1.65, 2.55, .35, .85, -1.95, -1.935)
    p.add("windtunnel", SCURO, lambda m: [m.scatola(x, x + .12, 0, .35, -4.05, -3.93, 0)
                                          for x in (1.4, 2.1, 2.8)])
    if ha("laser"):
        p.scatola("windtunnel", AZZURRO, 1.70, 2.50, 1.12, 1.16, -2.8, -2.1)
    if ha("gemello"):
        p.scatola("windtunnel", SCURO, 2.75, 3.35, 0, .55, -2.0, -1.5)

    # il reparto aerodinamica, di fianco alla galleria
    piani = 1 + int(round(2 * L["aero_dept"]))
    h = .18 + .42 * piani
    p.scatola("aero_dept", BIANCO, 4.4, 6.6, 0, h, -4.0, -2.4)
    p.scatola("aero_dept", GRIGIO, 4.34, 6.66, h, h + .06, -4.06, -2.34)
    _finestre(p, "aero_dept", 4.4, 6.6, -2.40, piani)
    if ha("stampa_modelli"):
        p.scatola("aero_dept", VETRO, 5.0, 6.0, h + .06, h + .30, -3.7, -2.9)

    # l'ufficio tecnico: vetro, un piano ogni dodici punti
    piani = 2 + int(round(3 * L["design_office"]))
    h = .43 * piani
    p.scatola("design_office", VETRO, -6.2, -3.4, 0, h, 1.7, 3.2)
    p.add("design_office", (.70, .74, .80), lambda m: [
        m.scatola(-6.25, -3.35, y, y + .06, 1.65, 3.25, 0)
        for y in [.43 * k for k in range(piani + 1)]])
    p.add("design_office", LUCE, lambda m: [
        m.scatola(-6.1 + .31 * k, -5.93 + .31 * k, .12 + .43 * j, .38 + .43 * j, 3.2, 3.215, 0)
        for k in range(9) for j in range(piani) if (k * 7 + j * 5) % 4])
    p.scatola("design_office", sq, -5.5, -4.1, h + .06, h + .22, 3.10, 3.20)

    # il cluster: una torre di raffreddamento ogni tecnologia, e le luci accese
    torri = 2 + sum(ha(t) for t in ("gpu", "vortici", "ia_forme", "lago_dati"))
    lungo = 1.2 + .8 * L["cfd"]
    p.scatola("cfd", SCURO, -2.5, -2.5 + lungo, 0, .75, 1.7, 3.2)
    p.add("cfd", AZZURRO, lambda m: [m.scatola(-2.42 + .17 * k, -2.37 + .17 * k, .12, .62, 3.2,
                                               3.215, 0) for k in range(int((lungo - .1) / .17))])
    p.add("cfd", GRIGIO, lambda m: [m.tubo([(-2.2 + .5 * (k % 3), .75, 2.05 + .7 * (k // 3)),
                                            (-2.2 + .5 * (k % 3), .95, 2.05 + .7 * (k // 3))],
                                           .17, 0, 20) for k in range(torri)])

    # il simulatore: la cupola
    r = .55 + .24 * L["simulator"]
    p.scatola("simulator", BIANCO, 1.0, 2.9, 0, .35, 1.6, 3.4)
    p.add("simulator", (.74, .77, .82), lambda m: m.sfera(
        (1.95, .33, 2.5), r, r * .95, r, 0, 16, 36, alto=(0, math.pi / 2)))
    if ha("sei_assi"):
        p.scatola("simulator", sq, 1.0, 2.9, .35, .40, 3.28, 3.4)
    if ha("in_anello"):
        p.scatola("simulator", SCURO, 2.95, 3.45, 0, .50, 1.8, 2.8)

    # il reparto corse, con una porta per ogni livello
    porte = 3 + int(round(3 * L["pit_crew"]))
    x1 = 3.85 + .5 * porte
    p.scatola("pit_crew", (.55, .58, .63), 3.7, x1, 0, .7, 1.7, 3.0)
    p.scatola("pit_crew", sq, 3.65, x1 + .05, .7, .84, 1.65, 3.05)
    p.add("pit_crew", LUCE, lambda m: [m.scatola(3.82 + .5 * k, 4.18 + .5 * k, 0, .5, 3.0, 3.012,
                                                 0) for k in range(porte)])
    if ha("piazzola"):
        p.scatola("pit_crew", ASFALTO, 3.7, 6.7, 0, .014, 3.3, 4.2)
        p.add("pit_crew", (.7, .7, .7), lambda m: [m.scatola(4.4 + .9 * k, 4.44 + .9 * k, .014,
                                                             .018, 3.4, 4.1, 0) for k in range(3)])

    # la scuola dei ragazzi, col campetto
    piani = 1 + int(round(L["academy"]))
    p.scatola("academy", (.60, .48, .36), -6.6, -4.7, 0, .10 + .42 * piani, -4.0, -3.0)
    _finestre(p, "academy", -6.6, -4.7, -3.0, piani, .16)
    p.scatola("academy", (.03, .16, .30), -4.5, -3.5, 0, .013, -4.1, -3.1)

    # la logistica: i bilici in fila
    n = 2 + int(round(4 * L["logistics"]))
    p.scatola("logistics", GRIGIO, -3.2, -1.2, 0, .55, -4.6, -4.0)
    p.add("logistics", sq, lambda m: [m.scatola(-3.1 + .36 * k, -2.86 + .36 * k, .10, .42,
                                                -3.75, -2.95, 0) for k in range(n)])
    p.add("logistics", (.7, .7, .72), lambda m: [m.scatola(-3.1 + .36 * k, -2.86 + .36 * k, .08,
                                                           .34, -2.92, -2.74, 0)
                                                 for k in range(n)])
    if ha("sala_remota"):
        p.add("logistics", BIANCO, lambda m: m.sfera((-1.5, .60, -4.3), .26, .12, .26, 0, 8, 20))

    # la pista di casa, se c'e': un anello che esce dal cortile
    if float(livelli.get("private_track", 0.0)) > 0.0:
        def pista(m):
            pt = []
            for k in range(49):
                a = 2 * math.pi * k / 48
                pt.append((5.55 + 1.35 * math.cos(a), .012,
                           -.55 + (.85 + .18 * math.sin(3 * a)) * math.sin(a)))
            m.tubo(pt, .10, 0, 6)
        p.add("private_track", (.09, .095, .11), pista)
        if ha("bagnatura"):
            p.scatola("private_track", AZZURRO, 5.3, 5.8, 0, .16, -.75, -.35)

    rr = random.Random(4)
    fermi = ((-6.8, .2, -2.5, 1.3), (-7, 7, .4, 1.3), (-.5, .5, -5, 5), (.4, 7, -4.8, -1.4),
             (-6.7, -.3, 1.3, 3.7), (.6, 7, 1.3, 4.4), (-6.9, -.5, -4.8, -2.6),
             (3.9, 7.1, -1.7, .7))

    def alberi(m):
        n = 0
        for _ in range(1600):
            x, z = rr.uniform(-7, 7), rr.uniform(-4.8, 4.8)
            if any(a < x < b and c < z < d for a, b, c, d in fermi):
                continue
            h = rr.uniform(.16, .30)
            m.sfera((x, h * .9, z), h * .6, h, h * .6, 0, 6, 9)
            n += 1
            if n >= 70:
                break
    p.add("", ALBERO, alberi)

    for fac in cantieri:
        x, y, z = CIMA[fac]
        _gru(p, fac, x + .9, z + .6, y + .9)

    fuori = []
    for acceso in (True, False):
        roba = [(c, v) for f, c, v in p.pezzi if (f == scelto and f != "") == acceso]
        if not roba:
            continue
        v = np.vstack([a for _c, a in roba])
        v[:, :3] *= SCALA
        v[:, 1] += ALZATO
        loc = np.vstack([np.tile(np.array(c, "f4"), (len(a), 1)) for c, a in roba])
        fuori.append({"v": v, "loc": loc, "dipinta": 1.0, "scelto": 1.0 if acceso else 0.0,
                      "tinta": tinta})
    return fuori


def ancore() -> dict:
    return {k: (x * SCALA, y * SCALA + ALZATO, z * SCALA) for k, (x, y, z) in CIMA.items()}
