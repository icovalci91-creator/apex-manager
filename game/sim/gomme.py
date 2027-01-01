"""La temperatura della gomma: quella che decide se e' una gomma o un pattino.

Fino a ieri la gomma di questo gioco era due numeri - quanti giri ha fatto e
quanti ne regge - piu' una finestra di temperatura che guardava il termometro
dell'asfalto e basta. Cioe' una gomma che non si scalda guidando e non si
raffredda dietro alla safety car: la stessa alle otto del mattino e all'ultimo
giro, per tutti nello stesso modo, qualunque cosa stessero facendo.

Una gomma vera invece e' un pezzo di gara a se'. Ha una finestra di
temperatura larga una ventina di gradi, e dentro quella finestra tiene; sotto
non si accende - e' il giro dopo la sosta, quello in cui si perdono due
secondi e ogni tanto anche la macchina - e sopra si sfoglia, perde aderenza e
si consuma il doppio. Quello che la porta dentro o fuori dalla finestra e'
tutto quello che succede in gara:

  * le curve la scaldano e i rettilinei la raffreddano, per cui a Budapest e'
    sempre al limite e a Monza non si scalda mai;
  * chi spinge la scalda, chi gestisce la tiene giu';
  * chi sta attaccato a un altro cuoce: nell'aria sporca la macchina scivola
    di piu' e all'anteriore arriva meno aria fresca. E' il motivo per cui
    inseguire per dieci giri non e' gratis nemmeno quando si sta li';
  * dietro alla safety car si gela, e alla ripartenza si e' su gomme fredde;
  * e sul bagnato la gomma non arriva mai dove vorrebbe.

E poi ci sono due modi di finire una gomma, e sono diversi. Il **consumo** e'
battistrada che resta sull'asfalto, e non torna. Il **calore** e' la carcassa che
si scalda giro dopo giro finche' la mescola non tiene piu': quello torna indietro,
in parte, se si alza il piede per qualche giro. Il primo si conta sui due assali
separati, perche' una macchina finisce sempre prima da una parte.

Non e' un numero in piu' sul cronometro: e' quello che rende diverso un giro
di lancio da un giro di gara, e una gomma tenuta bene da una buttata via in
cinque giri.
"""
from __future__ import annotations

from ..core import tyres

# Dove vuole stare ogni mescola, in gradi, e quanto e' larga la finestra. Le
# morbide lavorano piu' fredde e si accendono prima; le dure vogliono essere
# maltrattate, e finche' non lo sono non danno niente. Per l'asciutto lo dice il
# numero della mescola (`tyres.SPECIFICA`), qui ci sono le due da bagnato.
FINESTRA_ACQUA = {"inter": 72.0, "wet": 58.0}


def finestra(track, comp: str) -> float:
    if comp in tyres.MESCOLE:
        return tyres.specifica(track, comp)["finestra"]
    return FINESTRA_ACQUA.get(comp, 100.0)


# Quanti gradi si puo' stare fuori senza pagarla. I due numeri non sono uguali
# apposta, ed e' la gomma a non essere simmetrica: sotto la finestra la mescola
# rende meno ma la si riporta su - basta spingere un giro - mentre sopra si
# sfoglia, e quello che si e' sfogliato non torna. Il precipizio sta da una
# parte sola.
#
# Con la finestra stretta uguale dai due lati succedeva una cosa sbagliata:
# una vettura che gestiva il passo usciva dalla finestra dal basso su meta'
# calendario e non ci rientrava piu', perche' era proprio il gestire a
# raffreddarla. Un pilota che alza di un decimo non congela le gomme.
LARGO_FREDDO = 23.0
LARGO_CALDO = 14.0

# Dove va a finire la gomma se si continua cosi': l'asfalto piu' quello che le
# si sta chiedendo. Su una pista media, con l'asfalto a quaranta gradi e un
# passo di gara normale, sono un'ottantina di gradi sopra - che e' quello che
# si legge sui monitor.
SALTO = 62.0
# quanto conta quello che il circuito le chiede: dove si curva sempre si
# scalda, dove si tira dritto si raffredda
LAVORO = 0.55
# e chi la insegue la cuoce: meno aria fresca davanti e piu' scivolate
ARIA_SPORCA = 9.0
# quanti gradi al giro si avvicina a dove sta andando. Una gomma non ci
# arriva in un giro e non ci arriva mai del tutto: due o tre giri per
# accendersi, ed e' esattamente la durata di un giro di lancio
RILASSA = 0.42

# Con che temperatura si esce dai box. Con le coperte quasi in finestra, senza
# quelle si esce con la gomma dell'asfalto e ci si arrangia.
COPERTE = 80.0

# Quanto costa starne fuori, in secondi al giro, sulla pista media. Freddo e
# caldo non costano uguale: sul freddo non si ha aderenza ma si sa; sul caldo
# la gomma si muove sotto e la macchina non fa mai due curve uguali.
PENA_FREDDO = 1.30
PENA_CALDO = 1.05
ESPONENTE = 1.6
# e sopra la finestra si consuma piu' in fretta, che e' il vero prezzo
SOVRA_USURA = 0.55

# Il calore dentro la gomma. La superficie si scalda e si raffredda in due o tre
# giri; la carcassa ci mette uno stint, ed e' lei che decide quanto si perde a
# meta' gara su una pista che scotta. Parte tiepida dai box e insegue la
# superficie piano piano, in su e in giu': chi molla per cinque giri qualcosa
# ritrova, chi si ferma riparte da zero.
CARCASSA = 0.11             # quanto si avvicina alla superficie, a ogni giro
CARCASSA_BOX = 14.0         # e quanto e' piu' fredda della superficie, appena montata
CARCASSA_SOGLIA = -8.0      # da quanti gradi, contro la finestra, si comincia a pagare
CALORE_S = 0.045            # secondi al giro per ogni grado oltre, sulla pista media

# L'assale che finisce prima. Le curve veloci mangiano l'anteriore, le uscite dalle
# curve lente il posteriore, e la macchina ci mette il suo: chi ha il muso che
# morde fa lavorare il retrotreno. Quando le due cose vanno dalla stessa parte la
# gomma dura meno; quando si compensano dura di piu', ed e' una delle ragioni per
# cui l'assetto giusto la domenica non e' quello del sabato.
ASSE_PISTA = 0.075          # quanto pesa il circuito, dal tutto dietro al tutto davanti
ASSE_MACCHINA = 0.060       # e quanto ci mette la macchina


def asse_pista(track) -> float:
    """Che assale soffre qui: +1 l'anteriore, -1 il posteriore."""
    v = getattr(track, "_asse_gomma", None)
    if v is None:
        mappa = getattr(track, "domain_map", None) or []
        n = float(len(mappa) or 1)
        q = {d: mappa.count(d) / n for d in ("veloci", "medie", "trazione", "lente")}
        v = q["veloci"] + 0.6 * q["medie"] - 0.5 * q["trazione"] - 0.9 * q["lente"]
        v = max(-1.0, min(1.0, (v - 0.04) / 0.08)) if mappa else 0.0
        track._asse_gomma = v
    return v


def assali(track, asse_auto: float) -> tuple:
    """Quanto consuma davanti e quanto dietro, contro una macchina in pari."""
    s = ASSE_PISTA * (asse_pista(track) + 0.5 * getattr(track, "gomma_asse", 0.0))
    s += ASSE_MACCHINA * max(-1.0, min(1.0, asse_auto))
    return 1.0 + s, 1.0 - s


def carattere(team, track, piloti_assetto: dict, ottimo: dict, media: float) -> tuple:
    """Come questa vettura tratta le gomme: (quanto le consuma, che assale).

    Conta la macchina contro la griglia di oggi e non un numero assoluto: se
    tutti crescono, nessuno le tratta meglio degli altri. Il resto lo fa
    l'assetto di quel pilota: troppa campanatura cuoce la spalla, una macchina
    troppo rigida pattina e una troppo morbida rolla.
    """
    car = team.car
    z = max(-1.0, min(1.0, (dolcezza(car) - media) / 11.0))
    fuori = {k: max(-1.0, min(1.0, (piloti_assetto.get(k, 50.0) - ottimo.get(k, 50.0)) / 40.0))
             for k in ("camber", "stiffness", "brake_bias")}
    rigida = float((car.parts["suspension"].disegno or {}).get("rigidezza", 0.0) or 0.0) \
        if "suspension" in car.parts else 0.0
    cura = (1.0 - 0.085 * z + 0.030 * max(-0.4, fuori["camber"])
            + 0.030 * abs(fuori["stiffness"]) + 0.015 * rigida)
    asse = (-0.6 * float(getattr(car, "balance", 0.0) or 0.0)
            + 0.8 * fuori["brake_bias"] + 0.4 * fuori["camber"])
    # e chi la gomma di quest'anno non la conosce ancora la consuma di piu'
    from ..core.gomme_nuove import NON_ADATTA
    ignota = 1.0 + NON_ADATTA * (1.0 - float(getattr(team, "gomme_adatta", 1.0)))
    return max(0.88, min(1.12, cura)) * ignota, max(-1.0, min(1.0, asse))


def dolcezza(car) -> float:
    """Quanto e' gentile con le gomme per com'e' fatta: gli stessi pezzi, con gli
    stessi pesi, dell'obiettivo "Piu' gentile con le gomme" dell'inverno."""
    from ..core.nextcar import AREE
    return sum(w * car.p(k) for k, w in AREE["gomme"]["parts"].items())


def regime(track, e, comp: str, track_temp: float, spinta: float = 1.0) -> float:
    """A che temperatura si assesta quella mescola, girando da soli."""
    lavoro = LAVORO * float(getattr(track, "pilota_rel", 1.0))
    lavoro += (1.0 - LAVORO)
    # quanto le si sta chiedendo: il passo scelto pesa piu' che linearmente,
    # perche' e' scivolando che la gomma si scalda. Ma non al quadrato: la
    # maggior parte del calore lo fa l'energia che passa nella gomma in curva,
    # e quella non cala del venti per cento perche' si e' alzato di un decimo
    spinta = max(0.85, min(1.15, spinta)) ** 1.3
    deg = 0.72 + 0.55 * float(track.traits.get("tyre_wear", 0.6))
    return track_temp + SALTO * lavoro * spinta * deg


def bersaglio(sim, e) -> float:
    """Dove sta andando la gomma di questa vettura, in gradi."""
    t = regime(sim.track, e, e.tyre, sim.cond.track_temp, e.push_mode)
    t += ARIA_SPORCA * e.dirty_air
    if sim.safety_car > 0:
        # dietro alla safety car non si scalda niente: si va piano e basta
        t = sim.cond.track_temp + 0.30 * (t - sim.cond.track_temp)
    t -= 26.0 * sim.weather.wet
    return tenuta_di_mano(sim.track, e, e.tyre, t)


def tenuta_di_mano(track, e, comp: str, t: float) -> float:
    """Chi le gomme le sa tenere le porta dove vuole invece di subirle."""
    return t + (finestra(track, comp) - t) * 0.22 * (e.tyre_skill / 100.0)


def aggiorna(sim, e, quota: float = 1.0) -> None:
    """Avvicina la gomma a dove sta andando. `quota` e' la frazione di giro."""
    passo = min(1.0, RILASSA * max(0.0, quota))
    e.gomma_t += (bersaglio(sim, e) - e.gomma_t) * passo
    e.carcassa_t += (e.gomma_t - e.carcassa_t) * min(1.0, CARCASSA * max(0.0, quota))
    e.finestra_t = finestra(sim.track, e.tyre)


def consuma(sim, e, vita: float, quota: float) -> None:
    """Un pezzo di giro in piu' sui due assali. Vale quello messo peggio."""
    a, p = assali(sim.track, e.asse_gomme)
    e.usura_a += vita * a
    e.usura_p += vita * p
    e.tyre_age = max(e.usura_a, e.usura_p)
    e.giri_gomma += quota


def calore(sim, e) -> float:
    """Secondi al giro che si perdono per il calore accumulato dentro."""
    if e.tyre not in tyres.MESCOLE:
        return 0.0
    oltre = e.carcassa_t - e.finestra_t - CARCASSA_SOGLIA
    if oltre <= 0.0:
        return 0.0
    return (CALORE_S * oltre * float(getattr(sim.track, "grip_rel", 1.0)) * sim.tyre_deg
            * getattr(sim.track, "gomma_calore", 1.0))


def fuori(e) -> float:
    """Quanto e' fuori finestra: sotto -1 e' fredda, sopra +1 e' calda.

    Le due meta' si misurano con due righelli diversi, perche' la finestra non
    e' simmetrica: uno vale ventitre gradi sotto e uno quattordici sopra.
    """
    scarto = e.gomma_t - e.finestra_t
    return scarto / (LARGO_CALDO if scarto > 0 else LARGO_FREDDO)


def secondi(sim, e) -> float:
    """Quanto costa al giro, qui, la gomma alla temperatura che ha."""
    x = fuori(e)
    if -1.0 < x < 1.0:
        return 0.0
    caldo = max(0.0, x - 1.0) ** ESPONENTE
    freddo = max(0.0, -x - 1.0) ** ESPONENTE
    grip = float(getattr(sim.track, "grip_rel", 1.0))
    return (PENA_CALDO * caldo + PENA_FREDDO * freddo) * grip


def usura(e) -> float:
    """Di quanto la temperatura moltiplica il consumo."""
    return 1.0 + SOVRA_USURA * max(0.0, fuori(e) - 1.0)


def dai_box(sim, comp: str) -> float:
    """Con che temperatura esce dai box una gomma nuova."""
    if getattr(sim, "senza_coperte", False):
        return sim.cond.track_temp + 6.0
    return min(COPERTE, finestra(sim.track, comp))


def monta(sim, e, comp: str, consumata: float = 0.0) -> None:
    """Mette sotto un treno: nuovo, o con la vita che ha gia' lasciato."""
    e.tyre = comp
    e.used_compounds.add(comp)
    e.treno = consumata
    e.tyre_life = sim._tyre_life(e, comp)
    from .weekend import resa_finestra
    e.resa_monta = resa_finestra(sim.track, comp, sim.cond.track_temp)
    e.usura_a = e.usura_p = e.tyre_age = consumata * e.tyre_life
    e.giri_gomma = 0.0
    e.finestra_t = finestra(sim.track, comp)
    e.gomma_t = dai_box(sim, comp)
    e.carcassa_t = e.gomma_t - CARCASSA_BOX


def limite(e) -> str:
    """Da che parte sta finendo la gomma, se da una parte finisce."""
    if max(e.usura_a, e.usura_p) < 0.25 * e.tyre_life:
        return ""
    scarto = (e.usura_a - e.usura_p) / max(0.1, e.usura_a + e.usura_p)
    return "davanti" if scarto > 0.02 else ("dietro" if scarto < -0.02 else "")


def etichetta(e) -> str:
    """Come sta, in una parola, per il tabellone."""
    x = fuori(e)
    if x < -1.0:
        return "fredda"
    if x > 1.0:
        return "calda"
    return "in temperatura"
