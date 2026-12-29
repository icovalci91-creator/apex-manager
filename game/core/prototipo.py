"""La forma della hypercar: come la si disegna, e su che piste paga.

In Formula 1 un regolamento dice quanto e' alto il muso. Nelle hypercar no: dice
quanto carico e quanta resistenza la macchina puo' fare in tutto, e come ci si
arriva sono fatti di chi la disegna. E' il motivo per cui la Peugeot 9X8 e' nata
senza ala dietro, e anche quello per cui due anni dopo l'ala ce l'ha avuta.

Da quella regola viene tutto quello che c'e' qui. Dentro alla stessa finestra
nessuna forma va piu' forte delle altre in assoluto: sposta **dove** si va
forte. Senza ala si vola sul liscio, e sulle buche o in uscita dai tornanti si
soffre. Sulla media del mondiale i conti fanno zero, sempre.

Quello che non fa zero sono due cose:

  * **la calzata.** Ogni casa ha la sua macchina sotto - il motore, la batteria,
    dove sta il peso - e certe forme ci stanno bene e altre no. Nessuno lo sa in
    anticipo: si stima, e piu' si e' girato e studiato piu' la stima e' giusta.
  * **i pezzi che non si parlano.** Una macchina senza ala con un fondo piccolo
    non sta in terra, e un muso basso al fondo non da' aria.

Le LMDh partono dal telaio di un fornitore: cellula e fondo sono i suoi.
I numeri sono una stima del gioco, non dati di una casa. Le squadre del computer
disegnano con le stesse regole.
"""
from __future__ import annotations

import itertools
import random
import zlib

from . import economy

# --------------------------------------------------------------- cosa si sceglie
# (nome, cosa vuol dire, tratti). I tratti sono punti del programma, e pesano
# quanto la pista chiede quella cosa. La prima voce di ognuna e' il metro.
FORME = {
    "muso": ("Il muso", {
        "pieno": ("Pieno", "Largo e raccordato: fa tutto, e niente meglio degli altri", {}),
        "canali": ("A canali", "Scavato fra parafanghi e naso: l'aria va al fondo",
                   {"veloci": 1.0, "caldo": .3, "dritto": -.8}),
        "cuneo": ("A cuneo", "Basso e affilato: buca l'aria, ma al fondo ne arriva meno",
                  {"dritto": 1.2, "veloci": -.7, "caldo": -.6}),
    }),
    "fianchi": ("I fianchi", {
        "pieni": ("Pieni", "Radiatori comodi e fiancata dritta", {}),
        "scavati": ("Scavati", "Rientrano sotto: aria pulita dietro, radiatori stretti",
                    {"veloci": .8, "dritto": .3, "caldo": -1.1}),
        "passanti": ("Passanti", "L'aria entra dietro alla ruota ed esce sulla coda",
                     {"caldo": 1.0, "lente": .5, "dritto": -.9}),
    }),
    "coda": ("La coda", {
        "ala": ("Ala alta", "Un'ala grande fra due paratie: carico facile da regolare", {}),
        "bassa": ("Ala bassa", "Due piani corti fusi nella carrozzeria",
                  {"dritto": .9, "lente": -.7, "sconnesso": -.2}),
        "senza": ("Senza ala", "Tutto il carico dal fondo: vola sul liscio, soffre buche e "
                               "tornanti",
                  {"dritto": 1.1, "veloci": 1.3, "sconnesso": -2.0, "lente": -1.2}),
    }),
}
# da -1 a +1: (nome, a sinistra, a destra, tratti andando tutto a destra)
MISURE = {
    "canali": ("Fondo", "canali piccoli", "canali grandi",
               {"veloci": .9, "lente": .2, "sconnesso": -1.1}),
    "cabina": ("Cabina", "arretrata", "avanzata",
               {"veloci": .5, "lente": -.8, "sconnesso": .2}),
    "lunga": ("Coda", "corta", "lunga",
              {"dritto": .8, "lente": -.6, "veloci": -.1}),
    "prese": ("Prese d'aria", "chiuse", "aperte",
              {"caldo": 1.2, "dritto": -.8}),
}
SOLO_LMH = ("canali", "cabina")
CLASSICA = {"muso": "pieno", "fianchi": "pieni", "coda": "ala",
            "canali": 0.0, "cabina": 0.0, "lunga": 0.0, "prese": 0.0}

# Da dove prendere spunto. Sono le idee di macchine vere tradotte nelle scelte
# di qui, non le loro misure.
SPUNTI = {
    "Peugeot 9X8 (2022)": dict(CLASSICA, muso="canali", fianchi="scavati", coda="senza",
                               canali=.8, cabina=.4),
    "Peugeot 9X8 (2024)": dict(CLASSICA, muso="canali", fianchi="scavati", canali=.3),
    "Ferrari 499P": dict(CLASSICA, fianchi="scavati", canali=.4, prese=.2),
    "Aston Martin Valkyrie": dict(CLASSICA, muso="canali", fianchi="passanti", canali=.9,
                                  cabina=.3),
    "Toyota GR010": dict(CLASSICA, muso="canali", lunga=.4, prese=.3),
    "Porsche 963": dict(CLASSICA, muso="cuneo", lunga=.2),
    "Cadillac V-Series.R": dict(CLASSICA, muso="cuneo", fianchi="scavati", lunga=.3, prese=.4),
    "BMW M Hybrid V8": dict(CLASSICA, fianchi="passanti", prese=.4),
    "Alpine A424": dict(CLASSICA, muso="cuneo", coda="bassa", lunga=.5),
}
# chi corre con cosa, fra le case che non sono scuderie di Formula 1
CASE = {"Toyota": "Toyota GR010", "Ferrari": "Ferrari 499P", "Porsche": "Porsche 963",
        "Cadillac": "Cadillac V-Series.R", "Peugeot": "Peugeot 9X8 (2024)",
        "BMW": "BMW M Hybrid V8", "Alpine": "Alpine A424",
        "Aston Martin": "Aston Martin Valkyrie"}

# ------------------------------------------------------------------- le piste
TRATTI = {"lente": "Curve lente", "veloci": "Curve veloci", "dritto": "Rettilinei",
          "sconnesso": "Buche e cordoli", "caldo": "Caldo"}
PISTE = {
    "qatar":    {"lente": .30, "veloci": .95, "dritto": .50, "sconnesso": .10, "caldo": .50},
    "imola":    {"lente": .55, "veloci": .50, "dritto": .35, "sconnesso": .75, "caldo": .35},
    "spa":      {"lente": .30, "veloci": .90, "dritto": .75, "sconnesso": .35, "caldo": .10},
    "lemans":   {"lente": .35, "veloci": .50, "dritto": 1.0, "sconnesso": .50, "caldo": .30},
    "saopaulo": {"lente": .65, "veloci": .45, "dritto": .45, "sconnesso": .85, "caldo": .50},
    "cota":     {"lente": .60, "veloci": .70, "dritto": .55, "sconnesso": .90, "caldo": .80},
    "fuji":     {"lente": .85, "veloci": .45, "dritto": .90, "sconnesso": .30, "caldo": .40},
    "bahrain":  {"lente": .80, "veloci": .40, "dritto": .70, "sconnesso": .30, "caldo": .90},
}
_MEDIA = {t: sum(p[t] for p in PISTE.values()) / len(PISTE) for t in TRATTI}
RESA = 1.9              # quanti punti di programma vale un tratto pieno
CALZA_FORMA = 0.75      # quanto puo' valere, in piu' o in meno, una forma che calza
CALZA_MISURA = 0.55
# Le strade che nessuno fa per prudenza. Partono peggio e calzano o benissimo o
# malissimo: che a una casa sia andata male non dice come andrebbe a un'altra. Ma
# chi ci crede e continua a correrci impara a farle funzionare anche dove
# soffrivano, e quello che trova se lo tiene.
ESTREME = {"coda.senza": 1.0, "fianchi.passanti": .5, "muso.cuneo": .5}
MATURA_GARA = 0.065     # due stagioni per capirla fino in fondo
MATURA_RESA = 0.60      # quanto dei suoi difetti sparisce, alla fine
SAPERE_GARA = 0.035     # quanto si capisce della propria macchina correndoci
SAPERE_GALLERIA = 0.14
GALLERIA = 0.9          # M$: tre giorni di modello in scala


# -------------------------------------------------------------------- la forma
def pulita(forma: dict | None, tipo: str = "lmh") -> dict:
    """Una forma intera, coi valori buoni e senza quello che una LMDh non tocca."""
    f = dict(CLASSICA)
    for k, v in (forma or {}).items():
        if k in FORME and v in FORME[k][1]:
            f[k] = v
        elif k in MISURE and isinstance(v, (int, float)) and v == v:
            f[k] = round(max(-1.0, min(1.0, float(v))), 2)
    if tipo == "lmdh":
        for k in SOLO_LMH:
            f[k] = 0.0
        if f["coda"] == "senza":
            f["coda"] = "ala"
    return f


def permessa(tipo: str, chiave: str, valore="") -> tuple:
    if tipo == "lmdh" and chiave in SOLO_LMH:
        return False, "In una LMDh cellula e fondo sono del fornitore."
    if tipo == "lmdh" and valore == "senza":
        return False, "Senza ala serve un fondo tutto nostro: con una LMDh non si fa."
    return True, ""


def tratti(forma: dict) -> dict:
    fuori = dict.fromkeys(TRATTI, 0.0)
    for k, (_n, voci) in FORME.items():
        for t, v in voci[forma[k]][2].items():
            fuori[t] += v
    for k, (_n, _a, _b, tt) in MISURE.items():
        for t, v in tt.items():
            fuori[t] += v * forma[k]
    return fuori


def estrema(forma: dict) -> float:
    """Quanto e' fuori dalle strade battute, 0..1."""
    return min(1.0, sum(ESTREME.get(f"{k}.{forma[k]}", 0.0) for k in FORME))


def maturo(gs, team, forma: dict | None = None) -> float:
    """Quanto abbiamo imparato a far funzionare questa forma, 0..1. Una forma
    diversa riparte da capo."""
    from . import omologa
    s = omologa.wec(gs, team)
    ora = pulita(s.get("forma"), s["tipo"])
    if forma is not None and any(pulita(forma, s["tipo"])[k] != ora[k] for k in FORME):
        return 0.0
    return float(s.get("maturo", 0.0)) * estrema(ora)


def su_pista(forma: dict | None, pista: str, maturo: float = 0.0) -> float:
    """Punti in piu' o in meno su questo circuito. La media del mondiale fa zero:
    la finestra delle regole e' la stessa per tutti. Chi ha capito una forma
    estrema si tiene i pregi e le toglie parte dei difetti."""
    p = PISTE.get(pista)
    if not p or not forma:
        return 0.0
    t = tratti(pulita(forma))
    v = RESA * sum(v * (p[k] - _MEDIA[k]) for k, v in t.items())
    return round(v * (1.0 - MATURA_RESA * maturo) if v < 0 else v, 3)


def disaccordi(forma: dict) -> list:
    """(quanto costa, perche') per ogni coppia di scelte che non si parla."""
    fuori = []
    if forma["coda"] == "senza" and forma["canali"] < .5:
        fuori.append((1.3 * (.5 - forma["canali"]),
                      "senza ala il carico deve farlo il fondo, e questi canali sono piccoli"))
    if forma["muso"] == "cuneo" and forma["canali"] > 0:
        fuori.append((.9 * forma["canali"], "un muso cosi' basso al fondo non da' aria"))
    if forma["fianchi"] == "scavati" and forma["prese"] < 0:
        fuori.append((-.9 * forma["prese"], "fianchi stretti e prese chiuse: si cuoce"))
    if forma["coda"] == "bassa" and forma["lunga"] < 0:
        fuori.append((-.6 * forma["lunga"], "un'ala bassa vuole una coda lunga a cui appoggiarsi"))
    return [(round(c, 3), p) for c, p in fuori if c > .02]


# ----------------------------------------------------------------- la calzata
def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


def _calze(gs, team, ciclo: int) -> dict:
    """Come la prenderebbe la nostra macchina: esce dal seme della partita, uno
    per finestra di omologazione, e non sposta nessun altro dado."""
    r = _dado("calza", gs.seed, team.id, ciclo)
    voci = {f"{k}.{v}": (0.0 if i == 0 else max(-1.0, min(1.0, r.gauss(0.0, .55))))
            for k, (_n, vv) in FORME.items() for i, v in enumerate(vv)}
    for k in ESTREME:
        voci[k] = max(-1.7, min(1.7, voci[k] * 1.7))
    voci.update({k: max(-.9, min(.9, r.gauss(0.0, .5))) for k in MISURE})
    return voci


def _stimate(gs, team, ciclo: int, sapere: float) -> dict:
    """La stessa cosa vista da chi disegna: sbaglia sempre dalla stessa parte
    finche' non studia, perche' un modello sbagliato sbaglia sempre uguale."""
    vere, r = _calze(gs, team, ciclo), _dado("stima", gs.seed, team.id, ciclo)
    largo = 1.0 - sapere
    fuori = {}
    for k, v in vere.items():
        sbaglio = r.gauss(0.0, .6)
        fuori[k] = v if k.endswith((".pieno", ".pieni", ".ala")) else (
            (v + sbaglio * largo) * (1.0 - .45 * largo))
    return fuori


def _somma(forma: dict, calze: dict) -> float:
    tot = sum(CALZA_FORMA * calze[f"{k}.{forma[k]}"] for k in FORME)
    tot += sum(CALZA_MISURA * forma[k] * (2.0 * calze[k] - forma[k]) for k in MISURE)
    return tot - sum(c for c, _p in disaccordi(forma))


def valore(gs, team, forma: dict | None = None) -> float:
    """Quanto vale davvero, in punti del programma, la forma montata (o questa)."""
    from . import omologa
    s = omologa.wec(gs, team)
    f = pulita(forma if forma is not None else s.get("forma"), s["tipo"])
    return round(_somma(f, _calze(gs, team, s["ciclo"])), 3)


def sapere(gs, team) -> float:
    """Quanto conosciamo la nostra macchina, da 0 a 1: le gare corse, la galleria,
    il simulatore di casa e l'aerodinamica che arriva dalla Formula 1."""
    from . import esperienza, omologa
    s = omologa.wec(gs, team)
    base = .12 + .18 * team._fac("simulator") / 100.0
    base += .20 * esperienza.sa(gs, team, "wec", "aria") / 100.0
    return round(min(.95, base + float(s.get("sapere", 0.0))), 3)


# ------------------------------------------------------------- il simulatore
def simula(gs, team, forma: dict) -> dict:
    """Cosa dice il simulatore, circuito per circuito, contro la macchina di oggi.

    I tratti della pista li sa bene; quanto la forma calza sulla nostra macchina
    lo stima, e di quanto puo' sbagliare lo dice `margine`."""
    from . import omologa
    s = omologa.wec(gs, team)
    ora, f = pulita(s.get("forma"), s["tipo"]), pulita(forma, s["tipo"])
    k = sapere(gs, team)
    st = _stimate(gs, team, s["ciclo"], k)
    resa = _somma(f, st) - _somma(ora, st)
    cambi = quanto_cambia(ora, f)
    mf, mo = maturo(gs, team, f), maturo(gs, team)
    piste = [(p, round(su_pista(f, p, mf) - su_pista(ora, p, mo) + resa, 2)) for p in PISTE]
    a, b = tratti(ora), tratti(f)
    return {"piste": piste, "resa": round(resa, 2),
            "margine": round((1.0 - k) * (.45 * len(cambi) ** .5 + .15), 2) if cambi else 0.0,
            "tratti": {t: (a[t], b[t]) for t in TRATTI},
            "disaccordi": disaccordi(f), "sapere": k, "cambi": cambi,
            "lemans": next(v for p, v in piste if p == "lemans")}


def quanto_cambia(prima: dict, dopo: dict) -> list:
    return [k for k in FORME if prima[k] != dopo[k]] + [
        k for k in MISURE if abs(prima[k] - dopo[k]) > .04]


def galleria(gs, team) -> tuple:
    from . import omologa
    s = omologa.wec(gs, team)
    quando = [gs.season, omologa._tappa(gs)]
    if s.get("galleria") == quando:
        return False, "La galleria per questa gara l'abbiamo gia' usata."
    if s.get("sapere", 0.0) >= .60:
        return False, "Dal modello in scala non c'e' piu' niente da imparare."
    ok, why = economy.can_afford(team, GALLERIA, gs, check_cap=False)
    if not ok:
        return False, why
    team.add_expense("Galleria per la hypercar", GALLERIA, in_cap=False, category="wec")
    s["galleria"] = quando
    s["sapere"] = round(min(.60, float(s.get("sapere", 0.0)) + SAPERE_GALLERIA), 3)
    return True, "Tre giorni di galleria: adesso il simulatore sbaglia di meno."


# --------------------------------------------------------------- si costruisce
def conto(gs, team, forma: dict) -> dict:
    """Quanto costa portarla in pista: soldi, gare di lavoro, jolly."""
    from . import omologa
    s = omologa.wec(gs, team)
    ora, f = pulita(s.get("forma"), s["tipo"]), pulita(forma, s["tipo"])
    cambi = quanto_cambia(ora, f)
    grossi = [k for k in cambi if k in FORME]
    prima = bool(s.get("prima"))
    costo = 1.5 + 2.6 * len(grossi) + sum(1.2 * abs(ora[k] - f[k]) for k in cambi if k in MISURE)
    # la macchina che nasce adesso si disegna una volta sola: cambiarla dopo no
    costo *= (.5 if prima else 1.0) * (.75 if s["tipo"] == "lmdh" else 1.0)
    return {"cambi": cambi, "costo": round(costo if cambi else 0.0, 2),
            "gare": 0 if prima else min(5, 2 + len(grossi)),
            "jolly": 0 if prima or not cambi else (2 if len(grossi) > 1 else 1), "prima": prima}


def puo(gs, team, forma: dict) -> tuple:
    from . import omologa
    if team.wec_classe != "hypercar" or not team.wec_nome:
        return False, "La forma si disegna solo con una Hypercar."
    s, c = omologa.wec(gs, team), conto(gs, team, forma)
    if not c["cambi"]:
        return False, "E' gia' la macchina che abbiamo."
    if s.get("cantiere"):
        return False, "C'e' gia' una carrozzeria nuova in lavorazione."
    if c["jolly"] > omologa.rimasti(gs, team, "wec"):
        return False, (f"Servono {c['jolly']} jolly e ne restano "
                       f"{omologa.rimasti(gs, team, 'wec')}, fino al "
                       f"{omologa.finestra_wec(gs.season)[1]}.")
    return economy.can_afford(team, c["costo"], gs, check_cap=False)


def costruisci(gs, team, forma: dict) -> tuple:
    from . import omologa
    ok, why = puo(gs, team, forma)
    if not ok:
        return False, why
    s, c = omologa.wec(gs, team), conto(gs, team, forma)
    team.add_expense("Hypercar, carrozzeria nuova", c["costo"], in_cap=False, category="wec")
    f = pulita(forma, s["tipo"])
    if c["prima"]:
        return True, _monta(gs, team, s, f, c["jolly"])
    s["usati"]["forma"] = int(s["usati"].get("forma", 0)) + c["jolly"]
    s["cantiere"] = {"forma": f, "gare": c["gare"], "tot": c["gare"], "jolly": c["jolly"]}
    che = "un jolly" if c["jolly"] == 1 else f"{c['jolly']} jolly"
    return True, f"Carrozzeria nuova in lavorazione: {che}, in pista fra {c['gare']} gare."


def _monta(gs, team, s: dict, forma: dict, jolly: int) -> str:
    from . import omologa
    prima = valore(gs, team)
    if any(pulita(s.get("forma"), s["tipo"])[k] != forma[k] for k in FORME):
        s["maturo"] = 0.0
    s["forma"], s["prima"] = forma, False
    d = valore(gs, team) - prima
    # come per i jolly: una parte si vede subito, il resto quando la si capisce
    team.wec_livello = round(max(1.0, team.wec_livello + omologa.SUBITO * d), 2)
    s["storia"] = (s["storia"] + [{"area": "forma", "concetto": "", "punti": round(d, 2),
                                   "anno": gs.season,
                                   "cosa": descrivi(forma)}])[-omologa.STORIA:]
    com = ("calza meglio di prima" if d > .25 else "calza peggio di prima" if d < -.25
           else "vale come quella di prima, ma va forte altrove")
    return f"Hypercar nuova in pista ({descrivi(forma)}): {com}, {d:+.1f} al programma."


def descrivi(forma: dict) -> str:
    return ", ".join((f"muso {FORME['muso'][1][forma['muso']][0].lower()}",
                      f"fianchi {FORME['fianchi'][1][forma['fianchi']][0].lower()}",
                      FORME["coda"][1][forma["coda"]][0].lower()))


def dopo_gara(gs, team, s: dict) -> str:
    """Un passo del cantiere, e quello che si e' capito correndo."""
    if team.wec_classe != "hypercar":
        return ""
    s["sapere"] = round(min(.60, float(s.get("sapere", 0.0)) + SAPERE_GARA), 3)
    if estrema(pulita(s.get("forma"), s["tipo"])) > 0:
        s["maturo"] = round(min(1.0, float(s.get("maturo", 0.0)) + MATURA_GARA), 3)
    # corsa la prima gara, la macchina e' omologata: da qui in poi sono jolly
    s["prima"] = False
    x = s.get("cantiere")
    if not x:
        return ""
    x["gare"] -= 1
    if x["gare"] > 0:
        return ""
    s["cantiere"] = None
    return _monta(gs, team, s, pulita(x["forma"], s["tipo"]), x["jolly"])


# ------------------------------------------------------------ chi fa da solo
def proposta(gs, team, giro: int = 0) -> dict:
    """La forma che disegnerebbe il reparto: guarda la stima, le gare che pagano
    di piu', e ci mette il suo gusto. Due case diverse non fanno la stessa."""
    from . import omologa
    s = omologa.wec(gs, team)
    st = _stimate(gs, team, s["ciclo"], sapere(gs, team))
    r = _dado("gusto", gs.seed, team.id, s["ciclo"], giro)
    # chi vuole Le Mans e chi vuole il campionato
    fame = r.uniform(.10, .35)
    gusto = {f"{k}.{v}": r.gauss(0.0, .35) for k, (_n, vv) in FORME.items() for v in vv}
    migliore, scelta = None, dict(CLASSICA)
    for m, fi, co in itertools.product(*(FORME[k][1] for k in ("muso", "fianchi", "coda"))):
        f = dict(CLASSICA, muso=m, fianchi=fi, coda=co)
        # le misure hanno il loro massimo dove calzano: basta andarci
        for k in MISURE:
            f[k] = round(max(-1.0, min(1.0, st[k])), 1)
        if co == "senza":
            f["canali"] = max(.5, f["canali"])
        if fi == "scavati":
            f["prese"] = max(0.0, f["prese"])
        f = pulita(f, s["tipo"])
        v = (_somma(f, st) + fame * su_pista(f, "lemans")
             + sum(gusto[f"{k}.{f[k]}"] for k in FORME))
        if migliore is None or v > migliore:
            migliore, scelta = v, f
    return scelta


def da_solo(gs, team, s: dict) -> None:
    """Il reparto: disegna la macchina quando nasce, e poi la rifa' solo se e'
    convinto che valga i jolly."""
    if team.wec_classe != "hypercar" or s.get("cantiere"):
        return
    r = _dado("forma", gs.seed, gs.season, gs.round, team.id, s.get("sapere", 0.0))
    if s.get("prima"):
        costruisci(gs, team, proposta(gs, team))
        return
    if economy.war_chest(gs, team) < 25.0 or r.random() > .12:
        return
    f = proposta(gs, team, gs.season)
    e = simula(gs, team, f)
    if e["resa"] > .7 + .5 * e["margine"]:
        costruisci(gs, team, f)


# -------------------------------------------------------- chi corre con cosa
def forma_di(gs, voce: dict) -> dict | None:
    """La forma di una macchina della griglia Hypercar, nostra o di una casa."""
    t = gs.teams.get(voce.get("team_id") or "")
    if t is not None:
        from . import omologa
        s = omologa.wec(gs, t)
        return pulita(s.get("forma"), s["tipo"])
    nome = CASE.get(voce.get("nome", ""))
    return SPUNTI.get(nome) if nome else None


def in_gara(gs, voce: dict, classe: str, pista: str) -> float:
    """Quanto la forma sposta questa macchina su questo circuito."""
    if classe != "hypercar":
        return 0.0
    t = gs.teams.get(voce.get("team_id") or "")
    return su_pista(forma_di(gs, voce), pista, maturo(gs, t) if t is not None else 0.0)
