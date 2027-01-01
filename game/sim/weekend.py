"""Simulazione del fine settimana di gara.

La gara e' continua: ogni vettura avanza in metri e i sorpassi si risolvono
quando due monoposto sono realmente a contatto, cosi' l'animazione 2D e il
risultato provengono dalla stessa simulazione.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .. import config as C

from ..core import tyres
from . import bandiere_gara as BG
from . import direzione as DG
from . import energia as EN
from . import analisi as AN
from . import freni as FR
from . import benzina as BZ
from . import cielo as CI
from . import gomme as GO
from . import lunghi
from . import manovre as MV
from . import muretto as MU


# Quanto pesano, sul giro, le cose che cambiano da un giro all'altro. Sono i
# livelli: tarati su quello che si vede nel mondo vero, e uguali per tutti. La
# forma - quanto quello stesso chilo o quello stesso decimo di aderenza costa
# *qui* - la da' il circuito, con i moltiplicatori che il modello di giro si e'
# misurato quando la pista si e' tarata. Un chilo di benzina a Losail costa
# quasi il doppio che a Monza, e adesso la gara lo sa.
DRIVER_S_PER_POINT = 0.046     # un punto di valutazione pilota
FUEL_S_PER_KG = 0.032          # un chilo di benzina nel serbatoio
MEDIA_S = 0.42                 # quanto la media perde sulla morbida di riferimento
MESCOLA_S = 28.0               # e la forbice di aderenza delle gomme da bagnato
GOMMA_S = 22.0                 # e quella fra una gomma nuova e una finita
# Come si consuma quella gomma dentro alla sua vita. L'esponente poco sopra a
# uno da' la curva vera: il degrado non aspetta la fine dello stint, comincia
# subito e cresce piano. A meta' vita di una media e' gia' piu' di un secondo al
# giro, ed e' quello che rende sensato provare l'undercut. Era 0.11, e col
# confronto delle strategie si e' visto cosa voleva dire: una sosta sola vinceva
# dappertutto, di dieci secondi anche in Bahrain e a Barcellona, dove il muretto
# ne programmava giustamente due. Con 0.15 e una morbida che serve a qualcosa le
# soste diventavano due quasi dappertutto: il resto adesso lo fa il calore, che
# si paga dove scotta e non dove la gomma si consuma e basta.
PERDITA_GOMMA = 0.12           # quanto vale, in quota di GOMMA_S, l'intera vita
ESPONENTE_GOMMA = 1.25         # quasi lineare: la parabola regalava mezzo stint
CADUTA_GOMMA = 0.55            # e dopo la vita nominale la gomma non cala: cade

# Undercut e overcut. La sosta non e' un appuntamento preso il venerdi': e'
# una mossa, e la si fa quando la gomma nuova rende piu' di quello che si sta
# perdendo in pista. Il conto e' quello vero del muretto: la gomma fresca vale
# `guadagno` secondi al giro, il giro di rientro con la gomma fredda ne
# restituisce un pezzo, e quello che resta si accumula per tutti i giri in cui
# l'altro resta fuori. Se quel totale copre il distacco, ai box si prende una
# posizione che in pista non si prenderebbe mai.
ASFALTO_SOTTO = 67.0      # di quanto l'asfalto sta sotto alla finestra della gomma
ANTICIPO_MAX = 7          # di quanti giri il muretto si permette di anticipare
RITARDO_MAX = 5           # e di quanti di ritardare, quando conviene l'overcut
FINESTRA_UNDERCUT = 2.4   # entro quanti secondi chi sta davanti e' a tiro
GUADAGNO_UNDERCUT = 0.40  # s/giro di gomma fresca sotto cui non vale la pena
QUOTA_OVERCUT = 0.86      # fin dove si allunga lo stint senza cadere nel gradino
GIRI_UNDERCUT = 2.5       # su quanti giri si conta il vantaggio della gomma nuova
PREZZO_RIENTRO = 0.85     # il giro di uscita con la gomma fredda si paga
GIRI_BLOCCO_BOX = 2       # da quanti giri si e' dietro allo stesso, per provarci

# Gli ordini di squadra. Due macchine della stessa scuderia non si giocano
# niente fra loro: quello che si giocano e' il posto davanti, e se quella
# dietro va piu' forte tenerla li' e' regalare secondi a un avversario. Al
# muretto lo dicono con la frase piu' famosa della radio - "lascialo passare" -
# e non e' generosita', e' aritmetica.
# Un ordine non lo si da' perche' due macchine si sono trovate affiancate un
# istante: lo si da' quando il compagno piu' veloce e' bloccato li' dietro da
# qualche giro e non ne esce. Senza quella condizione ne uscivano dieci a gara,
# contro la manciata a stagione che si sente alla radio in pista.
ORDINE_PASSO = 0.40       # di quanto quella dietro dev'essere piu' veloce
ORDINE_GIRI = 2           # e da quanti giri e' li' dietro senza venirne fuori
ORDINE_PREDA = 5.0        # ci dev'essere qualcuno davanti da prendere, entro tanti secondi
ORDINE_POSTI = 10         # e si fa solo dove i punti ci sono davvero
ORDINE_FINE = 0.90        # negli ultimi giri non si scambia piu' niente
ORDINE_ATTESA = 240.0     # e dopo uno scambio non ci si ripensa per un pezzo

# La pioggia che si vede arrivare. La previsione il muretto ce l'ha - e' la
# stessa che il giocatore legge in alto - ma fino a ieri non la usava nessuno:
# il piano dell'asciutto si stracciava solo quando l'acqua era gia' li'. In
# pista e' il contrario, ed e' il momento in cui una gara bagnata si decide:
# chi legge bene entra un giro prima e si ritrova mezzo minuto di vantaggio,
# chi legge male entra un giro dopo e la gara e' finita. Entrare troppo presto
# pero' e' anche peggio, perche' si girano due giri con le intermedie
# sull'asciutto: per questo la finestra e' stretta e serve un muretto che ci
# creda davvero.
# Chi non usa le mescole diverse che il regolamento impone. In pista e' la
# squalifica; qui sono trenta secondi per ognuna che manca, che costano piu' di
# una sosta: restare fuori non deve mai convenire, ma dimenticarsene non deve
# nemmeno cancellare una domenica intera.
PENALITA_MESCOLA = 30.0
METEO_FINESTRA = 2        # entro quanti giri dall'acqua ci si muove
METEO_SOGLIA = 0.22       # e quanto forte deve essere data, per rischiare
COPERTURA_S = 2.0         # entro quanti secondi la sosta di chi insegue e' una minaccia

# La sosta sotto safety car. E' la mossa piu' redditizia di tutta la strategia
# di gara, ed e' l'unica che non si sceglie: si subisce l'occasione. Con la
# gara neutralizzata il gruppo si compatta e chi entra ai box perde molto meno
# di quello che perderebbe a gara lanciata, quindi chi aveva una sosta in
# programma nel giro di qualche giro la anticipa senza pensarci - quei secondi
# non tornano piu'. E' anche il motivo per cui una safety car ribalta una gara:
# non premia chi va forte, premia chi era nella finestra giusta quando e'
# uscita. Prima nel modello non se ne accorgeva nessuno: su dieci gare, quattro
# soste su duecentosettanta cadevano sotto safety car per puro caso, contro il
# venticinque-trenta per cento che si vede in pista.
PERDITA_SC = 0.55         # quanto costa la sosta con la safety car in pista
PERDITA_VSC = 0.78        # con la virtual e' meno regalo: rallentano tutti uguale
FINESTRA_SC = 12          # con la sosta entro tanti giri, si entra adesso
GOMMA_SC = 0.30           # o comunque se alla gomma resta meno di tanta vita
# E sotto l'acqua stare attaccati e' un'altra cosa ancora: dalla macchina
# davanti esce un muro di spruzzi e non si vede la staccata. Si perde di piu' e
# si prova a passare di meno, ed e' il motivo per cui certe gare bagnate sono
# file indiane che non si sbloccano.
SPRUZZI = 1.60

# ----------------------------------------------------------------- la scia
# L'aria che una monoposto si lascia dietro fa due cose opposte, e dipende da
# dove si e'. Sul dritto chi sta dietro trova meno resistenza e prende
# velocita': e' la scia, e attaccati vale qualche km/h in fondo al rettilineo.
# In curva la stessa aria toglie carico: l'anteriore non morde, si scivola, e
# piu' la curva e' veloce piu' si perde. Si conta punto per punto e non in
# media sul giro: e' cosi' che chi insegue si avvicina in fondo al dritto e si
# stacca di nuovo nel misto, ed e' li' - in fondo al dritto - che ci prova.
SCIA_MAX = 0.032            # quanto piu' veloce si va sul dritto, attaccati
SCIA_RAGGIO_S = 1.0         # oltre un secondo la scia non si sente piu'
ARIA_CURVA = {"veloci": 0.016, "medie": 0.011, "lente": 0.007, "trazione": 0.004}
ARIA_RAGGIO_S = 1.6         # l'aria sporca arriva piu' lontano della scia
# Piu' vicino di cosi' si e' uno di fianco all'altro: senza passare, non si va
# oltre. Prima era una distanza fissa di venti-sessanta metri, e le macchine
# stavano in fila come vagoni; adesso la distanza la fa l'aria.
DISTANZA_MINIMA_M = 8.0
# In fondo al dritto non conta il giro, conta a quanto ci si arriva. Chi ha
# meno ala, o piu' motore, li' sta attaccato e poi passa anche andando uguale
# sul giro; e chi e' veloce sul dritto si difende da uno che in curva lo mangia.
# Un chilometro all'ora in piu' su dieci secondi di dritto sono tre metri: con
# quattro o cinque ci si ritrova di fianco. Sull'acqua conta molto meno,
# perche' nessuno tiene giu' fino in fondo.
DRITTI_S = 0.10             # secondi di passo che vale ogni km/h in piu'
DRITTI_MAX = 5.0            # e oltre questa differenza non si conta
# In difesa si chiude l'interno della curva che arriva. Chi ci riesce toglie
# la strada buona a chi attacca, che deve provarci da fuori; chi non ci riesce
# se lo trova di fianco. Difendersi costa qualche metro, e un attacco andato a
# vuoto ne costa di piu': si e' frenato tardi e si esce storti.
COPERTURA_BASE = 0.35
COPERTURA_MESTIERE = 0.50
SORPASSO_COPERTO = 0.80     # attaccare da fuori, con l'interno chiuso
SORPASSO_APERTO = 1.60      # trovarsi l'interno libero
COSTO_DIFESA_M = 2.0
COSTO_ATTACCO_M = 3.0
# Entro quanto si puo' provare a passare: un secondo, come la finestra del DRS.
# Prima era una distanza in metri tarata sulla coda fissa, stretta proprio sui
# circuiti dove si passa di piu'; adesso che la distanza la fa l'aria serve
# una misura in tempo, uguale per tutti.
TIRO_S = 1.0
# Con l'acqua alta non e' piu' questione di aderenza: sotto le gomme c'e'
# l'acqua e non l'asfalto. Da li' in su si va piano e basta, per tutti, e chi
# ci sa fare ci guadagna solo un po'.
SOGLIA_ACQUAPLANO = 0.62
ACQUAPLANO_S = 9.0
# quanto gli spruzzi tolgono alla voglia di provarci. Cresce col quadrato:
# sotto la pioggerella non cambia niente, sotto l'acqua vera non si vede il
# cartello dei cento metri e nessuno si infila
SPRUZZI_SORPASSO = 0.75
# Quanto ci mette a entrare un chilo di benzina, quando il rifornimento e'
# permesso: le pompe dell'ultima era ne mandavano giu' poco piu' di otto al
# secondo, e una sosta con un pieno vero diventava una sosta lunga.
SECONDI_PER_KG = 0.12
BURN_KG_PER_LAP = 1.18    # settanta chili per una gara: il consumo del 2026

# Modalita' di guida (0.9 conserva, 1.0 normale, 1.1 attacca). Attaccare deve
# valere poco piu' di un secondo sul giro e costare caro in gomme e benzina:
# e' una scelta, non un pulsante che regala tempo.
PUSH_S_PER_LAP = 7.5      # 0.1 di push_mode = 0.75 s sul giro
PUSH_WEAR_EXP = 2.5       # attaccare consuma circa il 27% di gomma in piu'
PUSH_FUEL_EXP = 2.5       # e altrettanta benzina

# Giri che regge una gomma da bagnato sulla pista di riferimento. Quelle da
# asciutto lo dicono col loro numero, in `tyres.SPECIFICA`.
VITA_ACQUA = {"inter": 20.0, "wet": 27.4}


def abrasivita(track) -> float:
    """Quanto in fretta questo asfalto consuma la gomma, contro la media."""
    return 0.55 + 0.90 * float(track.traits.get("tyre_wear", 0.6))


def tenuta(track) -> float:
    """Quanto a lungo la gomma resta in vita qui, contro la media.

    Non e' l'inverso dell'abrasivita': una pista dolce non consuma poco e
    basta, allunga anche la finestra in cui la gomma lavora. E' il motivo per
    cui a Monaco si fa mezza gara con lo stesso treno e in Qatar no.
    """
    return 1.50 - 0.78 * float(track.traits.get("tyre_wear", 0.6))


def resa_finestra(track, comp: str, track_temp: float) -> float:
    """Che parte della sua durata quella mescola rende con questo asfalto."""
    if comp not in tyres.MESCOLE:
        return 1.0
    fuori = (track_temp - (tyres.specifica(track, comp)["finestra"] - ASFALTO_SOTTO)) / 18.0
    return max(0.55, 1.0 - 0.22 * max(0.0, fuori) ** 1.6 - 0.10 * max(0.0, -fuori) ** 1.6)


def vita_treno(track, e, track_temp: float, comp: str, distance: float = 1.0) -> float:
    """Quanta vita ha un treno nuovo di quella mescola, su questa macchina."""
    if comp in tyres.MESCOLE:
        gomma = tyres.specifica(track, comp)
        # sopra la sua finestra si sfoglia, sotto non si accende. L'asfalto a cui
        # lavora bene sta una settantina di gradi sotto alla gomma
        base = gomma["durata"] * resa_finestra(track, comp, track_temp)
    else:
        base = VITA_ACQUA[comp]
    return base * tenuta(track) * (0.78 + 0.42 * e.tyre_skill / 100.0) * distance


def consumo_giro(track, e, track_temp: float, deg: float = 1.0) -> float:
    """Quanta di quella vita se ne va in un giro normale. Il regolamento ci entra
    qui, cosi' il muretto e la pista fanno lo stesso conto: prima una stagione di
    gomme piu' fragili la si scopriva soltanto correndo."""
    caldo = max(0.72, min(1.55, 1.0 + 0.020 * (track_temp - 35.0)))
    return (abrasivita(track) * (1.30 - 0.55 * e.tyre_skill / 100.0)
            * caldo * deg * e.cura_gomme)


def stint_atteso(track, e, track_temp: float, distance: float = 1.0,
                 comp: str = "medium", deg: float = 1.0) -> float:
    """Giri che regge un treno di gomme qui: il conto che il muretto fa prima
    di scrivere il piano gara.

    E' lo stesso conto della simulazione - vita diviso consumo al giro - senza
    quello che in gara si scopre soltanto correndo: il traffico, la safety
    car, la pioggia, quanto forte si e' deciso di andare.
    """
    tasso = consumo_giro(track, e, track_temp, deg) * max(GO.assali(track, e.asse_gomme))
    crede = (e.stima_vita or {}).get(comp, 1.0)
    return vita_treno(track, e, track_temp, comp, distance) * crede / max(0.05, tasso)


DRY_TANK_PENALTY = 8.0    # secondi al giro quando il serbatoio e' vuoto

# Quanto spesso si rompe qualcosa. E' la probabilita' per giro di una vettura
# perfettamente sana moltiplicata per quanto le manca all'affidabilita' piena:
# tarata perche' in una stagione i guasti siano circa uno a gara su ventidue
# macchine, come succede davvero. Le monoposto moderne si rompono poco: quello
# che ferma le gare sono i contatti.
RISCHIO_ROTTURA = 0.0088
KM_GIRO_MEDIO = 5.09       # il giro medio del calendario, su cui e' tarato

# A che distanza si riesce a stare dietro. Piu' vicino di cosi' non si sta:
# l'aria della macchina davanti toglie carico all'anteriore e la macchina non
# gira piu'. Dove si sorpassa facile ci si mette a mezzo secondo, dove non si
# sorpassa si resta a un secondo abbondante e si aspetta l'errore.
# Quanto si aspetta prima di riprovarci: una zona di sorpasso per volta, non
# un tentativo a giro. Su un circuito con quattro punti buoni si prova quattro
# volte, su uno che ne ha uno si prova una volta.
ATTESA_ZONA = 6.0
# Il vantaggio di passo che serve per passare: nella zona migliore che esista
# poco, in una zona scarsa molto di piu'.
SOGLIA_ZONA = 0.15
SOGLIA_SCARSA = 1.15
FORZA_SORPASSO = 0.45
# Quanto puo' arrivare a valere un tentativo, per quanto grosso sia il divario
# di passo: dove non c'e' spazio non si passa nemmeno con due secondi al giro.
# La pendenza e' piu' piatta di quanto sembrerebbe naturale, e c'e' un motivo
# misurato: con una pendenza forte i circuiti da rettilineo lungo scappavano
# via - Baku a settantaquattro sorpassi contro quarantacinque veri, Monza a
# sessantaquattro contro quaranta - mentre quelli stretti ne facevano troppo
# pochi. Nel mondo vero la forbice va da sei a cinquanta, non da otto a
# settantaquattro: il circuito conta molto, ma non quanto il modello credeva.
TETTO_BASE = 0.022
TETTO_PISTA = 0.185
# E quanto pesa lo spazio per stare affiancati, che e' l'altra meta' della
# stessa cosa: la parte fissa e' quella che c'e' dappertutto, la parte
# variabile e' quella che il circuito aggiunge.
SPAZIO_A = 0.20
SPAZIO_B = 0.80
# La facilita' di sorpasso satura. Sotto la meta' della scala il modello e i
# numeri veri vanno d'accordo: sei sorpassi a Monte Carlo, quindici a
# Budapest, venticinque a Madrid. Sopra, no - e la ragione non e' un errore di
# taratura ma una cosa vera: da un certo punto in poi il rettilineo in piu'
# non aggiunge sorpassi in proporzione, perche' chi difende ha lo stesso
# rettilineo per difendersi e il gruppo si allunga invece di compattarsi. Nel
# mondo vero il Red Bull Ring ne fa cinquanta e Monza quaranta pur essendo
# Monza il piu' veloce di tutti. Sopra meta' scala, quindi, la scala si
# comprime: e' l'unico posto dove il modello sbagliava di sistema.
SATURA_DA = 0.50
SATURA_QUOTA = 0.62
# Quanto pesa, sul tentativo, avere piu' energia in cassa dell'altro. Mezza
# batteria di vantaggio - che e' tanto, ci vogliono due giri di ricarica per
# farla - vale poco piu' di un terzo di possibilita' in piu'; e altrettanto in
# meno a chi si trova nella condizione opposta.
VANTAGGIO_CARICA = 0.70

# Quante volte al giro ci si prova davvero. Non una per ogni posto buono che il
# circuito offre: in pista si arriva a ridosso, si studia, e ci si prova nel
# punto migliore - due volte, tre su un circuito che perdona. Contarne una per
# zona faceva salire i sorpassi in proporzione al numero di rettilinei, che e'
# la ragione per cui a Baku, che di zone ne ha otto, ne uscivano sessantatre a
# gara contro i quarantacinque veri, mentre Interlagos, che ne ha tre e ne fa
# cinquanta, restava a venti.
TENTATIVI_GIRO = 2
TENTATIVI_APERTA = 3        # dove si passa facile ci si prova una volta di piu'
# e in una zona mediocre spesso non ci si prova nemmeno: si aspetta quella
# buona, che e' esattamente quello che fa un pilota
INGAGGIO_MINIMO = 0.30

# --------------------------------------------------------- il controsorpasso
# Passare costa energia: si arriva in fondo al dritto in attacco, si spende
# l'override, e quando si e' davanti la batteria e' piu' vuota di prima. Chi e'
# stato appena passato invece quell'energia ce l'ha ancora, ed e' per questo
# che in pista un sorpasso tirato via si paga al dritto successivo. Da qui il
# senso della gestione: spendere tutto per passare uno che ne ha di piu' vuol
# dire regalargli il posto due curve dopo.
COSTO_SORPASSO_MJ = 0.35
RISCOSSA_S = 55.0           # per quanto resta aperta la finestra della risposta
RISCOSSA_FORZA = 0.85       # e quanto pesa, sopra al vantaggio di carica
RISPOSTA_ATTESA = 7.0       # chi e' stato passato puo' rispondere alla zona dopo


def facilita(ot: float) -> float:
    """Quanto e' facile passare qui, con la scala compressa in alto.

    Il numero scritto nei dati dice quanto il circuito offre; questo dice
    quanto se ne traduce in sorpassi. Sotto meta' scala sono la stessa cosa,
    sopra no, perche' il rettilineo in piu' lo ha anche chi si difende.
    """
    ot = max(0.0, min(1.0, float(ot)))
    if ot <= SATURA_DA:
        return ot
    return SATURA_DA + (ot - SATURA_DA) * SATURA_QUOTA


def follow_gap(track) -> float:
    ot = float(track.traits.get("overtaking", 0.5))
    return 22.0 + 40.0 * (1.0 - ot)


# --------------------------------------------------------------------- meteo
@dataclass
class Weather:
    label: str = "sereno"
    wet: float = 0.0          # 0 asciutto .. 1 diluvio
    track_temp: float = 30.0
    air_temp: float = 22.0
    wind: float = 8.0         # km/h: quanto e' ballerina la macchina in curva
    cloud: float = 0.2        # 0 sole pieno .. 1 coperto: scalda l'asfalto o no
    rain_forecast: list = field(default_factory=list)

    @classmethod
    def generate(cls, track, rng: random.Random) -> "Weather":
        """Il tempo che fa dove e quando si corre davvero.

        Non e' un numero a caso fra dodici e trentaquattro gradi: Las Vegas si
        corre di notte a novembre e Singapore col buio in ottobre, e sono due
        mondi. Ogni circuito porta con se' la temperatura del suo mese, quanto
        piove da quelle parti e quanto tira vento; il resto - sole o nuvole,
        acquazzone o no - cambia da un fine settimana all'altro.
        """
        clima = getattr(track, "climate", None) or {}
        media = float(clima.get("temp", 22.0))
        oscilla = float(clima.get("swing", 6.0))
        pioggia = float(clima.get("rain", 0.20))
        vento_base = float(clima.get("wind", 10.0))

        wet = 0.0
        label = "sereno"
        cloud = max(0.0, min(1.0, rng.betavariate(2.0, 3.5)))
        r = rng.random()
        if r < pioggia * 0.40:
            wet, label, cloud = rng.uniform(0.55, 0.95), "pioggia intensa", 1.0
        elif r < pioggia:
            wet, label, cloud = rng.uniform(0.20, 0.55), "pioggia leggera", 0.9
        elif r < pioggia + 0.22:
            label, cloud = "nuvoloso", max(cloud, 0.55)
        elif r < pioggia + 0.32:
            label, cloud = "coperto", max(cloud, 0.80)
        else:
            cloud = min(cloud, 0.35)

        air = rng.gauss(media, oscilla * 0.45) - 4.0 * wet - 2.0 * cloud
        # l'asfalto prende il sole: di giorno arriva a venti gradi sopra
        # all'aria, di notte a pochi, e sotto la pioggia si raffredda
        sole = (0.30 if getattr(track, "night", False) else 1.0) * (1.0 - 0.75 * cloud)
        track_temp = air + 3.0 + 17.0 * sole - 6.0 * wet
        vento = max(0.0, rng.gauss(vento_base, vento_base * 0.45))
        w = cls(label=label, wet=wet, track_temp=round(track_temp, 1),
                air_temp=round(air, 1), wind=round(vento, 1), cloud=round(cloud, 2))
        w.rain_forecast = w._forecast(track, rng)
        return w

    # ------------------------------------------------------------- evoluzione
    def drift(self, track, rng: random.Random) -> "Weather":
        """Il tempo del turno dopo: somiglia a questo, ma non e' questo.

        Il venerdi' non e' il sabato e il sabato non e' la domenica. Le cose si
        muovono con calma - la temperatura di qualche grado, le nuvole a
        strappi - ma la pioggia arriva e se ne va, e chi ha preparato tutto il
        fine settimana sull'asciutto la domenica si ritrova un'altra pista.
        """
        clima = getattr(track, "climate", None) or {}
        pioggia = float(clima.get("rain", 0.20))
        cloud = max(0.0, min(1.0, 0.62 * self.cloud + 0.38 * rng.betavariate(2.0, 3.5)))
        wet = self.wet
        if wet > 0.05:
            if rng.random() < 0.45:
                wet = 0.0                                  # ha smesso
            else:
                wet = max(0.05, min(1.0, wet * rng.uniform(0.55, 1.35)))
        elif rng.random() < pioggia * 0.45:
            wet = rng.uniform(0.20, 0.90)
        if wet > 0.55:
            label, cloud = "pioggia intensa", 1.0
        elif wet > 0.05:
            label, cloud = "pioggia leggera", max(cloud, 0.9)
        elif cloud > 0.75:
            label = "coperto"
        elif cloud > 0.50:
            label = "nuvoloso"
        else:
            label = "sereno"
        media = float(clima.get("temp", 22.0))
        air = 0.70 * self.air_temp + 0.30 * rng.gauss(media, 2.5) - 3.0 * wet
        sole = (0.30 if getattr(track, "night", False) else 1.0) * (1.0 - 0.75 * cloud)
        w = Weather(label=label, wet=round(wet, 3), air_temp=round(air, 1),
                    track_temp=round(air + 3.0 + 17.0 * sole - 6.0 * wet, 1),
                    wind=round(max(0.0, 0.6 * self.wind
                                   + 0.4 * rng.gauss(float(clima.get("wind", 10.0)), 4.0)), 1),
                    cloud=round(cloud, 2))
        w.rain_forecast = w._forecast(track, rng)
        return w

    def _forecast(self, track, rng: random.Random) -> list:
        """Cosa dicono i radar per la gara: a che punto e quanta acqua.

        E' una previsione, non un fatto: dice che sta arrivando e quando, non
        quanto durera' esattamente. Basta a decidere se rischiare le gomme da
        asciutto o fermarsi subito.
        """
        clima = getattr(track, "climate", None) or {}
        p = float(clima.get("rain", 0.20))
        fuori = []
        if self.wet > 0.05:
            if rng.random() < 0.50:
                fuori.append((round(rng.uniform(0.15, 0.70), 2), 0.0))
        elif rng.random() < p * 0.75:
            quando = round(rng.uniform(0.10, 0.75), 2)
            fuori.append((quando, round(rng.uniform(0.25, 0.85), 2)))
            if rng.random() < 0.35:
                fuori.append((round(min(0.95, quando + rng.uniform(0.15, 0.40)), 2), 0.0))
        return fuori

    def forecast_label(self) -> str:
        """La previsione detta a parole, per il muretto."""
        if not self.rain_forecast:
            return ("continua a piovere per tutta la gara" if self.wet > 0.05
                    else "asciutto per tutta la gara")
        quota, forza = self.rain_forecast[0]
        quando = ("nei primi giri" if quota < 0.2 else
                  "verso il primo terzo" if quota < 0.4 else
                  "a meta' gara" if quota < 0.6 else
                  "nell'ultimo terzo")
        if forza <= 0.05:
            return f"la pioggia dovrebbe smettere {quando}"
        forte = "acquazzone" if forza > 0.55 else "pioggia leggera"
        return f"{forte} in arrivo {quando}"


def _mmss(t: float) -> str:
    """Un tempo sul giro come lo scrive il tabellone."""
    m, s = divmod(max(0.0, t), 60.0)
    return f"{int(m)}:{s:06.3f}"


# ------------------------------------------------------------------ concorrente
@dataclass
class Entrant:
    driver_id: str
    team_id: str
    code: str
    name: str
    colour: tuple
    number: int

    base_lap: float = 90.0        # giro di riferimento a secco, serbatoio vuoto
    skill: float = 80.0
    consistency: float = 80.0
    tyre_skill: float = 80.0
    aggression: float = 70.0
    estro: float = 60.0           # quanto si inventa: traiettorie, staccate, giri
    racecraft: float = 80.0
    wet_skill: float = 80.0
    stamina: float = 90.0
    confidence: float = 65.0      # quanto si fida della macchina che ha sotto
    reliability: float = 0.95
    pit_time: float = 2.6
    strategy_skill: float = 75.0

    # stato in gara
    dist: float = 0.0
    lap: int = 0
    position: int = 1
    tyre: str = "medium"
    tyre_age: float = 0.0
    gomma_t: float = 90.0         # a che temperatura e' la gomma, in gradi
    freni_t: float = 500.0        # e a che temperatura sono i dischi
    freni_usura: float = 0.0      # quanto se n'e' consumato, da 0 a 1 e oltre
    raffredda: float = 0.5        # quanto e' raffreddata questa vettura, 0..1
    tyre_life: float = 25.0
    # la gomma per davvero: i due assali si consumano separati, e `tyre_age` e'
    # quello messo peggio. Poi i giri fatti, il calore che ha dentro e quanta
    # vita aveva gia' lasciato quando la si e' montata
    usura_a: float = 0.0
    usura_p: float = 0.0
    giri_gomma: float = 0.0
    carcassa_t: float = 70.0
    finestra_t: float = 104.0
    treno: float = 0.0
    cura_gomme: float = 1.0       # quanto questa macchina le consuma, contro la media
    asse_gomme: float = 0.0       # +1 carica l'anteriore, -1 il posteriore
    usati: list = None            # i treni usati nel camion: [mescola, consumo, giri]
    giri_treno: int = 0           # i giri che il treno aveva gia' quando lo si e' montato
    stima_vita: dict = None       # quanto il muretto crede che durino, contro il previsto
    dubbio_vita: dict = None      # e di quanto pensa di potersi sbagliare
    fuel: float = 100.0
    consumo: float = 1.0          # quanta benzina beve questo motore, in quote
    total_time: float = 0.0
    last_lap: float = 0.0
    giro_scorso: float = 0.0      # l'ultimo giro chiuso davvero, da cronometro
    best_lap: float = 999.0
    # il giro spezzato in tre, come sul tabellone: quello appena fatto, il
    # migliore di ognuno e i parziali gia' presi in questo giro
    sectors: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    best_sectors: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    live_sectors: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    lap_t0: float = 0.0           # da quando si sta girando questo giro
    sector_done: int = 0          # quanti parziali sono gia' scattati
    sector_shares: list = field(default_factory=lambda: [0.3333, 0.6667])
    vmax: float = 340.0           # punta di velocita' della vettura, km/h
    dritti: float = 280.0         # e la media sui rettilinei, che e' quella che fa i duelli
    status: str = "running"       # running | pitting | retired | finished
    dnf_reason: str = ""
    pit_timer: float = 0.0
    stops: int = 0
    plan: list = field(default_factory=list)     # [(giro, mescola)]
    used_compounds: set = field(default_factory=set)
    stock: dict = None            # set ancora nel camion, per mescola
    overtake_cd: float = 0.0
    dirty_air: float = 0.0
    aria: float = 0.0             # scia (+) o aria sporca (-) in questo istante
    manovra: float = 0.0          # dove si e' spostato per attaccare o difendere
    manovra_t: float = 0.0        # e per quanto ancora
    # le manovre in corso (vedi `manovre`): i metri da guadagnare o perdere un
    # po' alla volta, con chi ci si sta battendo e la cronaca da scrivere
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
    clean_lap: float = 90.0     # passo in aria libera, usato per valutare i duelli
    damage: float = 0.0
    push_mode: float = 1.0        # 0.9 conserva .. 1.1 attacca
    passo_benzina: float = 0.0    # quanto il muretto chiede di dare o di tenere
    passo_manuale: float | None = None   # il giocatore ha preso in mano il passo
    # l'energia elettrica: quanta ce n'e' in cassa e come la si sta usando
    carica: float = 4.0           # MJ nella batteria
    energy_mode: str = "normale"  # ricarica | normale | attacco
    energy_manual: bool = False   # il giocatore ha preso in mano la gestione
    energy_delta: float = 0.0     # cosa fa al giro, in secondi
    lift_coast: bool = False      # si alza il piede prima di frenare
    clipping: bool = False        # batteria a secco: niente spinta in fondo ai dritti
    scarica: bool = False         # batteria a terra: il dritto lo fa il termico
    superclip: bool = False       # ricarica a gas spalancato: si perde sul dritto
    mappa: str = "base"           # conservativa | base | spinta
    mappa_manuale: bool = False   # la mappatura la decide il giocatore
    mappa_delta: float = 0.0      # cosa costa o regala al giro, in secondi
    motore_usura: float = 0.0     # quanto lo si e' tirato, da 0 a 1 e oltre
    override_usi: int = 0
    override_t: float = 0.0       # da quanto e' acceso, per il tabellone
    ers_skill: float = 85.0       # quanto bene questa power unit riempie la batteria
    bloccato_da: str = ""         # dietro chi si e' incastrati...
    bloccato_giri: int = 0        # ...e da quanti giri
    piano_energia: int = 0        # >0 giri messi via per l'attacco, <0 giri di attacco
    tentativi_giro: int = 0       # quante volte ci ha gia' provato in questo giro
    riscossa: float = 0.0         # secondi di finestra per rispondere a chi l'ha passato
    riscossa_su: str = ""         # e a chi
    fuel_warned: bool = False
    # cosa aveva intorno quando si e' fermato: serve al muretto degli altri
    # per capire se quella sosta era un undercut da coprire
    pit_lap: int = -99
    pit_davanti: str = ""         # chi aveva davanti al momento della sosta
    pit_dietro: str = ""          # e chi aveva dietro
    pit_gap: float = 99.0         # e a quanti secondi era da quello davanti
    ritardi_sosta: int = 0        # quante volte ha gia' allungato lo stint
    sc_sfruttata: int = -1        # in quale neutralizzazione ha gia' approfittato
    ordine_cd: float = 0.0        # quanto manca prima di poter riscambiare
    # cosa gli ha chiesto il muretto: l'ordine sotto cui sta correndo, e da
    # quando. Vale per tutti, non solo per le nostre due macchine
    ordine: str = "libero"
    ordine_da: int = -99
    # "lascialo passare" chiesto a mano: a chi, da che giro lo fara', e se ha
    # risposto di no
    scambio_a: str = ""
    scambio_giro: int = 0
    scambio_rifiuto: bool = False
    tieni_posizioni: bool = False   # fra le nostre due non si combatte
    piano_bloccato: bool = False    # il piano l'ha scritto il giocatore
    box_richiesto: str = ""         # "box questo giro": ordine, non proposta
    # la gara la gestisce il muretto nostro o la si lascia al Team Principal.
    # Delegando, decide lui tutto quello che decideresti tu - ordini, soste,
    # passo, energia - e quanto lo fa bene dipende da chi hai messo li'
    delegato: bool = False
    domanda: dict = None            # la domanda aperta alla radio, se c'e'
    domanda_cd: int = -99           # e da che giro se ne puo' fare un'altra
    resa_monta: float = 1.0         # quanto rendeva l'asfalto quando si e' montato il treno
    asfalto_piano: float | None = None   # per che asfalto e' scritto il piano
    meteo_deciso: int = -1        # su quale previsione ha gia' deciso
    da_perdere: float = 0.0       # secondi che sta lasciando nel traffico dei doppiati
    grid: int = 1
    finished_time: float = 0.0
    is_player: bool = False
    terza: bool = False           # terza vettura: corre ma non prende punti
    laps_led: int = 0
    penalty_pending: float = 0.0     # secondi assegnati e non ancora scontati
    penalty_total: float = 0.0       # secondi complessivi ricevuti
    penalties_given: list = field(default_factory=list)   # infrazioni contestate
    under_review: float = 0.0        # secondi di attesa prima della decisione
    review_kind: str = ""
    scarto_giro: float | None = None  # quanto questo giro viene diverso dal solito
    avviso_mescole: int = 0          # quante ne mancavano all'ultimo avviso
    track_warnings: int = 0
    # la bandiera che gli stanno mostrando (vedi `direzione`), e per quanto
    bandiera: str = ""
    bandiera_t: float = 0.0
    nera_arancio: bool = False       # deve rientrare a riparare

    def lap_fraction(self, track_len: float) -> float:
        """A che punto del giro si e', contato sul cronometro."""
        return (self.dist % track_len) / track_len

    def compound_state(self) -> float:
        """1.0 = gomma fresca, cala fino allo 0 dopo il degrado.

        La curva e' quasi una retta, e non e' un dettaglio: con una parabola
        la prima meta' dello stint non costava niente, e siccome e' proprio
        li' che vive l'undercut, ai box non ci si fermava mai un giro prima.
        Adesso a meta' vita la gomma ha gia' restituito quasi la meta' di
        quello che ha da dare, e la sosta anticipata torna a essere una mossa.
        Oltre la vita nominale resta il gradino: la gomma non cala, cade.
        """
        x = self.tyre_age / max(1.0, self.tyre_life)
        if x <= 1.0:
            return 1.0 - PERDITA_GOMMA * x ** ESPONENTE_GOMMA
        return max(0.35, (1.0 - PERDITA_GOMMA) - CADUTA_GOMMA * (x - 1.0))

    def vita_gomma(self) -> float:
        """Quanta vita resta a questa gomma: 1 nuova, 0 alla fine del suo.

        Non e' la stessa cosa di `compound_state`, ed e' una distinzione che
        conta. Quello e' quanto la gomma *rende adesso*, e dentro la sua vita
        scende appena - quindici centesimi in tutto, che sul giro sono tre
        secondi. Questo e' quanto le manca, e va da uno a zero. Chiedersi
        "la gomma e' finita?" guardando il rendimento voleva dire non trovare
        mai una gomma finita: la soglia stava sotto al minimo raggiungibile, e
        cosi' alla radio non si sentiva mai "sono andate" e il muretto non
        approfittava mai della safety car per una gomma consumata.
        """
        return max(0.0, 1.0 - self.tyre_age / max(1.0, self.tyre_life))


# ------------------------------------------------------------------ simulazione
class RaceSim(DG.Commissari):
    NOME_VIRTUALE = "VIRTUAL SAFETY CAR"

    def __init__(self, gs, track, entrants: list, weather: Weather, laps: int,
                 kind: str = "gp", rng: random.Random | None = None, cond=None,
                 vita_vera: dict | None = None, limite_giri: int = 0):
        self.gs = gs
        self.vita_vera = dict(vita_vera or {})   # come si comportano le gomme oggi
        self.limite_giri = int(limite_giri)      # massimo per treno, zero se non c'e'
        self.track = track
        self.entrants = entrants
        self.weather = weather
        self.laps = laps
        self.kind = kind
        self.rng = rng or random.Random()
        self.time = 0.0
        self.track_len = track.length_km * 1000.0
        self.safety_car = 0.0
        self.sc_laps = 0
        self.vsc = False
        self.sc_conta = 0
        self.events: list = []
        self.finished = False
        self.classification: list = []
        self.registro = AN.Registro()      # per l'analisi del dopo gara
        self.doppiati: dict = {}           # chi ha gia' ricevuto le blu da chi
        self.rosse = 0                     # bandiere rosse esposte
        self.rossa_giro = 0                # il giro del primo quando l'hanno chiesta
        self.rossa_chiesta = False         # si finisce il giro e ci si ferma
        self.sospesa_t = 0.0               # quanto manca alla ripartenza
        self.via_t = 0.0                   # quando e' stato l'ultimo via da fermi
        # quando il primo ha tagliato il traguardo: da li' chi passa ha finito
        self.bandiera_t: float | None = None
        self._apri_direzione()
        from . import pace
        self.cond = cond if cond is not None else pace.from_weather(track, weather)
        # l'asfalto che si sono trovati - freddo o caldo, verde o gommato - sta
        # gia' dentro al giro base di ognuno. Qui resta solo quel poco che la
        # pista guadagna ancora mentre si corre, che vale mezzo secondo scarso
        self.evo = 1.004
        self.follow = follow_gap(track)
        self.wind_noise = pace.wind_noise(self.cond)
        # la previsione diventa un programma: a che giro l'acqua arriva e quanta
        self.meteo_prog = [(max(1, int(q * laps)), forza)
                           for q, forza in (getattr(weather, "rain_forecast", None) or [])]
        self.meteo_target = weather.wet
        # Quanto e' bagnata la *linea*, che non e' quanto sta piovendo. Le
        # monoposto passano sempre nello stesso posto e quel posto si asciuga
        # prima di tutto il resto: e' la traiettoria che si vede scurirsi giro
        # dopo giro mentre a un metro di distanza c'e' ancora l'acqua. E' li'
        # che si decide quando montare le slick, ed e' la ragione per cui chi
        # ci prova per primo o fa il capolavoro o va a muro.
        self.linea_asciutta = 0.0
        # degrado imposto dal regolamento in vigore: fisso per tutta la gara
        reg = getattr(gs, "regulations", None) or {}
        self.tyre_deg = float(reg.get("tyres", {}).get("deg_multiplier", 1.0))
        self.due_inter = bool(reg.get("tyres", {}).get("due_intermedie"))
        # gare accorciate: gomme e soglie di strategia si accorciano con loro,
        # altrimenti una gara al 50% si correrebbe senza mai fermarsi
        self.distance = float(getattr(gs, "race_distance", 1.0))
        # consumo tarato sul carico imbarcato: guidando normale si arriva in
        # fondo con un filo di riserva, qualunque sia la lunghezza della gara.
        # make_race lo ricalcola appena sa quanta benzina c'e' a bordo.
        self.burn_per_lap = BURN_KG_PER_LAP
        self.leader_lap = 0
        # il meglio della sessione, settore per settore: e' quello che sul
        # tabellone si colora di viola
        self.best_sectors = [0.0, 0.0, 0.0]
        self.best_lap = 0.0
        self.best_lap_by = ""
        # quello che si sente alla radio: il pilota che racconta la macchina e
        # il muretto che risponde. Ne resta in memoria l'ultimo pezzo
        self.radio: list = []
        self._radio_cd: dict = {}
        # la batteria che il regolamento concede, e quanto vale spenderla qui
        pu = (getattr(gs, "regulations", None) or {}).get("power_unit", {})
        self.batteria_max = float(pu.get("batteria_mj", C.BATTERIA_MJ))
        self.senza_coperte = gs.regulations.get("tyre_warmers") is False
        # quanto si perde a passare dai box, con il limite in corsia che il
        # regolamento impone adesso: abbassarlo a sessanta all'ora non e' mezzo
        # secondo, sono sette o otto - la corsia si percorre tutta piano
        limite = float(gs.regulations.get("pit_lane_kmh", 80.0))
        self.perdita_box = (track.perdita_box(limite)
                            + float(gs.regulations.get("pit_lane_penalty_s", 0.0)))
        self.superclip_kw = float(pu.get("superclip_kw", 250.0))
        self.rifornimento = bool(gs.regulations.get("refuelling"))
        self.serbatoio = float(pu.get("fuel_race_target_kg", C.FUEL_MASS_KG))
        # una macchina senza motore termico non ha benzina da gestire: il
        # serbatoio, il consumo e tutto quello che ci gira attorno spariscono
        self.senza_benzina = self.serbatoio <= 0.1
        # quante mescole diverse vuole il regolamento in gara. Nella sprint non
        # c'e' obbligo, e in una gara accorciata a meno di meta' nemmeno: li'
        # una sosta peserebbe il triplo
        self.mescole_obbligo = (int(reg.get("sporting", {}).get("mandatory_compounds", 2) or 0)
                                if kind == "gp" and self.distance >= 0.5 else 0)
        # in griglia le gomme sono quelle che escono dalle coperte, e senza
        # coperte sono quelle dell'asfalto: il primo giro non e' un giro
        for e in entrants:
            GO.monta(self, e, e.tyre, e.treno)
            # i dischi in griglia sono quelli scaldati nel giro di
            # ricognizione: dentro la finestra, ma appena
            e.freni_t = FR.FREDDO + 60.0
        CI.prepara(self)
        self._pos_prima: dict = {}
        self._order_cache = list(entrants)
        # l'ordine in pista del passo precedente: serve a tenere la fila
        self._coda = list(entrants)

    # ------------------------------------------------------------ utilita'
    def giri_mancanti(self, e=None) -> int:
        return self.laps - (e.lap if e is not None else self.leader_lap)

    def log(self, text: str, kind: str = "info", **dati) -> None:
        # t e i dati in piu' (chi ha passato chi) servono alla regia per i replay
        self.events.insert(0, {"lap": self.leader_lap + 1, "text": text, "kind": kind,
                               "t": self.time, **dati})
        del self.events[60:]

    def radio_say(self, e, testo: str, chi: str = "pilota") -> None:
        """Una voce alla radio. Solo per chi corre per noi: gli altri hanno la loro."""
        if not e.is_player:
            return
        self.radio.insert(0, {"driver_id": e.driver_id, "code": e.code, "chi": chi,
                              "text": testo, "lap": e.lap + 1, "t": self.time})
        del self.radio[12:]

    def radio_of(self, driver_id: str) -> dict | None:
        """L'ultima cosa detta da quel box."""
        for m in self.radio:
            if m["driver_id"] == driver_id:
                return m
        return None

    def speed_of(self, e) -> float:
        """A quanto sta andando adesso, in km/h.

        La forma del giro la da' il tracciato - dove si tira e dove si frena -
        e il livello lo da' la vettura: chi ha la punta piu' alta la vede piu'
        alta anche qui, e chi sta girando con dieci secondi di ritardo la vede
        scendere tutta insieme.
        """
        if e.status == "pitting":
            return 80.0
        if e.status == "retired":
            return 0.0
        tr = self.track
        if not tr.speed_map:
            return 0.0
        v = tr.speed_at(e.lap_fraction(self.track_len), e.last_lap or e.base_lap)
        scala = e.vmax / tr.speed_peak if tr.speed_peak else 1.0
        return v * scala

    def safety_car_dist(self):
        """Dove sta la safety car, in metri come le macchine; None se non c'e'
        (o se e' la virtuale, che in pista non si vede)."""
        if self.safety_car <= 0 or self.vsc or not self._coda:
            return None
        return self._coda[0].dist + MV.SC_DAVANTI_M

    def zone_of(self, e) -> str:
        """Che cosa sta facendo in questo momento: tirare, frenare, girare."""
        if e.status == "pitting":
            return "box"
        return self.track.zone_at(e.lap_fraction(self.track_len))

    def order(self) -> list:
        """L'ordine sul tabellone.

        Finche' si corre conta chi e' piu' avanti. Dopo la bandiera no: i metri
        di chi si e' gia' fermato sono solo quanto ha sforato oltre la linea
        dentro al passo di calcolo, e ordinando con quelli il vincitore finiva
        a meta' tabellone. Li' contano i giri fatti e il tempo.
        """
        live = [e for e in self.entrants if e.status != "retired"]
        if self.bandiera_t is None:
            live.sort(key=lambda e: -e.dist)
        else:
            live.sort(key=self._chiave_arrivo)
        done = [e for e in self.entrants if e.status == "retired"]
        done.sort(key=lambda e: -e.dist)
        return live + done

    def _chiave_arrivo(self, e) -> tuple:
        """Dopo la bandiera: prima i giri, poi il tempo. Chi sta ancora girando
        chiudera' il giro che ha in corso, e con quello va confrontato."""
        if e.status == "finished":
            return (-e.lap, 0, e.finished_time)
        return (-min(self.laps, e.lap + 1), 1, -e.dist)

    # -------------------------------------------------------- tempo sul giro
    def lap_time_of(self, e: Entrant) -> float:
        tr = self.track
        t = e.base_lap
        t += (85.0 - e.skill) * DRIVER_S_PER_POINT * tr.pilota_rel
        t += e.fuel * FUEL_S_PER_KG * tr.benzina_rel
        comp = C.COMPOUNDS[e.tyre]
        if e.tyre in tyres.MESCOLE:
            t += (MEDIA_S + tyres.distacco_gara(tr, e.tyre)) * tr.grip_rel
        else:
            t += (1.0 - comp["grip"]) * MESCOLA_S * tr.grip_rel
        t += (1.0 - e.compound_state()) * GOMMA_S * tr.grip_rel
        t += GO.calore(self, e)
        t += e.damage * 0.06
        t *= self.evo * self.asfalto_giro
        t -= (max(0.90, min(1.10, e.push_mode)) - 1.0) * PUSH_S_PER_LAP
        # quello che la gestione dell'energia ha deciso per questo giro: chi
        # scarica la batteria va piu' forte, chi la ricarica piu' piano, chi
        # l'ha finita paga il clipping in fondo a ogni rettilineo
        t += e.energy_delta
        t += e.mappa_delta
        # e a che temperatura e' la gomma. Il giro dopo la sosta, quello dietro
        # alla safety car e il decimo giro passato nell'aria di un altro non
        # sono giri come gli altri, e adesso il perche' e' un numero solo
        t += GO.secondi(self, e)
        t += FR.secondi(self, e)
        if e.fuel <= 0.01 and not self.senza_benzina:
            t += DRY_TANK_PENALTY
        clean = t
        # l'aria di chi sta davanti non e' piu' una media sul giro: la conta
        # `_aria`, punto per punto - scia sul dritto, carico perso in curva
        acqua = self.bagnato
        if self.weather.wet > 0.05 or acqua > 0.05:
            # la gomma giusta e' quella per l'acqua che c'e' sulla linea, non
            # per quella che sta cadendo: e' esattamente la scommessa che si fa
            # quando si monta la slick su una pista che si sta asciugando
            mismatch = 0.0
            if acqua > 0.45 and e.tyre != "wet":
                # con due intermedie quella per l'acqua vera arriva piu' in la'
                mismatch = (12.0 if e.tyre in ("soft", "medium", "hard")
                            else 1.2 if self.due_inter else 2.5)
            elif 0.15 < acqua <= 0.45 and e.tyre not in ("inter", "wet"):
                mismatch = 7.0
            elif acqua <= 0.15 and e.tyre in ("inter", "wet"):
                mismatch = 2.8 if self.due_inter and e.tyre == "inter" else 4.0
            t += mismatch
            t += (85.0 - e.wet_skill) * 0.06 * acqua * 4.0
            # e con l'acqua alta non e' piu' una questione di aderenza: e'
            # l'acquaplano, e a quel punto si va piano e basta, per tutti
            if acqua > SOGLIA_ACQUAPLANO:
                troppa = (acqua - SOGLIA_ACQUAPLANO) / (1.0 - SOGLIA_ACQUAPLANO)
                t += ACQUAPLANO_S * troppa ** 1.7 * (0.75 + 0.5 * (
                    100.0 - e.wet_skill) / 40.0)
        if self.safety_car > 0:
            t *= 1.42 if not self.vsc else 1.30
        # quanto il giro di adesso viene meglio o peggio del solito. Si tira una
        # volta a giro e non a ogni passo di calcolo: sommandone centinaia si
        # annullavano, e fra un pilota regolare e uno che non lo e' restavano
        # pochi millesimi - meno ancora guardando la gara a velocita' normale
        if e.scarto_giro is None:
            e.scarto_giro = self.rng.gauss(
                0.0, 0.09 + (100.0 - e.consistency) * 0.006 + self.wind_noise)
        e.clean_lap = clean
        return max(20.0, t + e.scarto_giro)

    # ----------------------------------------------------------------- passo
    def update(self, dt: float) -> None:
        if self.finished:
            return
        if all(x.status in ("finished", "retired") for x in self.entrants):
            self._chiudi()
            return
        self.time += dt
        # la pista continua a gommarsi mentre si corre
        self.evo = max(0.9995, self.evo - dt * 0.0000030)
        self._meteo(dt)
        CI.aggiorna(self, dt)
        self._asciuga(dt)
        if self.sospesa_t > 0:
            # bandiera rossa: tutti fermi, il cronometro della gara anche
            self.sospesa_t = max(0.0, self.sospesa_t - dt)
            if self.sospesa_t == 0.0:
                BG.riparti(self)
            return
        if self.weather.wet > BG.ACQUA_ROSSA and BG.puo(self):
            BG.chiedi(self, "troppa acqua, non si vede niente")
        for e in self.entrants:
            if e.ordine_cd > 0:
                e.ordine_cd = max(0.0, e.ordine_cd - dt)
        if self.safety_car > 0:
            self.safety_car = max(0.0, self.safety_car - dt)
            if self.safety_car == 0.0:
                self.log("Virtual finita: si riparte!" if self.vsc
                         else "Safety car rientrata: si riparte!", "verde")
                self.vsc = False
                self.verde_t = DG.VERDE_S

        self._direzione(dt)
        self._aria()
        # sotto safety car il gruppo si mette in fila dietro a lei
        rincorsa = MV.rincorsa_sc(self._coda) if self.safety_car > 0 and not self.vsc else {}
        for e in self.entrants:
            if e.status in ("retired", "finished"):
                continue
            e.manovra_t = max(0.0, e.manovra_t - dt)
            if e.status == "pitting":
                e.pit_timer -= dt
                e.total_time += dt
                # lungo la corsia box, fermo al garage, e di nuovo fuori
                MV.in_box(e)
                if e.pit_timer <= 0:
                    e.status = "running"
                continue

            lt = self.lap_time_of(e)
            e.last_lap = lt
            v = self.track_len / lt * (1.0 + e.aria)
            # al via si parte da fermi, ognuno col suo scatto
            v *= (MV.lancio(e, self.time - self.via_t, self.rng)
                  * rincorsa.get(e.driver_id, 1.0) * BG.perdi(e, dt)
                  * self.passo_bandiere(e, dt))
            e.dist += v * dt
            # e le manovre: chi si affianca, chi rientra, chi perde l'uscita
            for testo, tipo, dati in MV.avanza(e, dt):
                self.log(testo, tipo, **dati)
            e.total_time += dt
            e.overtake_cd = max(0.0, e.overtake_cd - dt)
            e.riscossa = max(0.0, e.riscossa - dt)
            e.override_t = max(0.0, e.override_t - dt)

            GO.aggiorna(self, e, dt / lt)
            FR.aggiorna(self, e, dt / lt)
            GO.consuma(self, e, self._wear_rate(e) * dt / lt, dt / lt)
            burn = (self.burn_per_lap * e.consumo
                    * (e.push_mode ** BZ.esponente(e, PUSH_FUEL_EXP))
                    * EN.BENZINA_MAPPA.get(e.mappa, 1.0))
            if e.lift_coast:
                burn *= EN.LIFT_BENZINA     # alzare il piede si sente anche qui
            e.fuel = max(0.0, e.fuel - burn * dt / lt)

            self._track_limits(e, dt)
            self._intertempi(e, lt)

            new_lap = int(e.dist // self.track_len)
            if new_lap > e.lap:
                e.lap = new_lap
                self._on_lap_complete(e, lt)
        if self.rossa_chiesta and self.leader_lap > self.rossa_giro:
            BG.esponi(self)
            self._update_positions()
            return
        if self.safety_car <= 0 and not self.bandiera_t:
            BG.blu(self)

        self._queue(dt)
        self._resolve_battles(dt)
        self._resolve_reviews(dt)
        self._update_positions()
        self._maybe_incident(dt)
        self._coda = [e for e in self.entrants if e.status == "running"]
        self._coda.sort(key=lambda e: -e.dist)

    # ------------------------------------------------------------ intertempi
    def _intertempi(self, e, lt: float) -> None:
        """I parziali, quando si passa sotto al traguardo di settore.

        La pista e' divisa in tre, come sul tabellone vero: ogni volta che una
        macchina taglia una di quelle linee il tempo si ferma e va a schermo.
        E' con questi che si vede dove si guadagna prima ancora che il giro sia
        finito.
        """
        if e.dist < 0 or e.sector_done >= 2 or e.lap < 1:
            return
        soglie = e.sector_shares
        f = e.lap_fraction(self.track_len)
        while e.sector_done < 2 and f >= soglie[e.sector_done]:
            i = e.sector_done
            # il traguardo di settore e' stato tagliato dentro al passo di
            # calcolo, non alla fine: quel pezzo di secondo va tolto, se no i
            # parziali vengono fuori tutti arrotondati al passo
            oltre = (f - soglie[i]) * lt
            parziale = (e.total_time - e.lap_t0) - oltre - sum(e.live_sectors[:i])
            e.live_sectors[i] = max(0.1, parziale)
            e.sector_done += 1
            self._segna_settore(e, i)

    def _segna_settore(self, e, i: int) -> None:
        """Aggiorna il migliore di quel settore, personale e di tutta la pista."""
        t = e.live_sectors[i]
        if t <= 0.1:
            return
        if e.best_sectors[i] <= 0 or t < e.best_sectors[i]:
            e.best_sectors[i] = t
        if self.best_sectors[i] <= 0 or t < self.best_sectors[i]:
            self.best_sectors[i] = t

    def sector_view(self, e) -> list:
        """I tre parziali da mostrare: quelli di questo giro appena scattano.

        Finche' il giro e' in corso si vedono i settori gia' passati; quelli
        che mancano restano quelli del giro prima, cosi' la riga non si svuota
        a ogni passaggio sul traguardo.
        """
        return [(e.live_sectors[i], True) if e.live_sectors[i] > 0
                else (e.sectors[i], False) for i in range(3)]

    def sector_colour(self, e, i: int, valore: float | None = None):
        """Viola il migliore di tutti, verde il migliore suo, giallo il resto."""
        t = e.sectors[i] if valore is None else valore
        if t <= 0:
            return None
        if self.best_sectors[i] > 0 and t <= self.best_sectors[i] + 1e-6:
            return "viola"
        if e.best_sectors[i] > 0 and t <= e.best_sectors[i] + 1e-6:
            return "verde"
        return "giallo"

    def _meteo(self, dt: float) -> None:
        """Il tempo cambia mentre si corre: l'acqua arriva, e poi se ne va.

        Non e' un interruttore: la pista si bagna e si asciuga in qualche giro,
        e in quei giri sta la gara - chi si ferma subito, chi resiste, chi
        sbaglia il momento.
        """
        for giro, forza in list(self.meteo_prog):
            if self.leader_lap >= giro:
                self.meteo_target = forza
                self.meteo_prog.remove((giro, forza))
                if forza > 0.05:
                    self.log("Arriva la pioggia: cominciano a cadere gocce", "warn")
                else:
                    self.log("Ha smesso di piovere: la pista si asciuga", "warn")
        w = self.weather
        if abs(w.wet - self.meteo_target) < 0.005:
            return
        passo = dt * 0.0016 * (1.0 if self.meteo_target > w.wet else 0.7)
        prima = w.wet
        # niente arrotondamenti qui: guardando la gara a velocita' bassa il passo
        # di calcolo e' di centesimi, l'acqua che cade in quel tempo sta sotto al
        # millesimo, e arrotondando la pioggia annunciata non arrivava mai
        w.wet = (min(self.meteo_target, w.wet + passo) if self.meteo_target > w.wet
                 else max(self.meteo_target, w.wet - passo))
        w.label = ("pioggia intensa" if w.wet > 0.55 else
                   "pioggia leggera" if w.wet > 0.05 else "pista in asciugatura"
                   if prima > 0.05 else w.label)
        # sotto l'acqua la gomma stesa se ne va, e con lei l'aderenza
        if w.wet > 0.2:
            self.evo = min(1.02, self.evo + dt * 0.0000050)

    def _asciuga(self, dt: float) -> None:
        """La linea si asciuga, o si ribagna. E' un conto a parte dalla pioggia.

        Mentre piove la traiettoria resta bagnata come tutto il resto. Appena
        smette comincia ad asciugarsi, e non ci mette lo stesso tempo dovunque:
        la asciugano le macchine che ci passano sopra e l'asfalto caldo, per
        cui a Sepang in venti minuti la pista e' un'altra e a Spa in autunno
        no. Quello che si asciuga e' solo la linea: appena si esce di li' e'
        ancora tutto bagnato, ed e' il motivo per cui in quei giri non si
        sorpassa quasi mai.
        """
        w = self.weather
        vive = sum(1 for e in self.entrants if e.status == "running")
        if w.wet > self.linea_asciutta * 0.5 + 0.02 and self.meteo_target >= w.wet - 0.01:
            # piove ancora: quello che si era asciugato torna bagnato, e in
            # fretta - bastano due giri di acqua vera
            self.linea_asciutta = max(0.0, self.linea_asciutta - dt * 0.0022 * (0.4 + w.wet))
            return
        if w.wet <= 0.005 and self.linea_asciutta >= 0.999:
            return
        caldo = 0.45 + 0.022 * max(0.0, self.cond.track_temp - 12.0)
        traffico = 0.35 + 0.05 * min(20, vive)
        self.linea_asciutta = min(1.0, self.linea_asciutta
                                  + dt * 0.00042 * caldo * traffico)

    @property
    def bagnato(self) -> float:
        """Quanta acqua c'e' sulla linea: e' questo che decide l'aderenza."""
        return max(0.0, self.weather.wet * (1.0 - 0.85 * self.linea_asciutta))

    def _queue(self, dt: float = 1.0) -> None:
        """Dietro si resta finche' il sorpasso non lo si fa davvero.

        Le monoposto avanzano in metri, e due macchine con lo stesso passo si
        scambierebbero di posto in continuazione solo per il rumore dei tempi
        sul giro. In pista non funziona cosi': ci si mette a ridosso e li' si
        resta, a perdere tempo nell'aria sporca, finche' non si trova il modo
        di passare. Chi sta davanti fa da tappo, e il tempo che il secondo
        perde in coda e' tempo vero.
        """
        if self.time - self.via_t < MV.PARTENZA_S:
            # lo scatto al via: fino alla prima curva si sta affiancati
            return
        coda = [e for e in self._coda if e.status == "running"]
        for i in range(1, len(coda)):
            davanti, dietro = coda[i - 1], coda[i]
            if MV.in_duello(davanti, dietro):
                # si stanno battendo: sono affiancati, nessuno fa da tappo
                continue
            MV.accoda(dietro, davanti, DISTANZA_MINIMA_M, dt)

    def _aria(self) -> None:
        """Scia e aria sporca di ognuno, in questo istante.

        Conta chi sta fisicamente davanti in pista, non in classifica: anche un
        doppiato da' la scia, e anche un doppiato sporca l'aria.
        """
        vive = [e for e in self.entrants if e.status == "running"]
        if self.safety_car > 0 or len(vive) < 2:
            for e in vive:
                e.aria = 0.0
            return
        giro = self.track_len
        vive.sort(key=lambda e: e.dist % giro)
        tr = self.track
        spruzzi = 1.0 + SPRUZZI * self.weather.wet
        n = len(vive)
        for k, e in enumerate(vive):
            davanti = vive[(k + 1) % n]
            gap_s = ((davanti.dist - e.dist) % giro) / (giro / max(20.0, e.last_lap or e.base_lap))
            zona = tr.zone_at(e.lap_fraction(giro))
            if zona == "rettilinei":
                # sotto l'acqua la scia c'e' ancora, ma dentro agli spruzzi non
                # ci si mette volentieri
                e.aria = SCIA_MAX * max(0.0, 1.0 - gap_s / SCIA_RAGGIO_S) ** 1.5 / spruzzi ** 0.5
            else:
                e.aria = -(ARIA_CURVA.get(zona, 0.0) * tr.scia_rel * spruzzi
                           * max(0.0, 1.0 - gap_s / ARIA_RAGGIO_S) ** 1.2)

    def _interno(self, e) -> float:
        """Da che parte e' l'interno della prossima curva: 1 a destra, -1 a sinistra."""
        tr = self.track
        linea = tr.linea()
        n = len(linea)
        i0 = int(tr.pos_at(e.lap_fraction(self.track_len)) * n)
        passi = max(2, int(300.0 / max(1.0, tr.ds)))
        valore = max((linea[(i0 + k) % n] for k in range(passi)), key=abs)
        return 1.0 if valore >= 0 else -1.0

    def _wear_rate(self, e: Entrant) -> float:
        """La vita che se ne va in un giro, prima di dividerla fra i due assali."""
        base = consumo_giro(self.track, e, self.cond.track_temp, self.tyre_deg)
        push = e.push_mode ** PUSH_WEAR_EXP
        sc = 0.45 if self.safety_car > 0 else 1.0
        wet = 1.0 - 0.35 * self.bagnato
        # la durata di un treno si conta quando lo si monta: se da allora
        # l'asfalto si e' scaldato, quello che resta se ne va piu' in fretta
        base *= e.resa_monta / resa_finestra(self.track, e.tyre, self.cond.track_temp)
        return base * push * sc * wet * GO.usura(e)

    def _on_lap_complete(self, e: Entrant, lt: float) -> None:
        # il giro che il cronometro ha visto davvero: dentro ci sono la coda
        # dietro a chi non si passa, la sosta ai box, la safety car. Il
        # traguardo lo si taglia dentro al passo di calcolo, quindi il pezzo di
        # secondo gia' corso nel giro nuovo si scala da questo
        oltre = (e.dist - e.lap * self.track_len) * lt / self.track_len
        giro = e.total_time - e.lap_t0 - oltre
        e.scarto_giro = None          # e il giro nuovo e' un altro giro
        e.tentativi_giro = 0          # il conto dei tentativi riparte a ogni giro
        if e.sector_done >= 2 and giro > 1.0:
            e.live_sectors[2] = max(0.1, giro - e.live_sectors[0] - e.live_sectors[1])
            self._segna_settore(e, 2)
            e.sectors = list(e.live_sectors)
        e.lap_t0 = e.total_time - oltre
        e.live_sectors = [0.0, 0.0, 0.0]
        e.sector_done = 0
        if giro > 20.0:
            e.giro_scorso = giro
        record = 20.0 < giro < e.best_lap
        if record:
            e.best_lap = giro
            if self.best_lap <= 0 or giro < self.best_lap:
                # non finisce nella cronaca: col serbatoio che si svuota il
                # primato cade quasi a ogni giro, e riempirebbe la colonna.
                # Sul tabellone dei tempi si vede, e li' basta
                self.best_lap, self.best_lap_by = giro, e.code
        self._energia(e)
        self._parla(e, giro, record)
        if e.position == 1:
            e.laps_led += 1
        self.registro.giro(e, e.total_time - oltre,
                           e.position == 1 and self.safety_car > 0)
        self.leader_lap = max(self.leader_lap, min(e.lap, self.laps))

        # rottura meccanica
        # a rompersi sono i chilometri, non i giri: contando i giri Monaco, che
        # ne ha settantotto corti, fermava quasi il doppio di macchine di Spa
        risk = ((1.0 - e.reliability) * RISCHIO_ROTTURA * (1.0 + e.damage / 70.0)
                * self.track.length_km / KM_GIRO_MEDIO)
        # e quanto il regolamento in vigore mette sotto sforzo la meccanica:
        # una stagione di componenti contati non e' una con i ricambi liberi
        risk *= 1.0 + float(self.gs.regulations.get("reliability_risk", 0.0) or 0.0)
        # e quanto gli si e' chiesto col motore: le power unit dell'anno sono
        # contate, e chi le tiene sempre in spinta le paga
        risk *= EN.rischio_motore(e)
        # e coi freni: un disco cotto per mezza gara non arriva in fondo
        risk *= FR.rischio(e)
        if self.rng.random() < risk:
            e.status = "retired"
            e.dnf_reason = self.rng.choice([
                "problema idraulico", "cedimento power unit", "surriscaldamento",
                "guasto al cambio", "perdita di pressione olio", "rottura sospensione"])
            self.log(f"RITIRO: {e.name} - {e.dnf_reason}", "dnf")
            self.ferma(e, e.dnf_reason)
            # una macchina che si spegne la si parcheggia: la bandiera
            # gialla basta quasi sempre
            self._maybe_safety_car(0.12)
            return

        # errore del pilota
        err = (100.0 - e.consistency) * 0.00013 * (0.6 + 0.8 * e.push_mode)
        if self.gs.regulations.get("traction_control"):
            err *= 0.68        # con l'elettronica che tiene, gli errori calano
        err *= 1.0 + 1.7 * self.bagnato + 0.7 * self.weather.wet
        err *= 1.0 + (1.0 - e.compound_state()) * 1.2
        err *= self.errore_in_pista(e)
        # chi non si fida di quello che ha sotto sbaglia di piu': non e' che
        # guidi peggio, e' che la macchina lo sorprende
        err *= max(0.60, 1.0 + (65.0 - e.confidence) * 0.008)
        if self.rng.random() < err:
            if self.rng.random() < 0.22:
                e.status = "retired"
                e.dnf_reason = "incidente"
                self.log(f"INCIDENTE: {e.name} finisce contro le barriere!", "dnf")
                self.ferma(e, "incidente")
                if BG.puo(self) and self.rng.random() < BG.PROB_INCIDENTE:
                    BG.chiedi(self, "le barriere sono da rifare")
                else:
                    self._maybe_safety_car(0.35)
            else:
                loss = self.rng.uniform(1.5, 6.0)
                # un lungo, un testacoda: si perde il tempo andando piano fuori
                # traiettoria, e chi arriva passa di fianco
                MV.fuori(e, loss, self.track_len / lt, self.rng.choice((-1.0, 1.0)))
                e.damage = min(100.0, e.damage + self.rng.uniform(2, 14))
                self.log(f"Errore di {e.name}: perde {loss:.1f}s", "warn")
                if loss > 3.5:
                    self.segnala("gialla", e, self.rng.uniform(8.0, 18.0))

        # il traguardo si taglia dentro al passo di calcolo: il pezzo in piu'
        # si toglie dal tempo. E dopo la bandiera il doppiato non fa i giri che
        # gli mancano: chiude quello che ha in corso e si ferma, come in pista
        over = e.dist - e.lap * self.track_len
        taglio = e.total_time - over / max(1.0, self.track_len / max(30.0, lt))
        if e.lap >= self.laps or (self.bandiera_t is not None and taglio >= self.bandiera_t):
            e.status = "finished"
            e.finished_time = taglio
            if self.bandiera_t is None:
                self.bandiera_t = taglio
            self._controlla_mescole(e)
            if e.penalty_pending > 0:
                # non c'e' stata piu' una sosta: i secondi si aggiungono all'arrivo
                e.finished_time += e.penalty_pending
                self.log(f"{e.name}: {e.penalty_pending:.0f}s aggiunti al tempo finale", "pen")
                e.penalty_pending = 0.0
            if not self.classification:
                self.log(f"BANDIERA A SCACCHI: vince {e.name}!", "flag")
            self.classification.append(e)
            return

        self.giro_lento(e, lt)
        self.controlla_danni(e)
        self._fuel_check(e)
        CI.rivedi(self, e)
        self._check_pit(e)

    def _chiudi(self) -> None:
        """L'ultimo e' arrivato: i commissari chiudono quello che resta aperto.

        Le indagini durano un minuto e la gara puo' finire prima. In pista la
        decisione arriva lo stesso, a macchine ferme, e il podio puo' cambiare.
        """
        for e in self.entrants:
            if e.under_review > 0:
                e.under_review = 1e-6
        self._resolve_reviews(1.0)
        self.finished = True
        ordine = self.result_order()
        if self.classification and ordine and ordine[0] is not self.classification[0]:
            self.log(f"Con le penalita' la vittoria passa a {ordine[0].name}", "flag")

    # ---------------------------------------------------------------- energia
    def _energia(self, e: Entrant) -> None:
        """I conti della batteria a fine giro: quanto e' entrato, quanto e' uscito."""
        avanti, dietro = self._chi_davanti(e), self._chi_dietro(e)
        metri_s = max(20.0, self.track_len / max(30.0, e.last_lap))
        ga = (avanti.dist - e.dist) / metri_s if avanti else 99.0
        gd = (e.dist - dietro.dist) / metri_s if dietro else 99.0
        EN.aggiorna_blocco(self, e, avanti, ga)
        EN.scegli_modo(self, e, avanti, dietro, ga, gd)
        e.energy_delta = EN.passo_giro(self, e)
        EN.scegli_mappa(self, e, ga, gd)
        BZ.scegli_passo(self, e, ga, gd)
        # e sopra al passo c'e' quello che la squadra ha chiesto: il muretto
        # del computer lo sceglie da solo, il nostro lo sceglie il giocatore
        MU.ai_ordine(self, e, avanti, dietro, ga, gd)
        MU.applica_passo(self, e)
        EN.logora_motore(self, e)
        e.mappa_delta = EN.passo_mappa(self, e)

    # ------------------------------------------------------------------ radio
    def _parla(self, e: Entrant, giro: float, record: bool = False) -> None:
        """Quello che il pilota racconta e quello che il muretto risponde.

        Non e' colore: ogni frase esce da un numero che sta succedendo davvero
        - la gomma che ha finito il suo, l'aria sporca di chi sta davanti, la
        benzina che non basta, l'acqua che arriva, il posto perso al giro
        prima. Quando alla radio si sente che le gomme sono andate, sul
        tabellone la barra e' gia' scesa.
        """
        if not e.is_player or e.status != "running":
            return
        prima = self._pos_prima.get(e.driver_id, e.position)
        self._pos_prima[e.driver_id] = e.position
        avanti = self._chi_davanti(e)
        dietro = self._chi_dietro(e)
        metri_s = max(20.0, self.track_len / max(30.0, giro))
        gap_a = (avanti.dist - e.dist) / metri_s if avanti else 99.0
        gap_d = (e.dist - dietro.dist) / metri_s if dietro else 99.0
        # prima di raccontare com'e' andata, si guarda se c'e' qualcosa da
        # chiedere: una domanda aperta vale piu' di un commento
        self._scadenze_radio(e)
        self._domanda(e, avanti, dietro, gap_a, gap_d)
        if e.domanda or e.lap < self._radio_cd.get(e.driver_id, -9):
            return
        vita = e.vita_gomma()
        resta = self.laps - e.lap
        voci = []
        if e.damage > 25:
            voci.append((9, "pilota", "Ho preso un colpo, la macchina non e' piu' dritta."))
        if self.bagnato > 0.05 and e.tyre in ("soft", "medium", "hard"):
            voci.append((10, "pilota", "Qui piove, con queste gomme non tengo la macchina."))
        elif self.bagnato < 0.06 and e.tyre in ("inter", "wet"):
            voci.append((8, "pilota", "La linea si sta asciugando, sto cuocendo le gomme."))
        # la benzina, che adesso e' un conto che si muove giro per giro
        if not self.senza_benzina and resta > 0:
            marg = BZ.margine_giri(self, e)
            if marg < -0.6:
                voci.append((9, "muretto", f"Siamo {abs(marg):.1f} giri sotto: alza il piede "
                                           f"in fondo ai dritti o non arriviamo."))
            elif marg < -0.1:
                voci.append((7, "muretto", "Un filo corti di benzina: due staccate "
                                           "anticipate a giro e rientriamo."))
            elif e.push_mode < 0.995:
                voci.append((5, "pilota", "Sto alzando il piede, ma cosi' non tengo "
                                          "il passo di quelli davanti."))
            elif marg > 1.6 and resta <= 12:
                voci.append((6, "muretto", f"Hai {marg:.1f} giri di benzina d'avanzo: "
                                           f"non serve portarla al traguardo, spendila."))
        if vita < 0.05:
            voci.append((8, "pilota", "Le gomme sono finite, sto scivolando dappertutto."))
        elif vita < 0.20:
            voci.append((5, "pilota", "L'anteriore non morde piu', vado largo."
                         if GO.limite(e) == "davanti" else
                         "Comincio a perdere il posteriore in trazione."))
        elif GO.calore(self, e) > 0.55:
            voci.append((5, "muretto", "Le gomme sono calde dentro, non consumate: "
                                       "tre giri piu' calmi e tornano."))
        # e la gomma: adesso e' un numero che si muove, e alla radio si sente
        caldo = GO.fuori(e)
        if caldo < -1.0:
            voci.append((8, "pilota", f"Gomme fredde, non ho niente: "
                                      f"{e.gomma_t:.0f} gradi, non si accendono."))
        elif caldo > 1.4:
            voci.append((8, "pilota", f"Le sto cuocendo, {e.gomma_t:.0f} gradi: "
                                      f"scivolo dappertutto e le sto finendo."))
        elif caldo > 1.0:
            voci.append((6, "muretto", "Sei sopra la finestra di temperatura: "
                                       "molla un decimo in staccata e rientrano."))
        elif e.giri_gomma < 1.5 and e.stops:
            voci.append((6, "muretto", "Gomme nuove: due curve per metterle in temperatura."))
        if FR.fuori(e) > 0.6:
            voci.append((9, "pilota", f"Freni a {e.freni_t:.0f} gradi, il pedale "
                                      f"si sta allungando."))
        elif FR.fuori(e) < -0.4:
            voci.append((6, "pilota", "Freni freddi, alla staccata non mordono."))
        if e.position < prima:
            voci.append((7, "muretto", f"Bene cosi', sei {e.position}."))
        elif e.position > prima:
            voci.append((6, "muretto", f"Ti hanno passato, adesso sei {e.position}."))
        if e.dirty_air > 0.55 and gap_a < 2.0:
            voci.append((6, "pilota", "Nella sua aria non giro, perdo l'anteriore in ingresso."))
        elif 0.1 < gap_a < 1.0 and avanti:
            voci.append((6, "muretto", f"Sei a {gap_a:.1f} da {avanti.code}: e' il momento."))
        if 0.1 < gap_d < 1.2 and dietro:
            voci.append((5, "muretto", f"{dietro.code} e' a {gap_d:.1f}, ti sta arrivando."))
        if self.safety_car > 0:
            voci.append((7, "muretto", "Safety car in pista: tieni in temperatura le gomme."))
        # l'energia: e' meta' della macchina, e si sente
        if e.scarica:
            voci.append((9, "pilota", "Non ho piu' niente, il dritto lo sto facendo a motore."))
        elif e.superclip:
            voci.append((6, "muretto", "Ricarica a gas spalancato: sul dritto sei corto, "
                                       "ma in curva no."))
        elif e.clipping:
            voci.append((8, "pilota", "Batteria a secco, in fondo al dritto non spingo piu'."))
        elif e.piano_energia > 0:
            chi = f" su {avanti.code}" if avanti else ""
            voci.append((7, "muretto", f"Lascialo andare e carica: fra due giri{chi} "
                                       f"ci arriviamo con la batteria piena."))
        elif e.piano_energia < 0:
            voci.append((7, "muretto", f"Adesso spendila tutta: {e.carica:.1f} megajoule, "
                                       f"piu' di quelli che ha lui."))
        elif e.energy_mode == "ricarica":
            voci.append((4, "muretto", f"Due giri di ricarica: siamo a {e.carica:.1f} "
                                       f"megajoule, poi te la ridiamo tutta."))
        elif e.energy_mode == "attacco" and e.carica > 0.5:
            voci.append((5, "muretto", f"Scarica pure: {e.carica:.1f} megajoule "
                                       f"da spendere adesso."))
        if e.override_usi and e.override_t > 0:
            voci.append((6, "muretto", "Override attivo: e' adesso o mai piu'."))
        # e la mappatura: quando cambia, il pilota lo sente
        if e.mappa == "conservativa" and e.lap > 2:
            # e il perche' non e' sempre lo stesso: a volte e' la benzina che
            # non basta, a volte e' che davanti e dietro non c'e' nessuno e
            # tirare il motore adesso non serve a niente
            if not self.senza_benzina and BZ.margine_giri(self, e) < 0.6:
                voci.append((5, "muretto", "Mappa conservativa: tienilo lungo, dobbiamo "
                                           "arrivare in fondo."))
            else:
                voci.append((4, "muretto", "Mappa conservativa: qui non c'e' nessuno "
                                           "da prendere, il motore lo teniamo buono."))
        elif e.mappa == "spinta" and e.lap > 2:
            voci.append((5, "muretto", "Mappa in spinta, hai tutto quello che c'e'."))
        if e.motore_usura > 0.60:
            voci.append((7, "muretto", "Il motore sta lavorando parecchio, "
                                       "occhio alle temperature."))
        if 0 < resta <= 3:
            voci.append((6, "muretto", f"{resta} giri alla fine, porta a casa la macchina."))
        if record and self.best_lap_by == e.code and e.lap > 2:
            voci.append((4, "muretto", f"Giro veloce della gara: {_mmss(giro)}."))
        if not voci:
            return
        voci.sort(key=lambda x: -x[0])
        peso, chi, testo = voci[0]
        self.radio_say(e, testo, chi)
        # piu' e' importante quello che c'e' da dire, prima si torna a parlare
        self._radio_cd[e.driver_id] = e.lap + max(2, 12 - peso)

    # ------------------------------------------------------- la radio a due voci
    # Ogni quanto il pilota puo' tornare a chiedere qualcosa, e quanti giri si
    # ha per rispondere. Passati quelli decide il muretto come ha sempre fatto:
    # la domanda e' un'occasione, non un obbligo, e chi guarda la gara e basta
    # non deve trovarsi la corsa in mano senza averlo chiesto.
    DOMANDA_ATTESA = 6
    DOMANDA_SCADENZA = 3

    def _domanda(self, e: Entrant, avanti, dietro, gap_a: float, gap_d: float) -> None:
        """Quando il pilota alza la radio e chiede cosa fare.

        Non e' colore nemmeno questa: ogni domanda nasce da un numero che sta
        succedendo davvero, e ognuna ha due risposte che portano la gara da
        due parti diverse. Nessuna delle due e' quella giusta.
        """
        if not e.is_player or e.status != "running" or e.domanda:
            return
        # con la gara in mano al Team Principal non si chiede niente: decide
        # lui, ed e' esattamente per questo che gli si e' lasciata
        if e.delegato:
            return
        if e.lap < e.domanda_cd + self.DOMANDA_ATTESA:
            return
        resta = self.laps - e.lap
        if resta <= 2:
            return
        vita = e.vita_gomma()
        prossima = e.plan[0][0] if e.plan else self.laps
        d = None
        # la macchina rotta: e' la domanda che si fa una volta e cambia la gara
        if e.damage > 30:
            d = ("danni", "Ho preso un colpo forte, la macchina non e' piu' dritta.",
                 [("Porta a casa", "casa"), ("Vai avanti cosi'", "niente")])
        # l'acqua che si vede arrivare: entrare un giro prima o un giro dopo
        elif (e.tyre in ("soft", "medium", "hard") and self.bagnato < 0.10
              and self._acqua_vicina(e)):
            d = ("acqua", "Il cielo davanti e' nero, sta arrivando. Che gomma monto?",
                 [("Intermedie subito", "inter"), ("Un altro giro", "niente")])
        # la gomma finita con la sosta ancora lontana
        elif vita < 0.12 and prossima - e.lap > 2 and resta > 4:
            d = ("box", "Le gomme sono andate, sto scivolando dappertutto. Entro?",
                 [("Box adesso", "box"), ("Resisti li'", "gestisci")])
        # la benzina che non basta
        elif not self.senza_benzina and BZ.margine_giri(self, e) < -0.6:
            marg = abs(BZ.margine_giri(self, e))
            d = ("benzina", f"Siamo {marg:.1f} giri sotto di benzina. Cosa faccio?",
                 [("Gestisci", "gestisci"), ("Spingi lo stesso", "libero")])
        # e il compagno davanti, che e' la domanda piu' famosa di tutte
        elif (avanti is not None and avanti.team_id == e.team_id and gap_a < 1.6
              and avanti.clean_lap - e.clean_lap > 0.30 and not avanti.scambio_a
              and not e.tieni_posizioni and resta > 5):
            d = ("scambio", f"Sono piu' veloce di {avanti.code} e sono bloccato qui dietro.",
                 [("Fallo passare", "scambio"), ("Tenete le posizioni", "tieni")])
        if d is None:
            return
        chiave, testo, opzioni = d
        e.domanda = {"chiave": chiave, "testo": testo, "opzioni": opzioni,
                     "scadenza": e.lap + self.DOMANDA_SCADENZA}
        self.radio_say(e, testo, "pilota")
        self._radio_cd[e.driver_id] = e.lap + 2

    def _acqua_vicina(self, e: Entrant) -> bool:
        """Se i radar danno acqua vera entro un paio di giri."""
        for quota, forza in (self.weather.rain_forecast or []):
            if forza < METEO_SOGLIA:
                continue
            giro = quota * self.laps
            if 0 <= giro - e.lap <= METEO_FINESTRA:
                return True
        return False

    # Per quanti giri resta in piedi un "lascialo passare" che non si e' potuto
    # eseguire. Se nel frattempo i due si sono persi di vista l'ordine non ha
    # piu' senso, e tenerlo li' vorrebbe dire uno scambio a sorpresa venti giri
    # dopo, quando la gara e' un'altra.
    SCAMBIO_SCADENZA = 8

    def _scadenze_radio(self, e: Entrant) -> None:
        """Le cose che il muretto ha lasciato in sospeso, e che scadono."""
        if e.domanda and e.lap > e.domanda["scadenza"]:
            e.domanda = None
            e.domanda_cd = e.lap
            self.radio_say(e, "Nessuna risposta dal muro: faccio come mi sembra.",
                           "pilota")
        if not e.scambio_a:
            return
        if e.scambio_rifiuto:
            # il no si e' sentito, e dopo qualche giro si puo' tornare a
            # chiedere: le cose in gara cambiano, e a volte cambia anche lui
            if e.lap >= e.scambio_giro:
                MU.chiudi_scambio(e)
            return
        if e.lap > e.scambio_giro + self.SCAMBIO_SCADENZA:
            MU.chiudi_scambio(e)
            self.radio_say(e, "Non me lo trovo piu' dietro, lascio stare.", "pilota")

    def rispondi(self, driver_id: str, scelta: str) -> str:
        """La risposta del muretto alla radio. Torna quello che si sente dire."""
        e = next((x for x in self.entrants if x.driver_id == driver_id), None)
        if e is None or not e.domanda:
            return ""
        e.domanda = None
        e.domanda_cd = e.lap
        if scelta in MU.ORDINI:
            e.ordine = scelta
            e.ordine_da = e.lap
            detto = MU.ORDINI[scelta]["radio"]
        elif scelta == "box":
            e.box_richiesto = self._pick_compound(e)
            detto = "Box questo giro, box."
        elif scelta == "inter":
            e.box_richiesto = "inter"
            detto = "Box: montiamo le intermedie."
        elif scelta == "tieni":
            for x in self.entrants:
                if x.team_id == e.team_id:
                    x.tieni_posizioni = True
            detto = "Tenete le posizioni tutti e due."
        elif scelta == "scambio":
            avanti = self._chi_davanti(e)
            if avanti is None or avanti.team_id != e.team_id:
                return ""
            risposta = MU.chiedi_scambio(self, avanti, e)
            self.radio_say(avanti, "Lascia passare il compagno.", "muretto")
            if risposta:
                self.radio_say(avanti, risposta, "pilota")
            return risposta
        else:
            detto = "Ricevuto, resta cosi'."
        self.radio_say(e, detto, "muretto")
        return detto

    def _chi_dietro(self, e: Entrant):
        dietro = [x for x in self.entrants if x.status == "running" and x.dist < e.dist]
        return max(dietro, key=lambda x: x.dist) if dietro else None

    def _chi_davanti(self, e: Entrant):
        avanti = [x for x in self.entrants if x.status == "running" and x.dist > e.dist]
        return min(avanti, key=lambda x: x.dist - e.dist) if avanti else None

    def _fuel_check(self, e: Entrant) -> None:
        """Avvisa quando la benzina non basta piu' per arrivare in fondo.

        Non impone niente: attaccare puo' voler dire restare a secco, ma il
        muretto lo dice prima, non dopo.
        """
        if self.senza_benzina:
            return
        left = self.laps - e.lap
        if self.rifornimento and e.plan:
            # col rifornimento non si deve arrivare in fondo alla gara: si
            # deve arrivare alla prossima sosta, ed e' un altro mestiere
            left = max(1, e.plan[0][0] - e.lap + 1)
        if left <= 0 or e.fuel_warned or e.fuel >= left * self.burn_per_lap * e.consumo:
            return
        e.fuel_warned = True
        if e.is_player:
            self.log(f"Benzina critica per {e.name}: cosi' non arriva in fondo", "warn")

    # ------------------------------------------------------------- strategia
    def _guadagno_fresco(self, e: Entrant) -> float:
        """Quanti secondi al giro renderebbe montare adesso una gomma nuova."""
        return ((1.0 - e.compound_state()) * GOMMA_S * self.track.grip_rel
                + GO.calore(self, e))

    def _gap_secondi(self, a: Entrant, b: Entrant) -> float:
        """Distacco fra due vetture in secondi, con il passo di chi insegue."""
        metri_s = max(20.0, self.track_len / max(30.0, b.last_lap or b.base_lap))
        return (a.dist - b.dist) / metri_s

    def _vede_la_mossa(self, e: Entrant) -> bool:
        """Se il muretto se ne accorge. Un muretto distratto la sosta la fa quando c'era scritto."""
        return self.rng.random() < 0.30 + 0.0062 * e.strategy_skill

    def _sosta_previsione(self, e: Entrant) -> str | None:
        """Le intermedie prima che piova, per chi la previsione la sa leggere.

        La finestra e' di un paio di giri e non di piu': con le intermedie
        sull'asciutto si cuociono in mezzo giro, quindi anticipare troppo e'
        peggio che arrivare tardi. Il muretto bravo lo azzecca, quello che
        legge male il radar guarda gli altri passargli davanti.
        """
        if self.safety_car > 0 or e.tyre in ("inter", "wet"):
            return None
        if e.lap > self.laps - 4:
            return None
        for giro, forza in self.meteo_prog:
            if forza < METEO_SOGLIA or giro - e.lap > METEO_FINESTRA:
                continue
            # la decisione si prende una volta sola: chi ha detto di no non ci
            # ripensa il giro dopo, e chi ci ha creduto ci ha creduto. Senza
            # questo il dado si ritirava a ogni giro della finestra e finivano
            # per anticipare tutti - diciassette macchine su venti, e quando lo
            # fanno tutti non e' piu' un vantaggio per nessuno
            if e.meteo_deciso == giro:
                return None
            e.meteo_deciso = giro
            if self.rng.random() > 0.04 + 0.0035 * e.strategy_skill:
                return None
            e.plan.clear()
            self.log(f"{e.name} anticipa l'acqua: intermedie prima che arrivi", "pit")
            return "wet" if forza > 0.55 else "inter"
        return None

    def _sosta_safety_car(self, e: Entrant) -> str | None:
        """La sosta che regala la neutralizzazione, se si e' nella finestra giusta.

        Non e' una scelta strategica, e' un'occasione: con il gruppo compattato
        la sosta costa un terzo di meno, e chi doveva fermarsi entro qualche
        giro entra adesso perche' quei secondi non tornano. Chi si e' appena
        fermato guarda e basta, e chi ha la gomma nuova non butta via un treno
        per niente.

        Una volta sola per neutralizzazione: la seconda sosta sotto la stessa
        safety car non e' opportunismo, e' un errore.
        """
        if self.safety_car <= 0 or e.sc_sfruttata == self.sc_conta:
            return None
        if e.lap < 3 or e.lap > self.laps - 3:
            return None
        # Chi una sosta la deve ancora fare, la fa adesso: e' quello che si
        # vede in pista, con dieci macchine che entrano tutte insieme e la
        # corsia box che sembra un ingorgo. La finestra stretta di prima -
        # sosta entro dodici giri - lasciava fuori quasi tutti, e la quota di
        # soste sotto neutralizzazione restava al sette per cento invece che a
        # un quarto abbondante.
        vicina = bool(e.plan)
        andata = e.vita_gomma() < GOMMA_SC
        if not (vicina or andata):
            return None
        if not vicina:
            # una sosta che non era in programma si paga in posizione, e dove
            # non si passa quella posizione non torna piu' indietro. E' il
            # motivo per cui a Monaco, con la safety car, chi la sua sosta
            # l'ha gia' fatta resta fuori anche con le gomme finite
            passa = self.track.traits.get("overtaking", 0.5)
            if self.rng.random() > 0.15 + 0.85 * passa:
                return None
        comp = e.plan[0][1] if e.plan else self._pick_compound(e)
        if e.stock and comp in tyres.MESCOLE and tyres.in_casa(e).get(comp, 0) <= 0:
            comp = self._pick_compound(e)
        if comp == e.tyre and not andata:
            return None
        # Sotto safety car vera non serve un genio per capirlo: si entra e
        # basta, e chi non lo fa e' perche' ha appena cambiato gomme. Sotto
        # virtual il regalo e' minore e la scelta torna a essere una scelta,
        # quindi li' conta ancora chi sta al muretto.
        soglia = (0.72 + 0.0030 * e.strategy_skill) if not self.vsc else \
                 (0.20 + 0.0055 * e.strategy_skill)
        if self.rng.random() > soglia:
            return None
        e.sc_sfruttata = self.sc_conta
        if e.plan and vicina:
            e.plan.pop(0)
        self.log(f"{e.name} ne approfitta: sosta con la safety car in pista", "pit")
        return comp

    def _sosta_reattiva(self, e: Entrant) -> str | None:
        """L'undercut: fermarsi un giro prima per uscire davanti a chi non si passa.

        Due casi, e sono le due facce della stessa mossa. O si e' incollati a
        uno che non si riesce a passare in pista, e allora la gomma nuova lo
        scavalca ai box; o e' stato lui a fermarsi per scavalcare noi, e allora
        ci si ferma subito dietro per coprirlo. In tutti e due i casi la sosta
        c'era gia' in programma: la si sposta, non la si inventa.
        """
        if self.safety_car > 0 or not e.plan or e.lap < 6 or e.lap > self.laps - 6:
            return None
        lap_prog, comp = e.plan[0]
        anticipo = lap_prog - e.lap
        if anticipo <= 0 or anticipo > ANTICIPO_MAX:
            return None
        if e.stock and tyres.in_casa(e).get(comp, 0) <= 0:
            return None
        guadagno = self._guadagno_fresco(e)
        if guadagno < GUADAGNO_UNDERCUT:
            return None
        # a) qualcuno che ci inseguiva si e' appena fermato addosso a noi: se
        #    non si copre, al rientro se lo ritrova davanti
        for r in self.entrants:
            if r is e or r.pit_davanti != e.driver_id:
                continue
            # ma solo se era davvero addosso: chi si ferma da tre secondi
            # dietro non sta facendo una mossa, sta facendo la sua sosta
            if (e.lap - r.pit_lap <= 1 and r.stops > e.stops
                    and r.pit_gap < COPERTURA_S and self._vede_la_mossa(e)):
                e.plan.pop(0)
                self.log(f"{e.name} risponde subito ai box per coprire {r.code}", "pit")
                return comp
        # b) e la mossa in attacco: davanti c'e' uno a tiro che non si passa
        avanti = self._chi_davanti(e)
        if avanti is None or avanti.status != "running" or avanti.lap < e.lap - 0.5:
            return None
        gap = self._gap_secondi(avanti, e)
        if not 0.0 < gap < FINESTRA_UNDERCUT:
            return None
        # e soprattutto: ci si ferma prima perche' in pista non si passa. Un
        # giro solo appiccicati non basta, ci si prova ancora; due giri dietro
        # allo stesso senza venirne fuori sono la ragione per cui esiste
        # l'undercut
        if e.bloccato_da != avanti.driver_id or e.bloccato_giri < GIRI_BLOCCO_BOX:
            return None
        # quanto resta fuori lui: se si ferma insieme a noi non c'e' undercut
        resta_lui = (avanti.plan[0][0] - e.lap) if avanti.plan else ANTICIPO_MAX
        if resta_lui < 1:
            return None
        giri = max(1.0, min(GIRI_UNDERCUT, float(resta_lui)))
        # e se la sua gomma e' messa peggio della nostra non c'e' niente da
        # anticipare: si aspetta che si fermi lui e si guadagna restando fuori
        if self._guadagno_fresco(avanti) >= guadagno:
            return None
        if guadagno * giri - PREZZO_RIENTRO <= gap:
            return None
        if not self._vede_la_mossa(e):
            return None
        e.plan.pop(0)
        self.log(f"{e.name} anticipa la sosta: undercut su {avanti.code}", "pit")
        return comp

    def _conviene_overcut(self, e: Entrant) -> bool:
        """Se allungare lo stint di qualche giro rende piu' che fermarsi adesso.

        Ha senso solo con la gomma ancora buona e con chi era davanti gia' ai
        box: sono i giri in cui si gira da soli sull'asfalto libero mentre lui
        scalda le sue, e sono quelli che al proprio rientro fanno la differenza.
        """
        if self.safety_car > 0 or e.ritardi_sosta >= 2 or self.bagnato > 0.12:
            return False
        if e.lap > self.laps - RITARDO_MAX - 4:
            return False
        # allungare si puo' finche' la gomma non e' sul gradino: oltre, i giri
        # in piu' costano piu' di quello che l'aria libera regala
        if e.tyre_age > e.tyre_life * QUOTA_OVERCUT or e.dirty_air > 0.25:
            return False
        for r in self.entrants:
            if r is e or r.pit_dietro != e.driver_id:
                continue
            if e.lap - r.pit_lap <= 2 and r.stops > e.stops:
                return self._vede_la_mossa(e)
        return False

    def _sosta_pianificata(self, e: Entrant, bagnato: bool) -> str | None:
        """La sosta scritta sul foglio, quando arriva il suo giro.

        E' anche il punto in cui si decide di non farla: se la gomma tiene
        ancora e chi era davanti si e' gia' fermato, si allunga.
        """
        for lap, comp in list(e.plan):
            if e.lap < lap:
                continue
            if not bagnato and not e.piano_bloccato and self._conviene_overcut(e):
                # quanti giri la gomma regge ancora prima del gradino
                resta = int((e.tyre_life - e.tyre_age) / max(0.3, self._wear_rate(e)))
                ritardo = max(1, min(RITARDO_MAX, resta, self.rng.randint(2, RITARDO_MAX)))
                e.plan[0] = (min(self.laps - 3, e.lap + ritardo), comp)
                e.ritardi_sosta += 1
                self.log(f"{e.name} allunga lo stint: overcut", "pit")
                return None
            e.plan.remove((lap, comp))
            # quando piove il piano dell'asciutto si straccia: il muretto non
            # rimanda in pista una macchina con le slick sotto l'acqua
            return None if bagnato else comp
        return None

    def _check_pit(self, e: Entrant) -> None:
        bagnato = self.bagnato > 0.12
        # "box, box, box" chiesto dal muretto nostro viene prima di tutto: e'
        # un ordine e non una proposta, e non lo si rimanda perche' al muretto
        # sembrava che conveniva l'overcut. Se il giocatore ha sbagliato il
        # momento e' un suo errore, e deve poterlo fare
        if e.box_richiesto:
            comp, e.box_richiesto = e.box_richiesto, ""
            self._fai_sosta(e, comp)
            return
        if e.nera_arancio:
            # non e' una scelta del muretto: e' un ordine della direzione gara
            self._fai_sosta(e, self._pick_compound(e))
            return
        # l'occasione viene prima di qualunque piano scritto il venerdi': con
        # la safety car in pista la sosta costa un terzo di meno, e chi era
        # nella finestra giusta entra adesso
        # la previsione viene prima di tutto: se l'acqua sta per arrivare, il
        # piano dell'asciutto non serve piu' a niente
        target = None if bagnato else self._sosta_previsione(e)
        if target is None and not bagnato:
            target = self._sosta_safety_car(e)
        # una sosta e' una sosta anche quando rimonta la stessa mescola: quello
        # che si va a prendere e' un treno nuovo, non una gomma diversa. Senza
        # questa distinzione il secondo pit di un piano hard-hard - cioe' quasi
        # tutti quelli delle piste che mangiano le gomme - spariva in silenzio
        stessa_vale = False
        if target is None:
            target = self._sosta_pianificata(e, bagnato)
            stessa_vale = target is not None
        if bagnato:
            e.plan.clear()
        # e la mossa in attacco: la sosta si anticipa quando la gomma nuova
        # scavalca chi non si riesce a passare in pista
        if target is None and not bagnato and not e.piano_bloccato:
            target = self._sosta_reattiva(e)
        # il massimo di giri del fornitore non e' un consiglio
        if (target is None and self.limite_giri and e.tyre in tyres.MESCOLE
                and e.giri_treno + e.giri_gomma >= self.limite_giri - 0.5
                and e.lap < self.laps):
            target = e.plan.pop(0)[1] if e.plan else self._pick_compound(e)
            stessa_vale = True
            self.radio_say(e, f"Il treno e' a {self.limite_giri} giri, il massimo consentito: "
                              "devi rientrare.", "muretto")
        # sosta d'emergenza se la gomma e' andata
        if target is None and e.tyre_age > e.tyre_life * 1.35 and e.lap < self.laps - 2:
            # se la sosta scritta era li' a due passi e' questa: lasciandola sul
            # foglio si rientrava un'altra volta il giro dopo
            vicina = e.plan and not bagnato and e.plan[0][0] - e.lap <= 6
            target = e.plan.pop(0)[1] if vicina else self._pick_compound(e)
            stessa_vale = True
        # cambio per la pioggia. Le soglie di rientro sono piu' larghe di quelle
        # di uscita: si monta la gomma da bagnato appena serve, ma non si torna
        # indietro alla prima schiarita, altrimenti si vive ai box
        if target is None:
            if self.bagnato > 0.50 and e.tyre != "wet":
                target = "wet"
            elif 0.20 < self.bagnato <= 0.42 and e.tyre not in ("inter", "wet"):
                target = "inter"
            elif self.bagnato < 0.30 and e.tyre == "wet":
                target = "inter"
            elif self.bagnato < 0.08 and e.tyre == "inter" and e.lap < self.laps - 3:
                target = self._pick_compound(e)
        if target is None and not bagnato:
            target = self._sosta_obbligo(e)
        if target is None or (target == e.tyre and not stessa_vale):
            return
        self._fai_sosta(e, target)

    def _fai_sosta(self, e: Entrant, target: str) -> None:
        """La sosta vera e propria: il tempo fermi, la gomma nuova, la benzina."""
        lunghi.in_gara(self, e)
        # chi si aveva intorno entrando ai box: e' con questo che il muretto
        # degli altri capisce se quella sosta era una mossa su di loro
        vicino_a = self._chi_davanti(e)
        vicino_d = self._chi_dietro(e)
        e.pit_lap = e.lap
        e.pit_davanti = vicino_a.driver_id if vicino_a else ""
        e.pit_dietro = vicino_d.driver_id if vicino_d else ""
        e.pit_gap = self._gap_secondi(vicino_a, e) if vicino_a else 99.0
        # opportunismo: sotto safety car si guadagna tempo
        e.status = "pitting"
        stop = e.pit_time + max(0.0, self.rng.gauss(0.25, 0.35))
        if e.penalty_pending > 0:
            # i secondi si scontano fermi ai box, prima di toccare la vettura
            stop += e.penalty_pending
            self.log(f"{e.name} sconta {e.penalty_pending:.0f}s di penalita' ai box", "pen")
            e.penalty_pending = 0.0
        if e.nera_arancio:
            stop += self.ripara(e)
            self.log(f"{e.name} ripara ai box e torna in regola", "pit")
        if self.rng.random() < 0.035:
            stop += self.rng.uniform(2.0, 9.0)
            self.log(f"Sosta lenta per {e.name}!", "warn")
        if self.rng.random() < 0.012 + (100.0 - e.consistency) * 0.0004:
            self._investigate(e, "velocita_box")
        # sotto safety car il gruppo si compatta e la sosta costa molto meno;
        # sotto virtual rallentano tutti in proporzione e il regalo e' minore
        if self.safety_car > 0:
            loss = self.perdita_box * (PERDITA_VSC if self.vsc else PERDITA_SC)
        else:
            loss = self.perdita_box
        # la vettura resta ferma per tutta la durata della sosta mentre gli
        # altri avanzano: e' gia' l'intera perdita di tempo. Toglierle anche
        # la distanza equivalente la farebbe pagare due volte.
        e.pit_timer = MV.entra_box(e, stop, loss, self.track,
                                   self.track_len / max(20.0, e.base_lap))
        GO.monta(self, e, target, tyres.prendi_treno(e, target))
        e.stops += 1
        self.registro.sosta(e)
        # e se il regolamento permette di rifornire, alla sosta si rimette
        # dentro anche la benzina per il pezzo di gara che viene: il tempo lo
        # decide quanta ne entra, ed e' per questo che con il rifornimento le
        # soste non sono piu' tutte uguali
        if self.rifornimento:
            prossima = e.plan[0][0] if e.plan else self.laps
            serve = (prossima - e.lap + 1) * self.burn_per_lap * e.consumo * 1.06
            metti = max(0.0, min(self.serbatoio, serve) - e.fuel)
            if metti > 0.1:
                e.fuel += metti
                e.pit_timer += metti * SECONDI_PER_KG
                self.log(f"{e.name} rifornisce {metti:.0f} kg", "pit")
        self.log(f"{e.name} ai box: monta {C.COMPOUNDS[target]['label']}", "pit")
        self.radio_say(e, f"Box, box, box: montiamo {C.COMPOUNDS[target]['label'].lower()}.",
                       "muretto")
        self._radio_cd[e.driver_id] = e.lap + 2

    def mescole_mancanti(self, e: Entrant) -> int:
        """Quante mescole diverse deve ancora montare per essere in regola.

        Chi ha montato una gomma da bagnato e' a posto: e' cosi' che il
        regolamento scioglie l'obbligo quando piove.
        """
        if self.mescole_obbligo <= 1 or e.used_compounds & {"inter", "wet"}:
            return 0
        return max(0, self.mescole_obbligo - len(e.used_compounds))

    def _sosta_obbligo(self, e: Entrant) -> str | None:
        """La sosta che manca per essere in regola, quando non si puo' piu' aspettare.

        Il muretto non se ne dimentica: ci arriva con qualche giro d'anticipo,
        uno per ogni sosta ancora dovuta. Se il piano l'ha bloccato il
        giocatore glielo si dice alla radio, ma la scelta resta sua.
        """
        manca = self.mescole_mancanti(e)
        # le mescole che il piano montera' comunque
        previste = {c for _g, c in e.plan} - e.used_compounds
        if manca <= 0 or len(previste) >= manca:
            return None
        resta = self.laps - e.lap
        if resta > 4 + 7 * (manca - 1):
            return None
        if e.piano_bloccato and not e.delegato:
            if e.avviso_mescole != manca:
                e.avviso_mescole = manca
                self.radio_say(e, "Ci manca una mescola: se non ci fermiamo sono "
                                  f"{PENALITA_MESCOLA:.0f} secondi.", "muretto")
            return None
        return self._pick_compound(e)

    def _controlla_mescole(self, e: Entrant) -> None:
        """Al traguardo: chi non ha usato le mescole che doveva paga."""
        manca = self.mescole_mancanti(e)
        if manca <= 0:
            return
        secondi = PENALITA_MESCOLA * manca
        e.penalty_pending += secondi
        e.penalty_total += secondi
        self.log(f"PENALITA': {secondi:.0f} secondi a {e.name} - "
                 f"non ha usato {self.mescole_obbligo} mescole diverse", "pen")

    def _pick_compound(self, e: Entrant) -> str:
        remaining = self.laps - e.lap
        if self.weather.wet > 0.45:
            return "wet"
        if self.weather.wet > 0.18:
            return "inter"
        if remaining <= 16 * self.distance:
            voluta = ("soft", "medium", "hard")
        elif remaining <= 30 * self.distance:
            voluta = ("medium", "hard", "soft")
        else:
            voluta = ("hard", "medium", "soft")
        if self.mescole_mancanti(e) > len({c for _g, c in e.plan} - e.used_compounds):
            # manca ancora una mescola e il piano non la prevede: si monta quella
            voluta = tuple(sorted(voluta, key=lambda m: m in e.used_compounds))
        casa = tyres.in_casa(e)
        if casa is None:
            return voluta[0]
        for m in voluta:
            if casa.get(m, 0) > 0:
                return m
        return voluta[0]           # non resta niente: si monta l'usato

    def _tyre_life(self, e: Entrant, comp: str) -> float:
        return (vita_treno(self.track, e, self.cond.track_temp, comp, self.distance)
                * self.vita_vera.get(comp, 1.0))

    # --------------------------------------------------------------- duelli
    def _scambio_manuale(self, davanti: Entrant, dietro: Entrant) -> bool:
        """Lo scambio chiesto dal muretto nostro, quando il pilota lo esegue.

        La richiesta parte quando la fa il giocatore; qui si guarda solo se e'
        arrivato il momento. Chi ha risposto di no non compare mai qui: la sua
        risposta e' gia' andata in radio, e il posto se lo tiene.
        """
        if not MU.scambio_pronto(self, davanti, dietro):
            return False
        MU.chiudi_scambio(davanti)
        MV.scambio(davanti, dietro, davanti.dist - dietro.dist, -self._interno(davanti) * 0.8)
        davanti.ordine_cd = dietro.ordine_cd = ORDINE_ATTESA
        self.log(f"Ordine di squadra: {davanti.code} lascia passare {dietro.code}", "team")
        self.radio_say(davanti, f"Fatto, {dietro.code} e' passato.", "pilota")
        return True

    def _ordine_di_squadra(self, davanti: Entrant, dietro: Entrant) -> bool:
        """"Lascialo passare": la scuderia inverte le sue due macchine.

        Si fa quando il conto torna, e il conto e' semplice: quella dietro va
        piu' forte e davanti c'e' qualcuno da prendere. Se non c'e' nessuno da
        prendere non si scambia niente - si tiene l'ordine e si evita di
        buttare via i punti di tutte e due. Negli ultimi giri non si tocca piu'
        niente per la stessa ragione.
        """
        if self.safety_car > 0 or dietro.ordine_cd > 0 or davanti.ordine_cd > 0:
            return False
        if dietro.lap >= self.laps * ORDINE_FINE:
            return False
        # e si fa solo dove la posizione vale qualcosa: nessuno alza la radio
        # per scambiarsi il quattordicesimo posto, e quello e' il motivo per cui
        # in pista gli ordini si contano sulle dita di una stagione intera
        if davanti.position > ORDINE_POSTI:
            return False
        # va davvero piu' forte, e non e' il rumore di un giro
        if davanti.clean_lap - dietro.clean_lap < ORDINE_PASSO:
            return False
        # ed e' bloccato li' dietro da un pezzo: e' questo che fa alzare la
        # radio al muretto, non un affiancamento di mezzo secondo
        if dietro.bloccato_da != davanti.driver_id or dietro.bloccato_giri < ORDINE_GIRI:
            return False
        # e c'e' qualcosa da guadagnare: qualcuno davanti, a tiro
        preda = self._chi_davanti(davanti)
        if preda is None or preda.team_id == davanti.team_id:
            return False
        if self._gap_secondi(preda, davanti) > ORDINE_PREDA:
            return False
        # il muretto deve anche essere di quelli che li danno, gli ordini
        if self.rng.random() > 0.04 + 0.0022 * davanti.strategy_skill:
            return False
        MV.scambio(davanti, dietro, davanti.dist - dietro.dist, -self._interno(davanti) * 0.8)
        davanti.ordine_cd = dietro.ordine_cd = ORDINE_ATTESA
        # non e' un sorpasso e non va segnato come tale: e' una posizione che
        # cambia senza che nessuno abbia passato nessuno, e contarlo fra i
        # sorpassi gonfiava la media di gara di un paio di unita'
        self.log(f"Ordine di squadra: {davanti.code} lascia passare {dietro.code}", "team")
        if davanti.is_player or dietro.is_player:
            self.radio_say(davanti, f"{dietro.code} e' piu' veloce: lascialo passare, "
                                    f"davanti c'e' da prendere.", "muretto")
        return True

    def _resolve_battles(self, dt: float) -> None:
        """Chi sta dietro prova a passare: una volta a giro, come in pista.

        Sorpassare non e' una moneta lanciata ogni secondo. Si arriva a ridosso,
        si studia il punto, e una volta a giro ci si prova: in fondo al
        rettilineo dove si puo', all'uscita dell'ultima curva dove non si puo'.
        Quanto serve per riuscirci lo dice il circuito - a Monza bastano due
        decimi al giro, a Monaco non basta un secondo - e poi contano il mestiere
        di chi attacca e quello di chi si difende.
        """
        if self.time - self.via_t < MV.PARTENZA_S:
            return
        live = [e for e in self.entrants if e.status == "running"]
        live.sort(key=lambda e: -e.dist)
        ot_track = facilita(self.track.traits.get("overtaking", 0.5))
        for i in range(1, len(live)):
            ahead, behind = live[i - 1], live[i]
            gap_m = ahead.dist - behind.dist
            gap_t = gap_m / (self.track_len / max(20.0, behind.last_lap or behind.base_lap))
            if gap_t > 2.0 * TIRO_S or gap_m < 0:
                behind.dirty_air = max(0.0, behind.dirty_air - dt * 1.5)
                continue
            # fra compagni di squadra non si combatte: si conta
            if ahead.team_id == behind.team_id:
                if self._scambio_manuale(ahead, behind):
                    continue
                # "tenete le posizioni": l'ordine che si da' quando i punti
                # sono gia' in cassa e l'unico modo di perderli e' toccarsi
                if ahead.tieni_posizioni and behind.tieni_posizioni:
                    continue
                if self._ordine_di_squadra(ahead, behind):
                    continue
            behind.dirty_air = min(1.0, behind.dirty_air + dt * 0.9) * (1.0 - 0.55 * ot_track)
            if (self.safety_car > 0 or behind.overtake_cd > 0
                    or gap_t > TIRO_S or self.niente_sorpassi(behind)):
                continue
            # chi e' gia' dentro a una manovra la finisce prima di cominciarne un'altra
            if MV.occupato(behind) or MV.occupato(ahead):
                continue
            # quante volte al giro ci si prova e' un numero piccolo, e non
            # dipende da quanti posti buoni ci sono: si sceglie il migliore e
            # si aspetta quello
            tetto = TENTATIVI_APERTA if ot_track > 0.65 else TENTATIVI_GIRO
            # e quante volte ci prova davvero dipende da cosa gli hanno
            # chiesto: chi deve portare a casa la macchina non si infila
            tetto = MU.tentativi(behind, tetto)
            if behind.tentativi_giro >= tetto:
                continue
            # e soprattutto: qui c'e' dove passare? Un sorpasso non capita in
            # mezzo a una curva, capita in fondo a un dritto lungo abbastanza
            # da prendere la scia e con una staccata vera in cui infilarsi. Il
            # circuito dice dove sono quei posti e quanto valgono
            posto = MV.zona(self.track, behind.lap_fraction(self.track_len))
            if posto <= 0.0:
                continue
            # e in una zona mediocre spesso non ci si prova nemmeno: si tiene il
            # tentativo per quella buona, che e' quello che fa un pilota quando
            # sa che due curve dopo c'e' il rettilineo vero
            if self.rng.random() > INGAGGIO_MINIMO + (1.0 - INGAGGIO_MINIMO) * posto:
                continue
            # da qui in poi e' il tentativo in questa zona, riuscito o no
            behind.overtake_cd = ATTESA_ZONA
            behind.tentativi_giro += 1
            # chi difende chiude l'interno della curva che arriva, se lo vede
            # arrivare; chi attacca va dove trova la porta aperta
            interno = self._interno(behind)
            chiude = self.rng.random() < (COPERTURA_BASE + COPERTURA_MESTIERE
                                          * ahead.racecraft / 100.0)
            # quanto manca alla staccata: e' li' che il sorpasso si chiude
            staccata = MV.secondi_alla_staccata(
                self.track, behind.lap_fraction(self.track_len),
                max(20.0, behind.last_lap or behind.base_lap))
            lato_difesa = interno * 0.8 if chiude else None
            lato = (-interno if chiude else interno) * 0.8
            if chiude:
                MV.difesa(ahead, COSTO_DIFESA_M, staccata, lato_difesa)
            # l'override: stando entro un secondo si possono chiedere i
            # trecentocinquanta kilowatt pieni fin quasi in fondo al dritto, e
            # costano mezzo megajoule. Se chi sta davanti e' a secco non ha
            # modo di rispondere, ed e' li' che si passa
            gap_s = gap_m / max(20.0, self.track_len / max(30.0, behind.last_lap))
            spinta = 0.0
            if EN.puo_override(self, behind, gap_s):
                spinta = EN.usa_override(self, behind)
                behind.override_t = 4.0
                if ahead.clipping:
                    spinta *= 1.5
            # non conta solo il passo medio: conta come e' venuta fuori quella
            # curva, se chi difende ha bloccato una ruota, se la trazione ha
            # spinto meglio. Due macchine uguali non si passano mai per pura
            # velocita', si passano quando capita l'occasione
            vantaggio = ahead.clean_lap - behind.clean_lap + self.rng.gauss(0.0, 0.22)
            vantaggio += self.vantaggio_dritto(behind, ahead) * posto
            if vantaggio <= 0.0:
                # esce dalla scia, guarda, non c'e': rientra
                MV.attacco_fallito(behind, ahead, gap_m, 0.0, staccata, lato, lato_difesa,
                                   quanto=0.35)
                continue
            # quanto vantaggio serve: in fondo al rettifilo di Monza poco, in
            # fondo a una curva veloce tantissimo
            soglia = SOGLIA_ZONA + SOGLIA_SCARSA * (1.0 - posto)
            p = max(0.0, (vantaggio - 0.35 * soglia) / soglia) * FORZA_SORPASSO
            p *= 1.0 + spinta
            # e se chi sta davanti ha la batteria a terra, sul dritto non c'e'
            # proprio: quello e' il momento in cui i sorpassi si fanno da soli.
            # Chi sta ricaricando a gas spalancato invece non prende nessun
            # bonus qui: quello che perde lo perde gia' sul passo, e contarlo
            # due volte riempiva le gare di sorpassi che non esistono
            if ahead.scarica:
                p *= 1.30
            # e senza arrivare a tanto: conta gia' averne piu' di lui. Chi
            # imbocca il dritto con un megajoule di vantaggio ce l'ha in mano
            # per tutta la staccata, e chi ne ha meno lo sa e si difende prima.
            # E' qui che la gestione diversa dell'elettrico paga: non si passa
            # perche' si va piu' forte, si passa perche' in quel giro li' si ha
            # in cassa quello che l'altro ha gia' speso
            if self.batteria_max > 0.2:
                piu = (behind.carica - ahead.carica) / self.batteria_max
                p *= 1.0 + VANTAGGIO_CARICA * max(-0.5, min(0.5, piu))
            # e la riscossa: chi e' stato passato pochi giri fa sa dove l'altro
            # ha speso, e ci riprova. Vale solo contro chi l'ha passato, e vale
            # in proporzione a quanta energia gli e' rimasta in piu'
            if behind.riscossa > 0.0 and ahead.driver_id == behind.riscossa_su:
                margine = 0.35
                if self.batteria_max > 0.2:
                    margine = max(0.0, min(1.0, 0.35 + (behind.carica - ahead.carica)
                                           / self.batteria_max))
                p *= 1.0 + RISCOSSA_FORZA * margine
            # e poi ci vuole lo spazio per stare affiancati: e' quello che
            # separa Monte Carlo dal Red Bull Ring a parita' di staccata
            p *= SPAZIO_A + SPAZIO_B * ot_track
            p *= 0.70 + 0.60 * (behind.racecraft / 100.0)
            p *= 0.85 + 0.35 * (behind.aggression / 100.0)
            p /= max(0.60, 0.65 + 0.55 * (ahead.racecraft / 100.0))
            p *= 1.0 + 0.55 * self.bagnato - SPRUZZI_SORPASSO * self.weather.wet ** 2
            # e poi c'e' quello che il passo non spiega: la traiettoria da
            # fuori, la staccata tenuta mezzo metro piu' in la', il buco che
            # c'era per un decimo. Chi ce l'ha passa dove non si passa - e chi
            # difende con inventiva quel buco lo chiude prima che si apra
            p *= 0.82 + 0.36 * (behind.estro / 100.0)
            p /= max(0.75, 0.86 + 0.28 * (ahead.estro / 100.0))
            # e infine quello che si sono detti alla radio: chi e' stato
            # mandato ad attaccare ci mette del suo, chi difende chiude la
            # porta prima che si apra
            p *= MU.di(behind)["attacco"]
            p /= max(0.60, MU.di(ahead)["difesa"])
            p *= SORPASSO_COPERTO if chiude else SORPASSO_APERTO
            # e comunque, per quanto uno sia piu' veloce, il posto per passare
            # non lo inventa: e' il tetto che separa Monza da Monte Carlo
            if self.rng.random() >= min(TETTO_BASE + TETTO_PISTA * ot_track, p):
                # andato a vuoto: si e' affiancato, ha frenato tardi, e rientra
                # dietro uscendo storto
                MV.attacco_fallito(behind, ahead, gap_m, COSTO_ATTACCO_M, staccata, lato,
                                   lato_difesa)
                continue
            # riuscito: si affianca lungo il dritto e lo chiude in staccata
            durata = MV.sorpasso(behind, ahead, gap_m, self.follow * 0.6, staccata, lato,
                                 lato_difesa)
            # passare costa: si e' arrivati in fondo al dritto in attacco, e
            # quello che si e' speso adesso non ce l'hai piu' per difenderti
            behind.carica = max(0.0, behind.carica - COSTO_SORPASSO_MJ * EN.scala(self))
            behind.overtake_cd = max(25.0, behind.last_lap * 1.1)
            # chi e' stato passato non aspetta un giro intero per rispondere:
            # aspetta la prossima zona, e per un po' ci prova con piu' voglia
            ahead.overtake_cd = RISPOSTA_ATTESA
            ahead.riscossa = RISCOSSA_S
            ahead.riscossa_su = behind.driver_id
            # e in cronaca ci va quando e' fatto, non quando e' deciso
            quando = durata * 0.7
            MV.annuncia(behind, quando, f"SORPASSO: {behind.name} passa {ahead.name}", "pass",
                        chi=behind.driver_id, su=ahead.driver_id)
            if self.rng.random() < (0.075 * (behind.aggression / 100.0)
                                   * (1.0 + self.weather.wet) * MU.rischio(behind)):
                dmg = self.rng.uniform(4, 26)
                behind.damage = min(100.0, behind.damage + dmg)
                ahead.damage = min(100.0, ahead.damage + dmg * 0.8)
                MV.annuncia(behind, quando + 0.05, f"Contatto tra {behind.name} e {ahead.name}!",
                            "warn")
                grave = dmg > 12
                self._investigate(behind, "contatto" if grave else "contatto_lieve")
                # una toccata forte non e' un'ala da cambiare: e' la gara finita
                if dmg > 18:
                    for x, quota in ((behind, 0.28), (ahead, 0.20)):
                        if x.status == "running" and self.rng.random() < quota:
                            x.status = "retired"
                            x.dnf_reason = "danni da contatto"
                            self.log(f"RITIRO: {x.name} - danni da contatto", "dnf")
                            self.ferma(x, "incidente")
                self._maybe_safety_car(0.18)

    def vantaggio_dritto(self, chi, su) -> float:
        """Quanto vale, in secondi di passo, andare piu' forte sui dritti."""
        diff = max(-DRITTI_MAX, min(DRITTI_MAX, chi.dritti - su.dritti))
        return DRITTI_S * diff * max(0.0, 1.0 - self.bagnato)

    def _update_positions(self) -> None:
        for i, e in enumerate(self.order(), 1):
            e.position = i

    def _maybe_incident(self, dt: float) -> None:
        if self.safety_car > 0:
            return
        base = 0.000018 * (1.0 + 2.2 * self.weather.wet)
        base *= 1.0 + 1.4 * (1.0 - self.track.traits.get("overtaking", 0.5))
        if self.rng.random() < base * dt * 0.55:
            self._maybe_safety_car(0.45, forced=True)

    def _maybe_safety_car(self, p: float, forced: bool = False) -> None:
        if self.safety_car > 0:
            return
        if forced or self.rng.random() < p:
            vsc = self.rng.random() < 0.45
            self.vsc = vsc
            self.safety_car = self.rng.uniform(120.0, 260.0)
            self.sc_conta += 1
            self.log("Virtual Safety Car" if vsc else "SAFETY CAR IN PISTA", "sc")

    # -------------------------------------------------------------- risultati
    def fast_forward(self, max_steps: int = 60000, dt: float = 1.0) -> None:
        steps = 0
        while not self.finished and steps < max_steps:
            self.update(dt)
            steps += 1
        self.finished = True

    def result_order(self) -> list:
        fin = [e for e in self.entrants if e.status == "finished"]
        # chi ha un giro in meno sta dietro anche se si e' fermato prima
        fin.sort(key=lambda e: (-e.lap, e.finished_time))
        ret = [e for e in self.entrants if e.status not in ("finished",)]
        ret.sort(key=lambda e: (-e.lap, -e.dist))
        return fin + ret
