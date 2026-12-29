"""Chi sei dentro la squadra: il proprietario, il team principal, o tutti e due.

Non e' un'etichetta. Il proprietario mette i soldi, sceglie le persone e dice
dove vuole arrivare; il team principal decide la macchina, i piloti in pista e
la strategia, e risponde del risultato. Chi fa solo il primo assiste alle
riunioni e viene a sapere le decisioni gia' prese, col loro perche'. Chi fa solo
il secondo ha un proprietario sopra, un obiettivo da centrare, e se la fiducia
finisce viene mandato via.

Il proprietario puo' sempre imporsi, ma non gratis: ogni volta il team principal
perde autorita', e la responsabilita' di quello che succede passa a lui.
"""
from __future__ import annotations

from .. import config as C

RUOLI = {
    "entrambi": ("Tutti e due", "Decidi tutto, e rispondi di tutto"),
    "proprietario": ("Proprietario", "Fanno tutto il team principal e i suoi, tu li scegli"),
    "principal": ("Team principal", "Decidi tu coi responsabili, e rispondi al proprietario"),
}
PREDEFINITO = "entrambi"

# Di chi e' ogni pagina. Quelle che non ci sono sono di tutti e due.
AREE = {
    "tavolo": "principal", "invenzioni": "principal", "car": "principal", "officina": "principal",
    "dev": "principal", "powerunit": "principal", "engineers": "principal",
    "testing": "principal", "rivali": "principal", "gara": "principal",
    "finance": "proprietario", "facilities": "proprietario",
    "workforce": "proprietario", "formulae": "proprietario", "wec": "proprietario",
    "officine": "proprietario", "prototipo": "proprietario", "squadre": "proprietario",
}
AVVISO = 34.0            # sotto, il proprietario comincia a parlare chiaro
FINE = 16.0              # sotto, si cambia team principal
GARE_MINIME = 6          # nessuno manda via qualcuno dopo due domeniche


def nome(ruolo: str) -> str:
    return RUOLI.get(ruolo, RUOLI[PREDEFINITO])[0]


def prossimo(ruolo: str) -> str:
    giro = list(RUOLI)
    return giro[(giro.index(ruolo) + 1) % len(giro)] if ruolo in giro else PREDEFINITO


def decide(gs, area: str) -> bool:
    """Se questa cosa la decide chi gioca."""
    return gs.ruolo == "entrambi" or AREE.get(area, gs.ruolo) == gs.ruolo


def solo_principal(gs) -> bool:
    return gs.ruolo == "principal"


def solo_proprietario(gs) -> bool:
    return gs.ruolo == "proprietario"


def gestita(gs, team) -> bool:
    """La societa' la manda avanti qualcun altro: soldi, sponsor, strutture.

    Un proprietario con un team principal di cui si fida non firma ogni foglio:
    finche' il mandato e' pieno ci pensano lui e i responsabili."""
    return (not team.is_player or solo_principal(gs)
            or (solo_proprietario(gs) and gs.mandato))


def da_solo(gs, team) -> bool:
    """Il lavoro sportivo lo decide chi ci lavora, senza aspettare chi gioca."""
    return not team.is_player or solo_proprietario(gs)


def capo(team) -> str:
    s = team.role("team_principal")
    return s.name if s else "il team principal"


def chi_decide(gs, area: str) -> str:
    if AREE.get(area) == "proprietario":
        return "Lo decide il proprietario"
    return f"Lo decide {capo(gs.player)}"


# ------------------------------------------------------------------- l'accordo
def _attesa(gs, team) -> int:
    ordine = sorted(gs.teams.values(), key=lambda t: -t.car.rating)
    return ordine.index(team) + 1


def obiettivo_giusto(gs, team) -> int:
    """Dove un proprietario ragionevole vuole vedere questa squadra a fine anno."""
    from . import proprieta
    vorrebbe = _attesa(gs, team) - (proprieta.numeri(team)["ambizione"] - 5) / 4.0
    if team.last_position and gs.season > team.entry_season:
        vorrebbe = 0.7 * vorrebbe + 0.3 * team.last_position
    return max(1, min(len(gs.teams), int(round(vorrebbe))))


def accordo(gs) -> dict:
    if not gs.accordo:
        gs.accordo = {"obiettivo": obiettivo_giusto(gs, gs.player), "fiducia": 60.0,
                      "stagione": gs.season, "avvisato": False, "esonerato": False,
                      "chiesto": -1, "parlato": -1}
    return gs.accordo


def imposta(gs, ruolo: str) -> tuple:
    """Cambia ruolo. Si puo' solo prima che la stagione cominci."""
    if ruolo not in RUOLI:
        return False, "Ruolo sconosciuto."
    ok, why = puo_cambiare(gs, ruolo)
    if not ok:
        return False, why
    vecchio, gs.ruolo = gs.ruolo, ruolo
    gs.accordo = {}
    accordo(gs)
    applica(gs, vecchio)
    return True, f"Da adesso sei: {nome(ruolo).lower()}."


def puo_cambiare(gs, ruolo: str) -> tuple:
    if ruolo == "proprietario":
        from . import passaggio
        if passaggio.sono_io(gs.player):
            return False, "Prima serve qualcuno all'altezza a cui lasciare il posto."
    if gs.round > 0 or gs.weekend is not None or gs.phase == "offseason":
        return False, "Il ruolo si cambia fra una stagione e l'altra, prima della prima gara."
    if ruolo == "principal" and getattr(gs, "founding", None) \
            and gs.founding.get("id", gs.player_team) == gs.player_team:
        return False, "Questa scuderia l'hai fondata tu: il proprietario sei tu."
    return True, ""


def applica(gs, vecchio: str = "") -> None:
    """Quello che non e' di chi gioca lo fa il reparto da solo.

    E quando il proprietario si siede al muretto le deleghe tornano indietro:
    da quel giorno decide lui, coi suoi responsabili che gli danno il parere."""
    t = gs.player
    if solo_proprietario(gs):
        t.auto_dev = t.auto_setup = t.officina_auto = True
        t.contratti_auto = t.vivaio_auto = True
    elif vecchio == "proprietario":
        t.auto_dev = t.officina_auto = t.tavolo_auto = t.settimana_auto = False


def frase_obiettivo(posto: int) -> str:
    return ("vincere il mondiale" if posto == 1 else f"nei primi {posto} del mondiale"
            if posto <= 5 else f"almeno {posto}esimi")


def sposta_obiettivo(gs, verso: int) -> tuple:
    """Il proprietario cambia quello che chiede. Alzarlo costa fiducia, dopo."""
    if not decide(gs, "finance"):
        return False, "L'obiettivo lo decide il proprietario."
    a = accordo(gs)
    if verso < 0 and a.get("tetto") and a["obiettivo"] <= a["tetto"]:
        return False, "Gli hai promesso un obiettivo onesto: quest'anno resta questo."
    a["obiettivo"] = max(1, min(len(gs.teams), a["obiettivo"] + verso))
    return True, f"Obiettivo della stagione: {frase_obiettivo(a['obiettivo'])}."


def parla(gs) -> tuple:
    """Una chiacchierata a quattr'occhi: rimette in piedi un po' di autorita'."""
    a, t = accordo(gs), gs.player
    if a["parlato"] == gs.round:
        return False, "Vi siete gia' parlati questa settimana."
    a["parlato"] = gs.round
    if solo_principal(gs):
        # dal proprietario ci si va con dei risultati in mano, o con una scusa buona
        from . import tavolo
        bene, tot = tavolo.riuscite(t)
        su = 2.5 if tot and bene * 2 >= tot else -1.0
        a["fiducia"] = max(0.0, min(100.0, a["fiducia"] + su))
        return True, ("Ha apprezzato che ci sia andato tu, e i numeri ti danno ragione."
                      if su > 0 else "Ti ha ascoltato, ma voleva risultati e non parole.")
    t.autorita = round(min(100.0, t.autorita + 5.0), 2)
    return True, f"{capo(t)} esce dal tuo ufficio piu' tranquillo: sa di averti alle spalle."


def dopo_gara(gs) -> list:
    """Il proprietario guarda la classifica e tira le somme."""
    if gs.ruolo == "entrambi":
        return []
    from . import proprieta, tavolo
    a, t = accordo(gs), gs.player
    posto = gs.position_of(t.id)
    fretta = 1.35 - 0.075 * proprieta.numeri(t)["pazienza"]
    scarto = a["obiettivo"] - posto                    # sopra lo zero si va meglio
    # a inizio anno la classifica non vuol dire niente, e lo sa anche lui
    quota = min(1.0, (gs.round + 1) / 8.0)
    passo = (1.1 + 0.9 * min(3, scarto) if scarto >= 0 else 1.5 * max(-4, scarto) * fretta)
    bene, tot = tavolo.riuscite(t)
    if tot >= 3:
        passo += 1.2 * (bene / tot - 0.5)
    a["fiducia"] = round(max(0.0, min(100.0, a["fiducia"] + passo * quota
                                      + 0.02 * (60.0 - a["fiducia"]))), 2)
    if not solo_principal(gs):
        return []
    if a["fiducia"] < FINE and gs.round + 1 >= GARE_MINIME:
        a["esonerato"] = True
        return ["Il proprietario ha deciso di cambiare team principal."]
    if a["fiducia"] < AVVISO and not a["avvisato"]:
        a["avvisato"] = True
        return [f"Il proprietario ti ha chiamato: l'accordo era "
                f"{frase_obiettivo(a['obiettivo'])}, e cosi' non ci si arriva."]
    if a["fiducia"] > AVVISO + 12:
        a["avvisato"] = False
    return []


def stagione_nuova(gs) -> list:
    """Accordo nuovo, con quello che si e' costruito l'anno prima."""
    a = accordo(gs)
    msgs = []
    if gs.ruolo != "entrambi":
        centrato = gs.player.last_position <= a["obiettivo"]
        fiducia = a["fiducia"] + (12.0 if centrato else -10.0)
        if solo_principal(gs):
            if not centrato and fiducia < FINE + 6.0:
                a["esonerato"] = True
                msgs.append("Obiettivo mancato: il proprietario cambia team principal.")
            else:
                msgs.append("Obiettivo centrato: il proprietario e' dalla tua parte."
                            if centrato else
                            "Obiettivo mancato: il prossimo anno si riparte con meno credito.")
        a["fiducia"] = max(10.0, min(100.0, 0.75 * fiducia + 0.25 * 60.0))
    if not solo_principal(gs):
        from . import passaggio
        msgs += passaggio.fine_stagione(gs, gs.player.last_position <= a["obiettivo"])
    a.pop("tetto", None)
    a.update(obiettivo=obiettivo_giusto(gs, gs.player), stagione=gs.season,
             avvisato=False, chiesto=-1, parlato=-1)
    applica(gs)
    return msgs


# ------------------------------------------------------------ chiedere al capo
def chiedi_struttura(gs, key: str) -> tuple:
    """Il team principal va dal proprietario a chiedere un investimento."""
    from . import economy, facilities, proprieta
    a, t = accordo(gs), gs.player
    if a["chiesto"] >= 0 and gs.round - a["chiesto"] < 5:
        return False, "Ci sei andato da poco: ripresentarsi subito non aiuta."
    prezzo = (facilities.cost(t.facilities.get(key, 60.0), C.FACILITIES[key]["cost"])
              if facilities.is_built(t, key) else facilities.build_cost(key))
    a["chiesto"] = gs.round
    n = proprieta.numeri(t)
    # chi guarda lontano dice di si' piu' facilmente, chi non si fida quasi mai
    voglia = 0.55 * a["fiducia"] / 100.0 + 0.06 * n["visione"]
    resta = t.cash - prezzo - 0.4 * economy.reserve_of(gs, t)
    if voglia < 0.62:
        return False, "Ha detto di no: prima vuole vedere i risultati."
    if resta < 0:
        return False, "Ha detto che l'idea e' buona, ma quest'anno i soldi non ci sono."
    ok, msg = facilities.upgrade(gs, t, key)
    if ok:
        a["fiducia"] = max(0.0, a["fiducia"] - 4.0)
        msg = "Ha detto di si'. " + msg
    return ok, msg


# ----------------------------------------------------------- cambiare squadra
def offerte(gs, quante: int = 3) -> list:
    """Chi ti prenderebbe adesso: di solito qualcuno che sta messo peggio."""
    nostra = gs.player
    ordine = sorted((t for t in gs.teams.values() if t is not nostra),
                    key=lambda t: abs(t.reputation - (nostra.reputation - 18.0)))
    return ordine[:quante]


def cambia_squadra(gs, tid: str) -> str:
    """Si svuota l'ufficio e si ricomincia altrove, con la stessa griglia."""
    vecchia, nuova = gs.player, gs.teams[tid]
    if nuova is vecchia:
        return ""
    vecchia.is_player, nuova.is_player = False, True
    # i colloqui fatti da proprietario non servono piu': adesso si guida e basta
    gs.ricerca = {}
    gs.player_team = tid
    gs.player_is_constructor = bool(nuova.works)
    # il reparto motori ancora da finire resta a chi lo stava pagando, e chi
    # non e' piu' del giocatore non lo porta avanti: si chiude li'
    gs.pu_program = {}
    vecchia.pu_building = False
    vecchia.inverno_aperto = False
    for campo in ("auto_dev", "officina_auto", "auto_setup", "vivaio_auto",
                  "contratti_auto", "tavolo_auto", "settimana_auto"):
        setattr(nuova, campo, bool(getattr(vecchia, campo)))
    gs.weekend = None
    gs.analisi = None
    gs.accordo = {}
    accordo(gs)
    applica(gs)
    from . import setup
    setup.new_weekend(gs)
    msg = f"Da oggi guidi la {nuova.name}. Obiettivo: {frase_obiettivo(gs.accordo['obiettivo'])}."
    gs.push(msg, "team")
    return msg


# ------------------------------------------------ quello che ti raccontano
def raccontata(gs, vera: float) -> float:
    """Quanto si capiscono due persone, per come lo racconta il team principal.

    Chi comanda di solito i problemi li addolcisce, e li addolcisce di piu' chi
    si sente poco sicuro del posto. Andando in riunione si vede com'e' davvero.
    """
    if not solo_proprietario(gs) or presente(gs):
        return vera
    paura = max(0.0, (75.0 - accordo(gs)["fiducia"]) / 75.0)
    return vera + max(0.0, 68.0 - vera) * (0.35 + 0.45 * paura)


def presente(gs) -> bool:
    from . import tavolo
    st = tavolo.stato(gs.player)
    fresche = [q for q in st["attese"] if not q["passate"]]
    return bool(fresche and fresche[-1]["presente"])


def al_massimo(gs, team) -> list:
    """Le quattro cose che servono ai tecnici per lavorare bene: (cosa, 0..1, parole)."""
    from . import development, facilities, intesa
    aut = team.autorita / 100.0
    chiavi = [k for k in ("windtunnel", "cfd", "simulator", "factory", "design_office")]
    livello = sum(float(team.facilities.get(k, 60.0)) for k in chiavi) / len(chiavi)
    vecchie = [k for k in chiavi
               if facilities.age_of(team, k) > facilities.GRACE_SEASONS + 2]
    aperti = len(team.dev_projects) + sum(1 for t in team.spec_trials
                                          if t.state == "affinamento")
    mani = max(0.0, min(1.0, (development.mani_libere(team) - 0.70) / 1.05))
    q = intesa.media(team)
    return [
        ("Autonomia", aut, "piena, nessuno li scavalca" if aut > 0.66 else
         "a meta': si sentono controllati" if aut > 0.42 else "poca: decidono altri per loro"),
        ("Strumenti", livello / 100.0,
         f"{C.FACILITIES[vecchie[0]]['label'].lower()} da rifare" if vecchie else
         "di prima fila" if livello > 82 else "buoni" if livello > 66 else "indietro"),
        ("Carico di lavoro", 0.25 + 0.75 * mani,
         f"{aperti} progetti aperti su 3" if aperti else "nessun progetto aperto"),
        ("Intesa", q / 100.0, intesa.parola(q)),
        ("Rendimento", max(0.0, min(1.0, 0.5 + (intesa.resa(team) - 1.0) * 6.0)),
         f"{intesa.resa(team) * 100:.0f}% di una squadra normale"),
    ]
