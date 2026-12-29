"""Tre squadre sotto lo stesso tetto, e quello che si insegnano negli anni.

La Formula 1, la Formula E e l'endurance non le fa la stessa gente. Ogni
programma ha i suoi responsabili e il suo mestiere, e ogni mestiere cresce solo
dove lo si pratica: in Formula E si corre sull'elettrico tutte le domeniche,
nell'endurance si impara a far durare le cose, in Formula 1 l'aria.

Poi pero' mangiano nella stessa mensa. Fra due squadre c'e' un **ponte**, e per
quel ponte quello che una sa passa piano all'altra. Il ponte non si compra: si
fa in anni di lavoro uno accanto all'altro, e si accorcia mandando qualcuno
dall'altra parte per qualche gara. Chi chiude un programma lo perde.

Quello che arriva serve davvero: l'elettrico della Formula E alza il punto a cui
puo' arrivare la power unit di chi se la costruisce, l'aria della Formula 1 fa
sbagliare meno chi disegna la hypercar, e in tutti e due i sensi il mestiere
sposta il tetto del programma. Le squadre del computer funzionano uguale.
"""
from __future__ import annotations

import random
import zlib

from . import economy

SERIE = ("f1", "fe", "wec")
NOMI = {"f1": "Formula 1", "fe": "Formula E", "wec": "Endurance"}
CAMPI = {
    "elettrico": ("Motori elettrici", "coppia, recupero, temperature"),
    "energia": ("Gestione dell'energia", "software: quando spendere e quando ricaricare"),
    "durata": ("Far durare le cose", "cosa si rompe, e dopo quante ore"),
    "aria": ("Aerodinamica", "fondo, galleria, correlazione"),
}
# quanto si impara a gara, per ogni campionato. In Formula E l'aria e' uguale
# per tutti e non insegna niente
IMPARA = {
    "f1": {"elettrico": .45, "energia": .50, "durata": .35, "aria": 1.10},
    "fe": {"elettrico": 1.50, "energia": 1.60, "durata": .35, "aria": .05},
    "wec": {"elettrico": 1.30, "energia": 1.20, "durata": 4.00, "aria": 1.60},
}
PARTENZA = {"elettrico": 34.0, "energia": 36.0, "durata": 36.0, "aria": 52.0}
RESTA = 0.93            # quello che vale ancora l'anno dopo: gli altri arrivano
PASSA = 0.022           # quota del divario che passa a ogni gara, a ponte pieno
PONTE_ANNO = 0.14
PONTE_SCAMBIO = 0.08
SCAMBIO_GARE = 6
SCAMBIO_COSTO = 0.6     # M$
PESO_MESTIERE = 3.2     # punti di tetto fra chi non sa niente e chi sa tutto
PESO_CAPI = 0.05        # e quanto spostano i responsabili
PESO_PU = 1.2           # punti di tetto alla power unit, coi ponti in piedi da anni

# i responsabili dei programmi: (ruolo, come si chiama li', di che si occupa)
CAPI = {
    "fe": (("technical_director", "Capo del programma", "durata"),
           ("head_of_powertrain", "Propulsore elettrico", "elettrico"),
           ("head_of_strategy", "Software ed energia", "energia")),
    "wec": (("technical_director", "Capo del programma", "elettrico"),
            ("head_of_aero", "Forma della macchina", "aria"),
            ("chief_mechanic", "Durata e assistenza", "durata")),
}
CAPI_F1 = (("technical_director", "Direttore tecnico"), ("head_of_powertrain", "Power unit"),
           ("head_of_aero", "Aerodinamica"))


def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


def ponte_id(a: str, b: str) -> str:
    return "-".join(sorted((a, b), key=SERIE.index))


def aperta(team, serie: str) -> bool:
    return serie == "f1" or bool(team.fe_nome if serie == "fe" else team.wec_nome)


# --------------------------------------------------------------------- lo stato
def stato(gs, team) -> dict:
    """Le squadre di questa casa. Nascono da sole la prima volta che servono, anche
    in una partita cominciata prima che ci fossero."""
    s = team.squadre
    if not s:
        s = team.squadre = {"sa": {}, "ponti": {}, "gente": {}, "scambi": [], "auto": False}
    if "f1" not in s["sa"]:
        su = 10.0 if team.works else 0.0
        s["sa"]["f1"] = {k: v + (su if k in ("elettrico", "energia") else 0.0)
                         for k, v in PARTENZA.items()}
    for serie in ("fe", "wec"):
        if aperta(team, serie) and serie not in s["sa"]:
            # chi il programma l'aveva gia' non riparte da zero
            liv = float(team.fe_livello if serie == "fe" else team.wec_livello)
            gia = max(0.0, min(45.0, (liv - 58.0) * 1.6))
            s["sa"][serie] = {k: round(12.0 + gia * min(1.0, IMPARA[serie][k]), 2) for k in CAMPI}
            s["gente"][serie] = [_persona(gs, team, serie, r, 0) for r, _n, _c in CAPI[serie]]
        elif not aperta(team, serie) and serie in s["sa"]:
            # il programma e' chiuso: la gente va via, e il mestiere con lei
            del s["sa"][serie]
            s["gente"].pop(serie, None)
            s["scambi"] = [x for x in s["scambi"] if serie not in (x["da"], x["a"])]
    return s


def _persona(gs, team, serie: str, ruolo: str, n: int, su: float = 0.0) -> dict:
    """Un responsabile, inventato dal seme: non sposta i dadi della partita."""
    from ..model.people import generate_staff
    from .state import _load
    r = _dado("capo", gs.seed, gs.season, team.id, serie, ruolo, n)
    liv = r.gauss(66.0 + .10 * (float(team.reputation) - 60.0), 5.0) + su
    p = generate_staff(ruolo, max(48.0, min(88.0, liv)), r, _load("staff.json")["name_pool"],
                       gs.season, team.id, uid=f"sq_{serie}_{ruolo[:6]}_{r.randrange(10**6)}")
    from . import market
    return {"id": p.id, "nome": p.name, "ruolo": ruolo, "eta": p.age, "dal": gs.season,
            "vale": round(market.role_score(gs, p, ruolo), 1)}


def gente(gs, team, serie: str) -> list:
    """(nome del posto, chi c'e', quanto vale) per ogni responsabile."""
    s = stato(gs, team)
    if serie == "f1":
        from . import market
        fuori = []
        for r, nome in CAPI_F1:
            p = team.role(r)
            fuori.append((r, nome, p.name if p else "posto vuoto",
                          market.role_score(gs, p, r) if p else 0.0))
        return fuori
    per = {x["ruolo"]: x for x in s["gente"].get(serie, [])}
    return [(r, nome, per[r]["nome"], per[r]["vale"]) for r, nome, _c in CAPI[serie] if r in per]


def sa(gs, team, serie: str, campo: str) -> float:
    return float(stato(gs, team)["sa"].get(serie, {}).get(campo, 0.0))


def ponte(gs, team, a: str, b: str) -> float:
    return float(stato(gs, team)["ponti"].get(ponte_id(a, b), 0.0))


# ------------------------------------------------------------------ si cambia
def candidati(gs, team, serie: str, ruolo: str) -> list:
    """Tre nomi sul mercato, gli stessi finche' non passa l'anno: (persona, M$)."""
    fuori = []
    for n, su in ((1, 9.0), (2, 4.0), (3, 0.0)):
        p = _persona(gs, team, serie, ruolo, n, su)
        fuori.append((p, round(max(.3, (p["vale"] - 58.0) * .14), 2)))
    return sorted(fuori, key=lambda v: -v[0]["vale"])


def assumi(gs, team, serie: str, ruolo: str, n: int) -> tuple:
    s = stato(gs, team)
    p, costo = candidati(gs, team, serie, ruolo)[n]
    lista = s["gente"].get(serie, [])
    i = next((i for i, x in enumerate(lista) if x["ruolo"] == ruolo), None)
    if i is None:
        return False, "Questo programma non e' aperto."
    if lista[i]["id"] == p["id"]:
        return False, f"{p['nome']} lavora gia' qui."
    ok, why = economy.can_afford(team, costo, gs, check_cap=False)
    if not ok:
        return False, why
    vecchio = lista[i]
    team.add_expense(f"{p['nome']}, {NOMI[serie]}", costo, in_cap=False,
                     category="formulae" if serie == "fe" else "wec")
    lista[i] = p
    # chi se ne va si porta via un pezzo di quello che sapeva la squadra
    campo = next(c for r, _n, c in CAPI[serie] if r == ruolo)
    s["sa"][serie][campo] = round(s["sa"][serie][campo] * .92, 2)
    return True, f"{p['nome']} prende il posto di {vecchio['nome']} in {NOMI[serie]}."


def puo_scambiare(gs, team, a: str, b: str) -> tuple:
    if not (aperta(team, a) and aperta(team, b)):
        return False, "Servono tutti e due i programmi aperti."
    if any(ponte_id(x["da"], x["a"]) == ponte_id(a, b) for x in stato(gs, team)["scambi"]):
        return False, "Fra queste due c'e' gia' qualcuno in prestito."
    return economy.can_afford(team, SCAMBIO_COSTO, gs, check_cap=False)


def scambia(gs, team, a: str, b: str) -> tuple:
    """Un gruppo di ingegneri va a lavorare dall'altra parte per qualche gara."""
    ok, why = puo_scambiare(gs, team, a, b)
    if not ok:
        return False, why
    team.add_expense(f"Ingegneri in prestito, {NOMI[a]} e {NOMI[b]}", SCAMBIO_COSTO,
                     in_cap=False, category="wec" if "wec" in (a, b) else "formulae")
    stato(gs, team)["scambi"].append({"da": a, "a": b, "gare": SCAMBIO_GARE})
    return True, (f"Sei ingegneri della {NOMI[a]} lavorano con la squadra {NOMI[b]} "
                  f"per {SCAMBIO_GARE} gare, e altrettanti fanno il contrario.")


# ------------------------------------------------------------ dopo ogni gara
def dopo_gara(gs, team, serie: str) -> str:
    """Quello che questa squadra ha imparato correndo, e quello che le e' arrivato."""
    s = stato(gs, team)
    if serie not in s["sa"]:
        return ""
    capi = [v for _r, _n, _p, v in gente(gs, team, serie) if v]
    bravi = .7 + .5 * (sum(capi) / len(capi) - 50.0) / 40.0 if capi else .6
    mio = s["sa"][serie]
    for k in CAMPI:
        x = mio[k] + IMPARA[serie][k] * bravi * (1.0 - mio[k] / 100.0)
        for altra, suo in s["sa"].items():
            if altra == serie or suo[k] <= mio[k]:
                continue
            p = s["ponti"].get(ponte_id(serie, altra), 0.0)
            if any(ponte_id(v["da"], v["a"]) == ponte_id(serie, altra) for v in s["scambi"]):
                p = min(1.0, p + .35)
            # un campionato con poche gare prende di piu' a ogni passo
            passa = (suo[k] - mio[k]) * PASSA * p * {"f1": 1.0, "fe": 1.3, "wec": 2.6}[serie]
            x += passa
            if serie == "f1" and k in ("elettrico", "energia"):
                s["arrivato"] = round(s.get("arrivato", 0.0) + passa / 2.0, 3)
        mio[k] = round(min(99.0, x), 3)
    if serie != "f1":
        return ""
    # i prestiti si contano sulle gare di Formula 1, che ci sono sempre
    from . import ruoli
    fuori, restano = "", []
    for v in s["scambi"]:
        v["gare"] -= 1
        if v["gare"] > 0:
            restano.append(v)
            continue
        pid = ponte_id(v["da"], v["a"])
        s["ponti"][pid] = round(min(1.0, s["ponti"].get(pid, 0.0) + PONTE_SCAMBIO), 3)
        fuori = (f"Gli ingegneri in prestito fra {NOMI[v['da']]} e {NOMI[v['a']]} sono "
                 "tornati, e adesso le due squadre si parlano di piu'.")
    s["scambi"] = restano
    if (ruoli.gestita(gs, team) or s["auto"]) and not s["scambi"]:
        r = _dado("scambio", gs.seed, gs.season, gs.round, team.id)
        coppie = [(a, b) for a, b in (("fe", "f1"), ("wec", "f1"), ("fe", "wec"))
                  if aperta(team, a) and aperta(team, b) and ponte(gs, team, a, b) < .9]
        if coppie and r.random() < .18 and economy.war_chest(gs, team) > 15.0:
            scambia(gs, team, *r.choice(coppie))
    return fuori if team.is_player else ""


def anno_nuovo(gs) -> None:
    """Un anno insieme allarga i ponti, un anno senza li consuma."""
    for team in gs.teams.values():
        s = stato(gs, team)
        for a, b in (("f1", "fe"), ("f1", "wec"), ("fe", "wec")):
            pid = ponte_id(a, b)
            v = s["ponti"].get(pid, 0.0)
            v = min(1.0, v + PONTE_ANNO) if aperta(team, a) and aperta(team, b) else v * .6
            s["ponti"][pid] = round(v, 3)
        s["arrivato"] = round(s.get("arrivato", 0.0) * RESTA, 3)
        for mio in s["sa"].values():
            for k in mio:
                mio[k] = round(mio[k] * RESTA, 3)
        for lista in s["gente"].values():
            for x in lista:
                x["eta"] += 1
                # fino a cinquant'anni si cresce, poi si tiene
                x["vale"] = round(min(92.0, x["vale"] + (.4 if x["eta"] < 50 else -.2)), 1)


# ------------------------------------------------------ quello che gli altri leggono
SERVE = {"fe": ("elettrico", "energia"), "wec": ("durata", "aria", "elettrico")}


def spinta(gs, team, serie: str) -> float:
    """Punti sul tetto del programma: il mestiere della squadra e chi la guida."""
    if not aperta(team, serie):
        return 0.0
    from . import omologa
    campi = SERVE[serie]
    if serie == "wec" and (team.wec_classe != "hypercar" or omologa.wec(gs, team)["tipo"] == "lmdh"):
        campi = campi[:2]           # l'ibrido di una LMDh e' uguale per tutti
    media = sum(sa(gs, team, serie, k) for k in campi) / len(campi)
    capi = [v for _r, _n, _p, v in gente(gs, team, serie)]
    su = PESO_CAPI * (sum(capi) / len(capi) - 68.0) if capi else 0.0
    return round(PESO_MESTIERE * (media - 38.0) / 62.0 + max(-1.2, min(1.2, su)), 3)


def passaggio(gs, team, da: str, campo: str) -> float:
    """Quanto della stagione di un programma arriva alla monoposto, attorno a 1:
    il primo anno poco, dopo cinque o sei anni insieme parecchio."""
    return round(.68 + .36 * ponte(gs, team, "f1", da) + .34 * sa(gs, team, da, campo) / 100.0, 3)


def arrivato(gs, team) -> float:
    """Il mestiere elettrico della Formula 1 che non e' nato li': e' arrivato dagli
    altri programmi. Chi corre solo in Formula 1 sta a zero."""
    return float(stato(gs, team).get("arrivato", 0.0))


def spinta_pu(gs, team) -> float:
    """Di quanto alza il tetto della power unit fatta in casa."""
    return round(PESO_PU * min(1.0, arrivato(gs, team) / 14.0), 3) if team.works else 0.0


def ritmo_pu(gs, team) -> float:
    """E quanto fa correre di piu' il banco: certe prove le ha gia' fatte qualcun altro."""
    return 1.0 + .15 * min(1.0, arrivato(gs, team) / 14.0) if team.works else 1.0
