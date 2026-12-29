"""Vettura: componenti, usura, assetto e statistiche derivate."""
from __future__ import annotations

from dataclasses import dataclass, field

from .. import config as C
from . import concetti as DIS

# Le grandezze fisiche derivate sono scritte come "centro + scala * qualita'":
# il centro e' la macchina media della griglia, la scala dice quanto separa la
# migliore dalla peggiore. Sono tarate perche' fra la prima e l'ultima vettura
# ci sia quello che si vede in pista - due secondi e mezzo scarsi su un giro da
# novanta - e perche' nessuna delle cinque grandezze da sola faccia il campione:
# chi ha il carico e non ha la potenza vince dove si curva e perde dove si tira.
#
# Assetto: ogni voce va da 0 a 100. L'ottimo dipende dalla pista.
# Quanto costa, e dove, avere una manopola fuori finestra. Sono i canali per
# cui quell'errore arriva alla fisica: l'aderenza meccanica - che il modello di
# giro usa per il limite in curva e per la trazione in uscita - e la frenata.
# Un'altezza da terra sbagliata tocca tutte e due, perche' una macchina che
# stanca il fondo non tiene in curva e non e' stabile in staccata.
#
# Il livello di tutti e cinque e' tarato perche' un assetto completamente
# sbagliato costi quanto costava prima - un secondo e tre a Barcellona - e non
# di piu': la forma cambia, la somma no. Senza questa taratura la forbice della
# qualifica si allargava di quattro decimi fra il primo e il decimo, su una
# metrica che era gia' piu' larga del vero.
#
# I numeri della frenata sono piu' grossi degli altri e non e' un errore: le
# staccate sono una fetta piccola del giro, quindi per valere i due o tre
# decimi che valgono in pista devono togliere parecchio dove agiscono. Con la
# penalita' calibrata come le altre la ripartizione sbagliata costava quattro
# centesimi, cioe' niente.
PENA_GRIP_ALTEZZA = 0.014
PENA_GRIP_RIGIDEZZA = 0.012
PENA_GRIP_CAMPANATURA = 0.015
PENA_FRENI_RIPARTIZIONE = 0.085
PENA_FRENI_ALTEZZA = 0.025

# Quanta affidabilita' costa un pezzo disegnato al limite, per ogni punto di
# delicatezza: con quattro o cinque pezzi tirati sono tre o quattro ritiri in
# piu' ogni cento gare.
PENA_DELICATO = 0.008

SETUP_KEYS = {
    "wing":        "Carico alare",
    "ride_height": "Altezza da terra",
    "stiffness":   "Rigidezza sospensioni",
    "camber":      "Campanatura",
    "gearing":     "Rapporti al cambio",
    "brake_bias":  "Ripartizione di frenata",
}


# Quanto pesa ogni pezzo sul tempo sul giro. Non e' un'opinione: e' misurato
# alzando di tre punti un pezzo alla volta e guardando il cronometro su tutti e
# ventiquattro i circuiti, sulla prima e sull'ultima macchina della griglia. Se
# si tocca il modello di giro si rimisura, se no l'indice che si legge a schermo
# racconta una macchina che non c'e' piu'.
PESO_PEZZI = {
    "floor": 0.218, "rear_wing": 0.156, "chassis": 0.112, "sidepods": 0.110,
    "front_wing": 0.101, "suspension": 0.096, "active_aero": 0.062,
    "brakes": 0.057, "cooling": 0.047, "gearbox": 0.041,
}


# A cosa serve ogni pezzo, dominio per dominio. Non e' una tassonomia: e' dove
# quel pezzo sposta il cronometro. Il fondo lavora quando la macchina va forte,
# le sospensioni quando va piano, il cambio in uscita di curva, i freni in
# staccata. Da qui viene il carattere di una vettura, e da qui si capisce cosa
# serve sviluppare per la pista di domenica prossima.
DOMINI_PEZZO = {
    "floor":       {"veloci": 1.00, "medie": 0.55, "lente": 0.15},
    "front_wing":  {"medie": 0.75, "lente": 0.55, "veloci": 0.35},
    "rear_wing":   {"veloci": 0.75, "medie": 0.45, "trazione": 0.35},
    "sidepods":    {"veloci": 0.45, "medie": 0.35},
    "active_aero": {"veloci": 0.65, "medie": 0.25},
    "suspension":  {"lente": 0.95, "trazione": 0.65, "frenata": 0.35},
    "chassis":     {"lente": 0.45, "medie": 0.45, "frenata": 0.35},
    "gearbox":     {"trazione": 0.95},
    "brakes":      {"frenata": 0.85, "lente": 0.20},
    "cooling":     {},
}

# Quanto pesa il carattere: un pezzo sei punti sopra la media della sua
# macchina vale circa il due per cento di aderenza in piu' nel suo dominio.
FORZA_DOMINIO = 0.30

# Quanto pesa ogni dominio in un giro medio del calendario, misurato sulle
# ventiquattro piste: si da' l'un per cento di aderenza in piu' in un dominio
# alla volta e si guarda quanto scende il giro. Serve a tenere il carattere a
# somma zero su quello che conta davvero e non su cinque caselle uguali. Se
# questi numeri sono sbagliati un pezzo migliore puo' far andare piu' piano:
# e' successo coi freni, quando la frenata qui valeva quasi il triplo del vero.
QUOTA_DOMINIO = {"lente": 0.286, "medie": 0.335, "veloci": 0.152,
                 "trazione": 0.140, "frenata": 0.087}


@dataclass
class Part:
    perf: float
    condition: float = 100.0   # 0-100, scende con usura e danni
    upgrade_progress: float = 0.0
    # su cosa e' stata disegnata questa specifica: un fondo puo' nascere per le
    # curve veloci o per la trazione, e non e' la stessa cosa
    focus: str = ""
    # il concetto e le scelte con cui e' nato (vedi concetti.py); vuoto vuol dire
    # la strada di mezzo su tutto
    disegno: dict = field(default_factory=dict)

    @property
    def effective(self) -> float:
        return self.perf * (0.55 + 0.45 * self.condition / 100.0)

    def domains(self, key: str) -> dict:
        """Dove lavora questo pezzo, tenuto conto di come e' stato disegnato."""
        base = dict(DOMINI_PEZZO.get(key, {}))
        if not self.focus:
            return base
        base[self.focus] = base.get(self.focus, 0.0) * 1.5 + 0.30
        tot = sum(base.values()) or 1.0
        atteso = sum(DOMINI_PEZZO.get(key, {}).values()) or 1.0
        # la somma resta quella: un pezzo specializzato non e' un pezzo migliore
        return {d: w * atteso / tot for d, w in base.items()}


@dataclass
class Car:
    parts: dict = field(default_factory=dict)     # nome -> Part
    engine: dict = field(default_factory=dict)    # stats del motorista
    setup: dict = field(default_factory=dict)     # SETUP_KEYS -> 0..100
    setup_quality: float = 0.5                    # 0..1, quanto e' azzeccato
    _setup_cost: float = 0.0                      # quanto si perde, 0..1
    fuel_kg: float = 0.0
    reg_downforce_index: float = 0.70
    active_aero_allowed: bool = True
    mass_base: float = C.CAR_MASS_KG              # peso minimo regolamentare
    pu_integration: float = 0.25                  # 0 cliente .. 1 costruttore
    # come il regolamento in vigore ripartisce e limita la potenza: sono i
    # numeri che una modifica al regolamento sposta, e da qui arrivano al
    # modello di giro senza passare da variabili globali
    quota_elettrica: float = C.QUOTA_ELETTRICA
    v_taglio: float = C.V_TAGLIO_ERS              # m/s, dove la spinta cala
    v_fine: float = C.V_FINE_ERS                  # m/s, dove finisce
    recupero_max_mj: float = C.RECUPERO_MAX_MJ    # tetto al recupero di un giro
    reg_grip: float = 1.0                         # quanta aderenza concede la gomma
    potenza_reg: float = 1.0                      # quanta potenza concede l'architettura
    potenza_max_w: float = C.POWER_W              # il tetto del regolamento, in watt
    deploy: float = 1.0          # quanta spinta elettrica la centralina mette a terra
    consumo_rel: float = 1.0     # quanta benzina serve, in quote di quella di riferimento
    # dove lavora meglio ogni scelta di disegno su questa macchina (concetti.py):
    # e' la verita', e a schermo ci arriva solo la stima che ne fa il reparto
    strada: dict = field(default_factory=dict)
    # quello che ci mettono sopra le invenzioni, e quello che la federazione toglie
    # (core/invenzioni.py): stessi tratti dei disegni, gia' sommati
    inventato: dict = field(default_factory=dict)
    balance: float = 0.0     # -1 macchina piantata dietro, +1 nervosa davanti

    # tratti messi a mano per misurare quanto vale un punto di ognuno: li usa
    # l'officina sulla vettura di riferimento, in gara e' sempre vuoto
    prova_tratti = None

    # ------------------------------------------------------------------ init
    @classmethod
    def build(cls, team_car: dict, engine: dict, reg: dict) -> "Car":
        parts = {k: Part(float(v)) for k, v in team_car.items()}
        aero = reg.get("aero", {})
        c = cls(
            parts=parts,
            # riferimento vivo al motorista, non una copia: cosi' lo sviluppo
            # della power unit arriva a tutte le vetture che la montano
            engine=engine,
            setup={k: 50.0 for k in SETUP_KEYS},
            reg_downforce_index=aero.get("downforce_index", 0.70),
            active_aero_allowed=aero.get("active_aero", True),
            mass_base=float(reg.get("min_weight_kg", C.CAR_MASS_KG)),
        )
        mod = (reg.get("power_unit", {}) or {}).get("modello", {}) or {}
        c.quota_elettrica = float(mod.get("quota_elettrica", C.QUOTA_ELETTRICA))
        c.v_taglio = float(mod.get("v_taglio_kmh", C.V_TAGLIO_ERS * 3.6)) / 3.6
        c.v_fine = float(mod.get("v_fine_kmh", C.V_FINE_ERS * 3.6)) / 3.6
        c.recupero_max_mj = float(mod.get("recupero_max_mj", C.RECUPERO_MAX_MJ))
        c.reg_grip = float(reg.get("grip_multiplier", 1.0))
        c.potenza_reg = float(mod.get("potenza_rel", 1.0))
        # il tetto e' quello del regolamento tecnico, non un numero nostro: la
        # somma di quanto puo' dare il termico e di quanto puo' dare
        # l'elettrico. Nessuna power unit lo supera
        pu = reg.get("power_unit", {}) or {}
        tetto = float(pu.get("ice_kw", 400)) + float(pu.get("electric_kw", 350))
        c.potenza_max_w = max(1.0, tetto) * 1000.0
        # e la ripartizione fra i due e' la loro, non una taratura
        if pu.get("electric_kw") and tetto > 0:
            c.quota_elettrica = float(pu["electric_kw"]) / tetto
        # una power unit che recupera meglio arriva piu' vicina al tetto di
        # recupero del regolamento: e' li' che si vede l'hardware fatto bene -
        # batteria, freno elettrico, raffreddamento
        c.recupero_max_mj = c.recupero_max_mj * (0.72 + 0.28 * min(
            1.0, float(engine.get("recupero", engine.get("ers", 85))) / 100.0))
        # e la centralina decide quanta di quell'energia finisce davvero a
        # terra dove serve: il taglio pulito fra termico ed elettrico, la
        # gestione del pedale, il passaggio di consegne. Nessuno arriva al
        # cento per cento
        c.deploy = 0.90 + 0.10 * min(
            1.0, float(engine.get("software", engine.get("ers", 85))) / 100.0)
        # e quanta benzina serve per fare la gara: un motore che consuma meno
        # parte piu' leggero, e sono chili veri
        c.consumo_rel = 1.0 - 0.10 * (min(
            1.0, float(engine.get("efficiency", 85)) / 100.0) - 0.85) / 0.15
        return c

    def p(self, key: str) -> float:
        part = self.parts.get(key)
        return part.effective if part else 60.0

    # --------------------------------------------------------- derivate base
    @property
    def tratti(self) -> dict:
        """Quello che le scelte di disegno aggiungono e tolgono, tutte insieme."""
        if self.prova_tratti is not None:
            return {"carico": 0.0, "resistenza": 0.0, "peso": 0.0, **self.prova_tratti}
        tot = DIS.somma({k: p.disegno for k, p in self.parts.items() if p.disegno},
                        self.strada)
        for t, v in self.inventato.items():
            tot[t] = tot.get(t, 0.0) + v
        return tot

    @property
    def mass_extra(self) -> float:
        return self.fuel_kg + self.tratti["peso"]

    @property
    def downforce(self) -> float:
        """Moltiplicatore su ClA di riferimento."""
        # il fondo e' la macchina: da li' viene la maggior parte del carico, e
        # l'ala posteriore non va contata due volte perche' pesa gia' tanto
        # sulla resistenza
        base = (0.42 * self.p("floor") + 0.20 * self.p("front_wing")
                + 0.16 * self.p("rear_wing") + 0.12 * self.p("sidepods")
                + 0.10 * self.p("chassis")) / 100.0
        aa = self.p("active_aero") / 100.0 if self.active_aero_allowed else 0.0
        wing = 0.62 + 0.74 * (self.setup.get("wing", 50.0) / 100.0)
        idx = self.reg_downforce_index / 0.70
        # La forbice fra la macchina piu' carica e la meno carica della griglia
        # e' di una decina di punti percentuali, non di venticinque: adesso che
        # il carico paga quanto paga davvero nelle curve veloci, una forbice
        # larga il doppio spalancava i distacchi a Spa e in Catalogna.
        return ((0.698 + 0.700 * base) * wing * idx * (1.0 + 0.07 * aa)
                * (1.0 + 0.01 * self.tratti["carico"]))

    @property
    def drag(self) -> float:
        # l'ala che da' carico si porta dietro la sua resistenza, quasi in
        # proporzione: e' il motivo per cui esiste un'ala giusta per ogni pista
        # invece di metterla sempre al massimo
        wing = 0.57 + 0.90 * (self.setup.get("wing", 50.0) / 100.0)
        eff = (0.45 * self.p("rear_wing") + 0.30 * self.p("sidepods")
               + 0.25 * self.p("cooling")) / 100.0
        aa = 0.94 if self.active_aero_allowed else 1.0
        # e lo impacchetta piu' stretto, con meno resistenza all'avanzamento
        integ = 1.0 - 0.018 * self.pu_integration
        return (wing * (1.214 - 0.315 * eff) * aa * integ
                * (1.0 + 0.01 * self.tratti["resistenza"]))

    @property
    def power(self) -> float:
        """Quanto del tetto di potenza questa power unit riesce davvero a dare.

        Non e' un moltiplicatore libero: il regolamento fissa quanto puo' dare
        il termico e quanto l'elettrico, e nessuno puo' superare quella somma.
        Quello che separa una power unit buona da una scarsa e' quanto ci va
        vicino - e quanto spesso ce la tiene - non di quanto la supera. Nel
        mondo vero fra la migliore e la peggiore ballano pochi punti
        percentuali di potenza di picco; il resto della differenza sta nei
        consumi, nel recupero e nell'affidabilita', che stanno altrove.
        """
        e = self.engine
        pu = (0.62 * e.get("power", 85) + 0.38 * e.get("ers", 85)) / 100.0
        cooling = 0.97 + 0.04 * (self.p("cooling") / 100.0)
        gears = 0.98 + 0.03 * (self.p("gearbox") / 100.0)
        # chi costruisce il motore lo sfrutta meglio: mappature, raffreddamento
        # e trasmissione sono disegnati sullo stesso tavolo
        integ = 1.0 + 0.008 * self.pu_integration
        val = pu * cooling * gears * integ
        quota = (val - C.PU_BASSO) / max(1e-6, C.PU_ALTO - C.PU_BASSO)
        return C.PU_MINIMO + (1.0 - C.PU_MINIMO) * max(0.0, min(1.0, quota))

    @property
    def mech_grip(self) -> float:
        base = (0.42 * self.p("suspension") + 0.36 * self.p("chassis")
                + 0.22 * self.p("gearbox")) / 100.0
        # L'aderenza meccanica separa le macchine molto meno dell'aerodinamica:
        # sospensioni e telaio sono simili per tutti, il fondo no. Con la
        # forbice larga di prima un punto di sospensione valeva tre di fondo,
        # che e' il contrario di quello che succede.
        # e quanto l'assetto toglie: campanatura, altezza e rigidezza fuori
        # finestra si pagano qui, cioe' in curva e in trazione all'uscita
        return ((0.981 + 0.060 * base) * self.reg_grip
                * (1.0 - float(getattr(self, "_pena_grip", 0.0))))

    @property
    def braking(self) -> float:
        base = (0.70 * self.p("brakes") + 0.30 * self.p("suspension")) / 100.0
        # la ripartizione sbagliata si paga tutta qui: in staccata, dove una
        # delle due ruote arriva al limite molto prima dell'altra
        return (0.790 + 0.300 * base) * (1.0 - float(getattr(self, "_pena_freni", 0.0)))

    @property
    def domain_bias(self) -> dict:
        """L'aderenza che questa macchina ha in ogni dominio, attorno a 1.

        Non e' quanto e' forte: e' dove. Si guarda quali pezzi sono meglio del
        resto della macchina - un fondo migliore del suo telaio, un cambio
        migliore dei suoi freni - e si vede in che parte del giro quel vantaggio
        si trasforma in tempo. Due vetture con la stessa media vanno forte in
        posti diversi.
        """
        vals = [p.effective for p in self.parts.values()]
        if not vals:
            return {}
        medio = sum(vals) / len(vals)
        b = {}
        for k, p in self.parts.items():
            scarto = (p.effective - medio) / 100.0
            for dom, w in p.domains(k).items():
                b[dom] = b.get(dom, 0.0) + w * scarto
        if not b:
            return {}
        # e poi come sono disegnati: qui il segno e' quello della scelta, che il
        # pezzo sia meglio o peggio del resto della macchina
        for dom, v in self.tratti.items():
            if dom in QUOTA_DOMINIO:
                b[dom] = b.get(dom, 0.0) + v / 100.0
        # il carattere e' una forma, non un livello: si centra su quanto pesa
        # ogni dominio in un giro medio, cosi' un pezzo migliore sposta dove si
        # e' forti senza regalare o togliere velocita' in assoluto
        centro = sum(QUOTA_DOMINIO.get(d, 0.2) * v for d, v in b.items())
        centro /= max(1e-6, sum(QUOTA_DOMINIO.get(d, 0.2) for d in b))
        return {d: 1.0 + FORZA_DOMINIO * (v - centro) for d, v in b.items()}

    @property
    def reliability(self) -> float:
        """0..1, probabilita' di NON rompersi in una gara.

        Fra la power unit piu' solida e quella piu' fragile ci passa quasi il
        doppio dei guasti: e' una delle ragioni per cui un motorista lo si
        sceglie, e non solo per i cavalli. Il resto lo dice come sta messa la
        macchina - un pezzo malandato e' un pezzo che cede.
        """
        mech = sum(self.parts[k].condition for k in self.parts) / (100.0 * max(1, len(self.parts)))
        eng = self.engine.get("reliability", 85) / 100.0
        # chi ha disegnato tutto al limite rompe di piu', chi ha scelto comodo meno
        fragile = sum(DIS.tratti_di(k, p.disegno)["delicato"]
                      for k, p in self.parts.items() if p.disegno)
        fragile += self.inventato.get("delicato", 0.0)
        return max(0.30, min(0.995, 0.22 + 0.46 * mech + 0.32 * eng
                             - PENA_DELICATO * max(-4.0, min(6.0, fragile))))

    @property
    def rating(self) -> float:
        """Indice sintetico 0-100 per le schermate di riepilogo.

        I pezzi non contano uguale: mezzo punto di fondo vale piu' di mezzo
        punto di raffreddamento. I pesi sono misurati sul modello di giro -
        quanto sposta il cronometro cambiare quel pezzo - cosi' il numero che
        si legge a schermo e' d'accordo con quello che succede in pista.
        """
        peso = tot = 0.0
        for k, p in self.parts.items():
            w = PESO_PEZZI.get(k, 0.05)
            tot += w * p.effective
            peso += w
        car = tot / max(1e-6, peso)
        eng = (self.engine.get("power", 85) + self.engine.get("ers", 85)) / 2.0
        return 0.72 * car + 0.28 * eng

    # ------------------------------------------------------------- assetto
    def optimal_setup(self, track, driver=None, cond=None) -> dict:
        """L'assetto ideale su questo circuito, per questo pilota, con questo tempo.

        Senza pilota e' l'ottimo del tracciato e basta - quello che scrive il
        reparto sulla carta. Con un pilota ci si somma il suo stile di guida,
        ed e' per quello che due compagni di squadra non vogliono la stessa
        macchina. Con le condizioni ci si somma la giornata: sull'acqua e
        nell'aria sottile del Messico l'assetto giusto e' un altro.
        """
        base = self._track_optimum(track, cond)
        if driver is None:
            return base
        from ..core import driving
        off = driving.offsets(driver)
        return {k: max(0.0, min(100.0, v + off.get(k, 0.0))) for k, v in base.items()}

    def _track_optimum(self, track, cond=None) -> dict:
        """L'ottimo del tracciato, spostato da com'e' fatta la macchina e dal tempo.

        Un pacchetto che fa girare di piu' la vettura sposta anche dove sta la
        finestra: si frena piu' avanti e si porta un filo meno carico. Per
        questo dopo un aggiornamento l'assetto va ritrovato davvero.
        """
        t = track.traits
        b = max(-1.0, min(1.0, self.balance))
        base = self._optimum_raw(t, track)
        base["brake_bias"] = max(0.0, min(100.0, base["brake_bias"] + 5.0 * b))
        base["wing"] = max(0.0, min(100.0, base["wing"] - 3.0 * b))
        if cond is not None:
            base = self._weather_shift(base, cond)
        return {k: max(0.0, min(100.0, v)) for k, v in base.items()}

    def _weather_shift(self, base: dict, cond) -> dict:
        """Come la giornata sposta la finestra d'assetto.

        Dove l'aria e' sottile il carico non c'e': si mette l'ala grande e si
        prende comunque meno carico che altrove col cucchiaio. Sul bagnato si
        alza la macchina, la si ammorbidisce e si carica, perche' li' il tempo
        lo fa la trazione e non la percorrenza.
        """
        rho = float(getattr(cond, "rho", C.RHO))
        wet = float(getattr(cond, "wet", 0.0))
        aria = C.RHO / max(0.5, rho) - 1.0          # 0 sul mare, +0.30 in Messico
        base["wing"] += 42.0 * aria + 16.0 * wet
        base["gearing"] += 14.0 * aria
        base["ride_height"] += 22.0 * wet
        base["stiffness"] -= 20.0 * wet
        base["camber"] -= 10.0 * wet
        base["brake_bias"] -= 8.0 * wet
        return base

    def _optimum_raw(self, t, track=None) -> dict:
        # l'ala non e' un'opinione: e' il punto in cui il carico che si guadagna
        # in curva vale piu' della resistenza che si paga in fondo al rettilineo,
        # e quel punto lo trova il modello di giro, circuito per circuito
        ala = getattr(track, "wing_ref", None)
        if ala is None:
            ala = 100.0 * min(1.0, max(0.0, t["downforce"]))
        # i rapporti li trova il modello di giro provandoli in fondo al
        # rettilineo piu' lungo; il carattere del circuito e' il ripiego per
        # quando quella misura non c'e' ancora
        marce = getattr(track, "gearing_ref", None)
        if marce is None:
            marce = 100.0 * min(1.0, max(0.0, t["power"]))
        return {
            "wing":        float(ala),
            "ride_height": 100.0 * min(1.0, max(0.0, 0.28 + 0.62 * t["bumpiness"])),
            "stiffness":   100.0 * min(1.0, max(0.0, 0.72 - 0.50 * t["bumpiness"] + 0.18 * t["downforce"])),
            "camber":      100.0 * min(1.0, max(0.0, 0.35 + 0.45 * t["downforce"] - 0.15 * t["power"])),
            "gearing":     float(marce),
            "brake_bias":  100.0 * min(1.0, max(0.0, 0.35 + 0.40 * t["braking"])),
        }

    def evaluate_setup(self, track, driver=None, cond=None) -> float:
        """Quanto la macchina e' dentro alla finestra, e quanto costa esserne fuori.

        Non tutte le regolazioni contano uguale dappertutto: l'altezza da terra
        la si paga dove l'asfalto e' sconnesso, i rapporti dove si tira, la
        ripartizione di frenata dove si stacca forte. Il carico alare e i
        rapporti fanno storia a se': quelli li pesa gia' il modello di giro -
        l'ala in resistenza e percorrenza, le marce in limitatore e ripresa -
        e contarli due volte sarebbe barare.
        """
        opt = self.optimal_setup(track, driver, cond)
        t = track.traits
        pesi = {
            "wing":        0.6 + 0.8 * t.get("downforce", 0.5),
            "ride_height": 0.5 + 1.0 * t.get("bumpiness", 0.4),
            "stiffness":   0.6 + 0.9 * t.get("bumpiness", 0.4),
            "camber":      0.5 + 0.9 * t.get("tyre_wear", 0.6),
            "gearing":     0.5 + 0.9 * t.get("power", 0.5),
            "brake_bias":  0.5 + 1.0 * t.get("braking", 0.5),
        }
        tot = peso_tot = 0.0
        fuori_di = {}
        for k, ideale in opt.items():
            p = pesi.get(k, 1.0)
            fuori = min(1.0, (abs(self.setup.get(k, 50.0) - ideale) / 40.0) ** 1.4)
            fuori_di[k] = fuori
            tot += p * fuori
            peso_tot += p
        self.setup_quality = max(0.0, 1.0 - tot / max(1e-6, peso_tot))
        # E adesso il pezzo che conta: dove si paga. Sbagliare l'assetto non
        # rende la macchina uniformemente piu' lenta, la rende peggiore in un
        # posto preciso - e' questo che rende l'assetto un compromesso e non
        # una tassa. La ripartizione di frenata sbagliata blocca una ruota in
        # staccata e non toglie niente sul dritto; la campanatura sbagliata si
        # sente in curva e sulla spalla della gomma; altezza e rigidezza si
        # pagano dove la macchina deve appoggiarsi.
        #
        # Prima erano quattro manopole che finivano tutte in un numero solo,
        # moltiplicato uniformemente su tutto il giro. Il modello di giro
        # invece ha gia' i canali giusti - limite laterale per assale,
        # trasferimento di carico, frenata - e adesso ci passano dentro.
        self._pena_grip = (PENA_GRIP_ALTEZZA * fuori_di.get("ride_height", 0.0)
                           + PENA_GRIP_RIGIDEZZA * fuori_di.get("stiffness", 0.0)
                           + PENA_GRIP_CAMPANATURA * fuori_di.get("camber", 0.0))
        self._pena_freni = (PENA_FRENI_RIPARTIZIONE * fuori_di.get("brake_bias", 0.0)
                            + PENA_FRENI_ALTEZZA * fuori_di.get("ride_height", 0.0))
        # e quello che resta e' il fastidio generico: la macchina fuori
        # finestra e' scomoda, e una macchina scomoda non la si guida al limite
        self._setup_cost = sum(fuori_di.get(k, 0.0) for k in
                               ("ride_height", "stiffness", "camber", "brake_bias")) / 4.0
        return self.setup_quality

    def apply_setup_effects(self):
        """Quanto si perde al giro per la sola scomodita', da 0 a 0.4 per cento.

        Poco, adesso: il grosso di quello che costa un assetto sbagliato non
        passa piu' di qui, passa dall'aderenza e dalla frenata, dove si sente
        nel posto giusto del giro invece che dappertutto.
        """
        return 1.0 - 0.004 * float(getattr(self, "_setup_cost", 0.0))

    # --------------------------------------------------------------- usura
    def wear(self, amount: float, track) -> None:
        rough = 0.6 + 0.8 * track.traits.get("bumpiness", 0.4)
        for k, part in self.parts.items():
            # un pezzo disegnato al limite si consuma prima di uno disegnato comodo
            fragile = 1.0 + 0.45 * max(-1.4, min(1.6, DIS.tratti_di(k, part.disegno)["delicato"]))
            part.condition = max(0.0, part.condition - amount * rough * fragile
                                 * (0.6 + 0.8 * _wear_bias(k)))

    def damage(self, key: str, amount: float) -> None:
        if key in self.parts:
            self.parts[key].condition = max(0.0, self.parts[key].condition - amount)

    def repair_cost(self) -> float:
        """Costo in M$ per riportare tutto al 100%."""
        tot = 0.0
        for k, part in self.parts.items():
            missing = (100.0 - part.condition) / 100.0
            tot += missing * C.CAR_PARTS[k]["cost"] * 0.55
        return round(tot, 3)

    def repair_all(self) -> float:
        cost = self.repair_cost()
        for part in self.parts.values():
            part.condition = 100.0
        return cost


_WEAR_BIAS = {
    "front_wing": 1.3, "floor": 1.4, "brakes": 1.5, "gearbox": 1.1,
    "suspension": 1.2, "rear_wing": 0.9, "chassis": 0.5, "sidepods": 0.7,
    "cooling": 0.8, "active_aero": 1.0,
}


def _wear_bias(key: str) -> float:
    return _WEAR_BIAS.get(key, 1.0)
