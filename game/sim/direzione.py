"""La direzione gara: le bandiere, e i commissari che le fanno rispettare.

Le bandiere sono quelle dell'Appendice H del Codice sportivo, e valgono uguali
in Formula 1 e in Formula E: per questo stanno qui e non dentro a una delle due
simulazioni. Si dividono in due famiglie, e il gioco le tiene separate.

Quelle della pista parlano a chi passa in un punto. Gialla: rallenta e non si
sorpassa; doppia gialla: c'e' gente in pista, si rallenta molto; gialla a
strisce rosse: da qui in poi si scivola; bianca: davanti c'e' una macchina
lenta; verde: finito, si riparte. Sono pezzi di pista (`Segnale`) con un inizio
e una scadenza.

Quelle della macchina parlano a uno solo. Blu: ti stanno doppiando; bianconera:
ultimo avvertimento, la prossima e' una penalita'; nera col disco arancione:
hai la macchina rotta, ai box subito; nera: la tua gara e' finita.

Rossa e bandiere blu, che spostano la gara e non solo la segnalano, stanno in
`bandiere_gara`; safety car e neutralizzazioni nelle due simulazioni.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..core.penalties import INFRAZIONI

# quanto si va piu' piano nel pezzo di pista sotto alla bandiera
PASSO = {"gialla": 0.94, "doppia": 0.80, "olio": 0.985}
PRIMA, DOPO = 0.06, 0.015       # da dove a dove vale, in quota di giro
OLIO_GIRI = 4                   # l'Appendice H: esposta per almeno quattro giri
OLIO_ERRORE = 1.35              # e su quel pezzo si sbaglia di piu'
VERDE_S = 6.0
MOSTRA_S = 14.0                 # quanto resta accesa quella di una macchina sola
IGNORA = 0.0016                 # quota di chi in una doppia gialla non alza il piede

DANNO_ARANCIO = 38.0            # sopra, la macchina e' un pericolo anche per gli altri
RIPARA_S = 9.0                  # ala nuova e nastro: quello che costa in piu' la sosta
LENTA = 1.055                   # un giro cosi' piu' lento del solito e' una macchina lenta

AVVISI_LIMITI = 3               # al terzo avviso la bianconera, dal quarto si paga
NERA_DOPO = 3                   # contatti gravi puniti nella stessa gara

NOMI = {"gialla": "BANDIERA GIALLA", "doppia": "DOPPIA GIALLA", "olio": "PISTA SCIVOLOSA",
        "bianca": "MACCHINA LENTA", "verde": "PISTA LIBERA", "rossa": "BANDIERA ROSSA",
        "scacchi": "BANDIERA A SCACCHI", "blu": "BANDIERA BLU", "bianconera": "BIANCONERA",
        "arancio": "NERA E ARANCIONE", "nera": "BANDIERA NERA"}


@dataclass
class Segnale:
    tipo: str                    # gialla | doppia | olio | bianca
    dove: float                  # quota di giro del guaio
    fino: float                  # fino a che secondo di gara
    chi: str = ""                # la bianca segue una macchina
    visti: set = field(default_factory=set)      # chi ci e' gia' passato sotto

    def vale(self, f: float) -> bool:
        """Se a quel punto del giro si e' sotto a questa bandiera."""
        return (f - self.dove + PRIMA) % 1.0 <= PRIMA + DOPO


class Commissari:
    """Quello che la direzione gara fa allo stesso modo in tutte e due le gare.

    Chi la usa ha `entrants`, `rng`, `time`, `track`, `track_len`, `weather`,
    `safety_car`, `log`, `radio_say`, e chiama `_apri_direzione` nel costruttore
    e `_direzione` a ogni passo.
    """

    def _apri_direzione(self) -> None:
        self.segnali: list = []
        self.verde_t = 0.0
        self._bagnata_prima = float(self.weather.wet) > 0.05

    # ------------------------------------------------------ la pista
    def segnala(self, tipo: str, e, secondi: float) -> None:
        """Espone una bandiera nel punto in cui sta quella macchina."""
        if e.dist < 0:
            return
        if self.safety_car > 0 and tipo != "olio":
            return                      # c'e' gia' quella per tutta la pista
        dove = e.lap_fraction(self.track_len)
        chi = e.driver_id if tipo == "bianca" else ""
        for s in self.segnali:
            # due guai nello stesso punto sono una bandiera sola, la piu' grave
            if s.tipo == tipo and (s.vale(dove) or s.chi and s.chi == chi):
                s.fino = max(s.fino, self.time + secondi)
                return
        self.segnali.append(Segnale(tipo, dove, self.time + secondi, chi))
        if tipo == "doppia":
            self.log(f"Doppia gialla: {e.name} fermo in un punto pericoloso", "gialla")
        elif tipo == "olio":
            self.log("Gialla a strisce rosse: c'e' dello sporco in traiettoria", "olio")

    def _direzione(self, dt: float) -> None:
        """Quello che scade e quello che comincia, a ogni passo."""
        self.verde_t = max(0.0, self.verde_t - dt)
        for e in self.entrants:
            if e.bandiera_t > 0:
                e.bandiera_t = max(0.0, e.bandiera_t - dt)
                if e.bandiera_t == 0.0:
                    # la nera col disco arancione resta fuori finche' non rientra
                    e.bandiera = "arancio" if e.nera_arancio else ""
        if self.safety_car > 0:
            # neutralizzata tutta la pista, le gialle di settore non servono
            self.segnali = [s for s in self.segnali if s.tipo == "olio" and s.fino > self.time]
        else:
            scaduti = [s for s in self.segnali if s.fino <= self.time]
            if scaduti:
                self.segnali = [s for s in self.segnali if s.fino > self.time]
                if not self.segnali and any(s.tipo in ("gialla", "doppia") for s in scaduti):
                    self.verde_t = VERDE_S
        # le prime gocce non bagnano la pista tutta insieme: un pezzo si', e i
        # commissari lo dicono prima che ci arrivi il primo
        bagnata = float(self.weather.wet) > 0.05
        if bagnata and not self._bagnata_prima:
            vivi = [e for e in self.entrants if e.status == "running" and e.dist > 0]
            if vivi:
                self.segnala("olio", self.rng.choice(vivi), 120.0)
        self._bagnata_prima = bagnata

    def sotto_bandiera(self, e, *tipi) -> bool:
        if not self.segnali:
            return False
        f = e.lap_fraction(self.track_len)
        return any(s.tipo in tipi and s.vale(f) for s in self.segnali)

    def niente_sorpassi(self, e) -> bool:
        return self.sotto_bandiera(e, "gialla", "doppia")

    def passo_bandiere(self, e, dt: float) -> float:
        """Di quanto si alza il piede nel punto dove si e' adesso."""
        if not self.segnali:
            return 1.0
        f, piano = e.lap_fraction(self.track_len), 1.0
        for s in self.segnali:
            if s.tipo in PASSO and s.vale(f):
                piano = min(piano, PASSO[s.tipo])
                if s.tipo == "doppia" and e.driver_id not in s.visti:
                    s.visti.add(e.driver_id)
                    if self.rng.random() < IGNORA * e.aggression / 70.0:
                        self._investigate(e, "bandiere")
        return piano

    def stato_pista(self) -> tuple:
        """(bandiera, scritta) che vale adesso per tutta la pista, la piu'
        importante. ("", "") quando si corre e basta."""
        if getattr(self, "sospesa_t", 0.0) > 0:
            return "rossa", "GARA SOSPESA"
        if getattr(self, "rossa_chiesta", False):
            return "rossa", NOMI["rossa"]
        if self.bandiera_t is not None:
            return "scacchi", NOMI["scacchi"]
        if self.safety_car > 0:
            return ("virtuale" if self.vsc else "sc"), self.NOME_VIRTUALE if self.vsc \
                else "SAFETY CAR"
        for tipo in ("doppia", "gialla"):
            if any(s.tipo == tipo for s in self.segnali):
                return tipo, NOMI[tipo]
        if self.verde_t > 0:
            return "verde", NOMI["verde"]
        for tipo in ("olio", "bianca"):
            if any(s.tipo == tipo for s in self.segnali):
                return tipo, NOMI[tipo]
        return "", ""

    def ferma(self, e, motivo: str) -> None:
        """Una macchina si e' fermata: che bandiere vuole, prima di decidere se
        serve anche la safety car."""
        if motivo == "incidente":
            self.segnala("doppia", e, self.rng.uniform(50.0, 100.0))
            if self.rng.random() < 0.35:
                self.segnala("olio", e, OLIO_GIRI * e.base_lap)     # i pezzi
        else:
            self.segnala(self.rng.choice(("gialla", "doppia")), e,
                         self.rng.uniform(25.0, 60.0))
            if any(x in motivo for x in ("power unit", "olio", "idraulico")):
                self.segnala("olio", e, OLIO_GIRI * e.base_lap)

    def giro_lento(self, e, lt: float) -> None:
        """A fine giro: se una macchina gira molto piu' piano, bianca per chi arriva."""
        if lt > e.base_lap * LENTA and self.weather.wet < 0.05 and self.safety_car <= 0 \
                and e.damage > 15.0 and e.lap % 4 == 0:
            self.segnala("bianca", e, 20.0)

    # ------------------------------------------------------ la macchina
    def mostra(self, e, tipo: str, secondi: float = MOSTRA_S) -> None:
        # la blu non copre quelle che contano di piu'
        if tipo == "blu" and e.bandiera not in ("", "blu"):
            return
        e.bandiera, e.bandiera_t = tipo, secondi

    def controlla_danni(self, e) -> None:
        """La nera col disco arancione: un'ala che penzola non puo' restare in pista."""
        if e.nera_arancio or e.damage < DANNO_ARANCIO or e.status != "running":
            return
        if self.giri_mancanti(e) <= 1:
            return
        e.nera_arancio = True
        self.mostra(e, "arancio", 60.0)
        self.log(f"Nera e arancione a {e.name}: deve rientrare a riparare", "arancio")
        self.radio_say(e, "Bandiera nera col disco arancione: ai box a fine giro, "
                          "dobbiamo riparare.", "muretto")

    def ripara(self, e) -> float:
        """Al box: quanto costa rimettere a posto la macchina."""
        costo = RIPARA_S * (0.7 + e.damage / 100.0)
        e.damage *= 0.15
        e.nera_arancio, e.bandiera, e.bandiera_t = False, "", 0.0
        return costo

    # ------------------------------------------------------ i commissari
    def _investigate(self, e, kind: str) -> None:
        """Apre un'investigazione. I commissari non decidono subito."""
        if e.under_review > 0 or e.status != "running":
            return
        e.under_review = self.rng.uniform(25.0, 70.0)
        e.review_kind = kind
        self.log(f"{e.name} sotto investigazione: "
                 f"{INFRAZIONI.get(kind, {}).get('label', kind).lower()}", "warn")

    def _resolve_reviews(self, dt: float) -> None:
        """Le decisioni arrivano dopo qualche minuto, come in pista."""
        for e in self.entrants:
            if e.under_review <= 0:
                continue
            e.under_review -= dt
            if e.under_review > 0:
                continue
            kind, e.review_kind = e.review_kind, ""
            meta = INFRAZIONI.get(kind, {})
            # un pilota pulito viene creduto piu' facilmente
            scusante = 0.10 + 0.35 * (e.consistency / 100.0)
            if self.rng.random() < scusante:
                if kind in ("contatto", "contatto_lieve") and e.status == "running":
                    # non e' abbastanza per una penalita', ma se la segnano
                    self.mostra(e, "bianconera")
                    self.log(f"Bianconera a {e.name}: comportamento antisportivo, "
                             f"alla prossima si paga", "bianconera")
                else:
                    self.log(f"{e.name}: nessun provvedimento", "info")
                continue
            secondi = meta.get("secondi", 5.0)
            if e.status == "finished":
                # ha gia' tagliato il traguardo: non c'e' piu' una sosta dove
                # scontarli, e vanno dritti sul tempo finale
                e.finished_time += secondi
            else:
                e.penalty_pending += secondi
            e.penalty_total += secondi
            e.penalties_given.append(kind)
            self.log(f"PENALITA': {secondi:.0f} secondi a {e.name} - "
                     f"{meta.get('label', kind).lower()}", "pen")
            if e.penalties_given.count("contatto") >= NERA_DOPO and e.status == "running":
                e.status, e.dnf_reason = "retired", "squalificato"
                self.mostra(e, "nera", 60.0)
                self.log(f"BANDIERA NERA: {e.name} e' squalificato", "nera")

    def _track_limits(self, e, dt: float) -> None:
        """Uscite di pista ripetute: avvisi, poi la bianconera, poi si paga."""
        if e.status != "running" or self.safety_car > 0:
            return
        # Probabilita' al secondo, tarata perche' un pilota medio raccolga circa
        # un avvertimento a gara: servendone quattro per la penalita', ne esce
        # qualcuna sparsa nell'arco del weekend, non una a ogni curva.
        rischio = (100.0 - e.consistency) * 0.0000060 * (0.6 + 0.9 * e.push_mode)
        rischio *= 1.0 + 0.8 * self.track.traits.get("bumpiness", 0.4)
        if self.rng.random() >= rischio * dt:
            return
        e.track_warnings += 1
        if e.track_warnings > AVVISI_LIMITI:
            self._investigate(e, "limiti_pista")
        elif e.track_warnings == AVVISI_LIMITI:
            self.mostra(e, "bianconera")
            self.log(f"Bianconera a {e.name}: ancora una volta fuori dai limiti e "
                     f"sono secondi", "bianconera")
            self.radio_say(e, "Bandiera bianconera per i limiti della pista: "
                              "la prossima e' penalita'.", "muretto")
        else:
            self.log(f"{e.name}: avvertimento per i limiti della pista "
                     f"({e.track_warnings})", "info")

    def errore_in_pista(self, e) -> float:
        """Quanto si sbaglia di piu' con dello sporco in giro."""
        return OLIO_ERRORE if any(s.tipo == "olio" for s in self.segnali) else 1.0
