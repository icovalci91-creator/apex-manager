"""Una gara di endurance vista dal muretto.

Non e' un gran premio lungo. Qui la gara la decidono soprattutto le soste:
quanta energia resta, se le gomme fanno un altro turno, chi sale al posto di chi
guida da tre ore, se fermarsi adesso che c'e' la bandiera gialla. Quindi non si
simula la staccata metro per metro. Ma tre cose in pista succedono, e il muretto
ci ragiona sopra: raggiungere uno non vuol dire averlo passato, doppiare le LMGT3
costa qualche decimo a ogni incontro, e l'acqua arriva e se ne va un po' alla volta.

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

# L'acqua sulla pista, da zero a uno. Mentre piove sale verso quanto forte sta
# piovendo, e quando smette la asciugano le macchine e l'asfalto caldo. Una gomma
# da bagnato sola: sotto un quarto di acqua conviene la slick, sopra no, e il
# giro in cui cambiare e' la scommessa.
ACQUA_GIRO = 0.085          # quanto va piano chiunque, con la pista allagata
ACQUA_SLICK = 0.16          # e quanto ci aggiunge la slick
ACQUA_SECCA = 0.055         # la gomma da bagnato sull'asciutto
ACQUA_SECCA_FINO = 0.80     # da che acqua in su la gomma da bagnato non perde niente
SOGLIA_ACQUA = 0.25
SI_BAGNA_S = 840.0          # in quanto tempo la pista prende l'acqua che cade
SI_ASCIUGA_S = 2700.0       # da allagata ad asciutta, con l'asfalto tiepido
ACQUA_USURA = 2.2           # la gomma da bagnato sull'asciutto si sbriciola

# Il traffico fra le classi. Una Hypercar guadagna un giro alla LMGT3 ogni sette
# o otto: con una decina di GT3 in pista ne trova una a giro. Ogni incontro
# costa, di piu' di notte e sul bagnato, meno a chi ha la mano e a chi rischia.
INCONTRO_S = (0.05, 0.60)   # per chi doppia
SPOSTARSI_S = (0.05, 0.35)  # per chi si fa da parte
TRAFFICO_RITMO = {-1: 1.20, 0: 1.0, 1: 0.85}

# I duelli. Chi raggiunge uno della sua classe ci prova una volta a giro; se non
# passa gli resta attaccato dietro. A pari passo si passa di rado, con due
# secondi al giro in piu' quasi subito.
DUELLO_BASE = 0.14
DUELLO_PASSO = 0.38         # per ogni secondo al giro di vantaggio
DUELLO_PILOTA = 0.008       # e per ogni punto di pilota
DUELLO_RITMO = {-1: 0.7, 0: 1.0, 1: 1.25}
DUELLO_MAX = 0.90
DUELLO_DISTACCO = 0.4       # secondi a cui si resta dietro
DUELLO_CONTATTO = 0.006

# la gente
FRESCO_H = 2.0              # fin qui il pilota rende il suo
STANCO_PERDE = 0.0020       # poi perde questo ogni ora
GUIDA_MAX_H = 4.0           # e a quattro ore il regolamento lo fa scendere

# i box
SOSTA_S = 62.0              # entrare, fare il pieno, uscire
GOMME_S = 14.0
PILOTA_S = 5.0              # se non si cambiano le gomme: se no si fa intanto
RIPARA_S = 260.0            # per rimettere a posto una macchina distrutta a meta'

# le neutralizzazioni. La Full Course Yellow e' per i guai che si tolgono in
# meno di un giro: tutti a ottanta all'ora, nessuno perde il distacco, e la
# corsia dei box e' chiusa. Per i guai lunghi esce la safety car: il gruppo si
# ricompatta, i box sono aperti, ed e' li' che fermarsi costa meno. A Le Mans,
# che e' lunga tredici chilometri, spesso basta rallentare un pezzo di pista
FCY_GIRO = 2.3
FCY_MIN = (3.0, 6.0)
SC_GIRO = 1.9
SC_RINCORSA = 1.35          # chi e' staccato la raggiunge
SC_MIN = (9.0, 20.0)
ZONA_GIRO = 1.07            # una slow zone: ottanta all'ora in un settore solo
ZONA_MIN = (8.0, 18.0)
NEUTRA_ORA = 0.13           # quante ne arrivano all'ora senza un colpevole
ROSSA_MIN = (12.0, 30.0)
PROB_ROSSA = 0.10           # dei botti grossi, quanti fermano la gara
CHIUSURA_BOX_S = 60.0       # la safety car sta rientrando: la corsia chiude
EMERGENZA = 0.18            # a box chiusi si entra solo per dieci secondi di energia
EMERGENZA_S = 45.0

# le bandiere alla singola macchina
DANNO_ARANCIO = 0.55        # nera col disco arancione: ai box a riparare
LIMITI_ORA = 0.42           # quante volte all'ora si finisce oltre la riga bianca
AVVISI_LIMITI = 3
LIMITI_S = 10.0             # e la penalita', che si sconta alla sosta
OLIO_S = 480.0
MOSTRA_S = 45.0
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
    traffico: float = 0.0            # secondi che lascia nel traffico in questo giro
    provato: int = -1                # in che giro ha gia' tentato il sorpasso
    sorpassi: int = 0
    fiuto: float = 0.0               # se il suo muretto anticipa (-) o aspetta (+) con l'acqua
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
    # quello che gli dice la direzione gara
    bandiera: str = ""               # blu | bianconera | arancio
    bandiera_t: float = 0.0
    avvisi: int = 0
    penale: float = 0.0              # secondi da scontare alla prossima sosta

    @property
    def pilota(self) -> Pilota:
        return self.equipaggio[self.volante]


class Endurance:
    def __init__(self, tappa: dict, vetture: list, giro_s: float, rng: random.Random,
                 classe: str = "hypercar"):
        self.tappa, self.rng = tappa, rng
        self.durata = float(tappa.get("durata_h", 6)) * 3600.0
        self.giro_s = giro_s
        self.lenta = False            # la classe che viene doppiata dall'altra
        self.vetture: list = vetture
        self.tempo = 0.0
        self.neutra = ""              # fcy | sc | zona | rossa
        self.neutra_t = 0.0
        self.locale = ""              # gialla | olio | bianca: riguarda un punto solo
        self.locale_t = 0.0
        self.verde_t = 0.0
        self.altri = 9                # quante macchine ha l'altra classe
        self.pioggia = 0.0            # per quanti secondi piove ancora
        self.forza_pioggia = 0.0      # e quanto forte
        self.acqua = 0.0              # quanta ce n'e' sulla pista, 0..1
        self._da_bagnato = False      # che gomme sta consigliando il muretto
        self.finita = False
        self.cronaca: list = []
        self._annuncio_pioggia = False
        self.asfalto_giorno = ASFALTO.get(tappa.get("id", ""), 32.0) + rng.gauss(0.0, 4.0)
        self.mescole = porta(tappa, classe)
        treni = treni_gara(self.durata / 3600.0)
        for v in vetture:
            v.treni = treni - 1
            v.mescola = v.prossima = self.migliore(v)
            v.fiuto = rng.gauss(0.0, 0.012)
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
        return t - 8.0 * min(1.0, 2.0 * self.acqua)

    # --------------------------------------------------------------- l'acqua
    def da_bagnato(self) -> bool:
        """Se conviene montare la gomma da pioggia adesso, guardando anche a
        quello che sta per succedere: una pista che si asciuga fra cinque minuti
        vuole gia' le slick."""
        if self.pioggia > 600.0:
            return self.forza_pioggia > SOGLIA_ACQUA
        return self.acqua - 600.0 / self._asciuga_in() > SOGLIA_ACQUA

    def _asciuga_in(self) -> float:
        """Quanti secondi ci vogliono per asciugare una pista allagata."""
        return SI_ASCIUGA_S / max(0.5, min(1.6, 0.4 + 0.024 * self.asfalto))

    def sbagliata(self, v: Vettura) -> bool:
        """Se sta girando con la gomma che non c'entra con questa pista."""
        return (self.acqua > SOGLIA_ACQUA) != (v.mescola == "pioggia")

    def _costo_acqua(self, mescola: str) -> float:
        t = ACQUA_GIRO * self.acqua
        if mescola == "pioggia":
            return t + ACQUA_SECCA * max(0.0, 1.0 - self.acqua / ACQUA_SECCA_FINO)
        return t + ACQUA_SLICK * self.acqua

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
            return 1.0 if self.acqua > SOGLIA_ACQUA else 1.0 / ACQUA_USURA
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

    @property
    def box_aperti(self) -> bool:
        """Con la Full Course Yellow la corsia chiude, e chiude anche quando la
        safety car sta per rientrare."""
        if self.neutra == "sc":
            return self.neutra_t > CHIUSURA_BOX_S
        return self.neutra not in ("fcy", "rossa")

    def stato_pista(self) -> tuple:
        """(bandiera, scritta) che vale adesso per tutti."""
        if self.finita:
            return "scacchi", "BANDIERA A SCACCHI"
        if self.neutra:
            return {"fcy": ("virtuale", "FULL COURSE YELLOW"), "sc": ("sc", "SAFETY CAR"),
                    "zona": ("doppia", "SLOW ZONE"),
                    "rossa": ("rossa", "GARA SOSPESA")}[self.neutra]
        if self.verde_t > 0:
            return "verde", "PISTA LIBERA"
        if self.locale:
            return {"gialla": ("gialla", "BANDIERA GIALLA"), "olio": ("olio", "PISTA SCIVOLOSA"),
                    "bianca": ("bianca", "MACCHINA LENTA")}[self.locale]
        return "", ""

    def segnala(self, tipo: str, secondi: float) -> None:
        if not self.neutra and not (self.locale == "gialla" and tipo != "gialla"):
            self.locale, self.locale_t = tipo, secondi

    def mostra(self, v: Vettura, tipo: str, secondi: float = MOSTRA_S) -> None:
        if tipo == "blu" and v.bandiera not in ("", "blu"):
            return
        v.bandiera, v.bandiera_t = tipo, secondi

    def giro_di(self, v: Vettura) -> float:
        """Il giro che sta facendo adesso."""
        t = 1.0 - (self._forza(v) - 85.0) * PASSO_PUNTO + RITMO[v.ritmo]
        t += self.passo_gomma(v.mescola)
        t += GOMMA_PERDE * (1.0 - v.gomma) ** 1.4 + DANNO_PERDE * v.danno
        stanco = max(0.0, v.turno_h - FRESCO_H * v.pilota.resistenza / 80.0)
        t += STANCO_PERDE * stanco * (1.4 if self.notte else 1.0)
        t += self._costo_acqua(v.mescola)
        if self.locale == "olio":
            t += 0.003
        if self.neutra == "fcy":
            t *= FCY_GIRO
        elif self.neutra == "zona":
            t *= ZONA_GIRO
        elif self.neutra == "sc":
            # dietro alla safety car ci si mette in fila nell'ordine in cui si
            # e' in pista, che non e' la classifica: il doppiato resta doppiato
            # ma si ritrova attaccato agli altri
            primo = self.ordine()[0]
            indietro = (primo.giri - v.giri) % 1.0 * self.giro_s
            t *= SC_GIRO if indietro < 2.0 * v.posto else SC_RINCORSA
        return self.giro_s * t + v.freddo + (0.0 if self.neutra else v.traffico)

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
        if self.neutra == "rossa":
            # l'orologio di una gara di durata non si ferma: si ferma tutto il
            # resto, e quelle ore non le ridara' nessuno
            for v in self.vetture:
                v.in_box = max(0.0, v.in_box - dt)
            if self.tempo >= self.durata:
                self._bandiera()
            return
        fila = [v for v in sorted(self.vetture, key=lambda v: -v.giri)
                if v.stato == "gira" and v.in_box <= 0]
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
            piano = 0.45 if self.neutra in ("fcy", "sc") else 1.0
            v.energia = max(0.0, v.energia - ore / SERBATOIO_H * CONSUMO[v.ritmo] * piano)
            v.gomma = max(0.0, v.gomma - ore / GOMMA_H * USURA[v.ritmo] * piano
                          / self.durata_gomma(v.mescola))
            if int(v.giri) > prima and v.giri > 1:
                v.ultimo = lt
                v.freddo = 0.0
                v.traffico = self._traffico(v)
                self._muretto(v)
            self._guai(v, ore * piano)
            self._direzione(v, dt)
        self._duelli(fila)
        for i, v in enumerate(self.ordine(), 1):
            v.posto = i
        if self.tempo >= self.durata:
            self._bandiera()

    # ------------------------------------------------- il traffico e i duelli
    def _traffico(self, v: Vettura) -> float:
        """Quanto costa, in questo giro, trovarsi in mezzo all'altra classe."""
        if self.neutra:
            return 0.0
        # quanti se ne incontrano: la differenza di passo per quanti sono
        media = self.altri * (1.0 - 1.0 / GT3_PIU_LENTA)
        quanti = int(media + self.rng.random())
        forbice = SPOSTARSI_S if self.lenta else INCONTRO_S
        mano = 1.0 - 0.012 * (v.pilota.valore - 75.0)
        buio = (1.25 if self.notte else 1.0) * (1.0 + 0.5 * self.acqua)
        perso = sum(self.rng.uniform(*forbice) for _ in range(quanti))
        if self.lenta and quanti:
            self.mostra(v, "blu", 25.0)
        return perso * max(0.6, mano) * buio * TRAFFICO_RITMO[v.ritmo]

    def _duelli(self, fila: list) -> None:
        """Chi ha raggiunto uno della sua classe deve ancora passarlo.

        `fila` e' l'ordine di prima, dal primo all'ultimo. Si guarda chi in
        questo passo si ritroverebbe davanti a uno che aveva davanti: se il
        sorpasso non riesce gli resta dietro, e ci riprova il giro dopo.
        """
        davanti: list = []
        for v in fila:
            if v.stato != "gira" or v.in_box > 0:
                continue
            for u in sorted(davanti, key=lambda u: u.giri):
                if u.giri >= v.giri:
                    break
                if not self._passa(v, u):
                    v.giri = u.giri - DUELLO_DISTACCO / self.giro_s
                    break
            davanti.append(v)

    def _passa(self, v: Vettura, u: Vettura) -> bool:
        giro = int(v.giri)
        if self.neutra or v.provato == giro:
            return False
        v.provato = giro
        meglio = self.giro_di(u) - self.giro_di(v)
        p = (DUELLO_BASE + DUELLO_PASSO * meglio
             + DUELLO_PILOTA * (v.pilota.valore - u.pilota.valore)) * DUELLO_RITMO[v.ritmo]
        if self.rng.random() < max(0.02, min(DUELLO_MAX, p)):
            v.sorpassi += 1
            if v.nostra or u.nostra:
                self.log(f"{v.nome} passa {u.nome} in pista", "info")
            return True
        if self.rng.random() < DUELLO_CONTATTO * RISCHIO[v.ritmo]:
            for x in (v, u):
                x.danno = min(1.0, x.danno + self.rng.uniform(0.05, 0.20))
            self.log(f"Contatto fra {v.nome} e {u.nome}", "warn")
            self.segnala("gialla", 60.0)
        return False

    def _bandiera(self) -> None:
        self.finita = True
        for v in self.vetture:
            if v.penale > 0 and v.stato == "gira":
                v.giri -= v.penale / self.giro_s        # non c'e' piu' una sosta
                v.penale = 0.0
        for v in self.vetture:
            if v.stato == "gira":
                v.stato = "arrivata"
        vince = self.ordine()[0]
        self.log(f"Bandiera a scacchi: vince {vince.nome} con {int(vince.giri)} giri", "flag")

    def _cielo(self, dt: float) -> None:
        ore = dt / 3600.0
        self.verde_t = max(0.0, self.verde_t - dt)
        self.locale_t = max(0.0, self.locale_t - dt)
        if self.locale_t == 0.0:
            self.locale = ""
        if self.neutra:
            prima = self.box_aperti
            self.neutra_t = max(0.0, self.neutra_t - dt)
            if self.neutra == "sc" and prima and not self.box_aperti and self.neutra_t > 0:
                self.log("La safety car rientra fra un giro: box chiusi", "sc")
            if self.neutra_t == 0.0:
                self._riparti()
        elif self.rng.random() < NEUTRA_ORA * ore:
            self._neutralizza(self.rng.random() * 0.8)
        if self.pioggia > 0:
            self.pioggia = max(0.0, self.pioggia - dt)
            if self.acqua < self.forza_pioggia:
                self.acqua = min(self.forza_pioggia, self.acqua + dt / SI_BAGNA_S)
            if self.pioggia == 0.0:
                minuti = max(0.0, self.acqua - SOGLIA_ACQUA) * self._asciuga_in() / 60.0
                self.log("Ha smesso di piovere" + (
                    f": fra una {'decina' if minuti < 15 else 'ventina' if minuti < 25 else 'trentina'}"
                    " di minuti si torna alle slick" if minuti > 5 else ", la pista si asciuga"),
                    "warn")
        else:
            self.acqua = max(0.0, self.acqua - dt / self._asciuga_in())
            if self.rng.random() < PIOGGIA_ORA * ore:
                self.pioggia = self.rng.uniform(35.0, 110.0) * 60.0
                self.forza_pioggia = self.rng.uniform(0.20, 1.0)
                self.log("Piove forte: la pista si allaga in pochi minuti"
                         if self.forza_pioggia > 0.6 else
                         "Piove: fra qualche giro servono le gomme da bagnato"
                         if self.forza_pioggia > SOGLIA_ACQUA else
                         "Qualche goccia: con le slick ci si resta", "warn")
                self.segnala("olio", OLIO_S)
        serve = self.da_bagnato()
        if serve != self._da_bagnato:
            # il foglio della prossima sosta segue il cielo; chi gioca poi lo cambia
            self._da_bagnato = serve
            for v in self.vetture:
                v.prossima = "pioggia" if serve else self.migliore(v)

    def _neutralizza(self, colpo: float) -> None:
        """Decide la direzione gara, da quanto e' grosso il guaio (0-1)."""
        if self.neutra or self.resta < 600.0:
            return
        r = self.rng
        self.locale, self.locale_t = "", 0.0
        if colpo > 0.80 and r.random() < PROB_ROSSA:
            self.neutra, self.neutra_t = "rossa", r.uniform(*ROSSA_MIN) * 60.0
            self.log("BANDIERA ROSSA: barriere da rifare, tutti fermi", "rossa")
        elif colpo > 0.60:
            self.neutra, self.neutra_t = "sc", r.uniform(*SC_MIN) * 60.0
            self.log("SAFETY CAR: il gruppo si ricompatta, i box sono aperti", "sc")
        elif self.tappa.get("id") == "lemans" and r.random() < 0.6:
            self.neutra, self.neutra_t = "zona", r.uniform(*ZONA_MIN) * 60.0
            self.log("Slow zone: ottanta all'ora in un settore, i box sono aperti", "gialla")
        else:
            self.neutra, self.neutra_t = "fcy", r.uniform(*FCY_MIN) * 60.0
            self.log("Full Course Yellow: tutti a ottanta all'ora, box chiusi", "sc")

    def _riparti(self) -> None:
        era, self.neutra = self.neutra, ""
        if era == "rossa":
            # si riparte dietro alla safety car, ed e' lei che ricompatta
            self.neutra, self.neutra_t = "sc", 240.0
            self.log("Si riparte dietro alla safety car", "sc")
            return
        self.verde_t = 60.0
        self.log("Bandiera verde: si riparte", "verde")

    # ---------------------------------------------------- le bandiere a uno solo
    def _direzione(self, v: Vettura, dt: float) -> None:
        ore = dt / 3600.0
        if v.bandiera_t > 0:
            v.bandiera_t = max(0.0, v.bandiera_t - dt)
            if v.bandiera_t == 0.0:
                v.bandiera = "arancio" if v.danno > DANNO_ARANCIO else ""
        if v.danno > DANNO_ARANCIO and v.bandiera != "arancio" and v.in_box <= 0:
            self.mostra(v, "arancio", 600.0)
            self.log(f"Nera e arancione a {v.nome}: deve rientrare a riparare", "arancio")
        if self.neutra:
            return
        # chi e' doppiato da uno della sua classe si sposta, e ci lascia qualcosa
        doppiato = v.posto > 1 and self.ordine()[0].giri - v.giri > 0.95
        if doppiato and self.rng.random() < 1.2 * ore:
            self.mostra(v, "blu", 25.0)
            v.giri -= self.rng.uniform(0.2, 0.9) / self.giro_s
        if self.rng.random() < LIMITI_ORA * (100.0 - v.pilota.costanza) / 25.0 \
                * RISCHIO[v.ritmo] * ore:
            v.avvisi += 1
            if v.avvisi == AVVISI_LIMITI:
                self.mostra(v, "bianconera")
                self.log(f"Bianconera a {v.nome}: ancora una volta fuori dai limiti e "
                         f"si paga", "bianconera")
            elif v.avvisi > AVVISI_LIMITI:
                v.avvisi = 0
                v.penale += LIMITI_S
                self.log(f"PENALITA': {LIMITI_S:.0f} secondi a {v.nome} per i limiti della "
                         f"pista", "pen")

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
                self.segnala("olio" if v.motivo == "power unit" else "gialla", OLIO_S)
                self._neutralizza(self.rng.random() * 0.75)
            else:
                minuti = self.rng.uniform(5.0, 22.0)
                v.in_box += minuti * 60.0
                self.log(f"{v.nome} ai box per un guasto: {minuti:.0f} minuti", "warn")
                self.segnala("bianca", 120.0)       # ci torna piano, e lo si dice
            return
        # e il pilota: stanco, di notte o sul bagnato sbaglia di piu'
        stanco = 1.0 + 0.5 * max(0.0, v.turno_h - FRESCO_H)
        sbaglia = 0.045 * (110.0 - v.pilota.costanza) / 30.0 * stanco * RISCHIO[v.ritmo]
        sbaglia *= 1.0 + (1.5 if v.mescola == "pioggia" else 6.0) * self.acqua
        if self.notte:
            sbaglia *= 1.3
        if v.freddo > 0:
            sbaglia *= 2.5                  # il giro di uscita e' quello in cui si gira la macchina
        if self.rng.random() < sbaglia * ore:
            colpo = self.rng.random() ** 2
            v.giri -= (8.0 + 40.0 * colpo) / self.giro_s
            v.danno = min(1.0, v.danno + 0.08 + 0.55 * colpo)
            doppiaggio = not self.lenta and v.traffico > 0.9
            self.log(f"{v.pilota.nome} ({v.nome}) "
                     + ("si tocca con una LMGT3 in doppiaggio" if doppiaggio else "finisce fuori")
                     + (": macchina danneggiata" if colpo > 0.4 else " e riparte"), "warn")
            self.segnala("gialla", 90.0)
            if colpo > 0.45:
                self._neutralizza(colpo)

    # ------------------------------------------------------------ il muretto
    def _muretto(self, v: Vettura) -> None:
        """Una volta a giro: ci si ferma? E se non c'e' il giocatore, come?"""
        giro = self.giro_di(v)
        if v.delegata:
            self._decide(v)
        if self.resta < giro:
            return                              # e' l'ultimo giro
        a_secco = self.autonomia_s(v) < giro * 1.6 and self.autonomia_s(v) < self.resta
        if not self.box_aperti:
            # corsia chiusa: si puo' entrare solo per non restare a piedi
            if a_secco:
                self._emergenza(v)
            return
        if v.box_ora or a_secco or v.turno_h >= GUIDA_MAX_H or v.bandiera == "arancio":
            self.sosta(v)

    def _emergenza(self, v: Vettura) -> None:
        """Il servizio d'emergenza: dieci secondi di energia, niente gomme e
        nessuno che cambia posto. E poi bisogna rifermarsi."""
        v.energia = min(1.0, v.energia + EMERGENZA)
        v.in_box = EMERGENZA_S
        v.soste += 1
        if v.nostra:
            self.log(f"{v.nome}: servizio d'emergenza a box chiusi, ci si dovra' rifermare",
                     "pit")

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
        bagnato = self._da_bagnato
        # i treni sono contati: si cambia a ogni turno solo se ce n'e' per tutti, se
        # no la gomma ne fa due. Ma una che non regge un altro turno si cambia sempre
        turni = self.resta / 3600.0 / SERBATOIO_H
        turno = SERBATOIO_H / GOMMA_H / self.durata_gomma(v.mescola)
        serve = min(1.0, turni) * turno
        v.gomme_nuove = (v.gomma < serve * 0.92 or (v.gomma < 0.60 and v.treni > turni)
                         or bagnato != (v.mescola == "pioggia")) and self.resta > 900.0
        v.prossima = "pioggia" if bagnato else self.migliore(v)
        v.sale = self.piu_fresco(v) if v.turno_h > 1.6 and self.resta > 1800.0 else -1
        v.ripara = v.danno > 0.12
        # fuori programma si rientra quando la gomma che si ha sotto perde gia' piu'
        # dell'altra: un giro prima e' presto, tre giri dopo e' tardi
        altra = "pioggia" if bagnato else v.prossima
        sbagliate = (bagnato != (v.mescola == "pioggia")
                     and self._costo_acqua(v.mescola) > self._costo_acqua(altra) + v.fiuto)
        in_giallo = (self.neutra == "sc" and self.box_aperti and v.energia < 0.60
                     and self.resta > 1800.0)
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
        if (v.ripara or v.danno > DANNO_ARANCIO) and v.danno > 0.0:
            t += 12.0 + RIPARA_S * v.danno
        return t + v.penale

    def _monta(self, v: Vettura) -> str:
        if v.mescola in SLICK and v.gomma > 0.25:
            v.usati.append([v.mescola, round(v.gomma, 3)])
        if v.prossima == "pioggia":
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
        if (v.ripara or v.danno > DANNO_ARANCIO) and v.danno > 0.0:
            v.danno = 0.0
            fatto.append("riparazioni")
        if v.penale > 0:
            fatto.append(f"scontati {v.penale:.0f} s")
            v.penale = 0.0
        if v.bandiera == "arancio":
            v.bandiera, v.bandiera_t = "", 0.0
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
    from ..core import omologa, prototipo, wec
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
        v.forza += prototipo.in_gara(gs, c, cl, tappa.get("id", ""))
        v.nostra = padrona is team
        v.delegata = not v.nostra
        vetture.append(v)
    giro = GIRI.get(tappa.get("id", ""), 100.0) * (1.0 if cl == "hypercar" else GT3_PIU_LENTA)
    sim = Endurance(tappa, vetture, giro, rng, cl)
    sim.lenta = cl != "hypercar"
    sim.altri = sum(len(d["campo"]) for k, d in wec.stato(gs)["classi"].items() if k != cl)
    return sim


def esito(sim: Endurance) -> tuple:
    """(chi ha fatto la pole, chi e' arrivato e in che ordine): quello che
    serve a `wec.corri_gara` per dare i punti."""
    return sim.pole, [v.id for v in sim.ordine() if v.stato != "ritirata"]
