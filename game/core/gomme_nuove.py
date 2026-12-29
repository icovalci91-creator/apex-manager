"""Le gomme dell'anno dopo.

Le gomme cambiano ogni inverno, e una squadra non le subisce e basta. Fra maggio e
ottobre il fornitore gira coi prototipi, dopo qualche gran premio, con tre squadre per
volta: chi accetta ci mette due giorni di macchina e di meccanici, e in cambio vede
prima degli altri che gomma sara'. Il primo settembre la costruzione si congela, il
quindici dicembre si congelano le mescole, e da li' in poi e' lavoro d'inverno: chi la
gomma nuova la conosce arriva alla prima gara con la macchina gia' adatta, gli altri ci
mettono meta' stagione.

Il 2027 segue quello che e' stato deciso davvero: torna la C6, la gomma soffre di piu'
il calore, e le intermedie diventano due. Dal 2028 decide il fornitore guardando com'e'
andata: se si sono fermati tutti una volta sola la fa durare meno, se le soste sono
state troppe la fa durare di piu'.
"""
from __future__ import annotations

import random
import zlib

from . import tyres

# Da che mese le quattro prove. Le prime due servono alla costruzione, le altre due
# alle mescole. Tre squadre per volta: in un anno tocca a tutte almeno una volta.
MESI_PROVE = (5, 7, 9, 10)
SQUADRE_A_PROVA = 3
MESE_COSTRUZIONE = 9
GIORNI_PIENI = 4.0          # oltre questi giorni non c'e' piu' niente da imparare
COSTO_GIORNO = 0.22         # M$: la pista la paga il fornitore, il resto no
# Quanto in piu' consuma le gomme una macchina che non le conosce affatto, e quanto
# ne recupera a ogni gara.
NON_ADATTA = 0.20
RECUPERO_GARA = 0.10

LINEE = {
    "durare_meno": "piu' soste: gomme che durano meno",
    "durare_di_piu": "meno soste: gomme che durano di piu'",
    "stabile": "si cambia poco: la gamma va bene com'e'",
    "calore": "piu' sensibili al calore, e torna la C6",
}


def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


def stato(gs) -> dict:
    """La gomma di quest'anno e il cantiere di quella dopo."""
    g = gs.gomme
    if not g:
        g.update(gamma={n: dict(v) for n, v in tyres.SPECIFICA.items()},
                 calore=1.0, asse=0.0, salto=0.0)
    p = g.get("prossima") or {}
    if p.get("anno") != gs.season + 1:
        g["prossima"] = {"anno": gs.season + 1, "prove": {}, "linea": "",
                         "costruzione": None}
    return g


def applica(gs) -> None:
    """Scrive su ogni circuito le gomme che ci si usano quest'anno."""
    g = stato(gs)
    for t in list(gs.tracks) + list(gs.candidates):
        t.nomina = gs.nomine.get(t.id)
        t.gamma, t.gomma_calore, t.gomma_asse = g["gamma"], g["calore"], g["asse"]


# ------------------------------------------------------------- le prove
def turno(gs, giro: int | None = None) -> int | None:
    """Quale delle quattro prove cade nella settimana di questa gara, se ce n'e' una."""
    giro = gs.round if giro is None else giro
    mesi = [int(getattr(t, "month", 6)) for t in gs.tracks]
    if not 0 <= giro < len(mesi):
        return None
    for i, m in enumerate(MESI_PROVE):
        if giro == next((k for k, x in enumerate(mesi) if x >= m), -1):
            return i
    return None


def invitate(gs, quale: int) -> list:
    """Le squadre chiamate a quella prova: un giro intero, poi si ricomincia."""
    squadre = sorted(gs.teams)
    _dado("prototipi", gs.seed, gs.season).shuffle(squadre)
    return [squadre[(quale * SQUADRE_A_PROVA + k) % len(squadre)]
            for k in range(min(SQUADRE_A_PROVA, len(squadre)))]


def invito(gs, team) -> int | None:
    q = turno(gs)
    return q if q is not None and team.id in invitate(gs, q) else None


def prova(gs, team, giorni: int) -> None:
    p = stato(gs)["prossima"]["prove"]
    p[team.id] = int(p.get(team.id, 0)) + int(giorni)
    # girare con la propria macchina insegna qualcosa anche della macchina
    team.car_understanding = min(1.0, team.car_understanding
                                 + 0.006 * giorni * (1.0 - team.car_understanding))


# ------------------------------------------------- quello che si decide
def linea(gs) -> str:
    """Cosa chiedono al fornitore per l'anno dopo."""
    if gs.season + 1 == 2027:
        return "calore"
    viste = list(gs.soste_viste.values())
    if len(viste) < 5:
        return "stabile"
    media = sum(viste) / len(viste)
    return "durare_meno" if media < 1.32 else ("durare_di_piu" if media > 1.80 else "stabile")


def dopo_gara(gs) -> list:
    """Dopo ogni gran premio: tutti conoscono un po' meglio la gomma di quest'anno, e
    a settembre la costruzione di quella dopo si congela."""
    for t in gs.teams.values():
        a = float(t.gomme_adatta)
        t.gomme_adatta = round(min(1.0, a + (1.0 - a) * RECUPERO_GARA
                                   * (0.6 + 0.008 * t.setup_strength)), 4)
    p = stato(gs)["prossima"]
    mese = int(getattr(gs.tracks[min(gs.round, len(gs.tracks) - 1)], "month", 6))
    if p["costruzione"] is not None or mese < MESE_COSTRUZIONE:
        return []
    r = _dado("costruzione", gs.seed, p["anno"])
    p["linea"] = linea(gs)
    asse = round(max(-1.0, min(1.0, r.gauss(0.0, 0.55))), 2)
    p["costruzione"] = {"asse": asse}
    dove = ("l'anteriore lavora di piu'" if asse > 0.25 else
            "il posteriore lavora di piu'" if asse < -0.25 else "l'equilibrio resta quello")
    return [f"Gomme {p['anno']}: costruzione congelata, {dove}. "
            f"Indirizzo: {LINEE[p['linea']]}."]


def _gamma_nuova(gs, vecchia: dict, quale: str, r) -> dict:
    """Le mescole dell'anno dopo: meta' strada fra quelle di oggi e quelle di sempre,
    piu' quello che si e' deciso e quello che i chimici hanno trovato."""
    durata = {"durare_meno": 0.93, "durare_di_piu": 1.07, "calore": 0.98}.get(quale, 1.0)
    scossa = 0.4 if quale == "calore" else 1.0
    nuova = {}
    for n, base in tyres.SPECIFICA.items():
        v = vecchia.get(n) or base
        k = 1.0 + 0.7 * (v["durata"] / base["durata"] - 1.0)
        k = max(0.80, min(1.22, k * durata * (1.0 + scossa * r.gauss(0.0, 0.035))))
        nuova[n] = {
            "passo": round(base["passo"] + 0.6 * (v["passo"] - base["passo"])
                           + scossa * r.gauss(0.0, 0.05), 3),
            "durata": round(base["durata"] * k, 1),
            "finestra": round(base["finestra"] + 0.6 * (v["finestra"] - base["finestra"])
                              + scossa * r.gauss(0.0, 0.8), 1)}
    # la gamma resta una scala: una mescola piu' morbida va piu' forte e dura meno
    for n in range(2, len(nuova) + 1):
        a, b = nuova[n - 1], nuova[n]
        b["passo"] = round(min(b["passo"], a["passo"] - 0.25), 3)
        b["durata"] = round(min(b["durata"], a["durata"] * 0.95), 1)
        b["finestra"] = round(min(b["finestra"], a["finestra"] - 1.0), 1)
    return nuova


def preparazione(gs, team) -> float:
    """Quanto questa squadra sa gia' della gomma che verra', da 0 a 1."""
    from . import nextcar
    giorni = float(stato(gs)["prossima"]["prove"].get(team.id, 0))
    chiesto = min(1.0, nextcar.brief_of(team)["gomme"] * len(nextcar.AREE) / 2.0)
    return (0.10 + 0.40 * min(1.0, giorni / GIORNI_PIENI)
            + 0.25 * chiesto * nextcar.fidelity(team)
            + 0.25 * max(0.0, min(1.0, (team.setup_strength - 45.0) / 45.0)))


def fine_stagione(gs) -> list:
    """Il quindici dicembre: le mescole si congelano e si monta la gomma nuova. Va
    chiamata prima che l'anno cambi e che le indicazioni al reparto si azzerino."""
    g = stato(gs)
    p = g["prossima"]
    if p["costruzione"] is None:
        p["costruzione"], p["linea"] = {"asse": 0.0}, linea(gs)
    r = _dado("mescole", gs.seed, p["anno"])
    vecchio_calore, vecchio_asse = float(g["calore"]), float(g["asse"])
    nuova = _gamma_nuova(gs, g["gamma"], p["linea"], r)
    calore = (1.4 if p["linea"] == "calore" else
              max(0.7, min(2.0, 1.0 + 0.75 * (vecchio_calore - 1.0) + r.gauss(0.0, 0.12))))
    asse = float(p["costruzione"]["asse"])
    diversa = sum(abs(nuova[n]["durata"] / g["gamma"][n]["durata"] - 1.0)
                  for n in nuova) / len(nuova)
    salto = max(0.25, min(1.0, 0.25 + 0.5 * abs(calore - vecchio_calore)
                          + 0.30 * abs(asse - vecchio_asse) + 2.0 * diversa))
    for t in gs.teams.values():
        t.gomme_adatta = round(1.0 - salto * (1.0 - min(1.0, preparazione(gs, t))), 4)
    righe = [f"Gomme {p['anno']}: mescole congelate il 15 dicembre. "
             f"Indirizzo: {LINEE[p['linea']]}."]
    reg = gs.regulations.setdefault("tyres", {})
    if p["anno"] == 2027:
        reg["compounds"] = list(tyres.GAMMA)
        reg["due_intermedie"] = True
        righe.append("Le intermedie diventano due, una per la pista quasi asciutta e una "
                     "per l'acqua vera: quale montare lo decide il muretto.")
    pos = 1 + sum(1 for t in gs.teams.values() if t.gomme_adatta > gs.player.gomme_adatta)
    righe.append(f"La nostra macchina nuova le conosce al {100 * gs.player.gomme_adatta:.0f}%: "
                 f"siamo {pos}i su {len(gs.teams)}. Il resto si impara correndo.")
    g.update(gamma=nuova, calore=round(calore, 3), asse=asse, salto=round(salto, 3))
    return righe


def carica(dati: dict) -> dict:
    """Dal salvataggio: i numeri delle mescole tornano numeri, in json sono testo."""
    g = dict(dati or {})
    if g.get("gamma"):
        g["gamma"] = {int(k): dict(v) for k, v in g["gamma"].items()}
    return g
