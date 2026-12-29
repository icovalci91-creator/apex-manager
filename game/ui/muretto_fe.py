"""Il muretto della Formula E: la qualifica a duelli e la gara dell'energia.

Qui non si contano i giri e quasi non si guardano le gomme: si guarda quanta
energia resta, contro quella che serve per arrivare in fondo e contro quella di
chi sta davanti. L'anello al centro del pannello, il grafico del piano e la fila
di chi puo' attaccare chi dicono la stessa cosa da tre distanze diverse.

La qualifica invece e' una serata di duelli, e si racconta uno alla volta.
"""
from __future__ import annotations

import math
import random

import pygame

from ..core import formulae as FE
from ..sim import muretto as MU
from . import bandiere, fx, hd, segnali, trackdraw
from . import grafica_gara as GG
from . import theme as T
from . import muretto_base as M
from .muretto_base import BIANCO, VIOLA

CIANO = (0, 214, 244)
ATTACK = (255, 70, 200)
LIME = (166, 240, 70)
NOTTE = (7, 9, 24)
TEMA = M.Tema(fondo=NOTTE, pan=(15, 19, 45), pan2=(27, 34, 72), filo=(48, 58, 112),
              accento=CIANO, dim=(158, 171, 210), dim2=(118, 131, 176), raggio=2, taglio=12)
RIGA = (30, 38, 80)
VELOCITA = ("II", "x1", "x4", "x12", "x40")
PIEDE = 44
FASI = ("quarti", "semifinali", "finale")
NOMI_FASI = {"quarti": "QUARTO DI FINALE", "semifinali": "SEMIFINALE", "finale": "FINALE"}


FUORI = {"quarti": "fuori ai quarti", "semifinali": "fuori in semifinale",
         "finale": "battuta in finale"}


def _sfondo(surf) -> None:
    """La notte, con le strisce oblique che la attraversano appena."""
    w, h = surf.get_size()
    surf.fill(NOTTE)
    for x in range(-270, w, 90):
        pygame.draw.polygon(surf, (10, 13, 33), [(x + 270, 0), (x + 310, 0), (x + 40, h), (x, h)])


def _striscia(surf, rect, colore, k: int = 6) -> None:
    """Una targa inclinata: in Formula E niente e' dritto."""
    r = pygame.Rect(rect)
    k = min(k, r.w // 2)
    pygame.draw.polygon(surf, colore, [(r.x + k, r.y), (r.right, r.y), (r.right - k, r.bottom),
                                       (r.x, r.bottom)])


def _intervallo(scritta: float) -> str:
    return f"+{scritta:.1f}" if scritta < 100 else f"+{scritta:.0f}"


def _orologio(s: float) -> str:
    m, sec = divmod(int(max(0.0, s)), 60)
    return f"{m}:{sec:02d}"


# ================================================================ la gara
def nostre(sc) -> list:
    return [e for e in (sc.sim.entrants if sc.sim else []) if e.is_player]


def posti_gara(sc, w: int, h: int) -> dict:
    grande = w >= 1400
    fondo = h - PIEDE - 2
    wt = 306 if not grande else 356
    noi = nostre(sc)
    wr = (338 if not grande else 432) if noi else -8
    p = {"torre": pygame.Rect(10, 52, wt, fondo - 52), "auto": []}
    x = 18 + wt
    larga = w - 10 - wr - 8 - x
    if sc.analisi_aperta and noi:
        hv = 82 if h < 760 else 96
        hp = 196 if h < 760 else 280
        p["mappa"] = pygame.Rect(x, 52, larga, fondo - 52 - hp - hv - 16)
        p["piano"] = pygame.Rect(x, fondo - hv - 8 - hp, larga, hp)
        p["vicini"] = pygame.Rect(x, fondo - hv, larga, hv)
    else:
        p["mappa"] = pygame.Rect(x, 52, larga, fondo - 52)
    m = p["mappa"]
    p["riga"] = pygame.Rect(m.x + 6, m.bottom - 32, m.w - 12, 26)
    if noi:
        alto = (fondo - 52 - 8 * (len(noi) - 1)) / len(noi)
        alto = min(alto, 420)
        p["auto"] = [(e, pygame.Rect(w - 10 - wr, round(52 + k * (alto + 8)), wr, round(alto)))
                     for k, e in enumerate(noi)]
    return p


def _griglia(r) -> dict:
    """Le altezze dentro al pannello di una macchina, uguali per chi disegna e
    per chi mette i tasti."""
    y = r.y + 50
    basso = r.bottom - 48                       # la riga della radio
    passo = max(24, min(34, (basso - y - 100) / 4))
    anello = basso - 4 * passo - y
    righe = [round(y + anello + k * passo) for k in range(4)]
    return {"anello": pygame.Rect(r.x + 14, y, r.w - 28, round(anello)), "righe": righe,
            "alto": min(26, int(passo) - 4),
            "radio": pygame.Rect(r.x + 1, r.bottom - 45, r.w - 2, 44)}


def costruisci_gara(sc, w: int, h: int) -> None:
    y = h - PIEDE + 6
    x = M.velocita(sc, 10, y, 32, TEMA, VELOCITA)
    vive = [e for e in nostre(sc) if e.status == "running"]
    delegata = sc.delegato()
    voci = [("Fino alla fine", sc.salta, False, True,
             "La gara scorre da sola fino alla bandiera a scacchi"),
            ("Analisi", sc.cambia_analisi, sc.analisi_aperta, True,
             "I pannelli sotto alla mappa. Spento, la mappa prende tutto lo spazio")]
    if nostre(sc):
        voci.append(("Delega al team principal", sc.delega, delegata, True,
                     "La gara la gestisce lui: ordini, passo, Attack Mode, Boost"))
    if len(vive) >= 2:
        voci += [("Scambia posizioni", sc.chiedi_scambio, False, not delegata,
                  "Lascialo passare: si chiede, non si impone"),
                 ("Tieni le posizioni", sc.tieni_posizioni,
                  all(e.tieni_posizioni for e in vive), not delegata,
                  "Fra le nostre due non si combatte piu'")]
    M.in_riga(sc, x, y, 32, TEMA, voci, destra=w - 10)
    p = posti_gara(sc, w, h)
    da = len(sc.widgets)
    sc._comandi_vista(p["mappa"])
    M.vesti(sc, da, TEMA)
    for e, r in p["auto"]:
        _comandi_auto(sc, e, r)


def _comandi_auto(sc, e, r) -> None:
    sim = sc.sim
    g = _griglia(r)
    mia = not e.delegato and e.status == "running"
    d = e.driver_id
    y_a, y_b, y_d, y_p = g["righe"]
    alto = g["alto"]
    larga = 112 if r.w < 400 else 140
    x = r.right - 14 - larga
    # l'Attack Mode: si chiede, e si prende al prossimo passaggio nella zona
    if e.attack_attivo > 0:
        lab = f"{_orologio(e.attack_attivo)} acceso"
    elif e.attack_chiesto:
        lab = "Nella zona..."
    else:
        lab = "Prendi Attack"
    puo = sim.attack_disponibile(e)
    preso = e.attack_attivo > 0 or e.attack_chiesto
    t = M.Tasto((x, y_a, larga, alto), lab, lambda: sc.attack(d), TEMA, preso,
                (mia and puo and not e.attack_chiesto),
                forte=ATTACK if puo and not preso else None,
                tip="Si prende passando fuori traiettoria: costa tempo adesso")
    if e.status != "retired":
        sc.widgets.append(t)
    if e.status != "retired" and sim.col_boost and not e.boost_fatto:
        dentro = sim.finestra_boost(e)
        lab = ("Al prossimo giro" if dentro else "In finestra") if e.boost_chiesto else \
              ("Ai box adesso" if dentro else "Prenota il boost")
        sc.widgets.append(M.Tasto((x, y_b, larga, alto), lab, lambda: sc.boost(d), TEMA,
                                  e.boost_chiesto, mia and not e.boost_chiesto,
                                  forte=CIANO if dentro and not e.boost_chiesto else None,
                                  tip="Ricarica rapida obbligatoria: solo fra il "
                                      f"{sim.boost_min * 100:.0f} e il "
                                      f"{sim.boost_max * 100:.0f} per cento"))
    corte = {"libero": "Libero", "attacca": "Attacca", "gestisci": "Gestisci",
             "difendi": "Difendi", "casa": "A casa"}
    x0 = r.x + 66
    M.fila(sc, (x0, y_d, r.right - 14 - x0, alto), TEMA,
           [(corte.get(o, o), e.ordine == o, (lambda o=o: sc.set_ordine(d, o)),
             MU.ORDINI[o]["nota"]) for o in MU.ELENCO], mia)
    M.fila(sc, (x0, y_p, r.right - 14 - x0, alto), TEMA,
           [("Risparmia", e.passo_manuale == 0.92, lambda: sc.set_push(d, 0.92),
             "Meno energia al giro: la si spende dopo"),
            ("Dal piano", e.passo_manuale is None, lambda: sc.set_push(d, None),
             "Il muretto spende quello che c'e' e non un chilowattora di piu'"),
            ("Spingi", e.passo_manuale == 1.10, lambda: sc.set_push(d, 1.10),
             "Si va forte adesso, e l'energia va ripresa piu' avanti")], mia)
    if e.domanda and e.status == "running":
        M.risposte(sc, g["radio"], TEMA, e)


# ---------------------------------------------------------------- disegno
def disegna_gara(sc, surf) -> None:
    w, h = surf.get_size()
    _sfondo(surf)
    p = posti_gara(sc, w, h)
    _testa_gara(sc, surf, w)
    surf.set_clip(p["mappa"])
    sc._disegna_mappa(surf, p["mappa"])
    surf.set_clip(None)
    pygame.draw.rect(surf, TEMA.filo, p["mappa"], 1)
    _cronaca(sc, surf, p["riga"])
    _torre(sc, surf, p["torre"])
    if "piano" in p:
        sc.vetrina.mostra(surf, "piano", p["piano"], lambda s, r: _piano(sc, s, r), 0.4)
        sc.vetrina.mostra(surf, "vicini", p["vicini"], lambda s, r: _vicini(sc, s, r), 0.25)
    for e, r in p["auto"]:
        _vettura(sc, surf, r, e)


def _cronaca(sc, surf, r) -> None:
    if not sc.sim.events:
        return
    ev = sc.sim.events[0]
    chiave = (ev.get("t"), ev.get("text"))
    if chiave != getattr(sc, "_ultimo_fatto", None):
        sc._ultimo_fatto, sc._fatto_da = chiave, fx.ora()
    q = fx.esce(min(1.0, (fx.ora() - getattr(sc, "_fatto_da", 0.0)) / 0.35))
    tipo, col = GG.TIPI.get(ev["kind"], ("CRONACA", (170, 180, 196)))
    prima = surf.get_clip()
    surf.set_clip(pygame.Rect(r))
    M.fatto(surf, r.move(-int((1.0 - q) * 40), 0), tipo, col, ev["text"], f"GIRO {ev['lap']}")
    surf.set_clip(prima)


def _fascia(surf, sc, w: int, larga: int) -> int:
    """La testata, col blocco acceso a sinistra. Restituisce dove si scrive dopo."""
    pygame.draw.rect(surf, TEMA.pan, (0, 0, w, 42))
    pygame.draw.rect(surf, CIANO, (0, 42, w, 2))
    pygame.draw.polygon(surf, CIANO, [(0, 0), (larga + 16, 0), (larga, 42), (0, 42)])
    if not fx.LEGGERO:
        fx.splendi(surf, (larga // 2, 42), larga // 2 + 40, CIANO, 0.16)
    x = larga + 32
    b = bandiere.disegna(surf, sc.track.flag, (x, 14), 13)
    r = T.text(surf, sc.track.gp.upper(), (x + (b + 10 if b else 0), 10), 17, BIANCO, bold=True,
               maxw=int(w * 0.22))
    return r.right + 18


def _testa_gara(sc, surf, w: int) -> None:
    sim = sc.sim
    # in Formula E non si contano i giri, si conta il tempo: sta dove in Formula
    # 1 c'e' il numero del giro, ed e' il blocco acceso
    x = _fascia(surf, sc, w, 152)
    if sim.ultimo_giro:
        T.text(surf, "ULTIMO GIRO", (14, 9), 20, NOTTE, bold=True)
    else:
        r = T.text(surf, _orologio(sim.tempo_restante()), (16, 3), 28, NOTTE, bold=True)
        T.text(surf, "+1 giro", (r.right + 8, 14), 12, NOTTE, bold=True)
    ordine = sim.order()
    restano = sim.giri_restanti(ordine[0]) if ordine else 0
    r = T.text(surf, f"GIRO {sim.leader_lap + 1} DI CIRCA {sim.leader_lap + restano}", (x, 14), 12,
               TEMA.dim, bold=True)
    destra = w - 14
    if sim.best_lap > 0:
        q = T.text(surf, f"{sim.best_lap_by}  {T.fmt_time(sim.best_lap)}", (destra, 12), 13, VIOLA,
                   bold=True, align="right")
        destra = q.x - 16
    meteo = getattr(sim.weather, "label", "")
    q = T.text(surf, meteo.upper(), (destra, 13), 12, TEMA.dim, bold=True, align="right")
    stato = sim.stato_pista()
    cx = (r.right + q.x) // 2
    if stato[0]:
        segnali.cartello(surf, stato, cx, 4, centro=True)
    elif q.x - r.right > 150:
        T.text(surf, "PISTA LIBERA", (cx + 6, 13), 12, LIME, bold=True, align="center")
        pygame.draw.circle(surf, LIME, (cx - 46, 21), 4)


def _colore_energia(q: float, media: float) -> tuple:
    """Verde chi ne ha piu' della media, rosso chi ne ha meno: e' il confronto
    con gli altri che dice chi puo' attaccare, non il numero da solo."""
    return LIME if q > media + 0.012 else (T.BAD if q < media - 0.02 else CIANO)


def _torre(sc, surf, r) -> None:
    sim = sc.sim
    ordine = sim.order()
    M.lastra(surf, r, TEMA)
    modo = getattr(sc, "modo_torre", sc.MODI_TORRE[0])
    d = r.w - 306
    c_t, x_e, c_e = r.x + 134 + d // 3, r.x + 146 + d // 3, r.x + 228 + d * 2 // 3
    c_a, c_b = r.right - 44, r.right - 12
    testa = pygame.Rect(r.x + 8, r.y + 4, c_t - r.x - 4, 18)
    sopra = testa.collidepoint(pygame.mouse.get_pos())
    _striscia(surf, testa, TEMA.filo if sopra else TEMA.pan2, 5)
    T.text(surf, modo, (c_t, r.y + 6), 10, BIANCO if sopra else TEMA.dim, bold=True, align="right")
    T.text(surf, "ENERGIA", (x_e, r.y + 6), 10, TEMA.dim2, bold=True)
    T.text(surf, "ATTACK", (c_a, r.y + 6), 10, TEMA.dim2, bold=True, align="right")
    if sim.col_boost:
        T.text(surf, "BST", (c_b, r.y + 6), 10, TEMA.dim2, bold=True, align="right")
    vive = [e.carica() for e in ordine if e.status in ("running", "pitting")]
    media = sum(vive) / max(1, len(vive))
    y0 = r.y + 25
    rh = min(32.0, (r.h - 31) / max(1, len(ordine)))
    corpo = 14 if rh >= 22 else 13
    sc._torre_testa = testa
    sc._righe_torre = (r, y0, rh, [e.driver_id for e in ordine])
    n = sim.attack_usi_max
    for i, e in enumerate(ordine):
        y = y0 + i * rh
        q = pygame.Rect(r.x + 4, round(y), r.w - 8, round(y + rh) - round(y) - 1)
        fuori = e.status == "retired"
        if e.is_player:
            M.lastra(surf, q, TEMA, colore=T.mix(TEMA.pan, e.colour, 0.28), tinta=e.colour,
                     bordo=T.mix(TEMA.pan, e.colour, 0.55), ombra=False, forza=0.6)
        elif i % 2:
            pygame.draw.rect(surf, (19, 24, 54), q)
        if e.driver_id == sc.segui_id:
            pygame.draw.rect(surf, BIANCO, (r.x + 1, q.y, 2, q.h))
        ty = q.y + (q.h - corpo) / 2 - 2
        col = TEMA.dim2 if fuori else BIANCO
        T.text(surf, str(i + 1), (r.x + 27, ty), corpo, col, bold=True, align="right")
        pygame.draw.rect(surf, e.colour, (r.x + 33, q.y + 3, 4, q.h - 6))
        T.text(surf, e.code, (r.x + 42, ty), corpo, col, bold=True)
        if fuori:
            T.text(surf, "RITIRATO", (x_e, ty), 11, T.BAD, bold=True)
            continue
        if e.bandiera:
            alta = max(8, min(12, q.h - 8))
            segnali.disegna(surf, e.bandiera, (r.x + 72, q.y + (q.h - alta) / 2), alta, mossa=False)
        elif sim.best_lap > 0 and e.code == sim.best_lap_by:
            pygame.draw.rect(surf, VIOLA, (r.x + 74, q.centery - 5, 8, 10))
        if e.status == "pitting":
            T.text(surf, "BOX", (c_t, ty), corpo, CIANO, bold=True, align="right")
        elif modo == "ULTIMO GIRO":
            T.text(surf, T.fmt_time(e.giro_scorso) if e.giro_scorso else "-", (c_t, ty), corpo - 1,
                   BIANCO, align="right")
        elif i == 0:
            T.text(surf, "PRIMO", (c_t, ty), corpo - 1, TEMA.dim, align="right")
        else:
            rif = ordine[0] if modo == "DISTACCO" else ordine[i - 1]
            passo = max(20.0, sim.track_len / max(30.0, e.last_lap or e.base_lap))
            T.text(surf, GG.distacco_fra(sim, rif, e, passo), (c_t, ty), corpo - 1, BIANCO,
                   align="right")
        carica = e.carica()
        ce = _colore_energia(carica, media)
        larga = c_e - 35 - x_e
        pygame.draw.rect(surf, TEMA.pan2, (x_e, q.centery - 3, larga, 7))
        pygame.draw.rect(surf, ce, (x_e, q.centery - 3, max(1, larga * carica), 7))
        T.text(surf, f"{carica * 100:.0f}%", (c_e, ty), corpo - 1, ce, bold=True, align="right")
        # quante attivazioni restano in mano: piene quelle da prendere
        for k in range(n):
            xx = c_a - (n - k) * 11
            pygame.draw.rect(surf, TEMA.pan2 if k < e.attack_usi else ATTACK,
                             (xx, q.centery - 5, 8, 10))
        if e.attack_attivo > 0:
            if not fx.LEGGERO:
                fx.splendi(surf, (c_a - n * 6, q.centery), 26, ATTACK, 0.35)
            pygame.draw.rect(surf, ATTACK, (c_a - n * 11 - 3, q.centery - 8, n * 11 + 3, 16), 2)
        if sim.col_boost:
            if e.boost_fatto:
                pygame.draw.lines(surf, T.OK, False, [(c_b - 14, q.centery), (c_b - 10, q.centery + 4),
                                                      (c_b - 2, q.centery - 5)], 2)
            else:
                dentro = sim.finestra_boost(e)
                pygame.draw.circle(surf, T.WARN if dentro else TEMA.filo, (c_b - 8, q.centery), 4,
                                   0 if dentro else 1)


# --------------------------------------------------------- il piano dell'energia
def _piano(sc, surf, r) -> None:
    """L'energia delle nostre e del primo, contro la riga che arriva giusta."""
    sim = sc.sim
    corpo = M.pannello(surf, r, TEMA, "IL PIANO DELL'ENERGIA",
                       "sopra la riga tratteggiata si puo' spendere", ombra=False)
    ordine = sim.order()
    if not ordine:
        return
    giri = max(2, sim.leader_lap + sim.giri_restanti(ordine[0]))
    g = pygame.Rect(r.x + 46, corpo.y + 6, r.w - 110, corpo.h - 28)

    def x_di(k):
        return g.x + min(1.0, k / giri) * g.w

    def y_di(q):
        return g.bottom - max(0.0, min(1.0, q)) * g.h
    if sim.col_boost:
        f = pygame.Rect(g.x, round(y_di(sim.boost_max)), g.w,
                        round(y_di(sim.boost_min) - y_di(sim.boost_max)))
        pygame.draw.rect(surf, (24, 36, 78), f)
        T.text(surf, "FINESTRA BOOST", (g.x + 6, f.bottom - 16), 10, TEMA.dim2, bold=True)
    for q in (0, 0.25, 0.5, 0.75, 1.0):
        pygame.draw.line(surf, RIGA, (g.x, y_di(q)), (g.right, y_di(q)))
        T.text(surf, f"{q * 100:.0f}%", (g.x - 6, y_di(q) - 8), 10, TEMA.dim2, align="right")
    for k in range(0, giri + 1, 5):
        T.text(surf, str(k), (x_di(k), g.bottom + 5), 10, TEMA.dim2, align="center")
    M.tratteggio(surf, BIANCO, (g.x, y_di(1.0)), (g.right, y_di(0.0)), 8)
    noi = nostre(sc)
    altri = [ordine[0]] if not ordine[0].is_player else []
    fine = []
    for e in altri + noi:
        storia = sc.storia_energia.get(e.driver_id) or [(0, 1.0)]
        punti = [(x_di(k), y_di(q)) for k, q in storia]
        if e.status != "retired":
            # sulla griglia si parte da dietro la linea: li' il giro e' zero
            quota = e.lap_fraction(sim.track_len) if e.dist > 0 else 0.0
            punti.append((x_di(e.lap + quota), y_di(e.carica())))
        col = TEMA.dim if not e.is_player else (CIANO if e is noi[0] else LIME)
        M.curva(surf, col, punti, 3 if e.is_player else 2)
        pygame.draw.circle(surf, col, punti[-1], 4)
        fine.append([punti[-1][1], e.code if e.is_player else f"{e.code} 1o", col])
    for y, testo, col in M.separa(fine, 16, g.y + 6, g.bottom):
        T.text(surf, testo, (g.right + 10, y - 9), 12, col, bold=True)


def _vicini(sc, surf, r) -> None:
    """Chi puo' attaccare chi: le macchine attorno alle nostre, e quanta energia
    hanno piu' o meno di noi."""
    sim = sc.sim
    M.pannello(surf, r, TEMA, "CHI PUO' ATTACCARE CHI", "punti di energia contro la nostra",
               ombra=False)
    corrono = [e for e in sim.order() if e.status == "running"]
    noi = [e for e in corrono if e.is_player]
    if not noi:
        return
    larga = (r.w - 24) / len(noi)
    for k, e in enumerate(noi):
        i = corrono.index(e)
        cw = (larga - 10) / 5
        for j in range(-2, 3):
            if not 0 <= i + j < len(corrono):
                continue
            z = corrono[i + j]
            q = pygame.Rect(round(r.x + 12 + k * larga + (j + 2) * cw + 1), r.y + 30,
                            round(cw - 3), r.h - 38)
            d = (z.carica() - e.carica()) * 100
            _striscia(surf, q, e.colour if z is e else TEMA.pan2, 5)
            chiaro = z is e and T._luminanza(e.colour) > 0.42
            T.text(surf, z.code, (q.centerx, q.y + 2), 11, NOTTE if chiaro else TEMA.dim if j
                   else BIANCO, bold=True, align="center")
            T.text(surf, f"{z.carica() * 100:.0f}%" if z is e else f"{d:+.0f}",
                   (q.centerx, q.centery - 1), 15, (NOTTE if chiaro else BIANCO) if z is e else
                   (T.BAD if d > 0.5 else LIME if d < -0.5 else TEMA.dim), bold=True,
                   align="center")


# ----------------------------------------------------------- la nostra macchina
_ANELLI: dict = {}


def _anello(surf, centro, raggio: int, quota: float, colore, tacca: float | None) -> None:
    """L'energia che c'e', e una tacca bianca dove dovrebbe essere per arrivare."""
    n = 54
    pieni = round(max(0.0, min(1.0, quota)) * n)
    segno = None if tacca is None else round(max(0.0, min(1.0, tacca)) * 108)
    scala = surf.S if hd.attiva(surf) else 1.0
    chiave = (raggio, pieni, colore, segno, scala)
    img = _ANELLI.get(chiave)
    lato = raggio * 2 + 12
    if img is None:
        if len(_ANELLI) > 200:
            _ANELLI.clear()

        def disegna(s):
            c = lato / 2

            def punto(a, rr):
                return c + math.cos(a) * rr, c + math.sin(a) * rr
            for k in range(n):
                a = math.radians(135 + 270 * k / n)
                b = math.radians(135 + 270 * (k + 0.72) / n)
                col = T.mix(colore, BIANCO, 0.25 * k / n) if k < pieni else TEMA.pan2
                pygame.draw.polygon(s, col, [punto(a, raggio), punto(b, raggio),
                                             punto(b, raggio - 11), punto(a, raggio - 11)])
            if segno is not None:
                a = math.radians(135 + 270 * segno / 108)
                pygame.draw.line(s, BIANCO, punto(a, raggio - 15), punto(a, raggio + 5), 3)
        img = _ANELLI[chiave] = hd.nitida(surf, (lato, lato), disegna)
    if not fx.LEGGERO:
        fx.splendi(surf, centro, raggio + 14, colore, 0.10)
    surf.blit(img, (centro[0] - lato // 2, centro[1] - lato // 2))


def margine(sim, e) -> float:
    """Di quanti giri si e' avanti, senza contare l'Attack Mode acceso.

    Con l'Attack la macchina beve un quinto di piu', ma dura qualche minuto: a
    portarlo fino in fondo alla gara il numero andava in rosso ogni volta che lo
    si prendeva, e tornava verde da solo quando finiva.
    """
    vero, e.attack_attivo = e.attack_attivo, 0.0
    try:
        return sim.margine_energia(e)
    finally:
        e.attack_attivo = vero


def _vettura(sc, surf, r, e) -> None:
    sim = sc.sim
    colore = tuple(e.colour[:3])
    M.lastra(surf, r, TEMA, tinta=colore, forza=0.26, bordo=T.mix(TEMA.filo, colore, 0.35))
    g = _griglia(r)
    ferma = e.status == "retired"
    _striscia(surf, (r.x + 14, r.y + 10, 54, 32), TEMA.filo if ferma else colore, 7)
    ordine = sim.order()
    posto = next((i for i, x in enumerate(ordine, 1) if x is e), e.position)
    T.text(surf, "RIT" if ferma else f"P{posto}", (r.x + 41, r.y + 13), 19,
           NOTTE if not ferma and T._luminanza(colore) > 0.42 else BIANCO, bold=True,
           align="center")
    corrono = [x for x in ordine if x.status == "running"]
    fine = r.right - 14
    T.text(surf, GG.cognome(e.name), (r.x + 78, r.y + 6), 17, BIANCO, bold=True,
           maxw=fine - 128 - r.x - 78)
    if e.damage > 6 and not ferma:
        M.etichetta(surf, r.x + 78, r.y + 28, f"DANNI {e.damage:.0f}%", T.BAD)
    elif e.scambio_a and not ferma:
        M.etichetta(surf, r.x + 78, r.y + 28, "NON CEDE" if e.scambio_rifiuto else "CEDE",
                    T.BAD if e.scambio_rifiuto else CIANO)
    elif e.giro_scorso:
        T.text(surf, T.fmt_time(e.giro_scorso), (r.x + 78, r.y + 28), 12,
               VIOLA if abs(e.giro_scorso - sim.best_lap) < 0.002 else TEMA.dim, bold=True)
    if e in corrono:
        i = corrono.index(e)
        for k, su in enumerate((True, False)):
            j = i - 1 if su else i + 1
            x = corrono[j] if 0 <= j < len(corrono) else None
            bx = fine - 122 + k * 64
            punta = [(bx, r.y + 18), (bx + 8, r.y + 18), (bx + 4, r.y + 11)] if su else \
                    [(bx, r.y + 12), (bx + 8, r.y + 12), (bx + 4, r.y + 19)]
            pygame.draw.polygon(surf, TEMA.dim2, punta)
            T.text(surf, x.code if x else "nessuno", (bx + 12, r.y + 7), 11, TEMA.dim, bold=True,
                   maxw=50)
            if x:
                s = sim._gap_s(x, e) if su else sim._gap_s(e, x)
                T.text(surf, f"{s:.1f}" if s < 100 else f"{s:.0f}", (bx, r.y + 20), 17,
                       (LIME if su else T.WARN) if s < 1.0 else BIANCO, bold=True)
    elif e.status == "pitting":
        M.etichetta(surf, fine, r.y + 14, "AL PIT BOOST", CIANO, destra=True)
    if ferma:
        T.text(surf, "RITIRATO", (r.centerx, g["anello"].centery - 16), 20, T.BAD, bold=True,
               align="center")
        T.text(surf, getattr(e, "dnf_reason", "") or "", (r.centerx, g["anello"].centery + 10), 13,
               TEMA.dim, align="center", maxw=r.w - 40)
    else:
        _energia(surf, sim, g["anello"], e)
        _attack_e_boost(surf, sim, r, g, e)
    for y, lab in ((g["righe"][2], "DUELLO"), (g["righe"][3], "PASSO")):
        T.text(surf, lab, (r.x + 14, y + g["alto"] // 2 - 8), 10, TEMA.dim2, bold=True)
    M.radio(surf, g["radio"], TEMA, e, sim)


def _energia(surf, sim, z, e) -> None:
    """L'anello a sinistra, e a destra i due numeri che dicono se basta."""
    carica = e.carica()
    m = margine(sim, e)
    col = LIME if m > 0.5 else (CIANO if m > -0.3 else T.BAD)
    restano = sim.giri_restanti(e)
    da_fare = sim.boost_kwh if sim.col_boost and not e.boost_fatto else 0.0
    vero, e.attack_attivo = e.attack_attivo, 0.0
    try:
        serve = (sim.consumo_riferimento(e) * restano - da_fare) / max(0.1, e.energia_max)
    finally:
        e.attack_attivo = vero
    raggio = max(38, min(74, (z.h - 6) // 2))
    c = (z.x + raggio + 6, z.y + raggio + 2)
    _anello(surf, c, raggio, carica, col, serve)
    grande = 30 if raggio < 56 else 38
    T.text(surf, f"{carica * 100:.0f}", (c[0], c[1] - grande * 0.72), grande, BIANCO, bold=True,
           align="center")
    T.text(surf, "ENERGIA %", (c[0], c[1] + grande * 0.44), 9, TEMA.dim, bold=True, align="center")
    x = c[0] + raggio + 18
    fine = z.right - x
    alto = min(50, z.h // 2)
    T.text(surf, "ARRIVO IN FONDO", (x, z.y), 10, TEMA.dim2, bold=True)
    r = T.text(surf, f"{m:+.1f}", (x, z.y + 11), 22, col, bold=True)
    T.text(surf, "giri d'avanzo" if m > 0 else "giri che mancano", (r.right + 6, z.y + 19), 11,
           TEMA.dim, maxw=fine - r.w - 6)
    y = z.y + alto
    giusto = max(0.01, e.energia + da_fare) / max(1, restano)
    beve = sim.consumo_di(e)
    T.text(surf, "CONSUMO AL GIRO", (x, y), 10, TEMA.dim2, bold=True)
    r = T.text(surf, f"{beve:.2f}", (x, y + 11), 18, T.WARN if beve > giusto * 1.04 else BIANCO,
               bold=True)
    T.text(surf, f"kWh, sul giusto {giusto:.2f}", (r.right + 6, y + 16), 11, TEMA.dim,
           maxw=fine - r.w - 6)
    if z.h >= 132:
        y += alto
        T.text(surf, "GOMME", (x, y), 10, TEMA.dim2, bold=True)
        T.bar(surf, (x, y + 17, min(130, fine - 50), 8), e.gomma, 1.0,
              M.livello(e.gomma, 0.45, 0.2), bg=TEMA.pan2)
        T.text(surf, f"{e.gomma * 100:.0f}%", (x + min(130, fine - 50) + 10, y + 12), 13, BIANCO,
               bold=True)


def _attack_e_boost(surf, sim, r, g, e) -> None:
    y_a, y_b = g["righe"][0], g["righe"][1]
    alto = g["alto"]
    x0 = r.x + 90
    fine = r.right - 14 - (112 if r.w < 400 else 140) - 12
    T.text(surf, "ATTACK MODE", (r.x + 14, y_a + alto // 2 - 8), 10, ATTACK, bold=True)
    n = sim.attack_usi_max
    larga = (fine - x0 - 4 * (n - 1)) / n
    for k in range(n):
        q = pygame.Rect(round(x0 + k * (larga + 4)), y_a + 2, round(larga), alto - 4)
        viva = e.attack_attivo > 0 and k == e.attack_usi - 1
        usata = k < e.attack_usi
        _striscia(surf, q, TEMA.pan2 if usata else ATTACK, 4)
        if viva:
            quota = min(1.0, e.attack_attivo / max(1.0, sim.attack_durata))
            _striscia(surf, (q.x, q.y, max(9, round(q.w * quota)), q.h), ATTACK, 4)
        T.text(surf, f"{sim.attack_durata / 60:.0f}'", (q.centerx, q.centery - 8), 11,
               TEMA.dim2 if usata and not viva else BIANCO, bold=True, align="center")
    T.text(surf, "PIT BOOST", (r.x + 14, y_b + alto // 2 - 8), 10, CIANO, bold=True)
    cy = y_b + alto // 2
    if not sim.col_boost:
        T.text(surf, "non previsto in questa gara", (x0, cy - 8), 12, TEMA.dim2)
        return
    if e.boost_fatto:
        T.text(surf, f"fatto, +{sim.boost_kwh:.1f} kWh", (x0, cy - 8), 12, LIME, bold=True)
        return
    # la batteria scende da sinistra a destra, e la finestra e' il pezzo acceso
    q = pygame.Rect(x0, cy - 2, fine - x0, 6)

    def x_di(z):
        return q.x + (1.0 - max(0.0, min(1.0, z))) * q.w
    pygame.draw.rect(surf, TEMA.pan2, q)
    carica = e.carica()
    dentro = sim.finestra_boost(e)
    persa = carica < sim.boost_min
    pygame.draw.rect(surf, T.BAD if persa else (LIME if dentro else CIANO),
                     (x_di(sim.boost_max), q.y - 2, x_di(sim.boost_min) - x_di(sim.boost_max), 10))
    p = x_di(carica)
    pygame.draw.polygon(surf, BIANCO, [(p, q.y - 1), (p - 5, q.y - 8), (p + 5, q.y - 8)])


# ================================================================ la qualifica
def costruisci_quali(sc, w: int, h: int) -> None:
    y = h - PIEDE + 6
    if sc.quali_finita():
        sc.widgets.append(M.Tasto((10, y, 240, 32), "In griglia", sc.al_via, TEMA, forte=CIANO))
        return
    x = M.velocita(sc, 10, y, 32, TEMA, VELOCITA[:3])
    M.in_riga(sc, x, y, 32, TEMA,
              [("Vai al prossimo duello", sc.prossimo_duello, False, True, ""),
               ("Salta la qualifica", sc.salta_quali, False, True, "")], destra=w - 10)


def disegna_quali(sc, surf) -> None:
    w, h = surf.get_size()
    _sfondo(surf)
    q = sc.sim.qualifica
    passi = sc._passi_quali()
    fatti = min(sc.q_passo, len(passi))
    duello = passi[fatti] if 0 < fatti < len(passi) else None
    _testa_quali(sc, surf, w, fatti, duello)
    fondo = h - PIEDE - 2
    wg = 250 if w < 1400 else 330
    hg = (fondo - 52 - 8) // 2
    for k, tabella in enumerate(q["gruppi"]):
        _gruppo(sc, surf, pygame.Rect(10, 52 + k * (hg + 8), wg, hg), chr(65 + k), tabella, fatti)
    x = 18 + wg
    larga = w - 10 - x
    alto = fondo - 52
    hd_ = round(alto * 0.36)
    hm = round(alto * 0.24)
    ht = alto - hd_ - hm - 16
    r = pygame.Rect(x, 52, larga, hd_)
    if duello is not None:
        _duello(sc, surf, r, duello, sc.q_prog)
    else:
        _attesa(sc, surf, r, fatti >= len(passi))
    y = r.bottom + 8
    wm = round(larga * 0.33)
    m = pygame.Rect(x, y, wm, hm)
    M.lastra(surf, m, TEMA)
    _pista(sc, surf, m, duello)
    _le_nostre(sc, surf, pygame.Rect(x + wm + 8, y, larga - wm - 8, hm), fatti, duello)
    _tabellone(sc, surf, pygame.Rect(x, y + hm + 8, larga, ht), fatti)


def _testa_quali(sc, surf, w: int, fatti: int, duello) -> None:
    x0 = _fascia(surf, sc, w, 160)
    T.text(surf, "QUALIFICA", (16, 7), 22, NOTTE, bold=True)
    qui = -1 if fatti < 1 else (FASI.index(duello["fase"]) if duello else 3)
    x = w - 14
    for lab, k in (("FINALE", 2), ("SEMIFINALI", 1), ("QUARTI", 0), ("GRUPPI", -1)):
        larga = T.width(lab, 12, bold=True) + 26
        if x - larga < x0:
            break
        col = CIANO if k == qui else (T.mix(TEMA.pan2, LIME, 0.3) if k < qui else TEMA.pan2)
        _striscia(surf, (x - larga, 10, larga, 22), col, 6)
        T.text(surf, lab, (x - larga // 2, 12), 12,
               NOTTE if k == qui else (BIANCO if k < qui else TEMA.dim2), bold=True, align="center")
        x -= larga + 2


def _gruppo(sc, surf, r, nome: str, tabella: list, fatti: int) -> None:
    """La classifica del gruppo. Mentre si gira i tempi arrivano uno alla volta."""
    M.pannello(surf, r, TEMA, f"GRUPPO {nome}", "passano in quattro")
    righe = list(tabella)
    in_pista = []
    if fatti < 1:
        # l'ordine d'arrivo dei tempi e' a caso ma sempre lo stesso: se cambiasse
        # a ogni fotogramma la classifica ballerebbe
        giro = list(range(len(tabella)))
        random.Random(f"{nome}{len(tabella)}{sc.track.id}").shuffle(giro)
        quanti = int(sc.q_prog * (len(tabella) + 1))
        visti = set(giro[:quanti])
        righe = [v for i, v in enumerate(tabella) if i in visti]
        in_pista = [tabella[i] for i in giro[quanti:]]
    rh = min(30.0, (r.h - 40) / max(1, len(tabella)))
    y = r.y + 28.0
    primo = righe[0][1] if righe else 0.0
    for i, (e, tempo) in enumerate(righe + in_pista):
        if i == 4:
            pygame.draw.rect(surf, CIANO, (r.x + 8, round(y) + 1, r.w - 16, 2))
            y += 5
        ha = i < len(righe)
        q = pygame.Rect(r.x + 6, round(y), r.w - 12, round(y + rh) - round(y) - 1)
        if e.is_player:
            M.lastra(surf, q, TEMA, colore=T.mix(TEMA.pan, e.colour, 0.28), tinta=e.colour,
                     bordo=T.mix(TEMA.pan, e.colour, 0.55), ombra=False, forza=0.6)
        passa = ha and i < 4
        col = BIANCO if passa or e.is_player else TEMA.dim
        ty = q.y + (q.h - 13) / 2 - 2
        T.text(surf, str(i + 1) if ha else "-", (r.x + 28, ty), 13, CIANO if passa else TEMA.dim2,
               bold=True, align="right")
        pygame.draw.rect(surf, e.colour, (r.x + 34, q.y + 3, 4, q.h - 6))
        T.text(surf, e.code, (r.x + 44, ty), 13, col, bold=True)
        T.text(surf, e.squadra, (r.x + 82, ty + 1), 11, TEMA.dim2, maxw=r.w - 82 - 70)
        testo = "in pista" if not ha else (f"{tempo:.3f}" if i == 0 else f"+{tempo - primo:.3f}")
        T.text(surf, testo, (r.right - 14, ty), 13 if ha else 11, col if ha else TEMA.dim2,
               align="right")
        y += rh


def settori(sc, d: dict, lato: str) -> list:
    """I tre parziali di un duello.

    La simulazione decide il tempo del giro; qui lo si divide sui settori del
    circuito, con uno scarto piccolo e sempre uguale per lo stesso duello: la
    somma resta il tempo vero, e il racconto ha qualcosa da raccontare.
    """
    a, b = sc.track.sector_time
    rng = random.Random(f"{d['fase']}{d[lato].driver_id}{d['t' + lato]:.3f}")
    q1 = a + rng.uniform(-0.0013, 0.0013)
    q2 = (b - a) + rng.uniform(-0.0013, 0.0013)
    t = d["t" + lato]
    return [t * q1, t * q2, t * (1.0 - q1 - q2)]


def _duello(sc, surf, r, d: dict, prog: float) -> None:
    """Il duello in corso: i due, il distacco, e i settori che si accendono."""
    M.lastra(surf, r, TEMA, bordo=T.mix(TEMA.filo, CIANO, 0.6))
    nome = NOMI_FASI[d["fase"]]
    lw = T.width(nome, 14, bold=True) + 36
    _striscia(surf, (r.centerx - lw // 2, r.y, lw, 24), CIANO, 8)
    T.text(surf, nome, (r.centerx, r.y + 3), 14, NOTTE, bold=True, align="center")
    a, b = d["a"], d["b"]
    st = (settori(sc, d, "a"), settori(sc, d, "b"))
    fine = prog >= 1.0
    q = min(0.9999, prog) * 3
    fatti = 3 if fine else int(q)
    cum = sum(st[0][:fatti]) - sum(st[1][:fatti])
    y0 = r.y + 32
    alto_n = max(60, round((r.h - 40) * 0.44))
    centro = 78
    for k, e in enumerate((a, b)):
        sx = k == 0
        avanti = (cum < 0) == sx and fatti > 0
        c = pygame.Rect(r.x + 16 if sx else r.centerx + centro, y0, r.w // 2 - 16 - centro, alto_n)
        punti = ([(c.x, c.y), (c.right - 18, c.y), (c.right, c.bottom), (c.x, c.bottom)] if sx else
                 [(c.x + 18, c.y), (c.right, c.y), (c.right, c.bottom), (c.x, c.bottom)])
        pygame.draw.polygon(surf, T.mix(TEMA.pan, e.colour, 0.60 if avanti else 0.24), punti)
        if avanti:
            pygame.draw.polygon(surf, T.mix(e.colour, BIANCO, 0.5), punti, 1)
        al, xx = ("left", c.x + 16) if sx else ("right", c.right - 16)
        cy = c.centery
        T.text(surf, GG.cognome(e.name), (xx, cy - 29), 26, BIANCO, bold=True, align=al,
               maxw=c.w - 50)
        T.text(surf, e.squadra + ("  -  LA NOSTRA" if e.is_player else ""), (xx, cy + 6), 13,
               (226, 232, 248), bold=e.is_player, align=al, maxw=c.w - 40)
    cy = y0 + alto_n // 2
    if not fatti:
        T.text(surf, "VS", (r.centerx, cy - 24), 34, BIANCO, bold=True, align="center")
    else:
        T.text(surf, f"{abs(cum):.3f}", (r.centerx, cy - 28), 28, BIANCO, bold=True,
               align="center")
        davanti = a if cum < 0 else b
        T.text(surf, f"{'passa' if fine else 'davanti'} {davanti.code}", (r.centerx, cy + 6), 13,
               LIME, bold=True, align="center")
    # i tre settori, uno sotto l'altro: chi e' davanti accende la sua meta'
    y = y0 + alto_n + 10
    passo = (r.bottom - 8 - y) / 3
    alto = min(26, int(passo) - 5)
    mezza = r.w // 2 - 150
    for i in range(3):
        yy = round(y + i * passo)
        s = st[0][i] - st[1][i]
        T.text(surf, f"S{i + 1}", (r.centerx, yy + alto // 2 - 9), 14,
               BIANCO if i < fatti else TEMA.dim2, bold=True, align="center")
        for k in range(2):
            sx = k == 0
            c = pygame.Rect(r.centerx - 34 - mezza if sx else r.centerx + 34, yy, mezza, alto)
            pygame.draw.rect(surf, TEMA.pan2, c)
            meglio = (s < 0) == sx
            quota = 1.0 if i < fatti else (q - fatti if i == fatti else 0.0)
            if quota > 0:
                largo = c.w * quota
                if i < fatti:
                    col = LIME if meglio else T.mix(TEMA.pan2, BIANCO, 0.18)
                else:
                    col = CIANO
                pygame.draw.rect(surf, col, (c.right - largo if sx else c.x, c.y, largo, c.h))
            if i < fatti:
                T.text(surf, f"{st[k][i]:.3f}", (c.x + 10 if sx else c.right - 10, c.centery - 9),
                       13, NOTTE if meglio else BIANCO, bold=True, align="left" if sx else "right")
                if meglio:
                    T.text(surf, f"-{abs(s):.3f}", (c.x - 8 if sx else c.right + 8, c.centery - 9),
                           13, LIME, bold=True, align="right" if sx else "left")


def _attesa(sc, surf, r, finita: bool) -> None:
    """Prima dei duelli si gira a gruppi, e dopo c'e' una pole da mostrare."""
    q = sc.sim.qualifica
    if not finita:
        M.lastra(surf, r, TEMA, bordo=T.mix(TEMA.filo, CIANO, 0.6))
        T.text(surf, "I DUE GRUPPI SONO IN PISTA", (r.centerx, r.centery - 34), 26, BIANCO,
               bold=True, align="center")
        T.text(surf, "I primi quattro di ognuno passano ai duelli: uno contro uno, chi perde "
                     "e' fuori.", (r.centerx, r.centery + 6), 14, TEMA.dim, align="center",
               maxw=r.w - 60)
        T.bar(surf, (r.centerx - 160, r.centery + 38, 320, 8), min(1.0, sc.q_prog), 1.0, CIANO,
              bg=TEMA.pan2)
        return
    p = q["griglia"][0]
    M.lastra(surf, r, TEMA, tinta=p.colour, forza=0.5, bordo=ATTACK)
    T.text(surf, "POLE POSITION", (r.x + 34, r.y + 26), 16, ATTACK, bold=True)
    T.text(surf, p.name.upper(), (r.x + 34, r.y + 48), 38, BIANCO, bold=True, maxw=r.w - 300)
    ultimo = next((d for d in reversed(q["duelli"]) if d["vince"] == p.driver_id), None)
    tempo = (ultimo["ta"] if ultimo["a"] is p else ultimo["tb"]) if ultimo else 0.0
    T.text(surf, f"{p.squadra}   {T.fmt_time(tempo) if tempo else ''}", (r.x + 34, r.y + 100), 16,
           TEMA.dim, maxw=r.w - 300)
    x = r.right - 230
    T.text(surf, "PRIME FILE", (x, r.y + 26), 11, TEMA.dim2, bold=True)
    passo = min(26, (r.h - 56) // 6)
    for i, e in enumerate(q["griglia"][:6]):
        yy = r.y + 46 + i * passo
        T.text(surf, str(i + 1), (x + 16, yy), 14, CIANO, bold=True, align="right")
        pygame.draw.rect(surf, e.colour, (x + 24, yy + 2, 4, 14))
        T.text(surf, GG.cognome(e.name), (x + 36, yy), 14, BIANCO if e.is_player else TEMA.dim,
               bold=True, maxw=170)


def _pista(sc, surf, r, d) -> None:
    pts = trackdraw.fit_points(sc.track, r.inflate(-24, -20))
    trackdraw.draw_track(surf, sc.track, r.inflate(-24, -20), width=9, pts=pts, kerb=False)
    if d is None:
        return
    a, b = d["ta"], d["tb"]
    veloce = min(a, b)
    for e, t in ((d["b"], b), (d["a"], a)):
        quota = min(0.999, sc.q_prog * veloce / t)
        x, y = trackdraw.car_pos(pts, sc.track.pos_at(quota))
        if not fx.LEGGERO:
            fx.splendi(surf, (x, y), 18, e.colour, 0.5)
        pygame.draw.circle(surf, NOTTE, (x, y), 8)
        pygame.draw.circle(surf, e.colour, (x, y), 6)


def _le_nostre(sc, surf, r, fatti: int, duello) -> None:
    q = sc.sim.qualifica
    corpo = M.pannello(surf, r, TEMA, "LE NOSTRE")
    noi = nostre(sc)
    if not noi:
        T.text(surf, "Nessuna nostra macchina in questo campionato", (r.centerx, r.centery), 13,
               TEMA.dim, align="center")
        return
    larga = (r.w - 28) / len(noi)
    visti = q["duelli"][:max(0, fatti - 1)]
    for k, e in enumerate(noi):
        x = round(r.x + 16 + k * larga)
        gruppo, tab = next((g, t) for g, t in enumerate(q["gruppi"]) if any(v[0] is e for v in t))
        posto = [v[0] for v in tab].index(e) + 1
        T.text(surf, GG.cognome(e.name), (x, corpo.y + 2), 19, BIANCO, bold=True, maxw=larga - 20)
        y = corpo.y + 30
        miei = [d for d in visti if e in (d["a"], d["b"])]
        if fatti < 1:
            stato, col = "sta girando nel suo gruppo", CIANO
            riga = f"gruppo {'AB'[gruppo]}"
        else:
            riga = f"{posto}o nel gruppo {'AB'[gruppo]}, {tab[posto - 1][1]:.3f}"
            if not any(e in (d["a"], d["b"]) for d in q["duelli"]):
                manca = tab[posto - 1][1] - tab[3][1]
                stato, col = f"fuori: mancano {manca:.3f} al quarto posto", T.BAD
            elif duello is not None and e in (duello["a"], duello["b"]):
                stato, col = "IN PISTA ADESSO", CIANO
            elif miei and miei[-1]["vince"] != e.driver_id:
                stato, col = FUORI[miei[-1]["fase"]], T.BAD
            elif miei and miei[-1]["fase"] == "finale":
                stato, col = "IN POLE", ATTACK
            elif miei:
                stato, col = "passa il turno", LIME
            else:
                stato, col = "aspetta il suo duello", T.WARN
        T.text(surf, riga, (x, y), 12, TEMA.dim, maxw=larga - 16)
        T.text(surf, stato, (x, y + 20), 13, col, bold=True, maxw=larga - 16)
        T.text(surf, "treno nuovo in " + ("qualifica" if e.treno == "qualifica" else "gara"),
               (x, y + 42), 12, TEMA.dim, maxw=larga - 16)


def _tabellone(sc, surf, r, fatti: int) -> None:
    """La strada per la pole. Chi deve ancora qualificarsi non si nomina: se un
    duello non si e' corso, chi lo vince non si sa."""
    duelli = sc.sim.qualifica["duelli"]
    corsi = max(0, fatti - 1)                   # il primo passo sono i gruppi
    corpo = M.pannello(surf, r, TEMA, "LA STRADA PER LA POLE", "si scopre un duello alla volta")
    cw = (r.w - 36 - 130) / 3
    alto = corpo.h - 10
    centri: dict = {}
    noto = fatti >= 1
    for f, fase in enumerate(FASI):
        lista = [d for d in duelli if d["fase"] == fase]
        for i, d in enumerate(lista):
            n = duelli.index(d)
            cy = corpo.y + (i + 0.5) * alto / len(lista)
            q = pygame.Rect(round(r.x + 16 + f * cw), round(cy) - 18, round(cw) - 30, 36)
            visto, ora = n < corsi, n == corsi and noto
            pygame.draw.rect(surf, TEMA.pan2, q)
            if ora:
                pygame.draw.rect(surf, CIANO, q.inflate(4, 4), 2)
                if not fx.LEGGERO:
                    fx.splendi(surf, q.center, q.w // 2, CIANO, 0.12)
            for k, (e, t) in enumerate(((d["a"], d["ta"]), (d["b"], d["tb"]))):
                yy = q.y + k * 18
                if f == 0:
                    sicuro = noto
                else:
                    prima = next(j for j, z in enumerate(duelli)
                                 if z["fase"] == FASI[f - 1] and z["vince"] == e.driver_id)
                    sicuro = prima < corsi
                if not sicuro:
                    T.text(surf, "da decidere", (q.x + 12, yy), 12, TEMA.dim2)
                    continue
                vince = visto and d["vince"] == e.driver_id
                if vince:
                    pygame.draw.rect(surf, T.mix(TEMA.pan2, LIME, 0.25), (q.x, yy, q.w, 18))
                pygame.draw.rect(surf, e.colour, (q.x, yy + 2, 4, 14))
                acceso = not visto or vince
                T.text(surf, e.code, (q.x + 12, yy), 13, BIANCO if acceso else TEMA.dim2,
                       bold=True)
                T.text(surf, e.squadra, (q.x + 52, yy + 1), 11,
                       CIANO if e.is_player else (TEMA.dim if acceso else TEMA.dim2),
                       bold=e.is_player, maxw=q.w - 52 - (62 if visto else 8))
                if visto:
                    T.text(surf, f"{t:.3f}", (q.right - 8, yy), 12, LIME if vince else TEMA.dim2,
                           bold=vince, align="right")
            centri[(f, i)] = (q, visto)
        if f:
            for i in range(len(lista)):
                for k in (0, 1):
                    voce = centri.get((f - 1, i * 2 + k))
                    if voce:
                        a = (voce[0].right, voce[0].centery)
                        b = (centri[(f, i)][0].x, centri[(f, i)][0].centery)
                        m = (a[0] + b[0]) // 2
                        pygame.draw.lines(surf, LIME if voce[1] else TEMA.filo, False,
                                          [a, (m, a[1]), (m, b[1]), b], 2)
    if (2, 0) not in centri:
        return
    q, visto = centri[(2, 0)]
    p = pygame.Rect(r.right - 128, q.centery - 34, 114, 68)
    pygame.draw.line(surf, LIME if visto else TEMA.filo, (q.right, q.centery), (p.x, q.centery), 2)
    M.lastra(surf, p, TEMA, colore=TEMA.pan2, bordo=ATTACK, ombra=False)
    T.text(surf, "POLE", (p.centerx, p.y + 9), 20, ATTACK, bold=True, align="center")
    punti = ((FE.corrente().get("punti") or {}).get("pole") or 3)
    T.text(surf, f"+{punti:.0f} punti", (p.centerx, p.y + 38), 13, BIANCO, bold=True,
           align="center")
