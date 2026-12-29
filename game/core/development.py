"""Sviluppo della vettura: affinamenti, pacchetti di aggiornamento, ATR.

Due cose diverse, che in Formula 1 non vanno confuse. Il lavoro continuo di
reparto - dati, messa a punto, piccoli affinamenti - non sposta quasi niente
sul potenziale della macchina: serve a capirla e a sfruttarla meglio, cioe' a
partire ogni weekend piu' vicino alla finestra giusta. Il salto vero lo fanno
i pacchetti di aggiornamento, che si progettano, si pagano e si portano in
pista una volta sola.

E un pacchetto puo' non funzionare. Succede spesso, e non a caso: dipende da
chi lo ha disegnato, dagli strumenti con cui e' stato validato e da quanto la
galleria del vento dice la verita'. Chi ha reparto e fabbrica di prim'ordine
porta in pista quello che aveva promesso; chi non li ha scopre in pista che il
fondo nuovo non funziona, e rimonta quello vecchio.
"""
from __future__ import annotations

import weakref
from dataclasses import dataclass, field

from .. import config as C
from . import difficolta, economy

# Il livello delle monoposto non ha un tetto. Averlo a 100 significava che
# prima o poi tutti ci arrivavano e la griglia si appiattiva contro un muro:
# in sedici stagioni un pezzo su tre stava sopra 97 e le prime quattro squadre
# erano indistinguibili. Il numero e' libero di crescere, e a rallentarlo non
# e' un limite ma la difficolta': dentro un ciclo tecnico i primi punti si
# trovano, gli ultimi si strappano.
#
# Il riferimento del ciclo (`cycle_base`) e' il livello a cui sta la griglia
# quando un regolamento e' nuovo. Da li' si misura quanto e' difficile
# guadagnare ancora, e a ogni cambio di regolamento il conto si rifa' piu' in
# basso: la macchina nuova e' peggiore di quella vecchia perfezionata, come
# nella realta'.
CYCLE_SPAN = 18.0    # punti oltre il riferimento prima che diventi durissima
CYCLE_STEP = 2.2     # di quanto sale il riferimento a ogni nuovo ciclo
CYCLE_DEFAULT = 82.0
# Di quanti punti si sposta quel riferimento fra la squadra peggio attrezzata
# della griglia e quella meglio attrezzata. E' tanto, ed e' voluto: e' la
# ragione per cui si spendono anni e centinaia di milioni in una galleria del
# vento nuova. A nove la leva c'era ma il recupero regolamentare se la mangiava
# quasi tutta: le quattro squadre meglio attrezzate rendevano nello sviluppo il
# venti per cento meno delle quattro peggio attrezzate, cioe' costruire una
# galleria nuova era un modo per svilupparsi peggio. A diciotto quel divario si
# dimezza: chi arriva da dietro recupera ancora - deve, se no la griglia si
# congela - ma chi ha investito non ci rimette piu'.
MURO_STRUMENTI = 18.0


def cycle_base(gs) -> float:
    return float(gs.regulations.get("cycle_base", CYCLE_DEFAULT))


# La forbice vera fra l'ultima e la prima della griglia, in strutture e in
# uomini. Normalizzare sulla scala teorica 45-95 schiacciava tutto: le squadre
# stanno fra 60 e 92, e la differenza fra la Cadillac e la Ferrari va letta li'.
MURO_MIN, MURO_MAX = 62.0, 92.0


def _q(v: float) -> float:
    """Dove sta un valore fra l'ultima e la prima della griglia, da 0 a 1."""
    return max(0.0, min(1.0, (v - MURO_MIN) / (MURO_MAX - MURO_MIN)))


def muro(team) -> float:
    """Di quanto si sposta in su il punto in cui lo sviluppo comincia a costare.

    Il muro dei rendimenti calanti c'e' per tutti, ma non e' nello stesso
    posto. Con una galleria che correla, un ufficio tecnico che disegna quello
    che serve e la gente giusta dentro, si continua a trovare prestazione dove
    un altro ha gia' sbattuto: non e' che si spenda di piu' - il tetto e'
    uguale per tutti - e' che gli stessi soldi, in quelle mani e con quegli
    strumenti, diventano piu' prestazione.

    E' anche il motivo per cui le stesse quattro squadre stanno davanti per
    anni, e per cui chi fonda una scuderia e passa anni a portare strutture e
    uomini al livello di quelle, alla fine ci arriva: il muro si sposta con
    loro. Prima non era cosi' - i calanti erano identici per tutti e
    dipendevano solo da quanto era gia' buona la macchina - e il risultato era
    che il pacchetto grande dell'ultima della griglia valeva quanto quello
    della prima.
    """
    if team is None:
        return 0.0
    mix = {"aero": 0.50, "mech": 0.35, "pu": 0.15}
    attrezzi = _q(_tool_score(team, mix))
    gente = _q(0.5 * team.aero_strength + 0.5 * team.mech_strength)
    return MURO_STRUMENTI * (0.55 * attrezzi + 0.45 * gente - 0.5)


def yield_factor(gs, perf: float, team=None) -> float:
    """Quanto rende ancora lo sviluppo a questo livello, come moltiplicatore.

    Sopra il riferimento ogni punto costa piu' del precedente, e non si arriva
    mai a zero: si arriva a rendimenti cosi' bassi che conviene spendere
    altrove. Sotto il riferimento invece si va piu' in fretta, perche' i
    problemi grossi sono ancora tutti li' da risolvere: e' il motivo per cui
    una squadra di coda recupera piu' in fretta di quanto una di testa scappi.

    Dove sta quel riferimento pero' lo decidono strumenti e persone: e' `muro`.
    """
    livello = difficolta.resa(gs, team)
    over = (perf - cycle_base(gs) - muro(team)) / CYCLE_SPAN
    if over <= 0.0:
        return livello * (1.0 + min(0.35, -over * 0.45))
    return livello / (1.0 + over ** 2.2 * 1.8)


# Il riferimento del ciclo non e' un paletto piantato: e' il livello attorno a
# cui gira la griglia, e se d'inverno tutti fanno un salto quel livello si
# sposta. E' il mondo che va avanti - la stessa cosa che l'invecchiamento
# racconta dal lato della singola macchina, letta dal lato del metro con cui la
# si misura. Senza questo, dopo dieci stagioni ogni vettura sarebbe lontanissima
# dal riferimento, i rendimenti calanti schiaccerebbero tutti e sviluppare non
# renderebbe piu' niente a nessuno.
#
# Il metro pero' si aggiorna con calma, e resta sotto la media della griglia:
# non e' il livello a cui si corre, e' quello oltre il quale ogni punto comincia
# a costare piu' del precedente.
# Il divario e' quello vero di inizio carriera fra la media dei componenti e il
# riferimento: un paio di punti. Tarato piu' largo, il riferimento resta
# congelato finche' la griglia non lo supera di quel tanto - misurato, quattro
# stagioni ferme a 82.1 mentre le macchine arrivavano a 86 - e nel frattempo la
# resa dello sviluppo scendeva da 0.98 a 0.84 per tutti.
INSEGUIMENTO_RIFERIMENTO = 0.35   # quanto del divario il riferimento recupera ogni anno
SOTTO_MEDIA = 1.8                 # di quanto resta sotto la media della griglia


def livello_griglia(gs) -> float:
    """Il livello medio delle macchine che ci sono in pista adesso."""
    livelli = [sum(p.perf for p in t.car.parts.values()) / max(1, len(t.car.parts))
               for t in gs.teams.values() if t.car and t.car.parts]
    return sum(livelli) / len(livelli) if livelli else cycle_base(gs)


def aggiorna_riferimento(gs) -> float:
    """Sposta il riferimento dietro a quello che la griglia ha fatto davvero.

    Solo in avanti: il mondo non torna indietro. Quando un ciclo nuovo
    rimescola le carte il riferimento lo rifissa il regolamento, e da li' si
    ricomincia a inseguire.
    """
    base = cycle_base(gs)
    bersaglio = livello_griglia(gs) - SOTTO_MEDIA
    nuovo = base + (bersaglio - base) * INSEGUIMENTO_RIFERIMENTO
    gs.regulations["cycle_base"] = round(max(base, nuovo), 2)
    return round(gs.regulations["cycle_base"] - base, 2)


def reference_level(gs) -> float:
    """Livello attorno a cui si legge la griglia: serve alle schermate."""
    return cycle_base(gs) + CYCLE_SPAN

# Quanto rende, in prestazione pura, il lavoro continuo di reparto. Basso di
# proposito: gli affinamenti esistono, ma non sono aggiornamenti.
REFINE_YIELD = 0.22

# Il resto di quel lavoro diventa conoscenza della vettura: si scopre come
# farla funzionare, e questo si vede nell'assetto, non nella scheda tecnica.
UNDERSTANDING_RATE = 0.020     # per milione speso, a reparto pieno
UNDERSTANDING_CARRY = 0.35     # quanto ne resta l'anno dopo, con una macchina nuova

# Quanto invecchia la vettura in una stagione se non ci si investe. Tarato su
# quello che rende lo sviluppo: con circa 1,6 M$ a gara si sta in pari, sotto
# si arretra, sopra si guadagna. Una monoposto ferma non resta competitiva.
TECH_DECAY = 0.45


@dataclass
class Project:
    part: str
    label: str
    invested: float          # M$ gia' spesi
    budget: float            # M$ totali previsti
    races_left: int
    expected: float          # guadagno atteso in punti prestazione
    confidence: float = 0.5  # 0..1 quanto il reparto se la sente
    size: str = "medio"
    started_round: int = 0
    focus: str = ""          # su che parte del giro e' disegnato
    disegno: dict = field(default_factory=dict)      # concetto e scelte
    interventi: list = field(default_factory=list)   # cosa ci si e' fatto sopra
    spunto: str = ""         # la squadra da cui e' venuta l'idea
    gare_totali: int = 0     # quante gare dura in tutto, per sapere a che tappa e'

    @property
    def progress(self) -> float:
        return 0.0 if self.budget <= 0 else min(1.0, self.invested / self.budget)


@dataclass
class Trial:
    """Una specifica in verifica: e' in macchina, ma non ha convinto.

    In Formula 1 un aggiornamento sbagliato non si scopre in fabbrica: si
    scopre in pista, quando i cronometri dicono un'altra cosa rispetto alla
    galleria. A quel punto ci sono due strade, e nessuna delle due e' gratis.
    Si rimonta la specifica vecchia - i pezzi ci sono ancora, ma vanno rifatti
    e rimontati, e il pacchetto pagato e' buttato - oppure la si tiene e ci si
    lavora sopra, sperando che il problema sia capirla e non lei.
    """
    part: str
    label: str
    old_perf: float          # la specifica ferma in garage
    expected: float          # quanto prometteva sulla carta
    size: str
    races: int = 0           # gare passate con questa specifica addosso
    cost: float = 0.0        # quanto e' costato il pacchetto
    state: str = "in prova"  # in prova | affinamento
    news: str = ""           # l'ultima cosa che hanno detto gli ingegneri
    gain: float = 0.0        # quanto ha portato davvero, misurato in pista
    new_perf: float = 0.0    # quanto vale la specifica nuova, montata
    carattere: float = 0.0   # -1 macchina piu' piantata, +1 piu' nervosa
    band: str = ""           # come e' uscita: fallito, sottotono, in linea, oltre
    focus: str = ""          # su che parte del giro era disegnata
    secondi: float = 0.0     # quanto vale al giro sulla pista di adesso
    dove: dict = field(default_factory=dict)   # e in che parte del giro
    old_disegno: dict = field(default_factory=dict)   # com'era fatta la vecchia


def next_era(gs):
    """Il prossimo ciclo tecnico.

    Oltre l'ultimo ciclo scritto nei dati la carriera continua, quindi i cicli
    successivi vengono immaginati: cadenza e natura seguono il ritmo storico,
    dove a una rivoluzione della power unit segue di solito un periodo di
    motori congelati in cui a decidere e' l'aerodinamica.
    """
    ciclo = gs.regulations.get("pending_cycle")
    if ciclo and ciclo.get("season"):
        from . import rules
        return {"from": ciclo["season"], "to": ciclo["season"] + 5,
                "label": "Ciclo in preparazione", "focus": rules.cycle_focus(gs),
                "reset_strength": min(0.95, 0.35 + 0.45 * ciclo["pressure"]),
                "in_discussione": True}
    eras = gs.history_data.setdefault("eras", [])
    for era in eras:
        if era["from"] > gs.season:
            return era
    return None


def seasons_to_reset(gs):
    era = next_era(gs)
    return None if era is None else era["from"] - gs.season


def prep_conversion(gs, team, era: dict) -> float:
    """Quanto rende un milione speso sul regolamento che verra'.

    Non tutti i reset premiano le stesse cose. Nel 2014 contava la power unit
    e chi non ce l'aveva ha inseguito per anni; nel 2022 i motori erano
    congelati e l'unica leva era il concetto aerodinamico. Una squadra forte
    nell'area giusta converte molto meglio le stesse risorse.
    """
    focus = era.get("focus") or {"pu": 0.34, "chassis": 0.33, "aero": 0.33}
    pu = team.pu_strength if team.works else 55.0
    val = (focus.get("aero", 0.0) * team.aero_strength
           + focus.get("chassis", 0.0) * team.mech_strength
           + focus.get("pu", 0.0) * pu)
    return val / 100.0


def atr_factor(gs, team) -> float:
    """Ore di galleria del vento consentite in base alla classifica dell'anno prima."""
    scale = gs.regulations["aero_testing_restriction"]["scale"]
    idx = max(0, min(len(scale) - 1, team.last_position - 1))
    base = scale[idx] / 100.0
    slope = float(gs.regulations.get("atr_slope", 1.0))
    return 1.0 + (base - 1.0) * slope


def dev_capacity(gs, team) -> float:
    """Punti prestazione teorici che il team puo' produrre in un weekend."""
    core = team.dev_rate * (0.55 + 0.45 * atr_factor(gs, team))
    people = 0.5 * team.aero_strength + 0.5 * team.mech_strength
    return core * (people / 100.0) * 1.05


# Quante persone del reparto lavorano a un pacchetto, e per quante gare. Un
# aggiornamento non e' una fattura: e' un gruppo di gente che per settimane
# disegna, prova in galleria, fa i pezzi e li monta. E' li' che va il grosso
# del tetto di spesa.
# Quanto rende una taglia rispetto a un'altra. Non e' proporzionale al costo,
# ed e' apposta: sei fondi limati uno alla volta non fanno un fondo nuovo. Un
# pacchetto grande e' l'unico modo di fare un gradino invece di una deriva -
# si riparte dal concetto, non dal pezzo - e per questo rende di piu' di
# quanto costa. Quello che si paga in cambio non e' in fattura: e' il rischio
# che non funzioni, sono le cinquantadue persone bloccate per sei gare, ed e'
# la macchina da ricapire. Finche' il rendimento per milione era piatto la
# scelta era sempre la stessa - il piccolo, che rischia meno - e in una
# stagione intera nessuno portava un pacchetto vero.
TAGLIA_RESA = {"piccolo": 1.0, "medio": 2.6, "grande": 5.6}

PEOPLE = {"piccolo": 10, "medio": 26, "grande": 52}
MATERIALS = {"piccolo": 1.0, "medio": 2.2, "grande": 3.6}
RACES_OF = {"piccolo": 1, "medio": 3, "grande": 6}


def races_of(team, size: str) -> int:
    """Quante gare ci mette: chi ha l'officina che lavora di notte ne risparmia una."""
    return RACES_OF[size] - (1 if size == "grande" and team._tec("svelto") >= 0.5 else 0)


def people_needed(size: str) -> int:
    return PEOPLE[size]


def people_busy(team) -> int:
    """Quante persone sono gia' impegnate sui pacchetti aperti."""
    return sum(PEOPLE.get(pr.size, 0) for pr in team.dev_projects)


def cost_breakdown(gs, team, part: str, size: str) -> dict:
    """Da cosa e' fatto il costo di un pacchetto.

    Il lavoro sono le persone dedicate per il tempo che ci mettono; i materiali
    sono galleria, stampi, fibra e pezzi. Chi ha un reparto grande paga di piu'
    le stesse ore, ma le fa meglio - ed e' il motivo per cui l'organico si vede
    due volte: qui nel conto e nella fiducia del pacchetto.
    """
    from . import departments
    mix = _mix(part)
    # il reparto che ci mette le persone dipende da cosa si sta rifacendo
    quota = {"aero": mix["aero"], "progetto": mix["mech"], "powertrain": mix["pu"]}
    costo_testa = sum(departments.REPARTI[a]["cost"] * q for a, q in quota.items())
    n = people_needed(size)
    gare = races_of(team, size)
    lavoro = n * costo_testa * (gare / max(1, len(gs.tracks)))
    # chi si stampa i pezzi in casa butta meno fibra e meno ore di macchina
    meno = 1.0 - min(0.25, team._tec("costo"))
    lavoro *= meno
    materiali = C.CAR_PARTS[part]["cost"] * MATERIALS[size] * meno
    return {"persone": n, "gare": gare,
            "lavoro": round(lavoro, 2), "materiali": round(materiali, 2),
            "totale": round(lavoro + materiali, 2)}


def cost_of_upgrade(gs, team, part: str, size: str) -> float:
    return cost_breakdown(gs, team, part, size)["totale"]


def dept_people(team, part: str) -> int:
    """Quante persone puo' mettere il reparto su un pezzo del genere."""
    from . import departments
    mix = _mix(part)
    return int(sum(departments.headcount(team, a) * q for a, q in
                   (("aero", mix["aero"]), ("progetto", mix["mech"]),
                    ("powertrain", mix["pu"]))))


def free_people(team, part: str) -> int:
    return max(0, dept_people(team, part) - people_busy(team))


# Quanto va piu' in fretta a capire la macchina un reparto che non ha pacchetti
# aperti. Non e' un premio: e' che quelle stesse persone o disegnano il fondo
# nuovo o studiano quello vecchio, e non fanno le due cose insieme.
MANI_LIBERE = (0.70, 1.75)   # tutti occupati .. nessuno occupato


def mani_libere(team) -> float:
    """Quanta testa ha il reparto per la macchina che c'e' gia', da 0.7 a 1.75."""
    from . import departments
    totale = sum(departments.headcount(team, a)
                 for a in ("aero", "progetto", "powertrain"))
    if totale <= 0:
        return 1.0
    quota = max(0.0, min(1.0, 1.0 - people_busy(team) / totale))
    lo, hi = MANI_LIBERE
    return lo + (hi - lo) * quota


def expected_gain(gs, team, part: str, size: str) -> float:
    """Quanto promette il pacchetto sulla carta. Poi la pista dira'.

    Qui dentro c'e' anche l'ATR, ed e' il motivo per cui la classifica non si
    congela. Un pacchetto non e' una fattura: e' un pezzo disegnato e provato
    in galleria del vento, e quante ore di galleria si hanno lo decide dove si
    e' finiti l'anno prima - dal settanta per cento del primo al
    centoquindici dell'ultimo. E' la regola che la Formula 1 ha scritto
    apposta contro le dinastie.

    Mancava proprio qui, ed era il buco vero. L'ATR c'era, ma toccava solo la
    produzione continua del reparto: sul pacchetto, che e' quello che fa i
    gradini, non entrava. Il risultato, misurato: il reparto della prima della
    classe vale 88 contro i 59 dell'ultima, cioe' una volta e mezza, e il
    recupero regolamentare non bastava a compensarlo. Un pacchetto grande
    rendeva 4,95 alla McLaren e 4,52 alla Cadillac - chi era davanti si
    sviluppava *meglio* di chi inseguiva, e su ventiquattro stagioni la
    McLaren ne vinceva venti.
    """
    mult = TAGLIA_RESA[size]
    p = C.CAR_PARTS[part]
    dept = (p["aero"] * team.aero_strength + p["mech"] * team.mech_strength
            + p["pu"] * (team.pu_strength if team.works else 55.0))
    dept /= max(0.1, p["aero"] + p["mech"] + p["pu"])
    cur = team.car.parts[part].perf
    # la galleria non e' tutto il pacchetto, ma e' la parte grossa: la stessa
    # miscela con cui l'ATR pesa gia' sulla capacita' di sviluppo
    atr = 0.55 + 0.45 * atr_factor(gs, team)
    # 0.93 tiene i guadagni sulla stessa scala di prima a meta' ciclo: cambia
    # la forma della curva, non il ritmo con cui cresce una macchina
    return round(mult * (dept / 100.0) * team.dev_rate
                 * yield_factor(gs, cur, team) * atr * 0.93, 2)


# ------------------------------------------- quanto vale, in secondi al giro
# Le schermate parlano di "punti prestazione" perche' e' la moneta con cui il
# reparto ragiona, ma un punto non vuol dire niente finche' non lo si traduce
# in cronometro. Qui lo si traduce: si prende la macchina, le si alza quel
# componente e le si rifa' fare il giro. Il risultato dipende dalla pista - un
# fondo a Silverstone e un fondo a Monaco non sono lo stesso fondo.
#
# I giri costano, e le squadre del computer li chiedono a centinaia dopo ogni
# gara: per questo si ricordano. Le due memorie qui sotto riconoscono la
# partita e il circuito dall'indirizzo, id(), perche' sono dataclass e non si
# possono usare come chiave. Ma un indirizzo vale solo finche' l'oggetto e'
# vivo: la partita liberata dopo un caricamento, con i suoi circuiti, lascia
# posto a oggetti nuovi che possono nascere proprio li' - e con la partita
# ricaricata succede spesso - e allora una voce vecchia passava per loro. Una
# squadra si vedeva rispondere con i conti di una partita che non c'era piu',
# e quale voce tornasse lo decideva dove Python aveva sistemato la memoria.
#
# Ogni voce si porta dietro un riferimento debole a chi l'ha calcolata, e vale
# solo se chi la chiede e' ancora proprio lui. Debole, perche' la memoria non
# deve tenere in vita una partita chiusa; e non un segno messo sull'oggetto,
# perche' la taratura fotografa il circuito intero per la sua chiave e un
# attributo in piu' gliele farebbe rifare tutte.
class _Memoria:
    def __init__(self, tetto: int):
        self.tetto = tetto
        self.voci: dict = {}
        self.messe = 0

    def ritrova(self, chiave, padrone):
        voce = self.voci.get(chiave)
        if voce is not None and voce[0]() is padrone:
            return voce[1]
        return None

    def ricorda(self, chiave, padrone, valore) -> None:
        try:
            rif = weakref.ref(padrone)
        except TypeError:        # un oggetto che non li ammette: si rifa' ogni volta
            return
        # si svuota dopo `tetto` voci messe, non quando il dizionario ne tiene
        # tante: una voce rifatta per l'oggetto nuovo prende il posto di quella
        # vecchia e non lo allunga, e contando la lunghezza la memoria si
        # svuoterebbe di nuovo a seconda degli indirizzi. Quando si svuota
        # conta: _SEC riconosce la macchina a meno di un decimo di punto, e
        # cosa c'era dentro sposta i numeri che leggono le squadre
        if self.messe > self.tetto:
            self.voci.clear()
            self.messe = 0
        self.voci[chiave] = (rif, valore)
        self.messe += 1


_SEC = _Memoria(400)


def _impronta(gs, team, part, delta, track, focus):
    p = team.car.parts[part]
    return (id(gs), team.id, part, round(delta, 2), track.id, focus or p.focus,
            round(p.perf, 1), round(team.car.rating, 2))


def gain_seconds(gs, team, part: str, delta: float, track=None, focus=None) -> float:
    """Quanti secondi al giro vale alzare di `delta` quel componente, qui."""
    track = track or gs.next_track
    if track is None or delta == 0:
        return 0.0
    chiave = _impronta(gs, team, part, delta, track, focus)
    val = _SEC.ritrova(chiave, gs)
    if val is not None:
        return val
    prima, dopo = _due_giri(gs, team, part, delta, track, focus)
    val = round(prima[0] - dopo[0], 4)
    _SEC.ricorda(chiave, gs, val)
    return val


def gain_domains(gs, team, part: str, delta: float, track=None, focus=None) -> dict:
    """Dove li guadagna: i secondi divisi per parte del giro."""
    track = track or gs.next_track
    if track is None or delta == 0:
        return {}
    prima, dopo = _due_giri(gs, team, part, delta, track, focus)
    return {d: round(prima[1].get(d, 0.0) - dopo[1].get(d, 0.0), 4)
            for d in prima[1]}


# Il giro "prima" dipende solo dalla macchina com'e' adesso e dal circuito: le
# squadre del computer lo rifacevano identico per ogni pezzo e ogni dominio che
# provavano, e dopo ogni gara erano centinaia di giri simulati per niente.
_BASE = _Memoria(600)
_ESCLUSI = ("setup", "setup_quality", "_setup_cost", "fuel_kg")


def _firma_auto(car) -> str:
    """Tutto quello della macchina che sposta il giro, tranne l'assetto (che si
    ritrova ogni volta) e la benzina (che si toglie)."""
    voci = []
    for k, v in sorted(vars(car).items()):
        if k in _ESCLUSI:
            continue
        if k == "parts":
            v = tuple((n, tuple(sorted(vars(pz).items()))) for n, pz in sorted(v.items()))
        elif isinstance(v, dict):
            v = tuple(sorted(v.items()))
        voci.append((k, v))
    return repr(voci)


def _due_giri(gs, team, part: str, delta: float, track, focus):
    """Il giro prima e dopo l'aggiornamento, con l'assetto ritrovato ogni volta."""
    from ..sim import pace
    cond = pace.nominal(track)
    grip = pace.surface_grip(cond)
    car = team.car
    p = car.parts[part]
    salva = (dict(car.setup), p.perf, p.focus, car.fuel_kg)
    car.fuel_kg = 0.0

    def misura():
        car.setup = car.optimal_setup(track, cond=cond)
        car.evaluate_setup(track, None, cond)
        d = track.telemetry(car, wet=cond.wet, grip=grip, rho=cond.rho,
                            bias=car.domain_bias)
        return d["tempo"] / car.apply_setup_effects(), d["domini"]

    chiave = (id(track), track.ref_time, getattr(track, "calibration", 1.0),
              hash(tuple(getattr(track, "domain_map", None) or ())), _firma_auto(car))
    prima = _BASE.ritrova(chiave, track)
    if prima is None:
        prima = misura()
        _BASE.ricorda(chiave, track, prima)
    p.perf = max(20.0, p.perf + delta)
    if focus is not None:
        p.focus = focus
    dopo = misura()
    car.setup, p.perf, p.focus, car.fuel_kg = salva
    return prima, dopo


def calendar_gain(gs, team, part: str, delta: float, focus=None, quante: int = 5) -> float:
    """Quanto vale in media sulle piste che restano da correre."""
    restano = gs.tracks[gs.round:] or gs.tracks
    passo = max(1, len(restano) // quante)
    scelte = restano[::passo][:quante]
    if not scelte:
        return 0.0
    return round(sum(gain_seconds(gs, team, part, delta, t, focus)
                     for t in scelte) / len(scelte), 3)


def best_focus(gs, team, part: str, delta: float, track=None) -> tuple:
    """Su quale dominio conviene disegnare questo pacchetto, e quanto rende.

    Non esiste il pezzo buono in assoluto: esiste quello disegnato per le curve
    che ci sono nelle piste che restano. Il reparto le prova tutte e dice
    quale rende di piu' da qui a fine campionato.
    """
    from ..model.car import DOMINI_PEZZO
    domini = list(DOMINI_PEZZO.get(part, {}).keys()) or ["lente", "veloci"]
    fuori = [(calendar_gain(gs, team, part, delta, d), d) for d in domini]
    fuori.sort(reverse=True)
    return fuori[0][1], fuori[0][0]


# --------------------------------------------------- funzionera' o no?
# Le bande di esito di un pacchetto, dalla piu' brutta alla migliore. La
# forbice del "fallito" comincia sotto zero: un aggiornamento che non correla
# peggiora la macchina finche' non si torna alla specifica vecchia.
BANDS = {
    "fallito":   (-0.30, 0.15),
    "sottotono": (0.35, 0.70),
    "in linea":  (0.85, 1.15),
    "oltre":     (1.25, 1.65),
}

# Con quali strumenti si valida ogni tipo di lavoro.
TOOLS = {
    "aero": (("windtunnel", 0.45), ("cfd", 0.32), ("aero_dept", 0.23)),
    "mech": (("design_office", 0.45), ("factory", 0.33), ("simulator", 0.22)),
    "pu":   (("factory", 0.60), ("design_office", 0.40)),
}


def _mix(part: str) -> dict:
    """Quanto quel componente e' aerodinamica, meccanica e power unit."""
    p = C.CAR_PARTS[part]
    tot = max(0.1, p["aero"] + p["mech"] + p["pu"])
    return {k: p[k] / tot for k in ("aero", "mech", "pu")}


def _n(v: float) -> float:
    """Porta un valore di reparto (45..95) sulla scala 0..1."""
    return max(0.0, min(1.0, (v - 45.0) / 50.0))


def _tool_score(team, mix: dict) -> float:
    """Gli strumenti con cui si valida, pesati per il tipo di componente.

    Il livello conta, ma anche l'eta': una galleria vecchia continua a dare
    numeri, solo che sono numeri di dieci anni fa.
    """
    from . import facilities
    tot = 0.0
    for area, share in mix.items():
        if share <= 0:
            continue
        val = 0.0
        for key, w in TOOLS[area]:
            lvl = float(team.facilities.get(key, 60.0))
            vecchia = max(0.0, facilities.age_of(team, key) - facilities.GRACE_SEASONS)
            val += w * lvl * (1.0 - min(0.18, 0.022 * vecchia))
        tot += share * val
    return tot


def project_confidence(gs, team, part: str, size: str) -> float:
    """Da 0 a 1: quanta fiducia il reparto puo' avere in questo pacchetto.

    Ci stanno dentro le persone, gli strumenti, le ore di galleria concesse dal
    regolamento, i chilometri di correlazione fatti in test e quanto la squadra
    ha capito la macchina di quest'anno. Un pacchetto grande e' piu' difficile
    di uno piccolo: si cambia di piu' e si sa di meno.
    """
    mix = _mix(part)
    reparti = (mix["aero"] * team.aero_strength + mix["mech"] * team.mech_strength
               + mix["pu"] * (team.pu_strength if team.works else 55.0))
    td = team._s("technical_director", "development")
    atr = max(0.0, min(1.0, (atr_factor(gs, team) - 0.60) / 0.65))
    c = (0.42 * _n(reparti) + 0.28 * _n(_tool_score(team, mix))
         + 0.16 * _n(td) + 0.14 * atr)
    c += 0.22 * max(0.0, min(1.0, team.correlation))
    c += 0.10 * max(0.0, min(1.0, team.car_understanding))
    # e quanto si sa di quel pezzo: i dati letti, non quelli raccolti
    from . import officina
    c += officina.bonus_dati(team, part)
    # le tecnologie della sede: ognuna aiuta i pezzi del suo mestiere
    c += mix["aero"] * team._tec("aero") + mix["mech"] * team._tec("mecc")
    c -= {"piccolo": 0.0, "medio": 0.06, "grande": 0.14}[size]
    return max(0.03, min(0.97, c))


def outcome_odds(conf: float, size: str) -> dict:
    """Con che probabilita' esce ognuna delle quattro bande."""
    fallito = {"piccolo": 0.10, "medio": 0.16, "grande": 0.26}[size] * (1.75 - 1.55 * conf)
    oltre = max(0.02, 0.44 * conf - 0.10)
    sotto = 0.36 * (1.25 - 0.65 * conf)
    linea = max(0.05, 1.0 - fallito - oltre - sotto)
    tot = fallito + sotto + linea + oltre
    return {"fallito": fallito / tot, "sottotono": sotto / tot,
            "in linea": linea / tot, "oltre": oltre / tot}


def roll_outcome(gs, odds: dict) -> str:
    r = gs.rng.random()
    acc = 0.0
    for band in ("fallito", "sottotono", "in linea", "oltre"):
        acc += odds[band]
        if r < acc:
            return band
    return "in linea"


def weakest_link(gs, team, part: str) -> str:
    """Cosa ci ha traditi, detto come lo direbbe un ingegnere."""
    mix = _mix(part)
    voci = [
        (_n(_tool_score(team, mix)),
         "la galleria e i modelli ci hanno raccontato una macchina che non esiste"),
        (0.30 + 0.70 * max(0.0, min(1.0, team.correlation)),
         "senza chilometri di correlazione si sviluppa alla cieca"),
        (_n(mix["aero"] * team.aero_strength + mix["mech"] * team.mech_strength
            + mix["pu"] * (team.pu_strength if team.works else 55.0)),
         "il reparto non era attrezzato per un salto del genere"),
        (max(0.0, min(1.0, (atr_factor(gs, team) - 0.60) / 0.65)),
         "con le ore di galleria che abbiamo non c'e' modo di validare tutto"),
        (0.30 + 0.70 * max(0.0, min(1.0, team.car_understanding)),
         "di questa macchina sappiamo ancora troppo poco"),
    ]
    return min(voci, key=lambda v: v[0])[1]



RACES_OF = {"piccolo": 1, "medio": 3, "grande": 6}

# Quanto un pacchetto rimette in discussione il lavoro d'assetto. Un fondo
# nuovo non e' un pezzo in piu' sulla stessa macchina: e' un'altra macchina, e
# quello che si sapeva su come farla funzionare vale meno di prima. Piu' grande
# e' il pacchetto, piu' c'e' da ritrovare.
UPSET = {"piccolo": 0.10, "medio": 0.26, "grande": 0.45}


def setup_upset(team, size: str) -> float:
    """Quota di conoscenza che il pacchetto manda in fumo, da 0 a 1.

    Chi ha simulatore e pista di proprieta' ritrova la finestra molto prima:
    e' li' che si fa il lavoro che altrimenti tocca fare il venerdi'.
    """
    sim = float(team.facilities.get("simulator", 60.0)) / 100.0
    pista = float(team.facilities.get("private_track", 0.0)) / 100.0
    return max(0.02, UPSET[size] * (1.15 - 0.30 * sim - 0.25 * pista))


# Quello che un pacchetto rimette in discussione non sparisce: si mette da
# parte. Il reparto sa ancora quali domande farsi - come si comporta in appoggio,
# dove va la finestra della gomma, che cosa risponde a un millimetro di ala - e
# deve solo tornare a rispondersele su una macchina che adesso e' un'altra. Per
# questo reimparare e' molto piu' veloce che imparare la prima volta: in due o
# tre gare si e' tornati dov'eravamo, ed e' quello che si vede in pista quando
# una squadra porta un fondo nuovo, va male un weekend e poi sparisce davanti.
RIENTRO_MEMORIA = 0.38     # quota della memoria che rientra a ogni gara


def _unsettle(team, quota: float) -> None:
    """Mette da parte conoscenza della vettura e dei circuiti."""
    perso = team.car_understanding * quota
    team.car_understanding = max(0.0, team.car_understanding - perso)
    # non e' buttata: e' in un cassetto, e si riapre in fretta
    team.car_memoria = min(1.0, team.car_memoria + perso)
    if team.setup_knowledge:
        team.setup_knowledge = {k: v * (1.0 - quota * 0.8)
                                for k, v in team.setup_knowledge.items()}


def rientra_conoscenza(team) -> None:
    """Una gara di lavoro sulla specifica nuova: la memoria torna a galla.

    Va chiamata una volta per gara. Il grosso rientra subito - il primo weekend
    con il pezzo addosso e' quello in cui si capisce la meta' di quello che
    c'era da capire - e la coda si chiude nel giro di un paio di appuntamenti.
    """
    if team.car_memoria <= 1e-4:
        team.car_memoria = 0.0
        return
    torna = team.car_memoria * RIENTRO_MEMORIA
    team.car_memoria -= torna
    team.car_understanding = min(1.0, team.car_understanding + torna)


# I pezzi che una fornitura unica toglie di mano alle squadre. Non sono
# scelti a caso: sono quelli che nel dibattito vero si propone di rendere
# standard, perche' costano tanto e differenziano poco.
PEZZI_STANDARD = ("brakes", "suspension", "gearbox")


def standard(gs, part: str) -> bool:
    """Questo pezzo lo fa un fornitore unico, e quindi non lo si sviluppa."""
    return bool(gs.regulations.get("standard_parts")) and part in PEZZI_STANDARD


def start_project(gs, team, part: str, size: str, focus: str = "",
                  disegno: dict | None = None, spunto: str = "") -> tuple:
    """Apre un pacchetto. Non si paga tutto subito: si paga gara per gara.

    `spunto` e' la squadra da cui viene l'idea, se ce n'e' una (vedi
    `osservazione`): puo' far rendere di piu' il pacchetto, o di meno.
    """
    if standard(gs, part):
        return False, (f"{C.CAR_PARTS[part]['label']} e' di fornitura unica: "
                       f"arriva uguale a tutti e non c'e' niente da sviluppare.")
    cost = cost_of_upgrade(gs, team, part, size)
    races = races_of(team, size)
    aperti = len(team.dev_projects) + sum(1 for t in team.spec_trials
                                          if t.state == "affinamento")
    from . import osservazione, tavolo
    aperti += tavolo.banchi_occupati(team)
    if aperti >= 3:
        return False, ("Il reparto e' saturo: fra progetti aperti e specifiche da "
                       "capire non c'e' un banco libero.")
    # le persone non si sdoppiano: quelle su un pacchetto non stanno su un altro
    liberi = free_people(team, part)
    if people_needed(size) > liberi:
        return False, (f"Servono {people_needed(size)} persone e il reparto ne ha "
                       f"{liberi} libere: o si assume, o si chiude un cantiere.")
    if team.cash < cost / races:
        return False, "Non c'e' liquidita' nemmeno per la prima tranche."
    if team.spent + cost > economy.cap_limit(gs, team):
        return False, "Il pacchetto intero non ci sta dentro il tetto di spesa."
    from ..model.car import DOMINI_PEZZO
    if focus and focus not in DOMINI_PEZZO.get(part, {}):
        focus = ""
    from . import officina
    from ..model import concetti as DIS
    disegno = DIS.pulito(part, disegno)
    officina.strada(gs, team)
    sperato = officina.attese(gs, team, part, size, disegno)
    pr = Project(part=part, label=f"{C.CAR_PARTS[part]['label']} - pacchetto {size}",
                 invested=0.0, budget=cost, races_left=races,
                 expected=sperato["guadagno"], confidence=sperato["fiducia"],
                 size=size, started_round=gs.round, focus=focus,
                 disegno=disegno, gare_totali=races)
    if spunto:
        k = osservazione.resa_spunto(gs, team, spunto, part)
        if k != 1.0:
            pr.expected = round(pr.expected * k, 2)
            pr.spunto = spunto
            osservazione.usa(gs, team, spunto, part)
    team.dev_projects.append(pr)
    # il conto dei pacchetti grossi dell'anno si tiene qui, che e' l'unico
    # punto da cui un cantiere si apre davvero: cosi' vale anche quando il
    # grande esce dalla scelta al margine invece che dal programma
    if size == "grande":
        team.grandi_stagione += 1
    from . import engineering
    dove = (f", disegnato per {engineering.NOMI_DOMINIO.get(focus, focus).lower()}"
            if focus else "")
    sec = calendar_gain(gs, team, part, pr.expected, focus or None)
    return True, (f"Progetto avviato: {pr.label}{dove}. In galleria vale +{pr.expected:.1f}, "
                  f"che su queste piste sono {sec:.3f} s al giro. Fiducia del reparto "
                  f"{pr.confidence*100:.0f}%, pronto in {races} gare.")


def deliver(gs, team, pr: Project) -> list:
    """Porta il pacchetto in pista e vede cosa succede davvero.

    L'esito non e' una monetina: e' la banda che esce dalla fiducia del
    reparto, e la fiducia dipende da chi ha disegnato il pezzo, con che
    strumenti l'ha validato e quanto quegli strumenti dicono la verita'.
    """
    nome = C.CAR_PARTS[pr.part]["label"]
    band = roll_outcome(gs, outcome_odds(pr.confidence, pr.size))
    lo, hi = BANDS[band]
    gain = pr.expected * gs.rng.uniform(lo, hi)
    # se in fabbrica c'e' gia' una specifica piu' avanti di quella in garage, il
    # pacchetto nuovo parte da li': il reparto non ridisegna due volte lo stesso
    # pezzo partendo da capo
    from . import kits
    prima = kits.best_perf(team, pr.part)
    nuova = max(40.0, prima + gain)
    team.upgrades_done += 1
    # dalla fabbrica non escono due esemplari: ne esce uno, e su quale macchina
    # va lo decide il muretto. Finche' non c'e' il secondo, le due monoposto
    # sono diverse
    vecchio = dict(team.car.parts[pr.part].disegno)
    kit = kits.add(gs, team, pr.part, nuova, prima, pr.size, pr.budget, focus=pr.focus,
                   disegno=pr.disegno)
    # del pezzo nuovo si sa meno che di quello vecchio, anche se gli somiglia
    if team.dati:
        from . import officina
        team.dati[pr.part] = round(officina.dati(team, pr.part) * officina.DATI_SPECIFICA, 4)
    if not team.is_player or team.auto_dev:
        kits.ai_fit(gs, team)
    # ogni pacchetto ha un suo carattere: c'e' quello che pianta la macchina e
    # quello che la fa girare di piu'. Non e' un dettaglio - decide a quale dei
    # due piloti sta bene
    carattere = round(_carattere(gs, pr.part), 2)
    team.car.balance = max(-1.0, min(1.0, team.car.balance + carattere * 0.35))
    log_upgrade(gs, team, pr, band, prima, nuova)
    # anche quando funziona, l'assetto va ritrovato: la macchina non e' piu'
    # quella su cui si erano presi i riferimenti
    quota = setup_upset(team, pr.size)
    _unsettle(team, quota)
    # ogni specifica nuova passa dalla verifica: quanto ha portato lo dicono i
    # cronometri, non la galleria, e finche' non ha girato non si sa
    # quanto vale davvero, in secondi, sulla pista dove si corre adesso e in
    # che parte del giro: e' quello che il reparto scrive sulla relazione
    secondi = gain_seconds(gs, team, pr.part, gain, gs.next_track, pr.focus or None)
    dove = gain_domains(gs, team, pr.part, gain, gs.next_track, pr.focus or None)
    team.spec_trials.append(Trial(
        part=pr.part, label=nome, old_perf=prima, expected=pr.expected,
        size=pr.size, cost=pr.budget, gain=round(gain, 2),
        carattere=carattere, band=band, new_perf=round(nuova, 2),
        focus=pr.focus, secondi=round(secondi, 3), old_disegno=vecchio,
        dove={k: round(v, 3) for k, v in dove.items()}))
    if not team.is_player:
        return []
    assetto = (" Ci vorranno un paio di sessioni per ritrovare la finestra "
               "d'assetto." if quota > 0.18 else "")
    quanti = "ci sono due esemplari" if kit.ready >= 2 else "c'e' un esemplare solo"
    return [f"{nome}: specifica nuova pronta, in fabbrica {quanti}. In galleria "
            f"prometteva +{pr.expected:.1f}, i banchi dicono {secondi:+.3f} s al giro "
            f"su {gs.next_track.name if gs.next_track else 'questa pista'}: "
            f"{spiega_dove(dove)}. Si monta dalla pagina della vettura, il verdetto "
            f"vero lo danno i cronometri.{assetto}"]


def spiega_dove(dove: dict, quante: int = 2) -> str:
    """Le parti del giro dove un pacchetto porta di piu', dette a parole."""
    from . import engineering
    voci = sorted(((v, k) for k, v in (dove or {}).items() if v > 0.002), reverse=True)
    if not voci:
        return "non si vede da nessuna parte"
    pezzi = [f"{engineering.NOMI_DOMINIO[k].lower()} {v:+.3f}" for v, k in voci[:quante]]
    return "guadagna soprattutto in " + ", ".join(pezzi)


# Da cosa dipende il carattere di un pacchetto: rifare l'ala anteriore o il
# fondo davanti fa girare la macchina, lavorare dietro la pianta.
CARATTERE_BASE = {
    "front_wing": 0.55, "floor": 0.20, "active_aero": 0.15, "brakes": 0.25,
    "rear_wing": -0.45, "suspension": -0.10, "chassis": 0.0, "gearbox": -0.15,
    "sidepods": 0.05, "cooling": 0.0,
}


def _carattere(gs, part: str) -> float:
    base = CARATTERE_BASE.get(part, 0.0)
    return max(-1.0, min(1.0, base + gs.rng.gauss(0.0, 0.28)))


# Cosa dice un pilota quando una specifica cambia qualcosa in una parte del
# giro: la prima frase e' quando va meglio, la seconda quando va peggio.
FRASI_DOMINIO = {
    "lente": ("nelle lente adesso gira",
              "nelle lente non gira piu', devo aspettarla"),
    "medie": ("nelle medie e' piu' precisa in inserimento",
              "nelle medie perdo l'anteriore a meta' curva"),
    "veloci": ("nelle veloci ha appoggio, si puo' tenere il piede giu'",
               "nelle veloci si muove e non mi da' confidenza"),
    "trazione": ("in uscita la mette a terra",
                 "in uscita pattina, devo aspettare per dare gas"),
    "frenata": ("in staccata e' piantata, si puo' ritardare",
                "in staccata si sbilancia, devo anticipare"),
    "rettilinei": ("scorre meglio in fondo al rettilineo",
                   "sui dritti sembra di avere il freno a mano"),
}


def driver_verdict(gs, team, tr: Trial, driver) -> tuple:
    """Cosa ne pensa un pilota della specifica nuova. Ritorna (indice, frase).

    L'indice va da -1 a +1: e' l'incontro fra come e' fatto il pacchetto e come
    guida lui. Una macchina che gira di piu' e' un regalo per chi stacca tardi
    e un problema per chi ha bisogno di sentirla piantata. Ma un pilota non
    parla solo di carattere: parla di dove la sente, curva per curva, ed e'
    quello che serve al reparto per capire se ha funzionato.
    """
    from . import driving
    attacco = driving.traits(driver)["attacco"]
    idx = max(-1.0, min(1.0, tr.carattere * (0.35 + 0.85 * attacco)))
    if idx > 0.35:
        frase = "ci si trova subito, dice che la macchina fa quello che le chiede"
    elif idx > 0.12:
        frase = "gli piace, anche se deve rifare un po' di riferimenti"
    elif idx > -0.12:
        frase = "non cambia niente per lui"
    elif idx > -0.35:
        frase = "fatica a fidarsi, chiede di rimetterla come prima dietro"
    else:
        frase = "non riesce a guidarla, dice che gli scappa via"
    # quanto sente davvero dipende anche da lui: chi sa raccontare la macchina
    # indovina il posto giusto, chi non lo sa dice solo che va o non va
    dove = tr.dove or {}
    if dove:
        forti = sorted(dove.items(), key=lambda kv: -abs(kv[1]))
        dom, val = forti[0]
        if abs(val) > 0.004:
            if driver.feedback < 70 and gs.rng.random() > driver.feedback / 100.0:
                dom, val = gs.rng.choice(forti[:3])       # sbaglia il posto
            buono, cattivo = FRASI_DOMINIO.get(dom, ("va meglio", "va peggio"))
            frase += "; " + (buono if val > 0 else cattivo)
    return round(idx, 2), frase


def log_upgrade(gs, team, pr, band: str, prima: float, dopo: float) -> None:
    """Scrive nel registro cosa e' stato portato in pista e come e' andata.

    Il numero di aggiornamenti fatti non dice niente: quello che conta e' se
    quello che il reparto prometteva si e' visto in pista. Qui restano
    entrambi, promessa e risultato, gara per gara.
    """
    team.upgrade_log.append({
        "stagione": gs.season,
        "gara": gs.round + 1,
        "gp": (gs.tracks[gs.round].gp if 0 <= gs.round < len(gs.tracks) else ""),
        "part": pr.part,
        "label": C.CAR_PARTS[pr.part]["label"],
        "size": pr.size,
        "costo": round(float(pr.budget), 2),
        "atteso": round(float(pr.expected), 2),
        "reso": round(float(dopo - prima), 2),
        "prima": round(float(prima), 2),
        "dopo": round(float(dopo), 2),
        "esito": band,
        "stato": "in verifica" if band == "fallito" else "chiuso",
    })
    if len(team.upgrade_log) > 120:
        del team.upgrade_log[:-120]


def _log_ultimo(team, part: str):
    """L'ultima riga di registro che riguarda un componente ancora in verifica."""
    for voce in reversed(team.upgrade_log):
        if voce.get("part") == part and voce.get("stato") == "in verifica":
            return voce
    return None


def _chiudi_log(team, tr, esito: str) -> None:
    """Aggiorna il registro quando una specifica dubbia trova una fine."""
    voce = _log_ultimo(team, tr.part)
    if voce is None:
        return
    voce["stato"] = "chiuso"
    voce["esito"] = esito
    voce["dopo"] = round(float(team.car.parts[tr.part].perf), 2)
    voce["reso"] = round(voce["dopo"] - float(voce.get("prima", 0.0)), 2)


# ------------------------------------------------- specifiche che non vanno
# Quante gare gli ingegneri restano dietro a una specifica che non convince
# prima di dire che non ne vengono a capo.
TRIAL_RACES = 4
# Rifare e rimontare la specifica vecchia: i disegni ci sono, i pezzi no.
REVERT_SHARE = 0.20
# Da un pacchetto nato male non si tira fuori tutto quello che prometteva:
# al massimo si recupera il buco e un po' di quello che c'era sotto, e solo
# se il reparto ha gli strumenti per capirlo davvero.
TRIAL_TARGET = 0.55
# Insistere non e' gratis: ogni gara di lavoro sopra una specifica dubbia si
# paga, e nel frattempo quel banco non progetta nient'altro.
TRIAL_UPKEEP = 0.06


def deficit(team, tr: Trial) -> float:
    """Quanto si sta perdendo adesso rispetto alla specifica in garage."""
    attuale = tr.new_perf if tr.new_perf else team.car.parts[tr.part].perf
    return round(attuale - tr.old_perf, 2)


def revert_spec(gs, team, tr: Trial) -> tuple:
    """Rimonta la specifica vecchia. Si recupera la macchina, non i soldi."""
    if tr not in team.spec_trials:
        return False, "Questa specifica non e' piu' in verifica."
    prezzo = round(tr.cost * REVERT_SHARE, 2)
    ok, why = economy.can_afford(team, prezzo, gs)
    if not ok:
        return False, why
    perso = deficit(team, tr)
    team.add_expense(f"Ritorno alla specifica precedente: {tr.label}", prezzo,
                     in_cap=True, category="sviluppo")
    from . import kits
    team.car.parts[tr.part].perf = tr.old_perf
    team.car.parts[tr.part].disegno = dict(tr.old_disegno or {})
    for k in list(team.kits or []):
        if k.part == tr.part:
            for d in list(k.fitted):
                kits.deltas(team, d).pop(k.part, None)
            team.kits.remove(k)
    # si torna indietro, ma la macchina cambia di nuovo: l'assetto ne risente
    _unsettle(team, setup_upset(team, tr.size) * 0.5)
    _chiudi_log(team, tr, "rimontata la vecchia")
    team.spec_trials.remove(tr)
    return True, (f"{tr.label}: rimontata la specifica precedente per {prezzo:.2f} M$. "
                  f"Recuperati {abs(perso):.1f} punti, persi i {tr.cost:.1f} M$ del "
                  f"pacchetto.")


def keep_spec(gs, team, tr: Trial) -> tuple:
    """Tiene la specifica nuova e ci mette il reparto sopra."""
    if tr not in team.spec_trials:
        return False, "Questa specifica non e' piu' in verifica."
    tr.state = "affinamento"
    tr.news = "il reparto ci lavora sopra"
    return True, (f"{tr.label}: la teniamo. Il reparto ha {TRIAL_RACES} gare per "
                  f"venirne a capo.")


def trial_ceiling(gs, team, tr: Trial) -> float:
    """Il massimo che si puo' tirare fuori da questa specifica.

    Non e' quello che prometteva: dipende da quanto il reparto e' in grado di
    capire perche' non funziona. Chi ha gli strumenti che dicono il vero ci
    arriva vicino, chi non li ha resta sotto la specifica vecchia comunque.
    """
    conf = project_confidence(gs, team, tr.part, tr.size)
    return tr.old_perf + tr.expected * TRIAL_TARGET * (0.25 + 0.75 * conf)


def _trial_step(gs, team, tr: Trial) -> str:
    """Una gara di lavoro su una specifica tenuta. Ritorna cosa e' successo."""
    part = team.car.parts[tr.part]
    # il banco che ci lavora si paga, che poi ne venga fuori qualcosa o no
    quota = round(tr.cost * TRIAL_UPKEEP, 3)
    if quota > 0:
        team.add_expense(f"Lavoro sulla specifica {tr.label}", quota, in_cap=True,
                         category="sviluppo")
    tetto = trial_ceiling(gs, team, tr)
    if part.perf >= tetto - 0.02:
        return ""
    # le stesse cose che servivano a progettarla servono a capirla
    conf = project_confidence(gs, team, tr.part, tr.size)
    if gs.rng.random() > 0.18 + 0.45 * conf:
        return ""
    passo = (tetto - part.perf) * gs.rng.uniform(0.20, 0.45)
    part.perf = part.perf + passo
    return f"{tr.label}: qualcosa si e' capito, +{passo:.1f}."


def check_trials(gs, team) -> list:
    """Fa passare una gara alle specifiche in verifica.

    Il verdetto non arriva dalla fabbrica ma dalla pista: dopo un weekend con
    la specifica addosso i dati parlano, e da li' si decide.
    """
    msgs = []
    for tr in list(team.spec_trials):
        tr.races += 1
        buco = deficit(team, tr)
        if tr.state == "in prova":
            # quanto ha portato davvero, sulla pista dove si e' appena corso
            sec = gain_seconds(gs, team, tr.part, buco, gs.next_track) if buco else 0.0
            tr.secondi = round(sec, 3)
            tr.dove = {k: round(v, 3) for k, v in
                       (gain_domains(gs, team, tr.part, buco, gs.next_track).items()
                        if buco else [])}
            quanto = f"{buco:+.1f} in prestazione, {sec:+.3f} s al giro"
            if buco < -0.05:
                why = weakest_link(gs, team, tr.part)
                tr.news = f"in pista va peggio della vecchia ({quanto}): {why}"
            elif buco < 0.15:
                why = weakest_link(gs, team, tr.part)
                tr.news = f"non ha cambiato niente rispetto alla vecchia: {why}"
            elif buco < tr.expected * 0.7:
                tr.news = (f"porta {quanto}, meno dei +{tr.expected:.1f} promessi: "
                           f"{spiega_dove(tr.dove)}")
            else:
                tr.news = f"porta {quanto} come prometteva: {spiega_dove(tr.dove)}"
            # il verdetto si da' una volta sola, e lo si da' sempre: anche
            # quando il pacchetto ha funzionato si vuole sapere quanto ha
            # portato e come l'hanno trovata i piloti
            funziona = buco >= 0.15
            if team.is_player and tr.races == 1:
                msgs.append(f"{tr.label}: {tr.news}.")
                for d in gs.lineup_of(team.id):
                    _idx, frase = driver_verdict(gs, team, tr, d)
                    msgs.append(f"   {d.short}: {frase}.")
                if not funziona:
                    msgs.append("   Da decidere: rimontare la specifica vecchia "
                                "o tenerla e lavorarci.")
            if funziona:
                # ha portato qualcosa: non c'e' niente da capire, il reparto
                # passa ad altro e il banco torna libero
                team.spec_trials.remove(tr)
                continue
            if not team.is_player:
                _ai_decide(gs, team, tr, buco)
            elif tr.races > TRIAL_RACES:
                # nessuna decisione e' comunque una decisione: si va avanti cosi'
                tr.state = "affinamento"
                tr.races = 1
                msgs.append(f"{tr.label}: non avendo deciso niente, il reparto ha "
                            f"continuato a lavorarci sopra.")
            continue
        # in affinamento: si prova a tirarne fuori qualcosa, gara dopo gara
        nota = _trial_step(gs, team, tr)
        if nota and team.is_player:
            msgs.append(nota)
        if tr.races >= TRIAL_RACES + 1:
            buco = deficit(team, tr)
            _chiudi_log(team, tr, "recuperata" if buco > 0.05 else
                        ("pareggiata" if buco > -0.05 else "mai capita"))
            team.spec_trials.remove(tr)
            if not team.is_player:
                continue
            if buco > 0.05:
                msgs.append(f"{tr.label}: alla fine ne siamo venuti a capo, "
                            f"{buco:+.1f} sulla specifica vecchia.")
            elif buco > -0.05:
                msgs.append(f"{tr.label}: recuperato quello che si era perso, "
                            f"ma il pacchetto non ha portato niente.")
            else:
                msgs.append(f"{tr.label}: non ne siamo venuti a capo. Restiamo "
                            f"{abs(buco):.1f} sotto la specifica vecchia, e ormai "
                            f"quei pezzi non si rifanno.")
    return msgs


def _ai_decide(gs, team, tr: Trial, buco: float) -> None:
    """Le scuderie del computer decidono da sole, come deciderebbe un muretto."""
    prezzo = tr.cost * REVERT_SHARE
    if buco < -0.25 and team.cash > prezzo * 3:
        revert_spec(gs, team, tr)
    else:
        keep_spec(gs, team, tr)


def advance_projects(gs, team) -> list:
    """Fa avanzare i progetti di una gara. Ritorna i messaggi generati."""
    msgs = []
    # quello che l'ultimo pacchetto aveva messo da parte torna a galla: e'
    # lavoro di una gara, e va contato una volta per gara come tutto il resto
    rientra_conoscenza(team)
    done = []
    for pr in team.dev_projects:
        slice_cost = pr.budget / max(1, pr.races_left + (1 if pr.invested == 0 else 0))
        slice_cost = min(slice_cost, pr.budget - pr.invested)
        if slice_cost > 0:
            team.add_expense(f"Sviluppo: {pr.label}", round(slice_cost, 3), in_cap=True,
                             category="sviluppo")
            pr.invested += slice_cost
        pr.races_left -= 1
        if pr.races_left <= 0:
            msgs.extend(deliver(gs, team, pr))
            done.append(pr)
    for pr in done:
        team.dev_projects.remove(pr)
    return msgs


def passive_development(gs, team, budget: float) -> None:
    """Il lavoro continuo del reparto, fra la vettura di oggi e il regolamento
    di domani.

    Sulla macchina di adesso rende poco in prestazione pura: sono affinamenti,
    non aggiornamenti. Quello che lascia davvero e' la conoscenza della
    vettura, che si vede il venerdi' quando si trova subito la finestra giusta
    invece di passarci tre sessioni.

    Sul regolamento che verra' vale il dilemma classico della Formula 1: ogni
    milione speso sul progetto dell'anno prossimo e' un milione che non finisce
    sulla macchina con cui si corre adesso. La Brawn 2009 nacque da una
    stagione buttata via; la McLaren 2013 dal non averlo fatto.
    """
    if budget <= 0:
        return
    team.add_expense("Lavoro di reparto", round(budget, 3), in_cap=True,
                     category="sviluppo")
    # Il budget del reparto si spartisce fra tre destinazioni, e sono tre cose
    # diverse: la macchina con cui si corre adesso, quella con cui si correra'
    # l'anno prossimo, e - quando all'orizzonte c'e' un cambio di regolamento -
    # il concetto del ciclo che verra'. Prima le ultime due erano lo stesso
    # cursore: chi voleva prepararsi al 2030 doveva per forza dirottare tutto
    # anche sulla macchina del 2027, e le due scelte non si potevano separare.
    # Adesso si', perche' non e' lo stesso lavoro: una e' evoluzione, l'altra
    # e' ricerca su regole che ancora non esistono.
    from . import nextcar
    era = next_era(gs)
    quote = quote_sviluppo(gs, team)
    totale = budget
    domani = totale * quote["anno"]
    ciclo = totale * quote["ciclo"]
    if domani > 0:
        nextcar.invest(gs, team, domani)
    if ciclo > 0 and era is not None:
        team.reg_prep += ciclo * team.dev_rate * prep_conversion(gs, team, era)
    budget = totale - domani - ciclo

    # quello che si capisce della macchina, e che finira' nell'assetto. Quanto
    # se ne capisce dipende anche da chi ci puo' pensare: un reparto con tutti
    # i banchi occupati dai pacchetti la macchina di adesso non la studia, la
    # subisce. E' il conto che si fa chi decide di non portare aggiornamenti -
    # non si guadagna niente sulla scheda tecnica, ma si arriva al venerdi'
    # sapendo dove mettere le mani
    passo = (UNDERSTANDING_RATE * budget * (0.45 + 0.55 * team.setup_strength / 100.0)
             * mani_libere(team))
    team.car_understanding = min(1.0, team.car_understanding
                                 + passo * (1.0 - team.car_understanding))

    # e il poco che si guadagna limando quello che c'e' gia'
    pts = dev_capacity(gs, team) * (budget / 2.5) * 0.55 * REFINE_YIELD
    alloc = team.resource_alloc or {}
    tot = sum(alloc.values()) or 1.0
    for part, share in alloc.items():
        if part not in team.car.parts:
            continue
        p = team.car.parts[part]
        reso = yield_factor(gs, p.perf, team) * 0.49
        p.perf = p.perf + pts * (share / tot) * reso * gs.rng.uniform(0.6, 1.4)


# Quanto del budget di reparto si puo' mandare lontano dalla macchina di
# adesso. Il tetto e' sulla somma: chi mette tutto sull'anno prossimo e sul
# ciclo nuovo corre la stagione in corso con quello che ha, e lo sa.
QUOTA_FUTURO_MAX = 0.90


def quote_sviluppo(gs, team) -> dict:
    """Come si spartisce il budget del reparto fra oggi, l'anno prossimo e il ciclo.

    Le tre quote sono quelle chieste, ridimensionate se insieme sforano: non
    si puo' dirottare piu' del novanta per cento, perche' una macchina in
    pista ci deve comunque andare. E la preparazione al ciclo vale zero
    finche' un ciclo nuovo non e' all'orizzonte: e' ricerca su regole che
    ancora non esistono, e senza le regole non c'e' niente su cui ricercare.
    """
    anno = max(0.0, float(team.next_reg_share))
    ciclo = max(0.0, float(team.next_cycle_share)) if next_era(gs) is not None else 0.0
    somma = anno + ciclo
    if somma > QUOTA_FUTURO_MAX:
        k = QUOTA_FUTURO_MAX / somma
        anno, ciclo = anno * k, ciclo * k
    return {"anno": round(anno, 4), "ciclo": round(ciclo, 4),
            "oggi": round(1.0 - anno - ciclo, 4)}


def budget_headroom(gs, team) -> float:
    """Quanto si puo' ancora spendere per gara restando dentro il cap."""
    races_left = max(1, len(gs.tracks) - gs.round)
    fixed = (team.staff_cost + team.facility_upkeep) / len(gs.tracks) + economy.TRAVEL_PER_RACE
    room = (economy.cap_limit(gs, team) - team.spent) / races_left - fixed
    return max(0.0, room)


def lucidita(team) -> float:
    """Quanto bene il reparto sceglie da solo, da 0.35 a 1.

    Non e' la stessa cosa lasciar fare a un direttore tecnico da novanta o a
    uno da sessanta: il primo apre il pacchetto giusto sulla parte giusta, il
    secondo ogni tanto insegue la cosa sbagliata. Delegare non e' gratis, e'
    esattamente affidarsi a quanto valgono le persone che si sono assunte.
    """
    td = team._s("technical_director", "development", 55.0)
    tp = team._s("team_principal", "management", 55.0)
    return max(0.30, min(1.0, 0.30 + 0.75 * _n(0.7 * td + 0.3 * tp)))


def run_department(gs, team) -> None:
    """Una gara di lavoro del reparto, deciso dal reparto stesso.

    E' la stessa testa che usano le scuderie del computer. Quando il giocatore
    delega, delega a questa - e quanto viene bene lo dice chi ha in squadra.
    """
    headroom = budget_headroom(gs, team)
    # quello che resta dopo i costi fissi e dopo quello gia' speso, diviso
    # per le gare che mancano: e' cosi' che si fa un budget, non guardando
    # quanto si ha in banca
    resta = economy.room_left(gs, team)
    gare_restanti = max(1, len(gs.tracks) - gs.round)
    # chi ha capitale in cassa non si ferma a quello che incassa: lo mette
    # sul tavolo, fino a dove arriva il tetto di spesa
    fame = economy.spending_appetite(gs, team)
    budget = min(resta / gare_restanti * (0.55 + 0.40 * fame),
                 headroom * (0.45 + 0.45 * fame))
    budget = max(0.0, budget * economy.spending_room(gs, team))
    # dove mettere le mani lo dicono gli ingegneri, e sono le stesse parole che
    # usano in riunione: se dicono "lavorerei su sospensioni e telaio", il
    # reparto apre il pacchetto li'. Un reparto lucido segue la lista, uno meno
    # lucido ogni tanto pesca piu' in basso
    from . import engineering
    q = lucidita(team)
    consigliate = [p for p in engineering.suggested_parts(gs, team, 3)
                   if p in team.car.parts and not standard(gs, p)]
    if not consigliate:
        liberi = {k: v for k, v in team.car.parts.items() if not standard(gs, k)}
        consigliate = [min(liberi.items(), key=lambda kv: kv[1].perf)[0]] if liberi else []
    if not consigliate:
        return
    weak = consigliate[0] if gs.rng.random() < q else gs.rng.choice(consigliate)
    # e anche il lavoro continuo segue la stessa linea, invece di un'idea sua
    alloc = engineering.suggested_allocation(gs, team)
    alloc[weak] = alloc.get(weak, 0.1) * (1.0 + 1.6 * q)
    if team.philosophy == "aero":
        for k in ("floor", "front_wing", "rear_wing", "active_aero"):
            alloc[k] = alloc.get(k, 0.1) * 1.25
    elif team.philosophy == "mechanical":
        for k in ("suspension", "chassis", "gearbox"):
            alloc[k] = alloc.get(k, 0.1) * 1.25
    elif team.philosophy == "powertrain":
        for k in ("cooling", "gearbox", "sidepods"):
            alloc[k] = alloc.get(k, 0.1) * 1.2
    team.next_reg_share, team.next_cycle_share = ai_quote_futuro(gs, team)
    if not team.next_car_brief:
        from . import nextcar
        nextcar.ai_brief(gs, team)
    team.resource_alloc = alloc
    passive_development(gs, team, budget)
    ai_start_package(gs, team, weak, headroom, economy.room_left(gs, team))


def ai_development(gs) -> None:
    """Sviluppo delle scuderie gestite dal computer.

    Come per il giocatore, il grosso passa dai pacchetti: il lavoro continuo
    prende solo la fetta che serve a tenere in piedi il reparto e a capire la
    macchina. Quanto in grande si osa dipende da quanto ci si fida dei propri
    strumenti: chi sa di non correlare porta pacchetti piccoli e sicuri.
    """
    for team in gs.teams.values():
        if team.is_player:
            continue
        run_department(gs, team)
        check_trials(gs, team)
        advance_projects(gs, team)


def _ai_focus(gs, team, part: str, size: str) -> str:
    """Su cosa lo fa disegnare una squadra del computer.

    Le squadre che sanno quello che fanno lo mandano dove rende di piu' sulle
    piste che restano; le altre seguono l'istinto del reparto e a volte
    sbagliano bersaglio.
    """
    q = lucidita(team)
    if gs.rng.random() > 0.35 + 0.6 * q:
        from ..model.car import DOMINI_PEZZO
        scelte = list(DOMINI_PEZZO.get(part, {}).keys())
        return gs.rng.choice(scelte) if scelte else ""
    focus, _ = best_focus(gs, team, part, expected_gain(gs, team, part, size))
    return focus


# Il pacchetto della stagione. Una stagione ha un ritmo, e non e' quello di chi
# ottimizza il rendimento per milione a ogni gara: il pacchetto vero e' uno, al
# massimo due, lo si mette in programma mesi prima, si mettono da parte i soldi
# e le persone, e lo si porta quando e' pronto. Tutto il resto e' lavoro
# incrementale. Senza questa distinzione una squadra che guarda solo il margine
# porta venti pacchetti piccoli all'anno e non fa mai un gradino - ed era
# esattamente quello che succedeva: in due stagioni intere, mezzo pacchetto
# grande a squadra.
MAJOR_DA_GARA = 2          # prima non si e' ancora pronti a portarlo
MAJOR_MIN_GARE = 6         # e dopo serve il tempo perche' arrivi
MAJOR_MASSIMO = 2          # due all'anno e' il tetto, e ci arriva solo chi puo'
MAJOR_SECONDO = 0.45       # e il secondo non prima di meta' stagione


def _major_stagionale(gs, team, part: str, gare_restanti: int, avanza: float) -> bool:
    """Prova a mettere in programma il pacchetto grosso dell'anno.

    Non lo si mette in concorrenza con un pacchetto piccolo, perche' non e' la
    stessa decisione: uno lo si fa per limare, l'altro per cambiare marcia. Ci
    arriva chi si fida dei propri strumenti - chi sa di non correlare porta
    pacchetti piccoli e sicuri, e fa bene: per lui il grande e' una scommessa
    su una galleria che gli racconta bugie.
    """
    if (team.grandi_stagione >= MAJOR_MASSIMO or gs.round < MAJOR_DA_GARA
            or gare_restanti < MAJOR_MIN_GARE):
        return False
    # il secondo non si accavalla al primo: si porta a meta' stagione, quando
    # il primo ha girato e ha detto se la strada era quella
    if team.grandi_stagione >= 1 and gs.round < len(gs.tracks) * MAJOR_SECONDO:
        return False
    costo = cost_of_upgrade(gs, team, part, "grande")
    if costo / RACES_OF["grande"] > team.cash * 0.5:
        return False
    # i soldi per il pacchetto dell'anno si mettono da parte, non si guarda
    # quello che avanza gara per gara: e' l'unica spesa che si programma
    impegnato = sum(max(0.0, x.budget - x.invested) for x in team.dev_projects)
    if impegnato + costo > max(costo, avanza * 1.15):
        return False
    # e ci si va solo se ci si crede: la fiducia del reparto e' la stessa che
    # decide se il pacchetto funzionera'
    conf = project_confidence(gs, team, part, "grande")
    if gs.rng.random() > conf * (0.55 + 0.45 * lucidita(team)):
        return False
    # e il conto si segna solo se il cantiere si apre davvero: se il reparto non
    # ha le persone libere il pacchetto dell'anno non e' stato speso, e' stato
    # rimandato
    from . import officina
    fatto, _ = start_project(gs, team, part, "grande",
                             _ai_focus(gs, team, part, "grande"),
                             officina.consiglia(gs, team, part, "grande"))
    return bool(fatto)


def ai_start_package(gs, team, weak: str, headroom: float, avanza: float = 0.0) -> None:
    """Decide se aprire un pacchetto e quanto grande farlo.

    `avanza` e' quello che resta della stagione dopo i costi fissi e dopo quello
    gia' speso: un pacchetto e' un impegno grosso e non lo si apre se non ci sta
    dentro, per quanto spazio ci sia nel tetto di spesa. Sono due vincoli
    diversi e servono tutti e due.
    """
    # due cantieri aperti alla volta: il terzo slot resta al giocatore, che se
    # lo puo' permettere solo tenendo il reparto sotto pressione
    if len(team.dev_projects) >= 2 or gs.rng.random() > 0.55:
        return
    # a fine stagione non si comincia piu' niente che non arrivi in tempo
    gare_restanti = len(gs.tracks) - gs.round
    from . import engineering
    altre = [p for p in engineering.suggested_parts(gs, team, 4)
             if p in team.car.parts] or list(team.car.parts)
    part = weak if gs.rng.random() < 0.65 else gs.rng.choice(altre)
    # il pacchetto della stagione viene prima di qualunque conto al margine
    if _major_stagionale(gs, team, part, gare_restanti, avanza):
        return
    scelte = []
    for size, gare in (("grande", 6), ("medio", 3), ("piccolo", 1)):
        if gare > gare_restanti:
            continue
        # i pacchetti grossi dell'anno sono contati, da qualunque parte
        # arrivi la decisione di farne uno
        if size == "grande" and team.grandi_stagione >= MAJOR_MASSIMO:
            continue
        costo = cost_of_upgrade(gs, team, part, size)
        if costo > headroom * gare * 0.9 or costo / gare > team.cash * 0.5:
            continue
        # quello che ci si e' gia' impegnati a pagare conta: un pacchetto per
        # volta ci sta sempre, tutti insieme no
        impegnato = sum(max(0.0, x.budget - x.invested) for x in team.dev_projects)
        tetto = avanza * (0.75 + 0.55 * economy.spending_appetite(gs, team))
        if impegnato + costo > max(3.0, tetto):
            continue                     # non ce lo possiamo permettere
        conf = project_confidence(gs, team, part, size)
        atteso = expected_gain(gs, team, part, size) * (
            1.0 - 1.3 * outcome_odds(conf, size)["fallito"])
        scelte.append((atteso / max(0.5, costo), size))
    if not scelte:
        return
    scelte.sort(reverse=True)
    # il migliore lo prende chi ci vede chiaro; gli altri ogni tanto sbagliano
    size = scelte[0][1] if (gs.rng.random() < lucidita(team) or len(scelte) == 1) \
        else gs.rng.choice(scelte)[1]
    from . import officina, osservazione
    start_project(gs, team, part, size, _ai_focus(gs, team, part, size),
                  officina.consiglia(gs, team, part, size),
                  osservazione.scegli_ia(gs, team, part))


def new_car_season(gs) -> None:
    """La macchina nuova e' un'altra macchina: quello che si era capito vale meno.

    Non si riparte da zero - il metodo di lavoro resta - ma la finestra di
    assetto va ritrovata, ed e' il motivo per cui a marzo tutti brancolano.
    """
    for team in gs.teams.values():
        team.car_understanding *= UNDERSTANDING_CARRY
        team.car_memoria = 0.0
        team.grandi_stagione = 0
        # le specifiche in verifica muoiono con la macchina su cui erano nate:
        # quello che si e' recuperato resta, il resto e' storia
        team.spec_trials = []
    # e i dati dell'anno scorso raccontano un'altra macchina
    from . import officina
    officina.invecchia(gs, officina.DATI_ANNO)


def technological_decay(gs) -> float:
    """Invecchia le vetture di tutti di una stagione.

    Non e' usura: e' il resto del mondo che va avanti. Restare fermi significa
    arretrare, ed e' quello che rende obbligatorio reinvestire.
    """
    lost = 0.0
    for team in gs.teams.values():
        for p in team.car.parts.values():
            # chi sta in alto fa piu' fatica a restarci: il fronte si muove
            step = TECH_DECAY * (0.60 + 0.60 * p.perf / reference_level(gs))
            new = max(40.0, p.perf - step)
            if team.is_player:
                lost += p.perf - new
            p.perf = new
    return lost / max(1, len(C.CAR_PARTS))


# Componenti che il regolamento consente di comprare dalla squadra maggiore:
# nella realta' sono cambio, sospensione posteriore e impianto frenante.
TRANSFERABLE = ("gearbox", "suspension", "brakes")


def sister_transfer(gs) -> list:
    """Le satellite montano i componenti trasferibili della sorella maggiore.

    Non e' un regalo: si comprano, e restano indietro di un passo rispetto
    all'originale. Ma per una squadra piccola vale piu' di quanto potrebbe
    progettare da sola.
    """
    msgs = []
    for team in gs.teams.values():
        parent = gs.teams.get(team.parent_team) if team.parent_team else None
        if parent is None or parent is team:
            continue
        for k in TRANSFERABLE:
            if k not in team.car.parts or k not in parent.car.parts:
                continue
            mio = team.car.parts[k]
            suo = parent.car.parts[k].perf * 0.97      # un passo indietro
            if suo > mio.perf:
                mio.perf = mio.perf + (suo - mio.perf) * 0.8
        if team.is_player:
            msgs.append(f"Dal gruppo {parent.short} arrivano cambio, sospensione "
                        f"posteriore e freni della stagione nuova.")
    return msgs


def ai_reg_share(gs, team) -> float:
    """Quanto il computer dirotta sull'anno prossimo.

    Una quota ci va sempre: la macchina del prossimo anno la si comincia
    mentre si corre con questa, e piu' la stagione va avanti piu' quella di
    adesso ha poco senso da migliorare. Poi c'e' il caso speciale del cambio
    di regolamento, dove la quota sale e chi non ha piu' niente da giocarsi
    stacca prima la spina - e' quello che fece la Brawn nel 2008.
    """
    # sempre un piede sull'anno prossimo, e il piede si appoggia sempre di piu'
    # mano a mano che la stagione finisce
    avanzamento = gs.round / max(1, len(gs.tracks))
    base = 0.08 + 0.30 * avanzamento
    # Il reset scatta a fine stagione, quindi l'ultimo anno utile per
    # prepararsi e' quello con left == 1: da li' in poi e' troppo tardi.
    left = seasons_to_reset(gs)
    if left is not None and left <= 3:
        base = max(base, {3: 0.10, 2: 0.25, 1: 0.60}.get(left, 0.0))
    standings = gs.constructor_standings()
    leader = standings[0].points if standings else 0.0
    pos = gs.position_of(team.id)
    in_lotta = pos <= 3 and team.points > leader * 0.60
    tardi = gs.round > len(gs.tracks) * 0.55
    if in_lotta:
        base *= 0.55                       # si difende il campionato in corso
    elif tardi and pos > 4:
        base = min(0.85, base + 0.25)      # niente da perdere: tutto sull'anno nuovo
    return base


def ai_quote_futuro(gs, team) -> tuple:
    """Quanto il computer manda sull'anno prossimo e quanto sul ciclo nuovo.

    Sono due decisioni diverse e si prendono con due teste diverse. Sull'anno
    prossimo si lavora sempre un po', e sempre di piu' mano a mano che la
    stagione in corso non ha piu' niente da dire. Sul ciclo si comincia
    quando lo si vede arrivare, e chi non ha piu' niente da giocarsi stacca
    prima la spina - e' quello che fece la Brawn nel 2008.
    """
    totale = ai_reg_share(gs, team)
    left = seasons_to_reset(gs)
    if left is None or next_era(gs) is None:
        return round(totale, 3), 0.0
    # piu' il ciclo e' vicino, piu' di quella quota va sul concetto nuovo
    # invece che su un'evoluzione che fra un anno non servira' a niente
    verso_ciclo = {1: 0.75, 2: 0.55, 3: 0.30}.get(left, 0.12)
    return round(totale * (1.0 - verso_ciclo), 3), round(totale * verso_ciclo, 3)


def regulation_reset(gs, strength: float, era: dict | None = None) -> list:
    """Un nuovo ciclo tecnico rimescola la griglia.

    Conta chi ci ha lavorato prima e quanto la squadra e' forte nell'area che
    il nuovo regolamento premia. Chi non ha preparato nulla il reset lo subisce
    invece di sfruttarlo.
    """
    vecchio = cycle_base(gs)
    # il riferimento sale di poco: la tecnologia avanza, ma una macchina nuova
    # non nasce mai al livello di una perfezionata per anni
    nuovo = vecchio + CYCLE_STEP * max(0.3, strength)
    gs.regulations["cycle_base"] = round(nuovo, 2)
    # si chiama a fine stagione: il ciclo comincia l'anno dopo, ed e' l'anno
    # in cui le prove collettive tornano lunghe
    gs.regulations["cycle_from"] = gs.season + 1

    preps = [t.reg_prep for t in gs.teams.values()]
    best_prep = max(preps) or 1.0
    avg_prep = (sum(preps) / len(preps)) or 1.0
    news = []
    for team in gs.teams.values():
        quality = (0.45 * team.aero_strength + 0.35 * team.mech_strength
                   + 0.20 * team.dev_rate * 60.0) / 100.0
        # preparazione rispetto agli altri: negativa se sotto la media
        rel = (team.reg_prep - avg_prep) / max(best_prep, 1e-6)
        prep_bonus = rel * 12.0 * strength
        # quanto ci si porta dietro del vantaggio accumulato nel ciclo che
        # finisce: chi ha preparato ne conserva molto di piu'
        carry = max(0.25, min(0.92, 0.72 - 0.34 * strength + 0.22 * rel))
        prima = sum(x.perf for x in team.car.parts.values()) / len(team.car.parts)
        for p in team.car.parts.values():
            sopra = p.perf - vecchio
            base = nuovo + sopra * carry
            bonus = (quality - 0.75) * 14.0 * strength
            p.perf = max(45.0, base + bonus + prep_bonus + gs.rng.gauss(0, 2.4))
            p.condition = 100.0
            # il concetto del ciclo vecchio non sopravvive alle regole nuove
            p.disegno = {}
        if team.is_player:
            dopo = sum(x.perf for x in team.car.parts.values()) / len(team.car.parts)
            news.append(f"Regolamento nuovo: la vettura riparte {prima - dopo:.1f} punti "
                        f"sotto quella che avevamo perfezionato in questi anni.")
            if rel > 0.25:
                news.append("Il lavoro sul nuovo regolamento paga: siamo fra i piu' pronti.")
            elif rel < -0.25:
                news.append("Ci siamo fatti sorprendere: altri avevano cominciato molto prima.")
        team.reg_prep = 0.0
        team.next_reg_share = 0.0
        team.next_cycle_share = 0.0
        # concetto nuovo, tutto da riscoprire: e' il caos del primo anno
        team.car_understanding *= 0.15
    from . import officina
    officina.invecchia(gs, officina.DATI_CICLO / officina.DATI_ANNO)
    for team in gs.teams.values():
        team.car.strada = {}          # e la strada buona e' un'altra
    return news
