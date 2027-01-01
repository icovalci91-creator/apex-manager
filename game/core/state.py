"""Stato della partita: costruzione del mondo, calendario, classifiche, salvataggi."""
from __future__ import annotations

import base64
import json
import random
import struct
import zlib
from dataclasses import asdict, dataclass, field, fields

from .. import config as C
from ..model.car import Car
from ..model.people import Driver, Staff, generate_staff
from ..model.team import Team
from ..model.track import Track
from .development import Project, Trial

ROLE_LEVEL_FROM_REP = {
    "technical_director": 1.00, "chief_designer": 0.95, "head_of_aero": 0.97,
    "head_of_powertrain": 0.93, "head_of_strategy": 0.96, "race_engineer": 0.92,
    "performance_engineer": 0.90, "chief_mechanic": 0.90, "head_of_scouting": 0.86,
    "team_principal": 1.02, "financial_director": 0.94,
}


def _load(name: str) -> dict:
    with open(C.DATA / name, encoding="utf-8") as f:
        return json.load(f)


def _rng_salvato(rng) -> list | None:
    """Il punto in cui e' arrivato il generatore della partita, per il salvataggio.

    Sono 624 parole da 32 bit e la posizione a cui si e' arrivati, piu' il
    secondo numero che random.gauss si tiene da parte. Scritte come numeri nel
    JSON farebbero sette kilobyte; impacchettate in byte e passate in base64
    sono meno della meta', e conta: nella versione web ogni salvataggio sta
    in localStorage, che ha poco posto.
    """
    if rng is None:
        return None
    versione, parole, gauss = rng.getstate()
    pacco = struct.pack(f"<{len(parole)}I", *parole)
    return [versione, base64.b64encode(pacco).decode("ascii"), gauss]


def _rimetti_rng(rng, salvato) -> None:
    """Riporta il generatore dove era quando si e' salvato.

    Un salvataggio di prima non ce l'ha, e allora il generatore resta com'e'
    uscito da new_game col seme: e' quello che succedeva sempre. Lo stesso se
    il dato non si legge, perche' una partita che non si apre per un numero
    casuale sarebbe un danno molto peggiore di una che prende un'altra strada.
    """
    if not salvato:
        return
    prima = rng.getstate()
    try:
        versione, testo, gauss = salvato
        pacco = base64.b64decode(testo, validate=True)
        parole = struct.unpack(f"<{len(pacco) // 4}I", pacco)
        rng.setstate((int(versione), parole, None if gauss is None else float(gauss)))
    except (TypeError, ValueError, OverflowError, struct.error):
        # setstate si prende il numero di gauss prima di guardare le parole:
        # un dato rotto a meta' lascerebbe un generatore che non e' piu' quello
        # del seme e nemmeno quello salvato. Si torna a quello del seme.
        rng.setstate(prima)


@dataclass
class RaceResult:
    track_id: str
    round: int
    season: int
    kind: str                      # "gp" | "sprint"
    order: list = field(default_factory=list)   # [{driver, team, pos, time, status, ...}]
    pole: str = ""
    fastest_lap: str = ""
    weather: str = "sereno"
    penalties: list = field(default_factory=list)


@dataclass
class GameState:
    season: int = 2026
    round: int = 0                 # indice della prossima gara
    phase: str = "preseason"       # preseason | season | offseason
    player_team: str = ""
    player_is_constructor: bool = True
    seed: int = 0
    race_distance: float = 1.0     # durata delle gare rispetto alla realta'
    editor_used: bool = False      # la partita e' stata toccata con l'editor
    nome_partita: str = ""         # il nome con cui si salva questa carriera
    difficolta: str = "normale"    # facile | normale | difficile (core.difficolta)
    guida: dict = field(default_factory=dict)      # la guida alla prima stagione (core.guida)
    ruolo: str = "entrambi"        # proprietario | principal | entrambi (core.ruoli)
    invenzioni: dict = field(default_factory=dict)  # divieti e umore della federazione
    mandato: bool = True           # da proprietario: soldi e sede li manda avanti la squadra
    accordo: dict = field(default_factory=dict)    # obiettivo e fiducia fra i due
    ricerca: dict = field(default_factory=dict)    # colloqui coi team principal (core.passaggio)
    persone: int = 2               # quale raccolta di persone vere c'e' dentro
    analisi: dict | None = None    # l'ultima gara giro per giro (sim.analisi.da_gara)
    test_inverno: dict = field(default_factory=dict)   # le prove collettive a meta' (sim.collettive)
    weekend: object = None         # il fine settimana aperto (sim.session.WeekendState)
    track_history: dict = field(default_factory=dict)   # albo d'oro per circuito
    nomine: dict = field(default_factory=dict)       # track_id -> mescole portate, se cambiate
    gomme: dict = field(default_factory=dict)        # la gamma di quest'anno e quella dopo (core.gomme_nuove)
    soste_viste: dict = field(default_factory=dict)  # track_id -> soste medie dell'ultima gara

    tracks: list = field(default_factory=list)
    candidates: list = field(default_factory=list)   # circuiti fuori calendario
    private_tracks: dict = field(default_factory=dict)  # piste di proprieta' delle squadre
    teams: dict = field(default_factory=dict)
    drivers: dict = field(default_factory=dict)
    free_agents: list = field(default_factory=list)
    free_staff: list = field(default_factory=list)
    regulations: dict = field(default_factory=dict)
    proposals: list = field(default_factory=list)
    history_data: dict = field(default_factory=dict)
    engine_makers: dict = field(default_factory=dict)
    campionati: dict = field(default_factory=dict)   # come e' finita ogni categoria
    results: list = field(default_factory=list)
    inbox: list = field(default_factory=list)
    season_history: list = field(default_factory=list)
    pending_votes: list = field(default_factory=list)
    rng: random.Random = None

    # ------------------------------------------------------------- creazione
    @classmethod
    def new_game(cls, team_id: str, constructor: bool = True, seed: int | None = None,
                 founding: dict | None = None) -> "GameState":
        """Comincia una carriera.

        Con `founding` non si prende in mano una squadra che c'e' gia': se ne
        mette in griglia una nuova, che paga per entrare e parte da niente.
        """
        seed = seed if seed is not None else random.randrange(1 << 30)
        gs = cls(player_team=team_id, player_is_constructor=constructor, seed=seed)
        gs.rng = random.Random(seed)

        tdata = _load("tracks.json")
        gs.tracks = [Track.from_dict(t) for t in tdata["tracks"]]
        # circuiti che non corrono ma potrebbero entrare in calendario
        gs.candidates = [Track.from_dict(t) for t in tdata.get("candidates", [])]
        # le piste di proprieta' stanno fuori dal calendario e fuori dai
        # candidati: non correranno mai un gran premio, servono per provare
        gs.private_tracks = {t["id"]: Track.from_dict(t) for t in tdata.get("private", [])}
        # e i circuiti di Formula E, che sono un campionato a parte: quelli
        # veri corrono da subito, quelli inventati entrano dalla stagione
        # scritta nei dati, cosi' il calendario non resta sempre lo stesso
        gs.fe_tracks = [Track.from_dict(t) for t in tdata.get("formulae", [])]
        gs.fe_debutti = {t["id"]: int(t.get("debutto", 0)) for t in tdata.get("formulae", [])}

        regs = _load("regulations.json")
        gs.regulations = regs["current"]
        gs.proposals = regs["proposals"]
        gs.history_data = regs["history"]
        gs.commission = regs["commission"]
        gs.season = gs.regulations.get("season", 2026)

        teamdata = _load("teams.json")
        gs.engine_makers = teamdata["engine_manufacturers"]
        # nei dati la parte ibrida e' un numero solo: qui diventa i due assi su
        # cui si lavora davvero, il recupero e la centralina
        from . import powertrain as _pt
        for _m in gs.engine_makers.values():
            _pt.prepara(_m)

        for td in teamdata["teams"]:
            engine = gs.engine_makers[td["engine"]]
            team = Team(
                id=td["id"], name=td["name"], short=td["short"], base=td["base"],
                colour=td["colour"], accent=td["accent"], founded=td["founded"],
                engine=td["engine"],
                works=(td.get("pu_status", "customer") == "works" if "pu_status" in td
                       else td["works"]),
                reputation=td["reputation"],
                budget_base=td["budget_base"], cash=td["cash"],
                facilities=dict(td["facilities"]), philosophy=td["philosophy"],
                titles=dict(td["titles"]),
                pu_status=td.get("pu_status", "works" if td["works"] else "customer"),
                proprieta=td.get("proprieta", "fondo"),
                owner_stats=td.get("owner_stats") or None,
                parent_team=td.get("parent_team", ""),
                pu_capable=td.get("pu_capable", True),
                pu_reason=td.get("pu_reason", ""),
                # da qui escono ore di galleria, premi e valore per gli sponsor:
                # senza, la prima stagione tratterebbe tutti come sesti
                last_position=td.get("last_position", 6),
                track_name=td.get("private_track_name", ""),
                track_id=td.get("private_track_id", ""),
                academy_name=td.get("academy_name", ""),
                heritage=bool(td.get("heritage", False)),
                marchio_casa=td.get("marchio_casa"), nome_modello=td.get("nome_titolo", ""), nome_dato=td["name"],
            )
            team.car = Car.build(td["car"], engine, gs.regulations)
            # la filosofia non e' una scritta sulla scheda: da' alla macchina
            # una forma, e quella forma decide dove va forte
            from .engineering import shape_car
            shape_car(team, 1.5)
            team.is_player = (td["id"] == team_id)
            team.engine_customer_cost = engine.get("cost_per_customer", 25.0)
            team.resource_alloc = {k: 1.0 / len(C.CAR_PARTS) for k in C.CAR_PARTS}
            team.set_clock(gs.season, 1, 0)
            # le strutture partono a meta' del periodo di grazia: nessuna e'
            # appena costruita, nessuna e' gia' da buttare
            from .facilities import GRACE_SEASONS
            team.facility_age = {k: GRACE_SEASONS * 0.5 for k in team.facilities}
            team.setup_knowledge = {}
            # l'organico dei reparti, tarato su quanto pesa l'organigramma
            from .departments import starting_workforce
            team.workforce = starting_workforce(team)
            team.hired_this_season = {}
            gs.teams[team.id] = team

        # la dodicesima squadra: non e' nei dati, la si fonda adesso
        if founding:
            from . import newteam
            founding = dict(founding)
            founding["id"] = team_id
            gs.founding = founding
            newteam.create(gs, founding)

        # ogni squadra ha il suo proprietario, con i suoi numeri: quelli scritti
        # nei dati se ci sono, se no pescati dal tipo di proprieta' e dal nome
        # che la squadra si porta dietro
        from . import proprieta as _pr
        for t in gs.teams.values():
            if not getattr(t, "owner_stats", None):
                t.owner_stats = _pr.genera(gs.rng, _pr.tipo_di(t), t.reputation)

        gs._vivai = {td["id"]: list(td.get("academy") or []) for td in teamdata["teams"]}
        ddata = _load("drivers.json")
        for d in ddata["drivers"]:
            drv = Driver.from_dict(d)
            gs.drivers[drv.id] = drv
            if drv.team in gs.teams:
                gs.teams[drv.team].drivers.append(drv.id)
        for d in ddata["free_agents"]:
            gs.free_agents.append(Driver.from_dict(d))

        # i ragazzi dei vivai esistenti passano dagli svincolati alla squadra
        # che li segue davvero: e' li' che stanno, non sul mercato libero
        for tid, ragazzi in getattr(gs, "_vivai", {}).items():
            squadra = gs.teams.get(tid)
            if squadra is None:
                continue
            for did in ragazzi:
                drv = next((x for x in gs.free_agents if x.id == did), None)
                if drv is None:
                    continue
                gs.free_agents.remove(drv)
                gs.drivers[drv.id] = drv
                drv.team = tid
                drv.seat = "academy"
                drv.salary = round(max(0.2, drv.salary * 0.35), 2)
                squadra.academy.append(drv.id)
        # un vivaio aperto non sta mai vuoto: chi non ha ragazzi noti ne ha
        # comunque di suoi, solo che non li conosce ancora nessuno
        from . import academy as _acc
        for squadra in gs.teams.values():
            if _acc.has(squadra) and len(squadra.academy) < 2:
                _acc.intake(gs, squadra, 2 - len(squadra.academy))
        # e ognuno si porta dietro il gradino da cui arriva: senza, la prima
        # stagione li schiererebbe tutti in Formula 2
        from . import serie as _serie
        for squadra in gs.teams.values():
            for did in squadra.academy:
                drv = gs.drivers.get(did)
                if drv is not None and not getattr(drv, "ultima_serie", ""):
                    drv.ultima_serie = _serie.seme_scala(gs, drv)
        # e dove correranno quest'anno: al primo giorno decide il responsabile,
        # poi il giocatore fa quello che vuole
        _serie.pianifica(gs)

        # e i due che accettano di salirci sopra: vanno presi fra gli svincolati
        # prima che il mercato e gli sponsor guardino chi c'e' in griglia
        if founding:
            from . import newteam
            newteam.first_lineup(gs, gs.teams[team_id])

        gs.sponsor_pool = _load("sponsors.json")["sponsors"]
        gs._calibrate_tracks()
        gs._build_staff()
        gs.sync_engines()

        # il giocatore puo' partire gia' col proprio reparto motori, fondarlo
        # subito, o restare cliente e decidere piu' avanti
        from . import powertrain
        pt = gs.teams[team_id]
        gs.pu_program = {"own": pt.works, "started": pt.works, "level": 0.0,
                         "invested": 0.0, "ready_season": gs.season}
        if constructor and not pt.works:
            ok, msg = powertrain.start_program(gs, pt)
            gs.push(msg if ok else
                    f"Reparto power unit non avviato: {msg} Si puo' fondare piu' avanti "
                    f"dalla pagina Power unit.", "tecnico")

        from . import sponsors
        sponsors.bootstrap(gs)

        # il riferimento del ciclo: dove sta la griglia adesso. Da qui si misura
        # quanto costa guadagnare ancora, e a ogni regolamento nuovo si rifa'
        pezzi = [p.perf for t in gs.teams.values() for p in t.car.parts.values()]
        gs.regulations["cycle_base"] = round(sum(pezzi) / max(1, len(pezzi)), 2)

        if founding:
            from . import newteam
            newteam.welcome(gs, pt)
            gs.push(f"{pt.name} entra in Formula 1. Stagione {gs.season}: si "
                    f"comincia da zero, e da ultimi.", "team")
        else:
            gs.push(f"Benvenuto alla guida di {pt.name}. Stagione {gs.season}: "
                    f"nuovo ciclo tecnico.", "team")
        from .setup import new_weekend
        new_weekend(gs)
        from . import gomme_nuove
        gomme_nuove.applica(gs)
        return gs

    def _restore_calendar(self, calendario, candidati) -> None:
        """Rimette il calendario com'era: le gare cambiano di stagione in stagione.

        I candidati tornano nell'ordine in cui erano, e con il mese con cui sono
        usciti. Non e' un dettaglio: a fine stagione chi entra si sceglie per
        offerta, e a pari offerta passa chi sta davanti; chi entra si mette in
        fila nel calendario dal suo mese. Rimessi nell'ordine e coi mesi dei
        dati, una partita ricaricata poteva prendere un'altra strada da quella
        salvata, e la pagina dei test elencava le piste in un altro ordine.
        """
        if not calendario:
            return
        tutti = {t.id: t for t in list(self.tracks) + list(self.candidates)}
        nuovi = []
        for voce in calendario:
            t = tutti.get(voce["id"])
            if t is None:
                continue
            t.contract_until = voce.get("contract_until", t.contract_until)
            t.fee = voce.get("fee", t.fee)
            t.month = voce.get("month", t.month)
            nuovi.append(t)
        if not nuovi:
            return
        self.tracks = nuovi
        presi = {t.id for t in nuovi}
        rimasti = []
        for voce in (candidati or []):
            t = tutti.get(voce["id"])
            if t is None or t.id in presi:
                continue
            t.contract_until = voce.get("contract_until", t.contract_until)
            t.fee = voce.get("fee", t.fee)
            t.month = voce.get("month", t.month)
            rimasti.append(t)
            presi.add(t.id)
        # un circuito arrivato nei dati dopo il salvataggio non sta in nessuno
        # dei due elenchi: aspetta fra i candidati, in coda
        rimasti += [t for k, t in tutti.items() if k not in presi]
        self.candidates = rimasti

    def _ref_car(self):
        """La vettura campione con cui si misurano i circuiti."""
        ref_spec = {k: 85.0 for k in C.CAR_PARTS}
        ref_engine = {"power": 90, "ers": 88, "recupero": 89, "software": 87,
                      "reliability": 86, "efficiency": 87}
        return Car.build(ref_spec, ref_engine, self.regulations)

    def _calibrate_tracks(self) -> None:
        """Allinea il modello di giro ai tempi reali usando una vettura di riferimento."""
        from . import taratura
        for tr in list(self.tracks) + list(self.candidates):
            # la stessa taratura di sempre, ma ricordata: non dipende dalla
            # partita, e rifarla a ogni salvataggio caricato costava secondi.
            # Una vettura di riferimento nuova per ogni circuito: la taratura
            # le cambia l'assetto, e il circuito dopo non deve ereditarlo
            taratura.calibra(tr, self._ref_car(), self.regulations)

    def refresh_tracks(self) -> None:
        """Rimisura i circuiti dopo un cambio di regolamento, senza ritararli.

        La taratura allinea il modello a pole vere del passato: quella non si
        tocca, se no una regola che rende le macchine piu' lente si cancella da
        sola. Quello che si rifa' e' il resto - dove si frena, quanta energia
        si riprende, dove si apre l'ala - perche' con una macchina diversa quei
        posti si spostano davvero.
        """
        ref = self._ref_car()
        for tr in list(self.tracks) + list(self.candidates):
            tr.rimisura(ref)

    def _build_staff(self) -> None:
        sdata = _load("staff.json")
        self.staff_roles = sdata["roles"]
        pool = sdata["name_pool"]
        named = {}
        for s in sdata["named_staff"]:
            st = Staff.from_dict(s)
            named.setdefault(st.team, []).append(st)

        for team in self.teams.values():
            have = named.get(team.id, [])
            team.staff.extend(have)
            level = 44.0 + team.reputation * 0.42
            for role, meta in self.staff_roles.items():
                slots = meta.get("slots", 1)
                existing = len([s for s in team.staff if s.role == role])
                lvl = level * ROLE_LEVEL_FROM_REP.get(role, 0.95)
                for i in range(slots - existing):
                    st = generate_staff(role, lvl, self.rng, pool, self.season, team.id)
                    team.staff.append(st)
            # assegna gli ingegneri di pista ai due piloti
            engs = team.roles("race_engineer")
            for i, drv_id in enumerate(team.drivers[:len(engs)]):
                engs[i].assigned_driver = drv_id

        for s in sdata["free_staff"]:
            self.free_staff.append(Staff.from_dict(s))
        # un mercato degli ingegneri vero: tanta gente onesta, qualcuno molto
        # bravo, e sempre almeno un paio di nomi per ogni ruolo
        ruoli = list(self.staff_roles.keys())
        for i in range(48):
            role = ruoli[i % len(ruoli)] if i < len(ruoli) * 2 else self.rng.choice(ruoli)
            lvl = self.rng.gauss(64.0, 8.5)
            if self.rng.random() < 0.12:
                lvl = self.rng.uniform(78.0, 88.0)      # il pezzo pregiato
            self.free_staff.append(generate_staff(role, max(46.0, min(90.0, lvl)),
                                                  self.rng, pool, self.season, None))

    # -------------------------------------------------------------- utility
    @property
    def player(self) -> Team:
        return self.teams[self.player_team]

    @property
    def next_track(self) -> Track | None:
        return self.tracks[self.round] if self.round < len(self.tracks) else None

    def team_of(self, driver_id: str) -> Team | None:
        d = self.drivers.get(driver_id)
        return self.teams.get(d.team) if d and d.team else None

    def drivers_of(self, team_id: str) -> list:
        return [self.drivers[d] for d in self.teams[team_id].drivers if d in self.drivers]

    def reserves_of(self, team_id: str) -> list:
        return [self.drivers[d] for d in self.teams[team_id].reserves if d in self.drivers]

    def lineup_of(self, team_id: str) -> list:
        """Chi scende in pista davvero.

        I titolari, con la riserva che prende il posto di chi sta scontando una
        squalifica: e' esattamente per questo che un terzo pilota lo tengono
        tutti, e prima di averlo si correva in uno solo.
        """
        t = self.teams[team_id]
        panchina = [self.drivers[d] for d in t.reserves
                    if d in self.drivers and self.drivers[d].banned_races <= 0]
        out = []
        for did in t.drivers:
            d = self.drivers.get(did)
            if d is None:
                continue
            if d.banned_races > 0:
                if panchina:
                    out.append(panchina.pop(0))
                continue
            out.append(d)
        return out

    def sync_engines(self) -> None:
        """Riaggancia ogni vettura al proprio motorista.

        Le vetture puntano al dizionario del motorista, non a una copia: cosi'
        lo sviluppo della power unit arriva anche a chi la compra da cliente.
        """
        from . import powertrain
        for t in self.teams.values():
            if t.car is not None and t.engine in self.engine_makers:
                t.car.engine = self.engine_makers[t.engine]
                t.car.pu_integration = powertrain.integration(self, t)
                t.engine_customer_cost = powertrain.supply_cost(self, t)

    def view_rng(self, *key) -> random.Random:
        """Generatore per le schermate, separato da quello della partita.

        Le pagine mostrano stime e anteprime che hanno bisogno di un po' di
        casualita', ma pescarla da `self.rng` significherebbe che guardare una
        schermata cambia gare, mercato e sviluppo. Questo e' deterministico
        per stagione e gara: stabile mentre lo guardi, diverso al prossimo
        weekend, e non tocca il corso della partita.
        """
        raw = "|".join(str(x) for x in (self.seed, self.season, self.round) + key)
        return random.Random(zlib.crc32(raw.encode()))

    def push(self, text: str, kind: str = "info") -> None:
        self.inbox.insert(0, {"season": self.season, "round": self.round, "kind": kind, "text": text})
        del self.inbox[80:]

    def points_table(self) -> list:
        return self.regulations["sporting"]["points"]

    # ---------------------------------------------------------- classifiche
    def driver_standings(self) -> list:
        # nel mondiale ci sono i titolari e chi ha corso al posto loro: un
        # terzo pilota che non e' mai salito in macchina non e' in classifica
        ds = [d for d in self.drivers.values()
              if d.team and (d.seat == "titolare" or d.points or d.races)]
        ds.sort(key=lambda d: (-d.points, -d.wins, -d.podiums))
        return ds

    def constructor_standings(self) -> list:
        ts = list(self.teams.values())
        ts.sort(key=lambda t: (-t.points, -t.wins, -t.podiums))
        return ts

    def position_of(self, team_id: str) -> int:
        for i, t in enumerate(self.constructor_standings(), 1):
            if t.id == team_id:
                return i
        return len(self.teams)

    # ------------------------------------------------------------ salvataggi
    def save(self, path) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False)

    @classmethod
    def load(cls, path) -> "GameState":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def to_dict(self) -> dict:
        return {
            "season": self.season, "round": self.round, "phase": self.phase,
            "player_team": self.player_team, "player_is_constructor": self.player_is_constructor,
            "seed": self.seed, "regulations": self.regulations,
            # il generatore a che punto e': senza, ogni partita ricaricata
            # ripescava dal seme gli stessi numeri del primo giorno di carriera
            "rng": _rng_salvato(self.rng),
            "editor_used": bool(getattr(self, "editor_used", False)),
            "nome_partita": self.nome_partita,
            "analisi": self.analisi,
            "difficolta": self.difficolta, "guida": self.guida,
            "ruolo": self.ruolo, "mandato": self.mandato, "invenzioni": self.invenzioni, "accordo": self.accordo,
            "ricerca": self.ricerca, "persone": self.persone,
            # il fine settimana a meta': senza, ricaricando dopo la sprint la si
            # rigiocava da capo e i punti si sommavano
            "weekend": self.weekend.to_dict() if self.weekend is not None else None,
            "test_inverno": self.test_inverno,
            "track_history": self.track_history,
            "nomine": self.nomine,
            "soste_viste": self.soste_viste,
            "gomme": self.gomme,
            "race_distance": self.race_distance,
            "founding": getattr(self, "founding", None),
            "pu_program": getattr(self, "pu_program", {}),
            "pu_specs": getattr(self, "pu_specs", {}),
            # il livello delle squadre di Formula E: vive fra una stagione e
            # l'altra, come tutto il resto del mondo intorno
            "fe_griglia": getattr(self, "fe_griglia", {}) or {},
            "fe_rose": getattr(self, "fe_rose", {}) or {},
            "fe_staff": [s.to_dict() for s in (getattr(self, "fe_staff", None) or [])],
            "fe_organico": getattr(self, "fe_organico", {}) or {},
            # i piloti veri di Formula E non ancora assegnati: senza salvarla,
            # a ogni ricarica il mercato ne rimetterebbe in palio di gia' usati
            "fe_pool_reale": getattr(self, "fe_pool_reale", None),
            # il campionato di Formula E in corso: campo partenti, calendario,
            # classifica e gare gia' corse. Senza questo, riaprendo il gioco a
            # meta' stagione il mondiale ricomincerebbe da zero
            "fe_stato": getattr(self, "fe_stato", None),
            # come e' finito l'ultimo mondiale elettrico, per i piloti e per le
            # squadre: lo sfoglia il mercato d'inverno, quando la classifica si
            # e' gia' azzerata, e ricaricando a quel punto non c'era piu'
            "fe_merito": getattr(self, "fe_merito", None),
            "fe_merito_squadre": getattr(self, "fe_merito_squadre", None),
            "wec_griglia": getattr(self, "wec_griglia", {}) or {},
            "wec_stato": getattr(self, "wec_stato", None),
            "calendar": [{"id": t.id, "contract_until": t.contract_until, "fee": t.fee,
                          "month": t.month} for t in self.tracks],
            "candidates": [{"id": t.id, "contract_until": t.contract_until, "fee": t.fee,
                            "month": t.month} for t in self.candidates],
            "engine_makers": self.engine_makers,
            # la classifica intera, non solo la testa: un nostro ragazzo che ha
            # chiuso ventesimo va ritrovato al ventesimo posto anche domani
            "campionati": {sid: {"stagione": c.stagione,
                                 "ordine": [[p.nome, round(p.forza, 2), p.squadra,
                                             p.driver_id, round(p.punti, 1), p.vittorie,
                                             p.podi, p.superlicenza]
                                            for p in c.ordine]}
                           for sid, c in (getattr(self, "campionati", None) or {}).items()},
            "inbox": self.inbox, "season_history": self.season_history,
            "results": [
                {"track_id": r.track_id, "round": r.round, "season": r.season, "kind": r.kind,
                 "order": r.order, "pole": r.pole, "fastest_lap": r.fastest_lap,
                 "weather": r.weather, "penalties": r.penalties}
                for r in self.results
            ],
            "drivers": {k: v.to_dict() for k, v in self.drivers.items()},
            "free_agents": [d.to_dict() for d in self.free_agents],
            "free_staff": [s.to_dict() for s in self.free_staff],
            "teams": {
                t.id: {
                    "cash": t.cash, "points": t.points, "wins": t.wins, "podiums": t.podiums,
                    "titles": dict(t.titles or {}),
                    "spent": t.spent, "capex_log": t.capex_log or {}, "austerity": t.austerity,
                    "track_id": t.track_id, "track_name": t.track_name,
                    "reputation": t.reputation, "facilities": t.facilities,
                    "entry_season": t.entry_season,
                    "facility_age": t.facility_age or {},
                    "tecnologie": t.tecnologie, "cantieri": t.cantieri or [],
                    "test_days_used": t.test_days_used,
                    "preseason_done": list(t.preseason_done or []), "correlation": t.correlation,
                    "setup_knowledge": t.setup_knowledge or {},
                    "setup_paper": t.setup_paper or {},
                    "setup_paper_track": t.setup_paper_track,
                    "sim_sessions": t.sim_sessions,
                    "car_understanding": t.car_understanding,
                    "car_memoria": t.car_memoria,
                    "grandi_stagione": t.grandi_stagione,
                    "workforce": t.workforce or {}, "pu_building": t.pu_building,
                    "hired_this_season": t.hired_this_season or {},
                    "drivers": t.drivers, "reserves": t.reserves,
                    "academy": t.academy, "academy_name": t.academy_name,
                    "fe_nome": t.fe_nome, "fe_ingegneri": t.fe_ingegneri,
                    "fe_dev_budget": t.fe_dev_budget,
                    "fe_costruttore": t.fe_costruttore,
                    "fe_costruttore_anno": t.fe_costruttore_anno, "fe_livello": t.fe_livello,
                    "fe_piloti": list(t.fe_piloti or []), "fe_punti": t.fe_punti,
                    "fe_posizione": t.fe_posizione, "fe_titoli": t.fe_titoli,
                    "fe_gara": t.fe_gara, "fe_gestione": t.fe_gestione,
                    "wec_nome": t.wec_nome, "wec_classe": t.wec_classe,
                    "wec_ingegneri": t.wec_ingegneri, "wec_livello": t.wec_livello,
                    "wec_dev_budget": t.wec_dev_budget,
                    "wec_piloti": list(t.wec_piloti or []),
                    "wec_punti": t.wec_punti, "wec_posizione": t.wec_posizione,
                    "wec_lemans": t.wec_lemans,
                    "fe_tecnica": t.fe_tecnica or {}, "wec_tecnica": t.wec_tecnica or {},
                    "fe_title": t.fe_title or {}, "wec_title": t.wec_title or {},
                    "nome": t.name, "nome_modello": t.nome_modello, "nome_dato": t.nome_dato,
                    "squadre": t.squadre or {},
                    "livrea": t.livrea or {}, "livrea_prima": t.livrea_prima or {},
                    "last_position": t.last_position,
                    "resource_alloc": t.resource_alloc, "upgrades_done": t.upgrades_done,
                    "upgrade_log": list(t.upgrade_log or [])[-120:],
                    "next_reg_share": t.next_reg_share,
                    "next_cycle_share": t.next_cycle_share, "reg_prep": t.reg_prep,
                    "arch_prog": t.arch_prog or {}, "arch_exp": t.arch_exp or {},
                    "next_car_brief": t.next_car_brief or {},
                    "next_car_work": t.next_car_work or {},
                    "ledger": t.ledger[-1500:],
                    "deals": [d.to_dict() for d in t.deals],
                    "cur_season": t.cur_season, "cur_month": t.cur_month,
                    "cur_round": t.cur_round,
                    "engine": t.engine, "works": t.works, "pu_status": t.pu_status,
                    "proprieta": t.proprieta,
                    "owner_stats": dict(t.owner_stats or {}),
                    "parent_team": t.parent_team,
                    "pu_partner_races": t.pu_partner_races,
                    "pu_partner_engine": t.pu_partner_engine,
                    "staff": [s.to_dict() for s in t.staff],
                    "dev_projects": [asdict(p) for p in t.dev_projects],
                    "spec_trials": [asdict(x) for x in t.spec_trials],
                    "car_parts": {k: {"perf": p.perf, "condition": p.condition,
                                      "focus": p.focus, "disegno": p.disegno}
                                  for k, p in t.car.parts.items()},
                    "setup": t.car.setup, "setups": t.setups or {},
                    "intesa": t.intesa or {}, "autorita": t.autorita,
                    "integrazione": t.integrazione, "tavolo": t.tavolo or {},
                    "tavolo_auto": t.tavolo_auto, "riunione": t.riunione or {},
                    "settimana": t.settimana or {}, "invenzioni": t.invenzioni or {},
                    "inventato": t.car.inventato,
                    "settimana_auto": t.settimana_auto,
                    "osservati": t.osservati or {}, "osserva_chi": t.osserva_chi,
                    "consegne": t.consegne,
                    "spunti_usati": list(t.spunti_usati or []),
                    "gomme_adatta": t.gomme_adatta,
                    "officina_auto": t.officina_auto, "dati": t.dati or {},
                    "dati_grezzi": t.dati_grezzi, "dati_priorita": t.dati_priorita,
                    "auto_dev": t.auto_dev, "auto_setup": t.auto_setup,
                    "vivaio_auto": t.vivaio_auto, "contratti_auto": t.contratti_auto,
                    "part_delta": t.part_delta or {},
                    "last_spec": t.last_spec or {},
                    "kits": [asdict(k) for k in (t.kits or [])],
                    "balance": t.car.balance, "strada": t.car.strada or {},
                } for t in self.teams.values()
            },
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GameState":
        # una squadra fondata dal giocatore non sta in teams.json: si rifonda
        # com'era e poi le si rimettono sopra i valori del salvataggio
        gs = cls.new_game(data["player_team"], data.get("player_is_constructor", True),
                          seed=data.get("seed"), founding=data.get("founding"))
        base_sprints = gs.regulations["sporting"].get("sprint_events")
        gs.season = data["season"]
        gs.round = data["round"]
        gs.phase = data["phase"]
        gs.race_distance = float(data.get("race_distance", 1.0))
        gs.editor_used = bool(data.get("editor_used", False))
        gs.nome_partita = str(data.get("nome_partita") or "")
        gs.track_history = dict(data.get("track_history") or {})
        campione = vars(gs._ref_car())
        gs.regulations = data["regulations"]
        # le piste le ha appena tarate new_game, col regolamento dei dati: se in
        # questa carriera se n'e' votato un altro che cambia la macchina, le
        # mappe del giro vanno rifatte come il giorno del voto, se no chi
        # ricarica corre con le staccate e l'energia di prima
        if vars(gs._ref_car()) != campione:
            gs.refresh_tracks()
        gs.pu_program = data.get("pu_program", {})
        gs.pu_specs = data.get("pu_specs", {})
        gs.fe_griglia = dict(data.get("fe_griglia") or {})
        gs.fe_rose = {k: list(v) for k, v in (data.get("fe_rose") or {}).items()}
        gs.fe_staff = [Staff.from_dict(x) for x in (data.get("fe_staff") or [])]
        gs.fe_organico = {k: int(v) for k, v in (data.get("fe_organico") or {}).items()}
        pool_reale = data.get("fe_pool_reale")
        gs.fe_pool_reale = [list(x) for x in pool_reale] if pool_reale is not None else None
        gs.fe_stato = data.get("fe_stato") or None
        gs.wec_griglia = dict(data.get("wec_griglia") or {})
        gs.wec_stato = data.get("wec_stato") or None
        # new_game non li crea: finche' la prima stagione elettrica non si
        # chiude non ci sono, e un salvataggio di prima resta cosi'
        for chiave in ("fe_merito", "fe_merito_squadre"):
            if data.get(chiave) is not None:
                setattr(gs, chiave, dict(data.get(chiave)))
        gs._restore_calendar(data.get("calendar"), data.get("candidates"))
        gs.engine_makers.update(data.get("engine_makers", {}))
        from . import powertrain as _pt
        for _m in gs.engine_makers.values():
            _pt.prepara(_m)
        from . import serie as _serie
        gs.campionati = {}
        for sid, c in (data.get("campionati") or {}).items():
            gs.campionati[sid] = _serie.Campionato(
                serie=sid, stagione=int(c.get("stagione", gs.season)),
                ordine=[_serie.Posto(nome=r[0], forza=r[1], squadra=r[2], driver_id=r[3],
                                     punti=r[4], vittorie=r[5], podi=r[6],
                                     superlicenza=r[7])
                        for r in c.get("ordine", [])])
        gs.inbox = data.get("inbox", [])
        gs.season_history = data.get("season_history", [])
        gs.results = [RaceResult(**r) for r in data.get("results", [])]

        gs.drivers = {k: Driver.from_dict(v) for k, v in data["drivers"].items()}
        # Uno svincolato resta nell'anagrafe generale, se non altro perche' i
        # risultati vecchi lo cercano li' per nome. Ricostruendolo due volte
        # pero' diventavano due persone diverse con lo stesso nome: si
        # rinnovava il contratto a una e sul mercato restava l'altra. Qui il
        # mercato punta alle stesse schede dell'anagrafe.
        gs.free_agents = [gs.drivers.get(d["id"]) or Driver.from_dict(d)
                          for d in data.get("free_agents", [])]
        gs.free_staff = [Staff.from_dict(s) for s in data.get("free_staff", [])]

        for tid, td in data["teams"].items():
            t = gs.teams[tid]
            t.cash = td["cash"]; t.points = td["points"]; t.wins = td["wins"]
            t.podiums = td["podiums"]; t.spent = td["spent"]; t.reputation = td["reputation"]
            # i mondiali vinti in carriera: un salvataggio di prima non li ha,
            # e restano quelli dei dati come allora
            if td.get("titles") is not None:
                t.titles = dict(td.get("titles"))
            t.entry_season = int(td.get("entry_season", 0) or 0)
            t.capex_log = dict(td.get("capex_log") or {})
            t.austerity = float(td.get("austerity", 0.0))
            t.track_id = td.get("track_id", t.track_id)
            t.track_name = td.get("track_name", t.track_name)
            t.facilities = td["facilities"]
            t.facility_age = dict(td.get("facility_age") or {})
            # chi ha cominciato prima trova quello che la sua sede fa supporre
            t.tecnologie = (None if td.get("tecnologie") is None else
                            {k: float(v) for k, v in td["tecnologie"].items()})
            t.cantieri = [dict(c) for c in (td.get("cantieri") or [])]
            t.test_days_used = td.get("test_days_used", 0)
            t.preseason_done = list(td.get("preseason_done") or [])
            t.correlation = td.get("correlation", 0.0)
            t.setup_knowledge = dict(td.get("setup_knowledge") or {})
            t.setup_paper = dict(td.get("setup_paper") or {})
            t.setup_paper_track = td.get("setup_paper_track", "")
            t.sim_sessions = td.get("sim_sessions", 0)
            t.car_understanding = td.get("car_understanding", 0.0)
            t.car_memoria = float(td.get("car_memoria", 0.0))
            t.grandi_stagione = int(td.get("grandi_stagione", 0))
            t.workforce = dict(td.get("workforce") or {})
            t.pu_building = bool(td.get("pu_building", False))
            t.hired_this_season = dict(td.get("hired_this_season") or {})
            if not t.workforce:
                from .departments import starting_workforce
                t.workforce = starting_workforce(t)
            t.drivers = td["drivers"]
            t.reserves = list(td.get("reserves") or [])
            t.academy = list(td.get("academy") or [])
            t.academy_name = td.get("academy_name", "")
            t.last_position = td["last_position"]; t.resource_alloc = td["resource_alloc"]
            t.upgrades_done = td.get("upgrades_done", 0)
            t.upgrade_log = list(td.get("upgrade_log") or [])
            t.next_reg_share = td.get("next_reg_share", 0.0)
            t.next_cycle_share = float(td.get("next_cycle_share", 0.0))
            from . import titoli
            from .sponsors import Deal
            t.deals = [Deal(**x) for x in td.get("deals", [])]
            # il nome ufficiale segue il title sponsor. Chi ha cominciato prima
            # non l'ha salvato: si rifa' da chi paga adesso
            if td.get("nome"):
                t.name = td.get("nome")
                t.nome_modello = td.get("nome_modello", "")
                t.nome_dato = td.get("nome_dato", "")
            else:
                titoli.battezza(gs, t, annuncia=False)
            # una partita cominciata prima delle livree che cambiano: si arriva
            # dove sarebbe arrivata da sola
            from . import livrea
            t.livrea = dict(td["livrea"]) if td.get("livrea") else (
                livrea.corso(gs.seed, t.id, gs.season) if "livrea" not in td else None)
            t.livrea_prima = dict(td.get("livrea_prima") or {}) or None
            t.ledger = list(td.get("ledger", []))
            t.cur_season = td.get("cur_season", gs.season)
            t.cur_month = td.get("cur_month", 1)
            t.cur_round = td.get("cur_round", 0)
            t.reg_prep = td.get("reg_prep", 0.0)
            t.arch_prog = dict(td.get("arch_prog") or {})
            t.arch_exp = dict(td.get("arch_exp") or {})
            t.next_car_brief = dict(td.get("next_car_brief") or {})
            t.next_car_work = dict(td.get("next_car_work") or {})
            t.engine = td.get("engine", t.engine); t.works = td.get("works", t.works)
            t.pu_status = td.get("pu_status", t.pu_status)
            t.proprieta = td.get("proprieta", t.proprieta)
            t.owner_stats = dict(td.get("owner_stats") or {}) or t.owner_stats
            t.parent_team = td.get("parent_team", t.parent_team)
            t.pu_partner_races = td.get("pu_partner_races", 0)
            t.pu_partner_engine = td.get("pu_partner_engine", "")
            t.car.engine = gs.engine_makers[t.engine]
            t.staff = [Staff.from_dict(s) for s in td["staff"]]
            campi = {f.name for f in fields(Project)}
            t.dev_projects = [Project(**{k: v for k, v in p.items() if k in campi})
                              for p in td.get("dev_projects", [])]
            campi = {f.name for f in fields(Trial)}
            t.spec_trials = [Trial(**{k: v for k, v in x.items() if k in campi})
                             for x in td.get("spec_trials", [])]
            for k, p in td["car_parts"].items():
                if k in t.car.parts:
                    t.car.parts[k].perf = p["perf"]
                    t.car.parts[k].condition = p["condition"]
                    t.car.parts[k].focus = p.get("focus", "")
                    t.car.parts[k].disegno = dict(p.get("disegno") or {})
            t.car.setup = td.get("setup", t.car.setup)
            t.car.balance = float(td.get("balance", 0.0))
            t.car.strada = {k: float(v) for k, v in (td.get("strada") or {}).items()}
            from .kits import Kit
            t.part_delta = {k: dict(v) for k, v in (td.get("part_delta") or {}).items()}
            t.last_spec = dict(td.get("last_spec") or {})
            campi_k = {f.name for f in fields(Kit)}
            t.kits = [Kit(**{k: v for k, v in x.items() if k in campi_k})
                      for x in (td.get("kits") or [])]
            t.auto_dev = bool(td.get("auto_dev", False))
            t.officina_auto = bool(td.get("officina_auto", False))
            t.intesa = {k: float(v) for k, v in (td.get("intesa") or {}).items()}
            t.autorita = float(td.get("autorita", 70.0))
            t.integrazione = td.get("integrazione")
            t.tavolo = dict(td.get("tavolo") or {})
            t.tavolo_auto = bool(td.get("tavolo_auto", False))
            t.riunione = dict(td.get("riunione") or {})
            t.settimana = dict(td.get("settimana") or {})
            t.invenzioni = dict(td.get("invenzioni") or {})
            t.car.inventato = {k: float(v) for k, v in (td.get("inventato") or {}).items()}
            t.settimana_auto = bool(td.get("settimana_auto", False))
            t.osservati = {k: float(v) for k, v in (td.get("osservati") or {}).items()}
            t.osserva_chi = str(td.get("osserva_chi") or "")
            t.consegne = int(td.get("consegne", 0))
            t.spunti_usati = list(td.get("spunti_usati") or [])
            t.gomme_adatta = float(td.get("gomme_adatta", 1.0))
            t.dati = {k: float(v) for k, v in (td.get("dati") or {}).items()}
            t.dati_grezzi = float(td.get("dati_grezzi", 0.0))
            t.dati_priorita = str(td.get("dati_priorita") or "")
            t.auto_setup = bool(td.get("auto_setup", True))
            t.vivaio_auto = bool(td.get("vivaio_auto", True))
            t.contratti_auto = bool(td.get("contratti_auto", True))
            # il programma di Formula E: e' un campionato a parte e si porta
            # dietro il suo stato, dagli ingegneri ai titoli vinti
            t.fe_nome = td.get("fe_nome", "")
            t.fe_title = dict(td.get("fe_title") or {})
            t.wec_title = dict(td.get("wec_title") or {})
            t.fe_ingegneri = int(td.get("fe_ingegneri", 0))
            t.fe_dev_budget = float(td.get("fe_dev_budget", 0.0))
            t.fe_costruttore = bool(td.get("fe_costruttore", False))
            t.fe_costruttore_anno = int(td.get("fe_costruttore_anno", 0))
            t.fe_livello = float(td.get("fe_livello", 0.0))
            t.fe_piloti = list(td.get("fe_piloti") or [])
            t.fe_punti = float(td.get("fe_punti", 0.0))
            t.fe_posizione = int(td.get("fe_posizione", 0))
            t.fe_titoli = int(td.get("fe_titoli", 0))
            t.fe_gara = int(td.get("fe_gara", 0))
            t.fe_gestione = float(td.get("fe_gestione", 0.0))
            t.wec_nome = td.get("wec_nome", "")
            t.wec_classe = td.get("wec_classe", "")
            t.wec_ingegneri = int(td.get("wec_ingegneri", 0))
            t.wec_dev_budget = float(td.get("wec_dev_budget", 0.0))
            t.wec_livello = float(td.get("wec_livello", 0.0))
            t.wec_piloti = list(td.get("wec_piloti") or [])
            t.wec_punti = float(td.get("wec_punti", 0.0))
            t.wec_posizione = int(td.get("wec_posizione", 0))
            t.wec_lemans = int(td.get("wec_lemans", 0))
            t.fe_tecnica = dict(td.get("fe_tecnica") or {})
            t.wec_tecnica = dict(td.get("wec_tecnica") or {})
            t.squadre = dict(td.get("squadre") or {})
            t.setups = {k: dict(v) for k, v in (td.get("setups") or {}).items()}

        gs.sync_engines()
        gs._sync_to_regulations(base_sprints)
        gs.analisi = data.get("analisi") or None
        # chi ha cominciato prima che ci fossero gioca al livello di sempre, e
        # la guida non gli compare
        gs.difficolta = str(data.get("difficolta") or "normale")
        gs.guida = dict(data.get("guida") or {})
        gs.ruolo = str(data.get("ruolo") or "entrambi")
        gs.mandato = bool(data.get("mandato", True))
        gs.invenzioni = dict(data.get("invenzioni") or {})
        # i programmi aperti prima che avessero un title sponsor loro lo
        # trovano gia' firmato: se no perderebbero un quarto delle entrate
        from . import titoli
        for tid, td in data["teams"].items():
            if "fe_title" not in td:
                titoli.riempi(gs, gs.teams[tid])
        gs.accordo = dict(data.get("accordo") or {})
        gs.ricerca = dict(data.get("ricerca") or {})
        gs.persone = 2
        if int(data.get("persone", 1)) < 2:
            gs._persone_nuove()
        gs.test_inverno = dict(data.get("test_inverno") or {})
        gs.nomine = {k: [int(x) for x in v] for k, v in (data.get("nomine") or {}).items()}
        gs.soste_viste = dict(data.get("soste_viste") or {})
        from . import gomme_nuove
        gs.gomme = gomme_nuove.carica(data.get("gomme"))
        gomme_nuove.applica(gs)
        if data.get("weekend"):
            from ..sim.session import WeekendState
            gs.weekend = WeekendState.from_dict(data["weekend"], gs)
        # per ultimo: tutto quello che c'e' sopra puo' pescare dal generatore,
        # e la partita deve ripartire esattamente dal punto in cui si e' salvata
        _rimetti_rng(gs.rng, data.get("rng"))
        return gs

    def _persone_nuove(self) -> None:
        """Le persone arrivate dopo che questa carriera era cominciata.

        Entrano solo quelle libere, e solo se non ci sono gia': gli uffici delle
        squadre restano com'erano. I piloti soltanto nel primo anno, perche' dopo
        i ragazzi di allora sono cresciuti e la griglia ha preso la sua strada.
        """
        anni = self.season - 2026
        noti = {s.name for t in self.teams.values() for s in t.staff}
        noti |= {s.name for s in self.free_staff}
        noti |= {s.name for s in (getattr(self, "fe_staff", None) or [])}
        for d in _load("staff.json")["free_staff"]:
            s = Staff.from_dict(d)
            if s.name in noti or s.age + anni > 72:
                continue
            s.age += anni
            s.contract_until += anni
            self.free_staff.append(s)
        if anni == 0:
            gia = {d.name for d in self.drivers.values()} | {d.name for d in self.free_agents}
            usati = set(self.drivers) | {d.id for d in self.free_agents}
            for d in _load("drivers.json")["free_agents"]:
                p = Driver.from_dict(d)
                if p.name not in gia and p.id not in usati:
                    self.free_agents.append(p)

    def _sync_to_regulations(self, base_sprints=None) -> None:
        """Riporta vetture e calendario in linea col regolamento caricato.

        Le vetture nascono dal regolamento di `data/`: senza questo passaggio
        ogni norma votata in Commissione (aero, peso, sprint) si perderebbe al
        primo caricamento.
        """
        aero = self.regulations.get("aero", {})
        for t in self.teams.values():
            t.car.reg_downforce_index = aero.get("downforce_index", t.car.reg_downforce_index)
            t.car.active_aero_allowed = aero.get("active_aero", t.car.active_aero_allowed)
            t.car.mass_base = float(self.regulations.get("min_weight_kg", t.car.mass_base))

        want = self.regulations["sporting"].get("sprint_events")
        if want is not None and base_sprints is not None and want != base_sprints:
            from . import rules
            rules._resync_sprints(self, want)
