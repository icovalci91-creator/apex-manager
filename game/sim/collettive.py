"""Le prove collettive di inizio anno, mezza giornata alla volta.

Sono organizzate come un fine settimana di gara - stessa pista, stessi
commissari, stesso tabellone - ma senza un vincitore. Ogni squadra ha una
macchina sola, i due piloti se la passano fra la mattina e il pomeriggio, e
ogni turno dura quattro ore. Nessuno e' li' per il tempo: si contano i giri, si
guarda se i numeri della galleria tornano e si scopre cosa si rompe.

E' anche la settimana in cui il tabellone mente di piu'. Quanta benzina c'e'
dentro lo sa solo chi la mette, e ognuno ne mette quanta gli fa comodo: chi
finisce primo il giovedi' non e' detto che lo sia in Australia.

Il turno e' quello di sim.hotlap, con lo stesso orologio e lo stesso traffico.
Qui cambia chi scende in pista, cosa ci va a fare e cosa si porta a casa.
"""
from __future__ import annotations

from ..core import driving, officina, testing
from . import pace
from .hotlap import LapSession
from .session import WeekendState
from .weekend import Weather

MINUTI = 240                 # la mattina e il pomeriggio durano quattro ore l'uno
MEZZE = ("MATTINA", "POMERIGGIO")

# Cosa si va a fare. `uscite` e' il foglio della mezza giornata (tipo, giri), e
# i quattro pesi dicono quanto rende ognuno: capire la macchina, far tornare i
# conti con la galleria, conoscere il circuito, rimettere a posto i pezzi.
PROGRAMMI = {
    "correlazione": {
        "label": "Sensori",
        "desc": "Giri a velocita' costante con i sensori addosso, per vedere se la "
                "galleria dice il vero. Pochi giri, ma gli aggiornamenti dell'anno "
                "partono da qui.",
        "uscite": (("controllo", 4), ("passo", 7), ("controllo", 5), ("passo", 7),
                   ("controllo", 5), ("passo", 8), ("passo", 8)),
        "capire": 0.85, "correlazione": 1.60, "circuito": 0.70, "pezzi": 0.0},
    "affidabilita": {
        "label": "Chilometri",
        "desc": "Una distanza di gara dietro l'altra. Se qualcosa si deve rompere, "
                "che si rompa adesso.",
        "uscite": (("controllo", 3), ("passo", 18), ("passo", 18), ("passo", 18),
                   ("passo", 16)),
        "capire": 1.10, "correlazione": 0.70, "circuito": 0.80, "pezzi": 1.0},
    "assetto": {
        "label": "Assetto",
        "desc": "Uscite corte e tante modifiche: si impara come risponde la macchina "
                "e il circuito resta in testa.",
        "uscite": (("controllo", 3), ("passo", 8), ("passo", 8), ("passo", 8),
                   ("passo", 8), ("passo", 8), ("qualifica", 1)),
        "capire": 1.15, "correlazione": 0.80, "circuito": 1.50, "pezzi": 0.0},
    "prestazione": {
        "label": "Giro secco",
        "desc": "Poca benzina e gomma morbida. Fa titolo sui giornali e da' fiducia "
                "ai piloti; di macchina se ne impara meno.",
        "uscite": (("controllo", 3), ("passo", 6), ("qualifica", 1), ("passo", 6),
                   ("qualifica", 1), ("passo", 8), ("qualifica", 1)),
        "capire": 0.80, "correlazione": 0.70, "circuito": 1.10, "pezzi": 0.0},
}

# Quanto lasciano tutte le prove collettive messe insieme, a chi le fa bene.
# Il totale non dipende da quanti giorni durano quell'anno: chi ne ha tre in
# piu' ha anche una macchina tutta da capire, e se no il programma lungo
# avrebbe regalato affidabilita' a tutta la griglia.
CAPIRE_TOTALE = 0.33
CORRELAZIONE_TOTALE = 0.21
DATI_TOTALE = 5.0            # weekend di dati raccolti in tutte le collettive
CIRCUITO_TURNO = 0.09        # del circuito, per mezza giornata
PEZZI_TURNO = 2.7            # punti di condizione, col programma dei chilometri
FIDUCIA_TURNO = 0.10

# Le rotture. Una macchina nuova si ferma piu' spesso di una di settembre, e
# quando si ferma si perde un pezzo di turno, a volte tutto quello che resta.
GUASTO_BASE = 1.30
RIPARAZIONE = (35.0, 170.0)  # minuti in garage
GUASTI = ("perdita idraulica", "problema al cambio", "noie alla parte elettrica",
          "temperature dell'acqua fuori controllo", "sensore della batteria",
          "crepa sul fondo", "pressione dell'olio")

# E quanta benzina si nasconde, in quota di giro: fino a un secondo e mezzo.
ZAVORRA = (0.000, 0.017)


# --------------------------------------------------------------- lo stato
def stato(gs) -> dict | None:
    """La sessione aperta, o None se quest'anno non c'e' piu' niente da fare.

    Vive dentro la partita ed e' fatta di numeri e scritte, cosi' si puo'
    chiudere il gioco a meta' della seconda giornata e riprendere da li'.
    """
    idx = testing.prossima_collettiva(gs)
    if idx is None:
        return None
    st = gs.test_inverno or {}
    if st.get("stagione") != gs.season or st.get("indice") != idx:
        st = {"stagione": gs.season, "indice": idx, "turno": 0, "giri": {},
              "tempi": {}, "fermi": {}, "pagato": False, "note": []}
        gs.test_inverno = st
    return st


def sessione(gs) -> dict:
    return testing.preseason_sessions(gs)[stato(gs)["indice"]]


def turni_totali(gs) -> int:
    return sessione(gs)["days"] * 2


def nome_turno(turno: int) -> str:
    return f"GIORNO {turno // 2 + 1} - {MEZZE[turno % 2]}"


def _chi_gioca(gs, st) -> list:
    """Le squadre che questa sessione non l'hanno gia' messa in cassaforte.

    Conta per le partite salvate prima: li' il computer le prove le faceva
    tutte insieme a dicembre, e rifargliele le conterebbe due volte.
    """
    return [t for t in gs.teams.values() if not testing.preseason_done(t, st["indice"])]


def pilota_di(gs, team, turno: int, scelto: str = ""):
    """Chi sale: i due titolari si alternano, e il giorno dopo si scambiano."""
    piloti = list(gs.lineup_of(team.id))
    if not piloti:
        return None
    voluto = next((d for d in piloti if d.id == scelto), None)
    return voluto or piloti[(turno + turno // 2) % len(piloti)]


# --------------------------------------------------------------- il turno
class TurnoTest(LapSession):
    """Mezza giornata di prove: una macchina a squadra e quattro ore davanti."""

    def __init__(self, gs, programma: str = "affidabilita", pilota: str = ""):
        self.st = stato(gs)
        self.ses = sessione(gs)
        self.numero = int(self.st["turno"])
        if not self.st.get("pagato"):
            _paga(gs, self.st, self.ses)
        self.in_gioco = {t.id for t in _chi_gioca(gs, self.st)}
        self.piani, self.zavorra, self.al_volante = {}, {}, {}
        for t in gs.teams.values():
            nostro = t.is_player
            d = pilota_di(gs, t, self.numero, pilota if nostro else "")
            if d is not None:
                self.al_volante[t.id] = d.id
            self.piani[t.id] = (programma if nostro and programma in PROGRAMMI
                                else _programma_ai(gs, self.numero, turni_totali(gs)))
            # chi cerca il tempo la benzina non la nasconde
            z = gs.rng.uniform(*ZAVORRA)
            self.zavorra[t.id] = z * (0.35 if self.piani[t.id] == "prestazione" else 1.0)
        self.giri = {}
        self.attesi = {}
        self.guasti = []             # [quando si ferma, quando riparte, entrante, cosa]
        pista = self.ses["track"]
        meteo = Weather.generate(pista, gs.rng)
        ws = WeekendState(track=pista, weather=meteo)
        # la pista si gomma giorno dopo giorno, come in un fine settimana
        ws.rubber = min(pace.PISTA_GOMMATA, ws.rubber + 0.004 * self.numero)
        super().__init__(gs, ws, "prove")

    def _schiera(self, entranti: list) -> list:
        return [e for e in entranti if self.al_volante.get(e.team_id) == e.driver_id]

    def _turni(self, kind: str) -> tuple:
        return ((nome_turno(self.numero), MINUTI, 0, None),)

    def _piano_base(self, e) -> list:
        """Il foglio della mezza giornata, coi lunghi che ognuno taglia a modo suo."""
        fuori = []
        for tipo, giri in PROGRAMMI[self.piani[e.team_id]]["uscite"]:
            if tipo == "passo":
                giri = max(4, int(round(giri * self.gs.rng.uniform(0.85, 1.15))))
            fuori.append((tipo, giri))
        return fuori

    def _piano_prove(self, e) -> list:
        corse = super()._piano_prove(e)
        self.attesi[e.team_id] = sum(c.giri + 2 for c in corse)
        rng = self.gs.rng
        # si rompe chi ha una macchina fragile, e di piu' nei primi giorni
        fresco = 1.0 + 0.5 / (1.0 + self.numero)
        if rng.random() < (1.0 - e.reliability) * GUASTO_BASE * fresco:
            quando = rng.uniform(0.05, 0.95) * self.durata
            riparte = quando + rng.uniform(*RIPARAZIONE) * 60.0
            self.guasti.append([quando, riparte, e, rng.choice(GUASTI)])
            corse = [c for c in corse if c.t_uscita < quando or c.t_uscita >= riparte]
        return corse

    def _tempo_di(self, e, tipo: str, mescola: str, nuovo: bool) -> float:
        t = super()._tempo_di(e, tipo, mescola, nuovo)
        return t * (1.0 + self.zavorra.get(e.team_id, 0.0))

    def update(self, dt: float) -> None:
        super().update(dt)
        for g in self.guasti:
            if g[0] is not None and self.t >= g[0]:
                quanto = min(g[1], self.durata) - g[0]
                g[0] = None
                self.log(f"{g[2].name} si ferma: {g[3]}, {quanto / 60.0:.0f} minuti "
                         f"in garage", "warn")
                self.radio_say(g[2], f"Mi fermo. {g[3].capitalize()}.", "pilota")

    def _chiudi_giro(self, p, c) -> None:
        super()._chiudi_giro(p, c)
        self.giri[p.e.team_id] = self.giri.get(p.e.team_id, 0) + 1

    def _dopo_corsa(self, p) -> None:
        # il giro di uscita e quello di rientro sono chilometri anche loro
        self.giri[p.e.team_id] = self.giri.get(p.e.team_id, 0) + 2

    # ----------------------------------------------------------- cosa resta
    def applica(self) -> list:
        """Chiude la mezza giornata: tabellone, e quello che ognuno ha imparato."""
        if self.applicata:
            return []
        self.applicata = True
        gs, st = self.gs, self.st
        for p in self.piste.values():
            tid = p.e.team_id
            st["giri"][tid] = int(st["giri"].get(tid, 0)) + self.giri.get(tid, 0)
            prima = st["tempi"].get(tid)
            if p.tempo > 0 and (not prima or p.tempo < prima["t"]):
                st["tempi"][tid] = {"t": round(p.tempo, 3), "pilota": p.e.driver_id,
                                    "turno": self.numero}
        for g in self.guasti:
            tid = g[2].team_id
            st["fermi"][tid] = int(st["fermi"].get(tid, 0)) + 1
        note = []
        for t in gs.teams.values():
            if t.id in self.in_gioco:
                riga = self._impara(t)
                if t.is_player:
                    note.append(riga)
        st["note"] = (note + list(st.get("note") or []))[:12]
        st["turno"] = self.numero + 1
        if st["turno"] >= turni_totali(gs):
            _chiudi(gs, st, self.ses)
        return note

    def _impara(self, team) -> str:
        gs = self.gs
        prog = PROGRAMMI[self.piani[team.id]]
        fatti, attesi = self.giri.get(team.id, 0), max(1, self.attesi.get(team.id, 1))
        # chi si ferma impara meno, ma una mattina in garage qualcosa insegna
        quota = 0.15 + 0.85 * min(1.0, fatti / attesi)
        pilota = gs.drivers.get(self.al_volante.get(team.id, ""))
        fb = pilota.feedback if pilota is not None else 60.0
        quale = 0.55 + 0.45 * (0.75 * team.setup_strength + 0.25 * fb) / 100.0
        parte = quota * quale / (2.0 * testing.giornate_collettive(gs))
        prima = (team.car_understanding, team.correlation)
        team.car_understanding = min(1.0, team.car_understanding
                                     + CAPIRE_TOTALE * prog["capire"] * parte)
        team.correlation = max(team.correlation,
                               min(testing.CORRELAZIONE_MAX, team.correlation
                                   + CORRELAZIONE_TOTALE * prog["correlazione"] * parte))
        if team.setup_knowledge is None:
            team.setup_knowledge = {}
        tid = self.track.id
        sapere = float(team.setup_knowledge.get(tid, 0.0))
        team.setup_knowledge[tid] = min(1.0, sapere + CIRCUITO_TURNO * prog["circuito"]
                                        * quota * (1.0 - 0.6 * sapere))
        # e i dati, che adesso qualcuno deve mettersi a leggere: prima della
        # stagione gli analisti non hanno altro da fare
        officina.raccogli(team, DATI_TOTALE * prog["correlazione"] * parte)
        officina.analizza(gs, team)
        if prog["pezzi"]:
            for p in team.car.parts.values():
                p.condition = min(100.0, p.condition + PEZZI_TURNO * prog["pezzi"] * quota)
        if pilota is not None:
            driving.settle_confidence(gs, team, pilota, self.track,
                                      FIDUCIA_TURNO * quota
                                      * (1.8 if prog is PROGRAMMI["prestazione"] else 1.0))
        fermo = next((g[3] for g in self.guasti if g[2].team_id == team.id), "")
        return (f"{nome_turno(self.numero).capitalize()}, "
                f"{pilota.short if pilota else 'nessuno'}, {prog['label'].lower()}: "
                f"{fatti} giri" + (f", fermo per {fermo}" if fermo else "")
                + f". Vettura capita +{(team.car_understanding - prima[0]) * 100:.1f}%, "
                  f"correlazione +{(team.correlation - prima[1]) * 100:.1f}%.")


def _programma_ai(gs, turno: int, totali: int) -> str:
    """Prima i sensori e i chilometri, il giro secco solo verso la fine."""
    dove = turno / max(1, totali - 1)
    pesi = {"correlazione": 1.3 - 0.9 * dove, "affidabilita": 1.0,
            "assetto": 0.4 + 0.5 * dove, "prestazione": max(0.0, dove - 0.45) * 1.6}
    return gs.rng.choices(list(pesi), weights=list(pesi.values()))[0]


def _paga(gs, st, ses) -> None:
    """La trasferta si paga quando ci si va, e non si rinuncia per la cassa.

    Alle collettive non si manca perche' mancano tre milioni: si taglia da
    un'altra parte. E' il motivo per cui ci sono sempre tutti.
    """
    for t in _chi_gioca(gs, st):
        t.add_expense(f"Prove collettive a {ses['track'].name}",
                      testing.preseason_cost(gs, t, ses, st["indice"]),
                      in_cap=True, category="sviluppo")
    st["pagato"] = True


def _chiudi(gs, st, ses) -> None:
    for t in _chi_gioca(gs, st):
        if t.preseason_done is None:
            t.preseason_done = []
        t.preseason_done.append(st["indice"])
    noi = gs.player
    righe = classifica(gs, st)
    posto = next((i for i, r in enumerate(righe, 1) if r["team"].id == noi.id), 0)
    giri = sorted(righe, key=lambda r: -r["giri"])
    posto_g = next((i for i, r in enumerate(giri, 1) if r["team"].id == noi.id), 0)
    st["finita"] = True
    gs.push(f"Prove collettive a {ses['track'].name}: {st['giri'].get(noi.id, 0)} giri "
            f"({posto_g}i per distanza), {posto}o tempo. Vettura capita al "
            f"{noi.car_understanding * 100:.0f}%, correlazione al "
            f"{noi.correlation * 100:.0f}%.", "tecnico")


def classifica(gs, st=None) -> list:
    """Il tabellone della sessione: il meglio di ognuno, i giri e le soste forzate."""
    st = st or gs.test_inverno or {}
    out = []
    for t in gs.teams.values():
        v = (st.get("tempi") or {}).get(t.id) or {}
        out.append({"team": t, "t": float(v.get("t", 0.0)),
                    "pilota": gs.drivers.get(v.get("pilota", "")),
                    "giri": int((st.get("giri") or {}).get(t.id, 0)),
                    "fermi": int((st.get("fermi") or {}).get(t.id, 0))})
    out.sort(key=lambda r: (r["t"] <= 0, r["t"]))
    return out


def corri_turno(gs, programma: str = "", pilota: str = "") -> list:
    """Una mezza giornata senza guardarla."""
    st = stato(gs)
    if st is None:
        return []
    turno = TurnoTest(gs, programma or _programma_ai(gs, st["turno"], turni_totali(gs)),
                      pilota)
    turno.corri_tutto(6.0)
    return turno.applica()


def corri_sessione(gs, programma: str = "") -> None:
    """Quello che resta della sessione aperta, tutto di fila."""
    st = stato(gs)
    if st is None:
        return
    idx = st["indice"]
    while testing.prossima_collettiva(gs) == idx:
        corri_turno(gs, programma)
