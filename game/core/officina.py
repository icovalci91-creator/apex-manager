"""L'officina: come nasce un pezzo, e cosa ne sappiamo prima di vederlo in pista.

`development.py` tiene il conto dei pacchetti: quanto costano, quanto rendono,
come possono finire. Qui sta quello che ci succede dentro. Un pacchetto ha un
disegno (vedi `model/concetti.py`), attraversa sei tappe, e in ognuna si puo'
fare qualcosa: un'altra prova in galleria, correre, rifinire. Chi non vuole
farlo lo lascia al reparto, e quanto viene bene dipende da chi ci lavora - la
stessa testa, con le stesse regole, che usano le squadre del computer.

Attorno ci stanno altre due cose. I dati: ogni giro in pista ne porta, ma non
servono finche' qualcuno non li guarda, e chi ha pochi analisti ne accumula
piu' di quanti ne legga. E il simulatore: rifa' il giro con lo stesso modello
che decide le gare, su tutte le piste, e poi sbaglia un po' - perche' un
simulatore non dice la verita', la stima.
"""
from __future__ import annotations

import random
import zlib

from .. import config as C
from ..model import concetti as DIS

TAPPE = ("Idea", "CFD", "Galleria", "Disegno", "Officina", "Pista")


# ------------------------------------------------------------------- tappe
def tappa(pr) -> int:
    """A che punto del viaggio e' il pacchetto: indice in TAPPE, mai la pista."""
    n = max(1, int(getattr(pr, "gare_totali", 0) or 0) or pr.races_left)
    fatte = max(0, n - pr.races_left)
    return min(4, int(5.0 * fatte / n))


# Quello che si puo' fare a un pacchetto aperto. I prezzi sono in quote del suo
# costo: provare un fondo intero costa piu' che provare un cambio.
INTERVENTI = {
    "prova": {
        "label": "Un'altra prova", "costo": 0.07, "volte": 2, "fino_a": 2,
        "desc": "Altri calcoli e altri giri di galleria: ci si fida di piu' di "
                "quello che si sta facendo."},
    "anticipa": {
        "label": "Anticipa di una gara", "costo": 0.12, "volte": 1, "fino_a": 4,
        "desc": "Straordinari e qualche controllo saltato. Arriva prima, ma il "
                "reparto se la sente meno."},
    "rifinisci": {
        "label": "Rifinisci una gara in piu'", "costo": 0.10, "volte": 1, "fino_a": 4,
        "desc": "Una gara in piu' sul pezzo: promette di piu' e sbaglia di meno, "
                "ma arriva dopo."},
}
PROVA_FIDUCIA = 0.045
ANTICIPA_FIDUCIA = -0.07
RIFINISCI_FIDUCIA = 0.03
RIFINISCI_RESA = 1.07


def costo_intervento(pr, quale: str) -> float:
    return round(pr.budget * INTERVENTI[quale]["costo"], 2)


def puo_intervenire(gs, team, pr, quale: str) -> tuple:
    from . import economy
    meta = INTERVENTI[quale]
    if (pr.interventi or []).count(quale) >= meta["volte"]:
        return False, "Gia' fatto su questo pacchetto."
    if tappa(pr) > meta["fino_a"]:
        return False, "Troppo tardi: il pezzo e' gia' in costruzione."
    if quale == "anticipa" and pr.races_left < 2:
        return False, "Arriva gia' alla prossima gara."
    if quale == "rifinisci" and gs.round + pr.races_left + 1 > len(gs.tracks):
        return False, "Non arriverebbe piu' in tempo per questa stagione."
    return economy.can_afford(team, costo_intervento(pr, quale), gs)


def intervieni(gs, team, pr, quale: str) -> tuple:
    """Mette mano a un pacchetto aperto. Ritorna (fatto, cosa dire)."""
    ok, why = puo_intervenire(gs, team, pr, quale)
    if not ok:
        return False, why
    prezzo = costo_intervento(pr, quale)
    team.add_expense(f"{INTERVENTI[quale]['label']}: {pr.label}", prezzo,
                     in_cap=True, category="sviluppo")
    pr.interventi = list(pr.interventi or []) + [quale]
    prima = pr.confidence
    if quale == "prova":
        # le prime prove dicono tanto, quelle dopo confermano
        pr.confidence += PROVA_FIDUCIA * (1.25 - 0.5 * pr.confidence)
        impara(team, pr.part, 0.06)
    elif quale == "anticipa":
        pr.confidence += ANTICIPA_FIDUCIA
        pr.races_left -= 1
    else:
        pr.confidence += RIFINISCI_FIDUCIA
        pr.expected = round(pr.expected * RIFINISCI_RESA, 2)
        pr.races_left += 1
        pr.gare_totali += 1
    pr.confidence = max(0.03, min(0.97, pr.confidence))
    return True, (f"{pr.label}: {INTERVENTI[quale]['label'].lower()} per {prezzo:.2f} M$. "
                  f"La fiducia passa da {prima * 100:.0f}% a {pr.confidence * 100:.0f}%.")


def interventi_del_reparto(gs, team) -> list:
    """Cosa fa il reparto da solo sui pacchetti aperti, una volta a gara.

    Un reparto lucido fa un'altra prova quando si fida poco e i soldi ci sono;
    uno che non lo e' ci pensa meno spesso. Nessuno corre per abitudine: si
    anticipa solo se il pacchetto e' gia' solido e la stagione sta finendo.
    """
    from . import development, economy
    fatte = []
    q = development.lucidita(team)
    for pr in team.dev_projects:
        if gs.rng.random() > 0.55 * q:
            continue
        resta = economy.room_left(gs, team)
        gare = max(1, len(gs.tracks) - gs.round)
        largo = costo_intervento(pr, "prova") < 0.35 * resta / gare
        quale = ""
        if pr.confidence < 0.58 and largo:
            quale = "prova"
        elif pr.confidence > 0.72 and gare <= 6 and pr.races_left > 1:
            quale = "anticipa"
        if quale:
            ok, msg = intervieni(gs, team, pr, quale)
            if ok:
                fatte.append(msg)
    return fatte


# -------------------------------------------------------------------- dati
# Le unita' sono weekend: un fine settimana normale porta un'unita' di dati, e
# un reparto di simulazione alla misura di riferimento ne legge una a gara.
DATI_TETTO = 3.0           # oltre, i piu' vecchi non servono piu' a nessuno
DATI_PASSO = 0.42          # quanto si impara di un pezzo leggendone un'unita'
DATI_ANNO = 0.45           # quello che vale ancora sulla macchina dell'anno dopo
DATI_CICLO = 0.20          # e dopo un cambio di regolamento
DATI_SPECIFICA = 0.75      # un pezzo nuovo rimette in discussione il suo archivio
DATI_FIDUCIA = 0.12        # quanto pesano sulla fiducia di un pacchetto
DATI_NEUTRO = 0.35         # sapere cosi' non aiuta e non toglie niente
QUOTA_PRIORITA = 0.40      # quanto degli analisti va sul pezzo indicato


def dati(team, part: str) -> float:
    """Quanto sappiamo di come lavora davvero questo pezzo, da 0 a 1."""
    return float((team.dati or {}).get(part, 0.0))


def impara(team, part: str, quanto: float) -> None:
    if team.dati is None:
        team.dati = {}
    v = dati(team, part)
    team.dati[part] = round(v + max(0.0, quanto) * (1.0 - v), 4)


def bonus_dati(team, part: str) -> float:
    return DATI_FIDUCIA * (dati(team, part) - DATI_NEUTRO)


def capacita_analisi(team) -> float:
    """Quante unita' di dati il reparto riesce a leggere in una gara."""
    from . import departments
    gente = departments.headcount(team, "simulazione") / 45.0
    calcolo = team._fac("cfd") / 100.0
    return round((0.25 + 0.55 * min(1.8, gente) + 0.35 * calcolo)
                 * (1.0 + team._tec("analisi")), 2)


def raccogli(team, unita: float) -> None:
    """Dati grezzi che arrivano dalla pista e aspettano qualcuno che li guardi."""
    team.dati_grezzi = round(min(DATI_TETTO, float(team.dati_grezzi or 0.0)
                                 + max(0.0, unita)), 3)


def priorita(gs, team) -> str:
    """Su quale pezzo guardano per primi: quello scelto, o quello in cantiere."""
    if team.dati_priorita in team.car.parts:
        return team.dati_priorita
    if team.dev_projects:
        return max(team.dev_projects, key=lambda p: p.budget).part
    return min(team.car.parts, key=lambda k: dati(team, k))


def analizza(gs, team) -> float:
    """Una gara di lavoro degli analisti. Ritorna quante unita' hanno letto."""
    letti = min(float(team.dati_grezzi or 0.0), capacita_analisi(team))
    if letti <= 0:
        return 0.0
    team.dati_grezzi = round(team.dati_grezzi - letti, 3)
    primo = priorita(gs, team)
    altri = [k for k in team.car.parts if k != primo]
    impara(team, primo, letti * DATI_PASSO * QUOTA_PRIORITA)
    for k in altri:
        impara(team, k, letti * DATI_PASSO * (1.0 - QUOTA_PRIORITA) / max(1, len(altri)) * 2.0)
    return letti


def dopo_gara(gs) -> list:
    """Il lunedi' di tutti: i dati del weekend, e chi li legge."""
    fuori = []
    for team in gs.teams.values():
        strada(gs, team)
        piloti = gs.lineup_of(team.id)
        fb = sum(d.feedback for d in piloti) / len(piloti) if piloti else 60.0
        raccogli(team, (0.65 + 0.45 * fb / 100.0) * (1.0 + team._tec("raccolta")))
        analizza(gs, team)
        if not team.is_player or team.auto_dev or team.officina_auto:
            fatte = interventi_del_reparto(gs, team)
            if team.is_player:
                fuori += fatte
    return fuori


def invecchia(gs, quota: float) -> None:
    for team in gs.teams.values():
        team.dati = {k: round(v * quota, 4) for k, v in (team.dati or {}).items()}
        team.dati_grezzi = round(float(team.dati_grezzi or 0.0) * quota, 3)


# --------------------------------------------------------------- la strada
def strada(gs, team) -> dict:
    """Dove questa macchina vuole ogni scelta. Si decide una volta per ciclo.

    Esce dal seme della partita e non dal generatore: una carriera cominciata
    prima che ci fosse trova la sua senza spostare nessun altro dado.
    """
    if not team.car.strada:
        r = random.Random(zlib.crc32(
            f"strada|{gs.seed}|{gs.regulations.get('cycle_from', 0)}|{team.id}".encode()))
        team.car.strada = {f"{p}.{k}": round(max(-1.0, min(1.0, r.gauss(0.0, 0.55))), 2)
                           for p, scelte in DIS.SCELTE.items() for k in scelte}
    return team.car.strada


def incertezza(team, part: str) -> float:
    """Quanto e' sfocata l'idea che il reparto ha della strada, da 0.1 a 1."""
    from . import development
    return max(0.10, (1.0 - 0.85 * dati(team, part)) * (1.25 - 0.45 * development.lucidita(team)))


def strada_stimata(gs, team, part: str) -> dict:
    """Dove il reparto pensa che sia, con i dati che ha letto finora.

    L'errore e' sempre dalla stessa parte finche' non lo si corregge leggendo:
    un'idea sbagliata resta quella, non cambia ogni volta che la si guarda.
    """
    vera, largo = strada(gs, team), incertezza(team, part)
    r = random.Random(zlib.crc32(
        f"stima|{gs.seed}|{gs.regulations.get('cycle_from', 0)}|{team.id}|{part}".encode()))
    fuori = {}
    for k in DIS.SCELTE.get(part, {}):
        sbaglio = r.gauss(0.0, 0.75)
        # chi sa poco non inventa: resta vicino alla strada di mezzo
        v = (vera[f"{part}.{k}"] + sbaglio * largo) * (1.0 - 0.55 * largo)
        fuori[f"{part}.{k}"] = round(max(-1.0, min(1.0, v)), 2)
    return fuori


# --------------------------------------------------------- quanto vale, a occhio
# Per scegliere un disegno non si rifa' il giro per ogni combinazione: si
# misura una volta sola quanto vale un punto di carico, di resistenza, di peso
# su ogni pista, e poi si fanno le somme. Il ricordo e' per circuito.
_SENSI: dict = {}


def sensibilita(gs, track) -> dict:
    """Secondi al giro per un punto di ogni tratto, su questa pista (piu' = lento)."""
    from ..sim import pace
    chiave = (track.id, round(track.ref_time, 3), gs.season,
              round(float(gs.regulations.get("grip_multiplier", 1.0)), 3))
    if chiave in _SENSI:
        return _SENSI[chiave]
    # sulla vettura di riferimento, non su quella di qualcuno: il numero deve
    # essere lo stesso prima e dopo aver ricaricato la partita
    car = gs._ref_car()
    cond = pace.nominal(track)
    grip = pace.surface_grip(cond)
    car.fuel_kg = 0.0
    car.setup = car.optimal_setup(track, cond=cond)
    car.evaluate_setup(track, None, cond)

    def giro(**t) -> float:
        car.prova_tratti = t
        return track.lap_model(car, wet=cond.wet, grip=grip, rho=cond.rho,
                               bias=car.domain_bias)[0]

    base = giro()
    fuori = {k: (giro(**{k: 2.0}) - base) / 2.0
             for k in ("carico", "resistenza", "peso") + DIS.DOMINI}
    if len(_SENSI) > 200:
        _SENSI.clear()
    _SENSI[chiave] = fuori
    return fuori


def _piste_che_restano(gs, quante: int = 6) -> list:
    restano = gs.tracks[gs.round:] or gs.tracks
    passo = max(1, len(restano) // quante)
    return restano[::passo][:quante]


# Consumarsi prima non si vede sul cronometro del sabato, ma si paga: sono pezzi
# da rifare e ritiri. Messo in secondi perche' chi disegna deve confrontarlo.
PREZZO_DELICATO = 0.040


def valore_disegno(gs, team, part: str, disegno: dict, piste=None) -> float:
    """Secondi al giro che il disegno, da solo, fa guadagnare (piu' = meglio)."""
    piste = piste or _piste_che_restano(gs)
    tutti = {k: p.disegno for k, p in team.car.parts.items()}
    creduta = strada_stimata(gs, team, part)
    prima = DIS.somma(tutti, creduta)
    tutti[part] = disegno
    dopo = DIS.somma(tutti, creduta)
    delta = {k: dopo.get(k, 0.0) - prima.get(k, 0.0) for k in set(dopo) | set(prima)}
    tot = 0.0
    for t in piste:
        s = sensibilita(gs, t)
        tot -= sum(v * s.get(k, 0.0) for k, v in delta.items())
    fragile = (DIS.tratti_di(part, disegno)["delicato"]
               - DIS.tratti_di(part, team.car.parts[part].disegno)["delicato"])
    return tot / max(1, len(piste)) - PREZZO_DELICATO * fragile


def _resa_media(conf: float, size: str) -> float:
    """Quanto porta in media un pacchetto con questa fiducia, sul promesso."""
    from . import development
    odds = development.outcome_odds(conf, size)
    return sum(odds[b] * sum(development.BANDS[b]) / 2.0 for b in odds)


def attese(gs, team, part: str, size: str, disegno: dict | None = None) -> dict:
    """Cosa promette un pacchetto con questo disegno, e quanto ci si crede."""
    from . import development
    con = DIS.CONCETTI.get((disegno or {}).get("concetto", ""), DIS.CONCETTI["equilibrato"])
    guadagno = round(development.expected_gain(gs, team, part, size) * con["resa"], 2)
    conf = development.project_confidence(gs, team, part, size) + con["fiducia"]
    return {"guadagno": guadagno, "fiducia": max(0.03, min(0.97, conf))}


def consiglia(gs, team, part: str, size: str, rng=None) -> dict:
    """Il disegno che farebbe il reparto, con la testa che ha.

    Guarda le piste che restano e quello che c'e' gia' in macchina, e sceglie.
    Chi e' meno lucido vede i numeri sfocati, e ogni tanto prende la strada
    sbagliata convinto che sia quella giusta.
    """
    from . import development
    rng = rng or random.Random(zlib.crc32(
        f"{gs.seed}|{gs.season}|{gs.round}|{team.id}|{part}|{size}".encode()))
    sfocato = 0.030 * (1.0 - development.lucidita(team))
    piste = _piste_che_restano(gs)
    al_punto = max(0.0, development.calendar_gain(gs, team, part, 2.0)) / 2.0
    scelto, migliore = {}, None
    for con in DIS.CONCETTI:
        a = attese(gs, team, part, size, {"concetto": con})
        # un pacchetto fallito non e' solo zero: e' un banco occupato a capire
        # perche', e la specifica vecchia da rimontare
        butta = development.outcome_odds(a["fiducia"], size)["fallito"]
        v = (a["guadagno"] * (_resa_media(a["fiducia"], size) - 0.35 * butta) * al_punto
             - PREZZO_DELICATO * DIS.CONCETTI[con]["delicato"] + rng.gauss(0.0, sfocato))
        if migliore is None or v > migliore:
            scelto, migliore = {"concetto": con}, v
    combinazioni = [dict(scelto)]
    for k in DIS.SCELTE.get(part, {}):
        combinazioni = [dict(c, **{k: x}) for c in combinazioni
                        for x in (-0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9)]
    voti = [(valore_disegno(gs, team, part, c, piste) + rng.gauss(0.0, sfocato * 0.6), i)
            for i, c in enumerate(combinazioni)]
    return DIS.pulito(part, combinazioni[max(voti)[1]])


# -------------------------------------------------------------- il simulatore
def margine(gs, team, part: str, prove: int = 0) -> float:
    """Di quanto puo' sbagliare la stima su questo pezzo, in quota del risultato.

    Tre cose lo stringono: un simulatore buono, la correlazione fatta in pista
    e i dati che si hanno su quel pezzo. Nessuna da sola basta.
    """
    sim = team._fac("simulator") / 100.0
    sa = 0.30 * sim + 0.32 * max(0.0, min(1.0, team.correlation)) + 0.38 * dati(team, part)
    return round(max(0.06, (0.62 * (1.0 - sa) - 0.05 * prove)
                     * (1.0 - min(0.5, team._tec("errore")))), 3)


def _bugia(gs, team, part: str, quota: float) -> float:
    """L'errore del simulatore su questo pezzo: sempre lo stesso finche' non si
    impara qualcosa, perche' un modello sbagliato sbaglia sempre allo stesso modo."""
    r = random.Random(zlib.crc32(f"{gs.seed}|{gs.season}|{team.id}|{part}".encode()))
    return 1.0 + quota * r.uniform(-0.75, 0.75)


def simula(gs, team, cambi: dict, piste=None) -> dict:
    """Rifa' il giro con dei pezzi cambiati, su tutto il calendario.

    `cambi` e' {pezzo: {"delta": punti, "disegno": {...}}}. Torna quello che il
    simulatore dice, non quello che e': i tempi sono corretti dal suo errore, e
    `margine` e' di quanto puo' essere lontano dal vero.
    """
    from ..sim import pace
    piste = piste or gs.tracks
    car = team.car
    salva = (dict(car.setup), car.fuel_kg,
             {k: (p.perf, p.disegno) for k, p in car.parts.items()})
    car.fuel_kg = 0.0

    def giri() -> list:
        fuori = []
        for t in piste:
            cond = pace.nominal(t)
            car.setup = car.optimal_setup(t, cond=cond)
            car.evaluate_setup(t, None, cond)
            s, vmax, _v = t.lap_model(car, wet=cond.wet, grip=pace.surface_grip(cond),
                                      rho=cond.rho, bias=car.domain_bias)
            fuori.append((s / car.apply_setup_effects(), vmax))
        return fuori

    def scheda() -> dict:
        car.setup = dict(salva[0])
        return {"carico": car.downforce, "resistenza": car.drag, "peso": car.mass_extra,
                "frenata": car.braking, "meccanica": car.mech_grip}

    def monta() -> None:
        for part, c in cambi.items():
            p = car.parts[part]
            p.perf = max(20.0, p.perf + float(c.get("delta", 0.0)))
            if c.get("disegno") is not None:
                p.disegno = DIS.pulito(part, c["disegno"])

    vera = strada(gs, team)
    try:
        # il simulatore gira con l'idea che abbiamo noi della macchina, non con
        # la macchina: e' questo che gli fa sbagliare la strada
        for part in cambi:
            car.strada = dict(car.strada, **strada_stimata(gs, team, part))
        a, ga = scheda(), giri()
        monta()
        b, gb = scheda(), giri()
        stona = DIS.disaccordi({k: p.disegno for k, p in car.parts.items()})
    finally:
        car.setup, car.fuel_kg, car.strada = salva[0], salva[1], vera
        for k, p in car.parts.items():
            p.perf, p.disegno = salva[2][k]
    pesi = {k: 1.0 for k in cambi} or {"": 1.0}
    quota = sum(margine(gs, team, k) if k else 0.0 for k in pesi) / len(pesi)
    storto = sum(_bugia(gs, team, k, quota) if k else 1.0 for k in pesi) / len(pesi)
    voci = [{"track": t, "delta": (y[0] - x[0]) * storto, "punta": y[1] - x[1]}
            for t, x, y in zip(piste, ga, gb)]
    media = sum(v["delta"] for v in voci) / max(1, len(voci))
    return {
        "piste": voci, "media": media,
        "margine": max(0.002, abs(media) * quota) if cambi else 0.0, "quota": quota,
        "carico": (b["carico"] / a["carico"] - 1.0) * 100.0,
        "resistenza": (b["resistenza"] / a["resistenza"] - 1.0) * 100.0,
        "peso": b["peso"] - a["peso"],
        "frenata": (b["frenata"] / a["frenata"] - 1.0) * 100.0,
        "meccanica": (b["meccanica"] / a["meccanica"] - 1.0) * 100.0,
        "punta": sum(v["punta"] for v in voci) / max(1, len(voci)),
        "disaccordi": [f for q, f, _a, _b in stona if q > 0.05],
    }


def previsione(gs, team, pr) -> tuple:
    """Quanto dovrebbe portare un pacchetto aperto, in secondi, e di quanto si sbaglia.

    La forbice parte larga e si stringe a ogni tappa e a ogni prova: e' quello
    che si compra quando si compra tempo in galleria.
    """
    from . import development
    centro = development.calendar_gain(gs, team, pr.part, pr.expected, pr.focus or None)
    if pr.disegno:
        centro += valore_disegno(gs, team, pr.part, pr.disegno)
    m = margine(gs, team, pr.part, (pr.interventi or []).count("prova"))
    largo = m * (1.5 - 0.18 * tappa(pr)) + 0.25 * (1.0 - pr.confidence)
    return round(centro, 3), round(max(0.004, abs(centro) * largo), 3)


def capo_di(team, part: str) -> str:
    """Chi firma il pezzo, per nome: l'aerodinamico o il progettista."""
    p = C.CAR_PARTS[part]
    ruolo = max((("head_of_aero", p["aero"]), ("chief_designer", p["mech"]),
                 ("head_of_powertrain", p["pu"])), key=lambda v: v[1])[0]
    for r in (ruolo, "technical_director"):
        for s in team.staff:
            if s.role == r:
                return s.name
    return "Il reparto"
