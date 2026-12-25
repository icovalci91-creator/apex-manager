"""Gli alberi della vista 3D realistica: i modelli, costruiti dal codice.

Un albero e' un tronco con i rami e, sopra, dei cartoncini con un ciuffo di
foglie fotografate (`assets/natura`, vedi tools/fetch_natura.py). Ogni specie si
fa in quattro livelli di dettaglio, con sempre meno cartoncini e sempre piu' grandi:
da vicino seicento, in fondo alla valle una dozzina. Sono alti uno: la misura vera la
da' l'istanza, e lo stesso modello serve per tutto il bosco.

Un vertice sono dieci float: posizione, normale, coordinate sulla foto, strato
(quale foto), e quanta luce del cielo gli arriva - dentro alla chioma e' buio.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .. import config as C

QUERCIA, FRASSINO, PINO, CORTECCIA, PALMA = range(5)       # gli strati della tela
TIGLIO, OLMO, FRASSINO_ALTO, ABETE, PALMA_ALTA = range(5)  # le specie
LATO = 512
_MODELLI: list = []


def _norm(v):
    return v / max(1e-9, float(np.linalg.norm(v)))


def _tubo(a, b, ra: float, rb: float, lati: int = 7) -> list:
    """Un pezzo di tronco o di ramo, da `a` a `b`, che si assottiglia."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    lungo = float(np.linalg.norm(d))
    d /= lungo
    u = _norm(np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)))
    w = np.cross(d, u)
    fuori = []
    for k in range(lati):
        n0, n1 = (u * math.cos(t) + w * math.sin(t)
                  for t in (2 * math.pi * k / lati, 2 * math.pi * (k + 1) / lati))
        q = ((a + n0 * ra, n0, k / lati, 0.0), (a + n1 * ra, n1, (k + 1) / lati, 0.0),
             (b + n1 * rb, n1, (k + 1) / lati, lungo / 2), (b + n0 * rb, n0, k / lati, lungo / 2))
        for i in (0, 1, 2, 0, 2, 3):
            p, n, tu, tv = q[i]
            fuori.append((*p, *n, tu * 2, tv, CORTECCIA, 0.8))
    return fuori


def _carta(c, verso, lato: float, strato: int, centro, raggio, caso, largo: float = 0.75) -> list:
    """Un ciuffo: un cartoncino che nasce in `c` e cresce verso `verso`. La
    normale guarda via dal centro della chioma, non dal cartoncino: cosi' tanti
    fogli piatti prendono la luce come una palla sola."""
    d = _norm(np.array(verso, float))
    r = caso.normal(size=3)
    r = _norm(r - d * r.dot(d))
    c = np.array(c, float)
    m = lato * largo / 2
    punti = (c - r * m, c + r * m, c + r * m + d * lato, c - r * m + d * lato)
    foto = ((0.02, 1.0), (0.98, 1.0), (0.98, 0.0), (0.02, 0.0))
    fuori = []
    for i in (0, 1, 2, 0, 2, 3):
        v = (punti[i] - centro) / raggio
        lontano = float(np.linalg.norm(v))
        n = _norm(v / max(lontano, 1e-3) * 0.8 + np.array((0.0, 0.35, 0.0)))
        luce = 0.25 + 0.75 * min(1.0, lontano) ** 1.6 * (0.72 + 0.28 * max(-0.6, v[1]))
        fuori.append((*punti[i], *n, *foto[i], strato, luce))
    return fuori


def _latifoglia(seme: int, carte: int, strato: int, lato: float, snello: float = 1.0,
                rami: bool = True):
    """Una quercia, un tiglio: il tronco e una chioma fatta di masse tonde."""
    caso = np.random.default_rng(seme)
    fuori = _tubo((0, -0.03, 0), (0.01, 0.32, 0), 0.026, 0.018, 7 if rami else 3)
    centro = np.array((0.0, 0.6, 0.0))
    raggio = np.array((0.42 * snello, 0.38, 0.42 * snello))
    masse = []
    for _ in range(13):
        d = _norm(caso.normal(size=3))
        d[1] = d[1] * 0.8 + 0.12
        m = centro + d * raggio * caso.uniform(0.45, 0.72)
        masse.append((m, caso.uniform(0.13, 0.21)))
        if rami:
            fuori += _tubo((0.01, 0.3 + 0.1 * caso.random(), 0), m, 0.011, 0.004, 4)
    masse.append((centro, 0.2))
    for k in range(carte):
        m, r = masse[k % len(masse)]
        d = _norm(caso.normal(size=3))
        p = m + d * r * caso.uniform(0.45, 0.95)
        verso = d * 0.8 + caso.normal(size=3) * 0.45 + np.array((0.0, 0.15, 0.0))
        fuori += _carta(p - d * lato * 0.45, verso, lato * caso.uniform(0.8, 1.25), strato,
                        centro, raggio * 1.05, caso)
    return np.array(fuori, np.float32)


def _abete(seme: int, carte: int, piani: int = 26):
    """Un abete: palchi di rami che si accorciano salendo."""
    caso = np.random.default_rng(seme)
    fuori = _tubo((0, -0.03, 0), (0, 0.97, 0), 0.016, 0.002, 6)
    per_piano = max(3, carte // piani)
    for i in range(piani):
        t = i / (piani - 1)
        h = 0.10 + 0.86 * t
        raggio = 0.21 * (1 - t) ** 0.85 + 0.02
        for _ in range(max(4, int(per_piano * (1.35 - t * 0.9)))):
            a = caso.random() * 2 * math.pi
            # in cima i rametti si raddrizzano, e l'abete finisce a punta
            d = np.array((math.cos(a), -0.28 + 0.5 * t + 9.0 * max(0.0, t - 0.72), math.sin(a)))
            for q in ((0.15, 0.55) if t < 0.75 else (0.0,)):
                pezzo = _carta(np.array((0, h, 0)) + d * raggio * q,
                               d + caso.normal(size=3) * 0.12, raggio * 0.75 + 0.03 + (0.0 if piani > 10 else 0.07 * (1 - t)), PINO,
                               np.array((0, h - 0.1, 0)),
                               np.array((raggio + 0.05, 0.2, raggio + 0.05)), caso, 1.0 if t < 0.72 else 0.6)
                # verso il tronco i rami sono in ombra
                scuro = 0.55 + 0.45 * q / 0.55 if t < 0.75 else 1.0
                fuori += [(*v[:9], v[9] * scuro) for v in pezzo]
    return np.array(fuori, np.float32)


def _palma(seme: int):
    """Una palma: il fusto che pende un poco e le foglie che ricadono."""
    caso = np.random.default_rng(seme)
    fuori = (_tubo((0, 0, 0), (0.02, 0.5, 0), 0.02, 0.014)
             + _tubo((0.02, 0.5, 0), (0.05, 0.88, 0.01), 0.014, 0.012))
    larga = (0.02, 0.055, 0.06, 0.045, 0.0)
    giu = np.array((0.0, -0.02, 0.0))
    for _ in range(34):
        a, e = caso.random() * 6.28, caso.uniform(-0.5, 1.1)
        p = np.array((0.05, 0.88, 0.01))
        d = np.array((math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)))
        for s in range(4):
            q = p + d * 0.085
            r = _norm(np.cross(d, (0.0, 1.0, 0.0)))
            n = _norm(np.array((d[0] * 0.3, 0.9, d[2] * 0.3)))
            for lato in (-1, 1):
                punti = (p, p + r * lato * larga[s] + giu, q + r * lato * larga[s + 1] + giu, q)
                for i in (0, 1, 2, 0, 2, 3):
                    fuori.append((*punti[i], *n, (0, 1, 1, 0)[i], s + (0, 0, 1, 1)[i], PALMA,
                                  0.5 + 0.12 * s))
            p = q
            d = _norm(d + np.array((0.0, -0.33, 0.0)))
    return np.array(fuori, np.float32)


def modelli(leggeri: bool = False) -> list:
    """Per ogni specie i quattro livelli, dal piu' vicino. Si fanno una volta.
    `leggeri`: per le schede integrate, si parte dal secondo e in fondo ce n'e'
    uno di pochi cartoncini."""
    if not _MODELLI:
        q = [[(620, 0.19), (170, 0.32), (46, 0.56), (13, 0.80), (9, 1.0)],
             [(620, 0.18), (170, 0.31), (46, 0.54), (13, 0.80), (9, 1.0)],
             [(640, 0.20), (190, 0.33), (54, 0.54), (13, 0.80), (9, 1.0)]]
        for k, (strato, snello) in enumerate(((QUERCIA, 1.0), (QUERCIA, 0.8), (FRASSINO, 0.7))):
            _MODELLI.append([_latifoglia(k + 1, carte, strato, lato, snello, i < 2)
                             for i, (carte, lato) in enumerate(q[k])])
        _MODELLI.append([_abete(4, 560), _abete(4, 190), _abete(4, 100), _abete(4, 24, 7),
                         _abete(4, 9, 4)])
        _MODELLI.append([_palma(5)] * 5)
    return [m[1:] if leggeri else m[:4] for m in _MODELLI]


def foto() -> bytes:
    """Le cinque foto della tela (RGBA, una dopo l'altra)."""
    import pygame
    base = Path(C.ROOT) / "assets" / "natura"
    pezzi = []
    for nome in ("quercia.png", "frassino.png", "pino.png", "corteccia.jpg"):
        img = pygame.image.load(str(base / nome))
        if img.get_size() != (LATO, LATO):
            img = pygame.transform.smoothscale(img, (LATO, LATO))
        pezzi.append(pygame.image.tobytes(img, "RGBA"))
    # la foglia di palma e' una lamina a coste: la si dipinge
    coste = (0.75 + 0.25 * np.sin(np.arange(LATO) * 0.5))[:, None, None]
    palma = np.ones((LATO, LATO, 1)) * coste * np.array((92.0, 120.0, 50.0))
    palma = np.concatenate([palma, np.full((LATO, LATO, 1), 255.0)], axis=2)
    pezzi.append(palma.astype(np.uint8).tobytes())
    return b"".join(pezzi)


def filo_d_erba(seme: int = 7, quanti: int = 14):
    """Un ciuffo d'erba: fili piegati, tre triangoli ognuno (posizione, normale)."""
    caso = np.random.default_rng(seme)
    fuori = []
    for _ in range(quanti):
        an = caso.random() * 6.28
        bx, bz = caso.normal(size=2) * 0.075
        h, piega = caso.uniform(0.06, 0.12), caso.uniform(0.01, 0.05)
        wx, wz = math.cos(an) * 0.0055, math.sin(an) * 0.0055
        nx, nz = -math.sin(an), math.cos(an)
        a, b = (bx - wx, 0, bz - wz), (bx + wx, 0, bz + wz)
        mx, mz = bx + nx * piega * 0.35, bz + nz * piega * 0.35
        m0 = (mx - wx * 0.8, h * 0.6, mz - wz * 0.8)
        m1 = (mx + wx * 0.8, h * 0.6, mz + wz * 0.8)
        punta = (bx + nx * piega, h, bz + nz * piega)
        for t in ((a, b, m1), (a, m1, m0), (m0, m1, punta)):
            fuori.extend((*p, nx, 0.0, nz) for p in t)
    return np.array(fuori, np.float32)
