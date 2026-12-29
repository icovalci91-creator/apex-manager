"""Cosa si puo' toccare in Formula E e nell'endurance, e quante volte.

In Formula 1 si porta un pezzo quando e' pronto. Negli altri due campionati no:
la macchina si omologa, e poi ci si convive.

  * **Formula E.** Telaio, batteria e motore davanti sono uguali per tutti. Chi
    costruisce lavora sul propulsore dietro, a gettoni: uno per motore, inverter
    e cambio, due per meccanica, parte elettrica e idraulica, in quattro anni. Il
    software invece non si omologa, e si lavora tutto l'anno. Chi compra il
    propulsore ha solo quello.
  * **Hypercar.** Una LMH e' tutta della casa; una LMDh nasce sul telaio di uno
    dei quattro fornitori, con l'ibrido uguale per tutti: costa meno e si tocca
    meno. In tutti e due i casi le modifiche di prestazione sono contate, i
    jolly. Quelle per farla durare no: si pagano e basta.
  * **LMGT3.** La macchina e' di un cliente: si puo' solo metterla a punto.

I numeri dei gettoni e dei jolly sono quelli annunciati dalla FIA; dal 2030 in
poi, dove le regole non ci sono ancora, sono una stima. Le squadre del computer
li spendono con le stesse regole.
"""
from __future__ import annotations

import random
import zlib

from . import economy

# (nome, gettoni nel ciclo, M$, gare di lavoro, punti di tetto, a cosa serve)
AREE_FE = {
    "motore": ("Motore", 1, 4.0, 6, 1.8, "piu' coppia e meno calore, a parita' di energia"),
    "inverter": ("Inverter", 1, 2.6, 5, 1.4, "meno energia persa fra batteria e ruote"),
    "cambio": ("Cambio", 1, 2.0, 4, 1.0, "meno attriti e meno peso dietro"),
    "meccanica": ("Scatola e sospensioni", 2, 1.3, 3, 0.6, "trazione in uscita di curva"),
    "elettrica": ("Impianto elettrico", 2, 1.2, 3, 0.6, "cavi e centraline piu' leggeri"),
    "idraulica": ("Idraulica", 2, 0.8, 2, 0.4, "frenata piu' costante"),
}
AREE_WEC = {
    "aero": ("Carrozzeria", 1, 5.0, 3, 1.5, "piu' carico dentro alla finestra permessa"),
    "motore": ("Motore", 1, 6.0, 3, 1.2, "consuma meno a parita' di potenza"),
    "sospensioni": ("Sospensioni", 1, 2.6, 2, 1.0, "tratta meglio le gomme sui turni lunghi"),
    "freni": ("Freni", 1, 2.2, 2, 0.8, "si cambiano una volta di meno in 24 ore"),
    "raffreddamento": ("Raffreddamento", 1, 2.0, 2, 0.7, "gira col motore pieno anche al caldo"),
    "elettronica": ("Elettronica", 1, 2.5, 2, 0.8, "trazione e recupero lavorano insieme"),
}
CONCETTI = {             # (nome, resa, quanto e' facile che vada male)
    "prudente": ("Prudente", 0.80, 0.05),
    "equilibrato": ("Equilibrato", 1.00, 0.16),
    "estremo": ("Estremo", 1.28, 0.34),
}
TELAI = ("Dallara", "Multimatic", "Oreca", "Ligier")
TIPI = {
    "lmh": ("LMH", "tutta nostra, telaio e ibrido compresi"),
    "lmdh": ("LMDh", "telaio di un fornitore, ibrido uguale per tutti"),
}
# quello che le case fanno davvero: serve solo per i programmi gia' aperti
_CASE = {"ferrari": ("lmh", ""), "aston": ("lmh", ""), "aston_martin": ("lmh", ""),
         "mclaren": ("lmdh", "Dallara"), "cadillac": ("lmdh", "Dallara"),
         "alpine": ("lmdh", "Oreca")}
SCONTO_LMDH = 0.72       # quanto costa una stagione in confronto a una LMH
MURO_TIPO = {"lmh": 1.2, "lmdh": -0.6}
RESTA = 0.85             # quello che resta di un vantaggio l'anno dopo
SUBITO = 0.6             # quanto di una modifica si vede appena montata
TENUTA_MAX = 0.40        # piu' di cosi' non si toglie il rischio di fermarsi
DURATA = 1.3             # M$: rifare una prova di durata
ASSETTO = 0.45           # M$: due giorni di prove con una GT di serie
SOFTWARE_MAX = 2.0
STORIA = 10


def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


# ------------------------------------------------------------------- lo stato
def ciclo_fe(anno: int) -> tuple:
    """Il quadriennio di omologazione in cui cade quest'anno: (primo, ultimo)."""
    primo = 2026 + 4 * max(0, (anno - 2026) // 4)
    return primo, primo + 3


def finestra_wec(anno: int) -> tuple:
    """(primo anno, ultimo, jolly) della finestra in corso."""
    if anno <= 2027:
        return 2021, 2027, 5
    if anno <= 2029:
        return 2028, 2029, 2
    primo = 2030 + 5 * ((anno - 2030) // 5)
    return primo, primo + 4, 5


def fe(gs, team) -> dict:
    s = team.fe_tecnica
    if not s:
        s = team.fe_tecnica = {"ciclo": ciclo_fe(gs.season)[0], "anno": gs.season, "usati": {},
                               "muro": 0.0, "software": 0.0, "quota": 0.5, "lavori": [],
                               "storia": [], "auto": False}
    _anno(gs, s, ciclo_fe(gs.season)[0])
    return s


def wec(gs, team) -> dict:
    s = team.wec_tecnica
    if not s:
        tipo, telaio = _CASE.get(team.id, ("lmh", "") if team.works else ("lmdh", "Multimatic"))
        s = team.wec_tecnica = nuova_wec(gs, tipo, telaio)
    if "forma" not in s:
        # una partita di prima: la macchina e' quella classica, e la prima
        # carrozzeria la si disegna senza spendere jolly
        s.update(forma={}, prima=True, sapere=0.0, cantiere=None)
    _anno(gs, s, finestra_wec(gs.season)[0])
    return s


def nuova_wec(gs, tipo: str, telaio: str) -> dict:
    return {"ciclo": finestra_wec(gs.season)[0], "anno": gs.season, "usati": {}, "muro": 0.0,
            "tenuta": 0.06 if tipo == "lmdh" else 0.0, "tipo": tipo, "telaio": telaio,
            "lavori": [], "storia": [], "auto": False,
            # la forma (core.prototipo): `prima` vuol dire che non e' ancora omologata
            "forma": {}, "prima": True, "sapere": 0.0, "cantiere": None}


def _anno(gs, s: dict, ciclo: int) -> None:
    """Gli anni passano: gli altri raggiungono, e a fine ciclo si riomologa."""
    while s["anno"] < gs.season:
        s["anno"] += 1
        s["muro"] = round(s["muro"] * RESTA, 3)
        if "software" in s:
            s["software"] = round(s["software"] * 0.70, 3)
    if s["ciclo"] != ciclo:
        s["ciclo"], s["usati"] = ciclo, {}
        if "tipo" in s:
            # si riomologa: la hypercar si puo' ridisegnare, ma e' una macchina
            # nuova e quello che si sapeva della vecchia vale meta'
            s["prima"], s["sapere"] = True, round(float(s.get("sapere", 0.0)) * .5, 3)


def costruttore(team) -> bool:
    return bool(team.fe_costruttore)


def aree(serie: str) -> dict:
    return AREE_FE if serie == "fe" else AREE_WEC


def stato(gs, team, serie: str) -> dict:
    return fe(gs, team) if serie == "fe" else wec(gs, team)


def rimasti(gs, team, serie: str, area: str = "") -> int:
    """I gettoni di quell'area in Formula E; i jolly, tutti insieme, in Hypercar."""
    s = stato(gs, team, serie)
    if serie == "fe":
        return AREE_FE[area][1] - int(s["usati"].get(area, 0)) if area else sum(
            v[1] - int(s["usati"].get(k, 0)) for k, v in AREE_FE.items())
    return finestra_wec(gs.season)[2] - sum(int(v) for v in s["usati"].values())


# --------------------------------------------------------------- si comincia
def puo(gs, team, serie: str, area: str) -> tuple:
    s = stato(gs, team, serie)
    if serie == "fe" and not costruttore(team):
        return False, "Il propulsore lo compriamo: qui si lavora solo sul software."
    if serie == "wec" and team.wec_classe != "hypercar":
        return False, "La GT e' di un cliente: si puo' solo metterla a punto."
    if any(x["area"] == area for x in s["lavori"]):
        return False, "Ci stiamo gia' lavorando."
    if len(s["lavori"]) >= 2:
        return False, "Due lavori aperti sono gia' tanti, per questo reparto."
    if rimasti(gs, team, serie, area) <= 0:
        fine = (ciclo_fe(gs.season) if serie == "fe" else finestra_wec(gs.season))[1]
        return False, f"{'Gettoni' if serie == 'fe' else 'Jolly'} finiti fino al {fine}."
    return economy.can_afford(team, aree(serie)[area][2], gs, check_cap=False)


def comincia(gs, team, serie: str, area: str, concetto: str = "equilibrato") -> tuple:
    ok, why = puo(gs, team, serie, area)
    if not ok:
        return False, why
    s = stato(gs, team, serie)
    nome, _n, costo, gare, _g, _d = aree(serie)[area]
    team.add_expense(f"{nome}, nuova omologazione", costo, in_cap=False,
                     category="formulae" if serie == "fe" else "wec")
    s["usati"][area] = int(s["usati"].get(area, 0)) + 1
    s["lavori"].append({"area": area, "concetto": concetto, "gare": float(gare),
                        "tot": gare, "anno": gs.season})
    che = "Gettone" if serie == "fe" else "Jolly"
    return True, f"{che} speso su: {nome.lower()}. Fra {gare} gare e' in macchina."


def ritmo_fe(gs, team) -> float:
    """Quanto corre l'officina, con la gente che il software non si prende."""
    return round(1.4 - 0.8 * fe(gs, team)["quota"], 3)


def _finito(gs, team, serie: str, x: dict, n: int) -> str:
    nome, _n, _c, _gare, punti, _d = aree(serie)[x["area"]]
    _nome, resa, rischio = CONCETTI[x["concetto"]]
    r = _dado(serie, gs.seed, gs.season, team.id, x["area"], x["anno"], n)
    male = r.random() < rischio
    g = punti * resa * (r.uniform(-0.15, 0.25) if male else r.uniform(0.85, 1.12))
    s = stato(gs, team, serie)
    s["muro"] = round(s["muro"] + g, 3)
    campo = "fe_livello" if serie == "fe" else "wec_livello"
    setattr(team, campo, round(max(1.0, getattr(team, campo) + SUBITO * g), 2))
    if serie == "wec":
        su = {"raffreddamento": .05, "freni": .04}.get(x["area"], 0.0)
        su += {"prudente": .02, "estremo": -.05}.get(x["concetto"], 0.0)
        s["tenuta"] = round(max(0.0, min(TENUTA_MAX, s["tenuta"] + su)), 3)
    s["storia"] = (s["storia"] + [{"area": x["area"], "concetto": x["concetto"],
                                   "punti": round(g, 2), "anno": gs.season}])[-STORIA:]
    return (f"{nome}: " + ("non ha dato quello che prometteva" if male else "in macchina")
            + f", {g:+.1f} al programma {'Formula E' if serie == 'fe' else 'endurance'}.")


# ------------------------------------------------------------ dopo ogni gara
def dopo_gara(gs, team, serie: str) -> None:
    """Un passo avanti sui lavori aperti. La chiama il programma quando cresce."""
    from . import ruoli
    s = stato(gs, team, serie)
    if ruoli.gestita(gs, team) or s["auto"]:
        _da_solo(gs, team, serie)
    passo = ritmo_fe(gs, team) if serie == "fe" else 1.0
    restano = []
    for i, x in enumerate(s["lavori"]):
        x["gare"] = round(x["gare"] - passo, 3)
        if x["gare"] > 0.001:
            restano.append(x)
            continue
        m = _finito(gs, team, serie, x, i)
        if team.is_player:
            gs.push(m, "tecnico")
    s["lavori"] = restano
    from . import esperienza, prototipo
    esperienza.dopo_gara(gs, team, serie)
    if serie == "wec":
        m = prototipo.dopo_gara(gs, team, s)
        if m and team.is_player:
            gs.push(m, "tecnico")
    if serie == "fe":
        # il software non finisce mai: una versione dopo l'altra
        chi = 1.0 if costruttore(team) else 0.5
        su = 0.17 * s["quota"] * chi * min(1.2, team.fe_ingegneri / 45.0)
        s["software"] = round(min(SOFTWARE_MAX, s["software"] + su), 3)


def _da_solo(gs, team, serie: str) -> None:
    """Il reparto spende i gettoni con criterio: il pezzo che rende di piu' per
    quello che costa, e mai tutti nel primo anno."""
    s = stato(gs, team, serie)
    if serie == "wec":
        from . import prototipo
        prototipo.da_solo(gs, team, s)
    primo, ultimo = (ciclo_fe(gs.season) if serie == "fe" else finestra_wec(gs.season)[:2])
    if serie == "wec" and team.wec_classe != "hypercar":
        return
    r = _dado("auto", serie, gs.seed, gs.season, gs.round, team.id, s["muro"], len(s["storia"]))
    tot = sum(v[1] for v in AREE_FE.values()) if serie == "fe" else finestra_wec(gs.season)[2]
    spesi = sum(int(v) for v in s["usati"].values())
    # chi entra a meta' finestra ha gli stessi jolly e meno anni per usarli
    quota = (gs.season - max(primo, 2026) + 1) / max(1, ultimo - max(primo, 2026) + 1)
    if s["lavori"] or spesi >= tot * quota or r.random() > 0.35:
        return
    if economy.war_chest(gs, team) < 15.0:
        return
    voci = [k for k in aree(serie) if puo(gs, team, serie, k)[0]
            and (serie == "fe" or not s["usati"].get(k))]
    if voci:
        k = max(voci, key=lambda a: aree(serie)[a][4] / aree(serie)[a][2] ** .5
                * r.uniform(.8, 1.2))
        comincia(gs, team, serie, k, r.choice(("prudente", "equilibrato", "equilibrato",
                                               "estremo")))


# ----------------------------------------------------- quello che non si conta
def prova_durata(gs, team) -> tuple:
    """Trenta ore di fila: non rende piu' veloci, fa arrivare in fondo."""
    s = wec(gs, team)
    if s.get("durata") == [gs.season, _tappa(gs)]:
        return False, "Una prova cosi' fra una gara e l'altra basta e avanza."
    if s["tenuta"] >= TENUTA_MAX - 0.005:
        return False, "Quello che poteva rompersi si e' gia' rotto in prova."
    costo = costo_durata(gs, team)
    ok, why = economy.can_afford(team, costo, gs, check_cap=False)
    if not ok:
        return False, why
    team.add_expense("Prova di durata", costo, in_cap=False, category="wec")
    s["durata"] = [gs.season, _tappa(gs)]
    su = 0.09 * (1.0 - s["tenuta"] / TENUTA_MAX)
    s["tenuta"] = round(min(TENUTA_MAX, s["tenuta"] + su), 3)
    return True, (f"Trenta ore fatte: il rischio di fermarsi scende del "
                  f"{s['tenuta'] * 100:.0f}% in tutto.")


def costo_durata(gs, team) -> float:
    if team.wec_classe != "hypercar":
        return 0.5
    return DURATA if wec(gs, team)["tipo"] == "lmh" else round(DURATA * .75, 2)


def prova_assetto(gs, team) -> tuple:
    """L'unica cosa che si puo' fare su una GT: capirla meglio."""
    s = wec(gs, team)
    if team.wec_classe == "hypercar":
        return False, "Questa e' per le GT dei clienti."
    if s.get("assetto") == [gs.season, _tappa(gs)]:
        return False, "Per questa gara le prove le abbiamo gia' fatte."
    ok, why = economy.can_afford(team, ASSETTO, gs, check_cap=False)
    if not ok:
        return False, why
    team.add_expense("Prove di assetto GT", ASSETTO, in_cap=False, category="wec")
    s["assetto"] = [gs.season, _tappa(gs)]
    s["muro"] = round(min(2.0, s["muro"] + .30), 3)
    team.wec_livello = round(team.wec_livello + .30, 2)
    return True, "Due giorni di prove: adesso la macchina la conosciamo meglio."


def _tappa(gs) -> int:
    return int((getattr(gs, "wec_stato", None) or {}).get("round", 0))


# ------------------------------------------------------ quello che gli altri leggono
def spinta_fe(gs, team) -> float:
    """Quanto il lavoro fatto alza il tetto del programma elettrico."""
    if not team.fe_nome:
        return 0.0
    s = fe(gs, team)
    from . import esperienza
    return s["muro"] + s["software"] + esperienza.spinta(gs, team, "fe")


def spinta_wec(gs, team) -> float:
    if not team.wec_nome:
        return 0.0
    s = wec(gs, team)
    from . import esperienza, prototipo
    su = s["muro"] + esperienza.spinta(gs, team, "wec")
    if team.wec_classe != "hypercar":
        return su
    return su + MURO_TIPO[s["tipo"]] + prototipo.valore(gs, team)


def tenuta(gs, team) -> float:
    return wec(gs, team)["tenuta"] if team is not None and team.wec_nome else 0.0


def sconto(gs, team, cl: str = "") -> float:
    """Una LMDh costa meno: il telaio e l'ibrido li ha gia' pagati qualcun altro."""
    if (cl or team.wec_classe) != "hypercar" or not team.wec_nome:
        return 1.0
    return SCONTO_LMDH if wec(gs, team)["tipo"] == "lmdh" else 1.0
