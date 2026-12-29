"""Il tavolo tecnico: quando due reparti vogliono due macchine diverse.

Chi fa il motore vuole radiatori grandi, chi fa l'aria vuole pance strette, e
hanno ragione tutti e due. Ogni due o tre gare una di queste questioni arriva
sul tavolo e qualcuno deve decidere. Si puo' dare ragione all'uno, all'altro,
metterli nella stessa stanza finche' ne escono con un disegno solo, o lasciare
che scelga il direttore tecnico.

Chi avesse ragione davvero lo si sa tre gare dopo, dalla pista. Per le questioni
di disegno la verita' e' la strada della macchina (`officina.strada`), quella
che nessuno conosce finche' non ha letto abbastanza dati: e' il motivo per cui
raccoglierli serve anche a litigare meno.

Le squadre del computer passano da qui con le stesse regole.
"""
from __future__ import annotations

import random
import zlib

from .. import config as C
from ..model import concetti as DIS
from . import intesa

# a e b sono i ruoli delle due parti; `asse` la scelta di disegno che c'e' in
# mezzo e `verso` da che parte la vuole il primo. `solo` dice a chi puo'
# capitare: chi si fa il motore, chi lo compra, o tutti.
CONFLITTI = {
    "radiatori": {
        "titolo": "Motore e aria non ci stanno", "solo": "casa",
        "a": "head_of_powertrain", "b": "head_of_aero",
        "asse": "cooling.superficie", "verso": 1.0, "integra": True,
        "testo": "Il motore nuovo rende di piu' ma scalda di piu'. Chi fa "
                 "l'aerodinamica vuole le fiancate strette. In casa facciamo tutti e "
                 "due: la decisione e' nostra.",
        "va": "Datemi aria. Con questi radiatori, quando fa caldo, dobbiamo girare al "
              "minimo.",
        "vb": "Ogni centimetro di radiatore lo paga il fondo. Trovate un'altra strada.",
        "ra": "Radiatori piu' grandi", "rb": "Radiatori piccoli, fiancate strette"},
    "retrotreno": {
        "titolo": "Di chi e' lo spazio dietro", "solo": "casa",
        "a": "head_of_powertrain", "b": "head_of_aero",
        "asse": "gearbox.scatola", "verso": 1.0, "integra": True,
        "testo": "Il cambio e il motore si attaccano nello stesso punto da cui il "
                 "diffusore prende aria. Chi li fa lavora a due scrivanie di distanza, e "
                 "su questo non si parla da una settimana.",
        "va": "Una scatola cosi' stretta mi rompe gli attacchi. Fatela respirare.",
        "vb": "Li' dietro c'e' il diffusore. Se la scatola cresce, il diffusore sparisce.",
        "ra": "Scatola comoda", "rb": "Scatola stretta"},
    "ingombri": {
        "titolo": "Il motore arriva gia' fatto", "solo": "cliente",
        "a": "chief_designer", "b": "head_of_aero",
        "asse": "sidepods.ingombro", "verso": 1.0,
        "testo": "Gli ingombri del motore li ha decisi chi ce lo vende. Attorno a quelle "
                 "misure bisogna chiudere la macchina, e i modi sono due.",
        "va": "Le misure sono quelle. Se stringo ancora, i radiatori non entrano.",
        "vb": "Se la chiudiamo larga corriamo con un camion. Stringete.",
        "ra": "Fiancate larghe", "rb": "Fiancate strette"},
    "peso": {
        "titolo": "Un telaio leggero o uno che dura", "solo": "",
        "a": "chief_mechanic", "b": "chief_designer",
        "asse": "chassis.struttura", "verso": 1.0,
        "testo": "Il telaio nuovo si puo' alleggerire, ma flette di piu'. Chi lo monta "
                 "ogni venerdi' ha visto cosa succede ai telai che flettono.",
        "va": "L'ultimo cosi' leggero l'ho rifatto tre volte. Tenetelo rigido.",
        "vb": "Sono chili che ci portiamo dietro a ogni giro. Togliamoli.",
        "ra": "Telaio rigido", "rb": "Telaio leggero"},
    "altezza": {
        "titolo": "Quanto bassa deve stare la macchina", "solo": "",
        "a": "performance_engineer", "b": "head_of_aero",
        "asse": "floor.altezza", "verso": 1.0,
        "testo": "In galleria il fondo rende di piu' tenendolo basso. In pista, sui "
                 "cordoli e nelle lente, la macchina bassa tocca.",
        "va": "I piloti non riescono a usarla. Alziamola e la guidano davvero.",
        "vb": "Alzarla vuol dire buttare via meta' del lavoro sul fondo.",
        "ra": "Fondo piu' alto", "rb": "Fondo piu' basso"},
    "rigidezza": {
        "titolo": "Sospensioni per l'aria o per la gomma", "solo": "",
        "a": "head_of_aero", "b": "chief_designer",
        "asse": "suspension.rigidezza", "verso": 1.0,
        "testo": "Una sospensione rigida tiene il fondo dove serve, una morbida mette a "
                 "terra la potenza. Il cinematismo nuovo ne puo' fare una sola.",
        "va": "Se la macchina si muove, il fondo lavora meta' del tempo.",
        "vb": "Se non assorbe niente, in uscita dalle lente pattiniamo.",
        "ra": "Piu' rigida", "rb": "Piu' morbida"},
    "ali": {
        "titolo": "Carico davanti, o velocita' sul dritto", "solo": "",
        "a": "head_of_aero", "b": "head_of_strategy",
        "asse": "front_wing.flap", "verso": 1.0,
        "testo": "L'ala nuova puo' cercare piu' carico o meno resistenza. In galleria "
                 "guardano il giro secco, al muretto guardano i sorpassi.",
        "va": "Col carico ci qualifichiamo davanti. Dopo, sorpassare non serve.",
        "vb": "Se sul dritto ci passano tutti, la qualifica dura quattro giri.",
        "ra": "Piu' carico", "rb": "Piu' scorrevole"},
    "correlazione": {
        "titolo": "La galleria dice una cosa, la pista un'altra", "solo": "",
        "a": "performance_engineer", "b": "head_of_aero", "part": "floor",
        "testo": "L'ultimo fondo doveva rendere di piu'. I numeri della galleria sono "
                 "buoni, quelli della pista no, e uno dei due sbaglia.",
        "va": "Il cronometro non mente. Rifacciamo le misure in pista e ripartiamo da li'.",
        "vb": "La galleria ha sempre avuto ragione. E' la macchina che non e' a posto.",
        "ra": "Si crede alla pista", "rb": "Si crede alla galleria"},
    "banco": {
        "titolo": "Un banco solo, due pezzi", "solo": "",
        "a": "head_of_aero", "b": "chief_designer",
        "testo": "Il banco e' uno e i lavori pronti a partire sono due. Chi resta fuori "
                 "aspetta tre gare.",
        "va": "Prima l'aerodinamica: e' li' che si trovano i decimi.",
        "vb": "Senza una meccanica che regge, quell'ala non la usa nessuno.",
        "ra": "Prima l'aerodinamica", "rb": "Prima la meccanica"},
    "guasto": {
        "titolo": "La macchina si e' fermata", "solo": "guasto",
        "a": "chief_mechanic", "b": "chief_designer", "part": "cooling",
        "testo": "Domenica una delle nostre e' rimasta a piedi. In riunione ognuno ha la "
                 "sua spiegazione, e guarda caso e' sempre l'altro reparto.",
        "va": "Il pezzo era montato bene. E' disegnato troppo al limite.",
        "vb": "Il disegno regge. E' stato montato in fretta, e si vede.",
        "ra": "Si rivede il disegno", "rb": "Si rivede il montaggio"},
}

SCELTE = ("a", "b", "misto", "td")
VERDETTO = 3             # dopo quante gare si sa chi aveva ragione
COSTO_MISTO = 0.9        # M$: gente spostata, turni, prove doppie
COSTO_SOLDI = 1.8        # quello che costa al proprietario allargare il lavoro
PUNTI = 0.75             # punti di prestazione su quel pezzo, al massimo
TD = 0.75                # chi media prende un po' di qua e un po' di la'
MISTO = 0.34             # quanto rende trovare una strada comune
STORIA = 12


def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


def stato(team) -> dict:
    if not team.tavolo:
        team.tavolo = {"corrente": None, "attese": [], "storia": []}
    return team.tavolo


def corrente(team) -> dict | None:
    return (team.tavolo or {}).get("corrente")


def aperta(team) -> dict | None:
    """La questione che aspetta ancora una decisione."""
    q = corrente(team)
    return q if q and not q["scelta"] else None


def meta(q: dict) -> dict:
    return CONFLITTI[q["tipo"]]


def persona(team, q: dict, lato: str):
    return next((s for s in team.staff if s.id == q[lato]), None)


def banchi_occupati(team) -> int:
    """Un gruppo misto e' gente che non sta su un altro lavoro."""
    voci = (team.tavolo or {}).get("attese", [])
    return min(1, sum(1 for q in voci if q["scelta"] == "misto"))


# ----------------------------------------------------------- nasce una questione
def _possibili(gs, team) -> list:
    fuori = []
    fatte = [q["tipo"] for q in stato(team)["storia"][-4:] + stato(team)["attese"]]
    rotta = bool(gs.results) and any(
        v["team"] == team.id and v["status"] == "retired" and v["reason"] != "incidente"
        for v in gs.results[-1].order)
    for tipo, m in CONFLITTI.items():
        solo = m["solo"]
        if (solo == "casa" and not team.works) or (solo == "cliente" and team.works):
            continue
        if solo == "guasto" and not rotta:
            continue
        if tipo in fatte or team.role(m["a"]) is None or team.role(m["b"]) is None:
            continue
        fuori.append(tipo)
    return fuori


def _verita(gs, team, tipo: str, r) -> tuple:
    """Chi ha ragione davvero (da -1 a 1, su = il primo) e che pezzo c'e' in mezzo."""
    from . import officina
    m = CONFLITTI[tipo]
    if m.get("asse"):
        part = m["asse"].split(".")[0]
        return (officina.strada(gs, team).get(m["asse"], 0.0) * m["verso"] * 1.3
                + r.gauss(0.0, 0.28)), part
    if tipo == "correlazione":
        return 0.75 - 1.5 * min(1.0, float(team.correlation)) + r.gauss(0, 0.35), m["part"]
    if tipo == "banco":
        parti = team.car.parts
        aria = min(("front_wing", "rear_wing", "floor", "sidepods"),
                   key=lambda k: parti[k].perf)
        mecc = min(("suspension", "chassis", "gearbox"), key=lambda k: parti[k].perf)
        v = (parti[mecc].perf - parti[aria].perf) / 8.0 + 0.2 + r.gauss(0, 0.3)
        return v, aria if v > 0 else mecc
    return r.uniform(-1.0, 1.0), m.get("part", "cooling")


def _stima(gs, team, q: dict) -> float:
    """Quello che ne pensa chi ha letto i dati: puo' sbagliare, e quanto dipende."""
    from . import development, officina
    m = meta(q)
    if m.get("asse"):
        part = q["part"]
        return officina.strada_stimata(gs, team, part).get(m["asse"], 0.0) * m["verso"] * 1.3
    r = _dado("tavolo", gs.seed, q["stagione"], q["gara"], team.id)
    largo = 1.15 - 0.75 * development.lucidita(team)
    return q["vero"] * (1.0 - 0.4 * largo) + r.gauss(0.0, 0.7 * largo)


def nasce(gs, team) -> dict | None:
    """Se questa settimana c'e' qualcosa su cui litigare, lo mette sul tavolo."""
    r = _dado("questione", gs.seed, gs.season, gs.round, team.id)
    st = stato(team)
    # chi si capisce ne risolve parecchie prima che arrivino in riunione
    voglia = 0.50 - 0.004 * (intesa.media(team) - intesa.NEUTRA)
    if st["corrente"] or r.random() > voglia:
        return None
    tipi = _possibili(gs, team)
    if not tipi:
        return None
    # le coppie che si parlano meno litigano di piu'
    pesi = [max(5.0, 110.0 - intesa.fra(team, team.role(CONFLITTI[t]["a"]),
                                        team.role(CONFLITTI[t]["b"])))
            * (2.5 if t == "guasto" else 1.0) for t in tipi]
    tipo = r.choices(tipi, weights=pesi)[0]
    m = CONFLITTI[tipo]
    vero, part = _verita(gs, team, tipo, r)
    a, b = team.role(m["a"]), team.role(m["b"])
    q = {"tipo": tipo, "a": a.id, "b": b.id, "nome_a": a.name, "nome_b": b.name,
         "part": part, "gara": gs.round, "stagione": gs.season,
         "vero": round(max(-1.0, min(1.0, vero)), 3), "stima": 0.0,
         "scelta": "", "chi": "", "perche": "", "soldi": False, "presente": False,
         "spiegato": False, "passate": 0, "esito": None, "secondi": 0.0}
    q["stima"] = round(max(-1.0, min(1.0, _stima(gs, team, q))), 3)
    st["corrente"] = q
    return q


# ----------------------------------------------------------------- si decide
def previsione(team, q: dict, scelta: str) -> dict:
    """Cosa ci si aspetta da ogni strada, con i dati che abbiamo adesso."""
    s = q["stima"]
    freddi = intesa.fra(team, persona(team, q, "a"), persona(team, q, "b")) < 45
    if scelta == "a":
        return {"resa": s, "intesa": -4.0, "offeso": "b", "costo": 0.0}
    if scelta == "b":
        return {"resa": -s, "intesa": -4.0, "offeso": "a", "costo": 0.0}
    if scelta == "misto":
        return {"resa": MISTO + 0.25 * abs(s) - (0.12 if freddi else 0.0), "intesa": 7.0,
                "offeso": "", "costo": COSTO_MISTO}
    return {"resa": 0.70 * TD * abs(s), "intesa": 1.0, "offeso": "", "costo": 0.0}


def puo(gs, team, scelta: str) -> tuple:
    if scelta != "misto":
        return True, ""
    from . import economy
    if banchi_occupati(team):
        return False, "C'e' gia' un gruppo misto al lavoro."
    return economy.can_afford(team, COSTO_MISTO, gs)


def etichetta(q: dict, scelta: str) -> str:
    m = meta(q)
    return {"a": m["ra"], "b": m["rb"], "misto": "Gruppo misto",
            "td": "Decide il direttore tecnico"}[scelta]


def decidi(gs, team, scelta: str, chi: str = "tu", perche: str = "") -> tuple:
    """Prende la decisione. Quello che vale davvero lo dira' la pista."""
    q = aperta(team)
    if q is None or scelta not in SCELTE:
        return False, "Sul tavolo non c'e' niente da decidere."
    ok, why = puo(gs, team, scelta)
    if not ok:
        return False, why
    _applica(gs, team, q, scelta, chi, perche)
    st = stato(team)
    st["attese"].append(q)
    st["corrente"] = None
    return True, (f"{meta(q)['titolo']}: {etichetta(q, scelta).lower()}. "
                  f"Fra {VERDETTO} gare si vede se era la strada giusta.")


def _applica(gs, team, q, scelta, chi, perche) -> None:
    a, b = persona(team, q, "a"), persona(team, q, "b")
    p = previsione(team, q, scelta)
    q.update(scelta=scelta, chi=chi, perche=perche)
    q["reso"] = scelta == "a"
    if scelta == "td":
        # legge gli stessi dati, con la testa che ha: un direttore tecnico che
        # vale sessanta la carta la legge al contrario una volta su quattro
        bravo = 0.45 + 0.50 * team._s("technical_director", "development", 55.0) / 100.0
        dado = _dado("td", gs.seed, q["stagione"], q["gara"], team.id).random()
        q["reso"] = (q["stima"] >= 0) == (dado < bravo)
    if p["costo"]:
        team.add_expense(f"Gruppo misto: {C.CAR_PARTS[q['part']]['label']}", p["costo"],
                         in_cap=True, category="sviluppo")
    quanto = p["intesa"]
    if quanto < 0:
        # chi sa perdere una discussione fa meno danni
        perde = b if scelta == "a" else a
        if perde is not None:
            quanto *= {"testardo": 1.6, "diretto": 1.2, "diplomatico": 0.5,
                       "metodico": 0.8}.get(intesa.carattere(perde), 1.0)
            perde.morale = max(20.0, perde.morale - 4.0)
        vince = a if scelta == "a" else b
        if vince is not None:
            vince.morale = min(100.0, vince.morale + 2.0)
    intesa.sposta(team, a, b, quanto)
    if meta(q).get("integra"):
        intesa.integra(team, 0.030 if scelta == "misto" else 0.0)


# ---------------------------------------------------- come sceglie chi non gioca
def scelta_del_capo(gs, team, q: dict) -> tuple:
    """La scelta del team principal, e il perche' detto da lui."""
    a, b = persona(team, q, "a"), persona(team, q, "b")
    capo = team.role("team_principal")
    carattere = intesa.carattere(capo) if capo else "metodico"
    r = _dado("capo", gs.seed, q["stagione"], q["gara"], team.id)
    fra = intesa.fra(team, a, b)
    voti, motivi = {}, {}
    # si fida di piu' di chi conosce: e' un pregio e un difetto
    peso_a = (intesa.fra(team, capo, a) - intesa.fra(team, capo, b)) / 160.0 if capo else 0.0
    voti["a"] = q["stima"] + peso_a
    voti["b"] = -q["stima"] - peso_a
    primo, nome = (q["stima"] > 0, q["nome_a"]) if q["stima"] > 0 else (False, q["nome_b"])
    motivi["a"] = motivi["b"] = (
        f"i dati che abbiamo danno ragione a {nome}" if abs(q["stima"]) > 0.3 else
        f"i dati non dicono molto, e si e' fidato di {nome}")
    voti["misto"] = (0.30 + (0.18 if fra < 45 else 0.0)
                     + (0.12 if carattere == "diplomatico" else 0.0)
                     - (0.12 if carattere == "testardo" else 0.0))
    motivi["misto"] = ("quei due non si parlano, e metterli insieme vale piu' del tempo "
                       "che costa" if fra < 45 else
                       "nessuna delle due strade lo convinceva da sola")
    voti["td"] = 0.16 + (0.10 if carattere in ("riservato", "metodico") else 0.0)
    motivi["td"] = "e' una questione tecnica, e la decide chi la sa leggere"
    for k in voti:
        voti[k] += r.gauss(0.0, 0.10)
        if not puo(gs, team, k)[0]:
            voti[k] = -9.0
    scelta = max(voti, key=voti.get)
    if scelta in "ab":
        giusto = "a" if primo else "b"
        if scelta != giusto:
            altro = q["nome_a"] if scelta == "a" else q["nome_b"]
            motivi[scelta] = f"conosce bene {altro} e gli ha creduto, anche contro i numeri"
    return scelta, motivi[scelta]


def imponi(gs, team, scelta: str) -> tuple:
    """Il proprietario ribalta una decisione gia' presa. Si paga in autorita'."""
    voci = [q for q in stato(team)["attese"] if not q["passate"]]
    if not voci or scelta == voci[-1]["scelta"]:
        return False, "Non c'e' una decisione fresca da cambiare."
    from . import ruoli
    mani = ruoli.accordo(gs).get("mani") or 0
    if mani:
        return False, f"Gli hai promesso mani libere: ancora {mani} gare."
    q = voci[-1]
    altri = [x for x in stato(team)["attese"] if x is not q and x["scelta"] == "misto"]
    if scelta == "misto" and altri:
        return False, "C'e' gia' un gruppo misto al lavoro."
    _applica(gs, team, q, scelta, "proprietario", "l'ha voluto il proprietario")
    team.autorita = round(max(0.0, team.autorita - 14.0), 2)
    return True, (f"Si fa come dici tu: {etichetta(q, scelta).lower()}. Se va male, "
                  f"adesso la responsabilita' e' tua.")


def metti_soldi(gs, team) -> tuple:
    from . import economy
    voci = [q for q in stato(team)["attese"] if not q["passate"] and not q["soldi"]]
    if not voci:
        return False, "Non c'e' un lavoro appena partito da allargare."
    ok, why = economy.can_afford(team, COSTO_SOLDI, gs)
    if not ok:
        return False, why
    q = voci[-1]
    q["soldi"] = True
    team.add_expense(f"Lavoro allargato: {C.CAR_PARTS[q['part']]['label']}", COSTO_SOLDI,
                     in_cap=True, category="sviluppo")
    return True, "Si allarga il lavoro: altre prove, e meno probabilita' di sbagliare."


# ------------------------------------------------------------------ il verdetto
def _resa_vera(q: dict) -> float:
    v = q["vero"]
    if q["scelta"] == "misto":
        r = MISTO + 0.25 * abs(v)
    else:
        r = v if q.get("reso") else -v
    if q["scelta"] == "td":
        r *= TD
    if q["soldi"]:
        r += 0.22
    return max(-1.0, min(1.0, r))


def _chiudi(gs, team, q: dict) -> str:
    from . import development, officina
    r = _resa_vera(q)
    q["esito"] = round(r, 2)
    part = q["part"]
    p = team.car.parts[part]
    asse = meta(q).get("asse")
    guadagno = PUNTI * r if r > 0 else 0.45 * PUNTI * r
    q["secondi"] = round(development.calendar_gain(gs, team, part, guadagno), 3)
    p.perf = max(40.0, p.perf + guadagno)
    if asse and q["scelta"] != "misto":
        # il pezzo prende davvero quella forma: si vede in officina e si sente in pista
        k = asse.split(".")[1]
        verso = meta(q)["verso"] * (1.0 if q["reso"] else -1.0)
        d = dict(p.disegno or {"concetto": "equilibrato"})
        d[k] = round(max(-1.0, min(1.0, float(d.get(k, 0.0)) + 0.25 * verso)), 2)
        p.disegno = DIS.pulito(part, d)
    officina.impara(team, part, 0.05 + 0.06 * abs(r))
    if meta(q).get("integra") and team.works:
        intesa.integra(team, 0.020 * r)
    intesa.sposta(team, persona(team, q, "a"), persona(team, q, "b"), 2.5 * r)
    com = ("e' stata la scelta giusta" if r > 0.12 else
           "non ha cambiato niente" if r > -0.12 else "era la strada sbagliata")
    quanto = (f" Vale {q['secondi']:+.3f} s al giro." if q["secondi"] * r > 0
              and abs(q["secondi"]) >= 0.002 else "")
    return f"{meta(q)['titolo']}: {etichetta(q, q['scelta']).lower()}, {com}.{quanto}"


def riuscite(team) -> tuple:
    """(quante decisioni sono andate bene, su quante)."""
    voci = [q for q in (team.tavolo or {}).get("storia", []) if q["esito"] is not None]
    return sum(1 for q in voci if q["esito"] > 0), len(voci)


def dopo_gara(gs) -> list:
    """Il lunedi' della riunione tecnica, per tutte le squadre."""
    msgs = []
    for team in gs.teams.values():
        st = stato(team)
        # quello che era rimasto sul tavolo lo ha deciso chi c'era
        if aperta(team):
            _ok, m = decidi(gs, team, "td", "direttore tecnico",
                            "nessuno ha deciso in tempo, e la macchina andava costruita")
            if team.is_player:
                msgs.append("Sul tavolo tecnico ha deciso il direttore tecnico. " + m)
        restano = []
        for q in st["attese"]:
            q["passate"] += 1
            if q["passate"] < VERDETTO:
                restano.append(q)
                continue
            m = _chiudi(gs, team, q)
            st["storia"] = (st["storia"] + [q])[-STORIA:]
            if team.is_player:
                msgs.append(m)
        st["attese"] = restano
    return msgs


def lunedi(gs) -> list:
    """Le questioni nuove, a calendario gia' avanzato, e chi le decide da solo."""
    from . import ruoli
    msgs = []
    if gs.round >= len(gs.tracks):
        return msgs
    for team in gs.teams.values():
        q = nasce(gs, team)
        if q is None:
            continue
        da_solo = (not team.is_player or team.tavolo_auto or team.auto_dev
                   or not ruoli.decide(gs, "tavolo"))
        if not da_solo:
            msgs.append(f"Tavolo tecnico: {meta(q)['titolo'].lower()}. "
                        f"{q['nome_a']} e {q['nome_b']} aspettano una decisione.")
            continue
        scelta, perche = scelta_del_capo(gs, team, q)
        capo = team.role("team_principal")
        ok, _m = decidi(gs, team, scelta, capo.name if capo else "il team principal", perche)
        if ok and team.is_player:
            msgs.append(f"Riunione tecnica: {meta(q)['titolo'].lower()}. Il team principal "
                        f"ha scelto: {etichetta(q, scelta).lower()}.")
    return msgs


def fine_stagione(gs) -> None:
    """La macchina nuova chiude i discorsi di quella vecchia."""
    for team in gs.teams.values():
        st = stato(team)
        for q in ([st["corrente"]] if st["corrente"] else []) + st["attese"]:
            if q["scelta"]:
                _chiudi(gs, team, q)
                st["storia"] = (st["storia"] + [q])[-STORIA:]
        st["corrente"], st["attese"] = None, []
