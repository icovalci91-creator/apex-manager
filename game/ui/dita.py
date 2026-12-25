"""Le dita al posto del mouse, sull'iPad.

Il gioco e' scritto per un mouse: un pulsante scatta appena lo si preme, le
liste si scorrono con la rotellina, i pulsantini sono alti venti pixel. Un dito
non funziona cosi': quando si appoggia non si sa ancora se vuole premere o
scorrere, e non sa mirare. Qui ogni tocco si traduce, prima che le schermate lo
vedano, in quello che avrebbe fatto un mouse:

* un tocco breve e' un clic, dato quando il dito si alza. Se non cade su
  niente ma c'e' un pulsante a un passo, vale per quello;
* un dito che striscia fa girare la rotellina, un pixel per pixel, e lasciato
  andare di corsa scivola ancora un po';
* sui cursori un dito che va di lato trascina la barra, e tenuto fermo su + o -
  ripete, come il mouse.

Un mouse o un trackpad attaccati all'iPad restano un mouse: SDL dice quali
eventi vengono da un dito (`touch`), e solo quelli passano da qui.
"""
from __future__ import annotations

import math

import pygame

from . import hd
from .widgets import Button, Slider

SOGLIA = 10          # pixel logici: sotto, il dito e' fermo
VICINO = 12          # quanto lontano da un pulsante vale ancora
ATTESA = 0.35        # secondi fermo su un cursore prima che cominci a ripetere
FRENO = 4.0          # quanto in fretta si ferma lo scorrimento lasciato andare


def _evento(tipo, pos, **altro):
    return pygame.event.Event(tipo, {"pos": (int(pos[0]), int(pos[1])), "touch": True, **altro})


def _giu(pos):
    return _evento(pygame.MOUSEBUTTONDOWN, pos, button=1)


def _su(pos):
    return _evento(pygame.MOUSEBUTTONUP, pos, button=1)


def _striscia(pixel: float):
    # y resta intero come quello di una rotellina vera; chi scorre legge i pixel
    return pygame.event.Event(pygame.MOUSEWHEEL, {"x": 0, "y": 0, "pixel": pixel, "touch": True})


def _raccogli(widgets, vista, fuori: list) -> None:
    for w in widgets:
        if not (getattr(w, "visible", True) and getattr(w, "enabled", True)):
            continue
        dentro = getattr(w, "widgets", None)
        if dentro is None:
            fuori.append((w, vista))
        else:
            _raccogli(dentro, w.rect if vista is None else w.rect.clip(vista), fuori)


def premibili(scena) -> list:
    """I widget della schermata, ognuno con la finestra in cui si vede: quello
    che e' scorso via non si tocca."""
    fuori: list = []
    pagina = getattr(scena, "pages", {}).get(getattr(scena, "page_id", None))
    if pagina is not None:
        _raccogli(pagina.widgets, pagina.view, fuori)
    _raccogli(getattr(scena, "widgets", []), None, fuori)
    return fuori


def _sotto(scena, pos, tipi=()):
    for w, vista in premibili(scena):
        if (w.rect.collidepoint(pos) and (vista is None or vista.collidepoint(pos))
                and (not tipi or isinstance(w, tipi))):
            return w
    return None


def _distanza(r, pos) -> float:
    return math.hypot(max(r.left - pos[0], 0, pos[0] - r.right + 1),
                      max(r.top - pos[1], 0, pos[1] - r.bottom + 1))


def mira(scena, pos) -> tuple:
    """Dove voleva premere il dito: li', o sul pulsante piu' vicino."""
    if _sotto(scena, pos) is not None:
        return pos
    meglio, d_meglio = None, VICINO + 0.01
    for w, vista in premibili(scena):
        if not isinstance(w, Button):
            continue
        r = w.rect if vista is None else w.rect.clip(vista)
        if r.w <= 0 or r.h <= 0:
            continue
        d = _distanza(r, pos)
        if d < d_meglio:
            meglio, d_meglio = r, d
    if meglio is None:
        return pos
    return (max(meglio.left, min(meglio.right - 1, pos[0])),
            max(meglio.top, min(meglio.bottom - 1, pos[1])))


class Dita:
    def __init__(self):
        self.da = None           # dove il dito si e' appoggiato
        self.ora = None          # dove sta adesso
        self.fermo = 0.0         # da quanto e' li' senza muoversi
        self.modo = ""           # "" (non si sa ancora) | scorre | trascina
        self.passo = 0.0         # pixel fatti da ultimo fotogramma
        self.slancio = 0.0       # pixel al secondo

    def traduci(self, ev, scena) -> list:
        """Un evento del dito (in pixel logici) e quello che diventa."""
        if ev.type == pygame.MOUSEBUTTONDOWN:
            if ev.button != 1:
                return []
            # un dito appoggiato ferma quello che stava ancora scivolando
            self.da = self.ora = ev.pos
            self.fermo = self.passo = self.slancio = 0.0
            self.modo = ""
            hd.punta(ev.pos)
            return []
        if self.da is None:
            return []
        if ev.type == pygame.MOUSEMOTION:
            return self._muovi(ev, scena)
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            return self._alza(ev, scena)
        return []

    def _muovi(self, ev, scena) -> list:
        prima, self.ora = self.ora, ev.pos
        if self.modo == "trascina":
            hd.punta(ev.pos)
            return [_evento(pygame.MOUSEMOTION, ev.pos, buttons=(1, 0, 0),
                            rel=(ev.pos[0] - prima[0], ev.pos[1] - prima[1]))]
        if self.modo == "scorre":
            dy = ev.pos[1] - prima[1]
            self.passo += dy
            return [_striscia(dy)] if dy else []
        dx, dy = ev.pos[0] - self.da[0], ev.pos[1] - self.da[1]
        if math.hypot(dx, dy) < SOGLIA:
            return []
        if abs(dx) > abs(dy) and _sotto(scena, self.da, (Slider,)) is not None:
            self.modo = "trascina"
            return [_giu(self.da), _evento(pygame.MOUSEMOTION, ev.pos, buttons=(1, 0, 0),
                                           rel=(dx, dy))]
        # il puntatore resta dove il dito si e' appoggiato: la lista che scorre
        # e' quella, anche se il dito ne esce
        self.modo = "scorre"
        self.passo += dy
        return [_striscia(dy)] if dy else []

    def _alza(self, ev, scena) -> list:
        modo, da = self.modo, self.da
        self.da = None
        self.modo = ""
        if modo == "scorre":
            return []            # il puntatore si toglie quando finisce di scivolare
        if modo == "trascina":
            hd.punta(None)
            return [_su(ev.pos)]
        self.slancio = 0.0
        hd.punta(None)
        dove = mira(scena, da)
        return [_giu(dove), _su(dove)]

    def passa(self, dt: float, scena) -> list:
        """Una volta per fotogramma: chi sta fermo su un cursore, e lo
        scorrimento che continua da solo."""
        if self.da is not None:
            if self.modo == "scorre":
                v = self.passo / max(dt, 1e-3)
                self.slancio += (v - self.slancio) * 0.4
                self.passo = 0.0
            elif self.modo == "":
                self.fermo += dt
                if self.fermo >= ATTESA and _sotto(scena, self.da, (Slider,)) is not None:
                    self.modo = "trascina"
                    return [_giu(self.da)]
            return []
        if self.slancio:
            pixel = self.slancio * dt
            self.slancio *= math.exp(-FRENO * dt)
            if abs(self.slancio) < 30:
                self.slancio = 0.0
                hd.punta(None)
            return [_striscia(pixel)]
        return []
