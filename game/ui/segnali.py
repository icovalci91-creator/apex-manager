"""Le bandiere della direzione gara, disegnate una volta per tutte le categorie.

Quelle dei paesi stanno in `bandiere`; queste sono quelle dei commissari, con i
colori e i disegni dell'Appendice H: il disco arancione su nero, le strisce
rosse su giallo, la diagonale bianca e nera. Safety car e neutralizzazioni non
sono bandiere ma cartelli, e cartelli restano: un riquadro con la sigla.

La stessa bandiera compare in tre posti, sempre uguale: grande in alto quando
vale per tutta la pista, piccola nel tabellone accanto a chi la sta ricevendo, e
come colore sul pezzo di pista dove e' esposta.
"""
from __future__ import annotations

import math

import pygame

from . import fx, hd
from . import theme as T

GIALLO, ROSSO, VERDE = (255, 214, 0), (222, 28, 36), (0, 168, 84)
AZZURRO, BIANCO, NERO = (60, 150, 255), (244, 246, 250), (18, 18, 22)
ARANCIO = (255, 120, 20)

# il fondo del cartello in alto, e il colore di quello che ci sta scritto
FONDI = {"gialla": ((92, 76, 8), (255, 236, 130)), "doppia": ((112, 88, 4), (255, 236, 130)),
         "olio": ((96, 60, 8), (255, 226, 140)), "bianca": ((58, 64, 76), BIANCO),
         "verde": ((8, 82, 46), (190, 255, 214)), "rossa": ((150, 20, 24), BIANCO),
         "scacchi": ((40, 44, 54), BIANCO), "sc": ((120, 96, 20), (255, 235, 120)),
         "virtuale": ((120, 96, 20), (255, 235, 120))}
# il colore del pezzo di pista sotto alla bandiera
SULLA_PISTA = {"gialla": GIALLO, "doppia": (255, 176, 0), "olio": ARANCIO}


def _campo(tipo: str, w: int, h: int) -> pygame.Surface:
    """Il telo, piatto: le pieghe ce le mette `disegna`."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    tinta = {"gialla": GIALLO, "doppia": GIALLO, "olio": GIALLO, "bianca": BIANCO, "verde": VERDE,
             "rossa": ROSSO, "blu": AZZURRO}.get(tipo, NERO)
    s.fill(tinta)
    if tipo == "olio":
        n = 7
        for k in range(1, n, 2):
            a, b = round(k * w / n), round((k + 1) * w / n)
            s.fill(ROSSO, (a, 0, b - a, h))
    elif tipo == "bianconera":
        pygame.draw.polygon(s, BIANCO, [(0, 0), (w, 0), (0, h)])
    elif tipo == "arancio":
        pygame.draw.circle(s, ARANCIO, (w // 2, h // 2), max(2, round(h * 0.34)))
    elif tipo == "scacchi":
        lato = max(2, h // 4)
        for x in range(0, w, lato):
            for y in range(0, h, lato):
                if (x // lato + y // lato) % 2 == 0:
                    s.fill(BIANCO, (x, y, lato, lato))
    return s


def disegna(surf, tipo: str, pos, h: int = 20, mossa: bool = True,
            sigla: str = "FCY") -> int:
    """La bandiera, alta `h`, con l'angolo in alto a sinistra in `pos`.
    Restituisce quanto e' larga. Quelle che ai commissari si chiede di agitare
    sventolano; nel tabellone, piccole, stanno ferme."""
    x, y = int(pos[0]), int(pos[1])
    if tipo in ("sc", "virtuale"):
        w = round(h * 1.5) if tipo == "sc" else round(h * 2.0)
        pygame.draw.rect(surf, BIANCO if tipo == "sc" else GIALLO, (x, y, w, h),
                         border_radius=3)
        T.text(surf, "SC" if tipo == "sc" else sigla, (x + w // 2, y + h // 2 - round(h * 0.42)),
               round(h * 0.62), NERO, bold=True, align="center")
        return w
    w = round(h * 1.4)
    # queste i commissari le mostrano ferme
    ferma = not mossa or tipo in ("olio", "bianconera", "arancio", "nera")
    surf.blit(_telo(surf, tipo, w, h, -1 if ferma else int(fx.ora() * 12.0) % PIEGHE), (x, y))
    return w


PIEGHE = 12
_TELI: dict = {}


def _telo(surf, tipo: str, w: int, h: int, piega: int):
    """Il telo gia' piegato, ai pixel veri dello schermo. Si disegna grande il
    triplo e si rimpicciolisce: a dodici punti di altezza la diagonale della
    bianconera, se no, e' una scala."""
    scala = surf.S if hd.attiva(surf) else 1.0
    chiave = (tipo, w, h, piega, scala)
    if chiave not in _TELI:
        vw, vh = max(2, round(w * scala)), max(2, round(h * scala))
        pw, ph = vw * 3, vh * 3
        campo = pygame.Surface((pw, ph), pygame.SRCALPHA)
        if piega < 0:
            campo.blit(_campo(tipo, pw, ph), (0, 0))
        else:
            # l'asta sta a sinistra: li' il telo e' fermo, in fondo si muove
            alto = round(ph * 0.12)
            telo = _campo(tipo, pw, ph - 2 * alto)
            for c in range(pw):
                giu = math.sin(math.tau * (piega / PIEGHE - 0.8 * c / pw)) * alto * c / pw
                campo.blit(telo, (c, alto + round(giu)), (c, 0, 1, telo.get_height()))
        if tipo in ("nera", "arancio", "bianconera"):
            # il nero sul nero del tabellone non si vede: un filo chiaro attorno
            pygame.draw.rect(campo, (150, 156, 170), campo.get_rect(), 3)
        img = pygame.transform.smoothscale(campo, (vw, vh))
        _TELI[chiave] = img if scala == 1.0 else hd.avvolgi(img, scala)
    return _TELI[chiave]


def cartello(surf, stato: tuple, destra: int, y: int, h: int = 34, centro: bool = False) -> int:
    """Lo stato della pista, bandiera e scritta. `destra` e' il bordo destro, o
    il centro. Restituisce la larghezza occupata, zero se non c'e' niente da dire."""
    tipo, scritta = stato
    if not tipo:
        return 0
    fondo, col = FONDI.get(tipo, FONDI["bianca"])
    alta = h - 14
    doppia = tipo == "doppia"
    larga_b = round(alta * {"sc": 1.5, "virtuale": 2.0}.get(tipo, 1.4))
    if doppia:
        larga_b = larga_b * 2 + 6
    w = larga_b + T.width(scritta, 15, bold=True) + 34
    x = destra - w // 2 if centro else destra - w
    T.panel(surf, (x, y, w, h), fondo, radius=6, rilievo=False)
    # in Formula 1 la virtuale e' una safety car, altrove e' una gialla per tutti
    passo = disegna(surf, tipo, (x + 10, y + 7), alta,
                    sigla="VSC" if scritta.startswith("VIRTUAL") else "FCY")
    if doppia:
        disegna(surf, tipo, (x + 16 + passo, y + 7), alta)
    T.text(surf, scritta, (x + 22 + larga_b, y + h // 2 - 9), 15, col, bold=True)
    return w


def sulla_pista(surf, sim, track, punto) -> None:
    """Il pezzo di pista sotto bandiera, sulla mappa. `punto` da' lo schermo da
    una quota di giro."""
    from ..sim import direzione as DG
    acceso = fx.ora() % 0.8 < 0.55
    for s in getattr(sim, "segnali", ()):
        col = SULLA_PISTA.get(s.tipo)
        if col is None or (s.tipo != "olio" and not acceso):
            continue
        n = 14
        linea = [punto(track.pos_at(s.dove - DG.PRIMA + (DG.PRIMA + DG.DOPO) * k / n))
                 for k in range(n + 1)]
        pygame.draw.lines(surf, col, False, linea, 5)
