"""Il confronto delle strategie, prima del via.

Il muretto un piano ce l'ha gia' (`session.plan_strategy`), ma e' uno solo e
non dice cosa si lascia. Qui se ne mettono in fila sei o sette e si corrono
davvero: la nostra macchina, da sola in pista, con lo stesso modello di gomme e
benzina della gara. Il tempo che esce e' quello di una domenica senza nessuno
attorno.

Poi una gara senza nessuno attorno non esiste. Sopra ai tempi si passano
trecento domeniche possibili: una safety car che capita al giro giusto o a
quello sbagliato, le gomme che durano un po' meno di quello che si credeva, il
traffico che si trova uscendo dai box. Da li' viene la cosa che serve sapere,
che non e' quale piano e' piu' veloce sulla carta ma quanto spesso lo resta.

Non si guarda mai dentro al meteo che verra': il conto e' per la pista di
adesso, e se il cielo minaccia lo si dice e basta.
"""
from __future__ import annotations

import copy
import itertools
import random
import statistics
from dataclasses import dataclass, field

from ..core import tyres
from . import cielo as CI
from . import gomme as GO
from . import weekend as W

PROVE = 300                      # le domeniche possibili
QUANTE = 7                       # i piani che si corrono, compreso il nostro
PASSO = 1.0                      # secondi, come "Simula fino alla fine"


@dataclass
class Piano:
    partenza: str
    soste: list                  # [(giro, mescola)]
    nostro: bool = False         # e' quello che il muretto ha gia' scritto
    tempo: float = 0.0           # la gara da soli
    medio: float = 0.0           # la media delle domeniche possibili
    vince: float = 0.0           # quante volte e' il migliore, da 0 a 1
    peggio: float = 0.0          # quanto perde nelle dieci domeniche peggiori su cento
    esiti: list = field(default_factory=list)

    @property
    def mescole(self) -> list:
        return [self.partenza] + [m for _g, m in self.soste]


def si_puo(sim, e) -> bool:
    """Con l'acqua in pista non c'e' un piano da confrontare: si guarda il cielo."""
    return e.tyre in ("soft", "medium", "hard") and sim.weather.wet <= 0.18


def _regge(sim, e, mescola: str) -> float:
    quota = sim.laps / max(1.0, float(sim.track.laps))
    return W.stint_atteso(sim.track, e, sim.weather.track_temp, quota, mescola, sim.tyre_deg)


def _in_casa(e) -> dict | None:
    """I treni che ha, compreso quello gia' montato per la partenza."""
    casa = tyres.in_casa(e)
    if casa is not None:
        casa[e.tyre] = casa.get(e.tyre, 0) + 1
    return casa


# ------------------------------------------------------------ il conto a penna
# Prima di correre un piano lo si stima: quanto costa ogni giro in piu' su ogni
# mescola, e poi i giri si danno sempre alla gomma a cui costano meno. Siccome
# ogni giro costa piu' di quello prima, dividerli cosi' e' il modo migliore che
# c'e'. Il muretto del computer ci sceglie il piano, e il confronto ci sceglie
# quali piani vale la pena di correre davvero.
#
# Una sosta non costa solo la corsia: si rientra nel traffico, e dove non si passa
# la posizione persa non torna. Al via invece la morbida scatta meglio.
TRAFFICO_S = (4.0, 14.0)       # quello che c'e' dappertutto, e quello delle piste chiuse
PARTENZA_S = {"soft": -1.5, "medium": 0.0, "hard": 1.5}


def costo_giri(track, e, laps: int, temp: float, quota: float, deg: float,
               limite: int = 0) -> dict:
    """Per ogni mescola quanto costa il primo giro di un treno, il secondo, e cosi'
    via fino in fondo alla gara, in secondi contro una media appena montata."""
    grip = float(getattr(track, "grip_rel", 1.0))
    out = {}
    for m in tyres.MESCOLE:
        regge = max(1.0, W.stint_atteso(track, e, temp, quota, m, deg))
        superficie = GO.tenuta_di_mano(track, e, m, GO.regime(track, e, m, temp))
        dentro = min(GO.COPERTE, GO.finestra(track, m)) - GO.CARCASSA_BOX
        soglia = GO.finestra(track, m) + GO.CARCASSA_SOGLIA
        giri = []
        for k in range(laps):
            x = (k + 0.5) / regge
            persa = (W.PERDITA_GOMMA * x ** W.ESPONENTE_GOMMA if x <= 1.0
                     else W.PERDITA_GOMMA + W.CADUTA_GOMMA * (x - 1.0))
            dentro += (superficie - dentro) * GO.CARCASSA
            giri.append(grip * (tyres.distacco_gara(track, m) + persa * W.GOMMA_S
                                + GO.CALORE_S * deg * getattr(track, "gomma_calore", 1.0) * max(0.0, dentro - soglia)))
        if limite:
            # oltre il limite del fornitore non si gira: un treno usato ci arriva prima
            nuovo = e.stock is None or e.stock.get(m, 0) > 0
            fine = limite - (0 if nuovo else tyres.GIRI_QUALI)
            giri = [c if k < fine else c + 1000.0 for k, c in enumerate(giri)]
        out[m] = giri
    return out


def stime(track, e, laps: int, temp: float, quota: float, deg: float, box: float,
          minime: int, obbligo: int, casa: dict | None, limite: int = 0) -> list:
    """Tutti i piani possibili coi treni che ci sono, dal piu' rapido:
    (secondi, partenza, soste)."""
    costo = costo_giri(track, e, laps, temp, quota, deg, limite)
    passa = float(track.traits.get("overtaking", 0.5))
    sosta = box + 0.5 * (TRAFFICO_S[0] + TRAFFICO_S[1] * (1.0 - passa))
    out = []
    for n in range(minime, minime + 3):
        if laps < 5 * (n + 1):
            break
        for giro in itertools.product(tyres.MESCOLE, repeat=n + 1):
            if len(set(giro)) < obbligo:
                continue
            if casa is not None and any(giro.count(m) > casa.get(m, 0) for m in set(giro)):
                continue
            # i tratti dopo la partenza si possono scambiare fra loro senza che
            # cambi quasi niente: si tiene l'ordine dalla piu' dura
            coda = list(giro[1:])
            if coda != sorted(coda, key=("hard", "medium", "soft").index):
                continue
            # tre giri a testa sono il minimo, il resto va dove costa meno
            fatti = [3] * (n + 1)
            for _ in range(laps - 3 * (n + 1)):
                i = min(range(n + 1), key=lambda i: costo[giro[i]][fatti[i]])
                fatti[i] += 1
            t = (sum(sum(costo[m][:k]) for m, k in zip(giro, fatti))
                 + n * sosta + PARTENZA_S[giro[0]])
            soste, dove = [], 0
            for k, m in zip(fatti, giro[1:]):
                dove += k
                soste.append((max(2, min(laps - 3, dove)), m))
            out.append((t, giro[0], soste))
    out.sort(key=lambda x: x[0])
    return out


def ripensa(sim, e) -> tuple:
    """A gara in corso, con la gomma che si ha sotto e l'asfalto di adesso: le
    soste che convengono e quanti secondi si guadagnano su quelle scritte.
    (None, 0) se non c'e' niente da scegliere."""
    resta = sim.laps - e.lap
    casa = tyres.in_casa(e)
    temp, deg = sim.cond.track_temp, sim.tyre_deg
    regge = W.stint_atteso(sim.track, e, temp, sim.distance, e.tyre, deg)
    fatti = int(regge * e.tyre_age / max(1.0, e.tyre_life))
    sotto = costo_giri(sim.track, e, resta + fatti, temp, sim.distance, deg)[e.tyre][fatti:]
    nuove = costo_giri(sim.track, e, resta, temp, sim.distance, deg, sim.limite_giri)
    if sim.limite_giri:
        ancora = sim.limite_giri - e.giri_treno - e.giri_gomma
        sotto = [c if k < ancora else c + 1000.0 for k, c in enumerate(sotto)]
    passa = float(sim.track.traits.get("overtaking", 0.5))
    sosta = sim.perdita_box + 0.5 * (TRAFFICO_S[0] + TRAFFICO_S[1] * (1.0 - passa))
    minime = int(sim.gs.regulations["sporting"].get("mandatory_stops") or 0) - e.stops

    def conto(mescole: tuple, giri: list) -> float:
        return (sum(sotto[:giri[0]]) + len(mescole) * sosta
                + sum(sum(nuove[m][:k]) for m, k in zip(mescole, giri[1:])))

    meglio = None
    for n in range(max(0, minime), 3):
        if resta < 1 + 5 * n:
            break
        for mescole in itertools.product(tyres.MESCOLE, repeat=n):
            if len(e.used_compounds | set(mescole)) < sim.mescole_obbligo:
                continue
            if casa is not None and any(mescole.count(m) > casa.get(m, 0) for m in mescole):
                continue
            giri, file = [1] + [3] * n, [sotto] + [nuove[m] for m in mescole]
            for _ in range(resta - sum(giri)):
                i = min(range(n + 1), key=lambda i: file[i][giri[i]])
                giri[i] += 1
            t = conto(mescole, giri)
            if meglio is None or t < meglio[0]:
                meglio = (t, mescole, giri)
    if meglio is None:
        return None, 0.0
    # e quello che c'e' scritto adesso, misurato con lo stesso metro
    scritte = [(max(e.lap + 1, g), m) for g, m in e.plan if m in tyres.MESCOLE and g < sim.laps]
    tagli = [e.lap] + [g for g, _m in scritte] + [sim.laps]
    adesso = conto(tuple(m for _g, m in scritte), [max(0, b - a) for a, b in zip(tagli, tagli[1:])])
    soste, dove = [], e.lap
    for k, m in zip(meglio[2], meglio[1]):
        dove += k
        soste.append((max(e.lap + 1, min(sim.laps - 3, dove)), m))
    return soste, adesso - meglio[0]


def candidati(sim, e) -> list:
    """I piani che vale la pena di provare: quello del muretto e quelli che
    arrivano in fondo, presi da ogni numero di soste sensato."""
    out = [Piano(e.tyre, [tuple(s) for s in e.plan], nostro=True)]
    casa = _in_casa(e)
    minime = max(int(sim.gs.regulations["sporting"].get("mandatory_stops") or 0),
                 sim.mescole_obbligo - 1, 1)
    per_soste: dict = {}
    for t, partenza, soste in stime(sim.track, e, sim.laps, sim.weather.track_temp,
                                    sim.laps / max(1.0, float(sim.track.laps)), sim.tyre_deg,
                                    sim.perdita_box, minime, sim.mescole_obbligo, casa,
                                    sim.limite_giri):
        per_soste.setdefault(len(soste), []).append((-t, Piano(partenza, soste)))
    file = [[p for _v, p in sorted(v, key=lambda x: -x[0])] for _n, v in sorted(per_soste.items())]
    # uno per numero di soste a turno, cosi' il confronto resta un confronto
    for gruppo in itertools.zip_longest(*file):
        for p in gruppo:
            if p is None or len(out) >= QUANTE:
                continue
            if any(p.mescole == q.mescole and all(abs(a[0] - b[0]) <= 3 for a, b in
                                                  zip(p.soste, q.soste)) for q in out):
                continue
            out.append(p)
    return out


def _da_sola(sim, e, piano: Piano):
    """Una copia della gara con dentro la nostra macchina e nient'altro."""
    fisse = (sim.gs, sim.track)
    vuota = copy.copy(sim)
    vuota.entrants, vuota._coda, vuota._order_cache = [e], [e], [e]
    s = copy.deepcopy(vuota, {id(x): x for x in fisse})
    io = s.entrants[0]
    s.rng = random.Random(11)
    # il muretto corre quello che crede, non quello che succedera'
    if io.stima_vita is not None:
        s.vita_vera = dict(io.stima_vita)
    # la pista resta com'e' adesso: quello che fara' il cielo non lo sa nessuno
    s.meteo_prog, s.meteo_target = [], s.weather.wet
    CI.ferma(s)
    # niente rotture, errori e commissari: si confrontano i piani, non la fortuna
    io.reliability, io.consistency = 1.0, 100.0
    s._maybe_incident = lambda dt: None
    s._track_limits = lambda e, dt: None
    s._parla = lambda *a, **k: None
    monta(s, io, piano)
    io.piano_bloccato = True
    return s


def monta(sim, e, piano: Piano) -> None:
    """Mette quel piano sulla macchina, gomma di partenza compresa."""
    if piano.partenza != e.tyre:
        tyres.rendi_treno(e)
        e.used_compounds.clear()
        GO.monta(sim, e, piano.partenza, tyres.prendi_treno(e, piano.partenza))
    e.plan = [tuple(s) for s in piano.soste]


class Confronto:
    """Il conto intero, un piano alla volta: la schermata chiama `avanti` a
    ogni fotogramma e intanto fa vedere a che punto e'."""

    def __init__(self, sim, e):
        self.sim, self.e = sim, e
        self.piani = candidati(sim, e)
        self.fatti = 0

    @property
    def finito(self) -> bool:
        return self.fatti >= len(self.piani)

    def avanti(self) -> None:
        if self.finito:
            return
        p = self.piani[self.fatti]
        s = _da_sola(self.sim, self.e, p)
        s.fast_forward(dt=PASSO)
        io = s.entrants[0]
        p.tempo = io.finished_time if io.status == "finished" else float("inf")
        self.fatti += 1
        if self.finito:
            self._domeniche()

    def _domeniche(self) -> None:
        """Le trecento domeniche. Lo stesso sorteggio vale per tutti i piani:
        e' la stessa gara corsa in modi diversi, non gare diverse."""
        sim = self.sim
        self.piani = [p for p in self.piani if p.tempo < float("inf")]
        rng = random.Random(sim.gs.round * 101 + self.e.grid)
        passa = sim.track.traits.get("overtaking", 0.5)
        regge = {m: _regge(sim, self.e, m) for m in ("soft", "medium", "hard")}
        dubbio = self.e.dubbio_vita or {}
        for _ in range(PROVE):
            # di safety car ce n'e' poco meno di una a gara (soglie del collaudo)
            neutre = [(rng.uniform(1, sim.laps), rng.random() < 0.45)
                      for _k in range(2) if rng.random() < 0.42]
            # durano meno, o di piu': quanto, lo hanno detto i lunghi del venerdi'
            gomme = {m: rng.gauss(0.0, dubbio.get(m, 0.10)) for m in regge}
            traffico = [rng.uniform(0.0, 1.0) for _k in range(5)]
            for p in self.piani:
                t = p.tempo
                giri = [g for g, _m in p.soste]
                for inizio, virtuale in neutre:
                    # la sosta che cadeva li' attorno si fa sotto la safety car
                    vicine = [g for g in giri if -3 <= g - inizio <= 8]
                    if vicine:
                        sconto = 1.0 - (W.PERDITA_VSC if virtuale else W.PERDITA_SC)
                        t -= sim.perdita_box * sconto
                        giri.remove(vicine[0])
                # chi tira le gomme al limite paga caro se durano meno
                tagli = [0] + [g for g, _m in p.soste] + [sim.laps]
                for a, b, m in zip(tagli, tagli[1:], p.mescole):
                    tirata = (b - a) / max(1.0, regge[m])
                    t += max(-0.3, gomme[m]) * (b - a) * tirata * 0.9
                # e uscendo dai box ci si ritrova dietro a qualcuno
                for k, _s in enumerate(p.soste):
                    t += traffico[k % 5] * (TRAFFICO_S[0] + TRAFFICO_S[1] * (1.0 - passa))
                p.esiti.append(t)
        for i in range(PROVE):
            migliore = min(self.piani, key=lambda p: p.esiti[i])
            migliore.vince += 1.0 / PROVE
        rif = min(statistics.mean(p.esiti) for p in self.piani)
        for p in self.piani:
            p.medio = statistics.mean(p.esiti) - rif
            p.peggio = sorted(p.esiti)[int(PROVE * 0.9)] - rif
        self.piani.sort(key=lambda p: p.medio)
