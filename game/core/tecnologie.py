"""Le tecnologie della sede, e i cantieri che servono a metterle.

Il livello di una struttura dice quanto e' buona nel complesso. Qui sta quello
che c'e' dentro: una bilancia a sei assi, i laser nella scia, la stampa in
metallo. Ogni pezzo apre il successivo e cambia una cosa precisa, che si legge
prima di pagarla. E ogni pezzo invecchia: quello che oggi hanno in tre fra
qualche anno ce l'hanno tutti, e non e' piu' un vantaggio.

Un cantiere aperto a stagione in corso dura delle gare e rallenta la struttura
in cui si lavora; d'inverno si fa tutto durante la sosta, senza fermare niente.
Si paga dal budget delle costruzioni, che e' lo stesso dei potenziamenti: chi
compra tecnologia non alza muri, e viceversa. Le squadre del computer scelgono
con le stesse regole e gli stessi soldi.
"""
from __future__ import annotations

from .. import config as C
from . import economy

NUOVA = 3               # stagioni in cui rende tutto quello che promette
CALO = 0.15             # e quanto perde ogni anno dopo
FONDO = 0.35            # sotto non scende: resta comunque uno strumento
RINNOVO = 0.45          # quanto costa rimetterla a nuovo, sul prezzo intero
CHIUSA = 0.90           # quanto rende una struttura col cantiere dentro
APERTI = 2              # cantieri insieme: di piu' la sede non si muove
GARE_LIVELLO = 3        # quanto dura un potenziamento a stagione in corso

# Cosa vuol dire ogni effetto, detto a chi lo compra. `%` sono punti percentuali.
EFFETTI = {
    "aero": "fiducia nei pacchetti aerodinamici +{:g}%",
    "mecc": "fiducia nei pacchetti meccanici +{:g}%",
    "errore": "il simulatore sbaglia il {:g}% in meno",
    "analisi": "il reparto legge il {:g}% di dati in piu'",
    "raccolta": "ogni weekend porta il {:g}% di dati in piu'",
    "costo": "i pacchetti costano il {:g}% in meno",
    "affida": "affidabilita' del reparto +{:g}",
    "soste": "squadra ai box +{:g}",
    "assetto": "lavoro sull'assetto +{:g}",
    "motore": "reparto motori +{:g}",
    "giovani": "i ragazzi crescono il {:g}% in piu'",
    "viaggi": "le trasferte costano il {:g}% in meno",
    "flussi": "la vista dei flussi e' piu' precisa",
    "svelto": "un pacchetto grande arriva una gara prima",
}
PER_CENTO = ("aero", "mecc", "errore", "analisi", "raccolta", "costo", "giovani", "viaggi",
             "flussi", "svelto")


def _t(fac, label, desc, livello, costo, gare, effetti, serve=(), area="", casa=False):
    return {"fac": fac, "label": label, "desc": desc, "livello": livello, "costo": costo,
            "gare": gare, "effetti": effetti, "serve": serve, "area": area, "casa": casa}


TEC = {
    # ---- galleria del vento
    "nastro": _t("windtunnel", "Nastro a terra mobile", "Il pavimento corre sotto al modello "
                 "come la pista vera.", 0, 0.0, 0, {}),
    "bilancia": _t("windtunnel", "Bilancia a sei assi", "Misura ogni forza sul modello, non "
                   "solo carico e resistenza.", 74, 3.2, 3, {"aero": .020, "flussi": .2},
                   ("nastro",), "aero"),
    "modello_mobile": _t("windtunnel", "Modello mobile", "Rolla, beccheggia e sterza: in "
                         "curva la macchina non sta ferma.", 76, 3.6, 3, {"aero": .022},
                         ("nastro",), "aero"),
    "laser": _t("windtunnel", "Laser nella scia", "Particelle e laser: si vede dove va l'aria, "
                "non solo quanto spinge.", 82, 5.0, 4, {"aero": .025, "flussi": .3},
                ("bilancia",), "aero"),
    "gomme_molli": _t("windtunnel", "Gomme deformabili", "Il modello ha gomme che si schiacciano: "
                      "la scia delle ruote diventa vera.", 84, 4.6, 4, {"aero": .025},
                      ("modello_mobile",), "aero"),
    "gemello": _t("windtunnel", "Gemello digitale", "Galleria, CFD e pista leggono lo stesso "
                  "modello, e quando non tornano si sa chi sbaglia.", 90, 8.0, 5,
                  {"aero": .030, "errore": .15, "flussi": .3}, ("laser", "gomme_molli", "gpu"),
                  "aero"),
    # ---- CFD
    "griglia": _t("cfd", "Griglia di calcolo", "I nodi con cui il reparto lavora da sempre.", 0,
                  0.0, 0, {}),
    "gpu": _t("cfd", "Calcolo su GPU", "Lo stesso caso in un quarto del tempo.", 74, 3.0, 2,
              {"analisi": .10, "aero": .012}, ("griglia",), "aero"),
    "vortici": _t("cfd", "Simulazione dei vortici", "Si seguono i vortici grandi istante per "
                  "istante, non la loro media.", 82, 4.4, 3, {"aero": .022, "flussi": .25},
                  ("gpu",), "aero"),
    "ia_forme": _t("cfd", "Ricerca automatica delle forme", "Un modello prova migliaia di "
                   "varianti e propone le dieci da guardare.", 86, 5.0, 3,
                   {"aero": .015, "costo": .03}, ("vortici",), "aero"),
    "lago_dati": _t("cfd", "Archivio unico dei dati", "Pista, galleria e calcolo nello stesso "
                    "posto, con gli stessi nomi.", 80, 3.4, 3, {"analisi": .20}, ("gpu",),
                    "simulazione"),
    # ---- simulatore
    "statico": _t("simulator", "Postazione statica", "Schermi, volante, un modello della "
                  "macchina.", 0, 0.0, 0, {}),
    "sei_assi": _t("simulator", "Piattaforma a sei assi", "Il pilota sente la macchina con la "
                   "schiena, e il suo giudizio vale.", 74, 3.8, 3, {"assetto": 2.0, "errore": .08},
                   ("statico",), "simulazione"),
    "laser_piste": _t("simulator", "Piste rilevate al laser", "Ogni dosso, al millimetro.", 78,
                      2.8, 2, {"assetto": 1.5, "errore": .08}, ("statico",), "simulazione"),
    "gomma_termica": _t("simulator", "Modello termico della gomma", "La gomma si scalda e si "
                        "raffredda anche al simulatore.", 84, 4.0, 3,
                        {"assetto": 2.0, "errore": .10}, ("sei_assi",), "simulazione"),
    "in_anello": _t("simulator", "Centraline vere nell'anello", "Il simulatore gira con le "
                    "centraline della macchina.", 88, 5.2, 4, {"errore": .12, "affida": 1.0},
                    ("gomma_termica", "laser_piste"), "simulazione"),
    # ---- fabbrica
    "autoclavi": _t("factory", "Autoclavi", "Il carbonio si cuoce in casa.", 0, 0.0, 0, {}),
    "stampa": _t("factory", "Stampa in metallo", "Forme che una fresa non puo' fare, in due "
                 "notti.", 76, 4.0, 3, {"costo": .04, "mecc": .012}, ("autoclavi",), "progetto"),
    "robot": _t("factory", "Posa automatica del carbonio", "Ogni pelle uguale alla precedente.",
                82, 5.2, 4, {"costo": .04, "affida": 1.5}, ("stampa",), "progetto"),
    "raggi": _t("factory", "Raggi X", "Un difetto si trova prima della pista.", 78,
                2.8, 2, {"affida": 2.0}, ("autoclavi",), "affidabilita"),
    "notte": _t("factory", "Officina che lavora di notte", "Le macchine vanno avanti da sole "
                "quando la gente dorme.", 90, 6.5, 5, {"svelto": 1.0}, ("robot", "raggi"),
                "progetto"),
    "banchi": _t("factory", "Banchi motore", "Il motore corre un gran premio "
                 "intero senza uscire dalla fabbrica.", 80, 5.5, 4, {"motore": 2.5, "affida": 1.0},
                 ("autoclavi",), "powertrain", True),
    # ---- reparto aerodinamica
    "modelli60": _t("aero_dept", "Modelli in scala al 60%", "Il massimo che il regolamento "
                    "permette.", 0, 0.0, 0, {}),
    "stampa_modelli": _t("aero_dept", "Modelli stampati in giornata", "L'idea del mattino e' in "
                         "galleria la sera.", 76, 2.6, 2, {"aero": .015, "costo": .02},
                         ("modelli60",), "aero"),
    "pressione": _t("aero_dept", "Prese di pressione in pista", "Centinaia di sensori sulla "
                    "macchina vera il venerdi'.", 82, 3.2, 2, {"raccolta": .15, "flussi": .2},
                    ("modelli60",), "aero"),
    "vernice": _t("aero_dept", "Lettura automatica delle strisce", "La vernice che cola la legge "
                  "una telecamera, non un ingegnere.", 86, 3.0, 2, {"raccolta": .12, "aero": .010},
                  ("pressione",), "aero"),
    # ---- ufficio tecnico
    "cad": _t("design_office", "Un solo modello della macchina", "Tutti disegnano sullo stesso "
              "file.", 0, 0.0, 0, {}),
    "ottimizza": _t("design_office", "Strutture ottimizzate", "Il materiale solo dove passa la "
                    "forza.", 76, 3.0, 2, {"mecc": .020}, ("cad",), "progetto"),
    "cinematica": _t("design_office", "Cinematica col simulatore", "Ogni sospensione si guida "
                     "prima di costruirla.", 82, 3.6, 3, {"mecc": .022, "assetto": 1.0},
                     ("ottimizza",), "progetto"),
    "integrato": _t("design_office", "Telaio e motore sullo stesso tavolo", "Ingombri decisi "
                    "insieme, dal primo giorno.", 84, 3.8, 3, {"motore": 2.0, "mecc": .012},
                    ("cad",), "progetto", True),
    # ---- box
    "pistole": _t("pit_crew", "Pistole e cavalletti", "Quello che serve per cambiare quattro "
                  "gomme.", 0, 0.0, 0, {}),
    "piazzola": _t("pit_crew", "Piazzola di prova in sede", "Trenta soste al giorno, con la "
                   "macchina vera.", 74, 1.8, 2, {"soste": 3.0}, ("pistole",)),
    "sensori_soste": _t("pit_crew", "Soste misurate", "Ogni gesto cronometrato: si vede chi "
                        "perde un decimo e dove.", 82, 2.2, 2, {"soste": 3.0, "affida": .5},
                        ("piazzola",)),
    # ---- academy
    "scuola": _t("academy", "Foresteria e scuola", "I ragazzi vivono qui.", 0, 0.0, 0, {}),
    "sim_giovani": _t("academy", "Simulatore dei ragazzi", "Quello che usavano i grandi tre anni "
                      "fa.", 74, 1.8, 2, {"giovani": .10}, ("scuola",)),
    "preparatori": _t("academy", "Centro di preparazione", "Fisico, testa e alimentazione.", 80,
                      2.2, 2, {"giovani": .12}, ("sim_giovani",)),
    # ---- logistica
    "bilici": _t("logistics", "Bilici e container", "Il minimo per arrivare.", 0, 0.0, 0, {}),
    "doppi_kit": _t("logistics", "Tre kit via mare", "Il materiale pesante viaggia lento, e "
                    "costa un quinto.", 74, 1.8, 2, {"viaggi": .10}, ("bilici",)),
    "sala_remota": _t("logistics", "Sala operativa in sede", "Quaranta ingegneri seguono la gara "
                      "da casa.", 82, 3.0, 3, {"raccolta": .10, "assetto": 1.0, "viaggi": .05},
                      ("doppi_kit",)),
    # ---- pista di casa
    "asfalto": _t("private_track", "Asfalto e cordoli veri", "La base per girare.", 0, 0.0, 0, {}),
    "bagnatura": _t("private_track", "Impianto di bagnatura", "La pioggia quando serve.", 65, 2.6,
                    2, {"raccolta": .06, "assetto": 1.0}, ("asfalto",)),
    "telemetria": _t("private_track", "Pista strumentata", "Ogni curva misura la macchina che ci "
                     "passa.", 75, 3.4, 3, {"raccolta": .10, "errore": .06}, ("bagnatura",)),
}


# ------------------------------------------------------------- cosa c'e' in casa
def _adatta(team, tid: str) -> bool:
    return not TEC[tid]["casa"] or bool(team.works)


def possedute(team) -> dict:
    """{tecnologia: stagioni da quando c'e'}. La prima volta si guarda la sede."""
    if team.tecnologie is None:
        team.tecnologie = {}
        for tid, m in TEC.items():
            lvl = float(team.facilities.get(m["fac"], 0.0))
            if lvl <= 0.0 or not _adatta(team, tid):
                continue
            # di serie c'e' la base; il secondo gradino ce l'ha chi e' messo bene
            if m["costo"] == 0.0 or (lvl >= m["livello"] + 13.0
                                     and all(s in team.tecnologie for s in m["serve"])):
                team.tecnologie[tid] = 1.0
    # una pista costruita dopo arriva con il suo asfalto
    if float(team.facilities.get("private_track", 0.0)) > 0.0:
        team.tecnologie.setdefault("asfalto", 0.0)
    return team.tecnologie


def di_struttura(team, fac: str) -> list:
    return [k for k, m in TEC.items() if m["fac"] == fac and _adatta(team, k)]


def freschezza(team, tid: str) -> float:
    """Quanto rende ancora, da FONDO a 1."""
    eta = possedute(team).get(tid)
    if eta is None:
        return 0.0
    return max(FONDO, 1.0 - CALO * max(0.0, eta - NUOVA))


def mani(team, tid: str) -> float:
    """Una macchina ferma perche' manca chi la usa rende poco."""
    area = TEC[tid]["area"]
    if not area:
        return 1.0
    from . import departments
    return max(0.55, min(1.0, departments.size_factor(team, area)))


def di(team, effetto: str) -> float:
    """Quanto vale in tutto quell'effetto per questa squadra."""
    return sum(TEC[t]["effetti"].get(effetto, 0.0) * freschezza(team, t) * mani(team, t)
               for t in possedute(team) if t in TEC and effetto in TEC[t]["effetti"])


def precisione(team) -> float:
    """Quanto si vede bene l'aria attorno alla macchina, da 0.25 a 1."""
    tunnel = 0.5 * team._fac("windtunnel") + 0.5 * team._fac("cfd")
    return round(max(0.25, min(1.0, 0.10 + 0.40 * tunnel / 100.0 + 0.40 * di(team, "flussi"))), 3)


def descrivi(tid: str) -> list:
    """Gli effetti in parole, uno per riga."""
    fuori = []
    for k, v in TEC[tid]["effetti"].items():
        fuori.append(EFFETTI[k].format(round(v * 100.0 if k in PER_CENTO else v, 1)))
    return fuori


# ----------------------------------------------------------------- i cantieri
def cantieri(team) -> list:
    if team.cantieri is None:
        team.cantieri = []
    return team.cantieri


def cantiere_in(team, fac: str) -> dict | None:
    return next((c for c in cantieri(team) if c["fac"] == fac), None)


def d_inverno(gs) -> bool:
    return gs.round == 0 or gs.phase == "offseason" or gs.round >= len(gs.tracks)


def prezzo(team, tid: str) -> float:
    m = TEC[tid]
    return round(m["costo"] * (RINNOVO if tid in possedute(team) else 1.0), 2)


def puo_aprire(gs, team, fac: str) -> tuple:
    if cantiere_in(team, fac):
        return False, "Li' dentro c'e' gia' un cantiere."
    if len(cantieri(team)) >= APERTI:
        return False, f"Ci sono gia' {APERTI} cantieri aperti: prima se ne chiude uno."
    return True, ""


def puo_comprare(gs, team, tid: str) -> tuple:
    m, mie = TEC[tid], possedute(team)
    if m["costo"] == 0.0:
        return False, "C'e' da sempre."
    if tid in mie and mie[tid] <= NUOVA:
        return False, "E' ancora nuova."
    manca = [TEC[s]["label"] for s in m["serve"] if s not in mie]
    if manca:
        return False, "Prima serve: " + ", ".join(x.lower() for x in manca) + "."
    if float(team.facilities.get(m["fac"], 0.0)) < m["livello"]:
        return False, f"{C.FACILITIES[m['fac']]['label']}: serve il livello {m['livello']}."
    ok, why = puo_aprire(gs, team, m["fac"])
    if not ok:
        return False, why
    return economy.can_afford_capex(gs, team, prezzo(team, tid))


def compra(gs, team, tid: str) -> tuple:
    ok, why = puo_comprare(gs, team, tid)
    if not ok:
        return False, why
    m, costo = TEC[tid], prezzo(team, tid)
    team.add_expense(f"Tecnologia: {m['label']}", costo, in_cap=False, category="strutture",
                     capex=True)
    return True, _apri(gs, team, {"tipo": "tec", "id": tid, "fac": m["fac"],
                                  "nome": m["label"], "totali": m["gare"]})


def _apri(gs, team, c: dict) -> str:
    if d_inverno(gs):
        _chiudi(team, c)
        return f"{c['nome']}: lavori fatti durante la sosta, e' pronta."
    c["mancano"] = c["totali"]
    cantieri(team).append(c)
    return (f"{c['nome']}: cantiere aperto, pronto fra {c['totali']} gare. Intanto "
            f"{C.FACILITIES[c['fac']]['label'].lower()} lavora a ritmo ridotto.")


def _chiudi(team, c: dict) -> None:
    if c["tipo"] == "tec":
        possedute(team)[c["id"]] = 0.0
        return
    if team.facility_age is None:
        team.facility_age = {}
    team.facilities[c["fac"]] = min(99.0, float(team.facilities.get(c["fac"], 60.0)) + c["su"])
    team.facility_age[c["fac"]] = 0.0


def apri_livello(gs, team, fac: str, su: float) -> str:
    """Il cantiere di un potenziamento: lo stesso giro delle tecnologie."""
    return _apri(gs, team, {"tipo": "liv", "fac": fac, "su": su, "totali": GARE_LIVELLO,
                            "nome": C.FACILITIES[fac]["label"]})


def ritmo(team, fac: str) -> float:
    """Quanto rende adesso quella struttura, col cantiere che ha dentro o senza."""
    return CHIUSA if team.cantieri and cantiere_in(team, fac) else 1.0


def dopo_gara(gs) -> list:
    msgs = []
    for team in gs.teams.values():
        for c in list(cantieri(team)):
            c["mancano"] -= 1
            if c["mancano"] <= 0 or gs.round + 1 >= len(gs.tracks):
                cantieri(team).remove(c)
                _chiudi(team, c)
                if team.is_player:
                    msgs.append(f"Cantiere chiuso: {c['nome'].lower()}, da oggi si usa.")
    return msgs


def anno_nuovo(gs) -> None:
    for team in gs.teams.values():
        for c in list(cantieri(team)):
            cantieri(team).remove(c)
            _chiudi(team, c)
        mie = possedute(team)
        for k in mie:
            mie[k] = mie[k] + 1.0


# --------------------------------------------------------- chi non e' il giocatore
_PESI = {"aero": 40.0, "mecc": 36.0, "errore": 1.2, "analisi": 1.5, "raccolta": 1.5,
         "costo": 10.0, "affida": .16, "soste": .12, "assetto": .16, "motore": .22,
         "giovani": .8, "viaggi": 1.2, "flussi": .1, "svelto": .5}


def utilita(team, tid: str) -> float:
    """Quanto conviene, per milione speso."""
    m = TEC[tid]
    guadagno = 1.0 - freschezza(team, tid)
    return (sum(_PESI[k] * v for k, v in m["effetti"].items()) * guadagno
            * mani(team, tid) / max(0.5, prezzo(team, tid)))


def consiglio(gs, team, budget: float | None = None) -> str:
    """Quella che prenderebbe un direttore tecnico con quei soldi. "" se nessuna."""
    buone = [t for t in TEC if TEC[t]["costo"] > 0 and _adatta(team, t)
             and (budget is None or prezzo(team, t) <= budget) and puo_comprare(gs, team, t)[0]]
    return max(buone, key=lambda t: utilita(team, t), default="")


def ai_compra(gs, team, budget: float) -> float:
    """D'inverno: una o due tecnologie, con una parte del budget delle costruzioni.
    Torna quanto si e' speso."""
    speso, tetto = 0.0, 0.55 * budget
    for _ in range(2):
        t = consiglio(gs, team, tetto - speso)
        if not t:
            break
        costo = prezzo(team, t)
        ok, _msg = compra(gs, team, t)
        if not ok:
            break
        speso += costo
    return speso
