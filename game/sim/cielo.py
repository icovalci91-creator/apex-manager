"""Il cielo durante la gara: le nuvole che passano e l'asfalto che le segue.

Fino a ieri l'asfalto della domenica era un numero solo, letto al via e tenuto
fino alla bandiera. Ma una gara dura un'ora e mezza, e in un'ora e mezza il
sole gira, le nuvole vanno e vengono e la pista cambia di parecchi gradi. Sei
gradi in piu' tolgono a una media quattro o cinque giri, e una sosta scritta
sul foglio a quaranta gradi a trenta puo' non servire piu'.

Il programma del cielo si tira a sorte tutto insieme prima del via, cosi' non
dipende dal passo con cui si guarda la gara. L'asfalto invece non salta: e'
pietra e bitume, ci mette una decina di minuti a prendere o a perdere il sole.
Di notte il sole non c'e', e le nuvole non contano quasi niente.
"""
from __future__ import annotations

from ..core import tyres

DURATA_S = 4.0 * 3600.0       # fin dove si scrive il programma: una gara ci sta sempre
OGNI_S = (900.0, 1800.0)      # ogni quanto il cielo cambia idea
NUVOLONE = 0.28               # quante volte arriva una copertura vera
NUVOLE_S = 240.0              # quanto ci mette una nuvola a coprire, o ad andarsene
ASFALTO_S = 600.0             # e quanto ci mette l'asfalto a sentirla
SOLE = 17.0                   # quanto il sole scalda l'asfalto: lo stesso conto di Weather
ACQUA = 6.0
SERA = 3.0                    # quanto si perde in un'ora e mezza di pomeriggio
SERA_NOTTE = 1.2
# Di quanto si muove il giro quando si muove l'aderenza: una parte del giro e'
# in rettilineo, e li' l'asfalto non c'entra
QUOTA_PRESA = 0.5

ANNUNCIA = 5.0                # da quanti gradi di differenza se ne parla
RIPENSA = 4.0                 # e da quanti il muretto rifa' il conto delle soste
GUADAGNO_MIN = 3.0            # secondi sotto cui il piano non si tocca


def programma(track, weather, rng) -> list:
    """Quando cambia il cielo, e quanto si copre: [(secondi, nuvole)]."""
    out, t = [], rng.uniform(300.0, OGNI_S[1])
    while t < DURATA_S:
        cloud = (rng.uniform(0.70, 1.0) if rng.random() < NUVOLONE
                 else 0.35 * weather.cloud + 0.65 * rng.betavariate(2.0, 3.5))
        out.append((t, round(cloud, 2)))
        t += rng.uniform(*OGNI_S)
    return out


def _sole(track, cloud: float, wet: float) -> float:
    """I gradi che il cielo mette sull'asfalto, sopra a quelli dell'aria."""
    forza = 0.30 if getattr(track, "night", False) else 1.0
    return SOLE * forza * (1.0 - 0.75 * cloud) - ACQUA * wet


def prepara(sim) -> None:
    w = sim.weather
    sim.cielo = programma(sim.track, w, sim.rng)
    sim.cielo_target = w.cloud
    sim.asfalto_via = sim.asfalto_detto = sim.cond.track_temp
    sim.sole_via = _sole(sim.track, w.cloud, w.wet)
    sim.presa_via = _presa(sim)
    sim.asfalto_giro = 1.0


def ferma(sim) -> None:
    """Il cielo resta com'e' adesso: serve a chi confronta i piani di gara, che
    quello che fara' il tempo non lo sa."""
    sim.cielo, sim.cielo_fermo = [], True


def _presa(sim) -> float:
    from .pace import surface_grip
    return surface_grip(sim.cond)


def aggiorna(sim, dt: float) -> None:
    """Muove le nuvole, e l'asfalto dietro a loro."""
    if getattr(sim, "cielo_fermo", False):
        return
    w = sim.weather
    while sim.cielo and sim.time >= sim.cielo[0][0]:
        sim.cielo_target = sim.cielo.pop(0)[1]
    # se piove, o sta per piovere, il sole non c'e' comunque
    vuole = max(sim.cielo_target, 0.9) if sim.meteo_target > 0.05 or w.wet > 0.05 \
        else sim.cielo_target
    w.cloud += (vuole - w.cloud) * min(1.0, dt / NUVOLE_S)
    sera = SERA_NOTTE if getattr(sim.track, "night", False) else SERA
    meta = (sim.asfalto_via + _sole(sim.track, w.cloud, w.wet) - sim.sole_via
            - sera * sim.time / 5400.0)
    sim.cond.track_temp += (meta - sim.cond.track_temp) * min(1.0, dt / ASFALTO_S)
    w.track_temp = sim.cond.track_temp
    sim.asfalto_giro = 1.0 + QUOTA_PRESA * (sim.presa_via / max(0.5, _presa(sim)) - 1.0)
    scarto = sim.cond.track_temp - sim.asfalto_detto
    if abs(scarto) >= ANNUNCIA:
        sim.asfalto_detto = sim.cond.track_temp
        sim.log(("Il sole scalda la pista" if scarto > 0 else "La pista si raffredda")
                + f": asfalto a {sim.cond.track_temp:.0f} gradi", "info")


def tendenza(sim) -> int:
    """Dove sta andando l'asfalto: 1 si scalda, -1 si raffredda, 0 fermo."""
    d = sim.cond.track_temp - sim.asfalto_via
    return 0 if abs(d) < 1.5 else (1 if d > 0 else -1)


# ------------------------------------------------------- il piano che cambia
def rivedi(sim, e) -> None:
    """L'asfalto non e' piu' quello del piano: il muretto rifa' il conto.

    Chi gioca la sua macchina la comanda lui: gli si dice alla radio cosa
    converrebbe, e il foglio non glielo si tocca.
    """
    temp = sim.cond.track_temp
    if e.asfalto_piano is None:
        e.asfalto_piano = temp
    if (abs(temp - e.asfalto_piano) < RIPENSA or sim.kind != "gp" or sim.safety_car > 0
            or sim.bagnato > 0.05 or e.tyre not in tyres.MESCOLE
            or sim.laps - e.lap < 10):
        return
    prima, e.asfalto_piano = e.asfalto_piano, temp
    suo = e.is_player and not e.delegato
    if not suo and (e.piano_bloccato or sim.rng.random() > 0.35 + 0.006 * e.strategy_skill):
        return
    from . import strategia as ST
    soste, guadagno = ST.ripensa(sim, e)
    if soste is None or guadagno < GUADAGNO_MIN:
        return
    verso = "salito" if temp > prima else "sceso"
    if suo:
        if soste:
            giro, m = soste[0]
            nome = {"soft": "morbida", "medium": "media", "hard": "dura"}[m]
            cosa = f"meglio fermarsi al giro {giro + 1} per la {nome}"
            if len(soste) > 1:
                cosa += f", e poi altre {len(soste) - 1} volte" if len(soste) > 2 \
                    else ", e poi un'altra volta"
        else:
            cosa = "con queste gomme si arriva in fondo"
        sim.radio_say(e, f"L'asfalto e' {verso} a {temp:.0f} gradi: {cosa}.", "muretto")
        return
    if len(soste) != len(e.plan):
        sim.log(f"{e.name} cambia piano: asfalto a {temp:.0f} gradi, "
                + ("una sosta in meno" if len(soste) < len(e.plan) else "una sosta in piu'"), "pit")
    e.plan = soste
