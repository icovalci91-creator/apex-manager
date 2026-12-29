"""L'aria attorno alla monoposto: filetti, pressioni, e cosa cambia col disegno.

Non e' una simulazione dell'aria, che su un computer di casa ci metterebbe
giorni: e' un modello semplice, fatto di poche cose vere. Una corrente dritta;
sorgenti e pozzi dove il corpo della macchina la sposta; un vortice a ferro di
cavallo per ogni ala e per il fondo, forte quanto il carico che quel pezzo fa
davvero nel gioco; il pavimento come uno specchio. In piu' il corpo si misura
dalla forma del modello, quindi una pancia piu' larga devia davvero di piu'.

Il risultato si calcola una volta su una griglia, in meno di un secondo, e poi
lo fotografa la giostra dell'officina come tutto il resto.
"""
from __future__ import annotations

import math

from . import officina3d as O3
from .monoposto import PASSO, RAGGIO_RUOTA
from .officina3d import np

# la griglia: x lungo la macchina, y da terra, z dal centro in fuori. La
# macchina e' simmetrica, e meta' basta
X0, X1, NX = -5.2, 4.4, 97
Y0, Y1, NY = 0.0, 1.9, 24
Z0, Z1, NZ = 0.0, 1.7, 22
PASSO_F = 0.075             # quanto avanza un filetto a ogni passo
FILI = 96                   # quanti filetti con gli strumenti migliori
RIFERIMENTO = {"front_wing": 235.0, "rear_wing": 190.0, "floor": 490.0}   # kg a 250 all'ora
ACCENTO = 3.0               # le differenze vere sono di pochi per cento


def _segmento(P, a, b, forza):
    """La velocita' che un tratto di vortice da' in ogni punto (Biot-Savart)."""
    r1, r2 = P - a, P - b
    c = np.cross(r1, r2)
    q = (c * c).sum(1) + 0.012             # il nucleo: vicino al centro non esplode
    l1 = np.sqrt((r1 * r1).sum(1)) + 1e-6
    l2 = np.sqrt((r2 * r2).sum(1)) + 1e-6
    k = ((r1 / l1[:, None] - r2 / l2[:, None]) @ (b - a)) / q
    return c * (k * forza / (4.0 * math.pi))[:, None]


def _cavallo(P, x, y, mezza, forza, scia_su):
    """Un'ala che spinge in giu', con le due scie e la sua immagine sotto terra."""
    v = np.zeros_like(P)
    for seg, spec in ((1.0, 1.0), (-1.0, -1.0)):
        yy, su = y * spec, scia_su * spec
        a, b = np.array([x, yy, -mezza], "f4"), np.array([x, yy, mezza], "f4")
        fa, fb = a + np.array([-7.0, su, -.25], "f4"), b + np.array([-7.0, su, .25], "f4")
        for p, q in ((fa, a), (a, b), (b, fb)):
            v += _segmento(P, p, q, -forza * seg)
    return v


def _sorgente(P, x, y, z, forza):
    v = np.zeros_like(P)
    for yy in (y, -y):
        d = P - np.array([x, yy, z], "f4")
        r2 = (d * d).sum(1) + 0.03
        v += d * (forza / (4.0 * math.pi) / (r2 * np.sqrt(r2)))[:, None]
    return v


def _griglia():
    x, y, z = (np.linspace(a, b, n, dtype="f4") for a, b, n in
               ((X0, X1, NX), (Y0, Y1, NY), (Z0, Z1, NZ)))
    g = np.stack(np.meshgrid(x, y, z, indexing="ij"), -1)
    return g.reshape(-1, 3)


def _sfuma(a, volte=1):
    """Una media coi vicini, asse per asse."""
    for _ in range(volte):
        for asse in range(3):
            s = np.pad(a, [(1, 1) if i == asse else (0, 0) for i in range(3)], "edge")
            sx = [slice(None)] * 3
            pezzi = []
            for da, fino in ((0, -2), (1, -1), (2, None)):
                sx[asse] = slice(da, fino)
                pezzi.append(s[tuple(sx)])
            a = 0.25 * pezzi[0] + 0.5 * pezzi[1] + 0.25 * pezzi[2]
    return a


def modello(squadra: str, disegni: dict, nomi=None) -> dict:
    """I pezzi della macchina montata, con addosso i loro disegni."""
    fuori = {}
    for nome, v in O3.pezzi(squadra).items():
        if nome not in O3.ESPLOSO or nome in ("motore", "gearbox", "cooling"):
            continue
        if nomi is None or nome in nomi:
            fuori[nome] = O3.deforma(nome, v, disegni)
    return fuori


class Aria:
    """Il campo di velocita' attorno a una macchina, e come lo si guarda."""

    def __init__(self, pezzi: dict, carichi: dict):
        P = _griglia()
        V = np.zeros_like(P)
        V[:, 0] = -1.0
        f = {k: max(0.2, 1.0 + ACCENTO * (carichi.get(k, r) / r - 1.0))
             for k, r in RIFERIMENTO.items()}
        # le ali: un vortice per il davanti, uno per il dietro
        V += _cavallo(P, 2.72, 0.13, .82, .34 * f["front_wing"], .30)
        V += _cavallo(P, -2.14, .82, .46, .52 * f["rear_wing"], .75)
        # il fondo lavora in tre punti: l'ingresso, la gola e il diffusore
        for x, m, k in ((.75, .60, .16), (-.45, .66, .22), (-1.75, .50, .34)):
            V += _cavallo(P, x, .06, m, k * f["floor"], .85 if x < -1 else .25)
        # la scia: dietro alla macchina l'aria e' lenta e la si porta appresso
        for x, y, z, q in ((2.55, .30, 0, .10), (.55, .55, .45, .10), (.55, .55, -.45, .10),
                           (.05, .85, 0, .10), (-2.3, .45, 0, -.36)):
            V += _sorgente(P, x, y, z, q)
        for x in (PASSO / 2, -PASSO / 2):
            for z in (.78, -.78):
                V += _sorgente(P, x + .22, RAGGIO_RUOTA, z, .16)
                V += _sorgente(P, x - .30, RAGGIO_RUOTA, z, -.13)
        forma = (NX, NY, NZ)
        pieno = np.zeros(forma, "f4")
        for v in pezzi.values():
            q = v[::2, :3] if len(v) > 60000 else v[:, :3]
            i = np.rint((q[:, 0] - X0) / (X1 - X0) * (NX - 1)).astype(int)
            j = np.rint((q[:, 1] - Y0) / (Y1 - Y0) * (NY - 1)).astype(int)
            k = np.rint((np.abs(q[:, 2]) - Z0) / (Z1 - Z0) * (NZ - 1)).astype(int)
            ok = (i >= 0) & (i < NX) & (j >= 0) & (j < NY) & (k >= 0) & (k < NZ)
            pieno[i[ok], j[ok], k[ok]] = 1.0
        # dentro al corpo non ci si entra: quello che ci andrebbe scivola via
        morbido = _sfuma(pieno, 2)
        n = -np.stack(np.gradient(morbido), -1).reshape(-1, 3)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-5
        s = np.clip(morbido.reshape(-1) * 2.6, 0.0, 1.0)
        entra = np.minimum(0.0, (V * n).sum(1)) * s
        V -= n * entra[:, None]
        V[P[:, 1] <= Y0 + 1e-4, 1] = np.maximum(0.0, V[P[:, 1] <= Y0 + 1e-4, 1])
        vel = np.linalg.norm(V, axis=1, keepdims=True)
        V *= np.minimum(1.0, 2.4 / np.maximum(vel, 1e-5))
        self.V = V.reshape(forma + (3,))
        self.corpo = morbido

    def in_punti(self, p):
        """La velocita' in un mucchio di punti, dalla griglia."""
        q = np.stack([(p[:, 0] - X0) / (X1 - X0) * (NX - 1),
                      (p[:, 1] - Y0) / (Y1 - Y0) * (NY - 1),
                      (np.abs(p[:, 2]) - Z0) / (Z1 - Z0) * (NZ - 1)], 1)
        q = np.clip(q, 0.0, np.array([NX - 1.001, NY - 1.001, NZ - 1.001]))
        i = q.astype(int)
        f = (q - i).astype("f4")
        fuori = np.zeros((len(p), 3), "f4")
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = ((f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1])
                         * (f[:, 2] if c else 1 - f[:, 2]))
                    fuori += self.V[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * w[:, None]
        fuori[:, 2] *= np.where(p[:, 2] < 0, -1.0, 1.0)
        return fuori

    def pressione(self, v):
        """Il coefficiente di pressione su ogni vertice: +1 dove l'aria si ferma,
        sotto lo zero dove corre."""
        fuori = np.empty(len(v), "f4")
        for a in range(0, len(v), 120000):
            q = v[a:a + 120000]
            u = self.in_punti(q[:, :3] + q[:, 3:6] * 0.06)
            fuori[a:a + 120000] = 1.0 - (u * u).sum(1)
        return fuori

    def filetti(self, semi, passi=118):
        """I percorsi dell'aria che parte da quei punti: (fili, passi, 3)."""
        p = np.array(semi, "f4")
        fuori = np.empty((len(p), passi, 3), "f4")
        rapidi = np.empty((len(p), passi), "f4")
        for k in range(passi):
            fuori[:, k] = p
            u = self.in_punti(p)
            vel = np.linalg.norm(u, axis=1)
            rapidi[:, k] = vel
            m = p + u * (0.5 * PASSO_F)
            u = self.in_punti(m)
            u[:, 0] = np.minimum(u[:, 0], -0.12)       # nessun filetto torna indietro
            p = p + u * PASSO_F
            p[:, 1] = np.clip(p[:, 1], 0.03, Y1)
        return fuori, rapidi


# ---------------------------------------------------------------- i colori
_SCALA = ((-1.6, (.02, .05, .55)), (-.8, (.0, .28, .85)), (-.3, (.0, .58, .62)),
          (.0, (.16, .42, .20)), (.25, (.62, .55, .03)), (.6, (.85, .22, .01)),
          (1.0, (.75, .01, .01)))


def colora(valori, scala=_SCALA):
    """Da un numero a un colore, come nelle immagini di una galleria vera."""
    x = np.array([a for a, _c in scala], "f4")
    c = np.array([b for _a, b in scala], "f4")
    return np.stack([np.interp(valori, x, c[:, i]) for i in range(3)], 1).astype("f4")


_VEL = ((.35, (.04, .10, .55)), (.8, (.0, .42, .75)), (1.0, (.35, .62, .66)),
        (1.25, (.85, .62, .05)), (1.7, (.95, .16, .02)))
_CAMBIO = ((-.30, (.0, .30, 1.0)), (-.05, (.16, .20, .28)), (.05, (.16, .20, .28)),
           (.30, (1.0, .20, .02)))


def _nastri(fili, rapidi, grosso=.006):
    """I filetti come tubicini a tre lati, colorati con la velocita'."""
    n, k, _ = fili.shape
    d = np.gradient(fili, axis=1)
    d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-6
    su = np.cross(d, np.array([0.0, 0.0, 1.0], "f4"))
    su /= np.linalg.norm(su, axis=2, keepdims=True) + 1e-6
    lato = np.cross(d, su)
    giro = [math.radians(a) for a in (90, 210, 330)]
    norm = np.stack([su * math.sin(a) + lato * math.cos(a) for a in giro], 2)
    punti = fili[:, :, None] + norm * grosso
    col = colora(rapidi.reshape(-1), _VEL).reshape(n, k, 3)
    v, c = [], []
    for j in range(3):
        g = (j + 1) % 3
        for a, b in (((0, j), (1, j)), ((1, j), (0, g))):
            terzo = (1, g) if (a, b) == ((1, j), (0, g)) else (0, g)
            for s, w in (a, b, terzo):
                fetta = slice(s, k - 1 + s)
                v.append(np.concatenate([punti[:, fetta, w], norm[:, fetta, w]], 2))
                c.append(col[:, fetta])
    v = np.stack(v, 2).reshape(-1, 6)
    c = np.stack(c, 2).reshape(-1, 3)
    return np.hstack([v, np.zeros((len(v), 1), "f4")]).astype("f4"), c


def _semi(quanti: int, part: str):
    """Da dove partono i filetti: davanti a tutta la macchina, o a un pezzo solo."""
    lo, hi = {
        "front_wing": ((4.0, .05, -.95), (4.0, .42, .95)),
        "rear_wing": ((-.6, .62, -.55), (-.6, 1.15, .55)),
        "floor": ((1.6, .05, -.75), (1.6, .30, .75)),
        "sidepods": ((1.5, .20, -.80), (1.5, .75, .80)),
        "active_aero": ((4.0, .05, -.95), (4.0, 1.0, .95)),
        "": ((4.2, .06, -1.15), (4.2, 1.30, 1.15)),
    }.get(part, ((3.2, .15, -.80), (3.2, 1.0, .80)))
    alti = max(4, int(round(math.sqrt(quanti * .42))))
    larghi = max(5, quanti // alti)
    y = np.linspace(lo[1], hi[1], alti)
    z = np.linspace(lo[2], hi[2], larghi)
    return [(lo[0], a, b + (.5 * (z[1] - z[0]) if i % 2 else 0.0))
            for i, a in enumerate(y) for b in z]


def scena(squadra: str, prima: dict, dopo: dict, carichi_prima: dict, carichi_dopo: dict,
          part: str, precisione: float, modo: str, tinta) -> tuple:
    """La macchina (o un pezzo solo) nella galleria. Torna i pezzi e lo sguardo.

    `modo` e' "pressione" o "cambia": nel secondo il corpo e' grigio, e si
    accende solo dove la pressione non e' piu' quella di prima.
    """
    tutta = modello(squadra, dopo)
    aria = Aria(tutta, carichi_dopo)
    suoi = O3.MODELLI.get(part) if part else None
    if part in ("cooling", "gearbox"):
        suoi = ("cofano", "sidepods")
    vecchi = Aria(modello(squadra, prima), carichi_prima) if modo == "cambia" else None
    fuori = []
    for nome, v in tutta.items():
        mostra = suoi is None or nome in suoi
        if not mostra:
            continue
        cp = aria.pressione(v)
        if vecchi is not None:
            col = colora((cp - vecchi.pressione(v)) * 2.0, _CAMBIO)
        else:
            # con strumenti modesti si vedono le zone, non le sfumature
            gradino = 0.02 + 0.34 * (1.0 - precisione)
            col = colora(np.round(cp / gradino) * gradino) * 0.62
        fuori.append({"v": v, "loc": col, "dipinta": 1.0, "tinta": tinta})
    quanti = int(FILI * (0.30 + 0.70 * precisione) * (0.5 if part else 1.0))
    fili, rapidi = aria.filetti(_semi(quanti, part), 118 if not part else 60)
    v, c = _nastri(fili, rapidi, .0058 if not part else .0032)
    fuori.append({"v": v, "loc": c, "dipinta": 2.0, "tinta": tinta, "fili": True})
    if suoi is None:
        return fuori, dict(O3.SGUARDO_MONTATA, lontano=9.6, alto=17.0)
    corpo = np.vstack([q["v"] for q in fuori if not q.get("fili")])[:, :3]
    lo, hi = corpo.min(0), corpo.max(0)
    mezzo = (lo + hi) / 2.0
    grande = float(np.linalg.norm(hi - lo))
    for q in fuori:
        q["v"] = q["v"].copy()
        q["v"][:, :3] -= np.array([mezzo[0], 0.0, mezzo[2]], "f4")
    return fuori, {"centro": (0.0, float(mezzo[1]), 0.0), "lontano": grande * 2.3, "alto": 22.0,
                   "fov": 25.0, "raggio": grande * 0.95}
