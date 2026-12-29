"""Le macchine degli altri due programmi, nell'officina: la GEN4 e la hypercar.

La Formula E e' lo stesso modello che corre negli E-Prix, con dentro quello che si
puo' toccare: il propulsore dietro e' nostro, la batteria e il motore davanti sono
di tutti. La hypercar sta solo qui, perche' le gare di durata si guardano dal
muretto e non in 3D: e' un prototipo chiuso di fantasia, con le proporzioni della
classe, e non la macchina di una casa precisa.

Le foto le scatta la giostra dell'officina (`officina3d`), con le stesse luci.
"""
from __future__ import annotations

import pygame

from . import monoposto_viva as V
from . import officina3d as O3
from .monoposto import (CARBONIO, CASCO, CERCHIO, GOMMA, HALO, LUCE, METALLO, PASSO_FE,
                        RAGGIO_RUOTA_FE, SPECCHIO, VISIERA, _liscia, _sezione)
from .monoposto import LIVREA as VERNICE
from .officina3d import np

NOSTRO, CONTATO, FORNITO = (45, 205, 115), (245, 166, 35), (150, 162, 180)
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
_ASSE, _RUOTA = 1.575, .355      # passo 3,15 metri, ruote da 71 centimetri


def pezzi_wec() -> dict:
    """Un prototipo chiuso: cinque metri per due, la cabina a goccia, la pinna."""
    if "wec" in _FATTI:
        return _FATTI["wec"]
    P, L = {}, 144
    m = V._Fine(2)
    righe = [(2.47, .50, .13, .21), (2.42, .78, .10, .30), (2.24, .94, .08, .43),
             (1.98, .985, .08, .585), (_ASSE, 1.0, .08, .700), (1.18, .990, .08, .640),
             (.90, .955, .08, .500), (.55, .930, .08, .455), (.10, .940, .08, .490),
             (-.45, .965, .08, .560), (-1.00, .985, .09, .650), (-_ASSE, 1.0, .10, .735),
             (-2.02, .985, .17, .690), (-2.38, .955, .30, .610)]
    m.loft([(x, _sezione(w, w * .93, a, b, 5.0, L)) for x, w, a, b in _liscia(righe, 12)],
           VERNICE, VERNICE, CARBONIO)
    # dove ci sono le ruote la fiancata non c'e': il bordo lo copre il passaruota
    m.tris = [t for t in m.tris if not _dentro_ruota(t)]
    # le prese sul muso e gli sfoghi sopra alle ruote: strisce scure appena fuori
    for s in (-1, 1):
        for k in range(4):
            m.scatola(1.44 + .075 * k, 1.48 + .075 * k, .690, .706,
                      *sorted((s * .52, s * .74)), CARBONIO)
            m.scatola(-1.72 + .075 * k, -1.68 + .075 * k, .725, .741,
                      *sorted((s * .52, s * .74)), CARBONIO)
        m.scatola(.62, .92, .22, .40, *sorted((s * .935, s * .962)), CARBONIO)
        for k in range(4):           # i fari: quattro lame di luce per lato
            m.scatola(2.31 - .055 * k, 2.36 - .055 * k, .372 + .026 * k, .384 + .026 * k,
                      *sorted((s * (.50 + .02 * k), s * (.82 - .01 * k))), LUCE)
        m.scatola(-2.405, -2.385, .40, .57, *sorted((s * .80, s * .90)), LUCE)
    P["corpo"] = _vert(m)

    m = V._Fine(2)
    cupola = [(1.05, .28, .28, .44, .48), (.76, .47, .42, .44, .67), (.40, .57, .46, .44, .90),
              (.05, .59, .45, .44, 1.015), (-.35, .56, .40, .44, 1.040), (-.80, .45, .28, .44, .995),
              (-1.30, .29, .15, .44, .905), (-1.80, .16, .07, .44, .790), (-2.25, .08, .04, .44, .680)]
    m.loft([(x, _sezione(a, b, c, d, 3.2, L)) for x, a, b, c, d in _liscia(cupola, 5)],
           VISIERA, None, VERNICE)
    v = _vert(m)
    # vertice per vertice, non a facce: il bordo del vetro cosi' viene sfumato
    cx, cy, cz = v[:, 0], v[:, 1], np.abs(v[:, 2])
    vetro = (cx > -.30) & (cy < .985) & (cy > .54) & ~((cx < .13) & (cx > .05) & (cz > .3))
    v[~vetro, 6] = VERNICE
    P["cabina"] = v

    m = V._Fine(2)
    m.loft([(x, [(.040, -w), (.040, w), (.085, w), (.085, -w)]) for x, w in
            ((2.52, .40), (2.47, .66), (2.32, .88), (2.05, .985), (-2.05, .985), (-2.42, .95))],
           CARBONIO, CARBONIO, CARBONIO)
    for z in (-.55, -.28, 0.0, .28, .55):
        m.piastra([(-1.85, .08), (-2.50, .08), (-2.50, .30), (-2.10, .22)], .014, CARBONIO, z)
    P["fondo"] = _vert(m)

    m = V._Fine(2)
    m.piastra([(-.95, .93), (-1.35, 1.01), (-2.34, 1.06), (-2.40, .66), (-1.80, .72),
               (-1.25, .84)], .02, VERNICE)
    m.ala([(z, -2.22, .985, .32, 8.0) for z in (-.94, -.4, 0.0, .4, .94)], VERNICE, .12, .06, 12)
    m.ala([(z, -2.50, 1.035, .13, 24.0) for z in (-.94, -.4, 0.0, .4, .94)], CARBONIO, .10, .05, 12)
    for s in (-1, 1):
        m.piastra([(-2.10, .66), (-2.14, 1.09), (-2.66, 1.11), (-2.62, .86), (-2.40, .60)],
                  .018, VERNICE, s * .950)
    P["ala"] = _vert(m)

    m = V._Fine(2)
    for x in (_ASSE, -_ASSE):
        for s in (-1, 1):
            m.ruota(x, _RUOTA, s * .855 - .155, s * .855 + .155, s, (_RUOTA, .235), 10)
            # il passaruota: un anello scuro appena fuori dalla fiancata
            m.tornio(x, _RUOTA, [(_RUOTA + .020, s * .70), (_RUOTA + .020, s * 1.004),
                                 (_RUOTA + .062, s * 1.004), (_RUOTA + .075, s * .985)],
                     CARBONIO, 72)
    P["ruote"] = _vert(m)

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


def _dentro_ruota(t) -> bool:
    x, y, z = (sum(p[i] for p in t[:3]) / 3.0 for i in range(3))
    return abs(z) > .66 and (abs(x) - _ASSE) ** 2 + (y - _RUOTA) ** 2 < (_RUOTA + .045) ** 2


# -------------------------------------------------------------------- le scene
def _tinta_piena(v, colore) -> dict:
    lin = np.array([(c / 255.0) ** 2.2 for c in colore[:3]], "f4") * .55
    return {"v": v, "loc": np.tile(lin, (len(v), 1)), "dipinta": 1.2, "tinta": colore}


def _vernicia(v, fondo, accento) -> dict:
    """La hypercar non ha una tela sua: i colori della squadra stanno nei vertici."""
    lin = lambda c: np.array([(x / 255.0) ** 2.2 for x in c[:3]], "f4")
    tinte = {CARBONIO: (24, 25, 28), GOMMA: (20, 20, 21), CERCHIO: (70, 72, 78),
             METALLO: (140, 142, 148), VISIERA: (10, 14, 20), LUCE: (250, 250, 240),
             HALO: (24, 25, 28), SPECCHIO: (120, 130, 140), CASCO: (60, 62, 68)}
    col = np.tile(lin((90, 92, 98)), (len(v), 1))
    parte = np.rint(v[:, 6]).astype(int)
    for k, c in tinte.items():
        col[parte == k] = lin(c)
    vern = parte == VERNICE
    col[vern] = lin(fondo)
    # la seconda tinta: il bordo basso delle fiancate e le paratie dell'ala
    fascia = (v[:, 1] < .25) | (np.abs(v[:, 2]) > .93) & (v[:, 1] > .80)
    col[fascia & vern] = lin(accento)
    return {"v": v, "loc": col, "dipinta": 1.2, "tinta": fondo}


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


def scena_wec(dentro: bool, colori, scelto: str = "", tipo: str = "lmh") -> list:
    P = pezzi_wec()
    if not dentro:
        return [_vernicia(P[k], *colori) for k in ("corpo", "cabina", "fondo", "ala", "ruote")]
    acceso = {"aero": ("corpo", "ala", "fondo"), "motore": ("propulsore",),
              "sospensioni": ("ruote",), "freni": ("ruote",), "raffreddamento": ("corpo",),
              "elettronica": ("ibrido",)}.get(scelto, ())
    fuori = []
    for k in ("corpo", "cabina", "fondo", "ala", "ruote"):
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
