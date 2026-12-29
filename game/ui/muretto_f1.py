"""Il muretto della Formula 1: la schermata della gara, delle prove, della qualifica.

La gara di Formula 1 si decide su una domanda sola, fatta di continuo: se mi
fermo adesso, dove rientro? Tutto quello che sta attorno alla mappa serve a
rispondere - i piani gomme di chi ci sta vicino, il righello del rientro, chi
guadagna e chi perde. Nelle prove la domanda e' quanto durano le gomme, in
qualifica quanto manca al taglio, e la schermata cambia con la domanda.

Le funzioni ricevono la scena (`WeekendScene`) e non tengono niente per se': i
comandi sono quelli di sempre e li esegue lei.
"""
from __future__ import annotations

import math

import pygame

from ..core import tyres as TY
from ..sim import analisi as AN
from ..sim import benzina, gomme, lunghi
from ..sim import energia as EN
from ..sim import muretto as MU
from ..sim import pace as PACE
from ..sim import weekend as WK
from .. import config as C
from . import bandiere, fx, segnali
from . import grafica_gara as GG
from . import theme as T
from . import muretto_base as M
from .muretto_base import BIANCO, SETTORE, VIOLA

ROSSO = (225, 6, 0)
TEMA = M.Tema(fondo=(13, 13, 19), pan=(23, 23, 32), pan2=(36, 37, 50), filo=(52, 53, 70),
              accento=ROSSO, raggio=5)
RIGA = (38, 39, 52)                  # le linee di fondo dei grafici
VELOCITA = ("II", "x1", "x4", "x12", "x40")
PIEDE = 44                           # la fascia dei comandi in fondo


# ================================================================ la gara
def posti_gara(sc, w: int, h: int) -> dict:
    """Dove sta ogni pezzo della schermata di gara, per questa finestra."""
    nostre = nostre_in_gara(sc)
    alta = h >= 760
    hv = (190 if alta else 152) if nostre else -8
    y_auto = h - PIEDE - hv
    fondo = y_auto - 8
    wt = 232 if w < 1400 else 268
    torre = pygame.Rect(10, 50, wt, fondo - 50)
    x = torre.right + 8
    p = {"torre": torre, "auto": []}
    if sc.analisi_aperta:
        wr = 310 if w < 1400 else 390
        hp = 152 if not alta else 210
        ha = 150 if not alta else 178
        larga = w - 10 - wr - 8 - x
        p["mappa"] = pygame.Rect(x, 50, larga, fondo - 50 - hp - 8)
        p["piani"] = pygame.Rect(x, fondo - hp, larga, hp)
        p["adesso"] = pygame.Rect(w - 10 - wr, 50, wr, ha)
        p["passo"] = pygame.Rect(w - 10 - wr, 58 + ha, wr, fondo - 58 - ha)
    else:
        p["mappa"] = pygame.Rect(x, 50, w - 10 - x, fondo - 50)
    m = p["mappa"]
    p["riga"] = pygame.Rect(m.x + 6, m.bottom - 32, m.w - 12, 26)
    if nostre:
        larga = (w - 20 - 8 * (len(nostre) - 1)) / len(nostre)
        p["auto"] = [(e, pygame.Rect(round(10 + k * (larga + 8)), y_auto, round(larga), hv))
                     for k, e in enumerate(nostre)]
    return p


def nostre_in_gara(sc) -> list:
    if not sc.sim:
        return []
    return [e for e in sc.sim.entrants if e.team_id == sc.gs.player_team]


def posto_di(sim, e) -> int:
    """Il posto sul tabellone. `e.position` prima del via vale uno per tutti."""
    return next((i for i, x in enumerate(sim.order(), 1) if x is e), e.position)


def _comandi(r) -> pygame.Rect:
    """La meta' destra del pannello di una macchina, dove stanno i tasti."""
    larga = max(276, min(430, int(r.w * 0.485)))
    return pygame.Rect(r.right - larga - 8, r.y + 10, larga, r.h - 10 - 28)


def _riga_radio(r) -> pygame.Rect:
    return pygame.Rect(r.x + 1, r.bottom - 25, r.w - 2, 24)


def costruisci_gara(sc, w: int, h: int) -> None:
    """Tutti i comandi della gara: il tempo, la squadra, e le due macchine."""
    y = h - PIEDE + 6
    x = M.velocita(sc, 10, y, 32, TEMA, VELOCITA)
    vive = [e for e in nostre_in_gara(sc) if e.status == "running"]
    delegata = sc.delegato()
    voci = [("Fino alla fine", sc.skip_to_end, False, True,
             "La gara scorre da sola fino alla bandiera a scacchi"),
            ("Piano gara", sc.apri_piano, sc.piano_aperto, True,
             "Il foglio strategia: le soste, e da li' si riscrivono"),
            ("Analisi", sc.cambia_analisi, sc.analisi_aperta, True,
             "I pannelli attorno alla mappa. Spento, la mappa prende tutto lo spazio"),
            ("Delega al team principal", sc.delega, delegata, True,
             "La gara la gestisce lui: ordini, soste, passo, energia")]
    if len(vive) >= 2:
        voci += [("Scambia posizioni", sc.chiedi_scambio, False, not delegata,
                  "Lascialo passare: si chiede, non si impone"),
                 ("Tieni le posizioni", sc.tieni_posizioni,
                  all(e.tieni_posizioni for e in vive), not delegata,
                  "Fra le nostre due non si combatte piu'")]
    M.in_riga(sc, x, y, 32, TEMA, voci, destra=w - 10)
    if sc.piano_aperto:
        # con il foglio aperto dietro non si clicca niente: e' un pannello
        # sopra alla gara, non una finestra da cui sfuggono i click
        da = len(sc.widgets)
        sc._build_piano(w, h)
        M.vesti(sc, da, TEMA)
        return
    p = posti_gara(sc, w, h)
    da = len(sc.widgets)
    sc._comandi_vista(p["mappa"])
    M.vesti(sc, da, TEMA)
    for e, r in p["auto"]:
        _comandi_auto(sc, e, r)


def _comandi_auto(sc, e, r) -> None:
    """Cinque domande, una per riga: duello, passo, energia, motore, sosta."""
    zona = _comandi(r)
    mia = not e.delegato and e.status != "retired"
    passo = zona.h / 5
    alto = min(26, int(passo) - 3)
    d = e.driver_id
    x, larga = zona.x + 52, zona.w - 52

    def riga(k) -> pygame.Rect:
        return pygame.Rect(x, round(zona.y + k * passo), larga, alto)
    corte = {"libero": "Libero", "attacca": "Attacca", "gestisci": "Gestisci",
             "difendi": "Difendi", "casa": "A casa"}
    M.fila(sc, riga(0), TEMA,
           [(corte.get(o, MU.ORDINI[o]["label"]), e.ordine == o,
             (lambda o=o: sc.set_ordine(d, o)), MU.ORDINI[o]["nota"]) for o in MU.ELENCO], mia)
    attuale = e.passo_manuale
    M.fila(sc, riga(1), TEMA,
           [("Risparmia", attuale == 0.90, lambda: sc.set_push(d, 0.90),
             "Alza il ritmo piu' tardi: gomma e benzina in cassa"),
            ("Automatico", attuale is None, lambda: sc.set_push(d, None),
             "Decide il muretto: guarda la benzina e chi ha intorno, e stringe o allunga da solo"),
            ("Spingi", attuale == 1.10, lambda: sc.set_push(d, 1.10),
             "Tutto quello che c'e', e lo pagano gomme e benzina")], mia)
    nomi = {"ricarica": "Carica", "normale": "Pari", "attacco": "Spendi"}
    voci = [(nomi[m], e.energy_mode == m, (lambda m=m: sc.set_energia(d, m)),
             {"ricarica": "Rimette energia in batteria e perde qualcosa sul giro",
              "normale": "Spende quello che recupera",
              "attacco": "Spende piu' di quello che recupera: dura poco"}[m]) for m in EN.MODI]
    voci += [("Rilascio", e.lift_coast, lambda: sc.set_energia(d, "lift"),
              "Lift and coast: alza il piede prima della frenata"),
             ("Clip", e.superclip, lambda: sc.set_energia(d, "super"),
              "Superclipping: ricarica a gas spalancato in fondo al dritto")]
    M.fila(sc, riga(2), TEMA, voci, mia)
    M.fila(sc, riga(3), TEMA,
           [(EN.ETICHETTA_MAPPA[m].capitalize(), e.mappa == m, (lambda m=m: sc.set_mappa(d, m)),
             "Quanto si chiede al motore termico: potenza, benzina e usura") for m in EN.MAPPE],
           mia)
    q = riga(4)
    bx = q.x
    acceso = mia and e.status == "running"
    for m in sc._mescole_box():
        resta = (TY.in_casa(e) or {}).get(m)
        aiuto = f"Box con {C.COMPOUNDS[m]['label'].lower()}"
        if resta is not None:
            aiuto += f": {resta} set buoni"
        sc.widgets.append(M.Tasto((bx, q.y, 34, q.h), "", (lambda m=m: sc.force_pit(d, m)), TEMA,
                                  getattr(e, "box_richiesto", "") == m, acceso, gomma=m,
                                  tip=aiuto))
        bx += 37
    sc.widgets.append(M.Tasto((bx + 3, q.y, q.right - bx - 3, q.h), "Ai box",
                              lambda: sc.force_pit(d), TEMA, acceso=acceso, forte=T.ACCENT,
                              tip="Box al prossimo passaggio, gomma scelta dal muretto"))
    if e.domanda and e.status != "retired":
        M.risposte(sc, _riga_radio(r), TEMA, e)


# ---------------------------------------------------------------- disegno
def disegna_gara(sc, surf) -> None:
    w, h = surf.get_size()
    surf.fill(TEMA.fondo)
    p = posti_gara(sc, w, h)
    _testa_gara(sc, surf, w)
    surf.set_clip(p["mappa"])
    sc._race_map(surf, p["mappa"])
    surf.set_clip(None)
    pygame.draw.rect(surf, TEMA.filo, p["mappa"], 1, border_radius=TEMA.raggio)
    _cronaca(sc, surf, p["riga"], sc.sim.events)
    _torre_gara(sc, surf, p["torre"])
    v = sc.vetrina
    if "piani" in p:
        v.mostra(surf, "piani", p["piani"], lambda s, r: _piani(sc, s, r), 0.5)
        v.mostra(surf, "adesso", p["adesso"], lambda s, r: _adesso(sc, s, r), 0.2)
        v.mostra(surf, "passo", p["passo"], lambda s, r: _guadagna(sc, s, r), 0.5)
    for e, r in p["auto"]:
        _vettura(sc, surf, r, e)
    if sc.piano_aperto:
        sc._draw_piano(surf)


def _cronaca(sc, surf, r, eventi) -> None:
    """L'ultimo fatto, che entra da sinistra quando arriva."""
    if not eventi:
        return
    ev = eventi[0]
    chiave = (ev.get("t"), ev.get("text"))
    if chiave != getattr(sc, "_ultimo_fatto", None):
        sc._ultimo_fatto, sc._fatto_da = chiave, fx.ora()
    q = fx.esce(min(1.0, (fx.ora() - getattr(sc, "_fatto_da", 0.0)) / 0.35))
    tipo, col = GG.TIPI.get(ev["kind"], ("CRONACA", (170, 180, 196)))
    prima = surf.get_clip()
    surf.set_clip(pygame.Rect(r))
    M.fatto(surf, r.move(-int((1.0 - q) * 40), 0), tipo, col, ev["text"],
            f"GIRO {ev['lap']}" if "lap" in ev else _orologio(ev.get("t", 0.0)))
    surf.set_clip(prima)


def _fascia(surf, sc, w: int, titolo: str) -> int:
    """La testata: la striscia nera, la bandiera del paese e il nome."""
    M.lastra(surf, (0, -6, w, 47), TEMA, ombra=False)
    pygame.draw.rect(surf, ROSSO, (0, 41, w, 2))
    if not fx.LEGGERO:
        fx.splendi(surf, (60, 41), 60, ROSSO, 0.25)
    larga = bandiere.disegna(surf, sc.track.flag, (12, 14), 13)
    x = 12 + (larga + 10 if larga else 0)
    r = T.text(surf, titolo, (x, 11), 16, BIANCO, bold=True, maxw=int(w * 0.21))
    return r.right + 18


def _a_destra(surf, x: int, y: int, voci: list) -> int:
    """Le voci in alto a destra, dal bordo verso il centro."""
    for testo, corpo, col in voci:
        if testo:
            r = T.text(surf, testo, (x, y + (13 - corpo) // 2), corpo, col, bold=True,
                       align="right")
            x = r.x - (8 if corpo <= 10 else 16)
    return x


def _testa_gara(sc, surf, w: int) -> None:
    sim = sc.sim
    x = _fascia(surf, sc, w, sc.track.gp.upper())
    if sim.kind == "sprint":
        x += M.etichetta(surf, x - 6, 12, "SPRINT", T.GOLD) + 8
    giro = str(min(sim.leader_lap + 1, sim.laps))
    T.text(surf, "GIRO", (x, 14), 11, TEMA.dim, bold=True)
    r = T.text(surf, giro, (x + 32, 5), 24, BIANCO, bold=True)
    T.text(surf, f"/{sim.laps}", (r.right + 3, 12), 15, TEMA.dim, bold=True)
    voci = []
    if sim.best_lap > 0:
        voci += [(f"{sim.best_lap_by}  {T.fmt_time(sim.best_lap)}", 13, VIOLA),
                 ("GIRO VELOCE", 10, TEMA.dim2)]
    # la previsione conta i giri da adesso: e' cosi' che si decide una sosta
    prossima = next(((g, f) for g, f in sim.meteo_prog if g > sim.leader_lap), None)
    if prossima:
        fra = prossima[0] - sim.leader_lap
        cosa = "PIOGGIA" if prossima[1] > 0.05 else "ASCIUTTO"
        voci.append((f"{cosa} FRA {fra} {'GIRO' if fra == 1 else 'GIRI'}", 12, T.WARN))
    else:
        voci.append((sim.weather.label.upper(), 12, TEMA.dim))
    voci.append((f"ASFALTO {sim.weather.track_temp:.0f}\u00b0", 12, TEMA.dim))
    _a_destra(surf, w - 14, 12, voci)
    stato = sim.stato_pista()
    cx = int(w * 0.475)
    if stato[0]:
        segnali.cartello(surf, stato, cx, 4, centro=True)
    else:
        T.text(surf, "PISTA LIBERA", (cx + 6, 12), 12, T.OK, bold=True, align="center")
        pygame.draw.circle(surf, T.OK, (cx - 46, 20), 4)


def _torre_gara(sc, surf, r) -> None:
    """Il tabellone: posizione, distacco, gomma coi suoi giri, soste fatte.

    Un clic sulla testata cambia la colonna dei tempi, un clic su una riga porta
    la ripresa su quella macchina.
    """
    sim = sc.sim
    ordine = sim.order()
    M.lastra(surf, r, TEMA)
    modo = getattr(sc, "modo_torre", sc.MODI_TORRE[0])
    d = r.w - 232
    c_t, c_g, c_b = r.x + 152 + d // 2, r.x + 194 + d * 3 // 4, r.right - 10
    testa = pygame.Rect(r.x + 4, r.y + 3, c_t - r.x, 18)
    sopra = testa.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(surf, TEMA.filo if sopra else TEMA.pan2, testa, border_radius=4)
    T.text(surf, modo, (c_t, r.y + 5), 10, BIANCO if sopra else TEMA.dim, bold=True,
           align="right")
    T.text(surf, "GOMMA", (c_g, r.y + 5), 10, TEMA.dim2, bold=True, align="right")
    T.text(surf, "BOX", (c_b, r.y + 5), 10, TEMA.dim2, bold=True, align="right")
    y0 = r.y + 24
    rh = min(28.0, (r.h - 27) / max(1, len(ordine)))
    corpo = 14 if rh >= 23 else (13 if rh >= 16.5 else 12)
    sc._torre_testa = testa
    sc._righe_torre = (r, y0, rh, [e.driver_id for e in ordine])
    primo = ordine[0] if ordine else None
    for i, e in enumerate(ordine):
        y = y0 + i * rh
        q = pygame.Rect(r.x + 3, round(y), r.w - 6, round(y + rh) - round(y) - 1)
        fuori = e.status == "retired"
        if e.team_id == sc.gs.player_team:
            M.lastra(surf, q, TEMA, colore=T.mix(TEMA.pan, e.colour, 0.22), tinta=e.colour,
                     bordo=T.mix(TEMA.pan, e.colour, 0.5), ombra=False, forza=0.6)
        elif i % 2:
            pygame.draw.rect(surf, T.mix(TEMA.pan, BIANCO, 0.025), q)
        if e.driver_id == sc.segui_id:
            pygame.draw.rect(surf, BIANCO, (r.x + 1, q.y, 2, q.h))
        ty = q.y + (q.h - corpo) / 2 - 2
        col = TEMA.dim2 if fuori else BIANCO
        T.text(surf, str(i + 1), (r.x + 23, ty), corpo, col, bold=True, align="right")
        pygame.draw.rect(surf, e.colour, (r.x + 29, q.y + 2, 4, q.h - 4), border_radius=2)
        T.text(surf, e.code, (r.x + 38, ty), corpo, col, bold=True)
        if fuori:
            T.text(surf, "RITIRATO", (c_t, ty), 11, T.BAD, bold=True, align="right")
            continue
        _segno(surf, sim, e, r.x + 40 + T.width("WWW", corpo, bold=True), q)
        if e.status == "pitting":
            T.text(surf, "BOX", (c_t, ty), corpo, T.ACCENT, bold=True, align="right")
        elif modo == "ULTIMO GIRO":
            v = e.giro_scorso
            T.text(surf, T.fmt_time(v) if v > 0 else "-", (c_t, ty), corpo - 1,
                   VIOLA if v > 0 and abs(v - sim.best_lap) < 0.002 else BIANCO, align="right")
        elif i == 0:
            T.text(surf, "PRIMO", (c_t, ty), corpo - 1, TEMA.dim, align="right")
        else:
            rif = primo if modo == "DISTACCO" else ordine[i - 1]
            passo = max(20.0, sim.track_len / max(30.0, e.last_lap or e.base_lap))
            testo = GG.distacco_fra(sim, rif, e, passo)
            vicino = modo == "INTERVALLO" and sim._gap_secondi(rif, e) < 1.0
            T.text(surf, testo, (c_t, ty), corpo, T.OK if vicino else BIANCO, align="right")
        M.gomma(surf, (c_g - 25, q.centery), e.tyre, 5 if rh < 21 else 6)
        T.text(surf, str(int(e.giri_gomma)), (c_g, ty), corpo - 1,
               M.livello(e.vita_gomma(), 0.35, 0.12), bold=True, align="right")
        T.text(surf, str(e.stops), (c_b, ty), corpo - 1, TEMA.dim, align="right")


def _segno(surf, sim, e, x: int, q) -> None:
    """Quello che va detto di lui, accanto alla sigla: una cosa sola, la piu' seria."""
    if e.bandiera:
        alta = max(8, min(12, q.h - 6))
        segnali.disegna(surf, e.bandiera, (x, q.y + (q.h - alta) / 2), alta, mossa=False)
        return
    segno = None
    if e.under_review > 0:
        segno = ("INV", T.WARN)
    elif e.penalty_pending > 0:
        segno = (f"+{e.penalty_pending:.0f}s", (255, 120, 90))
    elif e.override_t > 0:
        segno = ("OVR", VIOLA)
    elif e.scarica:
        segno = ("0 MJ", T.BAD)
    elif e.clipping:
        segno = ("CLIP", T.WARN)
    elif sim.best_lap > 0 and e.code == sim.best_lap_by:
        pygame.draw.rect(surf, VIOLA, (x, q.centery - 5, 9, 10), border_radius=2)
        return
    if segno:
        larga = T.width(segno[0], 10, bold=True) + 6
        pygame.draw.rect(surf, segno[1], (x, q.centery - 7, larga, 13), border_radius=3)
        T.text(surf, segno[0], (x + larga // 2, q.centery - 7), 10, M.NERO, bold=True,
               align="center")


# ------------------------------------------------------- se ti fermi adesso
def rientro(sim, e) -> dict:
    """Dove si torna in pista fermandosi in questo giro.

    La sosta costa meno con la safety car, e il conto e' lo stesso che fa la gara
    quando la sosta succede davvero: il tempo perso in corsia, contro il distacco
    di chi sta dietro.
    """
    k = 1.0
    if sim.safety_car > 0:
        k = WK.PERDITA_VSC if sim.vsc else WK.PERDITA_SC
    perde = sim.perdita_box * k + e.pit_time
    corrono = [x for x in sim.order() if x.status == "running"]
    i = corrono.index(e)
    dietro = [(sim._gap_secondi(e, x) - perde, x) for x in corrono[i + 1:]]
    passano = [v for v in dietro if v[0] < 0]
    restano = [v for v in dietro if v[0] >= 0]
    davanti = max(passano, key=lambda v: v[0], default=None)
    if davanti is None and i:
        davanti = (-(sim._gap_secondi(corrono[i - 1], e) + perde), corrono[i - 1])
    return {"perde": perde, "posto": i + 1 + len(passano), "davanti": davanti,
            "dietro": min(restano, key=lambda v: v[0], default=None), "tutti": dietro}


def _adesso(sc, surf, r) -> None:
    sim = sc.sim
    nostre = sorted(nostre_in_gara(sc), key=lambda e: posto_di(sim, e))
    in_corsa = [e for e in nostre if e.status == "running"]
    nota = f"la sosta costa {rientro(sim, in_corsa[0])['perde']:.0f} s" if in_corsa else ""
    corpo = M.pannello(surf, r, TEMA, "SE TI FERMI ADESSO", nota, ombra=False)
    if not nostre:
        T.text(surf, "Nessuna nostra macchina in pista", (r.centerx, r.centery), 13, TEMA.dim,
               align="center")
        return
    alto = corpo.h / len(nostre)
    for k, e in enumerate(nostre):
        y = round(corpo.y + k * alto)
        if k:
            pygame.draw.line(surf, RIGA, (r.x + 10, y - 2), (r.right - 10, y - 2))
        T.text(surf, e.code, (r.x + 12, y + 3), 14, BIANCO, bold=True)
        if e.status != "running":
            T.text(surf, "e' ai box" if e.status == "pitting" else "ritirato",
                   (r.x + 50, y + 4), 13, T.ACCENT if e.status == "pitting" else T.BAD)
            continue
        v = rientro(sim, e)
        T.text(surf, f"da P{posto_di(sim, e)} a", (r.x + 50, y + 4), 12, TEMA.dim)
        T.text(surf, f"P{v['posto']}", (r.x + 110, y - 1), 19, BIANCO, bold=True)
        stacco = -v["davanti"][0] if v["davanti"] else 99.0
        libera = stacco > 1.8
        M.etichetta(surf, r.right - 12, y + 3, "ARIA LIBERA" if libera else "NEL TRAFFICO",
                    T.OK if libera else T.WARN, destra=True)
        # il righello: cinque secondi avanti e cinque dietro il punto di rientro
        ay = y + min(38, round(alto * 0.62))
        x0, x1 = r.x + 14, r.right - 14
        mezzo = (x0 + x1) // 2
        px = (x1 - x0) / 10.0
        pygame.draw.rect(surf, TEMA.filo, (x0, ay, x1 - x0, 2))
        for s in (-4, -2, 2, 4):
            pygame.draw.line(surf, TEMA.filo, (mezzo + s * px, ay - 3), (mezzo + s * px, ay + 4))
        T.text(surf, "dietro", (x0, ay - 16), 10, TEMA.dim2)
        T.text(surf, "davanti", (x1, ay - 16), 10, TEMA.dim2, align="right")
        for g, x in v["tutti"]:
            if abs(g) < 5:
                pygame.draw.circle(surf, x.colour, (mezzo - g * px, ay + 1), 5)
                pygame.draw.circle(surf, M.NERO, (mezzo - g * px, ay + 1), 5, 1)
        for voce, lato in ((v["davanti"], 1), (v["dietro"], -1)):
            if voce and abs(voce[0]) < 5:
                xx = mezzo - voce[0] * px
                come = "center"
                if abs(xx - mezzo) < 36:
                    come = "left" if lato > 0 else "right"
                    xx = mezzo + 5 * lato
                elif xx < x0 + 24 or xx > x1 - 24:
                    come, xx = ("left", x0) if xx < mezzo else ("right", x1)
                T.text(surf, f"{voce[1].code} {abs(voce[0]):.1f}", (xx, ay + 7), 11, TEMA.dim,
                       align=come)
        pygame.draw.polygon(surf, BIANCO, [(mezzo - 5, ay - 9), (mezzo + 5, ay - 9),
                                           (mezzo, ay - 1)])


# --------------------------------------------------------------- i piani gomme
def _vicini(sc, quanti: int) -> list:
    """Le nostre e chi ci sta attorno: sono loro che contano per la strategia."""
    ordine = [e for e in sc.sim.order() if e.status != "retired"]
    posti = [i for i, e in enumerate(ordine) if e.team_id == sc.gs.player_team]
    if not posti:
        return ordine[:quanti]
    # si allarga un posto per volta attorno a ognuna, finche' c'e' spazio
    presi: list = []
    for largo in range(len(ordine)):
        for i in posti:
            for j in (i - largo, i + largo):
                if 0 <= j < len(ordine) and j not in presi and len(presi) < quanti:
                    presi.append(j)
    return [ordine[i] for i in sorted(presi)]


def _piani(sc, surf, r) -> None:
    """Le gomme giro per giro di chi ci sta intorno, e il piano delle nostre."""
    sim = sc.sim
    corpo = M.pannello(surf, r, TEMA, "GOMME E PIANI", "chi ci sta intorno, giro per giro",
                       ombra=False)
    chi = _vicini(sc, max(4, int((corpo.h - 20) // 17)))
    if not chi:
        return
    x0 = r.x + 78
    px = (r.right - 14 - x0) / max(1, sim.laps)
    rh = min(26.0, (corpo.h - 20) / len(chi))
    fondo = corpo.y + rh * len(chi)
    ogni = 10 if sim.laps > 24 else 5
    for g in range(0, sim.laps + 1, ogni):
        pygame.draw.line(surf, RIGA, (x0 + g * px, corpo.y), (x0 + g * px, fondo))
        T.text(surf, str(g), (x0 + g * px, fondo + 2), 10, TEMA.dim2, align="center")
    for k, e in enumerate(chi):
        y = corpo.y + k * rh
        cy = y + rh / 2
        alto = min(15, int(rh) - 4)
        if e.team_id == sc.gs.player_team:
            pygame.draw.rect(surf, T.mix(TEMA.pan, e.colour, 0.24),
                             (r.x + 4, round(y), r.w - 8, int(rh) - 1), border_radius=3)
        T.text(surf, str(posto_di(sim, e)), (r.x + 26, cy - 9), 12, TEMA.dim, bold=True, align="right")
        pygame.draw.rect(surf, e.colour, (r.x + 32, round(cy) - 6, 4, 12), border_radius=2)
        T.text(surf, e.code, (r.x + 41, cy - 9), 12, BIANCO, bold=True)
        reg = sim.registro.auto.get(e.driver_id) or {"g": "", "soste": []}
        fatti = len(reg["g"])
        tagli = [0] + [min(s, fatti) for s in reg["soste"]] + [fatti]
        for a, b in zip(tagli, tagli[1:]):
            if b > a:
                m = AN.NOMI.get(reg["g"][b - 1], e.tyre)
                _pezzo(surf, x0 + a * px, cy, (b - a) * px, alto, m, True)
        if e.team_id != sc.gs.player_team:
            continue
        a, m = fatti, e.tyre
        for giro, dopo in [v for v in e.plan if v[0] > fatti] + [(sim.laps, None)]:
            _pezzo(surf, x0 + a * px, cy, (giro - a) * px, alto, m, False)
            if dopo:
                testo = f"box {giro}"
                if (giro - a) * px > T.width(testo, 10, bold=True) + 8:
                    T.text(surf, testo, (x0 + giro * px - 5, cy - 8), 10, BIANCO, bold=True,
                           align="right")
            a, m = giro, dopo or m
    qui = x0 + min(sim.laps, sim.leader_lap) * px
    pygame.draw.line(surf, ROSSO, (qui, corpo.y - 3), (qui, fondo), 2)


def _pezzo(surf, x: float, cy: float, larga: float, alto: int, mescola: str, pieno: bool) -> None:
    """Uno stint: pieno se e' corso, vuoto col bordo se e' solo in programma."""
    if larga < 2:
        return
    col = C.COMPOUNDS.get(mescola, C.COMPOUNDS["medium"])["colour"]
    q = pygame.Rect(round(x), round(cy - alto / 2), max(2, round(larga) - 1), alto)
    if pieno:
        pygame.draw.rect(surf, T.mix(col, (10, 10, 16), 0.14), q, border_radius=3)
        pygame.draw.rect(surf, T.mix(col, BIANCO, 0.35), (q.x + 2, q.y, max(1, q.w - 4), 1))
    else:
        pygame.draw.rect(surf, T.mix(col, TEMA.pan, 0.74), q, border_radius=3)
        pygame.draw.rect(surf, T.mix(col, TEMA.pan, 0.30), q, 1, border_radius=3)


# ------------------------------------------------------ chi guadagna e chi perde
def _guadagna(sc, surf, r) -> None:
    """Il distacco dalla nostra prima macchina, negli ultimi giri."""
    sim = sc.sim
    corpo = M.pannello(surf, r, TEMA, "CHI GUADAGNA E CHI PERDE", "secondi, ultimi 12 giri",
                       ombra=False)
    reg = sim.registro.auto
    chi = [e for e in _vicini(sc, 6) if len((reg.get(e.driver_id) or {"t": ()})["t"]) >= 2]
    nostre = [e for e in chi if e.team_id == sc.gs.player_team]
    if len(chi) < 2:
        T.text(surf, "Servono due giri per vederlo", (r.centerx, r.centery), 12, TEMA.dim,
               align="center")
        return
    rif = nostre[0] if nostre else chi[0]
    base = reg[rif.driver_id]["t"]
    n = min(len(reg[e.driver_id]["t"]) for e in chi)
    a = max(0, n - 12)
    linee = {e.driver_id: [reg[e.driver_id]["t"][k] - base[k] for k in range(a, n)] for e in chi}
    valori = [v for q in linee.values() for v in q]
    lo, hi = min(valori), max(valori)
    if hi - lo < 2.0:
        hi, lo = (hi + lo) / 2 + 1.0, (hi + lo) / 2 - 1.0
    g = pygame.Rect(r.x + 38, corpo.y + 6, r.w - 96, corpo.h - 28)

    def y_di(v):
        return g.y + (v - lo) / (hi - lo) * g.h

    def x_di(k):
        return g.x + k / max(1, n - a - 1) * g.w
    passo = M.passo_tacche(hi - lo, 5)
    z = math.ceil(lo / passo) * passo
    while z <= hi:
        pygame.draw.line(surf, RIGA, (g.x, y_di(z)), (g.right, y_di(z)))
        testo = "0" if abs(z) < 1e-6 else (f"{z:+.0f}" if passo >= 1 else f"{z:+.1f}")
        T.text(surf, testo, (g.x - 6, y_di(z) - 8), 10, TEMA.dim2, align="right")
        z += passo
    for k in range(0, n - a, 3):
        T.text(surf, str(a + k + 1), (x_di(k), g.bottom + 5), 10, TEMA.dim2, align="center")
    fine = []
    for e in sorted(chi, key=lambda e: e.team_id == sc.gs.player_team):
        mio = e.team_id == sc.gs.player_team
        punti = [(x_di(k), y_di(v)) for k, v in enumerate(linee[e.driver_id])]
        M.curva(surf, T.mix(e.colour, BIANCO, 0.15) if mio else T.mix(e.colour, TEMA.pan, 0.25),
                punti, 3 if mio else 2)
        fine.append([punti[-1][1], e, mio])
    for y, e, mio in M.separa(fine, 15, g.y, g.bottom):
        pygame.draw.rect(surf, e.colour, (g.right + 8, y - 5, 4, 11), border_radius=2)
        T.text(surf, e.code, (g.right + 16, y - 9), 12, BIANCO if mio else TEMA.dim, bold=True)


# -------------------------------------------------------- la nostra macchina
def _vettura(sc, surf, r, e) -> None:
    """La macchina vista dal box: dov'e', cosa le sta finendo, cosa le si chiede."""
    sim = sc.sim
    colore = tuple(e.colour[:3])
    M.lastra(surf, r, TEMA, tinta=colore, forza=0.34)
    pygame.draw.rect(surf, colore, (r.x + 5, r.y, r.w - 10, 3))
    zona = _comandi(r)
    fine = zona.x - 14                      # dove finisce la meta' sinistra
    pygame.draw.line(surf, TEMA.filo, (zona.x - 7, r.y + 10), (zona.x - 7, r.bottom - 32))
    ferma = e.status == "retired"
    M.posto(surf, (r.x + 10, r.y + 12, 50, 34), "RIT" if ferma else f"P{posto_di(sim, e)}",
            TEMA.filo if ferma else colore)
    _davanti_dietro(surf, sim, e, fine, r.y + 9)
    nome_w = fine - 120 - (r.x + 70)
    T.text(surf, GG.cognome(e.name), (r.x + 70, r.y + 9), 17, BIANCO, bold=True, maxw=nome_w)
    _sotto_al_nome(sc, surf, r.x + 70, r.y + 31, e)
    passo = zona.h / 5
    alto = min(26, int(passo) - 3)
    for k, lab in enumerate(("DUELLO", "PASSO", "ENERGIA", "MOTORE", "SOSTA")):
        T.text(surf, lab, (zona.x, round(zona.y + k * passo) + alto // 2 - 8), 10, TEMA.dim2,
               bold=True)
    if e.status == "retired":
        T.text(surf, "RITIRATO", (r.x + 12, r.y + 62), 16, T.BAD, bold=True)
        T.text(surf, e.dnf_reason or "", (r.x + 12, r.y + 86), 13, TEMA.dim, maxw=fine - r.x - 20)
    else:
        _tre_scorte(sc, surf, r, fine, e)
    larghe = 200 if (e.domanda and e.status != "retired") else 0
    M.radio(surf, _riga_radio(r), TEMA, e, sim, larghe)


def _davanti_dietro(surf, sim, e, fine: int, y: int) -> None:
    corrono = [x for x in sim.order() if x.status == "running"]
    if e not in corrono:
        if e.status == "pitting":
            M.etichetta(surf, fine, y + 6, "AI BOX", T.ACCENT, destra=True)
        return
    i = corrono.index(e)
    for k, (x, g) in enumerate((
            (corrono[i - 1], sim._gap_secondi(corrono[i - 1], e)) if i else (None, 0),
            (corrono[i + 1], sim._gap_secondi(e, corrono[i + 1]))
            if i + 1 < len(corrono) else (None, 0))):
        bx = fine - 112 + k * 58
        su = k == 0
        punta = [(bx, y + 11), (bx + 8, y + 11), (bx + 4, y + 4)] if su else \
                [(bx, y + 5), (bx + 8, y + 5), (bx + 4, y + 12)]
        pygame.draw.polygon(surf, TEMA.dim2, punta)
        T.text(surf, x.code if x else "nessuno", (bx + 12, y), 11,
               TEMA.dim if x else TEMA.dim2, bold=True)
        if x:
            vicino = g < 1.0
            T.text(surf, f"{g:.1f}" if g < 100 else f"{g:.0f}", (bx, y + 14), 18,
                   (T.OK if su else T.WARN) if vicino else BIANCO, bold=True)


def _sotto_al_nome(sc, surf, x: int, y: int, e) -> None:
    """L'avviso che conta adesso, o l'ultimo giro coi suoi tre settori."""
    sim = sc.sim
    avviso = None
    if e.status == "retired":
        return
    if e.damage > 6:
        avviso = (f"DANNI {e.damage:.0f}%", T.BAD)
    elif e.scarica:
        avviso = ("BATTERIA A TERRA", T.BAD)
    elif e.scambio_a:
        avviso = ("NON CEDE", T.BAD) if e.scambio_rifiuto else ("CEDE IL POSTO", T.ACCENT)
    elif e.clipping:
        avviso = ("CLIPPING", T.WARN)
    elif e.override_t > 0:
        avviso = ("OVERRIDE", VIOLA)
    if avviso:
        M.etichetta(surf, x, y, avviso[0], avviso[1])
        return
    if e.giro_scorso > 0:
        col = (VIOLA if abs(e.giro_scorso - sim.best_lap) < 0.002 else
               T.OK if abs(e.giro_scorso - e.best_lap) < 0.002 else TEMA.dim)
        T.text(surf, T.fmt_time(e.giro_scorso), (x, y - 1), 12, col, bold=True)
    x0 = x + 58
    for k, (val, vivo) in enumerate(sim.sector_view(e)):
        col = SETTORE.get(sim.sector_colour(e, k, val) if val > 0 else None, TEMA.pan2)
        if not vivo:
            col = T.mix(col, TEMA.pan, 0.45)
        pygame.draw.rect(surf, col, (x0 + k * 10, y + 4, 8, 7), border_radius=2)


def _tre_scorte(sc, surf, r, fine: int, e) -> None:
    """Le tre cose che finiscono: gomma, batteria, benzina. E il motore, che si
    consuma: quello si vede dove c'e' posto."""
    sim = sc.sim
    y0, passo = r.y + 55, 23 if r.h < 170 else 25
    larga = fine - r.x
    x_b = r.x + 92
    w_b = max(60, min(150, larga - 92 - 118))
    vita = e.vita_gomma()
    restano = max(0, int(e.tyre_life - e.tyre_age))
    lato = gomme.limite(e)
    stato = gomme.etichetta(e)
    if stato in ("fredda", "calda"):
        nota, col = stato, T.WARN
    elif lato:
        nota, col = ("anteriori" if lato == "davanti" else "posteriori"), TEMA.dim
    else:
        nota, col = "", TEMA.dim
    righe = [("GOMMA", vita, M.livello(vita, 0.4, 0.15),
              f"{restano} {'giro' if restano == 1 else 'giri'}", nota, col)]
    piena = max(0.1, getattr(sim, "batteria_max", 4.0))
    q = e.carica / piena
    modo = {"ricarica": "carica", "normale": "in pari", "attacco": "spende"}.get(e.energy_mode, "")
    righe.append(("BATTERIA", q, M.livello(q, 0.5, 0.2), f"{e.carica:.1f} MJ", modo, TEMA.dim))
    if getattr(sim, "senza_benzina", False):
        righe.append(("BENZINA", 0.0, TEMA.dim2, "non serve", "", TEMA.dim))
    else:
        giri = e.fuel / max(0.01, sim.burn_per_lap)
        marg = benzina.margine_giri(sim, e)
        col = T.OK if marg > 0.4 else (T.WARN if marg > -0.2 else T.BAD)
        righe.append(("BENZINA", min(1.0, giri / max(1, sim.laps - e.lap)), col,
                      f"{e.fuel:.0f} kg", f"{marg:+.1f} giri", col))
    if r.h >= 170:
        usura = min(1.0, e.motore_usura)
        righe.append(("MOTORE", usura, M.livello(1.0 - usura, 0.65, 0.35), f"{usura * 100:.0f}%",
                      "consumato", TEMA.dim))
    for k, (lab, quota, col, valore, nota, col_n) in enumerate(righe):
        y = y0 + k * passo
        T.text(surf, lab, (r.x + 12, y + 1), 10, TEMA.dim, bold=True)
        if k == 0:
            M.gomma(surf, (r.x + 76, y + 8), e.tyre, 8)
        T.bar(surf, (x_b, y + 4, w_b, 9), max(0.0, min(1.0, quota)), 1.0, col, bg=TEMA.pan2)
        rv = T.text(surf, valore, (x_b + w_b + 8, y), 12, BIANCO, bold=True)
        T.text(surf, nota, (fine, y), 12, col_n, align="right", maxw=max(10, fine - rv.right - 6))


# ================================================================ i turni
def posti_turno(sc, w: int, h: int) -> dict:
    """Prove e qualifica: la stessa cornice, con dentro pannelli diversi."""
    quali = sc.turno.kind != "prove"
    alta = h >= 760
    nostre = nostre_nel_turno(sc)
    hv = (142 if alta else 122) if nostre else -8
    y_auto = h - PIEDE - hv
    fondo = y_auto - 8
    wt = (292 if quali else 232) if w < 1400 else (340 if quali else 280)
    p = {"torre": pygame.Rect(10, 50, wt, fondo - 50), "auto": [], "quali": quali}
    x, dx = 18 + wt, w - 10
    if not sc.analisi_aperta:
        p["mappa"] = pygame.Rect(x, 50, dx - x, fondo - 50)
    elif quali:
        ht = 182 if not alta else 220
        y = 58 + ht
        wm = int((dx - x) * 0.42)
        wg = int((dx - x) * 0.315)
        p["taglio"] = pygame.Rect(x, 50, dx - x, ht)
        p["mappa"] = pygame.Rect(x, y, wm, fondo - y)
        p["lanciati"] = pygame.Rect(x + wm + 8, y, wg, fondo - y)
        x3 = x + wm + wg + 16
        resto = fondo - y - 16
        a, b = int(resto * 0.45), int(resto * 0.34)
        p["traffico"] = pygame.Rect(x3, y, dx - x3, a)
        p["treni"] = pygame.Rect(x3, y + a + 8, dx - x3, b)
        p["fuori"] = pygame.Rect(x3, y + a + b + 16, dx - x3, fondo - y - a - b - 16)
    else:
        ht = 136 if not alta else 170
        y = 58 + ht
        wm = int((dx - x) * 0.34)
        wd = 236 if w < 1400 else 300
        p["programma"] = pygame.Rect(x, 50, dx - x, ht)
        p["mappa"] = pygame.Rect(x, y, wm, fondo - y)
        p["lunghi"] = pygame.Rect(x + wm + 8, y, dx - wd - 16 - x - wm, fondo - y)
        a = int((fondo - y - 8) * 0.51)
        p["durata"] = pygame.Rect(dx - wd, y, wd, a)
        p["settori"] = pygame.Rect(dx - wd, y + a + 8, wd, fondo - y - a - 8)
    m = p["mappa"]
    p["riga"] = pygame.Rect(m.x + 6, m.bottom - 32, m.w - 12, 26)
    if nostre:
        larga = (w - 20 - 8 * (len(nostre) - 1)) / len(nostre)
        p["auto"] = [(q, pygame.Rect(round(10 + k * (larga + 8)), y_auto, round(larga), hv))
                     for k, q in enumerate(nostre)]
    return p


def nostre_nel_turno(sc) -> list:
    if sc.turno is None:
        return []
    return [p for p in sc.turno.piste.values() if p.e.team_id == sc.gs.player_team]


def costruisci_turno(sc, w: int, h: int, scritte=VELOCITA) -> None:
    y = h - PIEDE + 6
    x = M.velocita(sc, 10, y, 32, TEMA, scritte)
    M.in_riga(sc, x, y, 32, TEMA,
              [("Vai alla fine del turno", sc.skip_turno, False, True, ""),
               ("Analisi", sc.cambia_analisi, sc.analisi_aperta, True,
                "I pannelli attorno alla mappa. Spento, la mappa prende tutto lo spazio")],
              destra=w - 10)
    da = len(sc.widgets)
    sc._comandi_vista(posti_turno(sc, w, h)["mappa"])
    M.vesti(sc, da, TEMA)


def disegna_turno(sc, surf) -> None:
    w, h = surf.get_size()
    surf.fill(TEMA.fondo)
    p = posti_turno(sc, w, h)
    _testa_turno(sc, surf, w)
    surf.set_clip(p["mappa"])
    sc._turno_map(surf, p["mappa"])
    surf.set_clip(None)
    pygame.draw.rect(surf, TEMA.filo, p["mappa"], 1, border_radius=TEMA.raggio)
    _cronaca(sc, surf, p["riga"], sc.turno.eventi)
    _torre_turno(sc, surf, p["torre"], p["quali"])
    v = sc.vetrina
    for nome, disegna, ogni in (("taglio", _taglio, 0.3), ("lanciati", _lanciati, 0.12),
                                ("traffico", _traffico, 0.3), ("treni", _treni, 0.6),
                                ("fuori", _fuori_adesso, 0.4), ("programma", _programma, 0.3),
                                ("lunghi", _lunghi, 0.6), ("durata", _durata, 1.5),
                                ("settori", _settori, 0.6)):
        if nome in p:
            v.mostra(surf, nome, p[nome], lambda s, r, f=disegna: f(sc, s, r), ogni)
    for q, r in p["auto"]:
        _vettura_turno(sc, surf, r, q)


def _orologio(secondi: float) -> str:
    m, s = divmod(int(max(0.0, secondi)), 60)
    return f"{m}:{s:02d}"


def _testa_turno(sc, surf, w: int) -> None:
    u = sc.turno
    x = _fascia(surf, sc, w, sc.track.gp.upper() if sc.track.gp else sc.track.name.upper())
    nome = sc._titolo_turno()
    larga = min(T.width(nome, 14, bold=True) + 18, 330)
    pygame.draw.rect(surf, ROSSO, (x, 10, larga, 22), border_radius=4)
    T.text(surf, nome, (x + larga // 2, 11), 14, BIANCO, bold=True, align="center",
           maxw=larga - 10)
    resta = u.resta()
    T.text(surf, _orologio(resta), (x + larga + 16, 4), 25,
           T.BAD if resta < 120 else (T.WARN if resta < 300 else BIANCO), bold=True)
    gomma = max(0.0, (sc.ws.rubber - PACE.PISTA_VERDE) / (PACE.PISTA_GOMMATA - PACE.PISTA_VERDE))
    voci = []
    if u.best_lap > 0:
        voci.append((f"{u.best_by}  {T.fmt_time(u.best_lap)}", 13, VIOLA))
    voci += [(f"PISTA GOMMATA {min(1.0, gomma) * 100:.0f}%", 12, TEMA.dim),
             (f"ASFALTO {u.weather.track_temp:.0f}\u00b0", 12, TEMA.dim),
             (u.weather.label.upper(), 12, TEMA.dim)]
    _a_destra(surf, w - 14, 12, voci)


def _torre_turno(sc, surf, r, quali: bool) -> None:
    """Il tabellone dei tempi. In qualifica l'ultima colonna e' quella che conta:
    quanto manca all'ultimo posto buono."""
    u = sc.turno
    M.lastra(surf, r, TEMA)
    righe = u.righe()
    keep = u.taglio_ora if quali else 0
    limite = u.tempo_taglio() if quali else 0.0
    d = r.w - (292 if quali else 232)
    c_t = r.x + 138 + d // 2
    c_1 = r.right - 58 if quali else r.right - 10
    T.text(surf, "TEMPO", (c_t, r.y + 5), 10, TEMA.dim2, bold=True, align="right")
    T.text(surf, "DAL TAGLIO" if keep else "DAL PRIMO", (c_1, r.y + 5), 10, TEMA.dim2, bold=True,
           align="right")
    if quali:
        T.text(surf, "ORA", (r.right - 10, r.y + 5), 10, TEMA.dim2, bold=True, align="right")
    vivi = sum(1 for p in righe if not p.fuori)
    stacchi = (8 if keep and vivi > keep else 0)
    rh = min(28.0, (r.h - 27 - stacchi) / max(1, len(righe)))
    corpo = 14 if rh >= 23 else (13 if rh >= 16.5 else 12)
    y = r.y + 24.0
    sc._torre_testa = None
    for i, p in enumerate(righe):
        e = p.e
        if stacchi and i == keep:
            pygame.draw.rect(surf, ROSSO, (r.x + 3, round(y) + 1, r.w - 6, 5), border_radius=2)
            if not fx.LEGGERO:
                fx.splendi(surf, (r.centerx, round(y) + 3), r.w // 3, ROSSO, 0.18)
            y += stacchi
        q = pygame.Rect(r.x + 3, round(y), r.w - 6, round(y + rh) - round(y) - 1)
        if e.team_id == sc.gs.player_team:
            M.lastra(surf, q, TEMA, colore=T.mix(TEMA.pan, e.colour, 0.22), tinta=e.colour,
                     bordo=T.mix(TEMA.pan, e.colour, 0.5), ombra=False, forza=0.6)
        elif keep and i >= keep and not p.fuori:
            pygame.draw.rect(surf, T.mix(TEMA.pan, ROSSO, 0.14), q)
        elif i % 2:
            pygame.draw.rect(surf, T.mix(TEMA.pan, BIANCO, 0.025), q)
        ty = q.y + (q.h - corpo) / 2 - 2
        col = TEMA.dim2 if p.fuori else BIANCO
        T.text(surf, str(i + 1), (r.x + 23, ty), corpo, col, bold=True, align="right")
        pygame.draw.rect(surf, e.colour, (r.x + 29, q.y + 2, 4, q.h - 4), border_radius=2)
        T.text(surf, e.code, (r.x + 38, ty), corpo, col, bold=True)
        if p.tempo > 0:
            T.text(surf, T.fmt_time(p.tempo), (c_t, ty), corpo - 1,
                   VIOLA if abs(p.tempo - u.best_lap) < 0.002 else col, align="right")
            if keep and limite and not p.fuori:
                s = p.tempo - limite
                T.text(surf, f"{s:+.3f}" if abs(s) > 0.0005 else "limite", (c_1, ty), corpo - 1,
                       T.OK if s <= 0.0005 else T.BAD, align="right")
            elif p.tempo > u.best_lap + 0.0005 and u.best_lap > 0 and not p.fuori:
                T.text(surf, f"+{p.tempo - u.best_lap:.3f}", (c_1, ty), corpo - 1, TEMA.dim,
                       align="right")
        else:
            T.text(surf, "senza tempo", (c_t, ty), 11, TEMA.dim2, align="right")
        if quali:
            testo, tinta = {"giro": ("GIRO", VIOLA), "uscita": ("esce", T.ACCENT),
                            "rientro": ("rientra", TEMA.dim)}.get(p.stato, ("box", TEMA.dim2))
            if p.fuori:
                testo, tinta = f"fuori in {u.fasi[p.fase_uscita][0].split()[0]}", TEMA.dim2
            T.text(surf, testo, (r.right - 9, ty), 11, tinta, bold=p.stato == "giro",
                   align="right")
        elif p.stato == "giro":
            pygame.draw.rect(surf, VIOLA, (r.x + 1, q.y, 2, q.h))
        y += rh


def _vettura_turno(sc, surf, r, p) -> None:
    u, e = sc.turno, p.e
    colore = tuple(e.colour[:3])
    M.lastra(surf, r, TEMA, tinta=colore, forza=0.34)
    pygame.draw.rect(surf, colore, (r.x + 5, r.y, r.w - 10, 3))
    M.posto(surf, (r.x + 10, r.y + 12, 50, 34), f"P{u.righe().index(p) + 1}", colore)
    T.text(surf, GG.cognome(e.name), (r.x + 70, r.y + 9), 17, BIANCO, bold=True, maxw=176)
    T.text(surf, u.etichetta(p), (r.x + 70, r.y + 31), 12, VIOLA if p.stato == "giro" else TEMA.dim,
           maxw=176)
    corsa = p.corse[min(p.indice, len(p.corse) - 1)] if p.corse else None
    M.gomma(surf, (r.x + 264, r.y + 28), corsa.mescola if corsa else p.mescola, 10)
    x = r.x + 290
    voci = [("MIGLIORE", T.fmt_time(p.tempo) if p.tempo > 0 else "-",
             VIOLA if p.tempo > 0 and abs(p.tempo - u.best_lap) < 0.002 else BIANCO)]
    if p.tempo > 0 and u.best_lap > 0:
        voci.append(("DAL PRIMO", f"+{max(0.0, p.tempo - u.best_lap):.3f}", BIANCO))
    limite = u.tempo_taglio()
    if limite and p.tempo > 0 and not p.fuori:
        s = p.tempo - limite
        voci.append(("DAL TAGLIO", f"{s:+.3f}", T.OK if s <= 0 else T.BAD))
    elif u.kind == "prove" or not limite:
        quante = len(p.corse) + p.restanti
        voci.append(("USCITE", f"{min(quante, p.indice + (p.stato != 'box'))} di {quante}",
                     BIANCO))
    passo = min(130, (r.right - 10 - x) // 3)
    for k, (lab, val, col) in enumerate(voci):
        T.text(surf, lab, (x + k * passo, r.y + 9), 10, TEMA.dim2, bold=True)
        T.text(surf, val, (x + k * passo, r.y + 21), 17, col, bold=True, maxw=passo - 6)
    alto = r.h - 54 - 32
    larga = (r.w - 20 - 12) / 3
    vivo = p.stato == "giro"
    for k in range(3):
        q = pygame.Rect(round(r.x + 10 + k * (larga + 6)), r.y + 54, round(larga), alto)
        fresco = p.live[k] if vivo else 0.0
        val = fresco or p.settori[k]
        col = SETTORE.get(u.sector_colour(p, k, val) if val > 0 else None, TEMA.filo)
        acceso = bool(fresco) or not vivo
        M.lastra(surf, q, TEMA, colore=T.mix(TEMA.pan2, col, 0.26 if acceso and val else 0.05),
                 bordo=T.mix(TEMA.filo, col, 0.5 if acceso else 0.1), ombra=False)
        pygame.draw.rect(surf, col, (q.x + 1, q.y + 3, 3, q.h - 6))
        cy = q.centery
        T.text(surf, f"S{k + 1}", (q.x + 12, cy - 8), 12, TEMA.dim, bold=True)
        if val <= 0:
            continue
        T.text(surf, f"{val:.3f}", (q.x + 36, cy - 11), 15, BIANCO if acceso else TEMA.dim,
               bold=True)
        if u.best_sectors[k] > 0:
            s = val - u.best_sectors[k]
            T.text(surf, "il migliore" if s < 0.0005 else f"{s:+.3f}", (q.right - 9, cy - 9), 12,
                   VIOLA if s < 0.0005 else TEMA.dim, align="right")
    M.radio(surf, _riga_radio(r), TEMA, e, u)


# ---------------------------------------------------------------- le prove
CORSE = {"controllo": "CONTROLLO", "passo": "LUNGO", "qualifica": "GIRO SECCO"}


def _programma(sc, surf, r) -> None:
    """Le uscite della sessione, su una linea del tempo."""
    u = sc.turno
    corpo = M.pannello(surf, r, TEMA, "IL PROGRAMMA DEL TURNO", "ogni blocco e' un'uscita",
                       ombra=False)
    nostre = nostre_nel_turno(sc)
    if not nostre or u.durata <= 0:
        return
    x0 = r.x + 62
    larga = r.right - 14 - x0
    px = larga / u.durata
    rh = (corpo.h - 20) / len(nostre)
    rh_max = min(rh, 60)
    minuti = int(u.durata / 60)
    ogni = 10 if minuti <= 90 else 30
    for m in range(0, minuti + 1, ogni):
        x = x0 + m * 60 * px
        pygame.draw.line(surf, RIGA, (x, corpo.y), (x, corpo.bottom - 18))
        T.text(surf, f"{m}'", (x, corpo.bottom - 17), 10, TEMA.dim2, align="center")
    for k, p in enumerate(nostre):
        y = corpo.y + 2 + k * rh
        T.text(surf, p.e.code, (r.x + 14, y + rh_max / 2 - 11), 14, BIANCO, bold=True)
        for i, c in enumerate(p.corse):
            a = x0 + c.t_uscita * px
            b = min(x0 + larga, a + c.tempo * (c.giri + 1.6) * px)
            q = pygame.Rect(round(a), round(y), max(18, round(b - a) - 2), int(rh_max) - 4)
            col = C.COMPOUNDS.get(c.mescola, C.COMPOUNDS["medium"])["colour"]
            fatta = i < p.indice
            ora = i == p.indice and p.stato != "box"
            sotto = T.mix(col, TEMA.pan, 0.58 if fatta else (0.22 if ora else 0.84))
            pygame.draw.rect(surf, sotto, q, border_radius=4)
            pygame.draw.rect(surf, T.mix(col, TEMA.pan, 0.0 if ora else 0.35), q, 1,
                             border_radius=4)
            if q.w < 26:
                continue
            tinta = M.NERO if T._luminanza(sotto) > 0.24 else BIANCO
            nome = CORSE.get(c.tipo, c.tipo.upper())
            if T.width(nome, 11, bold=True) > q.w - 10:
                nome = {"controllo": "CONTR.", "passo": "LUNGO", "qualifica": "SECCO"}[c.tipo] \
                    if c.tipo in CORSE else nome
            T.text(surf, nome, (q.x + 6, q.y + 1), 11, tinta, bold=True, maxw=q.w - 8)
            if q.h >= 28:
                T.text(surf, f"{c.giri} {'giri' if c.giri > 1 else 'giro'}", (q.x + 6, q.y + 14),
                       11, tinta, maxw=q.w - 8)
    qui = x0 + min(u.durata, u.t) * px
    pygame.draw.line(surf, ROSSO, (qui, corpo.y - 3), (qui, corpo.bottom - 18), 2)


def _lunghi(sc, surf, r) -> None:
    """Il passo sui lunghi: di quanto cala il giro, giro dopo giro."""
    u = sc.turno
    corpo = M.pannello(surf, r, TEMA, "IL PASSO SUI LUNGHI", "un punto e' un giro", ombra=False)
    serie = []
    for p in nostre_nel_turno(sc):
        for i, c in enumerate(p.corse):
            n = c.giri if i < p.indice else (p.giri_fatti if i == p.indice else 0)
            if c.tipo == "passo" and n >= 3:
                # il primo giro del lungo ha la gomma fredda: non dice niente
                serie.append((p.e.code, c.mescola, [u._giro_di(c, k) for k in range(1, n)]))
    if not serie:
        T.text(surf, "Nessun lungo ancora", (r.centerx, r.centery - 10), 13, TEMA.dim,
               align="center")
        T.text(surf, "la curva parte dopo tre giri", (r.centerx, r.centery + 8), 12, TEMA.dim2,
               align="center")
        return
    serie = serie[-4:]
    valori = [v for q in serie for v in q[2]]
    lo, hi = min(valori) - 0.1, max(valori) + 0.1
    hi = max(hi, lo + 0.8)
    n = max(len(q[2]) for q in serie)
    g = pygame.Rect(r.x + 52, corpo.y + 6, r.w - 134, corpo.h - 28)

    def y_di(v):
        return g.y + (hi - v) / (hi - lo) * g.h

    def x_di(k):
        return g.x + k / max(1, n - 1) * g.w
    passo = M.passo_tacche(hi - lo, 5)
    z = math.ceil(lo / passo) * passo
    while z < hi:
        pygame.draw.line(surf, RIGA, (g.x, y_di(z)), (g.right, y_di(z)))
        T.text(surf, T.fmt_time(z)[:-2], (g.x - 6, y_di(z) - 8), 10, TEMA.dim2, align="right")
        z += passo
    for k in range(0, n, 2 if n < 18 else 4):
        T.text(surf, str(k + 2), (x_di(k), g.bottom + 5), 10, TEMA.dim2, align="center")
    fine = []
    for sigla, m, q in serie:
        col = C.COMPOUNDS[m]["colour"]
        punti = [(x_di(k), y_di(v)) for k, v in enumerate(q)]
        M.curva(surf, col, punti, 2)
        for pt in punti:
            pygame.draw.circle(surf, col, pt, 3)
        fine.append([punti[-1][1], sigla, m, (q[-1] - q[0]) / max(1, len(q) - 1)])
    for y, sigla, m, cala in M.separa(fine, 31, g.y + 14, g.bottom - 10):
        T.text(surf, sigla, (g.right + 10, y - 15), 12, BIANCO, bold=True)
        M.gomma(surf, (g.right + 46, y - 7), m, 5)
        T.text(surf, f"{cala:+.2f} al giro", (g.right + 10, y - 1), 10,
               T.WARN if cala > 0.06 else T.OK)


def _durata(sc, surf, r) -> None:
    """Quanto dureranno le gomme in gara, per quello che si sa fin qui."""
    corpo = M.pannello(surf, r, TEMA, "QUANTO DURANO IN GARA", ombra=False)
    previste = lunghi.previsione(sc.gs, sc.ws, sc.gs.player)
    if not previste:
        return
    massimo = max(1.0, float(sc.track.laps))
    rh = corpo.h / len(previste)
    x0, larga = r.x + 38, r.w - 38 - 72
    for k, (m, giri, dubbio) in enumerate(previste):
        cy = corpo.y + (k + 0.5) * rh - 3
        col = C.COMPOUNDS[m]["colour"]
        M.gomma(surf, (r.x + 20, cy), m, 9)
        pygame.draw.rect(surf, TEMA.pan2, (x0, cy - 4, larga, 8), border_radius=4)

        def x_di(g):
            return x0 + max(0.0, min(1.0, g / massimo)) * larga
        a, b = x_di(giri - 2 * dubbio), x_di(giri + 2 * dubbio)
        pygame.draw.rect(surf, T.mix(col, TEMA.pan, 0.55), (a, cy - 7, max(2, b - a), 14),
                         border_radius=4)
        pygame.draw.rect(surf, col, (x_di(giri) - 2, cy - 9, 4, 18), border_radius=2)
        T.text(surf, f"{giri:.0f} giri", (r.right - 12, cy - 16), 13, BIANCO, bold=True,
               align="right")
        T.text(surf, f"\u00b1{2 * dubbio:.0f}", (r.right - 12, cy), 11,
               T.OK if 2 * dubbio < giri * 0.15 else T.WARN, align="right")


def _settori(sc, surf, r) -> None:
    u = sc.turno
    corpo = M.pannello(surf, r, TEMA, "DOVE LASCIAMO TEMPO", "dal migliore", ombra=False)
    nostre = nostre_nel_turno(sc)
    persi = [p.migliori[i] - u.best_sectors[i] for p in nostre for i in range(3)
             if p.migliori[i] > 0]
    if not persi:
        T.text(surf, "Ancora nessun giro buono", (r.centerx, corpo.centery - 8), 12, TEMA.dim,
               align="center")
        return
    massimo = max([0.3] + persi)
    alto = corpo.h / 3
    for i in range(3):
        y = corpo.y + i * alto
        T.text(surf, f"S{i + 1}", (r.x + 12, y + alto / 2 - 12), 13, TEMA.dim, bold=True)
        for k, p in enumerate(nostre):
            if p.migliori[i] <= 0:
                continue
            s = p.migliori[i] - u.best_sectors[i]
            yy = y + alto / 2 - 8 * len(nostre) + k * 16 - 2
            T.text(surf, p.e.code, (r.x + 38, yy), 11, BIANCO, bold=True)
            T.bar(surf, (r.x + 70, round(yy) + 5, r.w - 124, 7), max(0.01, s / massimo), 1.0,
                  T.OK if s < 0.15 else (T.WARN if s < 0.45 else T.BAD), bg=TEMA.pan2)
            T.text(surf, f"{s:+.2f}", (r.right - 12, yy), 11, TEMA.dim, align="right")


# -------------------------------------------------------------- la qualifica
def _taglio(sc, surf, r) -> None:
    """Tutti in fila sul tempo: a sinistra del filo si passa, a destra si va a casa.

    Nell'ultimo turno non esce piu' nessuno, e il filo diventa la pole.
    """
    u = sc.turno
    keep, limite = u.taglio_ora, u.tempo_taglio()
    vivi = [p for p in u.righe() if not p.fuori]
    con = [p for p in vivi if p.tempo > 0]
    senza = [p for p in vivi if p.tempo <= 0]
    if keep:
        titolo, nota = f"IL TAGLIO: PASSANO I PRIMI {keep}", "secondi dall'ultimo posto buono"
        zero = limite
    else:
        titolo, nota, zero = "LA POLE", "secondi dal migliore", u.best_lap
    corpo = M.pannello(surf, r, TEMA, titolo, nota, ombra=False)
    if not con or not zero:
        T.text(surf, "Si aspettano i primi tempi" if not con else
               f"Il taglio si vede quando {keep} macchine hanno un tempo",
               (r.centerx, corpo.centery - 14), 14, TEMA.dim, align="center")
        return
    x0, x1 = r.x + 22, r.right - (92 if senza else 24)
    scarti = [p.tempo - zero for p in con]
    lo = max(-2.6, min(scarti) - 0.1)
    hi = min(2.4, max(0.5, max(scarti) + 0.1))

    def x_di(s):
        return x0 + (max(lo, min(hi, s)) - lo) / (hi - lo) * (x1 - x0)
    ay = corpo.y + round((corpo.h - 18) * 0.46)
    xc = x_di(0.0)
    if keep:
        pygame.draw.rect(surf, T.mix(TEMA.pan, T.OK, 0.5), (x0, ay - 3, xc - x0, 6),
                         border_radius=3)
    pygame.draw.rect(surf, T.mix(TEMA.pan, ROSSO if keep else VIOLA, 0.6),
                     (xc, ay - 3, x1 - xc, 6), border_radius=3)
    passo = M.passo_tacche(hi - lo, 9)
    z = math.ceil(lo / passo) * passo
    while z <= hi + 1e-6:
        pygame.draw.line(surf, TEMA.filo, (x_di(z), ay + 5), (x_di(z), ay + 9))
        if abs(z) > 0.01:
            T.text(surf, f"{z:+.1f}", (x_di(z), r.bottom - 18), 10, TEMA.dim2, align="center")
        z += passo
    pygame.draw.line(surf, ROSSO if keep else VIOLA, (xc, corpo.y + 2), (xc, r.bottom - 20), 3)
    # le sigle si mettono sopra e sotto il filo, dove non ne coprono un'altra;
    # le nostre per prime, cosi' il posto migliore e' loro
    presi: list = []
    sopra = [corpo.y + 4 + k * 18 for k in range(max(1, (ay - corpo.y - 26) // 18 + 1))]
    sotto = [ay + 14 + k * 18 for k in range(max(1, (r.bottom - 22 - ay - 30) // 18 + 1))]
    file = [y for coppia in zip(reversed(sopra), sotto) for y in coppia]
    file += [y for y in sopra + sotto if y not in file]
    for p in sorted(con, key=lambda p: p.e.team_id != sc.gs.player_team):
        x = x_di(p.tempo - zero)
        mio = p.e.team_id == sc.gs.player_team
        for y in file:
            q = pygame.Rect(round(x) - 17, y, 34, 16)
            if q.inflate(4, 0).collidelist(presi) < 0:
                break
        else:
            pygame.draw.circle(surf, p.e.colour, (x, ay), 4)
            continue
        presi.append(q)
        pygame.draw.line(surf, T.mix(p.e.colour, TEMA.pan, 0.3),
                         (x, q.bottom if y < ay else q.y), (x, ay))
        pygame.draw.circle(surf, p.e.colour, (x, ay), 5 if mio else 4)
        chiaro = T._luminanza(p.e.colour) > 0.42
        pygame.draw.rect(surf, p.e.colour if mio else TEMA.pan2, q, border_radius=3)
        T.text(surf, p.e.code, (q.centerx, q.y), 11, M.NERO if mio and chiaro else BIANCO,
               bold=True, align="center")
        if not mio:
            pygame.draw.rect(surf, p.e.colour, (q.x, q.y + 1, 3, q.h - 2))
    if senza:
        T.text(surf, "SENZA TEMPO", (r.right - 12, corpo.y), 10, TEMA.dim2, bold=True,
               align="right")
        quante = max(1, (corpo.h - 36) // 16)
        for i, p in enumerate(senza[:quante * 2]):
            T.text(surf, p.e.code, (r.right - 12 - (i // quante) * 36, corpo.y + 16 + (i % quante) * 16),
                   11, TEMA.dim, align="right")


def _lanciati(sc, surf, r) -> None:
    """Chi e' nel giro buono, e dove finirebbe tenendo il passo tenuto fin qui."""
    u = sc.turno
    limite = u.tempo_taglio() or u.best_lap
    corpo = M.pannello(surf, r, TEMA, "CHI E' LANCIATO",
                       "contro il taglio" if u.taglio_ora else "contro la pole", ombra=False)
    giri = sorted((p for p in u.piste.values() if p.stato == "giro"), key=lambda p: -p.quota)
    if not giri:
        T.text(surf, "Nessuno: si aspetta", (r.centerx, corpo.centery - 12), 13, TEMA.dim,
               align="center")
        return
    buoni = u.best_sectors
    x0 = r.x + 62
    larga = r.w - 62 - 58
    for k, p in enumerate(giri[:int((corpo.h - 4) // 27)]):
        y = corpo.y + 4 + k * 27
        if p.e.team_id == sc.gs.player_team:
            pygame.draw.rect(surf, T.mix(TEMA.pan, p.e.colour, 0.38), (r.x + 4, y - 2, r.w - 8, 25),
                             border_radius=4)
        pygame.draw.rect(surf, p.e.colour, (r.x + 10, y + 2, 4, 16), border_radius=2)
        T.text(surf, p.e.code, (r.x + 20, y + 1), 13, BIANCO, bold=True)
        w = larga / 3
        for i in range(3):
            v = p.live[i]
            col = SETTORE.get(u.sector_colour(p, i, v) if v > 0 else None, TEMA.pan2)
            pygame.draw.rect(surf, col, (round(x0 + i * w), y + 6, int(w) - 3, 9), border_radius=2)
        pygame.draw.rect(surf, BIANCO, (x0 + min(1.0, p.quota) * larga - 1, y + 3, 2, 15))
        fatti = [i for i in range(3) if p.live[i] > 0]
        if fatti and limite and all(buoni):
            # chi ha gia' perso due decimi in un settore ne perdera' altri negli
            # altri: si allunga il distacco preso fin qui
            perso = sum(p.live[i] - buoni[i] for i in fatti)
            s = sum(buoni) + perso * 3 / len(fatti) - limite
            T.text(surf, f"{s:+.2f}", (r.right - 12, y + 1), 13, T.OK if s < 0 else T.BAD,
                   bold=True, align="right")
        else:
            T.text(surf, "...", (r.right - 12, y + 1), 13, TEMA.dim2, align="right")


def _traffico(sc, surf, r) -> None:
    u = sc.turno
    corpo = M.pannello(surf, r, TEMA, "PISTA E TRAFFICO", ombra=False)
    stati = [p.stato for p in u.piste.values()]
    aspettano = sum(1 for p in u.piste.values() if p.stato == "box" and p.attesa > 1)
    voci = (("nel giro buono", stati.count("giro"), VIOLA),
            ("in preparazione", stati.count("uscita"), T.ACCENT),
            ("aspettano ai box", aspettano, T.WARN))
    alto = corpo.h / 3
    for i, (lab, n, col) in enumerate(voci):
        y = corpo.y + i * alto + alto / 2 - 14
        T.text(surf, str(n), (r.x + 28, y), 19, col if n else TEMA.dim2, bold=True, align="center")
        T.text(surf, lab, (r.x + 50, y + 5), 12, TEMA.dim, maxw=r.w - 58)


def _treni(sc, surf, r) -> None:
    corpo = M.pannello(surf, r, TEMA, "MORBIDE NUOVE RIMASTE", ombra=False)
    nostre = nostre_nel_turno(sc)
    if not getattr(sc.ws, "tyre_stock", None) or not nostre:
        return
    alto = corpo.h / len(nostre)
    for k, p in enumerate(nostre):
        y = corpo.y + k * alto + alto / 2 - 11
        n = int(TY.stock_of(sc.ws, p.e.driver_id).get("soft", 0))
        T.text(surf, p.e.code, (r.x + 12, y), 13, BIANCO, bold=True)
        for i in range(min(n, (r.w - 90) // 20)):
            M.gomma(surf, (r.x + 58 + i * 20, y + 9), "soft", 7)
        T.text(surf, str(n), (r.right - 12, y), 13, BIANCO if n else T.BAD, bold=True,
               align="right")


def _fuori_adesso(sc, surf, r) -> None:
    u = sc.turno
    keep = u.taglio_ora
    vivi = [p for p in u.righe() if not p.fuori]
    M.lastra(surf, r, TEMA, ombra=False)
    if keep:
        lab, chi, col = "FUORI ADESSO", vivi[keep:], T.BAD
    else:
        lab, chi, col = "PRIMA FILA ADESSO", [p for p in vivi[:2] if p.tempo > 0], VIOLA
    T.text(surf, lab, (r.x + 10, r.y + 5), 11, TEMA.dim, bold=True)
    T.text(surf, "  ".join(p.e.code for p in chi) or "-", (r.x + 10, r.y + 21), 12, col, bold=True,
           maxw=r.w - 20)
