"""Le macchine degli altri due programmi, nell'officina: la GEN4 e la hypercar.

La Formula E e' lo stesso modello che corre negli E-Prix, con dentro quello che si
puo' toccare: il propulsore dietro e' nostro, la batteria e il motore davanti sono
di tutti. La hypercar sta solo qui, perche' le gare di durata si guardano dal
muretto e non in 3D: e' un prototipo chiuso disegnato guardando le foto di
due macchine vere (Ferrari 499P e Peugeot 9X8), ma non e' nessuna delle due: ogni
squadra la veste coi suoi colori.

Le foto le scatta la giostra dell'officina (`officina3d`), con le stesse luci.
"""
from __future__ import annotations

import pygame

from ..core import prototipo as PT
from . import monoposto_viva as V
from . import officina3d as O3
from .monoposto import (CARBONIO, CASCO, CERCHIO, GOMMA, HALO, LUCE, METALLO, PASSO_FE,
                        RAGGIO_RUOTA_FE, SPECCHIO, VISIERA, _cr, _liscia, _sezione)
from .monoposto import LIVREA as VERNICE
from .officina3d import np

NOSTRO, CONTATO, FORNITO = (45, 205, 115), (245, 166, 35), (150, 162, 180)
T_CONTRO = (60, 150, 230)     # la macchina di adesso, attorno a quella che si prova
VETRO = (62, 68, 78)         # il guscio di chi non si tocca: deve lasciar vedere dentro
SGUARDO_FE = {"centro": (0.0, 0.40, 0.0), "lontano": 9.0, "alto": 20.0, "fov": 25.0,
              "raggio": 3.6, "ruote": (PASSO_FE / 2, RAGGIO_RUOTA_FE)}
SGUARDO_WEC = {"centro": (0.0, 0.42, 0.0), "lontano": 9.6, "alto": 21.0, "fov": 25.0,
               "raggio": 3.8}
_FATTI: dict = {}


def _vert(m):
    return O3._numeri(m)


# ------------------------------------------------------------------ Formula E
def pezzi_fe() -> dict:
    """Quello che c'e' dentro alla GEN4, e il guscio."""
    if "fe" in _FATTI:
        return _FATTI["fe"]
    P = {"guscio": np.frombuffer(V.mesh("fe", 2), "f4").reshape(-1, 7).copy()}
    m = V._Fine(2)
    m.scatola(-.66, .06, .09, .46, -.25, .25, CASCO)
    for k in range(9):
        m.scatola(-.64 + .075 * k, -.60 + .075 * k, .46, .48, -.23, .23, CARBONIO)
    P["batteria"] = _vert(m)
    m = V._Fine(2)
    O3._cilindro(m, -1.00, -1.34, .27, 0, .13, METALLO, 36)
    for a, b in ((-1.04, -1.08), (-1.25, -1.29)):
        O3._cilindro(m, a, b, .27, 0, .145, CERCHIO, 36)
    P["motore"] = _vert(m)
    m = V._Fine(2)
    m.scatola(-1.00, -.72, .13, .40, -.15, .15, CERCHIO)
    for k in range(6):
        m.scatola(-.98 + .042 * k, -.96 + .042 * k, .40, .43, -.13, .13, METALLO)
    P["inverter"] = _vert(m)
    m = V._Fine(2)
    m.loft([O3._anello(-1.36, .10, .09, .15, .39), O3._anello(-1.72, .09, .07, .17, .37)],
           HALO, HALO, HALO)
    for s in (-1, 1):
        m.trave((-PASSO_FE / 2, .28, s * .05), (-PASSO_FE / 2, .33, s * .60), .022, METALLO, 12)
    P["cambio"] = _vert(m)
    m = V._Fine(2)
    O3._cilindro(m, 1.40, 1.66, .27, 0, .092, METALLO, 32)
    for s in (-1, 1):
        m.trave((PASSO_FE / 2, .27, s * .05), (PASSO_FE / 2, .33, s * .60), .018, METALLO, 12)
    P["davanti"] = _vert(m)
    _FATTI["fe"] = P
    return P


# ------------------------------------------------------------------ la hypercar
_ASSE, _RUOTA = 1.575, .345      # passo 3,15 metri, ruote da 69 centimetri
_ARCO = .388                     # il raggio del passaruota
# le sezioni della carrozzeria, dalle foto di due hypercar vere: x, mezza
# larghezza, e la quota del dorso al centro, a un terzo, a meta', in cima al
# parafango e sulla spalla
_CORPO = [
    (2.470, .420, .372, .370, .366, .362, .350), (2.430, .640, .412, .410, .402, .388, .366),
    (2.330, .820, .452, .455, .452, .440, .405), (2.180, .925, .502, .508, .522, .540, .480),
    (2.000, .970, .546, .552, .580, .655, .580), (1.800, .985, .584, .588, .625, .745, .670),
    (1.575, .990, .620, .618, .650, .785, .715), (1.350, .988, .648, .635, .645, .765, .700),
    (1.170, .982, .668, .648, .630, .715, .655), (1.080, .975, .674, .650, .618, .685, .630),
    (1.020, .925, .678, .650, .606, .632, .585), (.900, .885, .684, .652, .598, .606, .560),
    (.500, .900, .694, .660, .590, .600, .552), (.000, .915, .700, .664, .584, .592, .545),
    (-.500, .925, .702, .660, .575, .590, .548), (-.850, .940, .698, .640, .562, .640, .592),
    (-1.100, .965, .688, .615, .552, .735, .682), (-1.350, .985, .668, .590, .545, .812, .758),
    (-1.575, .990, .640, .565, .535, .832, .775), (-1.800, .990, .606, .540, .522, .800, .745),
    (-2.050, .985, .565, .515, .508, .735, .688), (-2.300, .980, .530, .500, .500, .698, .668),
    (-2.480, .975, .515, .498, .498, .690, .672)]


def _corpo_a(x: float, muso: str = "pieno") -> tuple:
    """La sezione della carrozzeria in quel punto."""
    if ("righe", muso) not in _FATTI:
        r = np.array(_liscia(_CORPO, 8))[::-1]
        if muso == "canali":
            # fra il naso e i parafanghi si apre una valle, e il naso resta su
            quanto = np.clip((r[:, 0] - 1.05) / .45, 0, 1) * np.clip((2.47 - r[:, 0]) / .25, 0, 1)
            r[:, 3] -= .030 * quanto
            r[:, 4] -= .200 * quanto * np.clip((r[:, 4] - .30) / .30, 0, 1)
            r[:, 2] += .020 * quanto
        _FATTI["righe", muso] = r
    r = _FATTI["righe", muso]
    return tuple(float(np.interp(x, r[:, 0], r[:, i])) for i in range(1, 7))


def _dorso(x: float, q: float, muso: str = "pieno") -> float:
    """Quanto e' alta la carrozzeria a quella frazione della mezza larghezza."""
    _zo, *y = _corpo_a(x, muso)
    return float(np.interp(q, (0.0, .35, .56, .82, .985), y))


def _mezzo(v) -> tuple:
    t = v.reshape(-1, 3, 7)
    return tuple(t[:, :, i].mean(1) for i in range(3))


def _taglia(v, f):
    """Spezza i triangoli che `f(x, y, z) = 0` attraversa, cosi' due tinte
    possono finire una contro l'altra senza dentini."""
    t = v.reshape(-1, 3, 7)
    d = f(t[:, :, 0], t[:, :, 1], t[:, :, 2])
    su = d > 0
    n = su.sum(1)
    misti = (n == 1) | (n == 2)
    if not misti.any():
        return v
    q, e, s = t[misti], d[misti], su[misti]
    # il vertice che sta da solo va per primo
    solo = np.where(s.sum(1) == 1, s.argmax(1), (~s).argmax(1))
    giro = (solo[:, None] + np.arange(3)) % 3
    riga = np.arange(len(q))[:, None]
    q, e = q[riga, giro], e[riga, giro]
    a, b, c = q[:, 0], q[:, 1], q[:, 2]
    ab = a + (b - a) * (e[:, 0] / (e[:, 0] - e[:, 1]))[:, None]
    ac = a + (c - a) * (e[:, 0] / (e[:, 0] - e[:, 2]))[:, None]
    pezzi = [t[~misti]] + [np.stack(p, 1) for p in ((a, ab, ac), (ab, b, c), (ab, c, ac))]
    return np.concatenate(pezzi).reshape(-1, 7).astype("f4")


def _rientro(x: float, t: float, fondi: float) -> float:
    """Quanto rientra il fianco sotto, fra una ruota e l'altra."""
    if fondi < .1:
        return fondi * max(0.0, t - .45) ** 1.5 * (abs(x) < 1.0)
    q = max(0.0, min(1.0, (1.02 - abs(x + .06)) / .42))
    return fondi * q * q * (3 - 2 * q) * min(1.0, max(0.0, t - .28) / .45) ** 1.4


def _pelle_piena(m, righe: list, parte: int, verso: float) -> None:
    """Una superficie sola, con le facce tutte dalla stessa parte."""
    for a, b in zip(righe, righe[1:]):
        for i in range(len(a) - 1):
            q = (a[i], a[i + 1], b[i + 1], b[i])
            m.quad(*(q if verso > 0 else q[::-1]), parte)


def _corpo(m, muso: str = "pieno", fianchi: str = "pieni") -> None:
    """Dorso, parafanghi e fianchi: il fianco finisce dove comincia l'arco della
    ruota, cosi' il passaruota e' tondo davvero."""
    xs = set(np.round(np.arange(-2.48, 2.471, .035), 4))
    for asse in (_ASSE, -_ASSE):
        xs |= {round(asse + _ARCO * float(np.cos(t)), 4) for t in np.linspace(0, np.pi, 33)}
    xs = sorted(xs | {1.080, 1.020}, reverse=True)
    fondi = .30 if fianchi == "scavati" else .055
    for lato in (-1, 1):
        dorso, fianco, dentro = [], [], []
        for x in xs:
            zo, *y = _corpo_a(x, muso)
            z = (0.0, .35 * zo, .56 * zo, .82 * zo, .985 * zo)
            pt = []
            for i in range(4):
                a, b, c, d = (max(0, i - 1), i, i + 1, min(4, i + 2))
                for t in range(7):
                    pt.append(_cr((z[a] if i else -z[1], y[a] if i else y[1]), (z[b], y[b]),
                                  (z[c], y[c]), (z[d], y[d] if i < 3 else y[4] - .06), t / 7))
            pt.append((z[4], y[4]))
            dorso.append([(x, b, lato * a) for a, b in pt])
            sotto = .150 if x < 2.05 else .150 + (x - 2.05) * .10
            for asse in (_ASSE, -_ASSE):
                if abs(x - asse) < _ARCO:
                    sotto = max(sotto, _RUOTA + (_ARCO ** 2 - (x - asse) ** 2) ** .5)
            sopra = y[4]
            sotto = min(sotto, sopra - .012)
            giro = []
            for k in range(11):
                t = k / 10
                giro.append((x, sopra + (sotto - sopra) * t,
                             lato * (zo * (.985 + .015 * np.sin(np.pi * min(1.0, t * 1.6)) ** .7)
                                     - _rientro(x, t, fondi))))
            fianco.append(giro)
            dentro.append([giro[-1], (x, sotto, lato * (zo - .30))])
        _pelle_piena(m, dorso, VERNICE, lato)
        _pelle_piena(m, fianco, VERNICE, lato)
        _pelle_piena(m, dentro, CARBONIO, lato)


def pezzi_wec(forma: dict | None = None) -> dict:
    """La hypercar con la forma scelta (`core.prototipo`). I pezzi si costruiscono
    una volta per variante; le misure li stirano, che costa niente."""
    f = PT.pulita(forma)
    fissi = _fissi_wec()
    P = {k: v for k, v in fissi.items() if k not in ("corpo", "ala", "flap")}
    chiave = ("corpo", f["muso"], f["fianchi"])
    if chiave not in _FATTI:
        _FATTI[chiave] = _carrozzeria(f["muso"], f["fianchi"])
    P["corpo"] = _FATTI[chiave]
    chiave = ("coda", f["coda"])
    if chiave not in _FATTI:
        _FATTI[chiave] = _coda(f["coda"])
    P["ala"], P["flap"], P["dorso"] = _FATTI[chiave]
    if f["coda"] == "senza":
        # la pinna resta, che la chiede il regolamento, ma piu' bassa
        d = P["dorso"] = P["dorso"].copy()
        q = d[:, 0] < -1.40
        d[q, 1] = np.where(d[q, 1] > .90, .90 + (d[q, 1] - .90) * .50, d[q, 1])
    return {k: _stira(k, v, f) for k, v in P.items()}


def _liscio(x, a: float, b: float):
    q = np.clip((x - a) / (b - a), 0.0, 1.0)
    return q * q * (3 - 2 * q)


def _stira(nome: str, v, f: dict):
    """Le quattro misure, e il muso a cuneo: tutta la macchina si piega insieme,
    cosi' i fari e le bocche restano dove stanno."""
    cuneo = f["muso"] == "cuneo"
    if not cuneo and not any(f[k] for k in PT.MISURE):
        return v
    v = v.copy()
    x, y, z = v[:, 0].copy(), v[:, 1].copy(), np.abs(v[:, 2])
    if cuneo and nome in ("corpo", "fari", "fondo"):
        q = _liscio(x, 1.95, 2.47)
        v[:, 0] += .13 * q
        v[:, 1] = np.where(y > .13, .13 + (y - .13) * (1.0 - .27 * q), v[:, 1])
    if f["cabina"] and (nome in ("cabina", "telaio") or nome == "dorso"):
        v[:, 0] += .20 * f["cabina"] * _liscio(x, -1.75, -.70)
    if f["lunga"]:
        v[:, 0] += np.minimum(0.0, x + 1.985) * .42 * f["lunga"]
    if f["canali"] and nome == "fondo":
        dietro, davanti = _liscio(-x, 1.75, 2.15), _liscio(x, 1.98, 2.35)
        v[:, 1] += np.maximum(0.0, y - .05) * .55 * f["canali"] * dietro
        v[:, 1] += .035 * f["canali"] * davanti * (z < .7)
    if f["prese"]:
        if nome == "dorso":
            q = _liscio(x, -.75, -.10) * (y > .95)
            v[:, 2] *= 1.0 + .45 * f["prese"] * q
            v[:, 1] += np.maximum(0.0, y - 1.03) * .55 * f["prese"] * q
        elif nome == "corpo":
            # la bocca dietro alla ruota davanti
            q = (x > 1.012) & (x < 1.034) & (z > .60) & (z < .95) & (v[:, 6] == CARBONIO)
            v[q, 0] -= .05 * f["prese"]
    return v


def _carrozzeria(muso: str, fianchi: str):
    m = V._Fine(2)
    _corpo(m, muso, fianchi)
    _bocche(m, muso)
    for s in (-1, 1):
        if muso == "canali":
            # il fondo scuro del canale, e la lama che lo chiude davanti
            xs = np.linspace(1.35, 2.36, 12)
            m.pelle([[(x, _dorso(x, q, muso) + .005, s * q * _corpo_a(x, muso)[0]) for x in xs]
                     for q in (.44, .50, .56, .62)], .006, CARBONIO)
        if fianchi == "passanti":
            # entra dietro alla ruota, corre sul fianco ed esce sulla coda
            alto, basso = .515, .265
            xs = np.linspace(.96, -.92, 14)
            fuori = lambda x: _corpo_a(x, muso)[0] + .004
            m.pelle([[(x, alto - .055 * _liscio(-x, -.9, .9), s * fuori(x)),
                      (x, (alto + basso) / 2, s * (fuori(x) + .002)),
                      (x, basso + .110 * _liscio(-x, -.9, .9), s * (fuori(x) - .010))] for x in xs],
                    .008, CARBONIO)
            m.pelle([[(x, .400 - .015 * _liscio(-x, -.9, .9), s * (fuori(x) + .004)),
                      (x, .385 - .015 * _liscio(-x, -.9, .9), s * (fuori(x) + .050))]
                     for x in np.linspace(.94, -.40, 10)], .012, VERNICE)
            for k in range(4):
                m.lama((-.52 - .10 * k, .315, s * (fuori(-.5) + .012)),
                       (-.60 - .10 * k, .455, s * (fuori(-.6) + .012)), .050, .010)
    return _vert(m)


def _bocche(m, muso: str) -> None:
    """Sfoghi, guance, minigonne: quello che sta attaccato alla carrozzeria."""
    for s in (-1, 1):
        # gli sfoghi in cima ai parafanghi, larghi e scuri
        for asse, da, a in ((_ASSE, -.30, .16), (-_ASSE, -.26, .26)):
            m.pelle([[(asse + da + (a - da) * i / 8,
                       _dorso(asse + da + (a - da) * i / 8, q, muso) + .004,
                       s * q * _corpo_a(asse + da + (a - da) * i / 8, muso)[0]) for i in range(9)]
                     for q in (.66, .70, .74, .78)], .006, CARBONIO)
        # la bocca dietro alla ruota davanti
        m.scatola(1.018, 1.030, .20, .60, *sorted((s * .62, s * .945)), CARBONIO)
        # il muso: la guancia sotto al faro, che gira verso il fianco
        guancia = [(2.425, .56), (2.40, .66), (2.33, .79), (2.22, .885), (2.08, .940), (1.965, .960)]
        m.pelle([[(x - .012, .355 + (.02 if i > 1 else 0.0), s * z), (x - .030, .25, s * (z + .006)),
                  (x - .010, .140, s * (z + .008))]
                 for i, (x, z) in enumerate(_liscia(guancia, 4))], .012, VERNICE)
        m.pelle([[(x + .006, .395, s * (z + .006)), (x - .012, .290, s * (z + .013)), (x - .010, .195, s * (z + .014))]
                 for x, z in _liscia([(2.375, .715), (2.30, .815), (2.18, .905), (2.07, .945)], 4)],
                .010, CARBONIO)
        # la spalla di carbonio in basso, e la minigonna che esce
        m.pelle([[(x, .040, s * .985), (x, .075, s * .990), (x, .150 + .10 * max(0.0, 1 - ((x + .25) / .75) ** 2),
                                                             s * .925)]
                 for x in np.linspace(1.12, -1.17, 24)], .014, CARBONIO)
        # dietro alla ruota: il fianco nudo fino al diffusore
        m.pelle([[(-1.985, .66, s * .987), (-2.44, .62, s * .984)], [(-1.985, .36, s * .990), (-2.42, .36, s * .985)],
                 [(-2.02, .15, s * .985), (-2.42, .15, s * .960)]], .012, CARBONIO)
    m.scatola(2.10, 2.12, .10, .40, -.70, .70, CARBONIO)          # il buio dentro alla bocca
    for z in (-.42, -.14, .14, .42):
        m.piastra([(2.36, .10), (2.12, .10), (2.12, .37), (2.34, .37)], .012, CARBONIO, z)


def _dorsale(m) -> None:
    """La presa, la pinna e gli specchi: ci sono con qualunque coda."""
    # la presa sul tetto e la pinna, un pezzo solo di carbonio
    m.loft([(x, _sezione(a, b, c, d, 3.4, 24)) for x, a, b, c, d in _liscia(
        [(.090, .155, .150, 1.040, 1.142), (.040, .165, .158, 1.030, 1.152), (-.25, .150, .130, .98, 1.140),
         (-.70, .110, .080, .90, 1.085), (-1.15, .060, .035, .80, 1.020), (-1.50, .022, .012, .72, .985)], 4)],
        CARBONIO, CARBONIO, CARBONIO)
    m.loft([(.092, _sezione(.135, .132, 1.052, 1.130, 3.4, 24)), (.095, _sezione(.135, .132, 1.052, 1.130, 3.4, 24))],
           GOMMA, GOMMA, GOMMA)
    m.piastra([(-1.50, .60), (-1.05, .90), (-1.20, 1.010), (-1.45, 1.000), (-1.66, 1.130), (-1.88, 1.185),
               (-2.30, 1.180), (-2.31, 1.080), (-2.12, .960), (-2.02, .800), (-2.05, .560)], .016, CARBONIO)
    for s in (-1, 1):
        # lo specchio, su un braccio che esce dal parafango
        m.lama((1.06, .695, s * .800), (1.02, .795, s * .800), .060, .014)
        m.loft([(x, [(b, s * .815 + c) for b, c in _sezione(k, k, .835 - .036 * j, .835 + .036 * j, 3.2, 20)])
                for x, k, j in ((1.115, .035, .45), (1.090, .080, .85), (1.040, .098, 1.0), (.985, .095, 1.0))],
               CARBONIO, CARBONIO, SPECCHIO)


def _ala_alta(m, a) -> None:
    # l'ala: un piano e un flap fra due paratie col loro taglio
    m.ala([(z, -2.080, .985, .285, 7.0) for z in (-.930, -.4, 0.0, .4, .930)], VERNICE, .11, .055, 14)
    a.ala([(z, -2.350, 1.030, .110, 22.0) for z in (-.930, -.4, 0.0, .4, .930)], VERNICE, .10, .05, 12)
    for s in (-1, 1):
        for contorno in ([(-1.980, 1.140), (-2.085, 1.205), (-2.455, 1.210), (-2.460, .950), (-1.780, .945)],
                         [(-1.780, .945), (-1.900, .945), (-1.760, .805), (-1.560, .805)],
                         [(-1.960, .945), (-2.040, .945), (-1.900, .790), (-1.820, .790)],
                         [(-2.100, .945), (-2.460, .945), (-2.200, .705), (-1.960, .770)]):
            m.piastra(contorno, .018, CARBONIO, s * .940)


def _coda(quale: str) -> tuple:
    """(paratie e ala, la parte nella seconda tinta, quello che resta sul dorso)."""
    m, a, d = V._Fine(2), V._Fine(2), V._Fine(2)
    _dorsale(d)
    larghe = (-.930, -.4, 0.0, .4, .930)
    if quale == "ala":
        _ala_alta(m, a)
    elif quale == "bassa":
        # due piani corti fra i parafanghi, appoggiati alla coda
        m.ala([(z * .96, -2.120, .800, .270, 9.0) for z in larghe], VERNICE, .11, .055, 14)
        a.ala([(z * .96, -2.370, .860, .130, 24.0) for z in larghe], VERNICE, .10, .05, 12)
        for s in (-1, 1):
            m.pelle([[(-1.86, .800, s * .945), (-2.10, .905, s * .950), (-2.500, .940, s * .950)],
                     [(-1.86, .700, s * .955), (-2.10, .680, s * .965), (-2.500, .680, s * .970)]],
                    .018, CARBONIO)
        for z in (-.34, .34):
            m.piastra([(-2.02, .56), (-2.24, .54), (-2.34, .830), (-2.14, .790)], .014, CARBONIO, z)
    else:
        # niente ala: un labbro sulla coda, e due pinnette sopra ai parafanghi
        a.pelle([[(-2.385, _dorso(-2.38, abs(q)) + .012, .975 * q),
                  (-2.500, _dorso(-2.48, abs(q)) + .062, .965 * q)]
                 for q in np.linspace(-1, 1, 41)], .014, VERNICE)
        for s in (-1, 1):
            m.piastra([(-1.90, .735), (-2.12, .860), (-2.48, .905), (-2.50, .680), (-2.20, .690)],
                      .016, CARBONIO, s * .900)
            m.piastra([(-2.05, .50), (-2.46, .50), (-2.49, .600), (-2.30, .585)], .012, CARBONIO,
                      s * .420)
    return _vert(m), _vert(a), _vert(d)


def _fissi_wec() -> dict:
    """Un prototipo chiuso, disegnato guardando le hypercar vere (la Ferrari 499P e
    la Peugeot 9X8): parafanghi alti e dorso che scende in mezzo, la cabina a
    goccia, la pinna, l'ala fra due paratie grandi. Non e' nessuna delle due."""
    if "wec" in _FATTI:
        return _FATTI["wec"]
    P = {}

    # la cabina: una goccia, col parabrezza che gira fino alle porte
    m = V._Fine(2)
    cupola = [(1.20, .36, .33, .58, .672), (1.06, .425, .365, .56, .765), (.86, .490, .375, .54, .880),
              (.62, .525, .360, .52, .978), (.38, .535, .335, .52, 1.040), (.05, .530, .310, .52, 1.066),
              (-.30, .505, .270, .52, 1.045), (-.70, .455, .205, .52, .975), (-1.10, .385, .140, .50, .875),
              (-1.50, .295, .095, .48, .765), (-1.90, .200, .065, .45, .650), (-2.25, .120, .045, .42, .560)]
    m.loft([(x, _sezione(a, b, c, d, 2.9, 96)) for x, a, b, c, d in _liscia(cupola, 9)],
           VISIERA, VISIERA, VERNICE)
    v = _vert(m)
    # il vetro ha il bordo netto: i triangoli si tagliano dove finisce
    bordi = (lambda x, y, z: x - .44 + .25 * (1.03 - y), lambda x, y, z: y - .73 + .11 * x,
             lambda x, y, z: x + .16 + .5 * (.93 - y), lambda x, y, z: y - .935,
             lambda x, y, z: x - .52 + .25 * (1.03 - y))
    for b in bordi:
        v = _taglia(v, b)
    a, b, c, d, g = (f(*_mezzo(v)) > 0 for f in bordi)
    v[~np.repeat(b & (a | c & ~d & ~g), 3), 6] = VERNICE
    P["cabina"] = v

    m = V._Fine(2)
    # lo splitter: una lama sola, alta in mezzo e giu' alle punte
    m.pelle([[(2.545 - .30 * abs(q) ** 3, .118 - .060 * abs(q) ** 2.2, 1.0 * q),
              (2.30 - .10 * abs(q) ** 3, .095 - .045 * abs(q) ** 2.2, 1.0 * q),
              (1.98, .060, .985 * q)] for q in np.linspace(-1, 1, 25)], .016, CARBONIO)
    m.scatola(-1.95, 1.98, .040, .062, -.97, .97, CARBONIO)
    # il diffusore ad arco, con la costola in mezzo
    m.pelle([[(-1.75, .060, .72 * q), (-2.10, .10 + .10 * (1 - q ** 4), .72 * q),
              (-2.46, .13 + .22 * (1 - q ** 4), .72 * q)] for q in np.linspace(-1, 1, 21)], .014, CARBONIO)
    for z in (-.72, -.30, 0.0, .30, .72):
        cima = .13 + .22 * (1 - (z / .72) ** 4)
        m.piastra([(-1.80, .05), (-2.47, .05), (-2.48, cima), (-2.12, .08 + (cima - .10) * .5)], .012,
                  CARBONIO, z)
    # la coda e' aperta: dietro si vede scuro
    m.pelle([[(-2.30, .50, -.94), (-2.18, .16, -.94)], [(-2.30, .50, .94), (-2.18, .16, .94)]], .010,
            CARBONIO)
    P["fondo"] = _vert(m)


    m = V._Fine(2)
    for x in (_ASSE, -_ASSE):
        for s in (-1, 1):
            m.ruota(x, _RUOTA, s * .820 - .155, s * .820 + .155, s, (_RUOTA, .240), 10)
            # dentro al passaruota e' buio
            m.tornio(x, _RUOTA, [(_ARCO, s * .985), (_ARCO, s * .64), (0.0, s * .64)], CARBONIO, 40,
                     (_ARCO * 3, s * .5))
    # sotto terra non ci va niente: del tamburo resta la parte sopra al fondo
    m.tris = [t for t in m.tris if min(p[1] for p in t[:3]) > -.004]
    P["ruote"] = _vert(m)

    # le luci stanno a parte, perche' fanno luce da sole
    m = V._Fine(2)
    for s in (-1, 1):
        faro = _liscia([(2.448, .395, .420), (2.395, .412, .600), (2.300, .432, .765), (2.175, .455, .890)], 5)
        m.pelle([[(x + .016, y - .020, s * z), (x + .004, y + .013, s * z)] for x, y, z in faro], .012, LUCE)
    P["fari"] = _vert(m)
    m = V._Fine(2)
    m.scatola(-2.505, -2.485, .672, .690, -.965, .965, LUCE)
    m.scatola(-2.480, -2.462, .20, .26, -.035, .035, LUCE)
    P["stop"] = _vert(m)

    for nome, dx in (("motore", -.30), ("gearbox", -.26)):
        v = O3._meccanica()[nome].copy() if "mecc" not in _FATTI else _FATTI["mecc"][nome].copy()
        v[:, 0] += dx
        P["propulsore" if nome == "motore" else "cambio"] = v
    m = V._Fine(2)
    O3._cilindro(m, 1.42, 1.74, .27, 0, .10, CASCO, 32)
    for s in (-1, 1):
        m.trave((_ASSE, .27, s * .05), (_ASSE, .33, s * .68), .02, METALLO, 12)
    P["ibrido"] = _vert(m)
    m = V._Fine(2)
    m.loft([(x, _sezione(a, b, c, d, 4.0, 28)) for x, a, b, c, d in
            ((1.15, .28, .24, .12, .42), (.60, .48, .42, .10, .46), (-.45, .50, .44, .10, .50))],
           HALO, HALO, HALO)
    P["telaio"] = _vert(m)
    _FATTI["wec"] = P
    return P


# -------------------------------------------------------------------- le scene
def _tinta_piena(v, colore) -> dict:
    lin = np.array([(c / 255.0) ** 2.2 for c in colore[:3]], "f4") * .55
    return {"v": v, "loc": np.tile(lin, (len(v), 1)), "dipinta": 1.2, "tinta": colore}


def _vernicia(v, fondo, accento) -> list:
    """La hypercar non ha una tela sua: i colori della squadra stanno nei vertici."""
    lin = lambda c: np.array([(x / 255.0) ** 2.2 for x in c[:3]], "f4")
    tinte = {CARBONIO: (24, 25, 28), GOMMA: (20, 20, 21), CERCHIO: (44, 46, 51),
             METALLO: (140, 142, 148), VISIERA: (10, 14, 20), LUCE: (250, 250, 240),
             HALO: (24, 25, 28), SPECCHIO: (120, 130, 140), CASCO: (60, 62, 68)}
    # la seconda tinta: una fascia di traverso dal tetto alla porta coi suoi fili,
    # una riga sul muso e il flap. Si taglia la lamiera li', cosi' il filo e' netto
    def traverso(c):
        return lambda x, y, z: x + 1.05 * y - c
    fili = (.24, .28, .34, .62, .68, .72)
    if ((v[:, 6] == VERNICE) & (v[:, 0] > -1.2) & (v[:, 0] < 2.4)).any():
        for c in fili:
            v = _taglia(v, traverso(c))
        v = _taglia(_taglia(v, lambda x, y, z: z - .045), lambda x, y, z: z + .045)
    x, y, z = _mezzo(v)
    d = np.searchsorted(fili, x + 1.05 * y)
    fascia = np.repeat(np.isin(d, (1, 3, 5)) & (y > .16)
                       | (np.abs(z) < .045) & (x > 1.1), 3)
    col = np.tile(lin((90, 92, 98)), (len(v), 1))
    parte = np.rint(v[:, 6]).astype(int)
    for k, c in tinte.items():
        col[parte == k] = lin(c)
    vern = parte == VERNICE
    col[vern] = lin(fondo)
    col[fascia & vern] = lin(accento)
    # carbonio e gomma non luccicano come la vernice: vanno per conto loro
    opaco = np.isin(parte, (CARBONIO, GOMMA, HALO, CERCHIO))
    return [{"v": v[q], "loc": col[q], "dipinta": lustro, "tinta": fondo}
            for q, lustro in ((~opaco, 1.2), (opaco, 1.0)) if q.any()]


# Dove si attaccano i marchi della hypercar: quale striscia del foglio
# (`livree.adesivi_wec`), su quale pezzo e di che materia, da che parte guarda, e
# il riquadro in metri: (x, y) sulle fiancate, (x, z) da sopra.
ADESIVI = (
    (0, "corpo", VERNICE, "lato", (-1.15, -.27), (.245, .465)),       # dietro alla porta
    (1, "corpo", VERNICE, "lato", (.50, 1.12), (.255, .410)),         # davanti alla porta
    (2, "dorso", CARBONIO, "lato", (-2.24, -1.68), (1.005, 1.145)),   # la pinna
    (3, "ala", VERNICE, "sopra", (-2.345, -2.095), (-.55, .55)),      # l'ala
    (4, "corpo", VERNICE, "sopra", (1.40, 1.53), (.09, .61)),         # il cofano, a sinistra
    (5, "corpo", VERNICE, "sopra", (1.40, 1.53), (-.61, -.09)),       # e a destra
)


def _adesivi(P: dict, fianchi: str = "") -> list:
    """Le toppe con i marchi: la lamiera sotto, ritagliata e scostata di un pelo,
    coi punti della tela al posto delle posizioni."""
    fuori = []
    for k, pezzo, materia, verso, (x0, x1), (a0, a1) in ADESIVI:
        v = P[pezzo]
        # coi fianchi passanti li' c'e' il condotto: una scritta verrebbe a pezzi
        if not len(v) or (fianchi == "passanti" and pezzo == "corpo" and verso == "lato"):
            continue
        v = v[np.rint(v[:, 6]) == materia]
        if pezzo == "corpo":                    # la lamiera ha le facce girate in dentro
            v[:, 3:6] *= -1.0
        asse = 1 if verso == "lato" else 2
        for lato in ((1, -1) if verso == "lato" else (1,)):
            t = v.reshape(-1, 3, 7)
            n = t[:, :, 3:6].mean(1)
            m = t[:, :, :3].mean(1)
            if verso == "lato":
                q = (n[:, 2] * lato > .45) & ((np.abs(m[:, 2]) < .1) | (m[:, 2] * lato > .5))
            else:
                q = n[:, 1] > .45
            w = t[q].reshape(-1, 7)
            for f in (lambda x, y, z: x - x0, lambda x, y, z: x - x1,
                      lambda x, y, z: (y, z)[asse - 1] - a0, lambda x, y, z: (y, z)[asse - 1] - a1):
                if len(w):
                    w = _taglia(w, f)
            if not len(w):
                continue
            c = w.reshape(-1, 3, 7)[:, :, :3].mean(1)
            q = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, asse] > a0) & (c[:, asse] < a1)
            w = w.reshape(-1, 3, 7)[q].reshape(-1, 7).copy()
            if not len(w):
                continue
            lungo, alto = (w[:, 0] - x0) / (x1 - x0), (w[:, asse] - a0) / (a1 - a0)
            if verso == "lato":
                u, s = (lungo if lato > 0 else 1.0 - lungo), 1.0 - alto
            else:                               # si legge da davanti alla macchina
                u, s = 1.0 - alto, lungo
            loc = np.stack([u, (k + np.clip(s, .01, .99)) / len(ADESIVI), u * 0], 1).astype("f4")
            w[:, :3] += w[:, 3:6] * .004
            fuori.append({"v": w, "loc": loc, "dipinta": 3.0 if materia == VERNICE else 4.0})
    return fuori


def scena_fe(dentro: bool, scelto: str = "", nostro: bool = True) -> list:
    """La GEN4: verniciata, o di vetro con dentro quello che si tocca."""
    P = pezzi_fe()
    if not dentro:
        return [{"v": P["guscio"], "loc": P["guscio"]}]
    fuori = [{"v": P["guscio"], "loc": P["guscio"], "fantasma": True, "tinta": VETRO}]
    chi = {"motore": "motore", "inverter": "inverter", "cambio": "cambio",
           "meccanica": "cambio", "elettrica": "inverter", "idraulica": "motore"}.get(scelto)
    for k in ("batteria", "motore", "inverter", "cambio", "davanti"):
        mio = nostro and k in ("motore", "inverter", "cambio")
        q = _tinta_piena(P[k], NOSTRO if mio else FORNITO)
        q["scelto"] = 1.0 if k == chi else 0.0
        fuori.append(q)
    return fuori


def scena_wec(dentro: bool, colori, scelto: str = "", tipo: str = "lmh",
              forma: dict | None = None, contro: dict | None = None,
              marchi: bool = False) -> list:
    """La hypercar con quella forma; con `contro`, un'altra le resta attorno in
    trasparenza: e' quella che c'e' in pista adesso."""
    P = pezzi_wec(forma)
    if not dentro:
        fondo, accento = colori
        ombra = []
        if contro is not None:
            Q = pezzi_wec(contro)
            ombra = [{"v": Q[k], "loc": Q[k], "fantasma": True, "tinta": T_CONTRO}
                     for k in ("corpo", "cabina", "fondo", "ala", "flap", "dorso")]
        return [q for k in ("corpo", "cabina", "fondo", "ala", "dorso", "ruote")
                for q in _vernicia(P[k], fondo, accento)] + _vernicia(
                    P["flap"], accento, accento) + ombra + (_adesivi(P, PT.pulita(forma)["fianchi"]) if marchi else []) + [
            dict(_tinta_piena(P[k], c), loc=np.tile(np.array(c, "f4") / 255.0, (len(P[k]), 1)),
                 dipinta=2.0) for k, c in (("fari", (255, 255, 250)), ("stop", (255, 40, 30)))]
    acceso = {"aero": ("corpo", "ala", "flap", "fondo"), "motore": ("propulsore",),
              "sospensioni": ("ruote",), "freni": ("ruote",), "raffreddamento": ("corpo",),
              "elettronica": ("ibrido",)}.get(scelto, ())
    fuori = []
    for k in ("corpo", "cabina", "fondo", "ala", "flap", "dorso", "ruote"):
        col = VETRO if k in ("ruote", "cabina") and k not in acceso else CONTATO
        fuori.append({"v": P[k], "loc": P[k], "fantasma": True,
                      "tinta": tuple(int(c * (1.0 if k in acceso else .5))
                                     for c in col)})
    for k in ("telaio", "propulsore", "cambio", "ibrido"):
        col = (NOSTRO if tipo == "lmh" else FORNITO) if k in ("telaio", "ibrido", "cambio") \
            else CONTATO
        q = _tinta_piena(P[k], col)
        q["scelto"] = 1.0 if k in acceso else 0.0
        fuori.append(q)
    return fuori


def scena_f1(squadra: str, disegni: dict) -> list:
    fuori = []
    for nome, v in O3.pezzi(squadra).items():
        if nome not in O3.ESPLOSO and nome != "ruote":
            continue
        w = O3.deforma(nome, v, disegni)
        if nome in ("motore", "gearbox"):
            fuori.append(_tinta_piena(w, CONTATO if nome == "motore" else NOSTRO))
        elif nome not in ("cooling", "brakes"):
            fuori.append({"v": w, "loc": v, "fantasma": True,
                          "tinta": VETRO if nome == "ruote" else tuple(c // 2 for c in NOSTRO)})
    return fuori


def fotografa(scena, tela, misura, sguardo, fondo, acc, angolo: float = 48.0):
    """Una foto sola, per le schede: la giostra si apre e si chiude. None se non va."""
    g = O3.Giostra()
    g.prepara("scheda", lambda: scena, tela or pygame.Surface((8, 8)), misura, sguardo, fondo, acc)
    g.lavora(angolo, 0.0)
    foto = g.foto(angolo)[0]
    g.libera()
    return foto
