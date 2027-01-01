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
    le tinte di halo, casco, tuta e cerchi, e lo scudo in fondo all'ala davanti

Le misure sono quelle della macchina di `monoposto_viva`, in metri.
"""
from __future__ import annotations

import pygame

from . import forme_squadre, loghi, qualita, theme as T
from ..core import titoli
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
PARATIA_X = 1664        # da qui in poi, nella riga di servizio, lo scudo dell'ala davanti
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
_CODA = [(-1.83, 0.36), (-1.83, 1.1), (-2.95, 1.1), (-2.95, 0.36)]     # le paratie dietro
SCHEMI = {
    # rossa, col bianco che dal pilota si allarga sul cofano, e le ali nere
    "ferrari": dict(fondo="#C8081A", accento="#F4F4F2", terzo="#121212", ali="terzo", paratia="terzo",
                    halo="#121212", casco="#F6D21A", tuta="#F4F4F2", cerchio="#17181A", forme=[
                        ("~fianco", "accento", [(0.42, 0.80), (0.28, 0.705), (-0.20, 0.660), (-0.62, 0.655),
                                                (-0.82, 0.74), (-1.12, 1.06), (-0.20, 1.10), (0.12, 0.95)]),
                        ("~sopra", "accento", [(0.72, -0.10), (0.72, 0.10), (0.45, 0.30), (-0.45, 0.27),
                                               (-0.85, 0.10), (-1.12, 0.0)]),
                        ("fianco", "terzo", _CODA),
                        ("fianco", "terzo", [(3.0, 0.0), (2.80, 0.15), (2.20, 0.27), (1.60, 0.36), (0.90, 0.40),
                                             (0.60, 0.20), (-2.9, 0.20), (-2.9, 0.0)])]),
    # papaya sopra, nera nei fianchi, la presa d'aria verde petrolio e la banda
    # nera di traverso al cofano; i cerchi col bordo arcobaleno, qui azzurro
    "mclaren": dict(fondo="#FF7A00", accento="#121316", terzo="#0C5A60", ali="fondo", paratia="fondo",
                    halo="#121316", casco="#D6E021", tuta="#0C5A60", cerchio="#43B6EE", forme=[
                        ("~fianco", "accento", [(2.75, 0.0), (2.70, 0.22), (1.90, 0.40), (1.20, 0.57),
                                                (0.80, 0.665), (0.40, 0.640), (0.00, 0.600), (-0.40, 0.46),
                                                (-0.80, 0.30), (-1.00, 0.0)]),
                        ("fianco", "accento", [(-0.36, 0.62), (-0.60, 1.10), (-1.10, 1.10), (-1.00, 0.88),
                                               (-0.76, 0.62), (-1.12, 0.28), (-0.40, 0.28)]),
                        ("fianco", "terzo", [(0.05, 1.10), (-0.60, 1.10), (-0.50, 0.905), (0.05, 0.925)]),
                        ("~sopra", "accento", [(0.80, 0.40), (0.80, 0.80), (-0.30, 0.80), (-0.10, 0.60),
                                               (0.30, 0.46)]),
                        ("sopra", "accento", [(3.0, 0.0), (3.0, 0.8), (2.80, 0.8), (2.72, 0.0)])]),
    # nera, col muso argento orlato di turchese, e sulla pancia l'onda turchese
    # con dentro l'argento
    "mercedes": dict(fondo="#0D0E10", accento="#B9BEC3", terzo="#00CDBA", ali="fondo", paratia="fondo",
                     halo="#0D0E10", casco="#E8ECEF", tuta="#101214", cerchio="#17181A", forme=[
                         ("fianco", "terzo", [(3.0, 0.17), (2.20, 0.335), (1.60, 0.500), (1.10, 0.590),
                                              (0.80, 0.640), (0.80, 1.0), (3.0, 1.0)]),
                         ("fianco", "accento", [(3.0, 0.215), (2.20, 0.385), (1.60, 0.550), (1.10, 0.630),
                                                (0.90, 0.665), (0.90, 1.0), (3.0, 1.0)]),
                         ("sopra", "accento", [(3.0, 0.0), (3.0, 0.8), (0.95, 0.8), (0.95, 0.0)]),
                         ("~fianco", "terzo", [(0.58, 0.68), (0.20, 0.53), (-0.35, 0.345), (-1.05, 0.300),
                                               (-1.22, 0.390), (-0.75, 0.420), (-0.10, 0.665)]),
                         ("~fianco", "accento", [(0.28, 0.68), (-0.05, 0.53), (-0.42, 0.405), (-0.98, 0.365),
                                                 (-0.62, 0.500), (-0.25, 0.670)]),
                         ("~sopra", "terzo", [(0.62, 0.34), (0.40, 0.74), (-0.20, 0.76), (-0.60, 0.62),
                                              (-0.10, 0.50), (0.25, 0.32)]),
                         ("fianco", "terzo", [(0.00, 1.10), (-0.10, 1.10), (-0.10, 0.86), (0.00, 0.86)])]),
    # blu notte, col giallo sulla punta e sulla presa d'aria e il toro rosso sul
    # cofano, che dietro e' nero
    "redbull": dict(fondo="#0D1B4C", accento="#E8301C", terzo="#FFC20E", ali="fondo", paratia="fondo",
                    halo="#0B0E1E", casco="#FFC20E", tuta="#0D1B4C", cerchio="#17181A", forme=[
                        ("fianco", "#0A0B12", [(-1.05, 1.10), (-1.45, 0.72), (-1.95, 0.60), (-2.95, 0.60),
                                               (-2.95, 1.10)]),
                        ("fianco", "terzo", [(3.0, 0.0), (3.0, 0.5), (2.35, 0.55), (2.28, 0.25), (2.36, 0.0)]),
                        ("sopra", "terzo", [(3.0, 0.0), (3.0, 0.8), (2.34, 0.8), (2.22, 0.0)]),
                        ("~fianco", "accento", [(2.44, 0.33), (2.25, 0.450), (1.98, 0.500), (2.14, 0.400),
                                                (2.20, 0.330)]),
                        ("fianco", "terzo", [(0.05, 1.10), (-0.40, 1.10), (-0.30, 0.76), (0.05, 0.80)]),
                        ("~fianco", "accento", [(-0.30, 0.800), (-0.36, 0.960), (-0.60, 1.020), (-0.90, 0.985),
                                                (-1.30, 0.845), (-1.42, 0.790), (-1.05, 0.840),
                                                (-0.82, 0.775), (-0.62, 0.850)])]),
    # verde metallizzato, scura sotto, col filo giallo in mezzo fra le due
    "astonmartin": dict(fondo="#00655A", accento="#CEDC00", terzo="#0A1615", ali="fondo", paratia="fondo",
                        halo="#00655A", casco="#1C6FC0", tuta="#00655A", cerchio="#AEB6BA", forme=[
                            ("fianco", "accento", [(3.0, 0.0), (2.90, 0.215), (2.20, 0.365), (1.50, 0.500),
                                                   (0.90, 0.485), (0.50, 0.385), (0.50, 0.0)]),
                            ("fianco", "terzo", [(3.0, 0.0), (2.90, 0.195), (2.20, 0.345), (1.50, 0.480),
                                                 (0.90, 0.465), (0.50, 0.365), (-0.40, 0.250),
                                                 (-2.95, 0.200), (-2.95, 0.0)]),
                            ("fianco", "terzo", [(0.05, 1.10), (-0.42, 1.10), (-0.28, 0.900), (0.05, 0.860)]),
                            ("~fianco", "terzo", [(0.22, 0.565), (-0.30, 0.535), (-0.95, 0.440), (-1.05, 0.340),
                                                  (-0.40, 0.370), (0.12, 0.440)])]),
    # blu di Francia sopra e rosa sulle pance, con la fascia rosa che sale sul
    # cofano e il nero dietro
    "alpine": dict(fondo="#1159AA", accento="#F58FC6", terzo="#101218", ali="terzo", paratia="accento",
                   halo="#F58FC6", casco="#59C3EA", tuta="#1159AA", cerchio="#F58FC6", forme=[
                       ("fianco", "terzo", [(3.0, 0.0), (2.90, 0.18), (2.20, 0.30), (1.40, 0.440), (0.80, 0.400),
                                            (0.50, 0.24), (-2.95, 0.24), (-2.95, 0.0)]),
                       ("fianco", "terzo", [(-0.80, 1.10), (-1.70, 0.50), (-2.95, 0.36), (-2.95, 1.10)]),
                       ("fianco", "accento", [(-0.82, 0.660), (-1.12, 0.930), (-1.50, 0.860), (-1.28, 0.560)]),
                       ("~fianco", "accento", [(0.62, 0.720), (0.20, 0.715), (-0.45, 0.640), (-1.05, 0.490),
                                               (-1.30, 0.370), (-1.05, 0.270), (-0.30, 0.255), (0.12, 0.360),
                                               (0.45, 0.600)]),
                       ("sopra", "accento", [(0.66, 0.33), (0.66, 0.8), (-1.35, 0.8), (-1.35, 0.22), (-0.50, 0.33)]),
                       ("sopra", "accento", [(2.55, 0.0), (2.40, 0.075), (0.75, 0.13), (0.75, 0.0)]),
                       ("fianco", "accento", [(-1.83, 0.700), (-1.83, 1.1), (-2.95, 1.1), (-2.95, 0.700)])]),
    # azzurra sopra e nera sotto, con la pancia che sfuma nel bianco e la presa
    # d'aria color rame
    "williams": dict(fondo="#1467C6", accento="#0B0D13", terzo="#F2F5F8", ali="accento", paratia="accento",
                     pancia=(-0.50, 0.30), halo="#0B0D13", casco="#F2F5F8", tuta="#1467C6", cerchio="#F2F5F8", forme=[
                         ("fianco", "accento", [(3.0, 0.0), (2.90, 0.18), (1.90, 0.400), (1.00, 0.560),
                                                (0.60, 0.560), (0.20, 0.400), (-0.30, 0.250), (-2.95, 0.200),
                                                (-2.95, 0.0)]),
                         ("fianco", "terzo", [(-0.52, 0.560), (-1.05, 0.460), (-1.30, 0.340), (-1.20, 0.210),
                                              (-0.75, 0.210)]),
                         ("fianco", "#17307F", [(-1.83, 0.36), (-1.83, 1.1), (-2.95, 1.1), (-2.95, 0.36)]),
                         ("fianco", "#7A4A24", [(0.05, 1.10), (-0.36, 1.10), (-0.36, 0.890), (0.05, 0.865)]),
                         ("sopra", "terzo", [(3.0, 0.0), (3.0, 0.8), (2.80, 0.8), (2.74, 0.0)])]),
    # bianca e blu, col giallo e il toro sulla punta e sulla presa d'aria, e i
    # cerchi chiusi da una scodella bianca
    "racingbulls": dict(fondo="#F3F4F6", accento="#1C1B63", terzo="#FFC20E", ali="accento", paratia="fondo",
                        halo="#14152E", casco="#7FC7E8", tuta="#F3F4F6", cerchio="#F3F4F6",
                        disco="#D9DDE2", forme=[
                            ("fianco", "accento", [(3.0, 0.0), (2.90, 0.17), (1.90, 0.340), (1.10, 0.500),
                                                   (0.80, 0.690), (0.40, 0.665), (0.00, 0.520),
                                                   (-0.50, 0.300), (-0.95, 0.270), (-1.18, 0.440),
                                                   (-0.80, 0.600), (-1.15, 0.760), (-1.35, 1.10),
                                                   (-2.95, 1.10), (-2.95, 0.0)]),
                            ("fianco", "terzo", [(3.0, 0.0), (3.0, 0.5), (2.32, 0.55), (2.26, 0.22), (2.34, 0.0)]),
                            ("sopra", "terzo", [(3.0, 0.0), (3.0, 0.8), (2.32, 0.8), (2.20, 0.0)]),
                            ("fianco", "terzo", [(0.05, 1.10), (-0.70, 1.10), (-0.48, 0.745), (0.05, 0.800)]),
                            ("~fianco", "#E8301C", [(-0.46, 0.790), (-0.52, 0.960), (-0.76, 1.000), (-1.05, 0.930),
                                                    (-1.34, 0.800), (-1.02, 0.820), (-0.86, 0.765),
                                                    (-0.70, 0.840)]),
                            ("~fianco", "#E8301C", [(2.40, 0.33), (2.22, 0.445), (1.96, 0.500), (2.12, 0.400),
                                                    (2.18, 0.330)]),
                            ("sopra", "accento", [(0.80, 0.36), (0.80, 0.8), (0.30, 0.8), (0.30, 0.36)])]),
    # bianca, col rosso sulla presa d'aria, sul muso e nel filo sulla spalla, e
    # il nero sotto
    "haas": dict(fondo="#F2F2F2", accento="#DE1423", terzo="#121212", ali="accento", paratia="fondo",
                 halo="#F2F2F2", casco="#DE1423", tuta="#F2F2F2", cerchio="#17181A", forme=[
                     ("fianco", "accento", [(3.0, 0.0), (2.90, 0.215), (2.20, 0.420), (1.60, 0.590), (0.85, 0.690),
                                            (0.85, 0.625), (1.60, 0.500), (2.20, 0.300), (2.60, 0.0)]),
                     ("fianco", "terzo", [(2.88, 0.0), (2.80, 0.165), (2.20, 0.330), (1.60, 0.510), (0.80, 0.560),
                                          (0.62, 0.400), (0.25, 0.210), (-2.95, 0.200), (-2.95, 0.0)]),
                     ("fianco", "accento", [(0.02, 0.690), (-0.80, 0.655), (-1.32, 0.715), (-1.36, 0.640),
                                            (-0.80, 0.605), (0.02, 0.665)]),
                     ("fianco", "terzo", [(-0.98, 0.600), (-1.36, 0.630), (-1.80, 0.640), (-1.80, 0.200),
                                          (-1.20, 0.200)]),
                     ("fianco", "accento", [(0.05, 1.10), (-0.46, 1.10), (-0.36, 0.890), (0.05, 0.865)]),
                     ("sopra", "accento", [(2.75, 0.07), (2.75, 0.8), (1.30, 0.8), (1.00, 0.07)])]),
    # titanio davanti; dietro, tagliati dritti, il rosso sulla pancia e il nero
    # sul cofano
    "audi": dict(fondo="#74797D", accento="#E02410", terzo="#111214", ali="terzo", paratia="terzo",
                 pancia=(-0.44, 0.36), halo="#74797D", casco="#F4D92A", tuta="#E9ECEE", cerchio="#17181A", forme=[
                     ("fianco", "terzo", [(-0.46, 0.0), (-0.46, 1.1), (-2.95, 1.1), (-2.95, 0.0)]),
                     ("fianco", "accento", [(-0.50, 0.0), (-0.50, 0.690), (-0.85, 0.640), (-1.24, 0.500),
                                            (-1.24, 0.0)]),
                     ("sopra", "terzo", [(-0.46, 0.0), (-0.46, 0.8), (-2.95, 0.8), (-2.95, 0.0)]),
                     ("sopra", "accento", [(-0.50, 0.26), (-0.50, 0.8), (-1.24, 0.8), (-1.24, 0.20)]),
                     ("fianco", "terzo", [(0.80, 0.0), (0.80, 0.18), (-0.46, 0.17), (-0.46, 0.0)])]),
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
                             "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Jaguar": dict(fondo="#0B0B0B", accento="#FFFFFF", terzo="#1F6FEB",
                   zone={"basso": "accento", "fascia": "terzo", "ali": "fondo"},
                   sponsor={"title": [_m("TCS", "#FFFFFF", "#0B0B0B")],
                            "primary": [_m("JAGUAR", "#FFFFFF", "#0B0B0B"),
                                        _m("CASTROL", "#009343", "#FFFFFF")],
                            "secondary": [_m("DOW", "#E80033", "#FFFFFF"),
                                          _m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Nissan": dict(fondo="#F4F4F4", accento="#C3002F", terzo="#141414",
                   zone={"meta": "terzo", "fascia": "accento", "muso": "accento",
                         "ali": "terzo"},
                   sponsor={"title": [_m("NISSAN", "#C3002F", "#FFFFFF")],
                            "primary": [_m("NISMO", "#141414", "#FFFFFF"),
                                        _m("SHISEIDO", "#C3002F", "#FFFFFF")],
                            "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Stellantis": dict(fondo="#0C1B3A", accento="#FFFFFF", terzo="#6CA8E0",
                       zone={"fascia": "accento", "basso": "terzo", "ali": "fondo"},
                       sponsor={"title": [_m("MASERATI", "#FFFFFF", "#0C1B3A")],
                                "primary": [_m("MSG", "#6CA8E0", "#0C1B3A"),
                                            _m("STELLANTIS", "#FFFFFF", "#0C1B3A")],
                                "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Lola": dict(fondo="#101010", accento="#E10600", terzo="#FFFFFF",
                 zone={"pance": "accento", "cofano": "accento", "muso": "terzo",
                       "ali": "accento"},
                 sponsor={"title": [_m("LOLA", "#FFFFFF", "#101010")],
                          "primary": [_m("YAMAHA", "#FFFFFF", "#4B1E78"),
                                      _m("ABT", "#FFFFFF", "#101010")],
                          "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Citroen": dict(fondo="#F5F5F5", accento="#DA291C", terzo="#1A1A1A",
                    zone={"meta": "accento", "basso": "terzo", "ali": "accento"},
                    sponsor={"title": [_m("CITROEN", "#DA291C", "#FFFFFF")],
                             "primary": [_m("STELLANTIS", "#1A1A1A", "#FFFFFF"),
                                         _m("TOTALENERGIES", "#ED0000", "#FFFFFF")],
                             "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Mahindra": dict(fondo="#141414", accento="#B87333", terzo="#E31837",
                     zone={"fascia": "accento", "cofano": "accento", "ali": "fondo"},
                     sponsor={"title": [_m("MAHINDRA", "#FFFFFF", "#141414")],
                              "primary": [_m("TECH MAHINDRA", "#E31837", "#FFFFFF"),
                                          _m("CLUB MAHINDRA", "#B87333", "#141414")],
                              "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Opel": dict(fondo="#F7D117", accento="#111111", terzo="#FFFFFF",
                 zone={"basso": "accento", "fascia": "accento", "ali": "accento"},
                 sponsor={"title": [_m("OPEL", "#111111", "#F7D117")],
                          "primary": [_m("GSE", "#111111", "#FFFFFF"),
                                      _m("STELLANTIS", "#111111", "#FFFFFF")],
                          "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Envision": dict(fondo="#0A2240", accento="#7AC143", terzo="#00A9E0",
                     zone={"pance": "accento", "fascia": "terzo", "ali": "fondo"},
                     sponsor={"title": [_m("ENVISION", "#7AC143", "#0A2240")],
                              "primary": [_m("AESC", "#FFFFFF", "#0A2240"),
                                          _m("JAGUAR POWERED", "#FFFFFF", "#0A2240")],
                              "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "Andretti": dict(fondo="#FFFFFF", accento="#002D72", terzo="#D22630",
                     zone={"basso": "accento", "fascia": "terzo", "muso": "accento",
                           "ali": "accento"},
                     sponsor={"title": [_m("ANDRETTI", "#002D72", "#FFFFFF")],
                              "primary": [_m("PORSCHE POWERED", "#D22630", "#FFFFFF"),
                                          _m("MAPEI", "#004B93", "#FFFFFF")],
                              "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
    "ERT": dict(fondo="#111111", accento="#00C2C7", terzo="#FF3E8A",
                zone={"meta": "accento", "fascia": "terzo", "ali": "fondo"},
                sponsor={"title": [_m("ERT", "#00C2C7", "#111111")],
                         "primary": [_m("NIO 333", "#FFFFFF", "#111111"),
                                     _m("BIOLIFE", "#FF3E8A", "#FFFFFF")],
                         "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]}),
}


def _tinte(s: dict) -> dict:
    """Lo schema coi colori letti; halo, casco e il resto, se non li dice,
    vengono dalle tre tinte."""
    out = {"fondo": T.hex_rgb(s["fondo"]), "accento": T.hex_rgb(s["accento"]),
           "terzo": T.hex_rgb(s["terzo"]), "zone": s.get("zone", {}), "forme": s.get("forme"),
           "gomma": s.get("gomma", "PIRELLI"), "squadra": s.get("squadra", ""),
           # da dove a dove va la scritta sulla pancia: chi ci ha uno stacco di
           # colore la vuole tutta da una parte
           "pancia": s.get("pancia", (-0.98, 0.06))}
    out["paratia"] = s.get("paratia") or s.get("ali") or out["zone"].get("ali", "fondo")
    out["ali"] = s.get("ali") or out["zone"].get("ali", "fondo")
    for k, v in (("halo", "#131315"), ("casco", s["accento"]), ("tuta", s["fondo"]),
                 ("cerchio", "#3A3B3E"), ("disco", "#1A1B1D")):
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
                          "secondary": [_m("BRIDGESTONE", "#F47B20", "#FFFFFF")]})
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
    return _dipingi(_tinte(dict(s, gomma="BRIDGESTONE")), sp)


def _schema(team) -> dict:
    s = SCHEMI.get(team.id)
    if s is None:
        # una squadra nuova: i suoi due colori, e il nero dove va il nero
        s = dict(fondo=team.colour, accento=getattr(team, "accent", "") or "#202020",
                 terzo="#111111", zone={"fascia": "accento", "basso": "terzo", "ali": "fondo"})
    return _tinte(dict(s, squadra=team.id))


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
    if getattr(team, "marchio_casa", None):
        out["casa"] = [team.marchio_casa]
    return out


def _metti(tela, s, box: pygame.Rect, fondo, grande: bool = False,
           sborda: float = 1.75) -> None:
    """Il marchio nel riquadro. Col disegno vero va sulla vernice, a colori o in
    tinta unita; chi non ce l'ha resta una scritta: il title direttamente sulla
    vernice, gli altri nel loro rettangolo, come un adesivo."""
    if loghi.metti(tela, s, box if grande else box.inflate(-box.w // 14, -box.h // 9), sborda):
        return
    colori = [T.hex_rgb(c) for c in (s.get("colori") or ["#FFFFFF", "#000000"])]
    testo = s.get("scritta") or s["name"]
    if grande:
        # sulla vernice: il colore del marchio se si legge, se no bianco o nero
        c = colori[0] if T.contrasto(colori[0], fondo) >= 4.0 else _contrasto(fondo)
        _scritta(tela, testo, box, c)
    else:
        _scritta(tela, testo, box.inflate(-box.w // 8, -box.h // 4), colori[1], badge=colori[0])


# ------------------------------------------------------------------ la tela
def disegna(gs, team, fe: bool = False) -> pygame.Surface:
    """La livrea intera della squadra, con gli sponsor di adesso. Con `fe` e' la
    sua macchina di Formula E: stessi colori, le gomme e i posti sono quelli."""
    s = _schema(team)
    sp = _sponsor_ordinati(gs, team)
    if fe:
        # in Formula E il nome sulla macchina e' quello del suo title sponsor
        sp = titoli.sulla_macchina(gs, team, "fe", sp)
    return _dipingi(dict(s, gomma="BRIDGESTONE") if fe else s, sp)


# La hypercar non ha una livrea su tela: i colori stanno nei vertici, e i marchi
# sono adesivi. Qui si dipinge il foglio da cui si ritagliano, sei strisce una
# sotto l'altra; dove si attaccano lo dice `programmi3d.ADESIVI`.
WEC_LARGA, WEC_ALTA = 1024, 256
WEC_CARBONIO = (24, 25, 28)


def adesivi_wec(gs, team) -> pygame.Surface:
    sp = titoli.sulla_macchina(gs, team, "wec", _sponsor_ordinati(gs, team))
    casa = sp.get("casa")
    marchi = [x for k in ("title", "primary", "secondary", "technical") for x in sp[k]]
    foglio = pygame.Surface((WEC_LARGA, WEC_ALTA * 6), 0, 24)
    fondo = T.hex_rgb(team.colour)
    for k, (chi, sotto) in enumerate(((0, fondo), (1, fondo), (0, WEC_CARBONIO),
                                      (0, fondo), (2, fondo), (3, fondo))):
        r = pygame.Rect(0, k * WEC_ALTA, WEC_LARGA, WEC_ALTA)
        foglio.fill(sotto, r)
        if casa and k in (0, 3):             # la casa madre tiene i posti piu' in vista
            _metti(foglio, casa[0], r.inflate(-90, -50), sotto, True, 1.0)
        elif marchi:
            _metti(foglio, marchi[(0 if casa and k == 1 else chi) % len(marchi)], r.inflate(-90, -50), sotto, True, 1.0)
    return foglio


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
        scritta(sch["gomma"], 60, 0.25, 0.46, verde, 0.9)
        scritta("POTENZA", 60, 0.75, 0.46, verde, 1.3)
        pygame.draw.rect(tela, rosso, (0, y + int(0.05 * alta), larga, int(0.08 * alta)))
    # le tinte di servizio, in quadri da 80
    for k, nome in enumerate(("halo", "casco", "tuta", "cerchio", "disco")):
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
            _forma(tela, dove, punti, T.hex_rgb(quale) if quale[0] == "#" else tinta[quale])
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
    # chi possiede la squadra sta sempre sul cofano e sul muso, e il title gli si
    # affianca: le pance, l'ala e le paratie dietro sono sue
    casa = (sp.get("casa") or [None])[0]
    principale = (title or ([casa] if casa else None) or primari or secondari or [None])[0]

    def metti(s, box: pygame.Rect, vernice: bool, sborda: float = 1.75) -> None:
        # il colore che c'e' davvero sotto alla scritta decide se si legge
        _metti(tela, s, box, pygame.transform.average_color(tela, box)[:3], vernice, sborda)

    def fianchi(s, x0, x1, y0, y1, vernice=True) -> None:
        for sinistro in (False, True):
            a, b = _fianco(x0, y1, sinistro), _fianco(x1, y0, sinistro)
            metti(s, pygame.Rect(int(min(a[0], b[0])), int(min(a[1], b[1])),
                                 int(abs(b[0] - a[0])), int(abs(b[1] - a[1]))), vernice)

    def dall_alto(s, x0, x1, z0, z1, vernice=False) -> None:
        a, b = _sopra(x0, z0), _sopra(x1, z1)
        metti(s, pygame.Rect(int(a[0]), int(a[1]), int(b[0] - a[0]), int(b[1] - a[1])), vernice)
    fe = sch["gomma"] == "BRIDGESTONE"          # la GEN4 ha il fianco pieno, e piu' basso
    if principale:
        fianchi(casa or principale, -1.42, -0.68, 0.745, 0.870)         # il cofano
        # le paratie dietro
        fianchi(principale, *((-2.29, -1.95, 0.49, 0.585) if fe else (-2.36, -1.90, 0.76, 0.90)))
    altri = primari if principale not in primari else primari[1:]
    lista = (title if casa else []) + altri + secondari
    if lista:
        # sulla pancia, all'altezza dove quella squadra ha il fianco: piu' su
        # la scritta finirebbe sul dorso, piu' giu' nello scavo
        a, b = sch["pancia"]
        y = forme_squadre.fianco(sch["squadra"], (a + b) / 2)
        if fe:
            fianchi(lista[0], 0.02, 0.92, 0.330, 0.500)
        else:
            fianchi(lista[0], a, b, y - 0.065, y + 0.065)
    if len(lista) > 1:
        fianchi(lista[1], *((1.30, 1.86, 0.415, 0.510) if fe else (0.80, 1.34, 0.485, 0.590)))             # il fianco del muso
    sigla = principale
    if len(lista) > 2:
        sigla = lista[2]      # la paratia davanti
    if len(lista) > 3:
        fianchi(lista[3], -0.42, -0.06, 0.675, 0.735, False)
    if tecnici:
        fianchi(tecnici[0], -1.12, -0.72, 0.235, 0.295)
    # da sopra: un partner sul muso e i secondari sulle pance
    if principale:
        dall_alto(casa or principale, 1.10, 1.95, -0.085, 0.085, True)
    for k, s in enumerate((secondari or altri)[:2]):
        lato = -1 if k == 0 else 1
        dall_alto(s, -0.10, 0.45, *sorted((lato * 0.40, lato * 0.58)))
    # i flap: il title dietro, un altro marchio davanti, uno per lato
    y = int((ALI_Y + ALI_H * 0.16) * d)
    if principale:
        metti(principale, pygame.Rect(0, y, LARGA * d // 2, int(ALI_H * 0.74) * d), True, 1.0)
    if lista:
        for x in (0.525, 0.815):
            metti(lista[-1] if len(lista) > 1 else lista[0],
                  pygame.Rect(int(LARGA * d * x), y, int(LARGA * d * 0.16), int(ALI_H * 0.72) * d), True, 1.0)
    _servizio(tela, sch)
    # lo scudo dell'ala davanti, nell'angolo libero della riga di servizio
    scudo = pygame.Rect(PARATIA_X * d, SERVIZIO_Y * d, (LARGA - PARATIA_X) * d, (ALTA - SERVIZIO_Y) * d)
    pygame.draw.rect(tela, tinta[sch["paratia"]], scudo)
    if sigla:
        metti(sigla, scudo.inflate(-scudo.w // 4, -scudo.h // 2), True, 1.4)
    misura = (LARGA, ALTA) if qualita.attuale().get("dettaglio") else (LARGA * 3 // 4, ALTA * 3 // 4)
    return pygame.transform.smoothscale(tela, misura)
