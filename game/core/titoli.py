"""I title sponsor: chi mette il suo nome davanti a quello della squadra.

Un title sponsor non compra un adesivo piu' grande, compra il nome. Quando
Oracle firma, la squadra si iscrive al mondiale come Oracle Red Bull Racing;
quando se ne va, quella parola sparisce dall'elenco degli iscritti. Qui il nome
ufficiale segue il contratto, invece di restare scritto nei dati.

E vale anche fuori dalla Formula 1. In Formula E e nell'endurance il programma
ha il suo title, che si tratta a parte: puo' essere lo stesso marchio che sta
sulla monoposto, che la' ci va volentieri ma paga meno perche' la visibilita'
ce l'ha gia', o uno nuovo che in Formula 1 non ci arriverebbe. Chi vende
tecnologia ed energia guarda volentieri all'elettrico; chi fa benzina,
lubrificanti e orologi guarda a Le Mans.
"""
from __future__ import annotations

import zlib

SERIE = {"fe": "Formula E", "wec": "Endurance"}
# Quanto degli sponsor di un programma arriva dagli altri marchi, senza un
# title: il resto e' quello che si va a prendere firmandone uno.
SENZA_TITLE = 0.75
AFFINI = {
    "fe": {"software", "hardware", "internet", "cripto", "fintech", "finanza", "pagamenti",
           "acqua", "sicurezza", "trasporti", "logistica", "intelligenza artificiale", "dati",
           "reti", "elettronica", "telecomunicazioni", "energia", "consulenza"},
    "wec": {"carburanti", "lubrificanti", "orologi", "automotive", "componenti", "liquori",
            "birra", "utensili", "macchinari", "viaggi", "bevande",
            "industria", "aerospazio", "moda", "assicurazioni"},
}
GIA_NOSTRO = 0.85          # chi e' gia' sulla monoposto paga meno


def _sponsor(gs, sid: str) -> dict | None:
    return next((s for s in gs.sponsor_pool if s["id"] == sid), None)


def nome_corto(s: dict, team=None) -> str:
    """La parola che finisce nel nome della squadra."""
    con = s.get("titolo_con")            # Visa con Cash App si iscrivono insieme
    if con and team is not None and any(d.sponsor == con[0] for d in team.deals):
        return con[1]
    return s.get("titolo") or s["name"]


# ------------------------------------------------------------- la Formula 1
def battezza(gs, team, annuncia: bool = True) -> str:
    """Rimette d'accordo il nome ufficiale con chi paga. Ritorna la notizia."""
    if not team.nome_modello:
        return ""
    if team.nome_dato and team.name != team.nome_dato:
        # il nome l'ha cambiato qualcuno a mano: da qui in avanti e' quello
        team.nome_modello = "{t} " + team.name
    d = next((d for d in team.deals if d.tier == "title"), None)
    s = _sponsor(gs, d.sponsor) if d else None
    nuovo = " ".join(team.nome_modello.replace("{t}", nome_corto(s, team) if s else "").split())
    vecchio, team.name, team.nome_dato = team.name, nuovo, nuovo
    if nuovo == vecchio or not annuncia:
        return ""
    return f"Nuovo nome all'iscrizione: {vecchio} diventa {nuovo}."


# ------------------------------------------------------ Formula E, endurance
def ha(team, serie: str) -> bool:
    return bool(team.fe_nome if serie == "fe" else team.wec_nome)


def contratto(team, serie: str) -> dict:
    return (team.fe_title if serie == "fe" else team.wec_title) or {}


def _scrivi(team, serie: str, d: dict | None) -> None:
    if serie == "fe":
        team.fe_title = d or {}
    else:
        team.wec_title = d or {}


def nome(gs, team, serie: str) -> str:
    """Come si chiama la squadra in quella serie, col suo title davanti."""
    base = team.fe_nome if serie == "fe" else team.wec_nome
    s = _sponsor(gs, contratto(team, serie).get("sponsor", ""))
    if not base or s is None:
        return base
    corto = nome_corto(s)
    return base if corto.lower() in base.lower() else f"{corto} {base}"


def valore(team, serie: str) -> float:
    return float(contratto(team, serie).get("valore", 0.0)) if ha(team, serie) else 0.0


def _pieno(gs, team, serie: str) -> float:
    from . import formulae, wec
    return formulae.quota_sponsor(gs, team) if serie == "fe" else wec.quota_sponsor(gs, team)


def affine(serie: str, s: dict) -> bool:
    return s.get("sector") in AFFINI[serie]


def offerta(gs, team, serie: str, s: dict) -> float:
    """Quanto mette l'anno questo marchio per il nome del programma."""
    peso = 0.16 + 0.16 * s.get("prestige", 60) / 100.0 + (0.12 if affine(serie, s) else 0.0)
    v = _pieno(gs, team, serie) * peso
    if any(d.sponsor == s["id"] for d in team.deals):
        v *= GIA_NOSTRO
    return round(max(0.1, min(v, 0.9 * float(s["base"]))), 2)


def disponibile(gs, team, serie: str, s: dict) -> tuple:
    from . import sponsors
    if s["tier"] == "technical":
        return False, f"{s['name']} fornisce materiale, non compra il nome."
    if gs.season < int(s.get("dal", 0) or 0):
        return False, f"{s['name']} per ora non cerca una squadra."
    # un programma costa meno di una monoposto: ci arriva anche chi in Formula 1
    # non si siederebbe al tavolo
    if team.reputation + 10 < s.get("min_reputation", 0):
        return False, f"{s['name']} vuole una squadra con piu' nome."
    if sponsors.contro_la_casa(team, s):
        return False, f"La squadra e' di {team.marchio_casa['name']}: {s['name']} non ci sale."
    altro = sponsors.holder_of(gs, s["id"])
    if altro is not None and altro is not team:
        return False, f"{s['name']} corre gia' con {altro.short}."
    if altro is None and not sponsors.cerca(gs, s):
        return False, f"{s['name']} quest'anno non cerca una squadra."
    for t in gs.teams.values():
        if t is not team and any(contratto(t, k).get("sponsor") == s["id"] for k in SERIE):
            return False, f"{s['name']} da' gia' il nome a un programma di {t.short}."
    return True, ""


def candidati(gs, team, serie: str) -> list:
    """Chi firmerebbe, dal piu' generoso. Chi c'e' gia' non si ripropone."""
    ora = contratto(team, serie).get("sponsor")
    ok = [s for s in gs.sponsor_pool if s["id"] != ora and disponibile(gs, team, serie, s)[0]]
    return sorted(ok, key=lambda s: (-offerta(gs, team, serie, s), s["id"]))


def firma(gs, team, serie: str, s: dict, anni: int = 0) -> tuple:
    if not ha(team, serie):
        return False, f"Non c'e' un programma di {SERIE[serie]} a cui dare il nome."
    if contratto(team, serie):
        return False, "C'e' gia' un title sponsor: prima si chiude quell'accordo."
    ok, why = disponibile(gs, team, serie, s)
    if not ok:
        return False, why
    lo, hi = s.get("years", [2, 4])
    anni = max(lo, min(hi, int(anni or lo)))
    v = offerta(gs, team, serie, s)
    _scrivi(team, serie, {"sponsor": s["id"], "valore": v, "anni": anni, "firma": gs.season})
    return True, (f"{s['name']} da' il nome al programma: {nome(gs, team, serie)}, "
                  f"{v:.1f} M$ l'anno per {anni} stagioni.")


def penale(team, serie: str) -> float:
    d = contratto(team, serie)
    return round(0.25 * float(d.get("valore", 0.0)) * max(1, int(d.get("anni", 1))), 2)


def lascia(gs, team, serie: str) -> tuple:
    d = contratto(team, serie)
    if not d:
        return False, "Non c'e' nessun accordo da chiudere."
    costo = penale(team, serie)
    if team.cash < costo:
        return False, f"Servono {costo:.1f} M$ di penale e non li abbiamo."
    s = _sponsor(gs, d["sponsor"])
    chi = s["name"] if s else d["sponsor"]
    team.add_expense(f"Penale title sponsor {SERIE[serie]} ({chi})", costo, in_cap=False,
                     category="sponsor")
    _scrivi(team, serie, None)
    return True, f"Accordo con {chi} chiuso: penale di {costo:.1f} M$."


def riempi(gs, team) -> list:
    """Chi non se ne occupa di persona si trova il nome firmato dai suoi. Fra le
    offerte vicine non sceglie sempre la stessa: se no tutti uguali."""
    msgs = []
    for serie in SERIE:
        if not ha(team, serie) or contratto(team, serie):
            continue
        c = candidati(gs, team, serie)
        if c:
            peso = lambda s: (offerta(gs, team, serie, s)
                              * (0.85 + 0.3 * (zlib.crc32(f"{team.id}{serie}{s['id']}".encode())
                                               % 1000) / 1000.0))
            msgs.append(firma(gs, team, serie, max(c, key=peso))[1])
    return msgs


def al_via(gs, team) -> str:
    """Un programma appena aperto: il nome lo firmano i responsabili, o lo si
    ricorda a chi se ne occupa di persona."""
    from . import ruoli
    if ruoli.gestita(gs, team):
        return " ".join([""] + riempi(gs, team))
    return " Manca il title sponsor: si sceglie in Finanze e sponsor." if team.is_player else ""


def scorri(gs, team) -> list:
    """Fine stagione: un anno in meno, e chi scade rinnova o saluta."""
    msgs = []
    for serie in SERIE:
        d = contratto(team, serie)
        if not d:
            continue
        s = _sponsor(gs, d["sponsor"])
        if not ha(team, serie) or s is None:
            _scrivi(team, serie, None)
            continue
        d["anni"] = int(d["anni"]) - 1
        if d["anni"] > 0:
            continue
        equo = offerta(gs, team, serie, s)
        if equo >= 0.85 * d["valore"] or gs.rng.random() < s.get("loyalty", 60) / 100.0 * 0.6:
            d.update(valore=equo, anni=gs.rng.randint(*s.get("years", [2, 4])), firma=gs.season)
            msgs.append(f"{SERIE[serie]}: {s['name']} resta sul nome della squadra per "
                        f"{d['anni']} anni a {equo:.1f} M$.")
        else:
            _scrivi(team, serie, None)
            msgs.append(f"{SERIE[serie]}: {s['name']} non rinnova, e il programma resta senza "
                        f"title sponsor.")
    return msgs


def sulla_macchina(gs, team, serie: str, sp: dict) -> dict:
    """I marchi per fascia (vedi `livree`) su quella macchina: il title del
    programma davanti, e quello della monoposto fra i partner."""
    s = _sponsor(gs, contratto(team, serie).get("sponsor", ""))
    if s is None:
        return sp
    altri = {k: [x for x in v if x["id"] != s["id"]] for k, v in sp.items()}
    return dict(altri, title=[s], primary=altri.get("title", []) + altri.get("primary", []))
