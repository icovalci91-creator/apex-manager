"""Le gomme del weekend: cosa porta il fornitore, e quante se ne sceglie ciascuno.

Prima di ogni gran premio il fornitore nomina tre mescole della sua gamma - la
piu' dura, la media e la morbida di quel fine settimana - scelte in base a
quanta energia il tracciato mette nelle gomme: a Losail e a Barcellona le piu'
dure, a Monaco e a Las Vegas le piu' morbide.

Poi ogni squadra decide come riempire i tredici set che le spettano. Tre sono
obbligati dal regolamento: due mescole diverse tenute per la gara e un set
della morbida riservato al Q3. Gli altri dieci se li divide come vuole, e la
scelta va comunicata prima di arrivare in pista, dopodiche' la federazione
pubblica quella di tutti. Da li' in avanti si corre con quello che si e'
portato: chi ha caricato morbide fa un giro secco migliore e finisce le gomme
in gara, chi ha caricato dure vive il venerdi' peggio e la domenica meglio.
"""
from __future__ import annotations

# La gamma del fornitore: C1 e' la piu' dura, C6 la piu' morbida. Quante se ne
# usano lo dice il regolamento dell'anno: nel 2026 sono cinque, la C6 no.
GAMMA = ("C1", "C2", "C3", "C4", "C5", "C6")
MESCOLE = ("soft", "medium", "hard")
LABEL = {"soft": "Morbida", "medium": "Media", "hard": "Dura"}

SETS_GP = 13              # set a disposizione in un weekend normale
SETS_SPRINT = 12          # nel weekend con la sprint se ne portano meno
# Quelli che il regolamento decide al posto tuo: due mescole diverse messe da
# parte per la gara e una morbida che si puo' usare solo in Q3.
OBBLIGATORI = {"hard": 1, "medium": 1, "soft": 1}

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
# 2026: a Suzuka e' andato sul durissimo per le curve veloci, a Budapest e a
# San Paolo sul morbido perche' la dura non la montava nessuno.
NOMINE = {"suzuka": 1, "hungaroring": 3, "interlagos": 3}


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


def free_sets(track) -> int:
    return total_sets(track) - sum(OBBLIGATORI.values())


def is_valid(track, scelta: dict) -> tuple:
    """Una scelta sta in piedi se i conti tornano. Ritorna (va bene, perche')."""
    if any(scelta.get(m, 0) < 0 for m in MESCOLE):
        return False, "Non si possono scegliere set negativi."
    n = sum(scelta.get(m, 0) for m in MESCOLE)
    liberi = free_sets(track)
    if n != liberi:
        return False, f"Vanno assegnati esattamente {liberi} set liberi: ne hai messi {n}."
    return True, ""


def full_stock(track, scelta: dict) -> dict:
    """I set totali per pilota: quelli scelti piu' quelli obbligatori."""
    return {m: int(scelta.get(m, 0)) + OBBLIGATORI[m] for m in MESCOLE}


# ------------------------------------------------------------------ le scelte
def suggested(track, aggressivita: float = 0.5) -> dict:
    """Come la riempirebbe un ingegnere di gara.

    Dove le gomme si consumano si portano piu' dure, dove il giro secco decide
    tutto si portano piu' morbide. L'aggressivita' e' quanto si e' disposti a
    scommettere sulla qualifica invece che sulla domenica.
    """
    liberi = free_sets(track)
    wear = float(track.traits.get("tyre_wear", 0.6))
    sorpassi = float(track.traits.get("overtaking", 0.5))
    # dove non si sorpassa la qualifica vale doppio, quindi morbide
    voglia = (0.12 + 0.45 * (1.0 - wear) + 0.25 * (1.0 - sorpassi)
              + 0.75 * (aggressivita - 0.5))
    voglia = max(0.0, min(1.0, voglia))
    soft = int(round(liberi * (0.35 + 0.42 * voglia)))
    hard = int(round(liberi * (0.05 + 0.30 * wear) * (1.20 - 0.40 * voglia)))
    soft = max(2, min(liberi - 3, soft))
    hard = max(0, min(liberi - soft - 2, hard))
    medium = liberi - soft - hard
    # senza medie la domenica non si va da nessuna parte, e nel weekend sprint
    # il regolamento ne vuole due buone per SQ1 e SQ2
    minimo = 3 if getattr(track, "sprint", False) else 2
    if medium < minimo:
        soft -= minimo - medium
        medium = minimo
    return {"soft": soft, "medium": medium, "hard": hard}


def ai_choice(gs, team, track) -> dict:
    """Quanto osa una squadra del computer.

    Chi parte davanti difende la gara, chi insegue si jetta sulla qualifica:
    e' l'unico modo che ha di trovarsi davanti la domenica.
    """
    pos = team.last_position
    aggressivita = 0.20 + 0.075 * max(0, pos - 1) + gs.rng.uniform(-0.15, 0.15)
    return suggested(track, max(0.02, min(0.98, aggressivita)))


def allocate(gs, ws, player_choice: dict | None = None) -> None:
    """Fissa la scelta di tutti e la rende pubblica.

    Le scelte si consegnano prima di arrivare in pista e vengono pubblicate
    tutte insieme: da quel momento si sa cosa hanno in mano gli altri, e non
    si puo' piu' cambiare idea.
    """
    track = ws.track
    ws.tyre_choice = {}
    for team in gs.teams.values():
        if team.is_player and player_choice is not None:
            scelta = dict(player_choice)
        elif team.is_player:
            scelta = suggested(track)
        else:
            scelta = ai_choice(gs, team, track)
        ws.tyre_choice[team.id] = scelta
    ws.tyre_stock = {}
    for team in gs.teams.values():
        stock = full_stock(track, ws.tyre_choice[team.id])
        for did in team.drivers:
            ws.tyre_stock[did] = dict(stock)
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
# Quello che il venerdi' non si tocca: quattro morbide per il sabato - una per
# turno di qualifica piu' quella della seconda uscita in Q3, che e' il conto
# esatto di chi arriva in fondo - e le due mescole che il regolamento tiene da
# parte per la domenica. Chi le brucia il venerdi' il sabato gira su gomme
# gia' usate, e si vede.
RISERVE = {"soft": 4, "medium": 1, "hard": 1}


def reserves(track) -> dict:
    """Quello che il venerdi' non si tocca.

    Due morbide per il sabato e le due mescole che il regolamento tiene da parte
    per la domenica. Nel fine settimana con la sprint si mettono via anche due
    medie: SQ1 e SQ2 si corrono per forza con quelle, e presentarsi senza vuol
    dire buttare la Sprint Qualifying.
    """
    r = dict(RISERVE)
    if getattr(track, "sprint", False):
        r["medium"] = 2
    return r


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
    tenute = reserves(ws.track)
    for did in list(getattr(ws, "tyre_stock", {})):
        st = ws.tyre_stock[did]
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


def summary(ws, team_id: str) -> str:
    scelta = (getattr(ws, "tyre_choice", None) or {}).get(team_id) or {}
    tot = full_stock_from(scelta)
    return "  ".join(f"{LABEL[m][0]}{tot[m]}" for m in MESCOLE)


def full_stock_from(scelta: dict) -> dict:
    return {m: int(scelta.get(m, 0)) + OBBLIGATORI[m] for m in MESCOLE}
