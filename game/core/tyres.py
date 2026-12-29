"""Le gomme del weekend: cosa porta il fornitore, e cosa ne resta la domenica.

Prima di ogni gran premio il fornitore nomina tre mescole della sua gamma - la
piu' dura, la media e la morbida di quel fine settimana - scelte in base a
quanta energia il tracciato mette nelle gomme: a Losail e a Silverstone le piu'
dure, a Monaco e a Las Vegas le piu' morbide.

Quanti treni di ognuna non lo decide la squadra: lo dice il regolamento, uguale
per tutti e su tutte le piste. Due dure, tre medie e otto morbide; con la sprint
due, quattro e sei. Quello che si decide e' come spenderli: nelle libere se ne
bruciano due a sessione, che poi si restituiscono, e chi vuole avere tre treni da
gara la domenica deve fare i lunghi del venerdi' con quello che gli resta.
"""
from __future__ import annotations

# La gamma del fornitore: C1 e' la piu' dura, C6 la piu' morbida. Quante se ne
# usano lo dice il regolamento dell'anno: nel 2026 sono cinque, la C6 no.
GAMMA = ("C1", "C2", "C3", "C4", "C5", "C6")
MESCOLE = ("soft", "medium", "hard")
LABEL = {"soft": "Morbida", "medium": "Media", "hard": "Dura"}

SETS_GP = 13              # set a disposizione in un weekend normale
SETS_SPRINT = 12          # nel weekend con la sprint se ne portano meno
# Quanti per mescola: articolo 30.2 del regolamento sportivo, e le schede dei gran
# premi del 2026 danno gli stessi numeri a Monaco, a Losail e a Silverstone.
ASSEGNATI_GP = {"hard": 2, "medium": 3, "soft": 8}
ASSEGNATI_SPRINT = {"hard": 2, "medium": 4, "soft": 6}

# I treni nuovi da gara che si tengono da parte: due per mescola diversa li impone
# il regolamento, il terzo e' una scelta e costa un lungo del venerdi'.
TENUTE = {
    "due": ("1 dura e 1 media", {"hard": 1, "medium": 1},
            "Il minimo del regolamento. Resta un treno in piu' da spendere il venerdi', ma per "
            "due soste serve gomma usata."),
    "dure": ("2 dure e 1 media", {"hard": 2, "medium": 1},
             "Per chi pensa a due soste, o a un tratto lungo in fondo. La dura il venerdi' non "
             "la si prova."),
    "medie": ("1 dura e 2 medie", {"hard": 1, "medium": 2},
              "Per due soste veloci. Il venerdi' un lungo lo si fa sulla morbida."),
}


def opzioni(track) -> tuple:
    """I modi di tenersi i treni da gara. Con la sprint le medie sono gia' impegnate:
    due in SQ1 e SQ2 e una nella sprint, e per la domenica ne resta una sola."""
    return ("due", "dure") if getattr(track, "sprint", False) else tuple(TENUTE)

# Che gomma e' ognuna, col suo numero e non col colore che le si dipinge la
# domenica: la morbida di Silverstone e quella di Monaco sono due mescole
# diverse, e prima cambiava solo quanto duravano.
#   passo     secondi sul giro secco contro la C3, sulla pista media
#   durata    giri che regge sulla pista media, prima del gradino
#   finestra  la temperatura a cui lavora, in gradi
# Fra una e l'altra il passo cresce andando verso le morbide: fra C4 e C5 nel
# 2026 si sono visti otto decimi in Ungheria e in Messico. In gara ne resta una
# parte, perche' col pieno e su venti giri la morbida non la si usa mai tutta.
#
# I numeri sono tarati sulle ventiquattro piste, perche' due gare su tre si
# corrano con una sosta sola - nel 2026 e' andata cosi' - e perche' la morbida
# la domenica serva a qualcuno: con quelli di prima faceva un giro su cento.
SPECIFICA = {
    1: {"passo": 1.05, "durata": 60.0, "finestra": 111.0},
    2: {"passo": 0.55, "durata": 52.0, "finestra": 107.5},
    3: {"passo": 0.00, "durata": 40.0, "finestra": 104.0},
    4: {"passo": -0.62, "durata": 24.0, "finestra": 100.0},
    5: {"passo": -1.30, "durata": 15.0, "finestra": 96.0},
    6: {"passo": -1.80, "durata": 11.5, "finestra": 92.0},
}
PASSO_GARA = 0.58

# Dove il fornitore non ha portato quello che direbbe il consumo da solo, nel
# Dove il fornitore non ha portato quello che direbbe il consumo da solo, nel
# 2026: a Suzuka e a Silverstone e' andato sul durissimo per le curve veloci, a
# Budapest e a San Paolo sul morbido perche' la dura non la montava nessuno.
NOMINE = {"suzuka": 1, "silverstone": 1, "madrid": 2, "miami": 3, "redbullring": 3,
          "hungaroring": 3, "singapore": 3, "interlagos": 3}


def nomination(track) -> dict:
    """Le tre mescole portate su questo circuito, come numeri di gamma.

    Le sceglie l'energia che il tracciato mette nelle gomme: dove si scalda e
    si consuma si va sul duro, dove serve grip e non si consuma si va sul
    morbido. E' il motivo per cui a Monaco corrono con mescole che a
    Silverstone durerebbero mezzo giro.
    """
    wear = float(track.traits.get("tyre_wear", 0.6))
    portate = getattr(track, "nomina", None)
    if portate:
        return dict(zip(("hard", "medium", "soft"), portate))
    dura = NOMINE.get(track.id) or max(1, min(3, int(round(1 + 3.4 * (1.0 - wear)))))
    return {"hard": dura, "medium": dura + 1, "soft": dura + 2}


# Dove il fornitore non si fida a lasciare la gomma quanto si vuole: un massimo di
# giri per treno, contando anche quelli delle prove e della qualifica. A Losail nel
# 2026 erano ventisette, e con cinquantasette giri di gara fanno due soste per tutti.
LIMITE = {"lusail": 27}


def limite(track) -> int:
    return LIMITE.get(track.id, 0)


def piu_morbida(gs) -> int:
    """La mescola piu' morbida che il regolamento ammette quest'anno."""
    gamma = (gs.regulations.get("tyres") or {}).get("compounds") or ["C1", "C5"]
    try:
        return max(5, min(len(GAMMA), int(str(gamma[-1]).lstrip("C"))))
    except ValueError:
        return 5


# Le nomine dell'anno dopo. Il fornitore guarda come sono andate le gare: vuole
# strategie diverse, quindi dove si e' fermato tutto lo schieramento una volta sola
# prova qualcosa di piu' morbido, o salta un gradino perche' la dura costi cara; dove
# le soste sono state troppe torna indietro. Cambia una pista su tre, non tutte.
def nomine_nuove(gs, piu_morbida: int = 5) -> list:
    """Decide le mescole della stagione che comincia. Ritorna le righe da dire."""
    import random
    righe = []
    for t in list(gs.tracks) + list(gs.candidates):
        if (piu_morbida > 5 and t.id not in gs.nomine and nomination(t)["soft"] == 5
                and float(t.traits.get("tyre_wear", 0.6)) <= 0.40):
            # la prima volta che c'e' la C6 la si porta dove si consuma meno
            gs.nomine[t.id] = t.nomina = [4, 5, 6]
            righe.append(f"{t.gp}: {nomination_label(t)}")
            continue
        storia = (gs.soste_viste or {}).get(t.id)
        if not storia:
            continue
        rng = random.Random(f"nomine-{gs.season}-{t.id}-{storia}")
        h, m, s = (nomination(t)[k] for k in ("hard", "medium", "soft"))
        nuova = (h, m, s)
        if storia >= 2.1 and rng.random() < 0.6:
            nuova = (h - 1, m - 1, s - 1) if s - h == 2 else (h, h + 1, h + 2)
        elif storia <= 1.2 and rng.random() < 0.35:
            if s - h > 2:                       # il salto non e' bastato: si torna in fila
                nuova = (s - 2, s - 1, s)
            elif h > 1 and rng.random() < 0.5:
                nuova = (h - 1, m, s)
            else:
                nuova = (h + 1, m + 1, s + 1)
        if nuova == (h, m, s) or min(nuova) < 1 or max(nuova) > piu_morbida:
            continue
        t.nomina = list(nuova)
        gs.nomine[t.id] = list(nuova)
        righe.append(f"{t.gp}: {nomination_label(t)}")
    return righe


def specifica(track, mescola: str) -> dict:
    """Che gomma c'e' sotto quel colore, su questo circuito."""
    return (getattr(track, "gamma", None) or SPECIFICA)[nomination(track)[mescola]]


def distacco(track, mescola: str) -> float:
    """Secondi al giro contro la media di quel fine settimana, prima di
    chiedersi quanto conta l'aderenza qui."""
    return specifica(track, mescola)["passo"] - specifica(track, "medium")["passo"]


def distacco_gara(track, mescola: str) -> float:
    return PASSO_GARA * distacco(track, mescola)


def nomination_label(track) -> str:
    n = nomination(track)
    return " - ".join(GAMMA[n[m] - 1] for m in ("hard", "medium", "soft"))


def total_sets(track) -> int:
    return SETS_SPRINT if getattr(track, "sprint", False) else SETS_GP


def assegnati(track) -> dict:
    """I treni di un pilota per questo weekend, mescola per mescola."""
    return dict(ASSEGNATI_SPRINT if getattr(track, "sprint", False) else ASSEGNATI_GP)


# ------------------------------------------------------------------ le scelte
def conti_tenuta(gs, ws, team) -> dict:
    """Quanto costerebbe la gara, in secondi, coi treni tenuti da parte in ogni modo.

    E' il conto del muretto prima di scendere in pista, con la durata prevista e non
    quella vera: la stessa penna con cui la domenica si scrive il piano.
    """
    from ..sim import lunghi
    from ..sim import session as S
    from ..sim import strategia as ST
    e = lunghi.macchina_tipo(gs, ws, team)
    if e is None:
        return {}
    track, reg = ws.track, gs.regulations
    laps = S.race_laps(gs, track, "gp")
    quota = laps / max(1.0, float(track.laps))
    sport = reg["sporting"]
    obbligo = int(sport.get("mandatory_compounds", 2) or 0) if quota >= 0.5 else 0
    minime = max(int(sport.get("mandatory_stops") or 0), obbligo - 1, 1)
    deg = float(reg.get("tyres", {}).get("deg_multiplier", 1.0))
    box = track.perdita_box(float(reg.get("pit_lane_kmh", 80.0)))
    # le morbide sono quelle usate in qualifica, ce ne sono sempre
    piani = ST.stime(track, e, laps, ws.weather.track_temp, quota, deg, box, minime, obbligo,
                     {"hard": 2, "medium": 2, "soft": 2}, limite(track))
    out = {}
    for k in opzioni(track):
        casa = {"soft": 2, **TENUTE[k][1]}
        out[k] = next((t for t, via, soste in piani
                       if all(([via] + [m for _g, m in soste]).count(m) <= n
                              for m, n in casa.items())), 9999.0)
    return out


def tenuta_consigliata(conti: dict) -> str:
    """Il terzo treno si tiene solo se rende: un venerdi' completo vale qualcosa."""
    if not conti:
        return "due"
    meglio = min(conti, key=conti.get)
    return meglio if conti[meglio] < conti["due"] - 1.0 else "due"


def allocate(gs, ws, tenuta: str = "") -> None:
    """Mette i treni nel camion di tutti, uguali, e segna cosa si tiene per la gara."""
    import math
    track = ws.track
    ws.tenute = {}
    for team in gs.teams.values():
        if team.is_player and tenuta in opzioni(track):
            ws.tenute[team.id] = tenuta
            continue
        conti = conti_tenuta(gs, ws, team)
        scelta = tenuta_consigliata(conti)
        if conti and not team.is_player:
            # i conti vicini i muretti li chiudono ognuno a modo suo
            meglio = min(conti.values())
            pesi = [math.exp(-min(50.0, (t - meglio) / 3.0)) for t in conti.values()]
            scelta = gs.rng.choices(list(conti), weights=pesi)[0]
        ws.tenute[team.id] = scelta
    ws.tyre_stock = {did: assegnati(track) for t in gs.teams.values() for did in t.drivers}
    ws.tyre_used = {}
    ws.tyres_published = True
    from ..sim import lunghi
    lunghi.sorteggia(gs, ws)


# ------------------------------------------------------------------ consumo
def stock_of(ws, driver_id: str) -> dict:
    return (getattr(ws, "tyre_stock", None) or {}).get(driver_id) or {}


def use(ws, driver_id: str, mescola: str, quanti: int = 1) -> bool:
    """Consuma set. Ritorna False se non ce n'erano piu'."""
    st = stock_of(ws, driver_id)
    if st.get(mescola, 0) < quanti:
        return False
    st[mescola] -= quanti
    return True


# Quanta vita se ne va in un turno di qualifica: l'uscita, un paio di giri
# tirati e il rientro. Sono le gomme con cui poi mezza griglia parte la domenica.
CONSUMO_QUALI = 0.14
GIRI_QUALI = 3


def metti_da_parte(ws, driver_id: str, mescola: str, consumo: float, giri: int = 0) -> None:
    """Un treno usato non si butta: torna nel camion coi giri che ha fatto."""
    if getattr(ws, "tyre_used", None) is None:
        ws.tyre_used = {}
    ws.tyre_used.setdefault(driver_id, []).append([mescola, round(consumo, 3), giri])


# Oltre questo consumo un treno usato non e' una scelta, e' un ripiego.
USATO_BUONO = 0.35


def in_casa(e) -> dict | None:
    """Quanti treni ha davvero da montare, nuovi e usati ancora buoni. None se
    i treni non si contano."""
    if e.stock is None:
        return None
    casa = {m: int(e.stock.get(m, 0)) for m in MESCOLE}
    for m, c, *_giri in e.usati or ():
        if c <= USATO_BUONO and m in casa:
            casa[m] += 1
    return casa


def prendi_treno(e, mescola: str) -> float:
    """Tira giu' dal camion un treno e dice quanta vita ha gia' consumato.

    Prima i nuovi, poi l'usato messo meglio. Se di quella mescola non c'e' piu'
    niente si rimonta quello che si era tolto, ed e' quasi finito: prima tornava
    nuovo da solo.
    """
    e.giri_treno = 0
    if mescola not in MESCOLE or e.stock is None:
        return 0.0
    if e.stock.get(mescola, 0) > 0:
        e.stock[mescola] -= 1
        return 0.0
    usati = sorted((c, i) for i, (m, c) in enumerate(u[:2] for u in e.usati or ()) if m == mescola)
    if usati:
        c, i = usati[0]
        treno = e.usati.pop(i)
        e.giri_treno = int(treno[2]) if len(treno) > 2 else 0
        return float(c)
    return 0.60


def rendi_treno(e) -> None:
    """Rimette nel camion il treno montato, com'era quando lo si e' preso."""
    if e.stock is None or e.tyre not in MESCOLE:
        return
    if e.treno <= 0.0:
        e.stock[e.tyre] = e.stock.get(e.tyre, 0) + 1
    elif e.usati is not None:
        e.usati.append([e.tyre, e.treno, e.giri_treno])


def best_available(ws, driver_id: str, preferite: tuple) -> str:
    """La prima mescola disponibile fra quelle che si vorrebbero."""
    st = stock_of(ws, driver_id)
    for m in preferite:
        if st.get(m, 0) > 0:
            return m
    for m in ("medium", "hard", "soft"):
        if st.get(m, 0) > 0:
            return m
    return "medium"


# Quanti treni nuovi consuma una sessione di libere: uno per il lungo di passo
# gara e uno per la simulazione di qualifica. Il giro di controllo e il pezzo
# di passo dopo la simulazione si fanno su gomme gia' usate, e non contano.
SET_PER_SESSIONE = 2
# Le morbide che il venerdi' non si toccano: una per turno di qualifica piu' quella
# della seconda uscita in Q3, che e' il conto esatto di chi arriva in fondo. Chi le
# brucia il venerdi' il sabato gira su gomme gia' usate, e si vede.
MORBIDE_SABATO = 4


def reserves(track, tenuta: str = "due") -> dict:
    """Quello che il venerdi' non si tocca: le morbide del sabato e i treni da gara.

    Nel fine settimana con la sprint si mettono via anche tre medie: SQ1 e SQ2 si
    corrono per forza con quelle, nuove, e presentarsi senza vuol dire buttare la
    Sprint Qualifying. La terza e' quella della sprint.
    """
    r = {"soft": MORBIDE_SABATO, **TENUTE.get(tenuta, TENUTE["due"])[1]}
    if getattr(track, "sprint", False):
        r["medium"] = ASSEGNATI_SPRINT["medium"]
    return r


def tenuta_di(gs, ws, driver_id: str) -> str:
    tenute = getattr(ws, "tenute", None) or {}
    return next((tenute.get(t.id, "due") for t in gs.teams.values() if driver_id in t.drivers),
                "due")


# Le due uscite di una sessione che vogliono gomme nuove, nell'ordine in cui
# si preferirebbero: il lungo di passo gara si fa sulle mescole da gara, la
# simulazione di qualifica sulla morbida. Il giro di controllo esce su quello
# che c'e' gia' montato e il pezzo di passo dopo la simulazione resta sulle
# stesse gomme: sono uscite che non costano un treno.
PROGRAMMA_SET = (("medium", "hard", "soft"), ("soft", "medium", "hard"))


def spend_practice(gs, ws) -> None:
    """Una sessione di libere consuma set: si gira, e girare costa gomme.

    Se ne bruciano due, e sono quelli del programma: uno per il lungo di passo
    gara e uno per la simulazione di qualifica. Le morbide del sabato e le due
    mescole che il regolamento tiene per la domenica non si toccano finche'
    c'e' altro.
    """
    from ..sim import lunghi
    for did in list(getattr(ws, "tyre_stock", {})):
        st = ws.tyre_stock[did]
        tenute = reserves(ws.track, tenuta_di(gs, ws, did))
        lungo = lunghi.scelta(gs, ws, did)
        for prefer in ((lungo,) + tuple(m for m in PROGRAMMA_SET[0] if m != lungo),
                       PROGRAMMA_SET[1])[:SET_PER_SESSIONE]:
            # quello che si puo' bruciare e' solo cio' che avanza dopo aver
            # messo da parte le morbide del sabato e le due mescole che il
            # regolamento vuole intatte per la gara
            avanzo = {m: st.get(m, 0) - tenute[m] for m in MESCOLE}
            scelta = next((m for m in prefer if avanzo.get(m, 0) > 0), "")
            if not scelta:
                # niente di libero: tocca intaccare quello che si teneva da
                # parte, e si comincia dal fondo - la morbida del sabato e'
                # l'ultima cosa che un ingegnere brucia il venerdi'
                scelta = next((m for m in ("hard", "medium", "soft")
                               if st.get(m, 0) > 0), "")
            if scelta:
                st[scelta] -= 1


# Quanto vale il giro secco con la morbida. Le altre si contano da li': chi
# arriva al sabato senza morbide nuove il giro buono non lo fa, ed e' il prezzo
# di aver scelto male, o di aver girato troppo il venerdi'.
QUALI_MORBIDA = 0.35


def quali_gain(track, mescola: str) -> float:
    if mescola not in MESCOLE:
        return QUALI_MORBIDA
    return QUALI_MORBIDA - ((distacco(track, mescola) - distacco(track, "soft"))
                            * float(getattr(track, "grip_rel", 1.0)))


def quali_run(gs, ws, driver_id: str, imposta: str | None = None) -> str:
    """Monta il set per un turno di qualifica e lo consuma. Ritorna la mescola.

    Nel fine settimana con la sprint il regolamento non lascia scegliere: media
    nei primi due turni, morbida nell'ultimo. Se quella mescola e' finita si
    monta quello che c'e' - e si paga.
    """
    if imposta:
        prefer = (imposta,) + tuple(m for m in ("soft", "medium", "hard") if m != imposta)
    else:
        prefer = ("soft", "medium", "hard")
    m = best_available(ws, driver_id, prefer)
    if use(ws, driver_id, m):
        metti_da_parte(ws, driver_id, m, CONSUMO_QUALI, GIRI_QUALI)
    return m
