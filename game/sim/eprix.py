"""L'E-Prix: la gara di Formula E, vista da dentro.

E' un'altra corsa, non la Formula 1 in piccolo, e il motivo sta tutto in una
riga di regolamento: la gara dura quarantacinque minuti e l'energia e' contata.
Da li' viene tutto il resto.

  * Non si corre un numero di giri: si corre un tempo, piu' un giro. Quanti
    giri vengono fuori dipende da quanto forte si va, e andare piu' forte vuol
    dire farne di piu' con la stessa energia in cassa. E' il rovescio esatto
    della Formula 1, dove i giri sono scritti e l'unica cosa che conta e' il
    tempo sul giro.
  * L'energia e' una sola: cinquantacinque chilowattora, e devono bastare. Non
    ci sono mescole da scegliere ne' benzina da caricare - una gomma sola, che
    cala poco, e un serbatoio elettrico - e quindi la gara e' un problema di
    gestione e basta. Della gomma si decide solo dove va il treno nuovo.
    Chi spinge dall'inizio arriva in fondo a piedi.
  * L'Attack Mode non e' un pulsante: per prenderlo bisogna passare fuori
    dalla traiettoria, in un punto stabilito, e quel passaggio costa tempo
    subito per averne dopo. Otto minuti in tutto, in due o tre attivazioni, e
    vanno usati: quello che avanza e' buttato.
  * Il Pit Boost e' una ricarica rapida obbligatoria, ma solo con la batteria
    fra il quaranta e il sessanta per cento. Non e' una sosta che si sceglie
    quando si vuole: e' una finestra, e ci si arriva dentro gestendo.
  * E la neutralizzazione, invece di regalare tempo come in Formula 1, toglie
    un chilowattora al minuto a tutti. Una safety car lunga trasforma la gara
    in una corsa al risparmio.

Il muretto e' lo stesso della Formula 1 - gli stessi cinque ordini al pilota,
la stessa possibilita' di lasciare tutto al Team Principal - perche' e' lo
stesso mestiere: si guarda cosa resta in cassa e si decide chi spende e quando.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .. import diario
from ..core import formulae as FE
from . import analisi as AN
from . import bandiere_gara as BG
from . import direzione as DG
from . import manovre as MV
from . import muretto as MU
from .weekend import Weather, follow_gap

# ------------------------------------------------------------------ costanti
# Quanto vale, sul giro, un punto di valutazione del pilota. In Formula E pesa
# piu' che in Formula 1: le monoposto sono quasi uguali e la gestione la fa lui.
PILOTA_S = 0.055
# Il passo: 0.90 conserva, 1.10 spinge. Costa e rende meno che in Formula 1
# perche' li' si guadagna col carico aerodinamico, qui col piede destro.
GOMMA_S = 0.55                 # secondi al giro fra un treno nuovo e uno finito
GOMMA_GARA = 0.62              # quanta se ne consuma in una gara, su una pista media
# I treni da asciutto sono due per evento, e uno se ne va nelle prove. Quello nuovo si
# mette dove serve di piu': in qualifica, e allora in gara si parte con quello, oppure
# si qualifica con quello delle prove e si tiene il nuovo per la domenica.
TRENO_PROVE = 0.55
TRENO_QUALI = 0.84
SCELTE_TRENO = {
    "qualifica": ("Nuovo in qualifica", "Si guadagna in griglia, e in gara si parte con un "
                                        "treno gia' usato."),
    "gara": ("Nuovo in gara", "Si qualifica con le gomme delle prove, e in gara si ha piu' "
                              "gomma negli ultimi giri."),
}
PASSO_S = 6.0
PASSO_MIN = 0.86
PASSO_MAX = 1.12
# Quanto consuma in piu' chi spinge. L'esponente e' alto: e' quello che rende
# impossibile fare tutta la gara col piede giu', ed e' il cuore del campionato.
CONSUMO_ESP = 2.8
# e quanta batteria il muretto si tiene in fondo, per la volata
RISERVA_FINALE = 0.035
# Quanta energia si riprende frenando, in quota di quella spesa. La GEN4 ne
# recupera quasi meta' in una gara, ed e' il numero che rende il conto fattibile.
RECUPERO = 0.46
# E quanto ne recupera in piu' chi ci sa fare: alzare il piede nel punto giusto
# e frenare forte dove si puo' e' un mestiere, e separa i piloti veri dagli altri
RECUPERO_MANO = 0.14
# La scia e l'aria sporca, istante per istante come in Formula 1, ma pesate per
# queste macchine: poco carico, quindi in curva seguire costa poco; tanta
# resistenza per la potenza che hanno, quindi sul dritto la scia rende di piu'.
# E in Formula E la scia non da' solo velocita': da' energia. Chi sta dietro
# arriva in fondo al dritto con la stessa velocita' consumando meno, ed e' il
# motivo per cui nessuno vuole stare davanti e le gare si fanno in gruppo.
SCIA_MAX = 0.038            # quanto piu' veloce si va sul dritto, attaccati
SCIA_RAGGIO_S = 1.2         # oltre questo distacco la scia non si sente piu'
ARIA_CURVA = {"veloci": 0.007, "medie": 0.005, "lente": 0.003, "trazione": 0.002}
ARIA_RAGGIO_S = 1.2
SCIA_ENERGIA = 0.30         # quanto consumo si risparmia, in scia piena sul dritto
SPRUZZI = 0.8               # quanto gli spruzzi allungano l'aria sporca sul bagnato
DISTANZA_MINIMA_M = 7.0     # piu' vicino si e' affiancati
# In difesa si chiude l'interno della curva che arriva; chi attacca va dove
# trova la porta aperta. Qui ci si tocca di piu' e si difende di piu': le
# macchine sono uguali e l'unico modo di tenere il posto e' chiudere.
COPERTURA_BASE = 0.40
COPERTURA_MESTIERE = 0.45
SORPASSO_COPERTO = 0.70
SORPASSO_APERTO = 1.30
COSTO_DIFESA_M = 1.5
COSTO_ATTACCO_M = 2.5
TIRO_S = 0.8                # entro quanto ci si puo' provare
# Quanto si riesce a passare stando semplicemente attaccati, senza avere il
# passo. In Formula 1 e' quasi zero; qui e' la maggior parte dei sorpassi.
SCIA_PASSA = 0.42
# Attack Mode: quanto costa prenderlo e quanto rende mentre e' acceso
ATTACK_COSTO = 1.4         # secondi persi nel giro in cui si passa nella zona
ATTACK_GUADAGNO = 1.9      # secondi al giro guadagnati mentre e' attivo
ATTACK_SORPASSO = 0.85     # quanto pesa sul tentativo di passare
# Pit Boost: il tempo fermi, oltre alla perdita della corsia
BOOST_S = 30.0
# Duelli. Qui si passa molto piu' che in Formula 1, e non di poco: nel Monaco
# di Formula E del 2023 si sono contati centosedici sorpassi, sullo stesso
# tracciato dove un gran premio ne produce cinque. Le ragioni sono tre e sono
# tutte di regolamento: le macchine sono quasi uguali, non c'e' l'aria sporca
# che impedisce di stare attaccati, e soprattutto ognuno spende la sua energia
# quando vuole - chi risparmia adesso si fa passare adesso, e ripassa dopo.
TENTATIVI_GIRO = 4
ATTESA_ZONA = 3.5
INGAGGIO_MINIMO = 0.45
SOGLIA_ZONA = 0.10
SOGLIA_SCARSA = 0.62
FORZA_SORPASSO = 0.60
TETTO_BASE = 0.10
TETTO_PISTA = 0.50
VANTAGGIO_ENERGIA = 1.10   # avere piu' energia dell'altro conta piu' che in F1
COSTO_SORPASSO = 0.09      # e passare la spende: kWh
# Contatti e rotture. In Formula E si tocca parecchio - muri vicini, gruppo
# compatto - ma si rompe poco: le macchine sono uguali e affidabili
RISCHIO_CONTATTO = 0.045
RISCHIO_ROTTURA = 0.0045
PROB_ROSSA = 0.22           # quanti incidenti grossi bloccano la pista: i muri sono vicini
FCY_GIRO = 2.3              # a cinquanta all'ora un giro dura piu' del doppio
FCY_S = (35.0, 90.0)
SC_DA_CONTATTO = 0.18


def _kwh_riferimento(reg: dict) -> float:
    return float((reg.get("tecnico") or {}).get("batteria_kwh", 55.0))


@dataclass
class Corridore:
    """Una macchina in gara. Molti nomi sono quelli della Formula 1 apposta:
    il tabellone e il muretto sono gli stessi, e devono poterla leggere."""
    driver_id: str
    team_id: str
    code: str
    name: str
    colour: tuple
    number: int
    squadra: str = ""              # come si chiama la squadra in Formula E

    base_lap: float = 80.0
    skill: float = 80.0
    consistency: float = 80.0
    racecraft: float = 80.0
    aggression: float = 70.0
    estro: float = 60.0
    wet_skill: float = 80.0
    tyre_skill: float = 80.0       # qui e' la mano sull'energia
    strategy_skill: float = 75.0
    reliability: float = 0.97

    # stato in gara
    dist: float = 0.0
    lap: int = 0
    position: int = 1
    total_time: float = 0.0
    last_lap: float = 80.0
    giro_scorso: float = 0.0
    best_lap: float = 999.0
    lap_t0: float = 0.0
    clean_lap: float = 80.0
    scarto_giro: float | None = None   # quanto questo giro viene diverso dal solito
    dirty_air: float = 0.0
    aria: float = 0.0              # scia (+) o aria sporca (-) in questo istante
    manovra: float = 0.0           # di quanto si e' spostato per attaccare o difendere
    manovra_t: float = 0.0         # e per quanto ancora
    # le manovre in corso: vedi `manovre`
    spinte: list = field(default_factory=list)
    annunci: list = field(default_factory=list)
    duello_con: str = ""
    duello_t: float = 0.0
    fuori_t: float = 0.0            # fuori traiettoria: un errore, un passaggio largo
    scatto: float = -1.0            # il ritardo al via: riflessi e stacco di frizione
    pit_metri: float = 0.0          # la corsia box da percorrere, dopo la linea
    pit_fatti: float = 0.0
    pit_sosta: float = 0.0
    pit_totale: float = 0.0
    status: str = "running"        # running | pitting | retired | finished
    dnf_reason: str = ""
    pit_timer: float = 0.0
    stops: int = 0
    damage: float = 0.0
    push_mode: float = 1.0
    passo_manuale: float | None = None
    gomma: float = 1.0             # quanta ne resta: una mescola sola, e non si cambia
    treno: str = "qualifica"       # dove e' andato il treno nuovo
    # l'energia, che qui e' la cosa che conta
    energia: float = 55.0
    energia_max: float = 55.0
    consumo_giro: float = 1.0      # quanta ne beve al giro al passo di adesso
    # l'Attack Mode
    attack_resta: float = 480.0    # secondi ancora disponibili
    attack_usi: int = 0            # quante attivazioni gia' fatte
    attack_attivo: float = 0.0     # secondi ancora accesi
    attack_chiesto: bool = False   # lo prende al prossimo passaggio nella zona
    # il Pit Boost
    boost_fatto: bool = False
    boost_chiesto: bool = False
    # il muretto
    # il piano energia: e' la cosa che in Formula E decide le gare. Chi
    # risparmia all'inizio va piano quando gli altri spingono e si ritrova
    # dietro, e poi negli ultimi giri ha in cassa quello che gli altri hanno
    # gia' speso. E' il motivo per cui li' l'ordine cambia dieci volte.
    piano: str = "piatto"          # presto | piatto | tardi
    ordine: str = "libero"
    ordine_da: int = -99
    delegato: bool = False
    domanda: dict = None
    domanda_cd: int = -99
    overtake_cd: float = 0.0
    tentativi_giro: int = 0
    bloccato_da: str = ""
    bloccato_giri: int = 0
    tieni_posizioni: bool = False
    scambio_a: str = ""
    scambio_giro: int = 0
    scambio_rifiuto: bool = False
    confidence: float = 65.0
    grid: int = 1
    is_player: bool = False
    finished_time: float = 0.0
    laps_led: int = 0
    # quello che gli dice la direzione gara: vedi `direzione`
    da_perdere: float = 0.0
    bandiera: str = ""
    bandiera_t: float = 0.0
    nera_arancio: bool = False
    under_review: float = 0.0
    review_kind: str = ""
    penalty_pending: float = 0.0
    penalty_total: float = 0.0
    penalties_given: list = field(default_factory=list)
    track_warnings: int = 0

    def carica(self) -> float:
        """Quanta batteria resta, da 0 a 1: e' il numero che guarda il muretto."""
        return max(0.0, min(1.0, self.energia / max(0.1, self.energia_max)))

    def lap_fraction(self, track_len: float) -> float:
        return (self.dist % track_len) / track_len


class EPrix(DG.Commissari):
    """Una gara di Formula E, dal via alla bandiera."""

    NOME_VIRTUALE = "FULL COURSE YELLOW"

    def __init__(self, gs, track, corridori: list, weather: Weather,
                 formato: str = "eprix", rng: random.Random | None = None):
        self.gs = gs
        self.track = track
        self.entrants = corridori
        self.weather = weather
        self.rng = rng or random.Random()
        self.reg = FE.corrente()
        f = (self.reg.get("formati") or {}).get(formato, {})
        self.formato = formato
        self.durata = float(f.get("durata_min", 45)) * 60.0
        self.col_boost = bool(f.get("pit_boost", False))
        self.time = 0.0
        self.track_len = track.length_km * 1000.0
        self.follow = follow_gap(track)
        self.safety_car = 0.0
        self.vsc = False
        self.sc_conta = 0
        self.events: list = []
        self.radio: list = []
        self.classification: list = []
        self.registro = AN.Registro()
        self.finished = False
        self.ultimo_giro = False       # chi e' in testa sta facendo l'ultimo
        # a tempo scaduto si sa a che giro cade la bandiera: quello in corso del
        # primo, piu' uno. E bandiera_t e' quando il primo l'ha presa
        self.giri_totali: int | None = None
        self.bandiera_t: float | None = None
        self.leader_lap = 0
        self.best_lap = 0.0
        self.best_lap_by = ""
        self.perdita_box = float(track.pit_loss)
        self._radio_cd: dict = {}
        self._pos_prima: dict = {}
        self._coda = list(corridori)
        # l'Attack Mode di questa gara: quante attivazioni e quanto lunghe. Lo
        # decide la FIA un'ora prima, circuito per circuito, e qui si fa uguale
        am = self.reg.get("attack_mode") or {}
        quante = list(am.get("attivazioni") or [2, 3])
        self.attack_usi_max = self.rng.randint(min(quante), max(quante))
        self.attack_totale = float(am.get("minuti_totali", 8)) * 60.0
        self.attack_durata = self.attack_totale / max(1, self.attack_usi_max)
        self.attack_vietato_giri = int(am.get("vietato_primi_giri", 2))
        pb = self.reg.get("pit_boost") or {}
        self.boost_kwh = float(pb.get("energia_kwh", 5.5))
        self.boost_min = float(pb.get("carica_min", 0.40))
        self.boost_max = float(pb.get("carica_max", 0.60))
        self.kind = "eprix"
        self.doppiati: dict = {}
        self.rosse, self.rossa_giro, self.rossa_chiesta = 0, 0, False
        self.sospesa_t, self.via_t = 0.0, 0.0
        self._apri_direzione()
        self.penale_sc = float((self.reg.get("energia") or {})
                               .get("penale_neutralizzazione_kwh_min", 1.0))
        for e in self.entrants:
            e.attack_resta = self.attack_totale
            # il piano energia di ognuno. Risparmiare prima per spendere dopo e'
            # la mossa che vince le gare di Formula E, e non la fanno tutti: ci
            # vuole un muretto che se la senta e un pilota che sappia stare
            # dietro senza innervosirsi
            r = self.rng.random()
            bravura = (e.strategy_skill - 60.0) / 60.0
            if r < 0.28 + 0.22 * bravura:
                e.piano = "tardi"
            elif r < 0.50:
                e.piano = "presto"
            else:
                e.piano = "piatto"
        # quanta energia serve al giro per arrivare in fondo: e' il numero
        # attorno al quale gira tutta la gara
        self.giri_previsti = max(10, int(self.durata / self._giro_base()) + 1)
        self.kwh_giro = self._kwh_giro()
        for e in self.entrants:
            e.consumo_giro = self.kwh_giro

    # ------------------------------------------------------------- utilita'
    # la forbice del passo, che il muretto legge da qui
    PASSO_MIN = PASSO_MIN
    PASSO_MAX = PASSO_MAX

    def _giro_base(self) -> float:
        return float(getattr(self.track, "ref_lap", 80.0))

    # Quanto margine si lascia il regolamento fra l'energia che c'e' e quella
    # che serve. E' poco di proposito: in Formula E si arriva al traguardo con
    # la batteria quasi vuota, e chi ne porta a casa troppa ha corso piano.
    MARGINE = 1.02

    def _kwh_giro(self) -> float:
        """Quanta energia si puo' spendere per giro, per arrivare in fondo.

        E' il conto del muretto, ed e' quello che rende la Formula E quello che
        e': tutta l'energia che si avra' - quella in cassa piu' quella del Pit
        Boost - divisa per i giri che si faranno. Il recupero in frenata sta
        gia' dentro a questo numero, perche' quello che svuota la batteria e' il
        saldo fra quello che si spende e quello che si riprende. Chi va sopra
        non arriva, e non e' un modo di dire: resta a piedi davvero.
        """
        totale = _kwh_riferimento(self.reg) + (self.boost_kwh if self.col_boost else 0.0)
        return totale / max(1.0, self.giri_previsti * self.MARGINE)

    def log(self, testo: str, tipo: str = "info", **dati) -> None:
        # t e i dati in piu' (chi ha passato chi) servono alla regia per i replay
        self.events.insert(0, {"lap": self.leader_lap + 1, "text": testo, "kind": tipo,
                               "t": self.time, **dati})
        del self.events[60:]

    def radio_say(self, e, testo: str, chi: str = "pilota") -> None:
        if not e.is_player:
            return
        self.radio.insert(0, {"driver_id": e.driver_id, "code": e.code, "chi": chi,
                              "text": testo, "lap": e.lap + 1, "t": self.time})
        del self.radio[12:]

    def radio_of(self, driver_id: str):
        for m in self.radio:
            if m["driver_id"] == driver_id:
                return m
        return None

    def order(self) -> list:
        """L'ordine sul tabellone: chi ha finito nell'ordine in cui ha finito."""
        vivi = [e for e in self.entrants if e.status != "retired"]
        if self.bandiera_t is None:
            vivi.sort(key=lambda e: -e.dist)
        else:
            vivi.sort(key=self._chiave_arrivo)
        fuori = [e for e in self.entrants if e.status == "retired"]
        fuori.sort(key=lambda e: -e.dist)
        return vivi + fuori

    def _chiave_arrivo(self, e) -> tuple:
        """Dopo la bandiera: prima i giri, poi il tempo. Chi gira ancora
        chiudera' il giro che ha in corso, e con quello va confrontato."""
        if e.status == "finished":
            # senza Pit Boost non si e' classificati: dietro a tutti, doppiati compresi
            return (1000 if self.col_boost and not e.boost_fatto else -e.lap,
                    0, e.finished_time)
        return (-min(self.giri_totali or 10 ** 6, e.lap + 1), 1, -e.dist)

    def tempo_restante(self) -> float:
        return max(0.0, self.durata - self.time)

    def speed_of(self, e) -> float:
        if e.status == "pitting":
            return 60.0
        if e.status == "retired":
            return 0.0
        v = self.track.speed_at(e.lap_fraction(self.track_len)) \
            if hasattr(self.track, "speed_at") else 150.0
        return v * 0.82        # una Formula E va piu' piano di una Formula 1

    def safety_car_dist(self):
        """Dove sta la safety car (None se non c'e' o e' la virtuale)."""
        if self.safety_car <= 0 or self.vsc or not self._coda:
            return None
        return self._coda[0].dist + MV.SC_DAVANTI_M

    def zone_of(self, e) -> str:
        if e.status == "pitting":
            return "box"
        return self.track.zone_at(e.lap_fraction(self.track_len))

    # -------------------------------------------------------- tempo sul giro
    def lap_time_of(self, e: Corridore) -> float:
        """Quanto ci mette a fare un giro, adesso.

        Quello che muove il cronometro qui e' il piede destro e l'Attack Mode.
        La gomma cala, ma poco: mezzo secondo fra nuova e finita. E' un
        modello piu' semplice di quello della Formula 1 perche' la macchina e'
        piu' semplice - una mescola, una batteria, nessuna aerodinamica da
        regolare - e perche' quello che decide la gara sta altrove.
        """
        t = e.base_lap
        t += (85.0 - e.skill) * PILOTA_S * float(getattr(self.track, "pilota_rel", 1.0))
        t -= (max(PASSO_MIN, min(PASSO_MAX, e.push_mode)) - 1.0) * PASSO_S
        if e.attack_attivo > 0:
            t -= ATTACK_GUADAGNO
        t += e.damage * 0.05
        t += GOMMA_S * (1.0 - e.gomma) ** 1.3
        # la batteria vuota non e' un modo di dire: sotto il cinque per cento
        # la potenza cala e si va a passo di trasferimento
        if e.carica() < 0.05:
            t += 6.0 * (1.0 - e.carica() / 0.05)
        # l'acqua
        bagnato = float(self.weather.wet)
        if bagnato > 0.02:
            t += bagnato * 12.0 * (1.0 + (80.0 - e.wet_skill) / 120.0)
        if self.safety_car > 0:
            t *= 1.45 if not self.vsc else FCY_GIRO
        # una volta a giro, non a ogni passo: vedi la gara di Formula 1
        if e.scarto_giro is None:
            e.scarto_giro = self.rng.gauss(0.0, (100.0 - e.consistency) * 0.00012)
        t *= 1.0 + e.scarto_giro
        return max(20.0, t)

    def consumo_di(self, e: Corridore) -> float:
        """Quanti chilowattora beve in un giro, al passo di adesso."""
        base = self.kwh_giro * (max(PASSO_MIN, min(PASSO_MAX, e.push_mode)) ** CONSUMO_ESP)
        if e.attack_attivo > 0:
            base *= 1.22           # seicento kilowatt costano
        # chi ci sa fare recupera di piu' in frenata, e quindi consuma di meno
        mano = RECUPERO_MANO * (e.tyre_skill - 75.0) / 100.0
        base *= 1.0 - mano
        if self.safety_car > 0:
            base *= 0.35
        return max(0.05, base)

    def usura_di(self, e: Corridore) -> float:
        """Quanta gomma se ne va in un giro, al passo di adesso."""
        pista = 0.6 + 0.8 * float(self.track.traits.get("tyre_wear", 0.5))
        u = GOMMA_GARA / self.giri_previsti * pista
        u *= max(PASSO_MIN, min(PASSO_MAX, e.push_mode)) ** 3
        if e.attack_attivo > 0:
            u *= 1.3               # quattro ruote motrici a seicento kilowatt
        u *= 1.0 - 0.5 * (e.tyre_skill - 75.0) / 100.0
        u *= 1.0 - 0.5 * min(1.0, float(self.weather.wet))
        if self.safety_car > 0:
            u *= 0.3
        return max(0.0, u)

    def consumo_riferimento(self, e: Corridore) -> float:
        """Quanto berrebbe a gara lanciata, che e' il numero su cui si fa il conto.

        Sotto safety car si consuma un terzo, e usare quello per dire di quanti
        giri si e' avanti farebbe leggere al muretto che ce n'e' d'avanzo per
        ottanta giri. Il conto si fa sempre sul passo di gara.
        """
        vero, self.safety_car = self.safety_car, 0.0
        try:
            return self.consumo_di(e)
        finally:
            self.safety_car = vero

    def margine_energia(self, e: Corridore) -> float:
        """Di quanti giri si e' avanti o indietro sul bisogno.

        E' il numero che il muretto guarda per tutta la gara: sopra lo zero c'e'
        da spendere, sotto si deve alzare il piede. In Formula E e' l'unico
        numero che conta davvero.
        """
        restano = self.giri_restanti(e)
        if restano <= 0:
            return 9.9
        # dentro al conto ci va anche il Pit Boost, se si deve ancora fare:
        # quei chilowattora sono gia' nostri, e senza contarli il numero direbbe
        # a tutti che non arrivano quando invece arrivano
        in_cassa = e.energia
        if self.col_boost and not e.boost_fatto:
            in_cassa += self.boost_kwh
        return in_cassa / max(0.01, self.consumo_riferimento(e)) - restano

    def giri_restanti(self, e: Corridore) -> int:
        """Quanti giri mancano, stimati sul tempo che resta."""
        if self.giri_totali is not None:
            # la bandiera cade per tutti al passaggio del primo, anche per chi
            # e' indietro di un giro
            return max(1, self.giri_totali - max(e.lap, self.leader_lap))
        # e il giro su cui si conta e' quello di gara, non quello dietro alla
        # safety car: se no, neutralizzando, il muretto crede che manchi meta'
        giro = e.base_lap if self.safety_car > 0 else (e.last_lap or e.base_lap)
        # il giro in cui scade il tempo si chiude, e poi se ne fa un altro:
        # si arrotonda in su, se no l'energia si finisce un giro prima
        return max(1, math.ceil(self.tempo_restante() / max(20.0, giro)) + 1)

    def passo_necessario(self, e: Corridore) -> float:
        """Il passo massimo con cui l'energia arriva in fondo."""
        restano = self.giri_restanti(e)
        if restano <= 1:
            return PASSO_MAX
        # sotto il cinque per cento la potenza cala: chi fa i conti fino
        # all'ultimo chilowattora passa gli ultimi giri a guardarsi sfilare
        serve = max(0.0, e.energia - RISERVA_FINALE * e.energia_max) / restano
        base = self.kwh_giro * (1.0 - RECUPERO_MANO * (e.tyre_skill - 75.0) / 100.0)
        return max(PASSO_MIN, min(PASSO_MAX, (serve / max(0.01, base)) ** (1.0 / CONSUMO_ESP)))

    # ---------------------------------------------------------- il muretto
    def scegli_passo(self, e: Corridore) -> None:
        """Che passo tiene, adesso.

        La regola e' quella vera e non e' complicata: si spende quello che c'e'
        e non un chilowattora di piu'. Chi risparmia piu' del necessario regala
        posizioni, chi risparmia meno arriva a piedi.
        """
        if e.passo_manuale is not None and not e.delegato:
            e.push_mode = e.passo_manuale
            return
        tetto = self.passo_necessario(e)
        margine = self.margine_energia(e)
        restano = self.giri_restanti(e)
        # il piano energia: dove si mette la roba buona. Non cambia quanta
        # energia si ha, cambia quando la si spende, ed e' esattamente per
        # questo che in Formula E l'ordine si rimescola per tutta la gara
        avanti_gara = 1.0 - restano / max(1.0, self.giri_previsti)
        if e.piano == "tardi":
            voluto = 0.95 if avanti_gara < 0.62 else PASSO_MAX
        elif e.piano == "presto":
            voluto = PASSO_MAX if avanti_gara < 0.45 else 0.95
        else:
            voluto = 1.0
        if tetto < 1.0:
            e.push_mode = tetto                     # non basta: si stringe
        elif margine > 1.2 or restano <= 3:
            # ce n'e' d'avanzo, o e' finita: quello che resta in cassa al
            # traguardo non serve a niente
            e.push_mode = min(PASSO_MAX, tetto)
        else:
            e.push_mode = min(voluto, tetto)
        MU.applica_passo(self, e)

    def attack_disponibile(self, e: Corridore) -> bool:
        """Se adesso l'Attack Mode si puo' prendere."""
        return (e.attack_resta > 1.0 and e.attack_attivo <= 0
                and e.attack_usi < self.attack_usi_max
                and e.lap >= self.attack_vietato_giri
                and self.safety_car <= 0 and e.status == "running")

    def chiedi_attack(self, e: Corridore) -> bool:
        """Il muretto lo chiede: si prendera' al prossimo passaggio nella zona."""
        if not self.attack_disponibile(e):
            return False
        e.attack_chiesto = True
        self.radio_say(e, "Attack Mode al prossimo passaggio, vai largo.", "muretto")
        return True

    def _prendi_attack(self, e: Corridore, lt: float) -> None:
        """Il passaggio fuori traiettoria: costa tempo adesso per averne dopo."""
        durata = min(e.attack_resta, self.attack_durata)
        e.attack_attivo = durata
        e.attack_resta -= durata
        e.attack_usi += 1
        e.attack_chiesto = False
        # il tempo perso passando largo si paga subito, sul posto
        MV.fuori(e, ATTACK_COSTO, self.track_len / max(20.0, lt), 1.0)
        self.log(f"{e.name} prende l'Attack Mode ({durata / 60:.0f}')", "attack")
        self.radio_say(e, f"Attack Mode attivo: {durata:.0f} secondi.", "muretto")

    def _ai_attack(self, e: Corridore) -> None:
        """Quando lo prende chi non e' guidato dal giocatore.

        La regola del muretto vero: si prende quando serve - c'e' qualcuno da
        prendere o da tenere dietro - e comunque prima che la gara finisca,
        perche' quello che avanza e' buttato. Chi sta al muretto bravo lo usa
        dove rende, chi non lo e' lo brucia in aria libera.
        """
        if e.is_player and not e.delegato:
            return
        if not self.attack_disponibile(e) or e.attack_chiesto:
            return
        # quello che avanza e' buttato: quando il tempo che resta basta appena
        # per spendere l'Attack Mode che si ha in mano, si prende e basta
        deve = self.tempo_restante() < e.attack_resta * 1.7
        avanti = self._chi_davanti(e)
        dietro = self._chi_dietro(e)
        ga = self._gap_s(avanti, e) if avanti else 99.0
        gd = self._gap_s(e, dietro) if dietro else 99.0
        utile = (ga < 1.5) or (gd < 1.0)
        if not (deve or utile):
            return
        # e ci vuole anche l'energia per spenderla: prenderlo a secco e' regalarlo
        if self.margine_energia(e) < -0.4 and not deve:
            return
        if self.rng.random() > 0.25 + 0.0070 * e.strategy_skill:
            return
        self.chiedi_attack(e)

    # ---------------------------------------------------------- il Pit Boost
    def finestra_boost(self, e: Corridore) -> bool:
        """Se adesso la batteria e' nella finestra in cui si puo' ricaricare."""
        return self.boost_min <= e.carica() <= self.boost_max

    def chiedi_boost(self, e: Corridore) -> bool:
        if not self.col_boost or e.boost_fatto or e.status != "running":
            return False
        e.boost_chiesto = True
        self.radio_say(e, "Box per il Pit Boost quando siamo in finestra.", "muretto")
        return True

    def _ai_boost(self, e: Corridore) -> None:
        """Il Pit Boost e' obbligatorio: chi non lo fa e' squalificato.

        Quindi non e' se farlo, e' quando. La finestra e' stretta - batteria fra
        il quaranta e il sessanta per cento - e chi ci arriva dentro al momento
        giusto lo fa perdendo poco, chi ci arriva male lo fa buttando la gara.
        """
        if not self.col_boost or e.boost_fatto or e.boost_chiesto:
            return
        if e.is_player and not e.delegato:
            return
        if not self.finestra_boost(e):
            return
        # sotto safety car costa molto meno, come sempre
        if self.safety_car > 0:
            e.boost_chiesto = True
            return
        # altrimenti si entra quando la finestra sta per chiudersi, o quando il
        # muretto vede che conviene
        stretta = e.carica() < self.boost_min + 0.06
        if stretta or self.rng.random() < 0.10 + 0.0025 * e.strategy_skill:
            e.boost_chiesto = True

    def _fai_boost(self, e: Corridore) -> None:
        e.status = "pitting"
        perdita = self.perdita_box * (0.55 if self.safety_car > 0 else 1.0)
        e.pit_timer = MV.entra_box(e, BOOST_S, perdita, self.track,
                                   self.track_len / max(20.0, e.base_lap))
        e.energia = min(e.energia_max, e.energia + self.boost_kwh)
        e.boost_fatto = True
        e.boost_chiesto = False
        e.stops += 1
        self.registro.sosta(e)
        self.log(f"{e.name}: Pit Boost, +{self.boost_kwh:.1f} kWh", "pit")
        self.radio_say(e, f"Boost fatto: {e.carica() * 100:.0f} per cento in cassa.",
                       "muretto")

    # ------------------------------------------------------------- vicinato
    def _chi_davanti(self, e):
        avanti = [x for x in self.entrants if x.status == "running" and x.dist > e.dist]
        return min(avanti, key=lambda x: x.dist - e.dist) if avanti else None

    def _chi_dietro(self, e):
        dietro = [x for x in self.entrants if x.status == "running" and x.dist < e.dist]
        return max(dietro, key=lambda x: x.dist) if dietro else None

    def _gap_s(self, a, b) -> float:
        if a is None or b is None:
            return 99.0
        metri_s = max(15.0, self.track_len / max(20.0, b.last_lap or b.base_lap))
        return (a.dist - b.dist) / metri_s

    # ------------------------------------------------------------ il passo
    def update(self, dt: float) -> None:
        if self.finished:
            return
        if all(x.status in ("finished", "retired") for x in self.entrants):
            self._chiudi()
            return
        self.time += dt
        if self.sospesa_t > 0:
            # bandiera rossa: l'orologio della gara si ferma, quindi la fine si
            # sposta di quanto si sta fermi
            self.durata += dt
            self.sospesa_t = max(0.0, self.sospesa_t - dt)
            if self.sospesa_t == 0.0:
                BG.riparti(self)
            return
        if self.safety_car > 0:
            self.safety_car = max(0.0, self.safety_car - dt)
            # la neutralizzazione non regala tempo: toglie energia a tutti,
            # ed e' la differenza piu' grossa con la Formula 1
            via = self.penale_sc * dt / 60.0
            for e in self.entrants:
                if e.status == "running":
                    e.energia = max(0.0, e.energia - via)
            if self.safety_car == 0.0:
                self.log("Bandiera verde: si riparte.", "verde")
                self.vsc = False
                self.verde_t = DG.VERDE_S
        self._direzione(dt)

        self._aria()
        rincorsa = MV.rincorsa_sc(self._coda) if self.safety_car > 0 and not self.vsc else {}
        for e in self.entrants:
            if e.status in ("retired", "finished"):
                continue
            if e.status == "pitting":
                e.pit_timer -= dt
                e.total_time += dt
                MV.in_box(e)
                if e.pit_timer <= 0:
                    e.status = "running"
                continue
            lt = self.lap_time_of(e)
            e.last_lap = lt
            e.clean_lap = lt
            # la scia e l'aria sporca non cambiano il passo sul giro: cambiano
            # la velocita' in quel punto, e quindi la distanza da chi sta davanti
            e.dist += ((self.track_len / lt) * (1.0 + e.aria) * dt
                       * MV.lancio(e, self.time - self.via_t, self.rng)
                       * rincorsa.get(e.driver_id, 1.0) * BG.perdi(e, dt)
                       * self.passo_bandiere(e, dt))
            for testo, tipo, dati in MV.avanza(e, dt):
                self.log(testo, tipo, **dati)
            e.total_time += dt
            e.overtake_cd = max(0.0, e.overtake_cd - dt)
            e.manovra_t = max(0.0, e.manovra_t - dt)
            if e.attack_attivo > 0:
                e.attack_attivo = max(0.0, e.attack_attivo - dt)
                if e.attack_attivo == 0.0:
                    self.radio_say(e, "Attack Mode finito.", "muretto")
            # in scia sul dritto si va uguale spingendo meno aria: si risparmia
            risparmio = SCIA_ENERGIA * max(0.0, e.aria) / SCIA_MAX
            e.energia = max(0.0, e.energia - self.consumo_di(e) * (1.0 - risparmio) * dt / lt)
            e.consumo_giro = self.consumo_di(e)
            e.gomma = max(0.0, e.gomma - self.usura_di(e) * dt / lt)
            self._track_limits(e, dt)
            nuovo = int(e.dist // self.track_len)
            if nuovo > e.lap:
                e.lap = nuovo
                self._giro_chiuso(e, lt)

        if self.rossa_chiesta and self.leader_lap > self.rossa_giro:
            BG.esponi(self)
            self._posizioni()
            return
        if self.safety_car <= 0 and self.bandiera_t is None:
            BG.blu(self)
        self._coda_dietro(dt)
        self._duelli(dt)
        self._resolve_reviews(dt)
        self._posizioni()
        self._forse_incidente(dt)
        self._coda = [e for e in self.entrants if e.status == "running"]
        self._coda.sort(key=lambda e: -e.dist)
        # scaduto il tempo il primo finisce il giro che ha in corso, e ne fa
        # ancora uno. E' il "piu' un giro" del regolamento, e lo decide lui:
        # contandolo su chi passava per primo dal traguardo vinceva chi stava
        # dietro, che di giri ne aveva uno in meno da fare
        if self.giri_totali is None and self.time >= self.durata:
            self.giri_totali = max((e.lap for e in self.entrants
                                    if e.status in ("running", "pitting")),
                                   default=self.leader_lap) + 2
            self.log("Tempo scaduto: al prossimo passaggio comincia l'ultimo giro", "flag")

    def _giro_chiuso(self, e: Corridore, lt: float) -> None:
        # la linea si taglia dentro al passo di calcolo: quel pezzo va tolto,
        # se no due macchine attaccate segnano lo stesso identico tempo
        taglio = e.total_time - (e.dist - e.lap * self.track_len) * lt / self.track_len
        giro = taglio - e.lap_t0
        e.lap_t0 = taglio
        if giro > 20.0:
            e.giro_scorso = giro
            if giro < e.best_lap:
                e.best_lap = giro
            if self.best_lap <= 0 or giro < self.best_lap:
                self.best_lap, self.best_lap_by = giro, e.code
        self.leader_lap = max(self.leader_lap, e.lap)
        e.tentativi_giro = 0
        e.scarto_giro = None
        if e.position == 1:
            e.laps_led += 1
        self.registro.giro(e, taglio, e.position == 1 and self.safety_car > 0)
        if self.giri_totali is not None:
            if e.lap >= self.giri_totali or (self.bandiera_t is not None
                                             and taglio >= self.bandiera_t):
                self._taglia(e, taglio)
                return
            if not self.ultimo_giro and e.lap >= self.giri_totali - 1:
                self.ultimo_giro = True
                self.log("Ultimo giro!", "flag")
        # il passaggio nella zona dell'Attack Mode, se l'hanno chiesto
        if e.attack_chiesto and self.attack_disponibile(e):
            self._prendi_attack(e, lt)
        # il muretto guarda i conti una volta a giro, come si fa davvero
        avanti, dietro = self._chi_davanti(e), self._chi_dietro(e)
        ga = self._gap_s(avanti, e) if avanti else 99.0
        gd = self._gap_s(e, dietro) if dietro else 99.0
        MU.ai_ordine(self, e, avanti, dietro, ga, gd)
        self.scegli_passo(e)
        self._ai_attack(e)
        self._ai_boost(e)
        self._parla(e, giro, avanti, dietro, ga, gd)
        if e.boost_chiesto and (self.finestra_boost(e) or e.carica() < self.boost_min):
            self._fai_boost(e)
            return
        self.giro_lento(e, lt)
        self.controlla_danni(e)
        if e.nera_arancio:
            # qui ai box non ci si va mai: rientrare a riparare costa la gara
            self._rientra_a_riparare(e)
            return
        self._forse_rottura(e)

    def _rientra_a_riparare(self, e: Corridore) -> None:
        e.status = "pitting"
        fermo = self.ripara(e) + e.penalty_pending
        e.penalty_pending = 0.0
        e.pit_timer = MV.entra_box(e, fermo, self.perdita_box, self.track,
                                   self.track_len / max(20.0, e.base_lap))
        e.stops += 1
        self.registro.sosta(e)
        self.log(f"{e.name} ripara ai box e torna in regola", "pit")

    def giri_mancanti(self, e=None) -> int:
        lap = e.lap if e is not None else self.leader_lap
        if self.giri_totali is not None:
            return self.giri_totali - lap
        return int(self.tempo_restante() / max(20.0, self._giro_base())) + 1

    def _chiudi(self) -> None:
        """L'ultimo e' arrivato: le indagini ancora aperte si chiudono qui."""
        for e in self.entrants:
            if e.under_review > 0:
                e.under_review = 1e-6
        self._resolve_reviews(1.0)
        self._posizioni()
        self.finished = True

    def _taglia(self, e: Corridore, quando: float) -> None:
        e.status = "finished"
        e.finished_time = quando
        if self.bandiera_t is None:
            self.bandiera_t = quando
        if e.penalty_pending > 0:
            e.finished_time += e.penalty_pending
            self.log(f"{e.name}: {e.penalty_pending:.0f}s aggiunti al tempo finale", "pen")
            e.penalty_pending = 0.0
        e.position = len(self.classification) + 1
        if not self.classification:
            self.log(f"BANDIERA A SCACCHI: vince {e.name}!", "flag")
        # il Pit Boost e' obbligatorio: chi non l'ha fatto non e' classificato
        if self.col_boost and not e.boost_fatto:
            e.finished_time += 600.0
            self.log(f"{e.name} non ha fatto il Pit Boost: penalita'", "pen")
        self.classification.append(e)
        if all(x.status in ("finished", "retired") for x in self.entrants):
            self._chiudi()

    def _posizioni(self) -> None:
        for i, e in enumerate(self.order(), 1):
            e.position = i

    def _coda_dietro(self, dt: float = 1.0) -> None:
        if self.time < MV.PARTENZA_S:
            return
        coda = [e for e in self._coda if e.status == "running"]
        for i in range(1, len(coda)):
            davanti, dietro = coda[i - 1], coda[i]
            if MV.in_duello(davanti, dietro):
                continue
            MV.accoda(dietro, davanti, DISTANZA_MINIMA_M, dt)

    def _aria(self) -> None:
        """Scia e aria sporca di ognuno, in questo istante.

        Conta chi sta fisicamente davanti in pista, non in classifica: anche un
        doppiato da' la scia.
        """
        vive = [e for e in self.entrants if e.status == "running"]
        if self.safety_car > 0 or len(vive) < 2:
            for e in vive:
                e.aria = 0.0
            return
        giro = self.track_len
        vive.sort(key=lambda e: e.dist % giro)
        tr = self.track
        spruzzi = 1.0 + SPRUZZI * float(self.weather.wet)
        rel = float(getattr(tr, "scia_rel", 1.0))
        n = len(vive)
        for k, e in enumerate(vive):
            davanti = vive[(k + 1) % n]
            gap_s = ((davanti.dist - e.dist) % giro) / (giro / max(20.0, e.last_lap or e.base_lap))
            zona = tr.zone_at(e.lap_fraction(giro))
            if zona == "rettilinei":
                e.aria = SCIA_MAX * max(0.0, 1.0 - gap_s / SCIA_RAGGIO_S) ** 1.5 / spruzzi ** 0.5
            else:
                e.aria = -(ARIA_CURVA.get(zona, 0.0) * rel * spruzzi
                           * max(0.0, 1.0 - gap_s / ARIA_RAGGIO_S) ** 1.2)

    def _interno(self, e) -> float:
        """Da che parte e' l'interno della prossima curva: 1 a destra, -1 a sinistra."""
        tr = self.track
        linea = tr.linea()
        n = len(linea)
        if not n:
            return 1.0
        i0 = int(tr.pos_at(e.lap_fraction(self.track_len)) * n)
        passi = max(2, int(300.0 / max(1.0, tr.ds)))
        valore = max((linea[(i0 + k) % n] for k in range(passi)), key=abs)
        return 1.0 if valore >= 0 else -1.0

    # ------------------------------------------------------------- i duelli
    def _duelli(self, dt: float) -> None:
        """Chi sta dietro prova a passare.

        Il conto e' quello della Formula 1, con due differenze che vengono dal
        regolamento: qui pesa moltissimo quanta energia si ha in piu' dell'altro
        - e' l'unica cosa che si puo' spendere - e chi ha l'Attack Mode acceso
        ha centocinquanta kilowatt in piu' per otto minuti, che sul dritto non
        si tengono dietro in nessun modo.
        """
        if self.time < MV.PARTENZA_S:
            return
        vivi = [e for e in self.entrants if e.status == "running"]
        vivi.sort(key=lambda e: -e.dist)
        ot = float(self.track.traits.get("overtaking", 0.5))
        for i in range(1, len(vivi)):
            davanti, dietro = vivi[i - 1], vivi[i]
            gap_m = davanti.dist - dietro.dist
            gap_t = gap_m / (self.track_len / max(20.0, dietro.last_lap or dietro.base_lap))
            if gap_t > 2.0 * TIRO_S or gap_m < 0:
                dietro.dirty_air = max(0.0, dietro.dirty_air - dt * 1.5)
                dietro.bloccato_da = ""
                continue
            if davanti.team_id == dietro.team_id:
                # "lascialo passare", quando il pilota ha deciso di farlo
                if MU.scambio_pronto(self, davanti, dietro):
                    MU.chiudi_scambio(davanti)
                    MV.scambio(davanti, dietro, gap_m, -self._interno(davanti) * 0.8)
                    self.log(f"Ordine di squadra: {davanti.code} lascia passare "
                             f"{dietro.code}", "team")
                    self.radio_say(davanti, f"Fatto, {dietro.code} e' passato.",
                                   "pilota")
                    continue
                # e "tenete le posizioni": fra le nostre due non si combatte
                if davanti.tieni_posizioni and dietro.tieni_posizioni:
                    continue
            dietro.dirty_air = min(1.0, dietro.dirty_air + dt * 0.9)
            if dietro.bloccato_da == davanti.driver_id:
                pass
            else:
                dietro.bloccato_da = davanti.driver_id
                dietro.bloccato_giri = 0
            if (self.safety_car > 0 or dietro.overtake_cd > 0 or gap_t > TIRO_S
                    or self.niente_sorpassi(dietro)):
                continue
            if MV.occupato(dietro) or MV.occupato(davanti):
                continue
            if dietro.tentativi_giro >= MU.tentativi(dietro, TENTATIVI_GIRO):
                continue
            # i posti per passare, col metro di qui: dritti corti e staccate
            posto = MV.zona(self.track, dietro.lap_fraction(self.track_len), corta=True)
            if posto <= 0.0:
                continue
            if self.rng.random() > INGAGGIO_MINIMO + (1.0 - INGAGGIO_MINIMO) * posto:
                continue
            dietro.overtake_cd = ATTESA_ZONA
            dietro.tentativi_giro += 1
            # chi difende chiude l'interno della curva che arriva, se lo vede
            # arrivare; chi attacca va dove trova la porta aperta
            interno = self._interno(dietro)
            chiude = self.rng.random() < (COPERTURA_BASE + COPERTURA_MESTIERE
                                          * davanti.racecraft / 100.0)
            staccata = MV.secondi_alla_staccata(
                self.track, dietro.lap_fraction(self.track_len),
                max(20.0, dietro.last_lap or dietro.base_lap), corta=True)
            lato_difesa = interno * 0.8 if chiude else None
            lato = (-interno if chiude else interno) * 0.8
            if chiude:
                MV.difesa(davanti, COSTO_DIFESA_M, staccata, lato_difesa)
            vantaggio = davanti.clean_lap - dietro.clean_lap + self.rng.gauss(0.0, 0.25)
            # l'Attack Mode: centocinquanta kilowatt in piu' non sono un
            # dettaglio, e sono la ragione per cui in Formula E si passa
            if dietro.attack_attivo > 0 and davanti.attack_attivo <= 0:
                vantaggio += ATTACK_GUADAGNO
            elif davanti.attack_attivo > 0 and dietro.attack_attivo <= 0:
                vantaggio -= ATTACK_GUADAGNO
            soglia = SOGLIA_ZONA + SOGLIA_SCARSA * (1.0 - posto)
            p = max(0.0, (vantaggio - 0.35 * soglia) / soglia) * FORZA_SORPASSO
            # e qui sta la differenza vera con la Formula 1: in Formula E si
            # passa anche senza andare piu' forte. Non c'e' l'aria sporca che
            # ti stacca, la scia su questi rettilinei vale mezzo secondo, e
            # dietro si arriva sempre. Chi sta davanti deve difendersi a ogni
            # staccata, non solo quando l'altro ha il passo
            p = max(p, SCIA_PASSA * posto)
            # e chi ha piu' energia in cassa arriva in fondo al dritto con
            # qualcosa da spendere, e l'altro lo sa
            piu = (dietro.energia - davanti.energia) / max(1.0, dietro.energia_max)
            p *= 1.0 + VANTAGGIO_ENERGIA * max(-0.4, min(0.4, piu))
            p *= 0.20 + 0.80 * ot
            p *= 0.70 + 0.60 * (dietro.racecraft / 100.0)
            p *= 0.85 + 0.35 * (dietro.aggression / 100.0)
            p /= max(0.60, 0.65 + 0.55 * (davanti.racecraft / 100.0))
            p *= 0.82 + 0.36 * (dietro.estro / 100.0)
            p *= 1.0 + 0.45 * float(self.weather.wet)
            p *= MU.di(dietro)["attacco"]
            p /= max(0.60, MU.di(davanti)["difesa"])
            p *= SORPASSO_COPERTO if chiude else SORPASSO_APERTO
            if self.rng.random() >= min(TETTO_BASE + TETTO_PISTA * ot, p):
                # affiancato, frenato tardi, uscito storto: rientra dietro
                MV.attacco_fallito(dietro, davanti, gap_m, COSTO_ATTACCO_M, staccata, lato,
                                   lato_difesa)
                continue
            durata = MV.sorpasso(dietro, davanti, gap_m, self.follow * 0.6, staccata, lato,
                                 lato_difesa)
            dietro.energia = max(0.0, dietro.energia - COSTO_SORPASSO)
            dietro.overtake_cd = max(20.0, dietro.last_lap * 1.1)
            davanti.overtake_cd = 6.0
            quando = durata * 0.7
            MV.annuncia(dietro, quando, f"SORPASSO: {dietro.name} passa {davanti.name}", "pass",
                        chi=dietro.driver_id, su=davanti.driver_id)
            if self.rng.random() < (RISCHIO_CONTATTO * (dietro.aggression / 100.0)
                                    * (1.0 + self.weather.wet) * MU.rischio(dietro)):
                danno = self.rng.uniform(5, 28)
                dietro.damage = min(100.0, dietro.damage + danno)
                davanti.damage = min(100.0, davanti.damage + danno * 0.8)
                MV.annuncia(dietro, quando + 0.05, f"Contatto tra {dietro.name} e {davanti.name}!",
                            "warn")
                self._investigate(dietro, "contatto" if danno > 12 else "contatto_lieve")
                for x, quota in ((dietro, 0.26), (davanti, 0.20)):
                    if danno > 18 and x.status == "running" and self.rng.random() < quota:
                        x.status = "retired"
                        x.dnf_reason = "danni da contatto"
                        self.log(f"RITIRO: {x.name} - danni da contatto", "dnf")
                        self.ferma(x, "incidente")
                self._forse_sc(SC_DA_CONTATTO)

    def _forse_rottura(self, e: Corridore) -> None:
        """Le monoposto di Formula E si rompono poco: sono quasi tutte uguali."""
        rischio = (1.0 - e.reliability) * RISCHIO_ROTTURA * (1.0 + e.damage / 70.0)
        if self.rng.random() < rischio:
            e.status = "retired"
            e.dnf_reason = self.rng.choice(
                ["problema all'inverter", "guasto al software", "surriscaldamento",
                 "perdita di potenza", "rottura sospensione"])
            self.log(f"RITIRO: {e.name} - {e.dnf_reason}", "dnf")
            self.ferma(e, e.dnf_reason)
            self._forse_sc(0.15)

    def _forse_incidente(self, dt: float) -> None:
        """I muri sono vicini: qui la safety car esce piu' spesso che in F1."""
        if self.safety_car > 0:
            return
        base = 0.000052 * (1.0 + 2.2 * self.weather.wet)
        base *= 1.0 + 1.6 * (1.0 - self.track.traits.get("overtaking", 0.5))
        if self.rng.random() < base * dt:
            if BG.puo(self) and self.rng.random() < PROB_ROSSA:
                BG.chiedi(self, "la pista e' bloccata")
                return
            self._forse_sc(0.55, forzata=True)

    def _forse_sc(self, quota: float, forzata: bool = False) -> None:
        if self.safety_car > 0 or self.ultimo_giro:
            return
        if not forzata and self.rng.random() > quota:
            return
        self.sc_conta += 1
        # meta' delle volte basta la neutralizzazione a distanza
        self.vsc = self.rng.random() < 0.5
        # la virtuale e' a cinquanta all'ora: costa quanto prima, ma dura meno
        self.safety_car = self.rng.uniform(*(FCY_S if self.vsc else (90.0, 240.0)))
        nome = "Full course yellow" if self.vsc else "Safety car in pista"
        self.log(f"{nome}: si perde un chilowattora al minuto.", "sc")

    # -------------------------------------------------------------- la radio
    DOMANDA_ATTESA = 5
    DOMANDA_SCADENZA = 2

    def _parla(self, e: Corridore, giro: float, avanti, dietro,
               ga: float, gd: float) -> None:
        """Quello che si sente alla radio, e quello che il muretto chiede.

        Come in Formula 1, ogni frase esce da un numero che sta succedendo
        davvero. Qui pero' i numeri sono altri: quanta energia resta, quanti
        minuti di Attack Mode ci sono ancora in mano, se la finestra del Boost
        si sta chiudendo.
        """
        if not e.is_player or e.status != "running":
            return
        if e.domanda and e.lap > e.domanda["scadenza"]:
            e.domanda = None
            e.domanda_cd = e.lap
            self.radio_say(e, "Nessuna risposta: faccio come mi sembra.", "pilota")
        # uno scambio chiesto e non eseguito non resta li' per sempre
        if e.scambio_a:
            if e.scambio_rifiuto and e.lap >= e.scambio_giro:
                MU.chiudi_scambio(e)
            elif not e.scambio_rifiuto and e.lap > e.scambio_giro + 6:
                MU.chiudi_scambio(e)
                self.radio_say(e, "Non me lo trovo piu' dietro, lascio stare.",
                               "pilota")
        self._domanda(e, avanti, ga, gd)
        if e.domanda or e.lap < self._radio_cd.get(e.driver_id, -9):
            return
        margine = self.margine_energia(e)
        voci = []
        if e.damage > 25:
            voci.append((9, "pilota", "Ho preso un colpo, la macchina non e' piu' dritta."))
        if margine < -0.8:
            voci.append((9, "muretto", f"Siamo {abs(margine):.1f} giri sotto: alza il "
                                       f"piede, cosi' non arriviamo."))
        elif margine < -0.2:
            voci.append((7, "muretto", "Un filo corti di energia: piu' rilascio in "
                                       "staccata e rientriamo."))
        elif margine > 1.5:
            voci.append((6, "muretto", f"Hai {margine:.1f} giri di energia d'avanzo: "
                                       f"spendila, non serve portarla al traguardo."))
        if self.col_boost and not e.boost_fatto:
            if self.finestra_boost(e):
                voci.append((8, "muretto", f"Siamo in finestra per il Boost: "
                                           f"{e.carica() * 100:.0f} per cento."))
            elif e.carica() < self.boost_min:
                voci.append((10, "muretto", "Finestra del Boost passata, siamo sotto "
                                            "il quaranta: siamo nei guai."))
        if e.attack_attivo > 0:
            voci.append((7, "muretto", f"Attack Mode acceso per altri "
                                       f"{e.attack_attivo:.0f} secondi: adesso."))
        elif self.attack_disponibile(e):
            resta = e.attack_resta / 60.0
            voci.append((6, "muretto", f"Hai ancora {resta:.0f} minuti di Attack Mode "
                                       f"da usare: non ce li portiamo a casa."))
        if 0.1 < ga < 1.0 and avanti is not None:
            voci.append((6, "muretto", f"Sei a {ga:.1f} da {avanti.code}: e' il momento."))
        if 0.1 < gd < 1.0 and dietro is not None:
            voci.append((5, "muretto", f"{dietro.code} e' a {gd:.1f}, ti sta arrivando."))
        if self.safety_car > 0:
            voci.append((7, "muretto", "Neutralizzata: stiamo perdendo un chilowattora "
                                       "al minuto come tutti."))
        if self.ultimo_giro:
            voci.append((8, "muretto", "Ultimo giro, portala a casa."))
        if not voci:
            return
        voci.sort(key=lambda x: -x[0])
        peso, chi, testo = voci[0]
        self.radio_say(e, testo, chi)
        self._radio_cd[e.driver_id] = e.lap + max(2, 9 - peso)

    def _domanda(self, e: Corridore, avanti, ga: float, gd: float) -> None:
        """Quando il pilota alza la radio e chiede cosa fare."""
        if e.domanda or e.delegato or e.status != "running":
            return
        if e.lap < e.domanda_cd + self.DOMANDA_ATTESA or self.giri_restanti(e) <= 2:
            return
        margine = self.margine_energia(e)
        d = None
        if self.col_boost and not e.boost_fatto and self.finestra_boost(e) \
                and e.carica() < self.boost_min + 0.07:
            d = ("boost", "Sono in finestra e sta per chiudersi. Boost adesso?",
                 [("Box, Boost", "boost"), ("Ancora un giro", "niente")])
        elif margine < -0.8:
            d = ("energia", f"Siamo {abs(margine):.1f} giri sotto di energia.",
                 [("Gestisci", "gestisci"), ("Spingo lo stesso", "libero")])
        elif self.attack_disponibile(e) and avanti is not None and ga < 1.6:
            d = ("attack", f"Ho {avanti.code} davanti e l'Attack Mode in mano.",
                 [("Prendilo", "attack"), ("Tienilo", "niente")])
        elif e.damage > 30:
            d = ("danni", "Ho preso un colpo forte, la macchina non e' a posto.",
                 [("Porta a casa", "casa"), ("Vai avanti", "niente")])
        if d is None:
            return
        chiave, testo, opzioni = d
        e.domanda = {"chiave": chiave, "testo": testo, "opzioni": opzioni,
                     "scadenza": e.lap + self.DOMANDA_SCADENZA}
        self.radio_say(e, testo, "pilota")
        self._radio_cd[e.driver_id] = e.lap + 1

    def rispondi(self, driver_id: str, scelta: str) -> str:
        e = next((x for x in self.entrants if x.driver_id == driver_id), None)
        if e is None or not e.domanda:
            return ""
        e.domanda = None
        e.domanda_cd = e.lap
        if scelta in MU.ORDINI:
            e.ordine = scelta
            e.ordine_da = e.lap
            detto = MU.ORDINI[scelta]["radio"]
        elif scelta == "boost":
            self.chiedi_boost(e)
            detto = "Box, Boost."
        elif scelta == "attack":
            self.chiedi_attack(e)
            detto = "Prendilo al prossimo passaggio."
        else:
            detto = "Ricevuto, resta cosi'."
        self.radio_say(e, detto, "muretto")
        return detto

    def fast_forward(self, passo: float = 2.0) -> None:
        """Corre la gara fino in fondo senza guardarla."""
        giri = 0
        while not self.finished and giri < 200000:
            self.update(passo)
            giri += 1


# ------------------------------------------------------------ costruzione
def _colore(gs, team_id: str, squadra: str):
    t = gs.teams.get(team_id)
    if t is not None:
        from ..ui import theme as _T
        try:
            return _T.hex_rgb(t.colour)
        except Exception:
            diario.guaio("eprix: colore della squadra")
    # le squadre di Formula E che non sono nostre hanno il colore della livrea
    try:
        from ..ui.livree import colore_fe
        c = colore_fe(squadra)
        if c is not None:
            return c
    except Exception:
        diario.guaio("eprix: livrea")
    h = abs(hash(squadra)) % 360
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(h / 360.0, 0.55, 0.92)
    return (int(r * 255), int(g * 255), int(b * 255))


def _sigla(nome: str, prese: set) -> str:
    """Tre lettere dal cognome, come sul tabellone vero, e mai due uguali.

    Il giro veloce si assegna per sigla, e coi due "pilota ingaggiato" che
    avevano la stessa andava a chi capitava.
    """
    parole = nome.split()
    if len(parole) > 1 and parole[-1].isdigit():
        voluta = (parole[0][0] + parole[-2][0] + parole[-1])[:3].upper()
    else:
        voluta = parole[-1][:3].upper()
    if voluta not in prese:
        return voluta
    for k in list(parole[0].upper()) + [str(n) for n in range(2, 10)]:
        if voluta[:2] + k not in prese:
            return voluta[:2] + k
    return voluta


def costruisci(gs, track, team=None, formato: str = "eprix") -> list:
    """Il campo partenti di un E-Prix: ventidue macchine, undici squadre.

    Non se le inventa qui: sono le stesse ventidue di tutta la stagione, con
    gli stessi nomi e gli stessi valori, prese dal registro del campionato. E'
    quello che fa la differenza fra correre una gara e correre un campionato.
    """
    from ..ui import theme as _T
    reg = FE.corrente()
    e0 = _kwh_riferimento(reg)
    base = float(getattr(track, "ref_lap", 80.0))
    fuori = []
    prese: set = set()
    for n, c in enumerate(FE.campo_di(gs, team), 1):
        nostro = team is not None and FE.ha(team) and c["squadra"] == team.fe_nome
        d = gs.drivers.get(c.get("driver_id") or "")
        forza = float(c["forza"])
        colore = _T.hex_rgb(team.colour) if nostro else _colore(gs, "", c["squadra"])
        codice = d.code if d is not None else ""
        if not codice or codice in prese:
            codice = _sigla(c["nome"] or c["squadra"], prese)
        prese.add(codice)
        fuori.append(Corridore(
            driver_id=c["id"], team_id=(team.id if nostro else f"fe_{c['squadra']}"),
            code=codice, squadra=c["squadra"], name=c["nome"], colour=colore, number=n,
            base_lap=base + (85.0 - forza) * PILOTA_S, skill=forza,
            consistency=float(getattr(d, "consistency", 78.0)) if d else
            min(95.0, forza + gs.rng.uniform(-4, 4)),
            racecraft=float(getattr(d, "racecraft", 78.0)) if d else
            min(95.0, forza + gs.rng.uniform(-4, 4)),
            aggression=float(getattr(d, "aggression", 70.0)) if d else
            gs.rng.uniform(55, 85),
            estro=float(getattr(d, "estro", 60.0)) if d else gs.rng.uniform(45, 85),
            wet_skill=float(getattr(d, "wet", 78.0)) if d else forza,
            tyre_skill=float(getattr(d, "tyre_mgmt", 78.0)) if d else forza,
            confidence=float(getattr(d, "confidence", 65.0)) if d else 65.0,
            strategy_skill=(float(getattr(team, "strategy_strength", 70.0)) if nostro
                            else forza),
            energia=e0, energia_max=e0, is_player=nostro))
    return fuori


@dataclass
class Duello:
    """Un confronto della qualifica: due piloti, uno passa."""
    a: str = ""
    b: str = ""
    vince: str = ""
    fase: str = ""


def assegna_treni(gs, track, corridori: list, treno: str = "") -> None:
    """Dove va il treno nuovo di ognuno. Il giocatore lo dice, gli altri lo decidono."""
    # dove non si passa la griglia vale di piu', e il nuovo va in qualifica
    passa = float(track.traits.get("overtaking", 0.5))
    for e in corridori:
        if e.is_player and treno in SCELTE_TRENO:
            e.treno = treno
        else:
            e.treno = "gara" if gs.rng.random() < 0.15 + 0.5 * passa else "qualifica"
        e.gomma = 1.0 if e.treno == "qualifica" else TRENO_PROVE


def qualifica(gs, track, corridori: list, rng=None) -> dict:
    """La qualifica di Formula E: due gruppi e poi i duelli.

    E' il formato che il pubblico preferisce e che il regolamento non tocca: si
    gira in due gruppi, i primi quattro di ognuno passano, e da li' si va a
    eliminazione diretta uno contro uno fino alla finale. Chi arriva ai duelli
    prende anche punti iridati, dal 2026/27.

    Torna tutto quello che serve a raccontarla, non solo la griglia: i tempi
    dei due gruppi e ogni singolo duello con i due tempi. E' uno spettacolo, e
    fino a ieri lo si calcolava di nascosto.
    """
    rng = rng or gs.rng
    q = (FE.corrente().get("qualifica") or {})
    passano = int(q.get("passano_per_gruppo", 4))
    ordinati = sorted(corridori, key=lambda e: -e.skill)
    gruppi = [ordinati[0::2], ordinati[1::2]]
    tempi = {}
    for g in gruppi:
        for e in g:
            # un giro solo, con la macchina scarica: conta il pilota
            tempi[e.driver_id] = (track.ref_lap - (e.skill - 75.0) * PILOTA_S
                                  + GOMMA_S * (1.0 - e.gomma) ** 1.3
                                  + rng.gauss(0.0, 0.35))
    ammessi = []
    tabelle = []
    for g in gruppi:
        g = sorted(g, key=lambda e: tempi[e.driver_id])
        tabelle.append([(e, tempi[e.driver_id]) for e in g])
        ammessi += g[:passano]
    resto = [e for e in corridori if e not in ammessi]
    resto.sort(key=lambda e: tempi[e.driver_id])
    ammessi.sort(key=lambda e: tempi[e.driver_id])
    duelli = []
    turno = list(ammessi)
    perdenti = []
    for fase in ("quarti", "semifinali", "finale"):
        prossimo = []
        for i in range(0, len(turno) - 1, 2):
            a = turno[i]
            b = turno[-(i + 1)] if fase == "quarti" else turno[i + 1]
            ta = tempi[a.driver_id] + rng.gauss(0.0, 0.30)
            tb = tempi[b.driver_id] + rng.gauss(0.0, 0.30)
            vince, perde = (a, b) if ta <= tb else (b, a)
            duelli.append({"fase": fase, "a": a, "b": b, "ta": ta, "tb": tb,
                           "vince": vince.driver_id})
            prossimo.append(vince)
            perdenti.insert(0, perde)
        turno = prossimo
        if len(turno) <= 1:
            break
    griglia = list(turno) + perdenti + resto
    for i, e in enumerate(griglia, 1):
        e.grid = i
        e.dist = -(i - 1) * 7.0
    return {"griglia": griglia, "gruppi": tabelle, "duelli": duelli, "tempi": tempi}


def misura(gs, track) -> None:
    """Le piste che ha solo la Formula E non le misura nessuno all'avvio.

    Senza misura non si sa dove sono i rettilinei e dove si frena: la scia
    varrebbe dappertutto e i pallini andrebbero a velocita' costante. Si
    misurano la prima volta che servono, con la stessa vettura campione dei
    circuiti di Formula 1; la taratura sul giro vero di Formula E sistema il
    resto.
    """
    if not hasattr(gs, "_ref_car"):
        return
    if not track.zone_map:
        track.calibrate(gs._ref_car())
    elif not getattr(track, "mappa_corta", None):
        # misurata da un salvataggio di prima: si rifanno le mappe, la
        # taratura resta quella
        track.rimisura(gs._ref_car())


def make_eprix(gs, track, team=None, formato: str = "eprix", weather=None,
               treno: str = "") -> EPrix:
    """Prepara un E-Prix: griglia, meteo, energia in cassa."""
    misura(gs, track)
    w = weather or Weather.generate(track, gs.rng)
    corridori = costruisci(gs, track, team, formato)
    assegna_treni(gs, track, corridori, treno)
    q = qualifica(gs, track, corridori)
    for e in corridori:
        e.gomma = 1.0 if e.treno == "gara" else TRENO_QUALI
    sim = EPrix(gs, track, q["griglia"], w, formato=formato, rng=gs.rng)
    sim.qualifica = q
    return sim
