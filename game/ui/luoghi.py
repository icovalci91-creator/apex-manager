"""I luoghi simbolo: quello che fa dire "questo e' Monza" senza leggere il nome.

I dintorni veri (`dintorni.py`) mettono case, strade e boschi, ma di ogni cosa
sanno solo la pianta: un'ala abbandonata della pista, una galleria o una barca
all'ormeggio per loro non esistono. Qui si costruiscono a mano, circuito per
circuito, nei punti veri che `tools/fetch_luoghi.py` ha preso da OpenStreetMap.

Li usa solo la vista realistica: `circuito3d.Circuito` chiama `costruisci`
prima di palazzi e alberi, che cosi' lasciano loro il posto. Se il file
di un circuito manca non si costruisce niente, e il resto non cambia.
"""
from __future__ import annotations

import json
import math

from .. import config as C
from . import pista3d as G

GRIGIO = (0.60, 0.59, 0.55)
FERRO = (0.62, 0.64, 0.66)
GUARD_RAIL, ACCESO = 122, 33        # gli stessi numeri di `circuito3d`
TESTA = G.MEZZA_PISTA + G.CORDOLO


def leggi(track) -> list:
    """Le voci del file del circuito, in metri del mondo 3D: (tag, punti)."""
    percorso = C.DINTORNI / "luoghi" / f"{track.id}.json"
    if not getattr(track, "geo", None) or not percorso.exists():
        return []
    try:
        voci = json.loads(percorso.read_text(encoding="utf-8"))["voci"]
    except (OSError, ValueError, KeyError):
        return []
    fuori = []
    for v in voci:
        punti = [track.metri_da(a, b) for a, b in v["p"]]
        fuori.append((v["tag"], [(x, -y) for x, y in punti]))
    return fuori


# ------------------------------------------------------------- attrezzi
def ricampiona(punti: list, passo: float) -> list:
    """La stessa linea con un punto ogni `passo` metri."""
    fuori, resto = [punti[0]], passo
    for a, b in zip(punti, punti[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        fatto = 0.0
        while d - fatto >= resto:
            fatto += resto
            t = fatto / d
            fuori.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            resto = passo
        resto -= d - fatto
    return fuori


def cuci(linee: list, vicino: float = 3.0) -> list:
    """Attacca le linee che si toccano agli estremi: la mappa le spezza dove
    cambia un'etichetta, la pista vera no."""
    linee = [list(q) for q in linee]
    fatte = []
    while linee:
        q = linee.pop()
        cambia = True
        while cambia:
            cambia = False
            for k, r in enumerate(linee):
                for giro in (r, r[::-1]):
                    if math.dist(q[-1], giro[0]) < vicino:
                        q += giro[1:]
                    elif math.dist(q[0], giro[-1]) < vicino:
                        q = giro[:-1] + q
                    else:
                        continue
                    linee.pop(k)
                    cambia = True
                    break
                if cambia:
                    break
        fatte.append(q)
    return fatte


def _media(v: list, m: int) -> list:
    n = len(v)
    return [sum(v[max(0, i - m):i + m + 1]) / len(v[max(0, i - m):i + m + 1]) for i in range(n)]


def libera(geo, x: float, z: float) -> None:
    """Qui gli alberi non ci crescono (il raggio e' quello delle tribune)."""
    geo._tribune_dove.append((x, z))


# ------------------------------------------------------ la sopraelevata
def sopraelevata(geo, linea: list, largo: float = 10.0, pendenza: float = 38.0) -> None:
    """Un vecchio anello di velocita': cemento a lastroni, inclinato quanto
    chiede la curva, col guard rail arrugginito in cima e i pilastri sotto.
    Dove scavalca la pista di oggi diventa un ponte."""
    passo = 5.0
    p = ricampiona(linea, passo)
    n = len(p)
    if n < 12:
        return
    dirs = []
    for i in range(n):
        a, b = p[max(0, i - 2)], p[min(n - 1, i + 2)]
        d = math.dist(a, b) or 1.0
        dirs.append(((b[0] - a[0]) / d, (b[1] - a[1]) / d))
    curva = []
    for i in range(n):
        a, b = dirs[max(0, i - 4)], dirs[min(n - 1, i + 4)]
        curva.append((a[0] * b[1] - a[1] * b[0]) / (8 * passo))
    curva = _media(curva, 6)
    # il raggio delle curve sopraelevate di Monza e' 320 metri
    piega = _media([max(-1.0, min(1.0, c * 330.0)) for c in curva], 8)
    piega = [0.0 if abs(v) < 0.12 else v for v in piega]
    piega = _media(piega, 4)
    distanza = [geo.vicino(x, z, 80.0) for x, z in p]
    ponte = [d < TESTA + 6.0 for d, _ in distanza]
    # la quota: per terra, ma sopra la pista ci vuole il posto per passarci
    y = [geo.terra(x, z) + 0.25 for x, z in p]
    pista = {i: (distanza[i][1] or 0.0) + 5.6 for i in range(n) if ponte[i]}
    for i in range(n):
        for k, q in pista.items():
            y[i] = max(y[i], q - max(0.0, abs(i - k) * passo - 18.0) * 0.07)
    y = _media(y, 5)
    for i in pista:
        y[i] = max(y[i], pista[i])
    fette = 7

    def taglio(i):
        """I punti di traverso, dall'interno in su, e la normale."""
        (x, z), (dx, dz) = p[i], dirs[i]
        s = piega[i]
        lato = -1.0 if s > 0 else 1.0          # l'esterno della curva
        rx, rz = -dz * lato, dx * lato
        alfa = math.radians(pendenza) * abs(s)
        u, h, fila = -largo / 2, 0.0, []
        for k in range(fette + 1):
            fila.append((x + rx * u, y[i] + h, z + rz * u))
            # la parete si drizza salendo: in basso quasi piana
            a = alfa * (0.35 + 1.15 * k / fette)
            u += largo / fette * math.cos(a)
            h += largo / fette * math.sin(a)
        return fila, (rx, rz)
    tagli = [taglio(i) for i in range(n)]
    for i in range(n - 1):
        (a, r), (b, _) = tagli[i], tagli[i + 1]
        if (a[0][0] - b[0][0]) ** 2 + (a[0][2] - b[0][2]) ** 2 > (passo * 2.2) ** 2:
            continue        # qui l'inclinazione cambia lato: sul dritto e' piatto lo stesso
        lastra = 0.86 + 0.14 * ((i // 2 * 7) % 5) / 4
        for k in range(fette):
            col = tuple(c * lastra * (0.92 if k % 3 == 0 else 1.0) for c in GRIGIO)
            geo.quad(a[k], b[k], b[k + 1], a[k + 1], col, 0.0, None, G.M_TETTO)
        su, giu = (a[-1], b[-1]), (a[0], b[0])
        nor = (r[0], 0.0, r[1])
        geo.quad(su[0], su[1], (su[1][0], su[1][1] + 0.9, su[1][2]),
                 (su[0][0], su[0][1] + 0.9, su[0][2]), (0.55, 0.42, 0.34), 0.0,
                 (-nor[0], 0.0, -nor[2]), GUARD_RAIL, (0.0, 0.0, 0.9, 0.9))
        sospeso = ponte[i] or ponte[i + 1]
        terra = [geo.terra(q[0], q[2]) - 0.5 for q in su + giu]
        for (q0, q1), nn, t in ((su, nor, terra[:2]), (giu, (-nor[0], 0.0, -nor[2]), terra[2:])):
            basso = (q0[1] - 0.8, q1[1] - 0.8) if sospeso else t
            if q0[1] - basso[0] > 0.6:
                geo.quad((q0[0], basso[0], q0[2]), (q1[0], basso[1], q1[2]), q1, q0,
                         tuple(c * 0.62 for c in GRIGIO), 0.0, nn)
        if sospeso:         # il ponte ha anche la pancia
            geo.quad(*((q[0], q[1] - 0.8, q[2]) for q in (a[0], b[0], b[-1], a[-1])),
                     tuple(c * 0.4 for c in GRIGIO), 0.0, (0.0, -1.0, 0.0))
        elif i % 2 == 0 and su[0][1] - terra[0] > 2.5:      # i contrafforti
            q, h = su[0], su[0][1] - terra[0]
            f = dirs[i]
            for s in (-0.25, 0.25):
                x, z = q[0] + f[0] * s, q[2] + f[1] * s
                geo.tri((x, q[1] - 0.2, z), (x, terra[0], z),
                        (x + nor[0] * h * 0.45, terra[0], z + nor[2] * h * 0.45),
                        tuple(c * 0.75 for c in GRIGIO), 0.0, (f[0], 0.0, f[1]))
        if i % 3 == 0:
            libera(geo, a[fette // 2][0], a[fette // 2][2])


# --------------------------------------------------------------- le barche
def barca(geo, x: float, z: float, ang: float, lunga: float, rng) -> None:
    """Uno yacht all'ormeggio: scafo, ponti con le vetrate scure, il radar."""
    ca, sa = math.cos(ang), math.sin(ang)
    y0 = G.LIVELLO_ACQUA - 0.3
    larga, alta = lunga * 0.21, lunga * 0.075 + 0.7
    g = 0.7 if geo.notte else 0.0

    def P(u, w, h):
        return (x + ca * u - sa * w, y0 + h, z + sa * u + ca * w)
    blu = rng.random() < 0.22
    scafo = (0.05, 0.09, 0.18) if blu else (0.90, 0.90, 0.91)
    # la pianta: poppa quadra, fianchi quasi dritti, prua che si chiude
    pianta = [(-0.50, 0.42), (-0.20, 0.50), (0.12, 0.46), (0.32, 0.30), (0.44, 0.13), (0.52, 0.0)]
    for (u0, w0), (u1, w1) in zip(pianta, pianta[1:]):
        for s in (-1, 1):
            a, b = (u0 * lunga, s * w0 * larga), (u1 * lunga, s * w1 * larga)
            d = math.dist(a, b)
            nu, nw = (b[1] - a[1]) / d * -s, (b[0] - a[0]) / d * s
            nor = (ca * nu - sa * nw, 0.15, sa * nu + ca * nw)
            su0, su1 = alta * (1 + 0.35 * max(0, u0)), alta * (1 + 0.35 * max(0, u1))
            geo.quad(P(a[0], a[1] * 0.86, 0), P(b[0] * 0.95, b[1] * 0.75, 0), P(*b, su1), P(*a, su0),
                     scafo, 0.0, nor)
        geo.quad(P(u0 * lunga, -w0 * larga, alta), P(u1 * lunga, -w1 * larga, alta),
                 P(u1 * lunga, w1 * larga, alta), P(u0 * lunga, w0 * larga, alta),
                 (0.55, 0.42, 0.28), 0.0, (0, 1, 0))
    geo.quad(P(-lunga / 2, -larga * .42, 0), P(-lunga / 2, larga * .42, 0),
             P(-lunga / 2, larga * .42, alta), P(-lunga / 2, -larga * .42, alta), scafo, 0.0,
             (-ca, 0.0, -sa))
    ponti = 1 if lunga < 20 else (2 if lunga < 38 else 3)
    h = alta
    for k in range(ponti):
        lu, la = lunga * (0.56 - 0.13 * k), larga * (0.74 - 0.10 * k)
        cx, _, cz = P(-lunga * (0.08 + 0.02 * k), 0, 0)
        geo.scatola(cx, y0 + h, cz, lu, la, 1.9, ang, (0.04, 0.05, 0.07), g)
        geo.scatola(cx - ca * lunga * 0.03, y0 + h + 1.9, cz - sa * lunga * 0.03, lu * 1.12,
                    la * 1.1, 0.35, ang, (0.92, 0.92, 0.93), 0.0, None, G.M_PIANO)
        h += 2.25
    cx, _, cz = P(-lunga * 0.12, 0, 0)
    geo.scatola(cx, y0 + h, cz, 0.35, larga * 0.35, lunga * 0.05, ang, (0.88, 0.88, 0.9))


# -------------------------------------------------------------- la galleria
def galleria(geo, da: int, a: int, mare: float, alto: float = 5.6) -> None:
    """La pista passa sotto a un palazzo: soffitto, parete dal lato del monte,
    pilastri dal lato del mare (`mare` e' +1 a destra, -1 a sinistra), e le
    lampade in fila sul soffitto. Va dal punto `da` al punto `a` del giro."""
    n = geo.n
    quanti = (a - da) % n
    m = TESTA + geo.fuga + 0.7
    chiaro = (0.62, 0.60, 0.55)

    def Q(i, off, h):
        p, r = geo.P[i % n], geo.R[i % n]
        return (p[0] + r[0] * off, p[1] + h, p[2] + r[2] * off)
    for k in range(quanti):
        i, j = da + k, da + k + 1
        r = geo.R[i % n]
        geo.quad(Q(i, -m, alto), Q(j, -m, alto), Q(j, m, alto), Q(i, m, alto), (0.52, 0.47, 0.38), 0.55,
                 (0.0, -1.0, 0.0), ACCESO)
        geo.quad(Q(i, -m - 2, alto + 1.2), Q(j, -m - 2, alto + 1.2), Q(j, m + 2, alto + 1.2),
                 Q(i, m + 2, alto + 1.2), chiaro, 0.0, (0, 1, 0), G.M_TETTO)
        monte = -mare * m
        geo.quad(Q(i, monte, 0), Q(j, monte, 0), Q(j, monte, alto), Q(i, monte, alto), (0.60, 0.54, 0.44),
                 0.7, (r[0] * mare, 0.0, r[2] * mare), ACCESO)
        for lato, giu in ((mare, alto - 0.9), (-mare, alto)):
            o = lato * (m + 2)
            geo.quad(Q(i, o, giu), Q(j, o, giu), Q(j, o, alto + 1.2), Q(i, o, alto + 1.2), chiaro,
                     0.0, (r[0] * lato, 0.0, r[2] * lato))
        f = geo.F[i % n]
        ang = math.atan2(f[2], f[0])
        if k % 2 == 0:
            q = Q(i, mare * (m + 0.5), 0)
            geo.scatola(q[0], q[1], q[2], 0.8, 0.8, alto, ang, chiaro)
        for off in (-m * 0.55, m * 0.55):       # le lampade, accese anche di giorno
            q = Q(i, off, alto - 0.22)
            geo.scatola(q[0], q[1], q[2], 2.2, 0.35, 0.16, ang, (1.0, 0.90, 0.72), 14.0, None,
                        G.M_PIANO, ACCESO)
            geo.quad(*(Q(e, off + s, alto - 0.23) for e, s in ((i, -.2), (i, .2), (j, .2), (j, -.2))),
                     (1.0, 0.90, 0.72), 14.0, (0.0, -1.0, 0.0), ACCESO)


# -------------------------------------------------------- le tribune vere
COLORI = ((0.22, 0.34, 0.64), (0.72, 0.18, 0.18), (0.86, 0.74, 0.22), (0.20, 0.54, 0.42))


def _centro(p: list) -> tuple:
    q = p[:-1] if len(p) > 2 and p[0] == p[-1] else p
    return sum(a for a, _ in q) / len(q), sum(b for _, b in q) / len(q)


def _rettangolo(p: list) -> tuple:
    """La pianta come rettangolo: centro, direzione del lato lungo, mezzo
    lungo, mezzo largo."""
    k = max(range(len(p) - 1), key=lambda i: math.dist(p[i], p[i + 1]))
    d = math.dist(p[k], p[k + 1]) or 1.0
    f = ((p[k + 1][0] - p[k][0]) / d, (p[k + 1][1] - p[k][1]) / d)
    a = [q[0] * f[0] + q[1] * f[1] for q in p]
    b = [-q[0] * f[1] + q[1] * f[0] for q in p]
    m, n = (min(a) + max(a)) / 2, (min(b) + max(b)) / 2
    lungo, largo = (max(a) - min(a)) / 2, (max(b) - min(b)) / 2
    c = (m * f[0] - n * f[1], m * f[1] + n * f[0])
    if largo > lungo:
        f, lungo, largo = (-f[1], f[0]), largo, lungo
    return c, f, lungo, largo


def togli_edifici(geo, x: float, z: float, raggio: float) -> None:
    """I palazzi generici che stanno dove ora si costruisce qualcosa di vero."""
    if geo.osm:
        geo.osm["edifici"] = [e for e in geo.osm["edifici"]
                              if math.dist(_centro(e[0]), (x, z)) > raggio]


def tribune(geo) -> bool:
    """Le tribune dove stanno davvero, rivolte alla pista. Risponde False se la
    mappa ne conosce troppo poche: allora restano quelle inventate."""
    voci = [(t, p) for t, p in geo.voci if t.get("building") == "grandstand" and len(p) >= 4]
    pronte = []
    limite = TESTA + geo.fuga + 1.5
    for tag, p in voci:
        c, f, L, P = _rettangolo(p)
        if L < 6 or L > 160 or P < 2 or geo.vicino(*c, 130.0)[0] > 125.0:
            continue
        r = (-f[1], f[0])
        prima = geo.vicino(c[0] - r[0] * P, c[1] - r[1] * P, 140.0)[0]
        dopo = geo.vicino(c[0] + r[0] * P, c[1] + r[1] * P, 140.0)[0]
        if prima > dopo:
            r = (-r[0], -r[1])
        # nel gioco la via di fuga e' uguale per tutti: chi ci sta sopra arretra
        for indietro in range(0, 19, 2):
            q = (c[0] + r[0] * indietro, c[1] + r[1] * indietro)
            if all(geo.vicino(q[0] + f[0] * L * u + r[0] * P * v, q[1] + f[1] * L * u + r[1] * P * v,
                              60.0)[0] > limite for u in (-1, -.5, 0, .5, 1) for v in (-1, 1)):
                break
        else:
            continue
        if any(math.dist(q, a[1]) < max(P, a[4]) for a in pronte):
            continue
        # i box del gioco possono stare dove nella realta' c'e' una tribuna
        if any(math.dist((q[0] + f[0] * L * u, q[1] + f[1] * L * u), (b[0], b[2])) < 26.0 + P
               for b in geo.box_P[::3] for u in (-1, 0, 1)):
            continue
        pronte.append((tag, q, r, L, P))
        togli_edifici(geo, *c, 7.0)
    if len(pronte) < 4:
        return False
    for k, (tag, c, r, L, P) in enumerate(pronte):
        # u corre lungo i gradoni, v sale allontanandosi dalla pista
        f, prof = (r[1], -r[0]), 2 * P
        y = min(geo.terra(c[0] + f[0] * L * u, c[1] + f[1] * L * u) for u in (-1, 0, 1)) - 0.3
        basso, alto = 1.6, 1.6 + min(13.0, prof * 0.58)

        def pt(u, v, h, c=c, f=f, r=r, y=y):
            v -= P
            return (c[0] + f[0] * u + r[0] * v, y + h, c[1] + f[1] * u + r[1] * v)
        g = 0.7 if geo.notte else 0.0
        col = COLORI[k % len(COLORI)]
        geo._gradinate(pt, L, prof, basso, alto, col, g, r, f)
        grigio = (0.55, 0.56, 0.60)
        ang = math.atan2(f[1], f[0])
        coperta = tag.get("covered") == "yes" or "roof:shape" in tag or prof > 17
        piloni = max(2, int(2 * L // 9) + 1)
        for j in range(piloni):
            u = -L + 0.6 + (2 * L - 1.2) * j / (piloni - 1)
            x, _, z = pt(u, prof - 0.2, 0)
            geo.scatola(x, y, z, 0.35, 0.35, alto + (4.4 if coperta else 1.1), ang, grigio)
            x, _, z = pt(u, prof * 0.5, 0)
            geo.scatola(x, y, z, 0.35, 0.35, (basso + alto) / 2 - 1.2, ang, grigio)
        geo.quad(pt(-L, prof, alto - 1.5), pt(L, prof, alto - 1.5), pt(L, prof, alto + 1.1),
                 pt(-L, prof, alto + 1.1), G._mix(col, (0.5, 0.5, 0.5), 0.35), g, (r[0], 0, r[1]))
        if coperta:
            geo.quad(pt(-L, prof * .2, alto + 5), pt(L, prof * .2, alto + 5), pt(L, prof + 1, alto + 4),
                     pt(-L, prof + 1, alto + 4), (0.90, 0.91, 0.93), g, None, G.M_TETTO)
            geo.quad(pt(-L, prof * .2, alto + 4.3), pt(L, prof * .2, alto + 4.3),
                     pt(L, prof * .2, alto + 5), pt(-L, prof * .2, alto + 5), col, g,
                     (-r[0], 0, -r[1]))
        for u in range(-int(L), int(L) + 1, 10):
            libera(geo, *pt(u, P, 0)[::2])
    # un traguardo senza nessuno davanti ai box sembrerebbe abbandonato
    via = [geo.P[i % geo.n] for i in range(-40, 50, 6)]
    if not any(math.dist(a[1], (p[0], p[2])) < 60.0 for a in pronte for p in via):
        geo._tribune_via(COLORI)
    return True


def prato(geo, poli: list, denso: float = 0.22) -> None:
    """Gente seduta sull'erba di una collina, come alla Rivazza."""
    xs, zs = [p[0] for p in poli], [p[1] for p in poli]
    area = (max(xs) - min(xs)) * (max(zs) - min(zs))
    rng, limite = geo.rng, TESTA + geo.fuga + 2.5
    for k in range(int(min(area * denso, 5000))):
        x, z = rng.uniform(min(xs), max(xs)), rng.uniform(min(zs), max(zs))
        dentro = False
        for a, b in zip(poli, poli[1:] + poli[:1]):
            if (a[1] > z) != (b[1] > z) and x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]:
                dentro = not dentro
        if not dentro or geo.vicino(x, z, 40.0)[0] < limite:
            continue
        i = min(range(0, geo.n, 3), key=lambda i: (geo.P[i][0] - x) ** 2 + (geo.P[i][2] - z) ** 2)
        p = geo.P[i]
        d = math.dist((p[0], p[2]), (x, z)) or 1.0
        geo.gente.append((x, geo.terra(x, z) - 0.05, z, (p[0] - x) / d, (p[2] - z) / d, rng.random(),
                          rng.random(), 1.0 if geo.notte else 0.0, *COLORI[k % 4]))
        if k % 40 == 0:
            libera(geo, x, z)


# ------------------------------------------------------- circuito per circuito
def _torre(geo, p: list, alto: float, col, fascia) -> None:
    """Una torre di vetro con la corona colorata."""
    q = p[:-1] if p[0] == p[-1] else p
    c = _centro(p)
    togli_edifici(geo, *c, 9.0)
    if geo.vicino(*c, 60.0)[0] < TESTA + geo.fuga + 3.0:
        # troppo a ridosso della pista del gioco: si arretra
        v = geo.vicino
        dx, dz = max(((math.cos(a / 8 * math.tau), math.sin(a / 8 * math.tau)) for a in range(8)),
                     key=lambda d: v(c[0] + d[0] * 14, c[1] + d[1] * 14, 90.0)[0])
        q = [(a + dx * 14, b + dz * 14) for a, b in q]
    y = min(geo.terra(*a) for a in q) - 0.4
    geo._edificio(q, y, alto, col, 0.6 if geo.notte else 0.0)
    m = _centro(q)
    largo = [(m[0] + (a - m[0]) * 1.12, m[1] + (b - m[1]) * 1.12) for a, b in q]
    for a, b in zip(largo, largo[1:] + largo[:1]):
        d = math.dist(a, b) or 1.0
        nor = ((b[1] - a[1]) / d, 0.0, -(b[0] - a[0]) / d)
        if nor[0] * (a[0] - m[0]) + nor[2] * (a[1] - m[1]) < 0:
            nor = (-nor[0], 0.0, -nor[2])
        geo.quad((a[0], y + alto - 1, a[1]), (b[0], y + alto - 1, b[1]), (b[0], y + alto + 2.6, b[1]),
                 (a[0], y + alto + 2.6, a[1]), fascia, 0.6 if geo.notte else 0.0, nor)
    for a, b, k in geo._triangola(largo):
        geo.tri(*((largo[i][0], y + alto + 2.6, largo[i][1]) for i in (a, b, k)), (0.6, 0.6, 0.6),
                0.0, (0, 1, 0), G.M_TETTO)


def _monza(geo) -> None:
    linee = [p for t, p in geo.voci if t.get("highway") == "raceway"
             and "Pirelli" not in t.get("name", "")
             and (t.get("historic") == "ruins" or "Sopraelevata" in t.get("name", ""))]
    for linea in cuci(linee):
        sopraelevata(geo, linea)


def _cupola(geo, x, y, z, r, alto, col) -> None:
    fette, giri = 12, 5
    anelli = []
    for k in range(giri + 1):
        a = math.pi / 2 * k / giri
        anelli.append([(x + r * math.cos(a) * math.cos(t), y + alto * math.sin(a),
                        z + r * math.cos(a) * math.sin(t))
                       for t in (math.tau * j / fette for j in range(fette + 1))])
    for a, b in zip(anelli, anelli[1:]):
        for j in range(fette):
            t = math.tau * (j + .5) / fette
            geo.quad(a[j], a[j + 1], b[j + 1], b[j], col, 0.0,
                     G._norm((math.cos(t), (a[0][1] - y) / alto + .2, math.sin(t))))


def _casino(geo, x: float, z: float) -> None:
    """Il Casino' di Monte Carlo: il corpo color crema, le due torrette e le
    cupole di rame verde."""
    togli_edifici(geo, x, z, 34.0)
    i = min(range(geo.n), key=lambda i: (geo.P[i][0] - x) ** 2 + (geo.P[i][2] - z) ** 2)
    p = geo.P[i]
    d = math.dist((p[0], p[2]), (x, z)) or 1.0
    r = ((p[0] - x) / d, (p[2] - z) / d)            # verso la pista
    serve = TESTA + geo.fuga + 17.0 - d
    if serve > 0:
        x, z = x - r[0] * serve, z - r[1] * serve
    f, ang = (-r[1], r[0]), math.atan2(r[0], -r[1])
    y = geo.terra(x, z) - 0.6
    crema, pietra, rame = (0.86, 0.76, 0.58), (0.93, 0.88, 0.76), (0.24, 0.46, 0.38)

    def Q(u, v):
        return x + f[0] * u + r[0] * v, z + f[1] * u + r[1] * v
    acceso = 0.8 if geo.notte else 0.0
    geo._edificio([Q(-27, -14), Q(27, -14), Q(27, 9), Q(-27, 9)], y, 15.0, crema, acceso)
    geo._edificio([Q(-11, 9), Q(11, 9), Q(11, 13), Q(-11, 13)], y, 17.5, pietra, acceso)
    for h in (6.4, 14.6):
        cx, cz = Q(0, -2.5)
        geo.scatola(cx, y + h, cz, 55.6, 24.4, 0.6, ang, pietra)
    for u in (-13.5, 13.5):
        cx, cz = Q(u, 9)
        geo.scatola(cx, y, cz, 5.4, 5.4, 22.0, ang, pietra)
        geo.scatola(cx, y + 22, cz, 6.2, 6.2, 0.6, ang, crema)
        for a, b in ((-2, -2), (2, -2), (2, 2), (-2, 2)):
            qx, qz = Q(u + a, 9 + b)
            geo.scatola(qx, y + 22.6, qz, 0.7, 0.7, 3.4, ang, pietra)
        geo.scatola(cx, y + 26, cz, 5.6, 5.6, 0.5, ang, pietra)
        _cupola(geo, cx, y + 26.5, cz, 2.6, 4.2, rame)
        geo.scatola(cx, y + 30.6, cz, 0.2, 0.2, 2.6, ang, (0.8, 0.65, 0.3))
    for u, s in ((0, 7.5), (-20, 4.6), (20, 4.6)):
        cx, cz = Q(u, -2)
        _cupola(geo, cx, y + 15.2, cz, s, s * 0.8, rame)
    cx, cz = Q(0, 11)                               # l'orologio sopra all'ingresso
    geo.scatola(cx, y + 17.5, cz, 6.0, 3.0, 3.6, ang, pietra)
    libera(geo, x, z)


def _monaco(geo) -> None:
    n = geo.n
    # il mare sta dalla parte dove il terreno manca, a meta' della galleria
    da, a = int(n * 0.446), int(n * 0.572)
    i = (da + a) // 2
    p, r = geo.P[i], geo.R[i]
    mare = max((1.0, -1.0), key=lambda s: sum(
        geo.terra(p[0] + r[0] * s * k, p[2] + r[2] * s * k) < G.LIVELLO_ACQUA for k in range(20, 200, 10)))
    galleria(geo, da, a, mare)
    for tag, q in geo.voci:
        if tag.get("name") == "Casino de Monte Carlo":
            _casino(geo, *q[0])
    # gli yacht: a pettine lungo i moli, dove c'e' acqua
    rng, messe = geo.rng, []

    def ormeggia(x, z, ang, lunga):
        ca, sa = math.cos(ang), math.sin(ang)
        cx, cz = x + ca * (lunga / 2 + 2.5), z + sa * (lunga / 2 + 2.5)
        for u in (-0.45, 0.0, 0.5):
            for w in (-0.12, 0.12):
                qx, qz = cx + ca * lunga * u - sa * lunga * w, cz + sa * lunga * u + ca * lunga * w
                if geo.terra(qx, qz) > G.LIVELLO_ACQUA - 0.05 or geo.vicino(qx, qz, 40.)[0] < TESTA + geo.fuga + 3:
                    return False
        if any(math.dist((cx, cz), (a, b)) < (l + lunga) * 0.5 and
               (abs((a - cx) * -sa + (b - cz) * ca) < (l + lunga) * 0.125) or
               math.dist((cx, cz), (a, b)) < (l + lunga) * 0.13 for a, b, l in messe):
            return False
        messe.append((cx, cz, lunga))
        barca(geo, cx, cz, ang, lunga, rng)
        return True
    for i in range(int(n * 0.60), int(n * 0.92), 1):
        p, r = geo.P[i], geo.R[i]
        for lato in (1.0, -1.0):
            ang = math.atan2(r[2] * lato, r[0] * lato)
            for d in range(int(TESTA + geo.fuga + 4), 60, 4):
                x, z = p[0] + r[0] * lato * d, p[2] + r[2] * lato * d
                if geo.terra(x, z) < G.LIVELLO_ACQUA - 0.05:
                    ormeggia(x, z, ang, rng.choice((24, 30, 36, 44, 52)))
                    break
    for tag, q in geo.voci:
        if tag.get("man_made") not in ("pier", "breakwater"):
            continue
        for x, z in ricampiona(q, 7.0):
            if len(messe) > 240 or abs(x - geo.cx) > geo.ext or abs(z - geo.cz) > geo.ext:
                continue
            for k in range(8):
                if ormeggia(x, z, k * math.pi / 4 + 0.35, rng.choice((14, 17, 20, 26))):
                    break


def _spa(geo) -> None:
    """I colori del Belgio sull'asfalto fuori dal Raidillon."""
    dove = [False] * geo.n
    for i in range(int(geo.n * 0.150), int(geo.n * 0.186)):
        dove[i] = True
    g = 1.0 if geo.notte else 0.0
    from .circuito3d import BORDO
    f = geo.fuga
    for lato in (1.0, -1.0):
        for k, col in enumerate(((0.05, 0.05, 0.06), (0.85, 0.65, 0.05), (0.70, 0.06, 0.08))):
            a, b = BORDO + 0.6 + k * (f - 2) / 3, BORDO + 0.6 + (k + 1) * (f - 2) / 3
            geo._nastro_lungo([(lato * a, 0.115, 0), (lato * b, 0.115, 1)], col, G.M_PIANO, dove, g)


def _imola(geo) -> None:
    for tag, p in geo.voci:
        nome = tag.get("name", "")
        if nome.startswith("Torre Aruba"):
            _torre(geo, p, 27.0, (0.10, 0.17, 0.24), (0.86, 0.40, 0.06))
        elif nome.startswith("Zona ") and len(p) >= 4:
            togli_edifici(geo, *_centro(p), 5.0)
            prato(geo, p)
        elif tag.get("name") == "Ayrton Senna":
            x, z = p[0]
            y = geo.terra(x, z)
            geo.scatola(x, y, z, 1.6, 1.2, 1.1, 0.4, (0.7, 0.69, 0.66))
            geo.scatola(x, y + 1.1, z, 0.55, 0.5, 1.25, 0.4, (0.12, 0.11, 0.09))
            libera(geo, x, z)


FATTI = {"monza": _monza, "monaco": _monaco, "spa": _spa, "imola": _imola}


def costruisci(geo) -> None:
    """Quello che serve a questo circuito, dopo i palazzi e prima degli alberi."""
    fa = FATTI.get(geo.track.id)
    if fa and geo.voci:
        fa(geo)
