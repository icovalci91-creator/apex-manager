"""Le gare come le vede chi le guarda, non come le simula il collaudo.

    python tools/prova_dal_vivo.py
    python tools/prova_dal_vivo.py --solo pioggia eprix

Il collaudo fa correre tutto a passi di un secondo, che e' quello che fa
"Simula fino alla fine". Guardando la gara il passo e' un altro: a sessanta
fotogrammi vale un sessantesimo di secondo a x1, un quinto a x12, un terzo a
x40. Due difetti grossi sono vissuti a lungo proprio li': la pioggia annunciata
che non arrivava mai, perche' l'acqua di un passo cosi' corto si arrotondava a
zero, e gli E-Prix in cui chi era in testa a tempo scaduto non vinceva quasi
mai. Dal collaudo non si vedevano, e non si potevano vedere.

Qui si corre la stessa gara a passi diversi e si guarda quello che non deve
dipendere dal passo. Esce con 1 se qualcosa non torna. Ci mette circa un
minuto, un processo per prova.
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

PASSI = (1 / 60, 0.2, 1 / 3, 1.0)          # x1, x12, x40, e "Simula fino alla fine"


def _gara(pista: str, seme: int, squadra: str = "ferrari", durata: float = 1.0):
    from game.core import tyres
    from game.core.state import GameState
    from game.sim import session as S
    from game.sim.weekend import Weather
    gs = GameState.new_game(squadra, True, seed=seme)
    track = next(t for t in gs.tracks if t.id == pista)
    # tempo fisso e asciutto: la pioggia, quando serve, la si mette a mano
    ws = S.WeekendState(track=track, weather=Weather(track_temp=36.0, air_temp=24.0))
    tyres.allocate(gs, ws, tyres.suggested(track))
    S.run_qualifying(gs, ws, "gp")
    gs.race_distance = durata
    sim = S.make_race(gs, ws)
    sim.weather.wet = sim.meteo_target = 0.0
    sim.meteo_prog = []
    return sim


def _corri(sim, dt: float, guarda=None) -> None:
    while not sim.finished and sim.time < 12000:
        sim.update(dt)
        if guarda is not None:
            guarda(sim)
    if not sim.finished:
        raise AssertionError("la gara non finisce")


def pioggia(dt: float) -> list:
    """L'acqua annunciata arriva, e poi se ne va."""
    sim = _gara("shanghai", 1, durata=0.32)
    sim.meteo_prog = [(4, 0.7), (9, 0.0)]
    picco = [0.0]
    _corri(sim, dt, lambda s: picco.__setitem__(0, max(picco[0], s.weather.wet)))
    guai = []
    if picco[0] < 0.65:
        guai.append(f"pioggia annunciata a 0.70, arrivata a {picco[0]:.2f}")
    if sim.weather.wet > 0.02:
        guai.append(f"ha smesso di piovere e la pista e' ancora a {sim.weather.wet:.2f}")
    return guai


def tabellone(dt: float) -> list:
    """L'ordine mostrato dopo la bandiera e' quello dei risultati."""
    sim = _gara("monza", 2, durata=0.15)
    ultimo: list = []
    _corri(sim, dt, lambda s: ultimo.__setitem__(slice(None), [e.code for e in s.order()]))
    vero = [e.code for e in sim.result_order() if e.status == "finished"]
    mostrato = [c for c in ultimo if c in vero]
    return [] if mostrato == vero else [f"tabellone {mostrato[:4]}, risultato {vero[:4]}"]


def eprix(dt: float) -> list:
    """Chi e' in testa a tempo scaduto di solito vince, e nessuno ha piu' giri di lui."""
    from game.core import formulae as FE
    from game.core.state import GameState
    from game.sim import eprix as EP
    gs = GameState.new_game("ferrari", True, seed=4)
    gs.player.cash += 300
    FE.apri(gs, gs.player, "Prova")
    vinte, guai, tappe = 0, [], gs.fe_tracks[:4]
    for track in tappe:
        sim, primo = EP.make_eprix(gs, track, gs.player), [None]

        def guarda(s, primo=primo):
            if s.giri_totali is not None and primo[0] is None:
                primo[0] = s.order()[0].driver_id
        _corri(sim, dt, guarda)
        arrivo = [e for e in sim.order() if e.status == "finished"]
        vinte += arrivo[0].driver_id == primo[0]
        if arrivo[0].lap < max(e.lap for e in arrivo):
            guai.append(f"{track.id}: vince chi ha un giro in meno")
    if vinte < len(tappe) - 2:
        guai.append(f"chi era in testa a tempo scaduto vince {vinte} volte su {len(tappe)}")
    return guai


def costanza(dt: float) -> list:
    """Un pilota irregolare gira in modo irregolare, a qualunque velocita'."""
    sim = _gara("monza", 3, durata=0.35)
    tempi: dict = {}
    for i, e in enumerate(sim.entrants):
        e.consistency = 60.0 if i % 2 else 98.0

    def guarda(s):
        for e in s.entrants:
            if e.scarto_giro is not None:
                tempi.setdefault(e.driver_id, {})[e.lap] = e.scarto_giro
    _corri(sim, dt, guarda)
    largo = {c: statistics.mean(statistics.pstdev(tempi[e.driver_id].values())
                                for e in sim.entrants
                                if e.consistency == c and len(tempi[e.driver_id]) > 10)
             for c in (60.0, 98.0)}
    if largo[60.0] < largo[98.0] * 1.6:
        return [f"costanza 60: {largo[60.0]:.3f} s a giro, costanza 98: {largo[98.0]:.3f}"]
    return []


def mescole(dt: float) -> list:
    """Restare fuori con una gomma sola deve costare."""
    from game.sim import gomme
    sim = _gara("melbourne", 1, squadra="mclaren")
    for e in sim.entrants:
        if e.is_player:
            e.used_compounds = set()
            gomme.monta(sim, e, "hard")
            e.plan, e.piano_bloccato = [], True
    _corri(sim, dt)
    guai = [f"{e.name}: una mescola sola e nessuna penalita'" for e in sim.entrants
            # con la bandiera rossa la seconda mescola si monta senza fermarsi ai box
            if e.is_player and e.status == "finished" and len(e.used_compounds) < 2
            and e.penalty_total < 30.0]
    altri = [e.name for e in sim.entrants if e.status == "finished" and not e.is_player
             and sim.mescole_mancanti(e)]
    if altri:
        guai.append(f"muretti che si dimenticano la seconda mescola: {', '.join(altri)}")
    return guai


def rossa(dt: float) -> list:
    """Con la bandiera rossa ci si ferma, ci si rimette in fila e si riparte."""
    from game.sim import bandiere_gara as BG
    sim, dopo, chiesta = _gara("barcelona", 5, durata=0.6), [], [False]

    def guarda(s):
        vivi = [e for e in s.order() if e.status != "retired"]
        # se ne e' gia' uscita una vera vale quella: ce ne sta una sola a gara
        if s.leader_lap == 10 and not chiesta[0] and not s.rosse and not s.rossa_chiesta:
            chiesta[0] = True
            BG.chiedi(s, "prova")
        elif s.sospesa_t > 0 and not dopo:
            dopo.extend(e.code for e in vivi)
    _corri(sim, dt, guarda)
    guai = []
    if sim.rosse != 1 or not dopo:
        return ["la gara non si e' fermata"]
    if sim.sospesa_t > 0:
        guai.append("la gara non e' ripartita")
    if any(e.stops > 3 for e in sim.entrants):
        guai.append("qualcuno si e' fermato piu' di tre volte")
    for a in sim.registro.auto.values():
        if any(b <= c for b, c in zip(a["t"][1:], a["t"])):
            guai.append("un giro che dura meno di zero")
            break
    if len(set(dopo)) != len(dopo):
        guai.append("la griglia della ripartenza ha un doppione")
    return guai


def _bandiere(sim, dt: float, nome: str) -> list:
    """Le bandiere messe a mano una per volta, e quello che deve succedere."""
    guai, visto = [], {"orologio": None, "rossa": False, "sorpassi": 0}
    fatti = set()
    vero = sim.log

    def log(testo, tipo="info", **dati):
        if tipo == "pass" and visto.get("tutta_gialla"):
            visto["sorpassi"] += 1
        vero(testo, tipo, **dati)
    sim.log = log

    def guarda(s):
        vive = [e for e in s.entrants if e.status == "running"]
        if s.leader_lap >= 4 and "danno" not in fatti:
            fatti.add("danno")
            visto["rotta"] = vive[-1]
            vive[-1].damage = 60.0
        if s.leader_lap >= 8 and "gialla" not in fatti:
            # doppia gialla dappertutto: per due minuti non deve passare nessuno
            fatti.add("gialla")
            s.safety_car = 0.0
            from game.sim.direzione import Segnale
            s.segnali = [Segnale("doppia", k / 14, s.time + 120.0) for k in range(14)]
            visto["fine_gialla"] = s.time + 120.0
        if "gialla" in fatti:
            # chi stava gia' passando finisce la manovra
            visto["tutta_gialla"] = (visto["fine_gialla"] - 105.0 < s.time
                                     < visto["fine_gialla"] - 1.0)
        if s.leader_lap >= 14 and "rossa" not in fatti:
            fatti.add("rossa")
            from game.sim import bandiere_gara as BG
            if not s.rosse:
                BG.chiedi(s, "prova")
        if s.sospesa_t > 0:
            visto["rossa"] = True
            if visto["orologio"] is None and hasattr(s, "tempo_restante"):
                visto["orologio"] = s.tempo_restante()
            elif visto["orologio"] and abs(s.tempo_restante() - visto["orologio"]) > dt + 1e-6:
                guai.append(f"{nome}: con la rossa l'orologio va avanti")
                visto["orologio"] = 0
    _corri(sim, dt, guarda)
    rotta = visto["rotta"]
    if rotta.status == "finished" and (rotta.nera_arancio or rotta.damage > 45 or not rotta.stops):
        guai.append(f"{nome}: la macchina rotta non e' rientrata a riparare")
    if visto["sorpassi"]:
        guai.append(f"{nome}: {visto['sorpassi']} sorpassi sotto doppia gialla")
    if not visto["rossa"]:
        guai.append(f"{nome}: la bandiera rossa non ha fermato la gara")
    if sum(e.status == "finished" for e in sim.entrants) < 8:
        guai.append(f"{nome}: quasi nessuno arriva")
    return guai


def bandiere(dt: float) -> list:
    """Nera e arancione, doppia gialla e rossa, in Formula 1 e in Formula E."""
    from game.core import formulae as FE
    from game.core.state import GameState
    from game.sim import eprix as EP
    guai = _bandiere(_gara("spa", 8), dt, "Formula 1")
    gs = GameState.new_game("ferrari", True, seed=4)
    gs.player.cash += 300
    FE.apri(gs, gs.player, "Prova")
    return guai + _bandiere(EP.make_eprix(gs, gs.fe_tracks[1], gs.player), dt, "Formula E")


def endurance(dt: float) -> list:
    """La tappa finisce, chi arriva ha girato, e i punti sono quelli dell'arrivo."""
    from game.core import wec
    from game.core.state import GameState
    from game.sim import endurance as EN
    gs = GameState.new_game("ferrari", True, seed=6)
    gs.player.cash += 300
    wec.apri(gs, gs.player, "Prova", "hypercar")
    guai = []
    for _ in range(3):
        tappa = wec.prossima(gs)
        prima = {c["id"]: p for c, p, _v in wec.classifica(gs, "hypercar")}
        sim = EN.crea(gs, gs.player, tappa)
        for _passo in range(int(sim.durata / dt) + 5):
            sim.update(dt)
        primo = sim.ordine()[0]
        wec.avanza(gs, {"hypercar": EN.esito(sim)})
        presi = {c["id"]: p - prima[c["id"]] for c, p, _v in wec.classifica(gs, "hypercar")}
        attesi = sim.durata / sim.giro_s
        if not sim.finita or not 0.85 * attesi < primo.giri < 1.02 * attesi:
            guai.append(f"{tappa['id']}: {primo.giri:.0f} giri su {attesi:.0f} attesi")
        if max(presi, key=presi.get) != primo.id:
            guai.append(f"{tappa['id']}: vince {primo.id} e i punti vanno a un altro")
        if any(g > EN.GUIDA_MAX_H + 0.2 for g in (v.turno_h for v in sim.vetture)):
            guai.append(f"{tappa['id']}: qualcuno guida oltre il limite")
    return guai


PROVE = {"pioggia": (pioggia, PASSI), "tabellone": (tabellone, PASSI),
         "eprix": (eprix, (1 / 3, 2.0)), "costanza": (costanza, (0.2, 1.0)),
         "mescole": (mescole, (0.2, 1.0)), "rossa": (rossa, (0.2, 1.0)),
         "bandiere": (bandiere, (0.2, 1.0)),
         "endurance": (endurance, (1.0, 60.0))}


def _una(voce: tuple) -> tuple:
    nome, dt = voce
    try:
        return nome, dt, PROVE[nome][0](dt)
    except Exception as exc:                      # un errore e' una prova fallita
        return nome, dt, [f"{type(exc).__name__}: {exc}"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Le gare a passo di schermo.")
    ap.add_argument("--solo", nargs="*", choices=list(PROVE), default=None)
    args = ap.parse_args()
    voci = [(n, dt) for n in (args.solo or PROVE) for dt in PROVE[n][1]]
    voci.sort(key=lambda v: v[1])                 # le lunghe per prime
    rotte = 0
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        for nome, dt, guai in pool.map(_una, voci):
            rotte += bool(guai)
            print(f"{'NO' if guai else 'ok'}  {nome:10s} passo {dt:.3f} s"
                  + "".join(f"\n      {g}" for g in guai), flush=True)
    print(f"\n{len(voci) - rotte} prove su {len(voci)} a posto")
    return 1 if rotte else 0


if __name__ == "__main__":
    raise SystemExit(main())
