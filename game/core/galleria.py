"""La vista Galleria, dalla parte dei numeri: chi fa il carico, chi lo paga.

Il carico e la resistenza sono gli stessi che decidono il giro (`Car.downforce` e
`Car.drag`), solo smontati pezzo per pezzo: la somma torna sempre. Quello che si
legge pero' e' quello che dicono galleria e calcolo, e uno strumento modesto
arrotonda e sbaglia un po', sempre dalla stessa parte finche' non lo si migliora.
"""
from __future__ import annotations

import random
import zlib

from .. import config as C
from ..model import concetti as DIS
from . import officina, tecnologie

VELOCITA = 250.0        # km/h a cui si leggono le forze
ARIA = 1.18             # kg/m3
_KG = 0.5 * ARIA * (VELOCITA / 3.6) ** 2 / 9.81

# le stesse quote di Car.downforce e di Car.drag
CARICO = {"floor": .42, "front_wing": .20, "rear_wing": .16, "sidepods": .12, "chassis": .10}
RESISTENZA = {"rear_wing": .45, "sidepods": .30, "cooling": .25}


def scomponi(car) -> dict:
    """{pezzo: {"carico": kg, "resistenza": kg}} per la macchina com'e' adesso.

    La voce "" e' quello che fanno i pezzi insieme: la strada giusta trovata, o
    un'ala davanti che non parla con quella dietro.
    """
    fuori = {k: {"carico": 0.0, "resistenza": 0.0} for k in car.parts}
    fuori[""] = {"carico": 0.0, "resistenza": 0.0}
    t = car.tratti
    for voce, quote, tot, base, passo in (
            ("carico", CARICO, car.downforce * C.CLA_BASE, .698, .700),
            ("resistenza", RESISTENZA, car.drag * C.CDA_BASE, 1.214, -.315)):
        liscio = tot / (1.0 + 0.01 * t[voce])       # senza le scelte di disegno
        pesi = {k: q * (base + passo * car.p(k) / 100.0) for k, q in quote.items()}
        somma = sum(pesi.values())
        for k, p in pesi.items():
            fuori[k][voce] += liscio * p / somma * _KG
        resto = t[voce]
        for k, p in car.parts.items():
            suo = DIS.tratti_di(k, p.disegno)[voce]
            fuori[k][voce] += liscio * 0.01 * suo * _KG
            resto -= suo
        fuori[""][voce] += liscio * 0.01 * resto * _KG
    return fuori


def leggi(gs, team, cambi: dict) -> dict:
    """Prima e dopo, pezzo per pezzo, e quanto vale sulla prossima pista.

    `cambi` e' {pezzo: {"disegno": {...}}}, come per `officina.simula`.
    """
    car = team.car
    vera = officina.strada(gs, team)
    salva = {k: p.disegno for k, p in car.parts.items()}
    try:
        for part in cambi:
            car.strada = dict(car.strada, **officina.strada_stimata(gs, team, part))
        prima = scomponi(car)
        for part, c in cambi.items():
            car.parts[part].disegno = DIS.pulito(part, c["disegno"])
        dopo = scomponi(car)
    finally:
        car.strada = vera
        for k, p in car.parts.items():
            p.disegno = salva[k]
    prec = tecnologie.precisione(team)
    r = random.Random(zlib.crc32(f"galleria|{gs.seed}|{gs.season}|{team.id}".encode()))
    # chi vede male sbaglia le differenze, non il totale: la bilancia pesa, e'
    # capire da dove viene il chilo che e' difficile
    for k in prima:
        storto = 1.0 + (1.0 - prec) * r.uniform(-0.45, 0.45)
        for v in ("carico", "resistenza"):
            dopo[k][v] = prima[k][v] + (dopo[k][v] - prima[k][v]) * storto
    pista = gs.next_track or gs.tracks[-1]
    esito = officina.simula(gs, team, cambi, [pista]) if cambi else None
    return {"prima": prima, "dopo": dopo, "precisione": prec, "pista": pista,
            "secondi": esito["media"] if esito else 0.0,
            "margine": esito["margine"] if esito else 0.0}


def totale(voci: dict, cosa: str) -> float:
    return sum(v[cosa] for v in voci.values())
