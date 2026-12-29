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

import random
from dataclasses import dataclass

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
    mescola: str = "slick"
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
    def __init__(self, tappa: dict, vetture: list, giro_s: float, rng: random.Random):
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

    def ordine(self) -> list:
        return sorted(self.vetture, key=lambda v: (v.stato == "ritirata", -v.giri))

    def distacco(self, a: Vettura, b: Vettura) -> float:
        """Secondi fra a (davanti) e b."""
        return (a.giri - b.giri) * self.giro_s

    def giro_di(self, v: Vettura) -> float:
        """Il giro che sta facendo adesso."""
        t = 1.0 - (self._forza(v) - 85.0) * PASSO_PUNTO + RITMO[v.ritmo]
        t += GOMMA_PERDE * (1.0 - v.gomma) ** 1.4 + DANNO_PERDE * v.danno
        stanco = max(0.0, v.turno_h - FRESCO_H * v.pilota.resistenza / 80.0)
        t += STANCO_PERDE * stanco * (1.4 if self.notte else 1.0)
        if self.pioggia > 0:
            t += 0.07
        if (self.pioggia > 0) != (v.mescola == "pioggia"):
            t += SBAGLIATA
        if self.gialla > 0:
            t *= GIALLA
        return self.giro_s * t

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
            v.gomma = max(0.0, v.gomma - ore / GOMMA_H * USURA[v.ritmo] * piano)
            if int(v.giri) > prima and v.giri > 1:
                v.ultimo = lt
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
        v.gomme_nuove = (v.gomma < 0.60 or bagnato != (v.mescola == "pioggia")
                         ) and self.resta > 900.0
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

    def sosta(self, v: Vettura) -> None:
        fatto = ["pieno"]
        if v.sale < 0 and v.turno_h >= GUIDA_MAX_H - 0.95 and self.resta > 1800.0:
            v.sale = self.piu_fresco(v)         # non finirebbe il turno: il regolamento
        v.in_box = self.costo_sosta(v) + abs(self.rng.gauss(0.0, 2.5))
        if v.gomme_nuove:
            v.gomma, v.mescola = 1.0, "pioggia" if self.pioggia > 0 else "slick"
            fatto.append("gomme da pioggia" if v.mescola == "pioggia" else "gomme")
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
    return Endurance(tappa, vetture, giro, rng)


def esito(sim: Endurance) -> tuple:
    """(chi ha fatto la pole, chi e' arrivato e in che ordine): quello che
    serve a `wec.corri_gara` per dare i punti."""
    return sim.pole, [v.id for v in sim.ordine() if v.stato != "ritirata"]
