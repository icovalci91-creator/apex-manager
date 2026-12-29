"""Bandiere blu e bandiera rossa.

Le blu: chi viene doppiato deve farsi da parte. Lo fa, ma non gratis. Lui
perde quasi un secondo ad alzare il piede fuori traiettoria, e chi lo doppia
ne perde qualche decimo ad aspettare il punto buono, di piu' dove passare e'
difficile. Prima i doppiati erano trasparenti: chi era in testa ci passava
attraverso, e a Monaco il traffico non esisteva.

La rossa: un incidente che lascia le barriere da rifare, o troppa acqua per
girare. Ci si ferma tutti alla fine del giro del primo, i distacchi spariscono,
le gomme si cambiano senza pagare la sosta, e si riparte da fermi. E' la cosa
che piu' di tutte puo' rovesciare una domenica, e per questo e' rara: una gara
ogni dieci, piu' o meno.
"""
from __future__ import annotations

from . import gomme as GO
from . import manovre as MV

# ----------------------------------------------------------------- le blu
BLU_DISTANZA_S = 1.1          # quando il doppiatore gli e' addosso
BLU_PERSI = (0.6, 1.2)        # quanto ci lascia chi si fa da parte
BLU_ATTESA = 0.10             # e chi passa, dove passare e' facile...
BLU_ATTESA_STRETTA = 0.75     # ...e quanto in piu' dove non si passa
RITMO = 0.10                  # il tempo si perde andando il 10% piu' piano


def blu(sim) -> None:
    """Guarda chi sta per doppiare chi. Il conto dei secondi persi finisce in
    `da_perdere`, che il passo di calcolo smaltisce un po' alla volta."""
    vive = [e for e in sim.entrants if e.status == "running"]
    if len(vive) < 2:
        return
    giro = sim.track_len
    if max(e.dist for e in vive) - min(e.dist for e in vive) < giro * 0.9:
        return                                  # sono tutti nello stesso giro
    vive.sort(key=lambda e: e.dist % giro)
    ot = sim.track.traits.get("overtaking", 0.5)
    for k, e in enumerate(vive):
        davanti = vive[(k + 1) % len(vive)]
        indietro = round((e.dist - davanti.dist) / giro)
        if indietro < 1 or sim.doppiati.get((e.driver_id, davanti.driver_id)) == indietro:
            continue
        metri = (davanti.dist - e.dist) % giro
        if metri / (giro / max(20.0, e.last_lap or e.base_lap)) > BLU_DISTANZA_S:
            continue
        sim.doppiati[(e.driver_id, davanti.driver_id)] = indietro
        davanti.da_perdere += sim.rng.uniform(*BLU_PERSI)
        sim.mostra(davanti, "blu", 5.0)
        e.da_perdere += sim.rng.uniform(0.3, 1.7) * (BLU_ATTESA + BLU_ATTESA_STRETTA
                                                     * max(0.0, 0.75 - ot))
        if davanti.is_player:
            sim.radio_say(davanti, f"Bandiere blu: lascia passare {e.name}.", "muretto")


def perdi(e, dt: float) -> float:
    """Il fattore di velocita' di chi sta perdendo tempo nel traffico."""
    if e.da_perdere <= 0.0:
        return 1.0
    e.da_perdere = max(0.0, e.da_perdere - RITMO * dt)
    return 1.0 - RITMO


# ----------------------------------------------------------------- la rossa
PROB_INCIDENTE = 0.10         # quota degli incidenti veri che la fanno esporre
ACQUA_ROSSA = 0.90            # oltre questa acqua non si gira piu'
ACQUA_RIPARTE = 0.60          # e con questa si riparte
SOSPESA_S = 75.0              # quanto dura vista dal gioco (nella realta' molto di piu')
GIRI_MINIMI = 5               # con meno giri da correre non si ferma piu' la gara


def puo(sim) -> bool:
    return (not sim.rosse and not sim.rossa_chiesta and sim.kind in ("gp", "eprix")
            and sim.leader_lap >= 1 and sim.giri_mancanti() > GIRI_MINIMI)


def chiedi(sim, motivo: str) -> None:
    """La direzione gara ferma tutto: si finisce il giro in fila, poi ai box."""
    sim.rossa_chiesta, sim.rossa_giro = True, sim.leader_lap
    sim.vsc = False
    sim.safety_car = max(sim.safety_car, 600.0)
    sim.log(f"BANDIERA ROSSA: {motivo}", "rossa")


def esponi(sim) -> None:
    """Il primo ha chiuso il giro: la fila si ferma e la griglia si rifa'."""
    sim.rossa_chiesta = False
    sim.rosse += 1
    sim.safety_car = 0.0
    sim.sospesa_t = SOSPESA_S
    fila = sorted((e for e in sim.entrants if e.status in ("running", "pitting")),
                  key=lambda e: -e.dist)
    primo = fila[0]
    giro = primo.lap
    for i, e in enumerate(fila):
        # chi era nello stesso giro del primo ci resta anche se il traguardo
        # non l'aveva ancora tagliato; chi era doppiato resta doppiato
        sotto = int(max(0.0, primo.dist - e.dist) // sim.track_len)
        nuovo = max(e.lap, giro - sotto)
        while e.lap < nuovo:
            e.lap += 1
            sim.registro.giro(e, primo.total_time + 0.05 * i, True)
        e.dist = e.lap * sim.track_len - i * 8.0
        e.total_time = primo.total_time
        e.lap_t0 = primo.total_time
        e.live_sectors, e.sector_done = [0.0, 0.0, 0.0], 0
        e.status, e.pit_timer = "running", 0.0
        MV.azzera(e)
        e.da_perdere = 0.0
        e.damage *= 0.35                      # con le macchine ferme si ripara
        e.nera_arancio, e.bandiera, e.bandiera_t = False, "", 0.0
        if sim.kind == "gp":
            cambia(sim, e)                    # in Formula E le gomme sono quelle
    sim.segnali = []
    sim.doppiati.clear()
    sim._coda = fila
    sim.log("Gara sospesa: si puo' lavorare sulle macchine e cambiare gomme"
            if sim.kind == "gp" else "Gara sospesa: tutti in corsia box, il tempo si ferma",
            "rossa")


def cambia(sim, e, mescola: str = "") -> None:
    """Le gomme si cambiano gratis. Il muretto sceglie la piu' morbida che
    arriva in fondo, e se ce n'e' una che manca al regolamento prende quella."""
    from .weekend import stint_atteso
    restano = sim.laps - e.lap

    def regge(m: str) -> float:
        return stint_atteso(sim.track, e.tyre_skill, sim.weather.track_temp, sim.distance, m)
    if not mescola:
        if sim.weather.wet > 0.18:
            mescola = "wet" if sim.weather.wet > 0.45 else "inter"
        else:
            casa = e.stock or {"soft": 1, "medium": 1, "hard": 1}
            buone = [m for m in ("soft", "medium", "hard") if casa.get(m, 0) > 0] or [e.tyre]
            if sim.mescole_mancanti(e):
                buone = [m for m in buone if m not in e.used_compounds] or buone
            arrivano = [m for m in buone if regge(m) >= restano * 0.9]
            mescola = arrivano[0] if arrivano else buone[-1]
    if e.stock and mescola in e.stock:
        e.stock[mescola] = max(0, e.stock[mescola] - 1)
    e.tyre = mescola
    e.used_compounds.add(mescola)
    e.tyre_age = 0.0
    e.tyre_life = sim._tyre_life(e, mescola)
    e.gomma_t = GO.dai_box(sim, mescola)
    sim.registro.sosta(e)
    if e.piano_bloccato:
        e.plan = [s for s in e.plan if s[0] > e.lap + 2]
        return
    # le soste scritte prima non valgono piu': se la gomma nuova arriva in
    # fondo non ci si ferma, se no ci si ferma una volta quando finisce
    e.plan = []
    if mescola in ("soft", "medium", "hard") and regge(mescola) < restano * 0.9:
        quando = e.lap + int(min(regge(mescola) * 0.85, restano * 0.6))
        e.plan = [(quando, sim._pick_compound(e))]


def riparti(sim) -> None:
    """Si riparte da fermi, dalla griglia."""
    sim.sospesa_t = 0.0
    sim.via_t = sim.time
    w = sim.weather
    if w.wet > ACQUA_RIPARTE:
        w.wet = ACQUA_RIPARTE
        if hasattr(sim, "meteo_target"):
            sim.meteo_target = min(sim.meteo_target, ACQUA_RIPARTE)
    for e in sim.entrants:
        # chi alla radio ha chiesto un'altra gomma la trova montata
        if e.status == "running" and getattr(e, "box_richiesto", ""):
            voluta, e.box_richiesto = e.box_richiesto, ""
            if voluta != e.tyre:
                cambia(sim, e, voluta)
    sim.verde_t = 6.0
    sim.log("Si riparte da fermi!", "verde")
