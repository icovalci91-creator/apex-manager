"""Accordi commerciali: chi paga la squadra e a quali condizioni.

I ricavi da sponsor sono la base su cui si regge un team: il montepremi arriva
tardi e dipende dai risultati, gli sponsor firmano per anni e danno la
prevedibilita' che permette di programmare. Qui si trattano, si rinnovano e si
perdono.
"""
from __future__ import annotations

import zlib
from dataclasses import asdict, dataclass

from . import titoli

# Quanti accordi si reggono contemporaneamente, per fascia.
SLOTS = {"title": 1, "primary": 2, "secondary": 3, "technical": 3}

# Un marchio commerciale sta su una vettura sola. I fornitori tecnici no: nella
# realta' lo stesso produttore di freni o di compositi lavora con mezza griglia.
EXCLUSIVE_TIERS = ("title", "primary", "secondary")

TIER_LABEL = {"title": "Title sponsor", "primary": "Partner principale",
              "secondary": "Partner secondario", "technical": "Fornitore tecnico"}

# Il valore reale di un accordo dipende da quanto la squadra vale per lo
# sponsor: risultati, reputazione e appeal dei piloti.
POSITION_WEIGHT = 0.45
REPUTATION_WEIGHT = 0.35
DRIVER_WEIGHT = 0.20


@dataclass
class Deal:
    """Un contratto firmato."""
    sponsor: str
    tier: str
    value: float                 # M$ all'anno
    years_left: int
    signed: int                  # stagione della firma
    bonus_win: float = 0.0
    bonus_podium: float = 0.0
    bonus_title: float = 0.0
    earned_bonus: float = 0.0    # bonus maturati nella stagione in corso

    def to_dict(self) -> dict:
        return asdict(self)


def catalogue(gs) -> list:
    return gs.sponsor_pool


def find(gs, sid: str) -> dict | None:
    for s in gs.sponsor_pool:
        if s["id"] == sid:
            return s
    return None


# ------------------------------------------------------------- valutazione
def team_appeal(gs, team) -> float:
    """Quanto vale questa squadra per uno sponsor, da 0 a 1."""
    n = max(1, len(gs.teams))
    pos = gs.position_of(team.id) if any(t.points for t in gs.teams.values()) else team.last_position
    standing = 1.0 - (pos - 1) / max(1, n - 1)
    rep = team.reputation / 100.0
    drivers = [gs.drivers[d] for d in team.drivers if d in gs.drivers]
    star = (sum(d.marketability for d in drivers) / len(drivers) / 100.0) if drivers else 0.5
    return max(0.05, min(1.0, POSITION_WEIGHT * standing
                         + REPUTATION_WEIGHT * rep + DRIVER_WEIGHT * star))


def team_prospect(gs, team) -> float:
    """Quanto promette questa squadra per il futuro, da 0 a 1.

    E' quello che guarda chi compra un progetto invece di una classifica:
    un costruttore alle spalle (una casa che investe non se ne va), i
    risultati che salgono rispetto all'anno prima, la fabbrica su cui si
    costruisce, i ragazzi forti in macchina.
    """
    n = max(1, len(gs.teams))
    casa = {"works": 1.0, "partner": 0.7}.get(getattr(team, "pu_status", ""), 0.3)
    pos = gs.position_of(team.id) if any(t.points for t in gs.teams.values()) else team.last_position
    salita = max(-1.0, min(1.0, (team.last_position - pos) / max(1.0, n / 3.0)))
    strutture = team.facilities or {}
    fabbrica = (sum(strutture.values()) / max(1, len(strutture))) / 100.0 if strutture else 0.6
    drivers = [gs.drivers[d] for d in team.drivers if d in gs.drivers]
    giovani = max((d.potential for d in drivers if d.age <= 25), default=60.0) / 100.0
    valore = 0.35 * casa + 0.25 * (0.5 + 0.5 * salita) + 0.20 * fabbrica + 0.20 * giovani
    return max(0.05, min(1.0, valore))


# Quanti marchi cercano una squadra in un anno qualsiasi. Il mercato e' grande,
# ma non tutti comprano insieme: i budget si decidono una volta l'anno, e chi ha
# appena speso altrove sta fermo. Senza questo giro ogni inverno si sceglierebbe
# dallo stesso elenco, e vincerebbe sempre il solito assegno.
CERCANO = 55

# I settori raccolti in gruppi, per cercare in un elenco cosi' lungo
GRUPPI = {
    "Tecnologia": ("software", "dati", "intelligenza artificiale", "reti", "hardware",
                   "elettronica", "internet", "telecomunicazioni", "sicurezza", "audio",
                   "ottica", "stampa", "simulazione"),
    "Finanza": ("finanza", "assicurazioni", "pagamenti", "fintech", "cripto", "consulenza"),
    "Industria": ("industria", "macchinari", "energia", "aerospazio", "chimica", "materiali",
                  "costruzioni", "utensili", "logistica", "trasporti"),
    "Motori": ("carburanti", "lubrificanti", "componenti", "automotive", "sicurezza in pista"),
    "Cibo e bevande": ("bevande", "birra", "liquori", "caffe", "acqua", "alimentare",
                       "ristorazione"),
    "Moda e orologi": ("moda", "orologi", "occhiali", "abbigliamento"),
    "Viaggi e svago": ("viaggi", "alberghi", "media", "videogiochi", "intrattenimento",
                       "giocattoli"),
    "Negozi e consumo": ("commercio", "consumo", "salute", "istruzione"),
}


def gruppo(sponsor: dict) -> str:
    return next((g for g, settori in GRUPPI.items() if sponsor.get("sector") in settori),
                "Negozi e consumo")


def cerca(gs, sponsor: dict) -> bool:
    """Se questo marchio, quest'anno, cerca una squadra.

    Non e' un dado: dipende dalla partita, dalla stagione e dal marchio, cosi'
    guardare l'elenco due volte non lo cambia e non c'e' niente da salvare. I
    fornitori tecnici ci sono sempre, perche' vendono a mezza griglia.
    """
    if sponsor["tier"] == "technical":
        return True
    return zlib.crc32(f"{gs.seed}|{gs.season}|{sponsor['id']}".encode()) % 100 < CERCANO


# Le fasce di budget: quanto porta un marchio a una squadra che gli va bene
FASCE = ((50.0, "Fascia top"), (20.0, "Fascia alta"), (8.0, "Fascia media"), (0.0, "Fascia base"))


def fascia(sponsor: dict) -> str:
    base = float(sponsor.get("base", 0.0))
    return next(nome for soglia, nome in FASCE if base >= soglia)


def cosa_guarda(sponsor: dict) -> str:
    """In una riga: che cosa conta per questo marchio."""
    p = sponsor.get("prospettiva", 30)
    if p >= 60:
        return "guarda al progetto e al futuro"
    if sponsor.get("min_reputation", 50) >= 82 or sponsor.get("prestige", 60) >= 88:
        return "vuole il blasone e il vertice"
    if sponsor.get("wants_position", 8) <= 5:
        return "vuole i risultati, subito"
    return "guarda un po' a tutto"


def offer_value(gs, team, sponsor: dict) -> float:
    """Quanto e' disposto a mettere sul piatto questo sponsor, oggi."""
    appeal = team_appeal(gs, team)
    # chi compra un progetto guarda anche dove andra' la squadra, non solo
    # dove sta: per lui una casa nuova con la fabbrica giusta vale di piu'
    q = 0.6 * sponsor.get("prospettiva", 30) / 100.0
    appeal = (1.0 - q) * appeal + q * team_prospect(gs, team)
    atteso = sponsor.get("wants_position", 8)
    pos = gs.position_of(team.id) if any(t.points for t in gs.teams.values()) else team.last_position
    scarto = (atteso - pos) / max(1.0, len(gs.teams))       # positivo se facciamo meglio
    # la curva e' ripida di proposito: uno sponsor paga il vertice, non la meta'
    # gruppo, e una squadra di coda non incassa come una di testa
    fattore = (0.10 + 1.15 * appeal) * (1.0 + 0.50 * scarto)
    fattore *= 0.92 + 0.16 * (sponsor.get("prestige", 60) / 100.0)
    return round(max(0.3, sponsor["base"] * max(0.18, min(1.25, fattore))), 2)


def holder_of(gs, sid: str):
    """La squadra che ha gia' quello sponsor, se c'e'."""
    for t in gs.teams.values():
        if any(d.sponsor == sid for d in t.deals):
            return t
    return None


# I fornitori di solito lavorano con mezza griglia, ma chi veste la squadra no:
# le tute e le magliette sono di un marchio solo, e un marchio veste una squadra.
SETTORI_ESCLUSIVI = ("abbigliamento",)


def esclusivo(sponsor: dict) -> bool:
    return sponsor["tier"] in EXCLUSIVE_TIERS or sponsor.get("sector") in SETTORI_ESCLUSIVI


def contro_la_casa(team, sponsor: dict) -> bool:
    """Se il marchio vende le stesse cose di chi possiede la squadra.

    La Red Bull corre per vendere bibite: sulla sua macchina un'altra bibita non
    ci sale, a nessun prezzo. Chi c'e' gia' per accordo vero (Rauch, che le
    riempie le lattine) fa eccezione.
    """
    casa = getattr(team, "marchio_casa", None) or {}
    return (sponsor.get("sector") in casa.get("chiude", ())
            and (sponsor.get("accordo") or {}).get("squadra") != team.id)


def will_talk(gs, team, sponsor: dict) -> tuple:
    """Se lo sponsor accetta di sedersi al tavolo, e perche' no."""
    if gs.season < int(sponsor.get("dal", 0) or 0):
        return False, f"{sponsor['name']} per ora non cerca una squadra."
    altro = holder_of(gs, sponsor["id"]) if esclusivo(sponsor) else None
    if altro is not None and altro is not team:
        return False, (f"{sponsor['name']} e' sotto contratto con {altro.short}: "
                       f"un marchio sta su una vettura sola.")
    if contro_la_casa(team, sponsor):
        return False, (f"La macchina e' di {team.marchio_casa['name']}: un'altra marca di "
                       f"{sponsor['sector']} non ci sale.")
    if not cerca(gs, sponsor) and altro is None \
            and not any(d.sponsor == sponsor["id"] for d in team.deals):
        return False, (f"{sponsor['name']} quest'anno non cerca una squadra: "
                       f"se ne riparla l'anno prossimo.")
    if team.reputation < sponsor.get("min_reputation", 0):
        return False, (f"{sponsor['name']} non tratta con squadre sotto "
                       f"{sponsor['min_reputation']} di reputazione.")
    occupati = [d for d in team.deals if d.tier == sponsor["tier"]]
    if len(occupati) >= SLOTS.get(sponsor["tier"], 2):
        return False, (f"Non hai piu' spazio per un {TIER_LABEL[sponsor['tier']].lower()}: "
                       f"libera un accordo esistente.")
    for d in team.deals:
        altro = find(gs, d.sponsor)
        if (altro and altro["sector"] == sponsor["sector"]
                and esclusivo(sponsor) and esclusivo(altro)):
            return False, (f"Conflitto di settore con {altro['name']}: due marchi di "
                           f"{sponsor['sector']} non convivono sulla stessa vettura.")
    if any(d.sponsor == sponsor["id"] for d in team.deals):
        return False, f"{sponsor['name']} e' gia' con noi."
    return True, ""


def negotiate(gs, team, sponsor: dict, asked: float, years: int) -> tuple:
    """Il giocatore chiede una cifra. Ritorna (esito, messaggio).

    Esito: accepted | counter | rejected.
    """
    ok, why = will_talk(gs, team, sponsor)
    if not ok:
        return "rejected", why
    equo = offer_value(gs, team, sponsor)
    lo, hi = sponsor.get("years", [2, 4])
    if not (lo <= years <= hi):
        return "rejected", (f"{sponsor['name']} firma solo contratti da {lo} a {hi} anni.")

    troppo = asked / max(0.1, equo)
    # piu' anni chiedi, piu' rischio si prende: chiede uno sconto
    troppo *= 1.0 + 0.05 * (years - lo)
    if troppo <= 1.05:
        _sign(gs, team, sponsor, asked, years)
        return "accepted", (f"{sponsor['name']} firma: {asked:.1f} M$ all'anno "
                            f"per {years} stagioni.")
    if troppo <= 1.35:
        return "counter", (f"{sponsor['name']} non ci sta a {asked:.1f}: "
                           f"il suo massimo e' {equo:.1f} M$ all'anno.")
    return "rejected", (f"{sponsor['name']} si alza dal tavolo: {asked:.1f} M$ e' fuori "
                        f"mercato per una squadra come la nostra.")


def _sign(gs, team, sponsor: dict, value: float, years: int) -> None:
    team.deals.append(Deal(
        sponsor=sponsor["id"], tier=sponsor["tier"], value=round(value, 2),
        years_left=years, signed=gs.season,
        bonus_win=sponsor.get("bonus_win", 0.0),
        bonus_podium=sponsor.get("bonus_podium", 0.0),
        bonus_title=sponsor.get("bonus_title", 0.0),
    ))
    _nome(gs, team)


def _nome(gs, team) -> None:
    """Cambia chi paga, e puo' cambiare il nome con cui ci si iscrive."""
    nota = titoli.battezza(gs, team)
    if nota and team.is_player:
        gs.push(nota, "team")


def terminate(gs, team, deal: Deal) -> tuple:
    """Rescindere costa: una penale pari a mezzo anno di contratto."""
    penale = round(deal.value * 0.5 * max(1, deal.years_left) * 0.5, 2)
    if team.cash < penale:
        return False, f"Servono {penale:.1f} M$ di penale e non li abbiamo."
    team.add_expense(f"Penale rescissione {_name(gs, deal)}", penale,
                     in_cap=False, category="sponsor")
    team.deals.remove(deal)
    _nome(gs, team)
    return True, f"Accordo con {_name(gs, deal)} chiuso: penale di {penale:.1f} M$."


def _name(gs, deal: Deal) -> str:
    s = find(gs, deal.sponsor)
    return s["name"] if s else deal.sponsor


# ------------------------------------------------------------------ incassi
def annual_income(team) -> float:
    return round(sum(d.value for d in team.deals), 2)


def race_income(gs, team) -> float:
    """Quota per gara degli accordi in corso."""
    return round(annual_income(team) / max(1, len(gs.tracks)), 3)


def pay_race(gs, team) -> None:
    quota = race_income(gs, team)
    if quota > 0:
        team.add_income("Accordi commerciali", quota, category="sponsor")


def register_result(team, position: int) -> None:
    """Bonus di risultato maturati in gara."""
    if position == 1:
        for d in team.deals:
            d.earned_bonus += d.bonus_win
    elif position <= 3:
        for d in team.deals:
            d.earned_bonus += d.bonus_podium


def pay_bonuses(gs, team, champion: bool) -> float:
    tot = 0.0
    for d in team.deals:
        premio = d.earned_bonus + (d.bonus_title if champion else 0.0)
        d.earned_bonus = 0.0
        tot += premio
    if tot > 0.01:
        team.add_income("Bonus di risultato dagli sponsor", round(tot, 3), category="sponsor")
    return round(tot, 3)


# ------------------------------------------------------------- fine stagione
def _promesso(gs, team, via: dict) -> dict | None:
    """Chi ha gia' annunciato che prende il posto di `via` (campo `promesso`).
    Vale per le squadre del computer: chi gioca il suo title se lo sceglie.
    I contratti si chiudono prima che scatti l'anno: si guarda al prossimo."""
    from . import ruoli
    if not ruoli.gestita(gs, team):
        return None
    return next((s for s in gs.sponsor_pool
                 if s.get("promesso") == team.id and s["tier"] == via["tier"]
                 and int(s.get("dal", 0)) == gs.season + 1 and holder_of(gs, s["id"]) is None), None)


def roll_season(gs, team) -> list:
    """Scala i contratti di un anno e lascia andare chi non rinnova."""
    msgs = []
    for d in list(team.deals):
        d.years_left -= 1
        if d.years_left > 0:
            continue
        s = find(gs, d.sponsor)
        if s is None:
            team.deals.remove(d)
            continue
        nuovo = _promesso(gs, team, s)
        if nuovo is not None:
            # nella realta' il posto e' gia' di un altro: chi scade saluta
            team.deals.remove(d)
            _sign(gs, team, nuovo, offer_value(gs, team, nuovo), nuovo["years"][0])
            continue
        equo = offer_value(gs, team, s)
        fedelta = s.get("loyalty", 60) / 100.0
        # rinnova da solo se il valore regge o se e' uno sponsor affezionato
        if contro_la_casa(team, s):
            team.deals.remove(d)
            if team.is_player:
                msgs.append(f"{s['name']} saluta: la macchina e' di {team.marchio_casa['name']}.")
        elif equo >= d.value * 0.85 or gs.rng.random() < fedelta * 0.6:
            nuovo = round(max(0.3, equo * gs.rng.uniform(0.95, 1.08)), 2)
            anni = gs.rng.randint(*s.get("years", [2, 4]))
            d.value, d.years_left, d.signed = nuovo, anni, gs.season
            if team.is_player:
                msgs.append(f"{s['name']} rinnova per {anni} anni a {nuovo:.1f} M$/anno.")
        else:
            team.deals.remove(d)
            if team.is_player:
                msgs.append(f"{s['name']} non rinnova: i risultati non giustificano piu' "
                            f"i {d.value:.1f} M$ dell'accordo.")
    _nome(gs, team)
    return msgs + titoli.scorri(gs, team)


def ai_fill(gs) -> None:
    """Le squadre gestite dal computer tengono pieni i propri spazi."""
    from . import ruoli
    ordine = [t for t in sorted(gs.teams.values(), key=lambda x: -team_appeal(gs, x))
              if ruoli.gestita(gs, t)]
    for tier in ("title", "primary", "secondary", "technical"):
        for _ in range(SLOTS[tier]):
            _fill_round(gs, ordine, tier)
    for t in ordine:
        msgs = titoli.riempi(gs, t)
        for m in msgs if t.is_player else ():
            gs.push(m, "team")


def slots_for(team) -> dict:
    """Quanti spazi riesce a riempire questa squadra, per fascia."""
    out = {}
    for tier, quanti in SLOTS.items():
        if team.reputation < 60:
            quanti = max(1, quanti - 2)
        elif team.reputation < 75:
            quanti = max(1, quanti - 1)
        out[tier] = quanti
    return out


def _fill_round(gs, teams: list, tier: str) -> None:
    """Un giro di assegnazioni: ogni squadra prende un accordo di quella fascia.

    Si procede a turni e non squadra per squadra, altrimenti la prima della
    lista si porta via tutto il mercato e le ultime restano senza niente.
    """
    for team in teams:
        if len([d for d in team.deals if d.tier == tier]) >= slots_for(team)[tier]:
            continue
        cand = [s for s in gs.sponsor_pool if s["tier"] == tier and will_talk(gs, team, s)[0]]
        if not cand:
            continue
        s = max(cand, key=lambda x: x["base"] * gs.rng.uniform(0.75, 1.25))
        _sign(gs, team, s, offer_value(gs, team, s),
              gs.rng.randint(*s.get("years", [2, 4])))


def bootstrap(gs) -> None:
    """Accordi di partenza: ogni squadra arriva al 2026 con i suoi contratti.

    Prima quelli veri, scritti nei dati (`accordo`): HP sulla Ferrari, Oracle
    sulla Red Bull. Poi, dove resta uno spazio, lo si riempie dal mercato come
    si e' sempre fatto.
    """
    for s in gs.sponsor_pool:
        acc = s.get("accordo")
        team = gs.teams.get(acc["squadra"]) if acc else None
        if team is None or any(d.sponsor == s["id"] for d in team.deals):
            continue
        _sign(gs, team, s, float(acc.get("valore", s["base"])),
              int(acc.get("anni", s.get("years", [2, 4])[0])))
    ordine = sorted(gs.teams.values(), key=lambda t: -team_appeal(gs, t))
    for tier in ("title", "primary", "secondary", "technical"):
        for _ in range(SLOTS[tier]):
            _fill_round(gs, ordine, tier)
    for t in ordine:
        titoli.battezza(gs, t, annuncia=False)
