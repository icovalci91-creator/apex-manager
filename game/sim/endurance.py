"""Una gara di endurance vista dal muretto.

Non e' un gran premio lungo. Qui il sorpasso non lo decide nessuno staccando
piu' tardi: lo decidono le soste. Quanta energia resta, se le gomme fanno un
altro turno, chi sale al posto di chi guida da tre ore, se fermarsi adesso che
c'e' la bandiera gialla. Quindi non si simulano i duelli metro per metro: si
simula quello su cui il muretto puo' mettere le mani, e il resto e' passo.

Corre solo la classe in cui c'e' la nostra macchina; l'altra la calcola
`core.wec` come ha sempre fatto. La forza di partenza dei programmi e' la
stessa, il Balance of Performance schiaccia le differenze di velocita', e chi
non vuole starci dietro lascia fare al capo del muretto: il risultato medio e'
quello di una tappa simulata.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

# il giro di una Hypercar, in secondi, su ogni tappa del calendario
GIRI = {"qatar": 101.0, "imola": 92.0, "spa": 125.0, "lemans": 208.0,
        "saopaulo": 85.0, "cota": 113.0, "fuji": 91.0, "bahrain": 109.0}
GT3_PIU_LENTA = 1.13

# il passo
PASSO_PUNTO = 0.00036       # quanto vale un punto di forza, in quota di giro
PILOTA_PUNTI = 0.35         # un punto di pilota ne vale un terzo di programma (come in wec)
RITMO = {-1: 0.0036, 0: 0.0, 1: -0.0036}          # conserva, normale, spinge
RITMO_NOMI = {-1: "Conserva", 0: "Normale", 1: "Spingi"}
CONSUMO = {-1: 0.91, 0: 1.0, 1: 1.10}
USURA = {-1: 0.80, 0: 1.0, 1: 1.28}
RISCHIO = {-1: 0.65, 0: 1.0, 1: 1.6}

# la macchina
SERBATOIO_H = 0.92          # un pieno di energia: cinquantacinque minuti
GOMMA_H = 1.95              # un treno: due turni, il secondo a fatica
GOMMA_PERDE = 0.0115        # quanto si va piano a gomma finita
DANNO_PERDE = 0.016

# Le slick. Il fornitore ne ha tre, pensate per tre temperature d'asfalto, e ne porta
# due per gara e tutte e tre a Le Mans, dove fra il pomeriggio e le quattro di notte ci
# sono venti gradi. Le termocoperte sono vietate: chi cambia gomme esce su un pezzo di
# plastica, e il giro di uscita costa tanto di piu' quanto piu' la mescola e' dura.
#   passo  quota di giro contro la media, nella sua temperatura
#   dura   quanto resiste contro la media
#   asfalto la temperatura per cui e' nata; fuori da li' rende meno, e col caldo si consuma
#   fredda secondi persi nel giro di uscita, su un giro da cento
SLICK = {
    "soft": {"nome": "Morbida", "passo": -0.0012, "dura": 0.97, "asfalto": 20.0, "fredda": 5.5},
    "medium": {"nome": "Media", "passo": 0.0, "dura": 1.10, "asfalto": 32.0, "fredda": 9.0},
    "hard": {"nome": "Dura", "passo": 0.0012, "dura": 1.30, "asfalto": 44.0, "fredda": 11.5},
}
FUORI_PASSO = 0.00040       # per ogni grado oltre i sei di tolleranza
FUORI_USURA = 0.035
TOLLERANZA = 6.0
ASFALTO = {"qatar": 32.0, "imola": 28.0, "spa": 23.0, "lemans": 33.0, "saopaulo": 38.0,
           "cota": 40.0, "fuji": 27.0, "bahrain": 34.0}
NOTTE_GRADI = 17.0
# Quanti treni nuovi per la gara: uno ogni due turni e uno di scorta. Finiti quelli si
# rimonta il meno consumato.
TRENO_OGNI_H = 1.95
NOMI_GOMMA = {**{k: g["nome"] for k, g in SLICK.items()}, "pioggia": "Da pioggia"}


def porta(tappa: dict, classe: str) -> tuple:
    """Che slick ci sono in questa tappa. Le LMGT3 ne hanno una sola."""
    if classe != "hypercar":
        return ("medium",)
    if float(tappa.get("durata_h", 6)) > 12:
        return ("soft", "medium", "hard")
    base = ASFALTO.get(tappa.get("id", ""), 32.0)
    return ("soft", "medium") if base < 31.0 else ("medium", "hard")


def treni_gara(ore: float) -> int:
    """Quanti treni nuovi, compreso quello del via."""
    return int(math.ceil(ore / TRENO_OGNI_H)) + 1
SBAGLIATA = 0.055           # slick sul bagnato, o gomme da pioggia sull'asciutto

# la gente
FRESCO_H = 2.0              # fin qui il pilota rende il suo
STANCO_PERDE = 0.0020       # poi perde questo ogni ora
GUIDA_MAX_H = 4.0           # e a quattro ore il regolamento lo fa scendere

# i box
SOSTA_S = 62.0              # entrare, fare il pieno, uscire
GOMME_S = 14.0
PILOTA_S = 5.0              # se non si cambiano le gomme: se no si fa intanto
RIPARA_S = 260.0            # per rimettere a posto una macchina distrutta a meta'

GIALLA = 1.75               # quanto si allunga il giro in full course yellow
GIALLA_ORA = 0.13           # quante se ne vedono all'ora
PIOGGIA_ORA = 0.045


@dataclass
class Pilota:
    nome: str
    valore: float = 72.0
    costanza: float = 75.0
    resistenza: float = 80.0
    guidate_h: float = 0.0


@dataclass
class Vettura:
    id: str
    nome: str
    forza: float                     # il programma, senza l'equipaggio
    equipaggio: list
    nostra: bool = False
    tenuta: float = 0.0              # quanto rischio si e' tolto provandola a lungo
    delegata: bool = True            # la gestisce il capo del muretto
    griglia: int = 1
    posto: int = 1
    giri: float = 0.0
    ultimo: float = 0.0              # l'ultimo giro, per il tabellone
    volante: int = 0
    turno_h: float = 0.0             # da quanto guida chi c'e' su
    energia: float = 1.0
    gomma: float = 1.0               # quanta ne resta
    mescola: str = "medium"          # soft | medium | hard | pioggia
    prossima: str = "medium"         # la slick che si monta alla prossima sosta
    treni: int = 5                   # quelli nuovi che restano
    usati: list = field(default_factory=list)      # [mescola, quanta ne resta]
    freddo: float = 0.0              # secondi che costa il giro di uscita in corso
    danno: float = 0.0
    ritmo: int = 0
    in_box: float = 0.0
    soste: int = 0
    stato: str = "gira"              # gira | ritirata | arrivata
    motivo: str = ""
    # quello che si e' deciso per la prossima sosta
    box_ora: bool = False
    gomme_nuove: bool = True
    sale: int = -1                   # chi sale: -1 vuol dire che resta chi c'e'
    ripara: bool = True

    @property
    def pilota(self) -> Pilota:
        return self.equipaggio[self.volante]


class Endurance:
    def __init__(self, tappa: dict, vetture: list, giro_s: float, rng: random.Random,
                 classe: str = "hypercar"):
        self.tappa, self.rng = tappa, rng
        self.durata = float(tappa.get("durata_h", 6)) * 3600.0
        self.giro_s = giro_s
        self.vetture: list = vetture
        self.tempo = 0.0
        self.gialla = 0.0
        self.pioggia = 0.0            # secondi di acqua che restano
        self.finita = False
        self.cronaca: list = []
        self._annuncio_pioggia = False
        self.asfalto_giorno = ASFALTO.get(tappa.get("id", ""), 32.0) + rng.gauss(0.0, 4.0)
        self.mescole = porta(tappa, classe)
        treni = treni_gara(self.durata / 3600.0)
        for v in vetture:
            v.treni = treni - 1
            v.mescola = v.prossima = self.migliore(v)
        quali = sorted(vetture, key=lambda v: -(self._forza(v) + rng.gauss(0.0, 3.0)))
        for i, v in enumerate(quali, 1):
            v.griglia = v.posto = i
            v.giri = -i * 0.0012
        self.pole = quali[0].id if quali else ""
        self.log(f"Via alla {tappa.get('nome', 'gara')}: in pole {quali[0].nome}", "flag")

    # ------------------------------------------------------------- utilita'
    def log(self, testo: str, tipo: str = "info") -> None:
        self.cronaca.append((self.tempo, testo, tipo))

    @staticmethod
    def _forza(v: Vettura) -> float:
        return v.forza + PILOTA_PUNTI * (v.pilota.valore - 72.0)

    @property
    def resta(self) -> float:
        return max(0.0, self.durata - self.tempo)

    @property
    def notte(self) -> bool:
        """Dalle dieci alle sei, partendo alle quattro del pomeriggio: conta
        solo a Le Mans, le altre finiscono prima."""
        ora = (16.0 + self.tempo / 3600.0) % 24.0
        return self.durata > 12 * 3600 and (ora >= 22.0 or ora < 6.0)

    # ------------------------------------------------------------- le gomme
    @property
    def asfalto(self) -> float:
        """Quanto scotta adesso: di notte si perdono quindici gradi e oltre."""
        t = self.asfalto_giorno
        if self.durata > 12 * 3600:
            # le quattro del pomeriggio sono il massimo, le quattro di notte il minimo
            ora = (16.0 + self.tempo / 3600.0) % 24.0
            t -= NOTTE_GRADI * 0.5 * (1.0 - math.cos((ora - 16.0) / 24.0 * math.tau))
        if self.pioggia > 0:
            t -= 8.0
        return t

    def _fuori(self, mescola: str) -> float:
        """Gradi fuori dalla sua temperatura: positivi se fa troppo caldo per lei."""
        d = self.asfalto - SLICK[mescola]["asfalto"]
        return math.copysign(max(0.0, abs(d) - TOLLERANZA), d)

    def passo_gomma(self, mescola: str) -> float:
        g = SLICK.get(mescola)
        return 0.0 if g is None else g["passo"] + FUORI_PASSO * abs(self._fuori(mescola))

    def durata_gomma(self, mescola: str) -> float:
        g = SLICK.get(mescola)
        if g is None:
            return 1.0
        return g["dura"] / (1.0 + FUORI_USURA * max(0.0, self._fuori(mescola)))

    def costo_freddo(self, mescola: str) -> float:
        g = SLICK.get(mescola)
        base = 7.0 if g is None else g["fredda"] * (1.0 + max(0.0, -self._fuori(mescola)) * 0.03)
        return base * self.giro_s / 100.0

    def migliore(self, v: Vettura) -> str:
        """La slick che conviene montare adesso, per il muretto: passo, durata e uscita."""
        def conto(m):
            # su due turni: il passo medio, il calo e il giro di uscita
            finita = min(1.5, 2.0 * SERBATOIO_H / GOMMA_H / self.durata_gomma(m))
            giri = 2.0 * SERBATOIO_H * 3600.0 / self.giro_s
            return ((self.passo_gomma(m) + GOMMA_PERDE * finita ** 1.4 / 2.4) * giri * self.giro_s
                    + self.costo_freddo(m))
        return min(self.mescole, key=conto)

    def ordine(self) -> list:
        return sorted(self.vetture, key=lambda v: (v.stato == "ritirata", -v.giri))

    def distacco(self, a: Vettura, b: Vettura) -> float:
        """Secondi fra a (davanti) e b."""
        return (a.giri - b.giri) * self.giro_s

    def giro_di(self, v: Vettura) -> float:
        """Il giro che sta facendo adesso."""
        t = 1.0 - (self._forza(v) - 85.0) * PASSO_PUNTO + RITMO[v.ritmo]
        t += self.passo_gomma(v.mescola)
        t += GOMMA_PERDE * (1.0 - v.gomma) ** 1.4 + DANNO_PERDE * v.danno
        stanco = max(0.0, v.turno_h - FRESCO_H * v.pilota.resistenza / 80.0)
        t += STANCO_PERDE * stanco * (1.4 if self.notte else 1.0)
        if self.pioggia > 0:
            t += 0.07
        if (self.pioggia > 0) != (v.mescola == "pioggia"):
            t += SBAGLIATA
        if self.gialla > 0:
            t *= GIALLA
        return self.giro_s * t + v.freddo

    def autonomia_s(self, v: Vettura) -> float:
        """Quanto si gira ancora con quello che c'e' nel serbatoio."""
        return v.energia * SERBATOIO_H * 3600.0 / CONSUMO[v.ritmo]

    # ------------------------------------------------------------ il passo
    def update(self, dt: float) -> None:
        """Avanza di dt secondi di gara, a pezzi di dieci al massimo."""
        while dt > 0 and not self.finita:
            passo = min(10.0, dt)
            dt -= passo
            self._passo(passo)

    def _passo(self, dt: float) -> None:
        self.tempo += dt
        self._cielo(dt)
        ore = dt / 3600.0
        for v in self.vetture:
            if v.stato != "gira":
                continue
            if v.in_box > 0:
                v.in_box = max(0.0, v.in_box - dt)
                continue
            lt = self.giro_di(v)
            prima = int(v.giri)
            v.giri += dt / lt * self.rng.gauss(1.0, 0.006)
            v.turno_h += ore
            v.pilota.guidate_h += ore
            piano = 0.45 if self.gialla > 0 else 1.0
            v.energia = max(0.0, v.energia - ore / SERBATOIO_H * CONSUMO[v.ritmo] * piano)
            v.gomma = max(0.0, v.gomma - ore / GOMMA_H * USURA[v.ritmo] * piano
                          / self.durata_gomma(v.mescola))
            if int(v.giri) > prima and v.giri > 1:
                v.ultimo = lt
                v.freddo = 0.0
                self._muretto(v)
            self._guai(v, ore * piano)
        for i, v in enumerate(self.ordine(), 1):
            v.posto = i
        if self.tempo >= self.durata:
            self._bandiera()

    def _bandiera(self) -> None:
        self.finita = True
        for v in self.vetture:
            if v.stato == "gira":
                v.stato = "arrivata"
        vince = self.ordine()[0]
        self.log(f"Bandiera a scacchi: vince {vince.nome} con {int(vince.giri)} giri", "flag")

    def _cielo(self, dt: float) -> None:
        ore = dt / 3600.0
        if self.gialla > 0:
            self.gialla = max(0.0, self.gialla - dt)
            if self.gialla == 0.0:
                self.log("Bandiera verde: si riparte", "flag")
        elif self.rng.random() < GIALLA_ORA * ore:
            self._esponi_gialla()
        if self.pioggia > 0:
            self.pioggia = max(0.0, self.pioggia - dt)
            if self.pioggia == 0.0:
                self.log("Ha smesso di piovere, la pista si asciuga in fretta", "warn")
        elif self.rng.random() < PIOGGIA_ORA * ore:
            self.pioggia = self.rng.uniform(35.0, 110.0) * 60.0
            self.log("Piove: con le slick si va a passeggio", "warn")

    def _esponi_gialla(self) -> None:
        if self.gialla > 0:
            return
        self.gialla = self.rng.uniform(5.0, 14.0) * 60.0
        self.log("Full course yellow: chi si ferma adesso ci perde meno", "sc")

    # -------------------------------------------------------------- i guai
    def _guai(self, v: Vettura, ore: float) -> None:
        # la meccanica: lo stesso conto di wec.corri_gara, spalmato sulle ore.
        # Una parte la ferma, l'altra la manda dentro a farsi aggiustare
        rotture = max(0.02, (95.0 - v.forza) * 0.006) / 6.0 * 1.35 * (1.0 - v.tenuta)
        if self.rng.random() < rotture * RISCHIO[v.ritmo] * ore:
            if self.rng.random() < 0.55:
                v.stato, v.motivo = "ritirata", self.rng.choice(
                    ("cambio", "power unit", "impianto ibrido", "sospensione"))
                self.log(f"{v.nome} si ritira: {v.motivo}", "dnf")
            else:
                minuti = self.rng.uniform(5.0, 22.0)
                v.in_box += minuti * 60.0
                self.log(f"{v.nome} ai box per un guasto: {minuti:.0f} minuti", "warn")
            return
        # e il pilota: stanco, di notte o sul bagnato sbaglia di piu'
        stanco = 1.0 + 0.5 * max(0.0, v.turno_h - FRESCO_H)
        sbaglia = 0.045 * (110.0 - v.pilota.costanza) / 30.0 * stanco * RISCHIO[v.ritmo]
        if self.pioggia > 0:
            sbaglia *= 2.0 if v.mescola == "pioggia" else 5.0
        if self.notte:
            sbaglia *= 1.3
        if v.freddo > 0:
            sbaglia *= 2.5                  # il giro di uscita e' quello in cui si gira la macchina
        if self.rng.random() < sbaglia * ore:
            colpo = self.rng.random() ** 2
            v.giri -= (8.0 + 40.0 * colpo) / self.giro_s
            v.danno = min(1.0, v.danno + 0.08 + 0.55 * colpo)
            self.log(f"{v.pilota.nome} ({v.nome}) finisce fuori"
                     + (": macchina danneggiata" if colpo > 0.4 else " e riparte"), "warn")
            if colpo > 0.55:
                self._esponi_gialla()

    # ------------------------------------------------------------ il muretto
    def _muretto(self, v: Vettura) -> None:
        """Una volta a giro: ci si ferma? E se non c'e' il giocatore, come?"""
        giro = self.giro_di(v)
        if v.delegata:
            self._decide(v)
        if self.resta < giro:
            return                              # e' l'ultimo giro
        a_secco = self.autonomia_s(v) < giro * 1.6 and self.autonomia_s(v) < self.resta
        if v.box_ora or a_secco or v.turno_h >= GUIDA_MAX_H:
            self.sosta(v)

    def _decide(self, v: Vettura) -> None:
        """Il capo del muretto, nostro o degli altri."""
        ordine = self.ordine()
        i = ordine.index(v)
        dietro = self.distacco(v, ordine[i + 1]) if i + 1 < len(ordine) else 999.0
        davanti = self.distacco(ordine[i - 1], v) if i else 999.0
        if v.danno > 0.45:
            v.ritmo = -1
        elif self.resta < 0.22 * self.durata and min(davanti, dietro) < 45.0:
            v.ritmo = 1                         # la fine: si va a prendere o si scappa
        elif dietro > 150.0 and davanti > 150.0:
            v.ritmo = -1
        else:
            v.ritmo = 0
        bagnato = self.pioggia > 0
        # i treni sono contati: si cambia a ogni turno solo se ce n'e' per tutti, se
        # no la gomma ne fa due. Ma una che non regge un altro turno si cambia sempre
        turni = self.resta / 3600.0 / SERBATOIO_H
        turno = SERBATOIO_H / GOMMA_H / self.durata_gomma(v.mescola)
        serve = min(1.0, turni) * turno
        v.gomme_nuove = (v.gomma < serve * 0.92 or (v.gomma < 0.60 and v.treni > turni)
                         or bagnato != (v.mescola == "pioggia")) and self.resta > 900.0
        v.prossima = self.migliore(v)
        v.sale = self.piu_fresco(v) if v.turno_h > 1.6 and self.resta > 1800.0 else -1
        v.ripara = v.danno > 0.12
        sbagliate = bagnato != (v.mescola == "pioggia") and (
            self.pioggia > 900.0 or not bagnato)
        in_giallo = self.gialla > 120.0 and v.energia < 0.55 and self.resta > 1800.0
        rotta = v.danno > 0.40 and self.resta > 3600.0
        v.box_ora = bool((sbagliate and self.resta > 1200.0) or in_giallo or rotta)

    def piu_fresco(self, v: Vettura) -> int:
        altri = [k for k in range(len(v.equipaggio)) if k != v.volante]
        # chi ha guidato meno, e a parita' il piu' forte
        return min(altri, key=lambda k: (round(v.equipaggio[k].guidate_h, 1),
                                         -v.equipaggio[k].valore), default=-1)

    def costo_sosta(self, v: Vettura) -> float:
        """Quanto resta ferma con quello che si e' chiesto."""
        t = SOSTA_S
        if v.gomme_nuove:
            t += GOMME_S
        elif v.sale >= 0:
            t += PILOTA_S
        if v.ripara and v.danno > 0.0:
            t += 12.0 + RIPARA_S * v.danno
        return t

    def _monta(self, v: Vettura) -> str:
        if v.mescola in SLICK and v.gomma > 0.25:
            v.usati.append([v.mescola, round(v.gomma, 3)])
        if self.pioggia > 0:
            v.gomma, v.mescola = 1.0, "pioggia"
            v.freddo = self.costo_freddo("pioggia")
            return "gomme da pioggia"
        voluta = v.prossima if v.prossima in self.mescole else self.migliore(v)
        nome = SLICK[voluta]["nome"].lower()
        if v.treni > 0:
            v.treni -= 1
            v.gomma, v.mescola = 1.0, voluta
            nome += " nuova"
        elif v.usati:
            # finiti i nuovi si riprende il treno messo meglio, della mescola che c'e'
            i = max(range(len(v.usati)), key=lambda k: v.usati[k][1])
            v.mescola, v.gomma = v.usati.pop(i)
            nome = f"{SLICK[v.mescola]['nome'].lower()} usata al {100 * v.gomma:.0f}%"
        else:
            v.gomma, v.mescola = 0.35, voluta
            nome += " quasi finita"
        v.freddo = self.costo_freddo(v.mescola)
        return nome

    def sosta(self, v: Vettura) -> None:
        fatto = ["pieno"]
        if v.sale < 0 and v.turno_h >= GUIDA_MAX_H - 0.95 and self.resta > 1800.0:
            v.sale = self.piu_fresco(v)         # non finirebbe il turno: il regolamento
        v.in_box = self.costo_sosta(v) + abs(self.rng.gauss(0.0, 2.5))
        if v.gomme_nuove:
            fatto.append(self._monta(v))
        if v.sale >= 0 and v.sale != v.volante:
            v.volante, v.turno_h = v.sale, 0.0
            fatto.append(f"sale {v.pilota.nome}")
        if v.ripara and v.danno > 0.0:
            v.danno = 0.0
            fatto.append("riparazioni")
        v.energia, v.box_ora, v.sale = 1.0, False, -1
        v.soste += 1
        if v.nostra:
            self.log(f"{v.nome} ai box: {', '.join(fatto)} ({v.in_box:.0f} s)", "pit")


# ---------------------------------------------------------------- costruzione
COGNOMI = ("Moreau", "Kessler", "Tanaka", "Silva", "Novak", "Harding", "Lindholm", "Ferrer",
           "Okafor", "Duval", "Brandt", "Marchetti", "Whitfield", "Sorensen", "Vidal",
           "Kowalski", "Hayashi", "Delgado", "Rossetti", "Bergmann", "Carvalho", "Lefevre",
           "Aldridge", "Yamada", "Petrov", "Santoro", "Van Dijk", "Mercier", "Olsen", "Grant")


def crea(gs, team, tappa: dict, rng=None) -> Endurance:
    """La gara di quella tappa, nella classe della nostra macchina."""
    from ..core import omologa, wec
    rng = rng or gs.rng
    cl = wec.classe(team)
    nomi = list(COGNOMI)
    rng.shuffle(nomi)

    def riempi(eq: list, valore: float) -> list:
        while len(eq) < 3:
            # la macchina altrui ha gia' dentro alla sua forza chi la guida
            eq.append(Pilota(nomi.pop() if nomi else "Collaudatore", valore,
                             rng.uniform(68.0, 86.0), rng.uniform(72.0, 90.0)))
        return eq

    vetture = []
    for c in wec.stato(gs)["classi"][cl]["campo"]:
        padrona = gs.teams.get(c.get("team_id") or "")
        if padrona is not None:
            eq = [Pilota(d.last, d.overall, d.consistency, d.stamina)
                  for d in wec.piloti(gs, padrona)]
            v = Vettura(c["id"], c["nome"], wec.livello(padrona), riempi(eq, 70.0),
                        tenuta=omologa.tenuta(gs, padrona))
        else:
            v = Vettura(c["id"], c["nome"], float(c["forza"]), riempi([], 72.0))
        v.nostra = padrona is team
        v.delegata = not v.nostra
        vetture.append(v)
    giro = GIRI.get(tappa.get("id", ""), 100.0) * (1.0 if cl == "hypercar" else GT3_PIU_LENTA)
    return Endurance(tappa, vetture, giro, rng, cl)


def esito(sim: Endurance) -> tuple:
    """(chi ha fatto la pole, chi e' arrivato e in che ordine): quello che
    serve a `wec.corri_gara` per dare i punti."""
    return sim.pole, [v.id for v in sim.ordine() if v.stato != "ritirata"]
