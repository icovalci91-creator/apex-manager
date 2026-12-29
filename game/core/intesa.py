"""Quanto si capiscono le persone che devono fare una macchina insieme.

Una monoposto la disegnano in dieci reparti, e i pezzi migliori del mondo non
servono se chi fa il fondo non parla con chi fa le sospensioni. Qui sta quel
rapporto, coppia per coppia: parte da che carattere hanno i due, cresce
lavorando insieme e coi risultati, scende quando uno dei due si sente dare torto
troppe volte, e se ne va con chi se ne va.

Il carattere esce dal nome della persona e non da un dado: e' lo stesso in ogni
partita e nei salvataggi di prima, dove nessuno lo aveva scritto.
"""
from __future__ import annotations

import zlib

CARATTERI = {
    "diplomatico": "Cerca l'accordo, e di solito lo trova",
    "testardo": "Non molla un'idea finche' non gli dimostri che e' sbagliata",
    "creativo": "Ha dieci idee al giorno, due sono buone",
    "metodico": "Si fida dei numeri, non delle impressioni",
    "diretto": "Dice quello che pensa, anche quando non glielo chiedi",
    "riservato": "Parla poco, e quando parla si e' gia' deciso",
}
_ORDINE = tuple(CARATTERI)

# Quanto due caratteri vanno d'accordo da soli, prima di conoscersi. Quello che
# non c'e' e' zero: due che non si somigliano e non si danno fastidio.
_AFFINITA = {
    ("diplomatico", "diplomatico"): 10, ("diplomatico", "testardo"): 4,
    ("diplomatico", "creativo"): 8, ("diplomatico", "metodico"): 6,
    ("diplomatico", "diretto"): 3, ("diplomatico", "riservato"): 4,
    ("testardo", "testardo"): -14, ("creativo", "testardo"): -7,
    ("metodico", "testardo"): -3, ("diretto", "testardo"): -9,
    ("riservato", "testardo"): -2, ("creativo", "creativo"): 3,
    ("creativo", "metodico"): -8, ("creativo", "diretto"): 4,
    ("creativo", "riservato"): -2, ("metodico", "metodico"): 8,
    ("diretto", "metodico"): 1, ("metodico", "riservato"): 6,
    ("diretto", "diretto"): -3, ("diretto", "riservato"): -6,
    ("riservato", "riservato"): 0,
}

NOMI_RUOLO = {
    "team_principal": "Team principal", "technical_director": "Direttore tecnico",
    "chief_designer": "Telaio", "head_of_aero": "Aerodinamica",
    "head_of_powertrain": "Motore", "head_of_strategy": "Strategia",
    "performance_engineer": "Prestazione", "chief_mechanic": "Meccanici",
}

# Chi deve parlare con chi, e quanto pesa se non lo fa.
COPPIE = (
    ("technical_director", "head_of_aero", 1.3),
    ("technical_director", "chief_designer", 1.2),
    ("technical_director", "head_of_powertrain", 0.9),
    ("head_of_aero", "chief_designer", 1.3),
    ("chief_designer", "head_of_powertrain", 0.7),
    ("team_principal", "technical_director", 1.2),
    ("team_principal", "head_of_strategy", 0.5),
    ("performance_engineer", "head_of_aero", 0.8),
    ("performance_engineer", "chief_designer", 0.7),
    ("chief_mechanic", "chief_designer", 0.5),
    ("head_of_powertrain", "chief_mechanic", 0.4),
)

NEUTRA = 58.0            # qui il reparto rende quello che dicono le sue schede
PESO = 0.045             # quanto si guadagna o si perde al massimo
PASSO = 0.045            # quanta strada si fa a ogni gara verso dove si va
NUOVI = 10.0             # chi non ha mai lavorato insieme parte piu' in basso


def _caso(testo: str) -> float:
    """Un numero fra 0 e 1 che dipende solo da quel testo."""
    return (zlib.crc32(testo.encode()) % 10007) / 10007.0


def carattere(persona) -> str:
    return _ORDINE[zlib.crc32(f"carattere|{persona.id}".encode()) % len(_ORDINE)]


def affinita(a, b) -> float:
    return float(_AFFINITA.get(tuple(sorted((carattere(a), carattere(b)))), 0.0))


def chiave(a, b) -> str:
    return "|".join(sorted((a.id, b.id)))


def _dentro(v: float) -> float:
    return max(5.0, min(98.0, v))


def _partenza(a, b) -> float:
    dialogo = 0.18 * ((a.communication + b.communication) / 2.0 - 68.0)
    return _dentro(54.0 + 1.1 * affinita(a, b) + dialogo
                   + 14.0 * (_caso(f"intesa|{chiave(a, b)}") - 0.4))


def fra(team, a, b) -> float:
    """Quanto si capiscono questi due, da 0 a 100."""
    if a is None or b is None or a is b:
        return NEUTRA
    v = (team.intesa or {}).get(chiave(a, b))
    if v is not None:
        return float(v)
    # se la squadra ha gia' una storia e loro due no, uno dei due e' arrivato da poco
    return _dentro(_partenza(a, b) - (NUOVI if team.intesa else 0.0))


def coppie(team) -> list:
    """Le coppie che ci sono in questa squadra: (a, b, quanto si capiscono, peso)."""
    fuori = []
    for ra, rb, peso in COPPIE:
        a, b = team.role(ra), team.role(rb)
        if a is not None and b is not None:
            if "head_of_powertrain" in (ra, rb) and team.works:
                peso *= 1.8          # chi si fa il motore quella porta la apre ogni giorno
            fuori.append((a, b, fra(team, a, b), peso))
    return fuori


def media(team) -> float:
    c = coppie(team)
    peso = sum(p for *_x, p in c)
    return sum(v * p for _a, _b, v, p in c) / peso if peso else NEUTRA


def sposta(team, a, b, quanto: float) -> None:
    if a is None or b is None or a is b:
        return
    v = fra(team, a, b)
    if team.intesa is None:
        team.intesa = {}
    team.intesa[chiave(a, b)] = round(_dentro(v + quanto), 2)


def resa(team) -> float:
    """Di quanto moltiplica il lavoro del reparto: uno e' una squadra normale.

    Dentro ci sono due cose: quanto si capiscono, e se chi li guida ha ancora
    l'autorita' per farlo. Un team principal scavalcato dal proprietario non
    decide piu' niente, e i tecnici se ne accorgono prima di lui.
    """
    q = max(-1.0, min(1.0, (media(team) - NEUTRA) / 25.0))
    capo = max(-1.0, min(0.6, (float(team.autorita) - 70.0) / 50.0))
    # e finche' non si e' capito chi comanda, si aspetta
    return 1.0 + PESO * q + 0.03 * capo - 0.012 * min(4, int(team.consegne or 0))


def parola(v: float) -> str:
    return ("si capiscono al volo" if v >= 78 else "si capiscono" if v >= 66 else
            "lavorano bene" if v >= 56 else "cosi' cosi'" if v >= 44 else
            "fanno fatica" if v >= 32 else "litigano")


def _attesa(gs) -> dict:
    """Dove dovrebbe stare ognuno per la macchina che ha: 1 il migliore."""
    ordine = sorted(gs.teams.values(), key=lambda t: -t.car.rating)
    return {t.id: i for i, t in enumerate(ordine, 1)}


def dopo_gara(gs) -> None:
    """Una gara di lavoro insieme, per tutta la griglia."""
    previsto = _attesa(gs)
    adesso = {t.id: i for i, t in enumerate(gs.constructor_standings(), 1)}
    for team in gs.teams.values():
        capo = team.role("team_principal")
        guida = (0.10 * (capo.management - 72.0) + 0.06 * (capo.communication - 70.0)
                 if capo else -3.0)
        # andare meglio di quello che vale la macchina tiene insieme la gente,
        # andare peggio la mette a cercare di chi e' la colpa
        umore = max(-6.0, min(6.0, 1.6 * (previsto[team.id] - adesso[team.id])))
        voci = coppie(team)
        nuova = {}
        for a, b, v, _p in voci:
            meta = (_partenza(a, b) + 7.0 + guida + umore)
            nuova[chiave(a, b)] = round(_dentro(v + PASSO * (meta - v)), 2)
        # chi se n'e' andato si porta via i suoi rapporti
        team.intesa = nuova
        team.autorita = round(team.autorita + 0.06 * (74.0 - team.autorita), 2)
        integra(team)


# ----------------------------------------------------- motore e telaio insieme
def integrazione_di(team) -> float:
    """Quanto motore e telaio sono stati disegnati insieme, da 0 a 1.

    Farsi tutti e due in casa e' un vantaggio solo se i due reparti si parlano:
    chi compra il motore riceve ingombri decisi da altri e su questo non puo'
    farci niente, chi se lo fa puo' andare piu' in alto ma se lo deve meritare.
    """
    if team.integrazione is not None:
        return float(team.integrazione)
    return round(0.40 + 0.005 * fra(team, team.role("chief_designer"),
                                    team.role("head_of_powertrain")), 3)


def integra(team, spinta: float = 0.0) -> None:
    if not team.works:
        team.integrazione = None
        return
    a, m, t = (team.role(r) for r in ("chief_designer", "head_of_powertrain",
                                      "technical_director"))
    voglia = 0.65 * fra(team, a, m) + 0.35 * fra(team, t, m)
    meta = max(0.15, min(1.0, 0.12 + 1.05 * voglia / 100.0))
    v = integrazione_di(team)
    team.integrazione = round(max(0.0, min(1.0, v + 0.035 * (meta - v) + spinta)), 4)


def inverno(gs) -> None:
    """La macchina nuova rimette in discussione un pezzo del lavoro fatto."""
    for team in gs.teams.values():
        if team.works:
            team.integrazione = round(0.90 * integrazione_di(team), 4)
