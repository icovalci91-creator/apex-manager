"""I lunghi del venerdi': quanto dura davvero la gomma, questo fine settimana.

Il muretto sa quanto dovrebbe durare una mescola qui: lo dicono il circuito, la
temperatura e la macchina. Ma l'asfalto di quel venerdi' non e' quello dei conti:
una stesura nuova, un cordolo che taglia, una partita di gomme un po' diversa. Fra
quello che si credeva e quello che succede ballano otto o dieci giri su cento, e
l'unico modo di saperlo prima della domenica e' farci un lungo sopra.

Ogni lungo e' una misura, e una misura ha un errore: piu' giri si fanno e piu' e'
bravo chi legge i dati, meno sbaglia. E siccome buona parte di quello che cambia e'
l'asfalto, che vale per tutte e tre le mescole, un lungo sulla media dice qualcosa
anche della dura. Il conto e' un filtro di Kalman con tre numeri dentro, uno per
mescola: la stima, e quanto ci si puo' fidare.

Chi il venerdi' non gira - o gira sulla mescola che la domenica non usera' - il piano
lo fa a occhio, e in gara scopre la verita' con gli altri.
"""
from __future__ import annotations

import math
import random
from types import SimpleNamespace

from ..core import tyres

COMUNE = 0.075        # quanto balla l'asfalto, che vale per tutte e tre
PROPRIA = 0.050       # e quanto balla ogni mescola per conto suo
ERRORE_LUNGO = 0.130  # l'errore di un lungo da dieci giri letto da un reparto medio
GIRI_UTILI = 4        # sotto questi giri un lungo non misura niente

# Il limite di giri. Di solito lo si sa prima; ma se il venerdi' le gomme si
# rovinano molto piu' del previsto su una pista che le carica, il fornitore lo
# impone fra il venerdi' e la domenica. A Losail nel 2023 ando' cosi'.
LIMITE_CONSUMO = 0.70
LIMITE_VITA = 0.86
LIMITE_QUOTA = 0.47


def sorteggia(gs, ws) -> None:
    """Come si comporteranno le gomme questo fine settimana. Non lo sa nessuno."""
    pista = gs.rng.gauss(0.0, COMUNE)
    ws.vita_vera = {m: round(max(0.72, min(1.28, 1.0 + pista + gs.rng.gauss(0.0, PROPRIA))), 4)
                    for m in tyres.MESCOLE}
    ws.lunghi = {}
    ws.limite_giri = tyres.limite(ws.track)


def _quaderno(ws, team_id: str) -> dict:
    q = ws.lunghi.get(team_id)
    if q is None:
        c, p = COMUNE ** 2, PROPRIA ** 2
        q = ws.lunghi[team_id] = {
            "x": [0.0, 0.0, 0.0],
            "p": [[c + (p if i == j else 0.0) for j in range(3)] for i in range(3)],
            "giri": {}}
    return q


def stima(ws, team_id: str) -> dict:
    """Per ogni mescola (quanto dura contro il previsto, quanto si puo' sbagliare)."""
    if team_id not in (getattr(ws, "lunghi", None) or {}):
        s = math.hypot(COMUNE, PROPRIA)
        return {m: (1.0, s) for m in tyres.MESCOLE}
    q = ws.lunghi[team_id]
    return {m: (1.0 + q["x"][i], math.sqrt(max(0.0, q["p"][i][i])))
            for i, m in enumerate(tyres.MESCOLE)}


def _misura(ws, team_id: str, mescola: str, letta: float, errore: float, giri: int) -> None:
    q = _quaderno(ws, team_id)
    i, x, p = tyres.MESCOLE.index(mescola), q["x"], q["p"]
    s = p[i][i] + errore ** 2
    k = [p[j][i] / s for j in range(3)]
    scarto = (letta - 1.0) - x[i]
    q["x"] = [round(x[j] + k[j] * scarto, 5) for j in range(3)]
    q["p"] = [[p[a][b] - k[a] * p[i][b] for b in range(3)] for a in range(3)]
    q["giri"][mescola] = int(q["giri"].get(mescola, 0)) + int(giri)


def lungo(gs, ws, team, pilota, mescola: str, giri: int) -> None:
    """Un lungo finito: si leggono i dati e si aggiorna quello che si crede."""
    if giri < GIRI_UTILI or mescola not in tyres.MESCOLE or not ws.vita_vera:
        return
    bravura = (0.5 * team.setup_strength + 0.5 * pilota.feedback) / 100.0
    errore = ERRORE_LUNGO * math.sqrt(10.0 / giri) * (1.55 - 0.85 * bravura)
    _misura(ws, team.id, mescola, ws.vita_vera[mescola] + gs.rng.gauss(0.0, errore),
            errore, giri)


def scelta(gs, ws, driver_id: str) -> str:
    """Su che mescola fa il lungo questa macchina, nella prossima sessione.

    Se il giocatore l'ha scritto si fa quello. Se no le due macchine si dividono il
    lavoro: ognuna prende la mescola di cui si sa meno, fra quelle che la domenica
    servono e di cui avanza un treno, e la seconda non rifa' il lavoro della prima.
    """
    voluta = (getattr(ws, "lungo_scelto", None) or {}).get(driver_id, "")
    st = tyres.stock_of(ws, driver_id)
    if voluta in tyres.MESCOLE and st.get(voluta, 0) > 0:
        return voluta
    team = next((t for t in gs.teams.values() if driver_id in t.drivers), None)
    if team is None:
        return "medium"
    tenute = tyres.reserves(ws.track, tyres.tenuta_di(gs, ws, driver_id))
    sa = stima(ws, team.id)
    peso = {"medium": 1.0, "hard": 0.97, "soft": 0.75}
    voti = sorted(tyres.MESCOLE, key=lambda m: -sa[m][1] * peso[m])
    libere = [m for m in voti if st.get(m, 0) > tenute[m]] or \
             [m for m in ("medium", "hard", "soft") if st.get(m, 0) > 0] or ["medium"]
    seconda = team.drivers.index(driver_id) % 2
    return libere[min(seconda, len(libere) - 1)]


def macchina_tipo(gs, ws, team):
    """Come questa squadra tratta le gomme qui, per i conti che si fanno senza una gara."""
    from . import gomme as GO
    from . import pace
    from ..core import driving
    d = next(iter(gs.drivers_of(team.id)), None)
    if d is None:
        return None
    dolci = [GO.dolcezza(t.car) for t in gs.teams.values()]
    cura, asse = GO.carattere(team, ws.track, driving.setup_of(team, d),
                              team.car.optimal_setup(ws.track, d, pace.of_weekend(ws, "gp")),
                              sum(dolci) / max(1, len(dolci)))
    return SimpleNamespace(tyre_skill=d.tyre_mgmt, stima_vita=None, cura_gomme=cura,
                           asse_gomme=asse, stock=None)


def previsione(gs, ws, team) -> list:
    """(mescola, giri attesi in gara, di quanto si puo' sbagliare), dalla morbida."""
    from . import weekend as W
    e = macchina_tipo(gs, ws, team)
    if e is None:
        return []
    deg = float((gs.regulations.get("tyres") or {}).get("deg_multiplier", 1.0))
    s = stima(ws, team.id)
    fuori = []
    for m in tyres.MESCOLE:
        base = W.stint_atteso(ws.track, e, ws.weather.track_temp, 1.0, m, deg)
        fuori.append((m, base * s[m][0], base * s[m][1]))
    return fuori


# Il venerdi' senza schermo: i lunghi che il programma prevede, sessione per
# sessione, sulla gomma scelta e su quella della simulazione di qualifica.
PROGRAMMA = ((14, 12), (14, 12), (14, 0))


def giri_fatti(gs, ws, team, turno=None) -> list:
    """(pilota, mescola, giri) di ogni lungo di questa squadra nella sessione."""
    fatti = []
    for did in team.drivers:
        d = gs.drivers.get(did)
        if d is None:
            continue
        if turno is None:
            primo, secondo = PROGRAMMA[min(ws.practice_done, len(PROGRAMMA) - 1)]
            fatti += [(d, scelta(gs, ws, did), primo), (d, "soft", secondo)]
            continue
        p = turno.piste.get(did)
        for i, c in enumerate(p.corse if p is not None else ()):
            if c.tipo == "passo" and i <= p.indice:
                fatti.append((d, c.mescola, c.giri if i < p.indice else p.giri_fatti))
    return fatti


def chiudi_sessione(gs, ws, turno=None) -> list:
    """A fine sessione tutti i reparti leggono i loro lunghi. Ritorna le righe
    per il nostro muretto."""
    if not getattr(ws, "vita_vera", None):
        return []
    acqua = ws.weather.wet > 0.05            # sul bagnato non si misura niente
    for team in gs.teams.values():
        for d, m, giri in ([] if acqua else giri_fatti(gs, ws, team, turno)):
            lungo(gs, ws, team, d, m, giri)
    note = []
    ultima = ws.practice_done + 1 >= (1 if getattr(ws.track, "sprint", False) else 3)
    if ultima and not ws.limite_giri:
        _forse_limite(gs, ws, note)
    return note


def _forse_limite(gs, ws, note: list) -> None:
    pista = ws.track
    if float(pista.traits.get("tyre_wear", 0.5)) < LIMITE_CONSUMO:
        return
    if sum(ws.vita_vera.values()) / 3.0 > LIMITE_VITA:
        return
    ws.limite_giri = int(math.ceil(pista.laps * LIMITE_QUOTA))
    testo = (f"Le gomme del venerdi' tornano rovinate: il fornitore impone un massimo di "
             f"{ws.limite_giri} giri per treno.")
    note.append(testo)
    gs.push(f"{pista.gp}: {testo}", "regole")


def in_gara(sim, e) -> None:
    """Quando si toglie un treno lo si misura, e la domenica si smette di stimare:
    la seconda meta' della gara la si corre sapendo com'e' andata la prima."""
    if e.tyre not in tyres.MESCOLE or e.giri_gomma < 6 or e.stima_vita is None:
        return
    vera = sim.vita_vera.get(e.tyre, 1.0)
    for x in sim.entrants:
        if x.team_id == e.team_id and x.stima_vita is not None:
            prima = x.stima_vita.get(e.tyre, 1.0)
            for m in tyres.MESCOLE:
                x.stima_vita[m] = (x.stima_vita.get(m, 1.0)
                                   + (0.85 if m == e.tyre else 0.45) * (vera - prima))


def prepara(ws, entranti: list) -> None:
    """Ogni macchina parte sapendo quello che sa il suo muretto."""
    if not getattr(ws, "vita_vera", None):
        return
    for e in entranti:
        s = stima(ws, e.team_id)
        e.stima_vita = {m: v for m, (v, _i) in s.items()}
        e.dubbio_vita = {m: i for m, (_v, i) in s.items()}


def dopo_la_gara(ws, sim) -> None:
    """I treni tornano nel camion coi loro giri: la sprint consuma gomme che la
    domenica non si riavranno nuove."""
    if not getattr(ws, "tyre_stock", None):
        return
    for e in sim.entrants:
        if e.stock is not None:
            ws.tyre_stock[e.driver_id] = dict(e.stock)
        usati = [list(u) for u in (e.usati or ())]
        if e.tyre in tyres.MESCOLE:
            usati.append([e.tyre, round(min(1.5, e.tyre_age / max(1.0, e.tyre_life)), 3),
                          int(round(e.giri_treno + e.giri_gomma))])
        ws.tyre_used[e.driver_id] = usati
        if e.tyre in tyres.MESCOLE and getattr(ws, "vita_vera", None) and e.giri_gomma >= 8:
            # la sprint e' il lungo piu' onesto del fine settimana: si corre davvero
            _misura(ws, e.team_id, e.tyre, ws.vita_vera[e.tyre]
                    + random.Random(f"{e.driver_id}{ws.gara}").gauss(0.0, 0.035),
                    0.035, int(e.giri_gomma))
