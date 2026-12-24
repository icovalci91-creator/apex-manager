"""Le livree delle monoposto: i colori della squadra e le scritte degli sponsor.

Ogni squadra ha il suo schema - il colore di fondo e le forme che ci stanno
sopra - ripreso da com'e' la sua macchina nel 2026. Sopra ci vanno le scritte
degli sponsor che ha sotto contratto *adesso*, nei posti dove stanno sulle
macchine vere: il title sponsor sul cofano, sui flap e sulle paratie, i partner
principali sulle pance e sul muso, i secondari sull'ala anteriore e sui fianchi
dell'abitacolo. Se in partita si firma con un marchio nuovo, alla gara dopo la
macchina lo porta.

La livrea e' un'immagine sola per squadra, dipinta qui con pygame al doppio
della misura e poi rimpicciolita (cosi' i bordi delle forme sono puliti), che
lo shader di `vernice3d` proietta sulla macchina:

  * il fianco destro, e sotto quello sinistro, che si legge al contrario
  * la vista da sopra: muso, cofano, pance
  * i flap delle due ali: a sinistra i posteriori, a destra gli anteriori
  * la riga di servizio: le scritte della gomma, le cifre per i numeri di gara,
    e le tinte di halo, casco, tuta e cerchi

Le misure sono quelle della macchina di `monoposto_viva`, in metri.
"""
from __future__ import annotations

import pygame

from . import qualita, theme as T
from .monoposto import _cr

# la tela, nelle misure con cui la legge lo shader; si dipinge a `DOPPIO` e si
# consegna a questa misura o, per Bassa e Media, a tre quarti
LARGA, ALTA = 2048, 1536
DOPPIO = 2
FIANCO_H = 432          # righe di ogni fianco
SOPRA_H = 384           # righe della vista da sopra
ALI_H = 128             # righe delle ali
ALI_Y = 2 * FIANCO_H + SOPRA_H
SERVIZIO_Y = ALI_Y + ALI_H
X0, X1 = -2.9, 3.0      # la macchina in lunghezza
Y1 = 1.1                # e in altezza
Z1 = 0.8                # meta' larghezza della vista da sopra

# Gli schemi. `fondo` e' il colore di tutto, `accento` e `terzo` le altre due
# tinte. `forme` sono le pennellate, nell'ordine: dove ("fianco", "destro",
# "sinistro", "sopra"), con che tinta, e i punti in metri - (x, y) sui fianchi,
# (x, z) da sopra, dove valgono per tutti e due i lati. Le forme che cominciano
# per "~" hanno il bordo curvo. Lo stesso schema puo' dire i colori di halo,
# casco, tuta, cerchi e ali.
#
# Le squadre senza `forme` - quelle di Formula E, e quelle nuove - usano le
# `zone`, che dicono dove vanno le tinte con dei nomi che valgono per tutti:
#   basso      la parte bassa dei fianchi, scura come il fondo vettura
#   spina      la fascia sul dorso, dal muso al cofano
#   pance      le pance, dall'imbocco in giu'
#   cofano     il cofano dietro alla presa d'aria
#   muso       la punta del muso
#   ali        i piani delle ali
#   fascia     una lama obliqua lungo il fianco
#   meta       la meta' posteriore della macchina
_SOTTO = [(3.0, 0.0), (3.0, 0.14), (1.6, 0.20), (0.75, 0.24), (-0.6, 0.20), (-1.6, 0.17), (-2.9, 0.22),
          (-2.9, 0.0)]
SCHEMI = {
    # rossa, col bianco che dal pilota si allarga sul cofano
    "ferrari": dict(fondo="#C8081A", accento="#F4F4F2", terzo="#121212", ali="fondo",
                    halo="#121212", casco="#F4F4F2", tuta="#C8081A", forme=[
                        ("~fianco", "accento", [(0.62, 0.655), (0.30, 0.625), (-0.40, 0.655), (-0.95, 0.76),
                                                (-1.45, 0.98), (-0.30, 1.08), (0.10, 0.90)]),
                        ("~sopra", "accento", [(0.78, -0.10), (0.78, 0.10), (0.45, 0.30), (-0.45, 0.29), (-1.00, 0.10),
                                               (-1.48, 0.0)]),
                        ("fianco", "terzo", _SOTTO)]),
    # papaya sopra e davanti, nera sotto e verso la coda
    "mclaren": dict(fondo="#FF7A00", accento="#141414", terzo="#5FD0F5", ali="fondo",
                    halo="#141414", casco="#FF7A00", tuta="#FF7A00", forme=[
                        ("~fianco", "accento", [(1.95, 0.0), (1.55, 0.26), (0.80, 0.40), (0.20, 0.42),
                                                (-0.55, 0.40), (-1.15, 0.58), (-1.70, 0.80), (-2.95, 0.72),
                                                (-2.95, 0.0)]),
                        ("~fianco", "terzo", [(0.70, 0.395), (0.20, 0.415), (-0.52, 0.395), (-0.90, 0.47),
                                              (-0.55, 0.420), (0.15, 0.440)]),
                        ("~sopra", "accento", [(0.72, 0.62), (0.10, 0.60), (-0.70, 0.44), (-1.20, 0.14), (-1.62, 0.0),
                                               (-2.95, 0.0), (-2.95, 0.80), (0.72, 0.80)])]),
    # argento davanti, nera dietro, e in mezzo il turchese che cola sulla pancia
    "mercedes": dict(fondo="#0D0E10", accento="#C3C8CC", terzo="#00D2BE", ali="fondo",
                     halo="#0D0E10", casco="#00D2BE", tuta="#101214", forme=[
                         ("~fianco", "terzo", [(3.0, 0.0), (3.0, 0.40), (0.62, 0.80), (0.20, 0.60),
                                               (-0.30, 0.42), (-0.95, 0.40), (-1.80, 0.62), (-0.95, 0.33),
                                               (-0.10, 0.31), (0.50, 0.36), (0.90, 0.30), (1.30, 0.0)]),
                         ("~fianco", "accento", [(3.0, 0.0), (3.0, 0.40), (0.95, 0.74), (0.72, 0.60),
                                                 (0.98, 0.40), (1.45, 0.0)]),
                         ("sopra", "accento", [(3.0, 0.0), (3.0, 0.8), (1.0, 0.8), (0.88, 0.0)]),
                         ("~sopra", "terzo", [(1.00, 0.0), (1.00, 0.30), (0.55, 0.74), (0.20, 0.60),
                                              (0.55, 0.36), (0.80, 0.0)])]),
    # blu lucido, il muso giallo, il toro rosso sul fianco
    "redbull": dict(fondo="#10235E", accento="#DB0A40", terzo="#FFC20E", ali="fondo", halo="#10235E",
                    casco="#FFC20E", tuta="#10235E", forme=[
                        ("~fianco", "terzo", [(3.0, 0.0), (3.0, 0.5), (2.42, 0.5), (2.20, 0.22), (2.30, 0.0)]),
                        ("sopra", "terzo", [(3.0, 0.0), (3.0, 0.8), (2.30, 0.8), (2.10, 0.0)]),
                        ("~fianco", "accento", [(2.36, 0.33), (1.40, 0.475), (0.62, 0.560), (1.40, 0.525),
                                                (2.36, 0.395)]),
                        ("~fianco", "accento", [(-0.62, 0.64), (-0.88, 0.875), (-1.42, 0.79), (-1.90, 0.60),
                                                (-1.36, 0.66), (-1.05, 0.62)]),
                        ("fianco", "accento", [(-2.2, 0.60), (-2.2, 0.66), (-2.9, 0.70), (-2.9, 0.60)])]),
    # verde metallizzato, col filo giallo che dal muso torna sulle pance
    "astonmartin": dict(fondo="#00594F", accento="#CEDC00", terzo="#07211E", ali="fondo",
                        halo="#07211E", casco="#00594F", tuta="#00594F", forme=[
                            ("fianco", "terzo", _SOTTO),
                            ("~sopra", "accento", [(2.86, 0.0), (2.70, 0.105), (1.90, 0.115), (1.00, 0.185),
                                                   (1.00, 0.165), (1.90, 0.098), (2.66, 0.085),
                                                   (2.78, 0.0)]),
                            ("~sopra", "accento", [(0.60, 0.60), (0.20, 0.700), (-0.55, 0.660),
                                                   (-1.30, 0.44), (-0.55, 0.630), (0.20, 0.672)]),
                            ("~fianco", "accento", [(0.62, 0.225), (-0.50, 0.185), (-1.60, 0.150),
                                                    (-0.50, 0.172), (0.62, 0.205)])]),
    # blu di Francia, con l'halo e la coda rosa
    "alpine": dict(fondo="#0B5CC4", accento="#FF87BC", terzo="#0A1230", ali="accento",
                   halo="#FF87BC", casco="#FF87BC", tuta="#0A1230", forme=[
                       ("~fianco", "terzo", [(1.60, 0.0), (1.10, 0.24), (0.45, 0.33), (-0.50, 0.26),
                                             (-1.70, 0.28), (-2.95, 0.42), (-2.95, 0.0)]),
                       ("fianco", "accento", [(-1.28, 0.34), (-1.62, 1.1), (-2.95, 1.1), (-2.95, 0.42)]),
                       ("fianco", "terzo", [(-1.20, 0.34), (-1.54, 1.1), (-1.60, 1.1), (-1.26, 0.34)]),
                       ("sopra", "accento", [(-1.45, 0.0), (-1.45, 0.8), (-2.95, 0.8), (-2.95, 0.0)]),
                       ("sopra", "accento", [(3.0, 0.0), (3.0, 0.8), (2.70, 0.8), (2.56, 0.0)])]),
    # blu notte, azzurro a meta' pancia e la lama bianca fra i due
    "williams": dict(fondo="#0A2A78", accento="#1F8FEA", terzo="#F5F7FA", ali="fondo",
                     halo="#0A2A78", casco="#F5F7FA", tuta="#0A2A78", forme=[
                         ("~fianco", "accento", [(0.10, 0.70), (-0.42, 0.42), (-0.75, 0.0), (-2.95, 0.0),
                                                 (-2.95, 0.62), (-1.60, 0.60), (-0.70, 0.62)]),
                         ("~fianco", "terzo", [(0.24, 0.70), (-0.28, 0.42), (-0.60, 0.0), (-0.75, 0.0),
                                               (-0.42, 0.42), (0.10, 0.70)]),
                         ("sopra", "accento", [(-0.05, 0.27), (-0.30, 0.8), (-2.95, 0.8), (-2.95, 0.12),
                                               (-1.30, 0.17)]),
                         ("sopra", "terzo", [(0.09, 0.27), (-0.16, 0.8), (-0.30, 0.8), (-0.05, 0.27)]),
                         ("sopra", "accento", [(3.0, 0.0), (3.0, 0.8), (2.72, 0.8), (2.60, 0.0)])]),
    # bianca, col blu che segue il profilo di sotto
    "racingbulls": dict(fondo="#F3F4F6", accento="#1A3FD0", terzo="#E4002B", ali="fondo",
                        halo="#F3F4F6", casco="#1A3FD0", tuta="#F3F4F6", forme=[
                            ("~fianco", "accento", [(3.0, 0.0), (3.0, 0.165), (1.70, 0.235), (0.90, 0.335),
                                                    (0.30, 0.330), (-0.60, 0.250), (-1.50, 0.300),
                                                    (-2.95, 0.520), (-2.95, 0.0)]),
                            ("~fianco", "terzo", [(1.60, 0.255), (0.90, 0.350), (0.30, 0.348),
                                                  (-0.60, 0.268), (-1.40, 0.305), (-0.60, 0.290),
                                                  (0.30, 0.372), (0.90, 0.374)]),
                            ("fianco", "accento", [(-1.70, 0.40), (-1.90, 1.1), (-2.95, 1.1),
                                                   (-2.95, 0.40)])]),
    # bianca e rossa, col rosso profilato di nero
    "haas": dict(fondo="#F2F2F2", accento="#E6002B", terzo="#121212", ali="accento",
                 halo="#121212", casco="#E6002B", tuta="#F2F2F2", forme=[
                     ("~fianco", "terzo", [(0.98, 0.0), (0.66, 0.48), (0.10, 0.52), (-0.80, 0.40),
                                           (-1.55, 0.66), (-2.10, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
                     ("~fianco", "accento", [(0.88, 0.0), (0.58, 0.445), (0.10, 0.480), (-0.80, 0.360),
                                             (-1.65, 0.62), (-2.18, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
                     ("sopra", "terzo", [(3.0, 0.0), (3.0, 0.8), (2.42, 0.8), (2.28, 0.0)]),
                     ("sopra", "accento", [(3.0, 0.0), (3.0, 0.8), (2.46, 0.8), (2.32, 0.0)]),
                     ("fianco", "accento", [(3.0, 0.0), (3.0, 0.5), (2.46, 0.5), (2.46, 0.0)]),
                     ("fianco", "terzo", _SOTTO)]),
    # titanio davanti e rosso lava dietro, tagliati dritti, col nero sotto
    "audi": dict(fondo="#A9AEB2", accento="#F2320C", terzo="#111214", ali="terzo", halo="#111214",
                 casco="#F2320C", tuta="#A9AEB2", forme=[
                     ("fianco", "terzo", [(-0.16, 0.0), (-0.16, 1.1), (-0.90, 1.1), (-0.90, 0.0)]),
                     ("fianco", "accento", [(-0.66, 0.0), (-0.66, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
                     ("sopra", "terzo", [(-0.16, 0.0), (-0.16, 0.8), (-0.90, 0.8), (-0.90, 0.0)]),
                     ("sopra", "accento", [(-0.66, 0.0), (-0.66, 0.8), (-2.95, 0.8), (-2.95, 0.0)]),
                     ("fianco", "terzo", _SOTTO)]),
    # un lato bianco e uno nero, che si passano il testimone in mezzo
    "cadillac": dict(fondo="#F1F1F1", accento="#0C0C0D", terzo="#9A9DA1", ali="accento",
                     halo="#0C0C0D", casco="#F1F1F1", tuta="#0C0C0D", forme=[
                         ("destro", "accento", [(3.0, 0.0), (3.0, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
                         ("meta_destra", "accento", [(3.0, 0.0), (3.0, 0.8), (-2.95, 0.8), (-2.95, 0.0)]),
                         ("~destro", "terzo", [(0.60, 0.30), (-0.50, 0.24), (-1.70, 0.44), (-0.50, 0.265),
                                               (0.60, 0.335)]),
                         ("~sinistro", "terzo", [(0.60, 0.30), (-0.50, 0.24), (-1.70, 0.44), (-0.50, 0.265),
                                                 (0.60, 0.335)]),
                         ("fianco", "accento", _SOTTO)]),
}


# ------------------------------------------------------------ la Formula E
# Le undici squadre del mondiale elettrico, con i loro colori e i marchi che
# portano: il title, i partner, e il costruttore del motore dove non e' gia'
# nel nome. Non hanno un mercato degli sponsor nel gioco: la livrea e' questa.
def _m(scritta, *colori):
    return {"name": scritta, "scritta": scritta, "colori": list(colori)}


SCHEMI_FE = {
    "Porsche": dict(fondo="#F2F2F2", accento="#101010", terzo="#D5001C",
                    zone={"meta": "accento", "fascia": "terzo", "ali": "accento"},
                    sponsor={"title": [_m("TAG HEUER", "#101010", "#FFFFFF")],
                             "primary": [_m("PORSCHE", "#D5001C", "#FFFFFF"),
                                         _m("MOBIL 1", "#E4002B", "#FFFFFF")],
                             "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Jaguar": dict(fondo="#0B0B0B", accento="#FFFFFF", terzo="#1F6FEB",
                   zone={"basso": "accento", "fascia": "terzo", "ali": "fondo"},
                   sponsor={"title": [_m("TCS", "#FFFFFF", "#0B0B0B")],
                            "primary": [_m("JAGUAR", "#FFFFFF", "#0B0B0B"),
                                        _m("CASTROL", "#009343", "#FFFFFF")],
                            "secondary": [_m("DOW", "#E80033", "#FFFFFF"),
                                          _m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Nissan": dict(fondo="#F4F4F4", accento="#C3002F", terzo="#141414",
                   zone={"meta": "terzo", "fascia": "accento", "muso": "accento",
                         "ali": "terzo"},
                   sponsor={"title": [_m("NISSAN", "#C3002F", "#FFFFFF")],
                            "primary": [_m("NISMO", "#141414", "#FFFFFF"),
                                        _m("SHISEIDO", "#C3002F", "#FFFFFF")],
                            "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Stellantis": dict(fondo="#0C1B3A", accento="#FFFFFF", terzo="#6CA8E0",
                       zone={"fascia": "accento", "basso": "terzo", "ali": "fondo"},
                       sponsor={"title": [_m("MASERATI", "#FFFFFF", "#0C1B3A")],
                                "primary": [_m("MSG", "#6CA8E0", "#0C1B3A"),
                                            _m("STELLANTIS", "#FFFFFF", "#0C1B3A")],
                                "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Lola": dict(fondo="#101010", accento="#E10600", terzo="#FFFFFF",
                 zone={"pance": "accento", "cofano": "accento", "muso": "terzo",
                       "ali": "accento"},
                 sponsor={"title": [_m("LOLA", "#FFFFFF", "#101010")],
                          "primary": [_m("YAMAHA", "#FFFFFF", "#4B1E78"),
                                      _m("ABT", "#FFFFFF", "#101010")],
                          "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Citroen": dict(fondo="#F5F5F5", accento="#DA291C", terzo="#1A1A1A",
                    zone={"meta": "accento", "basso": "terzo", "ali": "accento"},
                    sponsor={"title": [_m("CITROEN", "#DA291C", "#FFFFFF")],
                             "primary": [_m("STELLANTIS", "#1A1A1A", "#FFFFFF"),
                                         _m("TOTALENERGIES", "#ED0000", "#FFFFFF")],
                             "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Mahindra": dict(fondo="#141414", accento="#B87333", terzo="#E31837",
                     zone={"fascia": "accento", "cofano": "accento", "ali": "fondo"},
                     sponsor={"title": [_m("MAHINDRA", "#FFFFFF", "#141414")],
                              "primary": [_m("TECH MAHINDRA", "#E31837", "#FFFFFF"),
                                          _m("CLUB MAHINDRA", "#B87333", "#141414")],
                              "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Opel": dict(fondo="#F7D117", accento="#111111", terzo="#FFFFFF",
                 zone={"basso": "accento", "fascia": "accento", "ali": "accento"},
                 sponsor={"title": [_m("OPEL", "#111111", "#F7D117")],
                          "primary": [_m("GSE", "#111111", "#FFFFFF"),
                                      _m("STELLANTIS", "#111111", "#FFFFFF")],
                          "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Envision": dict(fondo="#0A2240", accento="#7AC143", terzo="#00A9E0",
                     zone={"pance": "accento", "fascia": "terzo", "ali": "fondo"},
                     sponsor={"title": [_m("ENVISION", "#7AC143", "#0A2240")],
                              "primary": [_m("AESC", "#FFFFFF", "#0A2240"),
                                          _m("JAGUAR POWERED", "#FFFFFF", "#0A2240")],
                              "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "Andretti": dict(fondo="#FFFFFF", accento="#002D72", terzo="#D22630",
                     zone={"basso": "accento", "fascia": "terzo", "muso": "accento",
                           "ali": "accento"},
                     sponsor={"title": [_m("ANDRETTI", "#002D72", "#FFFFFF")],
                              "primary": [_m("PORSCHE POWERED", "#D22630", "#FFFFFF"),
                                          _m("MAPEI", "#004B93", "#FFFFFF")],
                              "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
    "ERT": dict(fondo="#111111", accento="#00C2C7", terzo="#FF3E8A",
                zone={"meta": "accento", "fascia": "terzo", "ali": "fondo"},
                sponsor={"title": [_m("ERT", "#00C2C7", "#111111")],
                         "primary": [_m("NIO 333", "#FFFFFF", "#111111"),
                                     _m("BIOLIFE", "#FF3E8A", "#FFFFFF")],
                         "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]}),
}


def _tinte(s: dict) -> dict:
    """Lo schema coi colori letti; halo, casco e il resto, se non li dice,
    vengono dalle tre tinte."""
    out = {"fondo": T.hex_rgb(s["fondo"]), "accento": T.hex_rgb(s["accento"]),
           "terzo": T.hex_rgb(s["terzo"]), "zone": s.get("zone", {}), "forme": s.get("forme"),
           "gomma": s.get("gomma", "PIRELLI")}
    out["ali"] = s.get("ali") or out["zone"].get("ali", "fondo")
    for k, v in (("halo", "#131315"), ("casco", s["accento"]), ("tuta", s["fondo"]),
                 ("cerchio", "#3A3B3E")):
        out[k] = T.hex_rgb(s.get(k) or v)
    return out


def schema_fe(squadra: str, colore=None) -> dict | None:
    """Lo schema di una squadra di Formula E; una sconosciuta prende il suo colore."""
    s = SCHEMI_FE.get(squadra)
    if s is None:
        if colore is None:
            return None
        s = dict(fondo="#%02x%02x%02x" % tuple(colore[:3]), accento="#141414",
                 terzo="#FFFFFF", zone={"fascia": "accento", "basso": "accento",
                                        "ali": "accento"},
                 sponsor={"title": [_m(squadra.upper(), "#FFFFFF", "#141414")],
                          "secondary": [_m("HANKOOK", "#F47B20", "#FFFFFF")]})
    return s


def colore_fe(squadra: str):
    """Il colore della squadra sul tabellone e sulla mappa: quello della
    livrea, ma che si veda sul fondo scuro (non il bianco, non il nero)."""
    s = SCHEMI_FE.get(squadra)
    if s is None:
        return None
    for k in ("fondo", "accento", "terzo"):
        c = T.hex_rgb(s[k])
        luce = (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255.0
        if 0.12 <= luce <= 0.80:
            return c
    return T.hex_rgb(s["fondo"])


def livrea_fe(squadra: str, colore) -> tuple:
    """(seconda tinta, schema) di una macchina di Formula E."""
    s = schema_fe(squadra, colore)
    return (_tinte(s)["accento"], 2)


def disegna_fe(squadra: str, colore=None) -> pygame.Surface:
    """La livrea di una squadra di Formula E, con i suoi marchi."""
    s = schema_fe(squadra, colore or (120, 120, 130))
    sp = {"title": [], "primary": [], "secondary": [], "technical": []}
    sp.update({k: list(v) for k, v in s.get("sponsor", {}).items()})
    return _dipingi(_tinte(dict(s, gomma="HANKOOK")), sp)


def _schema(team) -> dict:
    s = SCHEMI.get(team.id)
    if s is None:
        # una squadra nuova: i suoi due colori, e il nero dove va il nero
        s = dict(fondo=team.colour, accento=getattr(team, "accent", "") or "#202020",
                 terzo="#111111", zone={"fascia": "accento", "basso": "terzo", "ali": "fondo"})
    return _tinte(s)


def livrea_di(team) -> tuple:
    """(seconda tinta, schema) per la livrea semplice, quella senza immagine."""
    s = _schema(team)
    return (s["accento"], 2)


# ------------------------------------------------------------------ geometria
# Tutto si dipinge al doppio: qui si passa dai metri ai pixel della tela grande.
def _fianco(x: float, y: float, sinistro: bool) -> tuple:
    """Il punto (x, y) del fianco, in pixel della tela."""
    u = (x - X0) / (X1 - X0)
    py = (1.0 - y / Y1) * FIANCO_H
    if sinistro:
        u, py = 1.0 - u, py + FIANCO_H
    return (u * LARGA * DOPPIO, py * DOPPIO)


def _sopra(x: float, z: float) -> tuple:
    u = (x - X0) / (X1 - X0)
    return (u * LARGA * DOPPIO, (2 * FIANCO_H + (z / Z1 + 1.0) / 2.0 * SOPRA_H) * DOPPIO)


def _curva(punti: list) -> list:
    """Il contorno chiuso che passa morbido per questi punti."""
    n = len(punti)
    return [_cr(punti[i - 1], punti[i], punti[(i + 1) % n], punti[(i + 2) % n], k / 12)
            for i in range(n) for k in range(12)]


def _forma(tela, dove: str, punti: list, colore) -> None:
    """Una pennellata dello schema, dentro ai confini della sua parte."""
    if dove.startswith("~"):
        dove, punti = dove[1:], _curva(punti)
    d = DOPPIO
    if dove in ("sopra", "meta_destra"):
        tela.set_clip((0, 2 * FIANCO_H * d, LARGA * d, SOPRA_H * d))
        for lato in ((1,) if dove == "meta_destra" else (1, -1)):
            pygame.draw.polygon(tela, colore, [_sopra(x, lato * z) for x, z in punti])
    else:
        for sinistro in (False, True):
            if dove == ("destro" if sinistro else "sinistro"):
                continue
            tela.set_clip((0, FIANCO_H * d * sinistro, LARGA * d, FIANCO_H * d))
            pygame.draw.polygon(tela, colore, [_fianco(x, y, sinistro) for x, y in punti])
    tela.set_clip(None)


def _poligono_fianco(tela, punti, colore) -> None:
    _forma(tela, "fianco", punti, colore)


def _poligono_sopra(tela, punti, colore) -> None:
    tela.set_clip((0, 2 * FIANCO_H * DOPPIO, LARGA * DOPPIO, SOPRA_H * DOPPIO))
    pygame.draw.polygon(tela, colore, [_sopra(x, z) for x, z in punti])
    tela.set_clip(None)


# ------------------------------------------------------------------ le scritte
def _contrasto(fondo) -> tuple:
    return (15, 15, 18) if T._luminanza(fondo) > 0.35 else (245, 245, 245)


def _scritta(tela, testo: str, box: pygame.Rect, colore, fondo=None, badge=None) -> None:
    """Una scritta che sta dentro al riquadro, il piu' grande possibile."""
    if not testo:
        return
    # il corpo conta anche lo spazio sopra e sotto alle lettere: qui non serve
    alta = max(8, int(box.h * 1.25))
    f = T.font_tv(alta, True, True)
    if f.size(testo)[0] > box.w * 0.94:         # al corpo giusto: rimpicciolita sarebbe molle
        f = T.font_tv(max(8, int(alta * box.w * 0.94 / f.size(testo)[0])), True, True)
    img = f.render(testo, True, colore)
    img = img.subsurface(img.get_bounding_rect())
    if img.get_width() > box.w * 0.94:
        k = box.w * 0.94 / img.get_width()
        img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)),
                                                 max(1, int(img.get_height() * k))))
    r = img.get_rect(center=box.center)
    if badge is not None:
        pygame.draw.rect(tela, badge, r.inflate(int(r.h * 0.5), int(r.h * 0.25)),
                         border_radius=max(2, r.h // 5))
    tela.blit(img, r)


def _marchio(gs, deal) -> dict | None:
    for s in getattr(gs, "sponsor_pool", []) or []:
        if s["id"] == deal.sponsor:
            return s
    return None


def _sponsor_ordinati(gs, team) -> dict:
    """Gli sponsor della squadra per fascia, dal piu' ricco."""
    out = {"title": [], "primary": [], "secondary": [], "technical": []}
    for d in sorted(getattr(team, "deals", []) or [], key=lambda d: -d.value):
        s = _marchio(gs, d)
        if s is not None:
            out.setdefault(d.tier, []).append(s)
    return out


def _metti(tela, s, box: pygame.Rect, fondo, grande: bool = False) -> None:
    """Il marchio nel riquadro: il title direttamente sulla vernice, gli altri
    nel loro rettangolo con i loro colori, come un adesivo."""
    colori = [T.hex_rgb(c) for c in (s.get("colori") or ["#FFFFFF", "#000000"])]
    testo = s.get("scritta") or s["name"]
    if grande:
        # sulla vernice: il colore del marchio se si legge, se no bianco o nero
        c = colori[0] if T.contrasto(colori[0], fondo) >= 3.2 else _contrasto(fondo)
        _scritta(tela, testo, box, c)
    else:
        _scritta(tela, testo, box.inflate(-box.w // 8, -box.h // 4), colori[1], badge=colori[0])


# ------------------------------------------------------------------ la tela
def disegna(gs, team) -> pygame.Surface:
    """La livrea intera della squadra, con gli sponsor di adesso."""
    return _dipingi(_schema(team), _sponsor_ordinati(gs, team))


def _zone(tela, tinta: dict, zone: dict) -> None:
    """Gli schemi semplici: le tinte nelle zone che valgono per tutti."""
    # --- i fianchi
    if "meta" in zone:
        _poligono_fianco(tela, [(-0.35, 0.0), (X0, 0.0), (X0, Y1), (0.05, Y1)], tinta[zone["meta"]])
    if "basso" in zone:
        _poligono_fianco(tela, [(X0, 0.0), (X1, 0.0), (X1, 0.20), (1.2, 0.20), (0.4, 0.30),
                                (-1.6, 0.30), (X0, 0.24)], tinta[zone["basso"]])
    if "pance" in zone:
        _poligono_fianco(tela, [(0.75, 0.18), (0.75, 0.62), (0.2, 0.62), (-1.9, 0.32),
                                (-1.9, 0.14)], tinta[zone["pance"]])
    if "cofano" in zone:
        _poligono_fianco(tela, [(-0.3, 0.80), (-0.3, Y1), (X0, Y1), (X0, 0.40), (-1.9, 0.48)],
                         tinta[zone["cofano"]])
    if "fascia" in zone:
        _poligono_fianco(tela, [(2.4, 0.30), (2.4, 0.36), (0.6, 0.58), (-1.6, 0.74),
                                (-1.8, 0.66), (0.5, 0.48)], tinta[zone["fascia"]])
    if "muso" in zone:
        _poligono_fianco(tela, [(2.35, 0.0), (X1, 0.0), (X1, 0.5), (2.35, 0.5)], tinta[zone["muso"]])
    if "spina" in zone:
        _poligono_fianco(tela, [(2.9, 0.26), (1.3, 0.58), (0.5, 0.70), (0.5, 0.74), (1.3, 0.62),
                                (2.9, 0.30)], tinta[zone["spina"]])
    # --- da sopra: la spina dorsale, le pance, la meta'
    if "meta" in zone:
        _poligono_sopra(tela, [(-0.35, -1.0), (X0, -1.0), (X0, 1.0), (-0.35, 1.0)], tinta[zone["meta"]])
    if "pance" in zone:
        for lato in (-1, 1):
            _poligono_sopra(tela, [(0.75, lato * 0.3), (0.75, lato * 0.8), (-1.9, lato * 0.25),
                                   (-1.9, lato * 0.14)], tinta[zone["pance"]])
    if "cofano" in zone:
        _poligono_sopra(tela, [(-0.3, -0.2), (-0.3, 0.2), (-2.5, 0.1), (-2.5, -0.1)],
                        tinta[zone["cofano"]])
    if "spina" in zone or "fascia" in zone:
        c = tinta[zone.get("spina", zone.get("fascia"))]
        _poligono_sopra(tela, [(2.95, -0.03), (2.95, 0.03), (-2.4, 0.03), (-2.4, -0.03)], c)
    if "muso" in zone:
        _poligono_sopra(tela, [(2.35, -1.0), (X1, -1.0), (X1, 1.0), (2.35, 1.0)], tinta[zone["muso"]])


def _servizio(tela, sch: dict) -> None:
    """La riga in fondo alla tela: rosso pieno dove la gomma prende il colore
    della mescola, verde dove la scritta e' chiara; le cifre; le tinte."""
    d, y = DOPPIO, SERVIZIO_Y * DOPPIO
    pygame.draw.rect(tela, (0, 0, 0), (0, y, LARGA * d, (ALTA - SERVIZIO_Y) * d))
    larga, alta = 1024 * d, 80 * d

    def scritta(testo, corpo, x, su, colore, largo=1.0):
        img = T.font_tv(int(corpo * d), True, True).render(testo, True, colore)
        img = img.subsurface(img.get_bounding_rect())
        img = pygame.transform.smoothscale(img, (int(img.get_width() * largo), img.get_height()))
        tela.blit(img, img.get_rect(center=(int(x * larga), y + int(su * alta))))
    rosso, verde = (255, 0, 0), (0, 255, 0)
    if sch["gomma"] == "PIRELLI":
        scritta("PIRELLI", 66, 0.25, 0.46, rosso, 1.5)
        scritta("P ZERO", 66, 0.75, 0.46, rosso, 1.5)
        for x in (0.01, 0.49, 0.51, 0.99):          # gli archi fra una scritta e l'altra
            a, b = sorted((x, x + (0.055 if x in (0.01, 0.51) else -0.055)))
            pygame.draw.rect(tela, rosso, (int(a * larga), y + int(0.20 * alta),
                                           int((b - a) * larga), int(0.13 * alta)))
    else:
        scritta(sch["gomma"], 60, 0.25, 0.46, verde, 1.4)
        scritta("iON Race", 56, 0.75, 0.46, verde, 1.3)
        pygame.draw.rect(tela, rosso, (0, y + int(0.05 * alta), larga, int(0.08 * alta)))
    # le tinte di servizio, in quadri da 80
    for k, nome in enumerate(("halo", "casco", "tuta", "cerchio")):
        pygame.draw.rect(tela, sch[nome], (k * 80 * d, y + alta, 80 * d, 80 * d))
    # le cifre, 64 per 160 l'una
    for n in range(10):
        img = T.font_tv(200 * d, True, True).render(str(n), True, (255, 255, 255))
        img = img.subsurface(img.get_bounding_rect())
        img = pygame.transform.smoothscale(img, (min(img.get_width(), 56 * d) if n != 1 else 34 * d,
                                                 140 * d))
        tela.blit(img, img.get_rect(center=((1024 + n * 64 + 32) * d, y + 80 * d)))


def _dipingi(sch: dict, sp: dict) -> pygame.Surface:
    """La tela: i colori dello schema e i marchi `sp` (per fascia)."""
    tinta = {k: sch[k] for k in ("fondo", "accento", "terzo")}
    d = DOPPIO
    tela = pygame.Surface((LARGA * d, ALTA * d), 0, 24)
    tela.fill(tinta["fondo"])
    if sch["forme"]:
        for dove, quale, punti in sch["forme"]:
            _forma(tela, dove, punti, tinta[quale])
    else:
        _zone(tela, tinta, sch["zone"])
    ali = tinta[sch["ali"]]
    pygame.draw.rect(tela, ali, (0, ALI_Y * d, LARGA * d, ALI_H * d))
    # il bordo d'uscita dei flap in una seconda tinta, come usa adesso
    filo = tinta["accento" if sch["ali"] != "accento" else "terzo"]
    pygame.draw.rect(tela, filo, (0, ALI_Y * d, LARGA * d, ALI_H * d // 12))

    # --- gli sponsor, dove stanno sulle macchine vere
    title = sp["title"][:1]
    primari = sp["primary"][:2]
    secondari = sp["secondary"][:3]
    tecnici = sp["technical"][:1]
    principale = (title or primari or secondari or [None])[0]

    def metti(s, box: pygame.Rect, vernice: bool) -> None:
        # il colore che c'e' davvero sotto alla scritta decide se si legge
        _metti(tela, s, box, pygame.transform.average_color(tela, box)[:3], vernice)

    def fianchi(s, x0, x1, y0, y1, vernice=True) -> None:
        for sinistro in (False, True):
            a, b = _fianco(x0, y1, sinistro), _fianco(x1, y0, sinistro)
            metti(s, pygame.Rect(int(min(a[0], b[0])), int(min(a[1], b[1])),
                                 int(abs(b[0] - a[0])), int(abs(b[1] - a[1]))), vernice)

    def dall_alto(s, x0, x1, z0, z1, vernice=False) -> None:
        a, b = _sopra(x0, z0), _sopra(x1, z1)
        metti(s, pygame.Rect(int(a[0]), int(a[1]), int(b[0] - a[0]), int(b[1] - a[1])), vernice)
    if principale:
        fianchi(principale, -1.62, -0.72, 0.575, 0.725)         # il cofano
        fianchi(principale, -2.70, -2.24, 0.70, 0.86)           # le paratie dietro
    altri = primari if principale not in primari else primari[1:]
    lista = altri + secondari
    if lista:
        fianchi(lista[0], -0.38, 0.42, 0.430, 0.545)            # la pancia
    if len(lista) > 1:
        fianchi(lista[1], 0.95, 1.75, 0.355, 0.475)             # il fianco del muso
    if len(lista) > 2:
        fianchi(lista[2], 2.34, 2.62, 0.150, 0.235, False)      # la paratia davanti
    if len(lista) > 3:
        fianchi(lista[3], 0.66, 1.00, 0.555, 0.630, False)
    if tecnici:
        fianchi(tecnici[0], -1.62, -1.12, 0.235, 0.300)
    # da sopra: un partner sul muso e i secondari sulle pance
    if principale:
        dall_alto(principale, 1.10, 1.95, -0.085, 0.085, True)
    for k, s in enumerate((secondari or altri)[:2]):
        lato = -1 if k == 0 else 1
        dall_alto(s, -0.10, 0.45, *sorted((lato * 0.40, lato * 0.58)))
    # i flap: il title dietro, un altro marchio davanti, uno per lato
    y = int((ALI_Y + ALI_H * 0.16) * d)
    if principale:
        metti(principale, pygame.Rect(0, y, LARGA * d // 2, int(ALI_H * 0.74) * d), True)
    if lista:
        for x in (0.525, 0.815):
            metti(lista[-1] if len(lista) > 1 else lista[0],
                  pygame.Rect(int(LARGA * d * x), y, int(LARGA * d * 0.16), int(ALI_H * 0.72) * d), True)
    _servizio(tela, sch)
    misura = (LARGA, ALTA) if qualita.attuale().get("dettaglio") else (LARGA * 3 // 4, ALTA * 3 // 4)
    return pygame.transform.smoothscale(tela, misura)
