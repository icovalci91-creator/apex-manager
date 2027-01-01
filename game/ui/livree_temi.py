"""I temi delle livree: come si dipinge quello che decide `core/livrea.py`.

Uno schema e' quello di `livree.SCHEMI`: tre tinte e delle forme in metri. Qui
se ne fanno di nuovi con gli stessi colori, e si ritoccano quelli che ci sono.
Le misure dei temi girano di poco col seme, cosi' due squadre con la stessa
idea non escono uguali.
"""
from __future__ import annotations

import random

from . import theme as T

# Con che tinta ogni squadra riempie le forme grandi, e con che tinta fa i fili.
# Chi non c'e' usa l'accento e il terzo colore: ma il giallo acido dell'Aston
# Martin o il rosso della Red Bull su mezza macchina non sarebbero piu' loro.
TINTE = {
    "astonmartin": ("terzo", "accento"), "redbull": ("#0A0B12", "terzo"),
    "audi": ("terzo", "accento"), "haas": ("terzo", "accento"),
    "ferrari": ("terzo", "accento"), "williams": ("accento", "terzo"),
}
# Quello che una squadra si porta dietro in ogni disegno: il muso giallo delle
# due squadre della Red Bull
_MUSO = [("fianco", "terzo", [(3.0, 0.0), (3.0, 0.5), (2.35, 0.55), (2.28, 0.25), (2.36, 0.0)]),
         ("sopra", "terzo", [(3.0, 0.0), (3.0, 0.8), (2.34, 0.8), (2.22, 0.0)])]
FIRMA = {"redbull": _MUSO, "racingbulls": _MUSO}
# Le tinte messe li' da uno sponsor, che se ne vanno con lui: il rosa
# dell'Alpine e' della BWT. {squadra: (sponsor, tinta)}
DEL_TITLE = {"alpine": ("bwt", "#F58FC6")}


def _luce(c) -> float:
    return T._luminanza(T.hex_rgb(c))


def _vivo(c) -> bool:
    r = T.hex_rgb(c)
    return max(r) - min(r) > 50


def _sostituisci(s: dict, vecchia: str, nuova: str) -> dict:
    gira = lambda c: nuova if isinstance(c, str) and c.upper() == vecchia.upper() else c
    fuori = {k: gira(v) for k, v in s.items()}
    if s.get("forme"):
        fuori["forme"] = [(d, gira(q), p) for d, q, p in s["forme"]]
    return fuori


# ------------------------------------------------------------------ i temi
# Ognuno riceve il caso e le tinte (grande, filo) e da' le forme, dal fondo in su.
def _lama(c, g, f):
    x, p = c.uniform(0.35, 1.05), c.uniform(1.0, 1.5)
    def striscia(a, b):
        return [(a, 0.0), (a - p, 1.1), (b - p, 1.1), (b, 0.0)]
    return [("fianco", g, [(x, 0.0), (x - p, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
            ("fianco", f, striscia(x + 0.16, x + 0.06)),
            ("sopra", g, [(x - p, 0.0), (x - 0.45 * p, 0.8), (-2.95, 0.8), (-2.95, 0.0)]),
            ("sopra", f, [(x - p + 0.16, 0.0), (x - 0.45 * p + 0.16, 0.8),
                          (x - 0.45 * p + 0.06, 0.8), (x - p + 0.06, 0.0)])]


def _onda(c, g, f):
    a, b = c.uniform(-0.05, 0.05), c.uniform(-0.25, 0.25)
    su = lambda d: [(3.0, 0.16 + d), (2.2, 0.32 + d), (1.5, 0.47 + d), (0.75 + b, 0.64 + a + d),
                    (0.05 + b, 0.52 + d), (-0.70 + b, 0.33 - a + d), (-1.45, 0.45 + d),
                    (-2.0, 0.72 + a + d), (-2.95, 0.86 + d)]
    giu = [(-2.95, 0.0), (3.0, 0.0)]
    return [("fianco", f, su(0.045) + giu), ("fianco", g, su(0.0) + giu),
            ("~sopra", g, [(0.70 + b, 0.40), (0.30, 0.74), (-0.60, 0.76), (-1.50, 0.50),
                           (-0.70, 0.40), (0.10, 0.42)])]


def _blocchi(c, g, f):
    x, w = c.uniform(-0.75, -0.25), c.uniform(0.30, 0.60)
    return [("fianco", g, [(x, 0.0), (x, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
            ("sopra", g, [(x, 0.0), (x, 0.8), (-2.95, 0.8), (-2.95, 0.0)]),
            ("fianco", f, [(x - 0.04, 0.0), (x - 0.04, 0.68), (x - w, 0.60), (x - w, 0.0)]),
            ("sopra", f, [(x - 0.04, 0.26), (x - 0.04, 0.8), (x - w, 0.8), (x - w, 0.22)]),
            ("fianco", g, [(3.0, 0.0), (3.0, 0.5), (2.62, 0.55), (2.62, 0.0)]),
            ("sopra", g, [(3.0, 0.0), (3.0, 0.8), (2.62, 0.8), (2.62, 0.0)])]


def _freccia(c, g, f):
    x, l = c.uniform(0.55, 1.15), c.uniform(0.55, 0.85)
    def punta(a, s):
        return [(a, 0.46), (a - 1.05, 1.1), (a - 1.05 - s, 1.1), (a - s, 0.46),
                (a - 1.05 - s, 0.0), (a - 1.05, 0.0)]
    return [("fianco", g, punta(x, l)), ("fianco", f, punta(x - l - 0.10, 0.12)),
            ("fianco", g, punta(x - l - 0.34, 0.24)),
            ("sopra", g, [(x + 0.9, 0.0), (x - 0.2, 0.8), (x - 0.2 - l, 0.8), (x + 0.9 - l, 0.0)]),
            ("sopra", f, [(x + 0.8 - l, 0.0), (x - 0.3 - l, 0.8), (x - 0.42 - l, 0.8),
                          (x + 0.68 - l, 0.0)])]


def _diviso(c, g, f):
    a, b = c.uniform(-0.05, 0.06), c.uniform(-0.05, 0.08)
    vita = [(3.0, 0.13), (2.2, 0.30), (1.5, 0.45), (0.80, 0.555 + a), (0.0, 0.50 + a),
            (-1.2, 0.40 + b), (-2.95, 0.52 + b)]
    return [("fianco", f, [(x, y + 0.03) for x, y in vita] + [(-2.95, 0.0), (3.0, 0.0)]),
            ("fianco", g, vita + [(-2.95, 0.0), (3.0, 0.0)]),
            ("sopra", g, [(0.75, 0.46), (0.75, 0.8), (-1.6, 0.8), (-1.6, 0.40)])]


def _scie(c, g, f):
    y, d = c.uniform(0.02, 0.09), c.uniform(0.10, 0.14)
    def scia(su, grosso, inizio):
        return [(inizio, 0.30 + su), (1.5, 0.47 + su), (0.6, 0.56 + su), (-0.8, 0.50 + su),
                (-2.95, 0.62 + su), (-2.95, 0.62 + su - grosso), (-0.8, 0.50 + su - grosso),
                (0.6, 0.56 + su - grosso * 0.7), (1.5, 0.47 + su - grosso * 0.5)]
    # tutte sopra o sotto alla scritta della pancia, che in mezzo non si legge
    return [("fianco", g, scia(y + 0.08, 0.07, 2.30)), ("fianco", f, scia(y + 0.08 + d, 0.03, 2.10)),
            ("fianco", g, scia(y - 0.22, 0.06, 1.90)),
            ("sopra", g, [(2.9, 0.0), (2.9, 0.045), (-2.9, 0.045), (-2.9, 0.0)]),
            ("sopra", f, [(2.6, 0.060), (2.6, 0.080), (-2.9, 0.080), (-2.9, 0.060)])]


def _coda(c, g, f):
    x, p = c.uniform(-1.95, -1.70), c.uniform(0.20, 0.45)
    fuori = []
    for dove, alto in (("fianco", 1.1), ("sopra", 0.8)):
        fuori.append((dove, g, [(x, 0.0), (x - p, alto), (-2.95, alto), (-2.95, 0.0)]))
        a = x
        for k, (vuoto, largo) in enumerate(((0.07, 0.20), (0.10, 0.14), (0.13, 0.09), (0.16, 0.05))):
            a += vuoto + largo
            fuori.append((dove, f if k == 1 else g, [(a, 0.0), (a - p, alto), (a - p - largo, alto),
                                                    (a - largo, 0.0)]))
    return fuori


def _punta(c, g, f):
    x, y = c.uniform(1.25, 1.95), c.uniform(0.62, 0.72)
    return [("fianco", f, [(3.0, 0.0), (3.0, 1.0), (x - 0.10, 1.0), (x + 0.20, 0.0)]),
            ("fianco", g, [(3.0, 0.0), (3.0, 1.0), (x, 1.0), (x + 0.30, 0.0)]),
            ("sopra", f, [(3.0, 0.0), (3.0, 0.8), (x + 0.1, 0.8), (x - 0.35, 0.0)]),
            ("sopra", g, [(3.0, 0.0), (3.0, 0.8), (x + 0.2, 0.8), (x - 0.25, 0.0)]),
            ("fianco", f, [(0.05, 1.1), (0.05, y + 0.06), (-1.1, y - 0.09), (-2.95, 0.50), (-2.95, 1.1)]),
            ("fianco", g, [(0.05, 1.1), (0.05, y + 0.10), (-1.1, y - 0.05), (-2.95, 0.54), (-2.95, 1.1)])]


def _storica(c, g, f):
    z, y = c.uniform(0.07, 0.13), c.uniform(0.0, 0.06)
    n = c.choice((2.30, 2.45, 2.60))
    return [("sopra", f, [(3.0, 0.0), (3.0, z + 0.03), (-2.9, z + 0.03), (-2.9, 0.0)]),
            ("sopra", g, [(3.0, 0.0), (3.0, z), (-2.9, z), (-2.9, 0.0)]),
            ("fianco", g, [(2.2, 0.36 + y), (1.0, 0.56 + y), (-0.6, 0.60 + y), (-2.0, 0.56 + y),
                           (-2.0, 0.53 + y), (-0.6, 0.55 + y), (1.0, 0.52 + y)]),
            ("fianco", f, [(n, 0.0), (n, 0.6), (n - 0.10, 0.6), (n - 0.10, 0.0)]),
            ("sopra", f, [(n, 0.0), (n, 0.8), (n - 0.10, 0.8), (n - 0.10, 0.0)])]


TEMI = {"lama": _lama, "onda": _onda, "blocchi": _blocchi, "freccia": _freccia, "diviso": _diviso,
        "scie": _scie, "coda": _coda, "punta": _punta, "storica": _storica}
SOTTO = [(3.0, 0.0), (3.0, 0.10), (1.6, 0.16), (0.75, 0.19), (-0.6, 0.18), (-1.6, 0.16), (-2.9, 0.20),
         (-2.9, 0.0)]


def _colore(s: dict, quale: str) -> str:
    return quale if quale[0] == "#" else s[quale]


def _scuro(s: dict) -> str:
    c = min((s["fondo"], s["accento"], s["terzo"]), key=_luce)
    return c if _luce(c) < 0.03 else "#121316"


def _nuovo(s: dict, squadra: str, tema: str, caso) -> dict:
    """Uno schema nuovo coi colori di prima. Le ali e le paratie stanno insieme al
    fondo o alla tinta grande; halo e pavimento restano scuri."""
    g, f = TINTE.get(squadra, ("accento", "terzo"))
    gc, fc = _colore(s, g), _colore(s, f)
    forme = [x for x in TEMI[tema](caso, gc, fc)]
    if tema != "storica":
        forme.append(("fianco", _scuro(s), SOTTO))
    if caso.random() < 0.55 and tema not in ("punta", "blocchi"):   # la presa d'aria
        forme.append(("fianco", fc, [(0.05, 1.10), (-0.40, 1.10), (-0.28, 0.885), (0.05, 0.865)]))
    forme += FIRMA.get(squadra, [])
    # le ali dicono le tinte per nome: la grande, se e' un colore suo, prende il posto del terzo
    fuori = {k: v for k, v in s.items() if k not in ("zone", "pancia")}
    fuori["forme"] = forme
    nome_g = g if g[0] != "#" else "fondo"
    fuori["ali"] = "fondo" if tema == "storica" else caso.choice((nome_g, nome_g, "fondo"))
    fuori["paratia"] = caso.choice((nome_g, "fondo"))
    fuori["halo"] = caso.choice((_scuro(s), _scuro(s), s["fondo"]))
    fuori["cerchio"] = caso.choice((fc, _scuro(s), "#17181A"))
    return fuori


def _ritocca(s: dict, squadra: str, caso, passo: int) -> dict:
    """Le stesse forme un po' spostate, e i particolari di un'altra tinta."""
    dx, dy = caso.uniform(-0.16, 0.16), caso.uniform(-0.035, 0.035)
    g, f = TINTE.get(squadra, ("accento", "terzo"))
    gc, fc = _colore(s, g), _colore(s, f)
    fuori = dict(s)

    def sposta(dove, punti):
        fianco = not dove.endswith("sopra") and "meta" not in dove
        # i bordi della tela restano dove sono, se no si scopre il fondo
        return [(x + dx if -2.6 < x < 2.55 else x,
                 y + dy if fianco and 0.05 < y < 1.0 else y) for x, y in punti]
    if s.get("forme"):
        fuori["forme"] = [(d, q, sposta(d, p)) for d, q, p in s["forme"]]
        if passo % 2 or caso.random() < 0.4:        # un filo in piu', sulla spalla
            y, x = caso.uniform(0.0, 0.05), caso.uniform(0.3, 1.2)
            fuori["forme"].append(("fianco", fc, [(x, 0.60 + y), (-0.6, 0.655 + y), (-1.9, 0.60 + y),
                                                  (-1.9, 0.575 + y), (-0.6, 0.625 + y)]))
    nome_g = g if g[0] != "#" else "fondo"
    altre = [a for a in (nome_g, "fondo") if a != s.get("ali")] or [nome_g]
    if caso.random() < 0.6:
        fuori["ali"] = caso.choice(altre)
    if caso.random() < 0.5:
        fuori["paratia"] = caso.choice((nome_g, "fondo"))
    fuori["cerchio"] = caso.choice((fc, gc, _scuro(s), "#17181A"))
    # la stessa tinta un niente piu' chiara o piu' scura: si vede solo di fianco
    # a quella dell'anno prima, come nella realta'
    k = caso.uniform(0.90, 1.08)
    fuori["fondo"] = "#%02X%02X%02X" % tuple(min(255, int(c * k)) for c in T.hex_rgb(s["fondo"]))
    return fuori


def applica(s: dict, squadra: str, stato: dict, title: dict | None = None,
            title_id: str | None = None) -> dict:
    """Lo schema `s` come lo vuole quella livrea. `title` e' il marchio che da' il
    nome alla squadra adesso, `title_id` il suo id ("" se non c'e')."""
    s = dict(s)
    via = DEL_TITLE.get(squadra)
    if via and title_id is not None and title_id != via[0]:
        suo = (title or {}).get("colori") or ["#F2F2F2"]
        s = _sostituisci(s, via[1], suo[0] if _vivo(suo[0]) else "#F2F2F2")
    tema, seme, passo = stato.get("tema", "casa"), int(stato.get("seme", 0)), int(stato.get("passo", 0))
    if tema in TEMI:
        s = _nuovo(s, squadra, tema, random.Random(f"{squadra}|{tema}|{seme}"))
    if passo:
        s = _ritocca(s, squadra, random.Random(f"{squadra}|{seme}|{passo}"), passo)
    return s
