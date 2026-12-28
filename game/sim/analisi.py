"""L'analisi del giorno dopo: com'e' andata la gara, giro per giro.

La classifica dice dove si e' arrivati, non perche'. Il perche' sta in tre
cose che in gara passano e non tornano: chi era davanti a ogni giro, quanto si
era staccati, e che passo si e' tenuto con ogni treno di gomme. La simulazione
le vede tutte, quindi basta annotarle mentre corre: di ogni macchina l'ora in
cui taglia il traguardo e la gomma con cui ha fatto quel giro. Tutto il resto
si ricava da li'.

Si tiene l'ultima gara sola, dentro alla partita: una stagione intera
peserebbe quanto tutto il resto del salvataggio.
"""
from __future__ import annotations

import statistics

LETTERE = {"soft": "S", "medium": "M", "hard": "H", "inter": "I", "wet": "W"}
NOMI = {v: k for k, v in LETTERE.items()}


class Registro:
    """Quello che si annota durante la gara. Non tocca niente: scrive e basta."""

    def __init__(self):
        self.auto: dict = {}
        self.neutri: set = set()      # i giri del primo corsi dietro la safety car

    def _di(self, e) -> dict:
        return self.auto.setdefault(e.driver_id, {"t": [], "g": "", "soste": []})

    def giro(self, e, quando: float, neutro: bool) -> None:
        v = self._di(e)
        v["t"].append(round(quando, 2))
        v["g"] += LETTERE.get(getattr(e, "tyre", ""), "-")
        if neutro:
            self.neutri.add(e.lap)

    def sosta(self, e) -> None:
        self._di(e)["soste"].append(e.lap)


def da_gara(gs, sim, titolo: str) -> dict:
    """La gara finita, in una forma che si salva."""
    auto = []
    ordine = sim.result_order() if hasattr(sim, "result_order") else sim.order()
    for pos, e in enumerate(ordine, 1):
        v = sim.registro.auto.get(e.driver_id) or {"t": [], "g": "", "soste": []}
        t = gs.teams.get(e.team_id)
        auto.append({
            "id": e.driver_id, "nome": e.name, "sigla": e.code,
            "squadra": getattr(e, "squadra", "") or (t.short if t else ""),
            "colore": [int(c) for c in e.colour], "nostra": bool(e.is_player),
            "griglia": e.grid, "arrivo": pos,
            "ritiro": e.dnf_reason if e.status == "retired" else "",
            "t": v["t"], "g": v["g"], "soste": v["soste"]})
    return {"titolo": titolo, "stagione": gs.season,
            "giri": max((len(a["t"]) for a in auto), default=0),
            "neutri": sorted(sim.registro.neutri), "auto": auto}


def posizioni(dati: dict) -> dict:
    """{pilota: [griglia, posto al giro 1, al giro 2, ...]}."""
    out = {a["id"]: [a["griglia"]] for a in dati["auto"]}
    for giro in range(dati["giri"]):
        passati = sorted((a["t"][giro], a["id"]) for a in dati["auto"] if len(a["t"]) > giro)
        for posto, (_t, chi) in enumerate(passati, 1):
            out[chi].append(posto)
    return out


def distacchi(dati: dict) -> dict:
    """{pilota: [secondi dal primo a ogni giro]}: l'ora del primo che passa a
    quel giro e' lo zero."""
    out: dict = {a["id"]: [] for a in dati["auto"]}
    for giro in range(dati["giri"]):
        ore = [a["t"][giro] for a in dati["auto"] if len(a["t"]) > giro]
        primo = min(ore)
        for a in dati["auto"]:
            if len(a["t"]) > giro:
                out[a["id"]].append(a["t"][giro] - primo)
    return out


def _tempi(a: dict) -> list:
    return [b - c for b, c in zip(a["t"], [0.0] + a["t"])]


def stint(dati: dict, a: dict) -> list:
    """I pezzi di gara di una macchina, uno per treno di gomme.

    Il passo e' la mediana dei giri buoni: fuori quello della partenza, quelli
    di uscita dai box e quelli dietro la safety car, che raccontano altro. Il
    calo e' quanto si perde a ogni giro in piu' sulle stesse gomme, con dentro
    la benzina che se ne va: puo' anche venire negativo.
    """
    tempi, neutri = _tempi(a), set(dati["neutri"])
    tagli = [0] + [s for s in a["soste"] if 0 < s < len(a["t"])] + [len(a["t"])]
    out = []
    for da, fino in zip(tagli, tagli[1:]):
        if fino <= da:
            continue
        buoni = [(g, tempi[g]) for g in range(da, fino)
                 if g != da and (g + 1) not in neutri and g not in neutri]
        passo = statistics.median(t for _g, t in buoni) if buoni else None
        calo = None
        if passo is not None:
            # un errore o un duello perso non e' gomma che cala
            puliti = [(g, t) for g, t in buoni if t < passo + 2.5]
            if len(puliti) >= 6:
                calo = statistics.linear_regression([g for g, _t in puliti],
                                                    [t for _g, t in puliti]).slope
        out.append({"gomma": NOMI.get(a["g"][da], ""), "da": da + 1, "a": fino,
                    "passo": passo, "calo": calo})
    return out


def persi_ai_box(dati: dict, a: dict) -> float:
    """Quanto sono costate le soste, dal passo che si aveva attorno."""
    tempi, tot = _tempi(a), 0.0
    for s in a["soste"]:
        if not 0 < s < len(tempi):
            continue
        attorno = tempi[max(1, s - 4):s] + tempi[s + 1:s + 5]
        if attorno:
            tot += max(0.0, tempi[s] - statistics.median(attorno))
    return tot


def _posti(n: int) -> str:
    if abs(n) == 1:
        return "un posto " + ("guadagnato" if n > 0 else "perso")
    return f"{abs(n)} posti " + ("guadagnati" if n > 0 else "persi")


def _passo_medio(dati: dict, a: dict) -> float:
    """Il passo di tutta la gara: ogni treno pesa quanto e' durato."""
    pezzi = [(s["passo"], s["a"] - s["da"] + 1) for s in stint(dati, a) if s["passo"]]
    giri = sum(n for _p, n in pezzi)
    return sum(p * n for p, n in pezzi) / giri if giri else 0.0


def letture(dati: dict) -> list:
    """Due righe per ognuna delle nostre: quello che un ingegnere direbbe
    guardando i grafici, detto a parole."""
    out, pos = [], posizioni(dati)
    primo = dati["auto"][0] if dati["auto"] else None
    for a in dati["auto"]:
        if not a["nostra"]:
            continue
        righe = pos[a["id"]]
        if a["ritiro"]:
            out.append(f"{a['nome']}: fermo dopo {len(a['t'])} giri ({a['ritiro']}), "
                       f"era {righe[-1]}o.")
            continue
        via = righe[0] - righe[1] if len(righe) > 1 else 0
        dopo = righe[1] - a["arrivo"] if len(righe) > 1 else 0
        pezzi = [f"{_posti(n)} {quando}" for n, quando in
                 ((via, "al primo giro"), (dopo, "nel resto della gara")) if n]
        if not pezzi:
            pezzi.append("finisce dov'era partito")
        testo = f"{a['nome']}: da {a['griglia']}o a {a['arrivo']}o, " + ", ".join(pezzi) + "."
        if primo is not None and a is not primo:
            mio, suo = _passo_medio(dati, a), _passo_medio(dati, primo)
            if mio and suo:
                d = mio - suo
                verso = "lento" if d > 0 else "veloce"
                testo += f" Passo piu' {verso} di {abs(d):.2f} s al giro di chi ha vinto."
        out.append(testo)
    return out
