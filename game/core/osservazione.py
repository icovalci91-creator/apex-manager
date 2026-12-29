"""Occhi sui rivali: cosa si impara guardando le macchine degli altri.

Nei fine settimana ogni squadra manda qualcuno in corsia dei box con una
macchina fotografica, e in fabbrica c'e' chi rifa' i conti sui settori e sulle
velocita' degli altri. E' tutto permesso: fotografare si puo', rilevare la forma
di un pezzo con uno scanner no. Quindi si impara per gradi, e quello che si
porta a casa non e' il pezzo: e' un'idea.

Un'idea presa da un'altra macchina rende se la nostra lavora in modo simile, e
rende poco se il resto dell'auto va dalla parte opposta. E' il motivo per cui
due squadre che copiano lo stesso fondo ne tirano fuori due cose diverse.
"""
from __future__ import annotations

import zlib

from .. import config as C
from ..model import concetti as DIS

PASSO = 0.12             # quanto si impara in un weekend di un reparto normale
QUOTA_SCELTO = 0.45      # quanta attenzione va su quello che si e' deciso di seguire
ANNO = 0.45              # la macchina dell'anno dopo la si riconosce a meta'
SOGLIA = 0.30            # sotto, si vedono solo le livree
RESA = 0.16              # quanto aggiunge a un pacchetto un'idea che ci calza


def conoscenza(team, altro) -> float:
    return float((team.osservati or {}).get(altro.id, 0.0))


def occhio(team) -> float:
    """Quanto e' bravo il reparto a leggere le macchine degli altri: 1 e' normale."""
    from . import departments
    pe = team.roles("performance_engineer")
    testa = sum(p.analysis for p in pe) / len(pe) if pe else 55.0
    gente = min(1.6, departments.headcount(team, "simulazione") / 45.0)
    return max(0.3, min(1.8, 0.6 * testa / 70.0 + 0.4 * gente))


def guardato(gs, team):
    """Chi si guarda per primo: quello scelto, o il piu' vicino davanti."""
    if team.osserva_chi in gs.teams and team.osserva_chi != team.id:
        return gs.teams[team.osserva_chi]
    ordine = sorted(gs.teams.values(), key=lambda t: -t.car.rating)
    i = ordine.index(team)
    return ordine[max(0, i - 2)] if i else ordine[1]


def dopo_gara(gs) -> list:
    msgs = []
    for team in gs.teams.values():
        q = PASSO * occhio(team)
        primo = guardato(gs, team)
        visti = dict(team.osservati or {})
        altri = [t for t in gs.teams.values() if t is not team]
        for t in altri:
            quota = QUOTA_SCELTO if t is primo else (1.0 - QUOTA_SCELTO) / (len(altri) - 1)
            v = visti.get(t.id, 0.0)
            # chi va forte lo riprendono tutti: le sue foto girano da sole
            visti[t.id] = round(v + (1.0 - v) * min(0.35, q * quota * 2.2), 4)
            if team.is_player and t is primo and v < SOGLIA <= visti[t.id]:
                msgs.append(f"Abbiamo foto e tempi a sufficienza sulla {t.short}: "
                            f"qualche idea si puo' cominciare a prendere.")
        team.osservati = visti
    return msgs


def anno_nuovo(gs) -> None:
    for team in gs.teams.values():
        team.osservati = {k: round(v * ANNO, 4) for k, v in (team.osservati or {}).items()}
        team.spunti_usati = []


def _marchio(gs, altro, part: str) -> str:
    return f"{gs.season}|{altro.id}|{part}"


def disegno_visto(gs, altro, part: str) -> dict:
    """Come sembra fatto quel pezzo, visto da fuori.

    Chi non ha ancora portato niente di suo ha comunque una macchina con le sue
    forme: si legge da dove quella vettura vuole andare.
    """
    from . import officina
    d = dict(altro.car.parts[part].disegno or {})
    vera = officina.strada(gs, altro)
    for k in DIS.SCELTE.get(part, {}):
        if k not in d:
            d[k] = round(0.7 * vera.get(f"{part}.{k}", 0.0), 2)
    d.setdefault("concetto", "equilibrato")
    return DIS.pulito(part, d)


def calza(gs, team, altro, part: str) -> float:
    """Quanto quell'idea va d'accordo col resto della nostra macchina, 0..1."""
    from . import officina
    vera = officina.strada(gs, team)
    d = disegno_visto(gs, altro, part)
    scarti = [abs(d.get(k, 0.0) - vera.get(f"{part}.{k}", 0.0))
              for k in DIS.SCELTE.get(part, {})]
    if not scarti:
        return 0.5
    return max(0.0, min(1.0, 1.15 - 0.95 * sum(scarti) / len(scarti)))


def calza_stimata(gs, team, altro, part: str) -> float:
    """Quello che ne pensa il reparto, che la strada non la conosce ancora bene."""
    from . import officina
    creduta = officina.strada_stimata(gs, team, part)
    d = disegno_visto(gs, altro, part)
    scarti = [abs(d.get(k, 0.0) - creduta.get(f"{part}.{k}", 0.0))
              for k in DIS.SCELTE.get(part, {})]
    return max(0.0, min(1.0, 1.15 - 0.95 * sum(scarti) / max(1, len(scarti))))


def resa_spunto(gs, team, tid: str, part: str) -> float:
    """Di quanto moltiplica il guadagno un pacchetto partito da quell'idea."""
    altro = gs.teams.get(tid)
    if altro is None or altro is team or part not in altro.car.parts:
        return 1.0
    if _marchio(gs, altro, part) in (team.spunti_usati or []):
        return 1.0
    k = conoscenza(team, altro)
    if k < SOGLIA:
        return 1.0
    # da chi ha un pezzo peggiore del nostro non c'e' niente da imparare
    gap = altro.car.parts[part].perf - team.car.parts[part].perf
    if gap <= 0:
        return 1.0
    # un'idea che non ci calza costa piu' di quello che porta
    q = calza(gs, team, altro, part)
    return round(1.0 + RESA * k * min(1.0, 0.35 + gap / 10.0) * (1.5 * q - 0.35), 4)


def usa(gs, team, tid: str, part: str) -> None:
    altro = gs.teams.get(tid)
    if altro is not None:
        team.spunti_usati = list(team.spunti_usati or []) + [_marchio(gs, altro, part)]


def spunti(gs, team, altro=None) -> list:
    """Le idee che si possono provare adesso, dalla piu' promettente."""
    from . import development
    fuori = []
    for t in ([altro] if altro is not None else list(gs.teams.values())):
        if t is team or conoscenza(team, t) < SOGLIA:
            continue
        for part, p in t.car.parts.items():
            gap = p.perf - team.car.parts[part].perf
            if (gap < 0.8 or development.standard(gs, part)
                    or _marchio(gs, t, part) in (team.spunti_usati or [])):
                continue
            q = calza_stimata(gs, team, t, part)
            fuori.append({"tid": t.id, "part": part, "gap": gap, "calza": q,
                          "disegno": disegno_visto(gs, t, part),
                          "voto": min(1.0, 0.35 + gap / 10.0) * (1.5 * q - 0.35)
                          * conoscenza(team, t)})
    fuori.sort(key=lambda v: -v["voto"])
    return fuori


def scegli_ia(gs, team, part: str) -> str:
    """La squadra da cui il reparto prende spunto per questo pezzo, o ""."""
    from . import development
    voci = [v for v in spunti(gs, team) if v["part"] == part and v["voto"] > 0.05]
    if not voci:
        return ""
    # un reparto poco lucido certe volte la foto giusta non la guarda
    dado = (zlib.crc32(f"spunto|{gs.seed}|{gs.season}|{gs.round}|{team.id}".encode()) % 100) / 100
    return voci[0]["tid"] if dado < development.lucidita(team) else ""


# --------------------------------------------------- cosa si sa di un rivale
PARTI_AUTO = (("lente", "curve lente"), ("medie", "curve medie"), ("veloci", "curve veloci"),
              ("trazione", "trazione"), ("frenata", "staccata"),
              ("rettilinei", "rettilinei"))


def lettura(gs, team, altro) -> list:
    """Dove quella macchina e' piu' forte della nostra, per quello che si e' visto.

    Ritorna (etichetta, secondi, di quanto si puo' sbagliare). Il margine non e'
    un ornamento: con poche foto il numero e' davvero spostato.
    """
    from . import engineering
    pista = gs.next_track or gs.tracks[-1]
    dati = engineering.grid_domains(gs, pista)
    noi, loro = dati[team.id]["domini"], dati[altro.id]["domini"]
    k = conoscenza(team, altro)
    fuori = []
    for dom, nome in PARTI_AUTO:
        if dom not in noi:
            continue
        largo = 0.16 * (1.0 - k)
        sbaglio = ((zlib.crc32(f"occhi|{gs.seed}|{gs.season}|{team.id}|{altro.id}|{dom}"
                               .encode()) % 2001) / 1000.0 - 1.0) * largo
        fuori.append((nome, noi[dom] - loro[dom] + sbaglio, largo))
    return fuori


def nome_pezzo(part: str) -> str:
    return C.CAR_PARTS[part]["label"]
