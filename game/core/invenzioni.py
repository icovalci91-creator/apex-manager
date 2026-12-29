"""Le invenzioni: le idee che stanno in quello che il regolamento non dice.

Un pacchetto fa meglio una cosa nota. Un'invenzione ne fa una che nessuno aveva
pensato: prende un principio - aria soffiata, un pezzo che cede sotto carico, due
assi che si parlano - e lo porta dove non c'era. I principi sono quelli della
storia vera; dove metterli e con cosa mischiarli lo decide chi disegna, e le
strade sono piu' di cinquecento.

Tre cose tengono in piedi il gioco. La stessa idea **non rende uguale su due
macchine**: dipende da come la monoposto e' nata, e a chi l'ha provata prima puo'
essere andata male senza che questo dica niente di noi. **Piu' si osa piu' si
rischia**: si puo' chiedere un parere alla federazione, che pero' da quel momento
sa, e con lei prima o poi lo sanno tutti. E **niente dura**: i rivali guardano,
copiano e protestano, la federazione a fine anno vieta quello che e' andato
troppo oltre, e quando la griglia corre troppo taglia il carico a tutti. Poi si
ricomincia, e chi lavora meglio lo ritrova prima.

I dadi escono dal seme della partita e non dal generatore: chi carica un
salvataggio di prima non si trova spostato nessun altro numero.
"""
from __future__ import annotations

import random
import zlib

from .. import config as C
from . import economy

# principio: (nome, come lo si dice dopo il pezzo, cosa fa, tratti a resa piena,
#             quanto e' grigio 0..1, quanto si vede da fuori 0..1, il precedente vero)
# I tratti sono quelli di model/concetti: punti per cento di carico e di
# resistenza, chili, delicatezza, e i domini del giro.
PRINCIPI = {
    "soffio": ("Aria soffiata", "con aria soffiata",
               "Aria presa altrove e sparata dove il flusso si sta staccando",
               {"carico": 1.7, "veloci": 1.0, "resistenza": .25, "delicato": .25}, .30, .55,
               "gli scarichi soffiati, fuori dalle regole dal 2012"),
    "stallo": ("Stallo comandato", "con lo stallo in rettilineo",
               "Un condotto stacca l'aria quando il carico non serve",
               {"resistenza": -2.4, "delicato": .15}, .42, .45,
               "l'F-duct della McLaren del 2010, vietato l'anno dopo"),
    "flette": ("Carbonio che cede", "con carbonio che cede",
               "Ferma ai controlli, in velocita' cambia forma",
               {"resistenza": -1.6, "carico": .5, "delicato": .3}, .46, .60,
               "le ali flessibili del 2024, frenate a colpi di direttive"),
    "massa": ("Massa in controfase", "con una massa mobile",
              "Un peso su una molla tiene fermo il muso quando la pista non lo e'",
              {"carico": 1.8, "lente": 1.4, "peso": 1.5}, .42, .15,
              "il mass damper della Renault, fermato a meta' 2006"),
    "lega": ("Assi che si parlano", "coi due assi collegati",
             "Quello che succede davanti lo sa anche il dietro",
             {"carico": 1.7, "medie": 1.0, "peso": .6}, .36, .15,
             "le sospensioni collegate fra davanti e dietro"),
    "doppio": ("Doppio piano", "a due piani",
               "Dove tutti hanno una superficie, due",
               {"carico": 2.7, "resistenza": 1.1}, .36, .75,
               "il doppio diffusore della Brawn del 2009, chiuso nel 2011"),
    "vortice": ("Vortici come sigillo", "coi vortici come sigillo",
                "L'aria che gira fa da minigonna senza toccare terra",
                {"carico": 1.5, "veloci": 1.2, "delicato": .2}, .16, .65,
                "le minigonne della Lotus, rifatte con l'aria"),
    "calore": ("Forma che cambia a caldo", "con forma diversa a caldo",
               "Regolare a freddo in verifica, un'altra cosa alla temperatura di gara",
               {"resistenza": -1.5, "carico": .4, "delicato": .45}, .40, .12,
               "il rapporto di compressione dei motori 2026, misurato anche a caldo da giugno"),
    "guida": ("Comando nascosto", "con un comando nascosto",
              "Un gesto del pilota sposta qualcosa che di solito sta fermo",
              {"carico": .9, "resistenza": -.8, "frenata": 1.4, "peso": .5}, .46, .85,
              "il DAS della Mercedes del 2020, vietato dal 2021"),
    "aspira": ("Aspirazione", "con la ventola",
               "Una ventola toglie aria da sotto, e la macchina si incolla a terra",
               {"carico": 4.6, "lente": 1.5, "peso": 5.0, "delicato": .7}, .88, .95,
               "la Brabham del 1978: una gara, una vittoria, fine"),
}

# Dove un principio sta di casa. Altrove si puo' lo stesso: nessuno l'ha mai
# fatto, di solito c'e' un motivo, e ogni tanto il motivo e' che nessuno ci ha
# pensato. Rende meno in media e sbaglia di piu', in tutte e due le direzioni.
DI_CASA = {
    "soffio": ("sidepods", "front_wing", "gearbox", "brakes"),
    "stallo": ("rear_wing", "front_wing", "active_aero", "chassis"),
    "flette": ("front_wing", "rear_wing", "floor", "active_aero"),
    "massa": ("chassis", "suspension", "gearbox"),
    "lega": ("suspension", "brakes", "active_aero"),
    "doppio": ("floor", "front_wing", "sidepods", "rear_wing"),
    "vortice": ("floor", "front_wing", "chassis", "sidepods"),
    "calore": ("cooling", "brakes", "floor", "sidepods"),
    "guida": ("suspension", "brakes", "active_aero", "front_wing"),
    "aspira": ("floor", "cooling"),
}

# quanto si osa: (nome, resa, quanto pesa il grigio, cosa vuol dire)
AUDACIA = {
    "righe": ("Dentro le righe", .72, .40, "Resta quello che nessuno puo' contestare"),
    "limite": ("Al limite", 1.0, 1.0, "Regolare, se lo si legge come lo leggiamo noi"),
    "oltre": ("Oltre", 1.28, 1.75, "Regolare finche' non ci guarda dentro qualcuno"),
}

IN_PISTA = 3               # quante se ne tengono in macchina insieme
IN_STUDIO = 2
IN_TUTTO = 5               # fra macchina, studio e magazzino
PROPOSTE = 3
OGNI = 7                   # ogni quante gare i tecnici portano idee nuove
GARE_STUDIO = 4
IMPARA = 0.13              # quanto matura un'idea a ogni gara corsa
MULTA, PUNTI = 0.46, 15    # quello che costo' alla Racing Point nel 2020
COPIA_DA = 0.50            # quanto dev'essere conosciuta perche' un altro la rifaccia
DIVIETI = 3                # d'inverno si scrivono poche righe, non un libro nuovo
RILETTURA = 5              # dopo, un divieto vecchio non lo si ritrova piu' nel testo
ANNI = 3                   # poi ce l'hanno tutti, e non e' piu' un vantaggio
PASSO_CORSA = 0.12         # quanto si preoccupa la federazione in un anno normale
TAGLIO = (4.0, 7.0)        # punti per cento di carico che toglie quando interviene
RIPRESA = 0.085            # quota del taglio che una squadra buona ritrova a ogni gara


def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


# ---------------------------------------------------------------------- stato
def mondo(gs) -> dict:
    if not gs.invenzioni:
        gs.invenzioni = {"bandi": [], "corsa": 0.0, "storia": [], "n": 0}
    return gs.invenzioni


def stato(gs, team) -> dict:
    if not team.invenzioni:
        team.invenzioni = {"idee": [], "proposte": [], "quando": -1, "auto": False,
                           "taglio": 0.0, "n": 0}
    return team.invenzioni


def fa_da_solo(gs, team) -> bool:
    from . import ruoli
    return ruoli.da_solo(gs, team) or team.auto_dev or stato(gs, team)["auto"]


def _data(gs) -> int:
    return gs.season * 100 + gs.round


def chiave(pr, part: str) -> str:
    return "+".join(sorted(pr)) + "@" + part


def nome(pr, part: str) -> str:
    """Come la si chiama in fabbrica."""
    return (C.CAR_PARTS[part]["label"] + " "
            + " e ".join(PRINCIPI[p][1] for p in pr))


def spiega(pr) -> str:
    return ". ".join(PRINCIPI[p][2] for p in pr) + "."


def inedita(pr, part: str) -> bool:
    return any(part not in DI_CASA[p] for p in pr)


def bandita(gs, pr, part: str) -> dict | None:
    """Il divieto che la copre: uno solo dei suoi principi su quel pezzo basta."""
    for b in mondo(gs)["bandi"]:
        if b["part"] == part and set(b["pr"]) <= set(pr):
            return b
    return None


# ------------------------------------------------------------- quanto vale
def grigio(pr, aud: str = "limite") -> float:
    """Quanto e' contestabile, 0..1, prima che qualcuno dica la sua."""
    base = max(PRINCIPI[p][4] for p in pr) + .10 * (len(pr) - 1)
    return min(.97, base * AUDACIA[aud][2])


def rischio(x: dict) -> float:
    """Lo stesso, dopo quello che la federazione ha gia' detto di questa."""
    return min(.97, grigio(x["pr"], x["aud"]) * {"si": .30, "muto": 1.0}.get(x["parere"], 1.0))


def calza(gs, team, pr, part: str) -> float:
    """Quanto rende su questa macchina: 1 e' tutto quello che promette, sotto lo
    zero toglie. E' la verita', e a schermo ci arriva solo la stima."""
    r = _dado("calza", gs.seed, gs.regulations.get("cycle_from", 0), team.id, chiave(pr, part))
    strana = inedita(pr, part)
    centro = .50 + (team.aero_strength - 76.0) / 90.0 - (.16 if strana else 0.0)
    return round(max(-.5, min(1.5, r.gauss(centro, .58 if strana else .40))), 3)


def stimata(gs, team, x: dict) -> float:
    """Quello che ne pensa chi la sta disegnando. Sbaglia sempre dalla stessa
    parte finche' non studia, e chi sa poco resta vicino alla media."""
    vera, largo = calza(gs, team, x["pr"], x["part"]), 1.0 - x["noto"]
    r = _dado("occhio", gs.seed, gs.regulations.get("cycle_from", 0), team.id,
              chiave(x["pr"], x["part"]))
    return round((vera + r.gauss(0.0, .45) * largo) * (1.0 - .5 * largo) + .20 * largo, 3)


def margine(x: dict) -> float:
    return round(.42 * (1.0 - x["noto"]), 3)


def tratti(pr, aud: str, resa: float) -> dict:
    """Cosa cambia in macchina. Quando un'idea non funziona si perde quello che
    prometteva; il peso e la fragilita' restano, che funzioni o no."""
    quota = AUDACIA[aud][1] * (1.0 if len(pr) == 1 else .70)
    fuori = {}
    for p in pr:
        for t, v in PRINCIPI[p][3].items():
            fuori[t] = fuori.get(t, 0.0) + v * quota * (1.0 if t in ("peso", "delicato") else resa)
    return fuori


def matura(x: dict) -> float:
    """Un'idea appena montata da' meno di meta': il resto lo si trova correndo."""
    return .45 + .55 * min(1.0, x["mat"])


def secondi(gs, tr: dict) -> float:
    """Quanto vale al giro sulle piste che restano (piu' = piu' veloci)."""
    from . import officina
    piste = officina._piste_che_restano(gs)
    tot = 0.0
    for t in piste:
        s = officina.sensibilita(gs, t)
        tot -= sum(s.get(k, 0.0) * v for k, v in tr.items() if k != "delicato")
    return tot / max(1, len(piste)) - officina.PREZZO_DELICATO * tr.get("delicato", 0.0)


def attesa(gs, team, x: dict) -> tuple:
    """(secondi al giro quando sara' matura, di quanto si puo' sbagliare)."""
    q = stimata(gs, team, x)
    v = secondi(gs, tratti(x["pr"], x["aud"], q))
    largo = abs(secondi(gs, tratti(x["pr"], x["aud"], q + margine(x))) - v)
    eta = .75 ** max(0, gs.season - x["anno"])
    return round(v * eta, 3), round(largo * eta, 3)


def monta(gs, team) -> None:
    """Mette addosso alla macchina quello che ha in pista oggi."""
    s = stato(gs, team)
    tot = {}
    for x in s["idee"]:
        if x["stato"] != "pista":
            continue
        q = calza(gs, team, x["pr"], x["part"]) * matura(x) * .75 ** max(0, gs.season - x["anno"])
        for t, v in tratti(x["pr"], x["aud"], q).items():
            tot[t] = tot.get(t, 0.0) + v
    if s["taglio"] > .02:
        tot["carico"] = tot.get("carico", 0.0) - s["taglio"]
    team.car.inventato = {k: round(v, 3) for k, v in tot.items() if abs(v) > .0005}


# ------------------------------------------------------------ le idee nuove
def _nuova(gs, team, pr, part: str, noto: float, **altro) -> dict:
    s = stato(gs, team)
    s["n"] += 1
    x = {"id": s["n"], "pr": sorted(pr), "part": part, "aud": "limite", "stato": "studio",
         "gare": GARE_STUDIO, "tot": GARE_STUDIO, "noto": round(noto, 3), "mat": 0.0,
         "visto": 0.0, "parere": "", "da": "", "anno": gs.season}
    x.update(altro)
    return x


def _noto_inizio(team) -> float:
    from . import development
    return round(.10 + .25 * development.lucidita(team), 3)


def libera(gs, team, pr, part: str) -> tuple:
    """Se su questa macchina, oggi, quest'idea si puo' cominciare."""
    from . import development
    s = stato(gs, team)
    if not pr or len(pr) > 2 or any(p not in PRINCIPI for p in pr) or part not in C.CAR_PARTS:
        return False, "Serve almeno un principio, e non piu' di due."
    if development.standard(gs, part):
        return False, "E' un pezzo di fornitura unica: non si tocca."
    b = bandita(gs, pr, part)
    if b:
        return False, f"Vietata dalla federazione nel {b['anno']}."
    if any(x["part"] == part for x in s["idee"]):
        return False, "Su quel pezzo c'e' gia' un'idea nostra."
    if len(s["idee"]) >= IN_TUTTO:
        return False, f"Ne seguiamo gia' {IN_TUTTO}: prima se ne butta una."
    return True, ""


def inventa(gs, team) -> list:
    """Quello che i tecnici portano sul tavolo stavolta. Un reparto forte porta
    idee che calzano piu' spesso, non idee che calzano sempre."""
    s = stato(gs, team)
    r = _dado("idee", gs.seed, gs.season, gs.round, team.id)
    voci, visti = [], set()
    for _ in range(40):
        if len(voci) >= PROPOSTE:
            break
        p = r.choices(list(PRINCIPI), [.12 if k == "aspira" else 1.0 for k in PRINCIPI])[0]
        part = r.choice(DI_CASA[p]) if r.random() < .72 else r.choice(list(C.CAR_PARTS))
        pr = [p]
        if r.random() < .34:
            altri = [k for k in PRINCIPI if k != p and k != "aspira"]
            vicini = [k for k in altri if part in DI_CASA[k]]
            pr.append(r.choice(vicini or altri))
        if part in visti or not libera(gs, team, pr, part)[0]:
            continue
        # le idee peggiori le scartano loro, per quello che riescono a capire
        x = _nuova(gs, team, pr, part, _noto_inizio(team))
        if stimata(gs, team, x) < .12 and r.random() < .8:
            continue
        visti.add(part)
        voci.append({"pr": x["pr"], "part": part})
    s["proposte"], s["quando"] = voci, _data(gs)
    return voci


def costo(gs, team, pr, part: str) -> float:
    base = 1.1 * C.CAR_PARTS[part]["cost"] ** .5 + .5 * (len(pr) - 1)
    return round(base + (.4 if inedita(pr, part) else 0.0) + (1.2 if "aspira" in pr else 0.0), 2)


def puo_studiare(gs, team, pr, part: str) -> tuple:
    ok, why = libera(gs, team, pr, part)
    if not ok:
        return False, why
    if sum(x["stato"] == "studio" for x in stato(gs, team)["idee"]) >= IN_STUDIO:
        return False, f"I tecnici ne seguono gia' {IN_STUDIO}: prima si chiude una di quelle."
    return economy.can_afford(team, costo(gs, team, pr, part), gs)


def studia(gs, team, pr, part: str, aud: str = "limite", da: str = "") -> tuple:
    ok, why = puo_studiare(gs, team, pr, part)
    if not ok:
        return False, why
    s = stato(gs, team)
    team.add_expense(f"Studio: {nome(pr, part).lower()}", costo(gs, team, pr, part), in_cap=True,
                     category="sviluppo")
    gare = GARE_STUDIO + (len(pr) - 1) + (1 if inedita(pr, part) else 0)
    # d'inverno il tempo c'e', e chi rifa' un'idea vista da altri parte avanti
    gare = max(1, gare - (2 if gs.round == 0 else 0) - (1 if da else 0))
    x = _nuova(gs, team, pr, part, _noto_inizio(team) + (.15 if da else 0.0),
               aud=aud if aud in AUDACIA else "limite", gare=gare, tot=gare, da=da)
    s["idee"].append(x)
    s["proposte"] = [v for v in s["proposte"] if v["part"] != part]
    return True, f"{nome(pr, part)}: i tecnici ci lavorano, pronta fra {gare} gare."


def trova(gs, team, iid: int) -> dict | None:
    return next((x for x in stato(gs, team)["idee"] if x["id"] == iid), None)


def cambia_audacia(gs, team, x: dict, aud: str) -> tuple:
    if x["stato"] == "pista":
        return False, "E' in macchina: prima la si smonta."
    if x["parere"] == "si" and AUDACIA[aud][2] > AUDACIA[x["aud"]][2]:
        x["parere"] = ""          # il parere valeva per quella di prima
    if x["parere"] == "no" and AUDACIA[aud][2] < AUDACIA[x["aud"]][2]:
        x["parere"] = ""
    x["aud"] = aud
    return True, AUDACIA[aud][3] + "."


# ---------------------------------------------------------- la federazione
def chiedi(gs, team, x: dict) -> tuple:
    """Il parere: si scrive alla federazione e si aspetta che risponda.

    Un si' toglie quasi tutto il rischio per quest'anno. Ma chi risponde a noi
    prima o poi risponde a tutti, e gli altri cominciano a chiedersi cos'e'."""
    if x["parere"]:
        return False, "Su questa versione hanno gia' risposto."
    r = _dado("parere", gs.seed, team.id, chiave(x["pr"], x["part"]), x["aud"], x["anno"])
    g, v = grigio(x["pr"], x["aud"]), r.random()
    x["parere"] = "no" if v < g * .75 else "muto" if v < g * .75 + .18 else "si"
    x["visto"] = round(min(1.0, x["visto"] + .22), 3)
    return True, {
        "si": "La federazione dice che va bene cosi'. Per quest'anno siamo coperti.",
        "muto": "La federazione non si sbilancia: decideranno i commissari, se qualcuno protesta.",
        "no": "La federazione dice di no: cosi' com'e' non passa. Si puo' rifare osando meno.",
    }[x["parere"]]


def _proibisci(gs, pr, part: str, chi: str, perche: str, quando: str) -> list:
    """Da adesso non si puo' piu', per nessuno."""
    m = mondo(gs)
    m["bandi"].append({"pr": sorted(pr), "part": part, "anno": gs.season, "chi": chi,
                       "perche": perche})
    m["storia"] = (m["storia"] + [{"anno": gs.season, "gara": gs.round, "tipo": "divieto",
                                   "testo": f"{nome(pr, part)}: {perche}."}])[-24:]
    persi = []
    for t in gs.teams.values():
        for x in list(stato(gs, t)["idee"]):
            if x["part"] == part and set(pr) <= set(x["pr"]):
                stato(gs, t)["idee"].remove(x)
                persi.append((t, x))
        monta(gs, t)
    gs.push(f"La federazione vieta {nome(pr, part).lower()}, {quando}.", "regole")
    return persi


def protesta(gs, chi, team, x: dict) -> tuple:
    """Un reclamo formale contro un'idea in pista. Torna (accolto, messaggio)."""
    r = _dado("reclamo", gs.seed, _data(gs), chi.id, team.id, x["id"])
    n = nome(x["pr"], x["part"]).lower()
    if r.random() < rischio(x) * .42:
        grave = x["aud"] == "oltre"
        testo = f"I commissari danno ragione alla {chi.short}: {n} della {team.short} e' irregolare."
        if grave:
            punti = min(float(PUNTI), team.points)
            team.points = round(team.points - punti, 2)
            team.add_expense("Multa per un pezzo irregolare", MULTA, in_cap=False,
                             category="sanzioni")
            team.reputation = max(1.0, team.reputation - .6)
            testo += f" Via {punti:.0f} punti e {MULTA:.2f} M$ di multa."
        gs.push(testo, "regole")
        _proibisci(gs, x["pr"], x["part"], team.short,
                   f"reclamo della {chi.short} contro la {team.short}", "da subito")
        return True, testo
    # chi ne esce pulito e' piu' tranquillo di prima, e adesso la vedono tutti
    x["parere"], x["visto"] = "si", round(min(1.0, x["visto"] + .25), 3)
    chi.reputation = max(1.0, chi.reputation - .20)
    testo = f"Reclamo della {chi.short} respinto: {n} della {team.short} e' regolare."
    gs.push(testo, "regole")
    return False, testo


def reclama(gs, chi, team, x: dict) -> tuple:
    """Lo stesso, chiesto da chi gioca: la tassa di reclamo e una volta per gara."""
    s = stato(gs, chi)
    if s.get("reclamo") == _data(gs):
        return False, "Un reclamo per gara: quello di oggi l'abbiamo fatto."
    if x["parere"] == "si":
        return False, "La federazione l'ha gia' guardata e per lei va bene."
    ok, why = economy.can_afford(chi, .05, gs, check_cap=False)
    if not ok:
        return False, why
    chi.add_expense("Tassa di reclamo", .05, in_cap=False, category="sanzioni")
    s["reclamo"] = _data(gs)
    return True, protesta(gs, chi, team, x)[1]


def preoccupazione(gs) -> float:
    """Quanto manca al prossimo taglio di carico: 1 vuol dire che arriva."""
    return min(1.0, float(mondo(gs)["corsa"]))


# ------------------------------------------------------------- in macchina
def accendi(gs, team, x: dict) -> tuple:
    s = stato(gs, team)
    if x["stato"] != "pronta":
        return False, "Non e' ancora pronta."
    if x["parere"] == "no":
        return False, "La federazione ha detto di no: va rifatta osando meno."
    if sum(y["stato"] == "pista" for y in s["idee"]) >= IN_PISTA:
        return False, f"In macchina ne stanno {IN_PISTA}: prima se ne toglie una."
    x["stato"] = "pista"
    monta(gs, team)
    return True, f"{nome(x['pr'], x['part'])}: dalla prossima gara e' in macchina."


def spegni(gs, team, x: dict) -> tuple:
    if x["stato"] != "pista":
        return False, "Non e' in macchina."
    x["stato"] = "pronta"
    monta(gs, team)
    return True, f"{nome(x['pr'], x['part'])}: smontata, resta in magazzino."


def butta(gs, team, x: dict) -> tuple:
    stato(gs, team)["idee"].remove(x)
    monta(gs, team)
    return True, f"{nome(x['pr'], x['part'])}: idea lasciata perdere."


def viste(gs, team) -> list:
    """Le invenzioni degli altri che abbiamo riconosciuto: (squadra, idea)."""
    from . import osservazione
    fuori = []
    for t in gs.teams.values():
        if t is team:
            continue
        k = osservazione.conoscenza(team, t)
        for x in stato(gs, t)["idee"]:
            if x["stato"] == "pista" and .35 * k + x["visto"] >= COPIA_DA:
                fuori.append((t, x))
    return fuori


# ------------------------------------------------------------ dopo ogni gara
def dopo_gara(gs) -> list:
    msgs = []
    n = len(gs.tracks)
    for team in gs.teams.values():
        s = stato(gs, team)
        nostro = team.is_player
        for x in s["idee"]:
            if x["stato"] == "studio":
                x["gare"] -= 1
                x["noto"] = round(min(.85, x["noto"] + (.80 - x["noto"]) * .30), 3)
                if x["gare"] <= 0:
                    x["stato"] = "pronta"
                    if nostro:
                        v, m = attesa(gs, team, x)
                        msgs.append(f"{nome(x['pr'], x['part'])}: pronta. Al banco vale "
                                    f"{v:+.2f} s al giro, piu' o meno {m:.2f}.")
            elif x["stato"] == "pista":
                x["mat"] = round(min(1.0, x["mat"] + IMPARA * (.7 + .6 * _bravura(team))), 3)
                x["noto"] = round(min(.98, x["noto"] + (1.0 - x["noto"]) * .30), 3)
                occhi = max(PRINCIPI[p][5] for p in x["pr"])
                x["visto"] = round(min(1.0, x["visto"] + .03 + .10 * occhi), 3)
        # il carico tolto dalla federazione si ritrova lavorando
        if s["taglio"] > 0:
            s["taglio"] = round(s["taglio"] * (1.0 - RIPRESA * (.55 + .9 * _bravura(team))), 3)
            if s["taglio"] < .05:
                s["taglio"] = 0.0
    msgs += _reclami(gs)
    for team in gs.teams.values():
        if gs.round + 1 < n - 2 and _data(gs) - stato(gs, team)["quando"] >= OGNI:
            inventa(gs, team)
            if team.is_player and stato(gs, team)["proposte"] and not fa_da_solo(gs, team):
                msgs.append("I tecnici hanno idee nuove da farti vedere, nella pagina Invenzioni.")
        if fa_da_solo(gs, team):
            msgs += _da_solo(gs, team)
        monta(gs, team)
    return msgs


def _bravura(team) -> float:
    return max(0.0, min(1.0, (team.aero_strength - 55.0) / 40.0))


def _reclami(gs) -> list:
    """Chi perde da una cosa che non capisce, protesta."""
    r = _dado("proteste", gs.seed, _data(gs))
    for team in list(gs.teams.values()):
        for x in list(stato(gs, team)["idee"]):
            if x["stato"] != "pista" or x["parere"] == "si" or x["visto"] < .30:
                continue
            if r.random() > .02 + .13 * rischio(x):
                continue
            # protesta chi le sta dietro da vicino, non chi e' in un altro campionato
            # e non noi: i nostri reclami li decide chi guida
            pos = gs.position_of(team.id)
            vicini = [t for t in gs.teams.values() if t is not team and not t.is_player
                      and t.parent_team != team.id and team.parent_team != t.id
                      and abs(gs.position_of(t.id) - pos) <= 3]
            if vicini:
                protesta(gs, r.choice(vicini), team, x)
                break
    return []


def _da_solo(gs, team) -> list:
    """Il reparto: sceglie, chiede il parere quando non e' sicuro, monta e smonta."""
    from . import development
    s, msgs = stato(gs, team), []
    r = _dado("reparto", gs.seed, _data(gs), team.id)
    # quanto osa: chi e' dietro ha meno da perdere
    pos = gs.position_of(team.id) / max(1, len(gs.teams))
    coraggio = _dado("coraggio", gs.seed, team.id).random() * .6 + .4 * pos
    for x in list(s["idee"]):
        v = attesa(gs, team, x)[0]
        if x["stato"] == "pista" and x["mat"] > .30 and v < -.01:
            msgs.append(butta(gs, team, x)[1])
        elif x["stato"] == "pronta":
            if not x["parere"] and rischio(x) > .30 + .45 * coraggio:
                chiedi(gs, team, x)
            if x["parere"] == "no":
                if x["aud"] == "righe":
                    msgs.append(butta(gs, team, x)[1])
                    continue
                cambia_audacia(gs, team, x, "righe" if x["aud"] == "limite" else "limite")
            elif v > .015:
                ok, m = accendi(gs, team, x)
                if ok:
                    msgs.append(m)
            else:
                msgs.append(butta(gs, team, x)[1])
    avanza = development.budget_headroom(gs, team)
    if (sum(x["stato"] == "studio" for x in s["idee"]) or len(s["idee"]) >= IN_PISTA
            or avanza < .45 or economy.room_left(gs, team) < 5.0
            or gs.round + 1 > len(gs.tracks) - 5 or r.random() > .22):
        return msgs if team.is_player else []
    voci = [(v["pr"], v["part"], "") for v in s["proposte"]]
    voci += [(x["pr"], x["part"], t.id) for t, x in viste(gs, team) if r.random() < .5]
    aud = "oltre" if coraggio > .78 else "limite" if coraggio > .30 else "righe"
    migliore, scelta = .035, None
    for pr, part, da in voci:
        if not puo_studiare(gs, team, pr, part)[0]:
            continue
        prova = {"pr": pr, "part": part, "aud": aud, "noto": _noto_inizio(team),
                 "anno": gs.season}
        v = attesa(gs, team, prova)[0] * (1.0 - .7 * grigio(pr, aud))
        if v > migliore:
            migliore, scelta = v, (pr, part, da)
    if scelta:
        msgs.append(studia(gs, team, scelta[0], scelta[1], aud, scelta[2])[1])
    return msgs if team.is_player else []


# ------------------------------------------------------------- l'anno nuovo
def anno_nuovo(gs, ciclo_nuovo: bool = False) -> list:
    """La federazione d'inverno rilegge tutto. Si chiama ad anno gia' chiuso, e
    quello che decide vale dalla stagione che comincia."""
    msgs, m = [], mondo(gs)
    if ciclo_nuovo:
        # con macchine tutte nuove le idee di prima non ci stanno piu', e quello
        # che era vietato torna una pagina bianca
        for t in gs.teams.values():
            s = stato(gs, t)
            s.update(idee=[], proposte=[], quando=-1, taglio=0.0)
            monta(gs, t)
        m["bandi"], m["corsa"] = [], 0.0
        msgs.append("Regolamento nuovo: le invenzioni ripartono da un foglio bianco, "
                    "e i vecchi divieti decadono.")
        return msgs
    m["bandi"] = [b for b in m["bandi"] if gs.season + 1 - b["anno"] <= RILETTURA]
    r = _dado("inverno", gs.seed, gs.season)
    gruppi = {}
    for t in gs.teams.values():
        for x in stato(gs, t)["idee"]:
            if x["stato"] == "pista":
                gruppi.setdefault(chiave(x["pr"], x["part"]), []).append((t, x))
    guadagno, allarme = 0.0, []
    for k in sorted(gruppi):
        voci = gruppi[k]
        pr, part = voci[0][1]["pr"], voci[0][1]["part"]
        vale = max(secondi(gs, tratti(pr, x["aud"], calza(gs, t, pr, part) * matura(x)))
                   for t, x in voci)
        guadagno += max(0.0, vale) * len(voci) / len(gs.teams)
        g = max(grigio(pr, x["aud"]) for _t, x in voci)
        # se ne accorgono quando vale tanto, quando e' tirata, quando ce l'hanno in molti
        if r.random() < min(.90, .55 * g + .05 * len(voci) + .7 * max(0.0, vale) - .10):
            allarme.append((round(g + vale + .05 * len(voci), 4), k, voci))
    for _q, k, voci in sorted(allarme, key=lambda v: (-v[0], v[1]))[:DIVIETI]:
        pr, part = voci[0][1]["pr"], voci[0][1]["part"]
        nostra = any(t.is_player for t, _x in voci)
        _proibisci(gs, pr, part, ", ".join(t.short for t, _x in voci),
                   "vietata a fine stagione", f"dal {gs.season + 1}")
        msgs.append(f"La federazione vieta {nome(pr, part).lower()} dal {gs.season + 1}"
                    + (": la nostra va smontata." if nostra else "."))
    for t in gs.teams.values():
        s = stato(gs, t)
        # la macchina e' nuova: quello che si sapeva vale in parte
        s["idee"] = [x for x in s["idee"] if gs.season + 1 - x["anno"] < ANNI]
        for x in s["idee"]:
            x["mat"], x["parere"] = round(x["mat"] * .7, 3), ""
            if x["stato"] == "studio":
                x["gare"] = max(1, x["gare"] - 2)
        s.update(proposte=[], quando=-1)
    # quanto si e' corso piu' forte: le idee si sommano al lavoro normale
    m["corsa"] = round(m["corsa"] + PASSO_CORSA + .6 * guadagno, 3)
    if m["corsa"] >= 1.0 and not gs.regulations.get("pending_cycle"):
        q = round(r.uniform(*TAGLIO), 1)
        m["corsa"] = 0.0
        m["storia"] = (m["storia"] + [{"anno": gs.season + 1, "gara": 0, "tipo": "taglio",
                                       "testo": f"Fondo e diffusore ridotti: {q:.0f}% di carico "
                                                f"in meno per tutti."}])[-24:]
        for t in gs.teams.values():
            stato(gs, t)["taglio"] = q
        msgs.append(f"Le macchine corrono troppo: dal {gs.season + 1} la federazione riduce "
                    f"fondo e diffusore, {q:.0f}% di carico in meno per tutti. Chi lavora "
                    f"meglio lo ritrova prima.")
        gs.push(msgs[-1], "regole")
    for t in gs.teams.values():
        monta(gs, t)
    return msgs


def si_comincia(gs) -> None:
    """A stagione nuova aperta i tecnici arrivano con le idee dell'inverno."""
    for t in gs.teams.values():
        s = stato(gs, t)
        if s["quando"] < gs.season * 100:
            inventa(gs, t)
        if fa_da_solo(gs, t):
            _da_solo(gs, t)
        monta(gs, t)
