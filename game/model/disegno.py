"""Come e' disegnato un pezzo: il concetto, le scelte, e cosa costano.

Quanto vale un pezzo lo dice un numero solo, la prestazione. Ma due fondi da
ottantacinque non sono lo stesso fondo: uno ha i canali larghi e tira aria come
un aspirapolvere, l'altro scivola via sul dritto. Qui sta quella differenza, e
sta in poche grandezze che il modello del giro legge gia': carico, resistenza,
peso, e in che parte del giro il pezzo lavora meglio.

La regola che tiene in piedi tutto e' che **una scelta non e' un regalo**. Chi
prende carico paga resistenza, e i cambi sono fatti in pari sulla media del
calendario: un punto per cento di carico vale quanto uno e mezzo di resistenza,
un chilo quanto due decimi di punto di carico, e un pezzo delicato quanto
quattro centesimi al giro - quelli non li dice il cronometro, li dice il conto
dei ritiri. Sono misurati sul modello di
giro, sulle ventiquattro piste. In pari sulla media vuol dire che a Monza e a
Barcellona non lo e' per niente, ed e' li' che la scelta diventa una scelta.

Un disegno vuoto e' il pezzo di prima: ne' piu' ne' meno. E' quello che hanno
le partite salvate prima che i concetti esistessero.
"""
from __future__ import annotations

# Un concetto dice quanto si osa. `resa` moltiplica quello che il pacchetto
# promette, `fiducia` e' quanto il reparto se la sente di piu' o di meno,
# `finestra` quanto si consuma prima chi lavora al limite.
CONCETTI = {
    "prudente": {"label": "Prudente", "resa": 0.88, "fiducia": 0.08, "delicato": -0.06},
    "equilibrato": {"label": "Equilibrato", "resa": 1.0, "fiducia": 0.0, "delicato": 0.0},
    "estremo": {"label": "Estremo", "resa": 1.18, "fiducia": -0.12, "delicato": 0.08},
}

# E ogni pezzo il suo modo di osare, detto come lo direbbe chi lo disegna.
FRASI = {
    "front_wing": ("Flap semplici, che fanno sempre la stessa cosa",
                   "La strada di quest'anno, portata avanti",
                   "Paratie e flap al limite, sensibili alla scia"),
    "rear_wing": ("Profilo classico, piloni robusti",
                  "Un'ala che va bene quasi dappertutto",
                  "Profilo scavato, che stalla se sbagli assetto"),
    "floor": ("Canali dolci, che non stallano mai",
              "Canali e bordo di quest'anno, affinati",
              "Tutto sulla gola del diffusore, in una finestra stretta"),
    "sidepods": ("Pance piene, aria pulita ai radiatori",
                 "Uno scavo moderato sotto le pance",
                 "Pance ridotte all'osso, tutto attorno e' stretto"),
    "suspension": ("Cinematismo conosciuto, facile da regolare",
                   "Bracci ripensati attorno alla gomma",
                   "Bracci piegati per l'aria prima che per la ruota"),
    "gearbox": ("Scatola comoda, che dura",
                "Scatola di quest'anno, alleggerita",
                "Scatola minima, il diffusore si prende lo spazio"),
    "brakes": ("Dischi pieni e raffreddati",
               "Impianto di quest'anno, rivisto",
               "Dischi al limite della temperatura"),
    "chassis": ("Cellula rigida, senza sorprese",
                "Cellula di quest'anno, rivista",
                "Muso e cellula scavati fino al minimo"),
    "active_aero": ("Un movimento solo, sempre uguale",
                    "Escursione e tempi rivisti",
                    "Attuatori al limite, tempi cortissimi"),
    "cooling": ("Radiatori abbondanti",
                "Radiatori di quest'anno, ridisegnati",
                "Il minimo che serve, e qualche volta un po' meno"),
}


def _s(label, meno, piu, **t):
    return {"label": label, "meno": meno, "piu": piu, "tratti": t}


# Le scelte vanno da -1 a +1, zero e' la strada di mezzo. I tratti sono quello
# che succede andando tutto a destra; tutto a sinistra succede il contrario.
# carico e resistenza in punti per cento, peso in chili, delicato da -1 a 1,
# e i domini in punti di prestazione, come se quel pezzo ne avesse di piu' li'.
SCELTE = {
    "front_wing": {
        "flap": _s("Corda dei flap", "scorrevole", "piu' carico", carico=0.9, resistenza=1.35),
        "paratie": _s("Aria delle paratie", "verso dentro", "verso fuori",
                      veloci=1.6, lente=-0.8),
    },
    "rear_wing": {
        "corda": _s("Corda dell'ala", "scorrevole", "piu' carico", carico=1.0, resistenza=1.5),
        "piloni": _s("Piloni", "leggeri", "robusti", peso=1.0, delicato=-0.5),
    },
    "floor": {
        "canali": _s("Larghezza dei canali", "scorrevoli", "piu' carico",
                     carico=1.3, resistenza=1.95),
        "altezza": _s("Altezza da terra", "bassa", "alta", carico=-0.5, delicato=-1.3,
                      lente=1.2, veloci=-1.2),
        "bordo": _s("Rigidezza del bordo", "leggero", "robusto", peso=1.4, delicato=-0.7,
                    veloci=0.5),
    },
    "sidepods": {
        "ingombro": _s("Ingombro delle pance", "strette", "larghe", resistenza=1.0,
                       delicato=-0.8, carico=0.35),
        "scavo": _s("Scavo sotto le pance", "poco", "profondo", carico=0.8,
                    resistenza=0.8, peso=1.4),
    },
    "suspension": {
        "rigidezza": _s("Rigidezza", "morbida", "rigida", veloci=1.6, medie=0.4,
                        lente=-1.0, trazione=-1.0),
        "bracci": _s("Bracci", "sottili", "robusti", resistenza=0.3, peso=0.4,
                     delicato=-0.7),
    },
    "gearbox": {
        "scatola": _s("Scatola", "stretta", "comoda", carico=-0.3, delicato=-0.85,
                      peso=0.3),
        "innesti": _s("Innesti", "leggeri", "robusti", peso=1.2, delicato=-0.6,
                      trazione=1.0),
    },
    "brakes": {
        "dischi": _s("Dischi", "piccoli", "grandi", peso=1.4, frenata=1.8, lente=0.4,
                     delicato=-0.7),
        "prese": _s("Prese d'aria", "chiuse", "aperte", resistenza=0.4, delicato=-0.7),
    },
    "chassis": {
        "muso": _s("Muso", "sottile", "largo", carico=0.7, resistenza=1.05),
        "struttura": _s("Struttura", "leggera", "rigida", peso=1.8, delicato=-0.9,
                        medie=1.0, lente=0.6),
    },
    "active_aero": {
        "escursione": _s("Escursione", "corta", "lunga", resistenza=-0.5, delicato=0.7,
                         peso=0.4),
        "tempi": _s("Tempi di chiusura", "dolci", "secchi", frenata=1.4, veloci=-0.6,
                    delicato=0.1),
    },
    "cooling": {
        "superficie": _s("Massa radiante", "piccola", "grande", resistenza=0.35, peso=0.4,
                         delicato=-0.8),
        "uscite": _s("Sfoghi del cofano", "chiusi", "aperti", resistenza=0.45,
                     delicato=-0.8),
    },
}

# Ogni macchina ha la sua strada. Per ogni scelta c'e' un punto in cui quella
# monoposto, e solo quella, lavora meglio: dipende da come e' nata, e nessuno lo
# sa in anticipo. Chi ci si avvicina guadagna, chi va dalla parte sbagliata
# perde, e chi resta in mezzo non sbaglia e non trova niente. Dove sia lo si
# capisce leggendo i dati, ed e' il motivo per cui raccoglierli conta: con un
# archivio vuoto si tira a indovinare. Col ciclo tecnico nuovo si ricomincia.
RESA_STRADA = 0.26             # punti per cento di carico, trovandola in fondo

# I pezzi che si parlano. Un fondo basso vuole sospensioni rigide, o la
# macchina striscia; pance strette vogliono radiatori piccoli, o non si chiude
# il cofano; un'ala davanti carica ne vuole una carica anche dietro. Il segno
# dice se vanno d'accordo dalla stessa parte o da parti opposte.
ACCORDI = (
    ("floor", "altezza", "suspension", "rigidezza", -1.0,
     "fondo e sospensioni non sono disegnati per la stessa altezza"),
    ("sidepods", "ingombro", "cooling", "superficie", 1.0,
     "radiatori e pance non si parlano"),
    ("front_wing", "flap", "rear_wing", "corda", 1.0,
     "davanti e dietro il carico non e' in equilibrio"),
)
PREZZO_DISACCORDO = 0.55       # punti per cento di carico col massimo disaccordo

DOMINI = ("lente", "medie", "veloci", "trazione", "frenata")


def pulito(part: str, disegno: dict | None) -> dict:
    """Un disegno coi soli campi che quel pezzo conosce, dentro i loro limiti."""
    if not disegno:
        return {}
    fuori = {}
    if disegno.get("concetto") in CONCETTI:
        fuori["concetto"] = disegno["concetto"]
    for k in SCELTE.get(part, {}):
        v = disegno.get(k)
        if isinstance(v, (int, float)) and v == v:
            fuori[k] = round(max(-1.0, min(1.0, float(v))), 2)
    return fuori


def tratti_di(part: str, disegno: dict | None) -> dict:
    """Cosa cambia in macchina per come e' disegnato questo pezzo."""
    fuori = {"carico": 0.0, "resistenza": 0.0, "peso": 0.0, "delicato": 0.0}
    if not disegno:
        return fuori
    con = CONCETTI.get(disegno.get("concetto", ""), None)
    if con:
        fuori["delicato"] += con["delicato"]
    for k, meta in SCELTE.get(part, {}).items():
        x = float(disegno.get(k, 0.0) or 0.0)
        if not x:
            continue
        for t, v in meta["tratti"].items():
            fuori[t] = fuori.get(t, 0.0) + v * x
    return fuori


def resa_strada(part: str, disegno: dict | None, strada: dict | None) -> float:
    """Punti per cento di carico che si trovano, o si perdono, seguendo la strada."""
    tot = 0.0
    for k in SCELTE.get(part, {}):
        x = float((disegno or {}).get(k, 0.0) or 0.0)
        if x:
            giusto = float((strada or {}).get(f"{part}.{k}", 0.0))
            tot += RESA_STRADA * x * (2.0 * giusto - x)
    return tot


def disaccordi(disegni: dict) -> list:
    """Le coppie di pezzi che tirano da parti opposte: (quanto, frase, a, b)."""
    fuori = []
    for a, ka, b, kb, segno, frase in ACCORDI:
        xa = float((disegni.get(a) or {}).get(ka, 0.0) or 0.0)
        xb = float((disegni.get(b) or {}).get(kb, 0.0) or 0.0)
        scarto = (xa - segno * xb) / 2.0
        if abs(scarto) > 0.01:
            fuori.append((scarto * scarto, frase, a, b))
    fuori.sort(reverse=True)
    return fuori


def somma(disegni: dict, strada: dict | None = None) -> dict:
    """Tutti i pezzi insieme, con quello che costa non andare d'accordo.

    `disegni` e' {pezzo: disegno}. Se sono tutti vuoti la somma e' zero, e la
    macchina e' esattamente quella di prima.
    """
    tot = {"carico": 0.0, "resistenza": 0.0, "peso": 0.0}
    for part, dis in disegni.items():
        if not dis:
            continue
        for t, v in tratti_di(part, dis).items():
            if t != "delicato":
                tot[t] = tot.get(t, 0.0) + v
        tot["carico"] += resa_strada(part, dis, strada)
    for quanto, _f, _a, _b in disaccordi(disegni):
        tot["carico"] -= PREZZO_DISACCORDO * quanto
    return tot
