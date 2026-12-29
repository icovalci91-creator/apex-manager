"""Il muretto dell'endurance: la gara intera in una riga, e la prossima sosta.

Qui non si insegue nessuno: si decide ogni tre quarti d'ora chi sale, cosa si
monta e quando ci si ferma, e in mezzo si aspetta. Per questo in alto c'e' tutta
la gara dalla partenza alla fine, con quello che e' successo e quello che verra',
e a destra una cosa sola, la prossima sosta, con quanto costa e dove si esce.

Le tinte sono quelle di un box di notte: grafite, e l'ambra delle luci.
"""
from __future__ import annotations

import math

import pygame

from ..core import wec as WEC
from ..sim import endurance as EN
from . import bandiere, fx, segnali, trackdraw
from . import muretto_base as M
from . import theme as T
from .muretto_base import BIANCO

AMBRA = (255, 176, 60)
SABBIA = (238, 228, 210)
FONDO = (17, 16, 20)
TEMA = M.Tema(fondo=FONDO, pan=(29, 28, 34), pan2=(44, 43, 52), filo=(62, 60, 72),
              accento=AMBRA, dim=(172, 166, 160), dim2=(134, 129, 128), raggio=12)
# i tre piloti: lo stesso colore nel nastro, nella scheda e nella prossima sosta
TURNI = ((255, 150, 70), (94, 178, 235), (152, 208, 110))
NEUTRE = {"sc": T.WARN, "fcy": (250, 220, 60), "rossa": T.BAD, "zona": (214, 170, 80)}
ACQUA = (70, 140, 235)
TINTE = {"warn": T.WARN, "dnf": T.BAD, "sc": T.WARN, "flag": T.OK, "pit": (120, 190, 235),
         "gialla": T.GOLD, "verde": T.OK, "rossa": T.BAD, "arancio": segnali.ARANCIO,
         "bianconera": BIANCO, "pen": T.WARN}
PARTENZA = 16                    # le quattro del pomeriggio, come a Le Mans
PIEDE = 46
# il colore del cielo ora per ora: la notte si legge senza doverla scrivere
_CIELO = ((0, (18, 20, 52)), (5, (24, 26, 66)), (6.5, (214, 120, 84)), (8, (120, 176, 222)),
          (13, (142, 200, 240)), (19, (140, 186, 224)), (20.8, (232, 132, 70)),
          (22, (44, 38, 92)), (24, (18, 20, 52)))


def ore(s: float) -> str:
    s = int(max(0.0, s))
    return f"{s // 3600}:{s % 3600 // 60:02d}"


def cielo(h: float) -> tuple:
    h %= 24.0
    for (a, ca), (b, cb) in zip(_CIELO, _CIELO[1:]):
        if a <= h <= b:
            return T.mix(ca, cb, (h - a) / (b - a))
    return _CIELO[0][1]


def lunga(sim) -> bool:
    """Le ventiquattro ore: sono le sole che attraversano la notte."""
    return sim.durata > 12 * 3600


def _barra(surf, rect, q: float, colore, fondo=None) -> None:
    x, y, w, h = rect
    pygame.draw.rect(surf, fondo or TEMA.pan2, (x, y, w, h), border_radius=4)
    larga = max(0.0, min(1.0, q)) * w
    if larga >= 1:
        pygame.draw.rect(surf, colore, (x, y, larga, h), border_radius=4)


# ================================================================ i posti
def posti(sc, w: int, h: int) -> dict:
    grande = w >= 1400
    fondo = h - PIEDE
    nastro = pygame.Rect(10, 50, w - 20, 98)
    y = nastro.bottom + 8
    alto = fondo - y
    ws = 298 if not grande else 390
    wc = 480 if not grande else 600
    x = 10 + wc + 8
    wm = w - 10 - ws - 8 - x
    eq = 164 if h < 760 else 190
    diario = 116 if h < 760 else 220
    p = {"nastro": nastro, "classifica": pygame.Rect(10, y, wc, alto),
         "sosta": pygame.Rect(w - 10 - ws, y, ws, alto),
         "equipaggio": pygame.Rect(x, y, wm, eq)}
    p["mappa"] = pygame.Rect(x, y + eq + 8, wm, alto - eq - diario - 16)
    p["diario"] = pygame.Rect(x, fondo - diario, wm, diario)
    return p


def _quote(r) -> dict:
    """Le altezze dentro alla scheda della sosta: le stesse per chi disegna e per
    chi ci mette i tasti."""
    alto = 28 if r.h < 520 else 36
    passo = alto + (26 if r.h < 520 else 38)
    q = {"alto": alto, "messaggio": r.y + (130 if r.h < 520 else 146)}
    y = q["messaggio"] + (24 if r.h < 520 else 40)
    for nome in ("ritmo", "sale", "gomme"):
        q[nome] = y
        y += passo
    q["ripara"] = y
    q["box"] = r.bottom - 12 - (38 if r.h < 520 else 48)
    q["conto"] = q["box"] - 50
    return q


def costruisci_gara(sc, w: int, h: int) -> None:
    from .scenes.endurance import SPEED_LABELS
    y = h - PIEDE + 7
    v, sim = sc.noi, sc.sim
    for i, lab in enumerate(SPEED_LABELS):
        largo = 40 if i == 0 else 72
        x = 10 if i == 0 else 54 + (i - 1) * 76
        sc.widgets.append(M.Tasto((x, y, largo, 32), lab, (lambda k=i: sc.velocita(k)), TEMA,
                                  i == sc.speed_idx and not sc.salto and not sc.alla_sosta))
    gira = v.stato == "gira"
    M.in_riga(sc, 366, y, 32, TEMA, [
        ("Vai alla prossima sosta", sc.vai_alla_sosta, sc.alla_sosta, gira,
         "Il tempo corre fino a poco prima della sosta, poi si ferma e aspetta te. Si ferma "
         "anche se esce la safety car o cambia il tempo"),
        ("Fino alla fine", sc.fino_in_fondo, sc.salto, True,
         "Il capo del muretto porta la gara fino alla bandiera a scacchi"),
        ("Ci pensa il capo del muretto", lambda: sc.delega(not v.delegata), v.delegata, gira,
         "Ritmo, gomme, piloti e soste li decide lui, finche' non te li riprendi")],
        destra=w - 10)
    if not gira:
        return
    r = posti(sc, w, h)["sosta"]
    q, tua, alto = _quote(r), not v.delegata, _quote(r)["alto"]
    riga = lambda nome: pygame.Rect(r.x + 14, q[nome] + 17, r.w - 28, alto)
    aiuti = {-1: "Meno energia e meno gomme: la sosta si allontana, il giro si allunga",
             0: "Il passo del piano",
             1: "Si va piu' forte, si consuma di piu' e si rischia di piu'"}
    M.fila(sc, riga("ritmo"), TEMA,
           [(EN.RITMO_NOMI[k], v.ritmo == k, (lambda k=k: sc.ritmo(k)), aiuti[k])
            for k in (-1, 0, 1)], tua, 5)
    altri = [k for k in range(len(v.equipaggio)) if k != v.volante]
    M.fila(sc, riga("sale"), TEMA,
           [("Resta lui", v.sale < 0, (lambda: sc.sale(-1)), "Non si cambia pilota")]
           + [(v.equipaggio[k].nome, v.sale == k, (lambda k=k: sc.sale(k)),
               f"{v.equipaggio[k].nome}, finora {ore(v.equipaggio[k].guidate_h * 3600)} al volante")
              for k in altri], tua, 5)
    M.fila(sc, riga("gomme"), TEMA,
           [("Tieni", not v.gomme_nuove, (lambda: sc.gomma("")),
             "Restano quelle montate: si riparte prima, e calde")]
           + [(s, v.gomme_nuove and (v.prossima == m or len(voci) == 1),
               (lambda m=m: sc.gomma(m)), a) for voci in (sc.gomme_possibili(),)
              for m, s, a in voci], tua, 5)
    larga = min(200, r.w - 130)
    M.fila(sc, (r.right - 14 - larga, q["ripara"], larga, max(26, alto - 4)), TEMA,
           [("Ripara", v.ripara, (lambda: sc.ripara(True)), "Si rimette a posto la carrozzeria"),
            ("Lascia", not v.ripara, (lambda: sc.ripara(False)),
             "Si riparte coi danni. Se sono grossi la direzione gara li fa riparare lo stesso")],
           tua, 5)
    if sim.box_aperti or v.box_ora:
        scritta = "ANNULLA LA SOSTA" if v.box_ora else "BOX A FINE GIRO"
    else:
        scritta = "BOX CHIUSI"
    sc.widgets.append(M.Tasto((r.x + 14, q["box"], r.w - 28, r.bottom - 12 - q["box"]), scritta,
                              sc.box, TEMA, acceso=tua and scritta != "BOX CHIUSI"
                              and v.in_box <= 0,
                              forte=T.BAD if v.box_ora else AMBRA))


# ================================================================ il disegno
def sfondo(surf, sim=None) -> None:
    """Il fondo, con in alto il colore del cielo a quest'ora."""
    surf.fill(FONDO)
    w = surf.get_width()
    c = (120, 150, 176)
    if sim is not None and lunga(sim):
        c = cielo(PARTENZA + sim.tempo / 3600)
    if sim is not None and sim.pioggia > 0:
        c = T.mix(c, (70, 80, 96), 0.6)
    for y in range(0, 150, 2):
        pygame.draw.rect(surf, T.mix(c, FONDO, 0.62 + 0.38 * y / 150), (0, y, w, 2))


def testata(surf, sc, w: int) -> None:
    larga = bandiere.disegna(surf, sc.tappa.get("bandiera", ""), (16, 17), 15) or 0
    x = 16 + (larga + 10 if larga else 0)
    r = T.text(surf, sc.tappa.get("nome", "Endurance"), (x, 8), 24, BIANCO, bold=True)
    x = r.right + 14
    sim = sc.sim
    if sim is None:
        T.text(surf, f"{sc.tappa.get('circuito', '')}, {WEC.scheda(sc.cl).get('nome', '')}",
               (x, 16), 14, SABBIA)
        return
    giri = int(max(0, sim.ordine()[0].giri))
    dove = f"{giri} gir{'o' if giri == 1 else 'i'}"
    if lunga(sim) and not sim.finita:
        dove += f", sono le {ore((PARTENZA * 3600 + sim.tempo) % 86400)}"
        dove += ", notte" if sim.notte else ""
    fine = T.text(surf, dove, (x, 16), 14, SABBIA).right
    if sim.finita:
        return
    r = T.text(surf, "alla fine", (w - 14, 20), 13, SABBIA, align="right")
    r = T.text(surf, ore(sim.resta), (r.x - 8, 3), 32, BIANCO, bold=True, align="right")
    piove = sim.pioggia > 0
    r = T.text(surf, f"asfalto {sim.asfalto:.0f} gradi" + (", piove" if piove else ""),
               (r.x - 18, 16), 13, T.mix(ACQUA, BIANCO, 0.45) if piove else SABBIA,
               align="right")
    segnali.cartello(surf, sim.stato_pista(), (fine + r.x) // 2, 7, centro=True)


def disegna_gara(surf, sc, w: int, h: int) -> None:
    sfondo(surf, sc.sim)
    testata(surf, sc, w)
    p = posti(sc, w, h)
    # il nastro sono cinquecento pezzetti di cielo: cambia piano, e si tiene da parte
    sc.vetrina.mostra(surf, "nastro", p["nastro"], lambda s, r: nastro(s, sc, r), 0.2)
    classifica(surf, sc, p["classifica"])
    _equipaggio(surf, sc, p["equipaggio"])
    _mappa(surf, sc, p["mappa"])
    _diario(surf, sc, p["diario"])
    _sosta(surf, sc, p["sosta"])


def nastro(surf, sc, r) -> None:
    """La gara intera in una riga: il cielo, le neutralizzazioni, chi ha guidato,
    e tratteggiato quello che verra' se si va avanti cosi'."""
    sim, v, st = sc.sim, sc.noi, sc.storia
    M.lastra(surf, r, TEMA, ombra=False)
    x0, larga = r.x + 118, r.w - 134
    notte = lunga(sim)

    def x_di(t: float) -> float:
        return x0 + min(1.0, t / sim.durata) * larga
    y, alto = r.y + 12, 20
    T.text(surf, "CIELO" if notte else "PISTA", (r.x + 16, y + 2), 12, TEMA.dim2, bold=True)
    if notte:
        for i in range(int(larga / 3) + 1):
            pygame.draw.rect(surf, cielo(PARTENZA + i * 3 / larga * sim.durata / 3600),
                             (x0 + i * 3, y, min(3.4, larga - i * 3 + 0.1), alto))
    else:
        pygame.draw.rect(surf, TEMA.pan2, (x0, y, larga, alto), border_radius=4)
    for a, b, tipo in st["neutre"]:
        pygame.draw.rect(surf, NEUTRE[tipo], (x_di(a), y, max(4, x_di(b) - x_di(a)), alto))
    for a, b in st["pioggia"]:
        pygame.draw.rect(surf, ACQUA, (x_di(a), y + alto - 6, max(4, x_di(b) - x_di(a)), 6))
    y += alto + 8
    hs = 30
    T.text(surf, "AL VOLANTE", (r.x + 16, y + 6), 12, TEMA.dim2, bold=True)
    for a, b, chi, _soste in st["stint"]:
        q = pygame.Rect(round(x_di(a)), y, max(3, round(x_di(b) - x_di(a)) - 2), hs)
        pygame.draw.rect(surf, TURNI[chi % 3], q, border_radius=5)
        nome = v.equipaggio[chi].nome
        if T.width(nome, 12, bold=True) > q.w - 8:
            nome = nome.split()[-1][:3].upper()
        if q.w > 30:
            T.text(surf, nome, (q.centerx, q.y + 6), 12, (20, 18, 22), bold=True, align="center")
    if v.stato == "gira":
        for a, b, chi in _previsti(sim, v):
            q = pygame.Rect(round(x_di(a)) + 1, y, max(3, round(x_di(b) - x_di(a)) - 2), hs)
            pygame.draw.rect(surf, T.mix(TEMA.pan, TURNI[chi % 3], 0.20), q, border_radius=5)
            pygame.draw.rect(surf, T.mix(TEMA.pan, TURNI[chi % 3], 0.55), q, 1, border_radius=5)
    y += hs + 5
    ogni = 3 if notte else 1
    fine = int(round(sim.durata / 3600))
    for k in range(0, fine + 1, ogni):
        T.text(surf, f"{(PARTENZA + k) % 24}:00" if notte else f"{k} h", (x_di(k * 3600), y), 11,
               TEMA.dim2, align="left" if k == 0 else ("right" if k == fine else "center"))
    x, cima = x_di(sim.tempo), r.y + 12
    pygame.draw.rect(surf, BIANCO, (x - 1, cima - 4, 3, alto + hs + 18))
    pygame.draw.polygon(surf, BIANCO, [(x - 6, cima - 7), (x + 7, cima - 7), (x, cima)])


def _previsti(sim, v):
    """I turni che verranno: un pieno a testa, due se si puo', a chi ha guidato meno."""
    t, chi, primo = sim.tempo, v.volante, True
    guidate = [p.guidate_h for p in v.equipaggio]
    di_fila = v.turno_h
    resta = sim.autonomia_s(v)
    while t < sim.durata - 60:
        b = min(sim.durata, t + max(300.0, resta))
        yield t, b, chi
        guidate[chi] += (b - t) / 3600
        di_fila += (b - t) / 3600
        if primo and v.sale >= 0:
            chi, di_fila = v.sale, 0.0
        elif di_fila > 1.6:
            chi = min((k for k in range(len(guidate)) if k != chi), key=lambda k: guidate[k])
            di_fila = 0.0
        t, primo, resta = b, False, EN.SERBATOIO_H * 3600


def classifica(surf, sc, r) -> None:
    sim = sc.sim
    v = sc.noi
    ordine = sim.ordine()
    primo, i = ordine[0], ordine.index(v)
    vicini = []
    if v.stato == "gira" and not sim.finita:
        if i:
            vicini.append(f"davanti {sim.distacco(ordine[i - 1], v):.0f} s")
        if i + 1 < len(ordine) and ordine[i + 1].stato == "gira":
            vicini.append(f"dietro {sim.distacco(v, ordine[i + 1]):.0f} s")
    nome = WEC.scheda(sc.cl).get("nome", "")
    M.pannello(surf, r, TEMA, f"CLASSIFICA {nome.upper()}", ", ".join(vicini))
    x_dist = r.x + round(r.w * 0.60)
    for x, lab, come in ((r.x + 60, "EQUIPAGGIO", "left"), (x_dist, "DISTACCO", "right"),
                         *(((r.right - 62, "PARTITA", "right"),) if sim.finita else
                           ((x_dist + 18, "ENERGIA", "left"),
                            (r.right - 62, "GOMMA", "right"))),
                         (r.right - 14, "SOSTE", "right")):
        T.text(surf, lab, (x, r.y + 30), 11, TEMA.dim2, bold=True, align=come)
    rh = min(56.0, (r.h - 56) / max(1, len(ordine)))
    y = r.y + 50.0
    for k, e in enumerate(ordine, 1):
        q = pygame.Rect(r.x + 6, round(y), r.w - 12, round(rh) - 3)
        y += rh
        if e.nostra:
            M.lastra(surf, q, M._tema_tasto(TEMA, 16), colore=T.mix(TEMA.pan, AMBRA, 0.20),
                     bordo=AMBRA, ombra=False)
        fuori, cy, due = e.stato == "ritirata", q.centery, rh >= 34
        T.text(surf, str(k), (r.x + 36, cy - 13), 17, TEMA.dim2 if fuori else SABBIA, bold=True,
               align="right")
        pygame.draw.rect(surf, sc._colore(e), (r.x + 45, cy - 13, 4, 26), border_radius=2)
        bandiera = e.bandiera if not fuori and not sim.finita else ""
        largo = x_dist - 88 - (r.x + 60) - (22 if bandiera else 0)
        T.text(surf, e.nome, (r.x + 60, cy - (19 if due else 10)), 15,
               TEMA.dim2 if fuori else BIANCO, bold=True, maxw=largo)
        if due:
            # con le gomme da pioggia il nome del pilota e' azzurro
            T.text(surf, e.pilota.nome, (r.x + 60, cy), 12,
                   T.mix(ACQUA, BIANCO, 0.35) if e.mescola == "pioggia" else TEMA.dim, maxw=largo)
        if bandiera:
            segnali.disegna(surf, bandiera, (x_dist - 106, cy - 7), 13, mossa=False)
        if fuori:
            T.text(surf, f"ritirata: {e.motivo}", (r.right - 14, cy - 9), 13, T.BAD,
                   align="right", maxw=r.right - 20 - x_dist + 70)
            continue
        giri = int(primo.giri - e.giri)
        if e.in_box > 0 and not sim.finita:
            testo = "AI BOX"
        elif e is primo:
            testo = f"{int(max(0, e.giri))} giri"
        elif giri:
            testo = f"+{giri} gir{'o' if giri == 1 else 'i'}"
        else:
            testo = f"+{sim.distacco(primo, e):.1f}"
        T.text(surf, testo, (x_dist, cy - 11), 15, AMBRA if testo == "AI BOX" else SABBIA,
               bold=True, align="right")
        T.text(surf, str(e.soste), (r.right - 22, cy - 10), 14, TEMA.dim, align="right")
        if sim.finita:                  # a gara finita conta da dove si era partiti
            T.text(surf, f"{e.griglia}a", (r.right - 62, cy - 10), 14,
                   T.OK if k < e.griglia else (T.BAD if k > e.griglia else TEMA.dim), bold=True,
                   align="right")
            continue
        larga = min(110, r.right - 112 - x_dist - 18)
        _barra(surf, (x_dist + 18, cy - (8 if due else 4), larga, 8), e.energia,
               M.livello(e.energia, 0.4, 0.15))
        if due:
            T.text(surf, f"box fra {sim.autonomia_s(e) / 60:.0f}'", (x_dist + 18, cy + 1), 11,
                   TEMA.dim)
        T.text(surf, f"{e.gomma * 100:.0f}%", (r.right - 62, cy - 10), 14,
               M.livello(e.gomma), bold=True, align="right")


def _equipaggio(surf, sc, r) -> None:
    v = sc.noi
    M.pannello(surf, r, TEMA, "I NOSTRI TRE", f"massimo {EN.GUIDA_MAX_H:.0f} ore di fila")
    largo = (r.w - 24 - 16) / 3
    tanto = max(0.5, max(p.guidate_h for p in v.equipaggio))
    for k, p in enumerate(v.equipaggio[:3]):
        q = pygame.Rect(round(r.x + 12 + k * (largo + 8)), r.y + 34, int(largo), r.h - 46)
        su, col = k == v.volante and v.stato == "gira", TURNI[k]
        M.lastra(surf, q, M._tema_tasto(TEMA, 20),
                 colore=T.mix(TEMA.pan2, col, 0.16) if su else TEMA.pan2,
                 bordo=col if su else TEMA.pan2, ombra=False)
        pygame.draw.circle(surf, col, (q.x + 15, q.y + 16), 5)
        corpo = 14 if T.width(p.nome, 14, bold=True) <= q.w - 30 else 12
        T.text(surf, p.nome, (q.x + 25, q.y + 6), corpo, BIANCO, bold=True, maxw=q.w - 29)
        dopo = v.sale == k
        T.text(surf, "AL VOLANTE" if su else ("SALE DOPO" if dopo else "riposa"),
               (q.x + 10, q.y + 27), 12, col if su or dopo else TEMA.dim, bold=True,
               maxw=q.w - 16)
        yb = q.bottom - 32
        T.text(surf, "turno" if su else "in tutto", (q.x + 10, yb - 19), 11, TEMA.dim)
        T.text(surf, ore((v.turno_h if su else p.guidate_h) * 3600), (q.right - 10, yb - 21), 14,
               SABBIA, bold=True, align="right")
        sotto = pygame.Rect(q.x + 10, yb, q.w - 20, 8)
        if su:
            fresco = EN.FRESCO_H * p.resistenza / 80.0
            stanco = v.turno_h >= fresco
            col = T.OK if not stanco else (T.WARN if v.turno_h < EN.GUIDA_MAX_H - 0.6 else T.BAD)
            _barra(surf, sotto, v.turno_h / EN.GUIDA_MAX_H, col, FONDO)
            pygame.draw.rect(surf, SABBIA, (sotto.x + sotto.w * min(1.0, fresco / EN.GUIDA_MAX_H),
                                            sotto.y - 2, 2, 12))
            T.text(surf, "stanco" if stanco else "fresco", (sotto.x, sotto.bottom + 3), 11, col)
        else:
            _barra(surf, sotto, p.guidate_h / tanto, T.mix(TEMA.pan2, col, 0.8), FONDO)
        if not su or q.w > 130:
            T.text(surf, f"valore {p.valore:.0f}", (q.right - 10, sotto.bottom + 3), 11,
                   TEMA.dim, align="right")


def _mappa(surf, sc, r) -> None:
    sim, noi = sc.sim, sc.noi
    M.lastra(surf, r, TEMA)
    vive = [v for v in sim.vetture if v.stato == "gira"]
    ordine = sim.ordine()
    i = ordine.index(noi)
    # le scritte solo a chi conta: noi, e chi abbiamo davanti e dietro in classifica
    vicini = [noi] + [ordine[k] for k in (i - 1, i + 1) if 0 <= k < len(ordine)]
    if sc.track is None:
        _giro_steso(surf, sc, r, vive)
        return
    # il disegno si tiene gia' larghi i suoi margini: qui lo spazio e' poco
    dentro = r.inflate(18, 16)
    prima = surf.get_clip()
    surf.set_clip(r.inflate(-4, -4))
    trackdraw.draw_track(surf, sc.track, dentro, width=9, kerb=False)
    punti = trackdraw.fit_points(sc.track, dentro)
    scritte = []
    for v in sorted(vive, key=lambda v: v.nostra):
        x, y = trackdraw.car_pos(punti, v.giri % 1.0)
        raggio = 7 if v.nostra else 5
        pygame.draw.circle(surf, FONDO, (x, y), raggio + 2)
        pygame.draw.circle(surf, sc._colore(v), (x, y), raggio)
        if v in vicini:
            scritte.append([y - 9, x + 12, "NOI" if v.nostra else v.nome.split()[0], v.nostra])
    # in gruppo i nomi si pesterebbero: si scostano in verticale
    for y, x, nome, nostra in M.separa(scritte, 15, r.y + 6, r.bottom - 22):
        T.text(surf, nome, (x, y), 12, AMBRA if nostra else SABBIA, bold=nostra)
    surf.set_clip(prima)


def _giro_steso(surf, sc, r, vive) -> None:
    """Dove il gioco non ha il tracciato il giro si stende in una riga: si vede chi
    si ha vicino in pista, e non si finge una curva che non c'e'."""
    T.text(surf, "IL GIRO, STESO IN UNA RIGA", (r.x + 14, r.y + 8), 12, BIANCO, bold=True)
    T.text(surf, "dalla linea alla linea", (r.right - 12, r.y + 9), 11, TEMA.dim2, align="right")
    x0, x1, y = r.x + 24, r.right - 24, r.centery + 12
    pygame.draw.line(surf, TEMA.pan2, (x0, y), (x1, y), 10)
    for k in range(5):
        x = x0 + (x1 - x0) * k / 4
        pygame.draw.line(surf, TEMA.dim2, (x, y - 9), (x, y + 9), 2 if k in (0, 4) else 1)
    presi = []
    for v in sorted(vive, key=lambda v: not v.nostra):
        x = x0 + (x1 - x0) * (v.giri % 1.0)
        # in fila dietro alla safety car sono tutte nello stesso punto: finiti i
        # posti sopra e sotto, il nome si sposta di lato e la riga va in obliquo
        for lato, su in ((d, s) for d in (0, -36, 36, -72, 72)
                         for s in (y - 36, y + 16, y - 53, y + 33, y - 70)):
            q = pygame.Rect(round(max(r.x + 4, min(r.right - 38, x - 17 + lato))), su, 34, 16)
            if q.collidelist(presi) < 0:
                break
        presi.append(q)
        pygame.draw.line(surf, sc._colore(v), (q.centerx, q.bottom if su < y else q.y), (x, y))
        pygame.draw.circle(surf, FONDO, (x, y), 8)
        pygame.draw.circle(surf, sc._colore(v), (x, y), 7 if v.nostra else 5)
        T.text(surf, "NOI" if v.nostra else v.nome.split()[0][:3].upper(), (q.centerx, q.y), 12,
               AMBRA if v.nostra else SABBIA, bold=v.nostra, align="center")


def _diario(surf, sc, r) -> None:
    M.pannello(surf, r, TEMA, "DIARIO DELLA GARA")
    quante = max(1, int((r.h - 36) // 19))
    for i, (t, testo, tipo) in enumerate(reversed(sc.sim.cronaca[-quante:])):
        y = r.y + 30 + i * 19
        T.text(surf, ore(t), (r.x + 46, y + 1), 12, TEMA.dim2, align="right")
        pygame.draw.circle(surf, TINTE.get(tipo, TEMA.dim2), (r.x + 58, y + 9), 3)
        T.text(surf, testo, (r.x + 68, y), 13, SABBIA if i < 2 else TEMA.dim, maxw=r.w - 80)


def _messaggio(sc) -> tuple:
    """La cosa che conta di piu' in questo momento, se ce n'e' una."""
    from .scenes.endurance import AVVISO_S
    sim, v = sc.sim, sc.noi
    if v.in_box > 0:
        return f"Ai box, ancora {v.in_box:.0f} s", AMBRA
    if v.bandiera == "arancio":
        return "Nera e arancione: si rientra a riparare", T.BAD
    if (sim.pioggia > 0) != (v.mescola == "pioggia"):
        return "Gomme sbagliate per questa pista", T.BAD
    if not sim.box_aperti:
        return "Corsia dei box chiusa", T.WARN
    if sim.neutra == "sc" and v.energia < 0.7:
        return "Safety car: fermarsi adesso costa meno", T.GOLD
    if sim.autonomia_s(v) < AVVISO_S < sim.resta and not v.delegata:
        return "Fra poco ci si ferma: gomme e pilota", T.GOLD
    if v.freddo > 0:
        return f"Gomme fredde, questo giro costa {v.freddo:.0f} s", T.WARN
    if v.delegata:
        return "Decide il capo del muretto", TEMA.dim
    return "", TEMA.dim


def chi_passa(sim, v) -> tuple:
    """(posizione, quanti ci passano) se ci si fermasse adesso.

    Si conta quanta strada fanno gli altri mentre siamo fermi, al passo che hanno
    in questo momento: dietro alla safety car e' molta meno, ed e' il motivo per
    cui ci si ferma allora.
    """
    ordine = sim.ordine()
    i, fermo = ordine.index(v), sim.costo_sosta(v)
    quanti = sum(1 for z in ordine[i + 1:] if z.stato == "gira" and z.in_box <= 0
                 and v.giri - z.giri < fermo / max(1.0, sim.giro_di(z)))
    return i + 1 + quanti, quanti


def _sosta(surf, sc, r) -> None:
    sim, v = sc.sim, sc.noi
    M.lastra(surf, r, TEMA, bordo=T.mix(TEMA.filo, AMBRA, 0.75))
    if v.stato != "gira":
        T.text(surf, "RITIRATA", (r.centerx, r.y + 60), 28, T.BAD, bold=True, align="center")
        T.text(surf, v.motivo, (r.centerx, r.y + 98), 15, SABBIA, align="center",
               maxw=r.w - 30)
        T.text(surf, f"{int(max(0, v.giri))} giri, {v.soste} soste", (r.centerx, r.y + 126), 13,
               TEMA.dim, align="center")
        return
    q = _quote(r)
    T.text(surf, "PROSSIMA SOSTA", (r.x + 16, r.y + 11), 15, AMBRA, bold=True)
    T.text(surf, f"P{v.posto}", (r.right - 16, r.y + 7), 20, BIANCO, bold=True, align="right")
    fuoco = min(1.0, max(0.0, v.energia))
    raggio = 42 if r.h < 520 else 48
    c = (r.x + 20 + raggio, r.y + 38 + raggio)
    col = M.livello(fuoco, 0.4, 0.15)
    if fuoco < 0.15:
        fx.splendi(surf, c, raggio + 16, T.BAD, 0.12 + 0.10 * math.sin(fx.ora() * 5))
    for k in range(60):
        a = math.radians(-90 + 6 * k)
        cc = col if k / 60 < fuoco else TEMA.pan2
        pygame.draw.line(surf, cc, (c[0] + math.cos(a) * (raggio - 9),
                                    c[1] + math.sin(a) * (raggio - 9)),
                         (c[0] + math.cos(a) * raggio, c[1] + math.sin(a) * raggio), 3)
    T.text(surf, f"{sim.autonomia_s(v) / 60:.0f}'", (c[0], c[1] - 19), 24, BIANCO, bold=True,
           align="center")
    T.text(surf, "energia", (c[0], c[1] + 9), 10, TEMA.dim, align="center")
    x = c[0] + raggio + 18
    for k, (lab, val) in enumerate(((f"Gomme: {EN.NOMI_GOMMA[v.mescola].lower()}", v.gomma),
                                    ("Carrozzeria", 1.0 - v.danno))):
        y = r.y + 38 + k * 31
        T.text(surf, f"{val * 100:.0f}%", (r.right - 16, y), 13, BIANCO, bold=True, align="right")
        T.text(surf, lab, (x, y), 13, SABBIA, maxw=r.right - 56 - x)
        _barra(surf, (x, y + 19, r.right - 16 - x, 7), val, M.livello(val))
    T.text(surf, f"Treni nuovi rimasti: {v.treni}", (x, r.y + 101), 12, TEMA.dim,
           maxw=r.right - 16 - x)
    testo, colore = _messaggio(sc)
    T.text(surf, testo, (r.x + 16, q["messaggio"]), 13, colore, bold=True, maxw=r.w - 32)
    for nome, lab in (("ritmo", "RITMO"), ("sale", "CHI SALE"), ("gomme", "GOMME")):
        T.text(surf, lab, (r.x + 16, q[nome]), 11, TEMA.dim2, bold=True)
    T.text(surf, "DANNI", (r.x + 16, q["ripara"] + 5), 11, TEMA.dim2, bold=True)
    conto = pygame.Rect(r.x + 14, q["conto"], r.w - 28, 42)
    pygame.draw.rect(surf, FONDO, conto, border_radius=9)
    dove, quanti = chi_passa(sim, v)
    fermo = f"Fermo {sim.costo_sosta(v):.0f} secondi"
    if v.penale > 0:
        fermo += f", {v.penale:.0f} di penalita'"
    T.text(surf, fermo, (conto.x + 12, conto.y + 4), 13, BIANCO, bold=True, maxw=conto.w - 20)
    passa = ("non passa nessuno" if not quanti
             else ("ne passa una" if quanti == 1 else f"ne passano {quanti}"))
    T.text(surf, f"adesso usciresti {dove}o, {passa}", (conto.x + 12, conto.y + 21), 12,
           T.WARN if quanti else T.OK, maxw=conto.w - 20)
