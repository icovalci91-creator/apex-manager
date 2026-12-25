"""Widget di base: pulsanti, liste, tabelle, slider, tab, schede."""
from __future__ import annotations

import sys

import pygame

from ..piattaforma import COME_IPAD
from . import audio, fx
from . import theme as T

# Nel browser la tastiera non la comanda il gioco: la comanda la pagina.
IS_WEB = sys.platform == "emscripten"

# quanto si allarga una zona toccabile rispetto a quella disegnata, e solo nel
# browser: un dito non e' preciso come un mouse, e un pulsante pensato per un
# mouse e' facile da mancare con un polpastrello. Il numero e' piccolissimo
# di proposito: in piu' punti della schermata (i due tasti piu'/meno del
# power unit, "Salva" accanto a "Menu") due controlli stanno a due pixel
# l'uno dall'altro, e una zona toccabile piu' larga di uno per lato farebbe
# gia' rispondere quello sbagliato invece di non rispondere affatto. E' poco,
# ma e' il massimo che si puo' allargare senza rischiare di premere il
# pulsante accanto: un margine piu' ampio richiede prima di distanziare i
# controlli piu' vicini, pagina per pagina, non solo di allargare la zona.
TOCCO_PAD = 1


def rotella(ev, passo: int) -> float:
    """Di quanti pixel scorre un evento della rotellina: `passo` a scatto, o
    esattamente quanto e' strisciato il dito (vedi `dita.py`)."""
    pixel = getattr(ev, "pixel", None)
    return ev.y * passo if pixel is None else pixel


# --- la tastiera dell'iPad: c'e' solo quando la si chiede
_TASTIERA = {"aperta": False, "campo": None}


def tastiera_giro() -> None:
    """Una volta per fotogramma, dopo il disegno: la tastiera a schermo resta
    aperta finche' si vede un campo in cui si sta scrivendo. Una pagina che si
    ricostruisce o una schermata che si chiude non avvisano nessuno, e senza
    questo la tastiera resterebbe li' a coprire mezzo schermo."""
    campo, _TASTIERA["campo"] = _TASTIERA["campo"], None
    if campo is None and _TASTIERA["aperta"]:
        pygame.key.stop_text_input()
        _TASTIERA["aperta"] = False


def _apri_tastiera(rect) -> None:
    from . import hd
    tela = hd._TELA_ATTUALE[0]
    k = tela.S / hd._DENSITA[0] if tela is not None else 1.0
    # iOS alza la schermata quanto basta perche' la tastiera non copra il campo
    pygame.key.set_text_input_rect(pygame.Rect(int(rect.x * k), int(rect.y * k),
                                               int(rect.w * k), int(rect.h * k)))
    pygame.key.start_text_input()
    _TASTIERA["aperta"] = True
    _TASTIERA["campo"] = rect


def tocco(rect: pygame.Rect) -> pygame.Rect:
    """Il rettangolo che conta per la pressione: quello disegnato, o poco piu'
    largo se si e' nel browser."""
    return rect.inflate(TOCCO_PAD * 2, TOCCO_PAD * 2) if IS_WEB else rect


class Widget:
    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        self.enabled = True
        self.visible = True

    def handle(self, ev) -> bool:
        return False

    def draw(self, surf) -> None:
        pass

    def update(self, dt: float) -> None:
        pass


class Button(Widget):
    def __init__(self, rect, label, on_click=None, style="normal", icon="", tip=""):
        super().__init__(rect)
        self.label = label
        self.on_click = on_click
        self.style = style          # normal | primary | ghost | danger | tab | invisible
        self.icon = icon
        self.tip = tip
        self.hover = False
        self.active = False

    def handle(self, ev) -> bool:
        if not (self.enabled and self.visible):
            return False
        if ev.type == pygame.MOUSEMOTION:
            self.hover = tocco(self.rect).collidepoint(ev.pos)
            if self.hover and self.style != "invisible":
                _sfiorato(self._chiave())
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if tocco(self.rect).collidepoint(ev.pos):
                _PREMUTI[self._chiave()] = (fx.ora(), ev.pos)
                audio.suona("clic", 0.55)
                if self.on_click:
                    self.on_click()
                return True
        return False

    def _chiave(self) -> tuple:
        # le schermate ricostruiscono i pulsanti anche a ogni fotogramma: lo
        # stato delle animazioni sta fuori, legato a dove sta il pulsante e a
        # cosa c'e' scritto
        return (self.rect.x, self.rect.y, self.rect.w, self.rect.h, self.label)

    def draw(self, surf) -> None:
        if not self.visible:
            return
        r = self.rect
        if self.style == "invisible":
            # zona cliccabile sopra qualcosa che si disegna da solo: si limita a
            # far capire che ci si puo' cliccare
            if self.hover:
                pygame.draw.rect(surf, T.ACCENT, r, 2, border_radius=10)
            return
        chiave = self._chiave()
        sopra = (self.enabled and not IS_WEB
                 and tocco(r).collidepoint(pygame.mouse.get_pos())) or self.hover
        h = fx.verso(("h",) + chiave, 1.0 if sopra else 0.0, 14.0)
        vivo = T.squadra_viva()
        bg, fg, border = T.PANEL_2, T.TEXT, None
        luce = None
        if self.style == "primary":
            bg, fg = T.mix(T.ACCENT, (120, 235, 255), 0.35 * h), (6, 12, 20)
            luce = T.ACCENT
        elif self.style == "ghost":
            bg, fg, border = T.mix(T.PANEL, T.PANEL_2, h), T.mix(T.DIM, T.TEXT, h), \
                T.mix(T.LINE, T.mix(T.LINE, vivo, 0.5), h)
        elif self.style == "danger":
            bg, fg = T.mix(T.BAD, (255, 120, 125), 0.4 * h), T.WHITE
            luce = T.BAD
        elif self.style == "tab":
            bg = T.PANEL_3 if self.active else T.mix(T.PANEL, T.PANEL_2, h)
            fg = T.TEXT if self.active else T.mix(T.DIM, T.TEXT, h)
        else:
            bg = T.mix(T.PANEL_2, T.PANEL_3, h)
            border = T.mix(T.PANEL_2, T.mix(T.LINE, vivo, 0.35), h) if h > 0.02 else None
        if not self.enabled:
            # senza il bordo un pulsante spento sparisce dentro il pannello,
            # e non si capisce che c'e' qualcosa che non si puo' fare
            bg, fg, border, luce = T.PANEL, T.DIM_2, T.LINE, None
        if luce is not None and h > 0.02:
            # il pulsante acceso fa luce attorno a se' quando ci si passa sopra
            fx.splendi(surf, r.center, int(max(r.w, r.h) * 0.75), luce, 0.22 * h)
        # i pulsanti sono pillole: gli angoli tondi quanto meta' dell'altezza
        tondo = int(min(r.h // 2, 22) / T.RAGGIO)
        T.panel(surf, r, bg, radius=tondo, border=border,
                rilievo=self.style in ("primary", "danger"))
        if luce is not None and self.enabled and not IS_WEB:
            fx.riflesso(surf, r, 5.5, (r.x * 0.013 + r.y * 0.007), 0.28 + 0.2 * h, 8)
        if self.style == "tab" and self.active:
            # la voce aperta la segna il colore della scuderia: e' l'unico
            # posto della schermata che dice sempre per chi si sta lavorando
            if not IS_WEB:
                fx.splendi(surf, (r.centerx, r.bottom - 1), max(16, r.w // 2), vivo, 0.18)
            pygame.draw.rect(surf, vivo, (r.x + r.h // 2, r.bottom - 3, r.w - r.h, 3),
                             border_radius=2)
        premuto = _PREMUTI.get(chiave)
        if premuto is not None:
            # l'onda del clic, che parte da dove si e' premuto
            q = (fx.ora() - premuto[0]) / 0.4
            if q >= 1.0:
                _PREMUTI.pop(chiave, None)
            else:
                onda = pygame.Surface(r.size, pygame.SRCALPHA)
                raggio = int(max(r.w, r.h) * fx.esce(q))
                pygame.draw.circle(onda, (255, 255, 255, int(70 * (1.0 - q))),
                                   (premuto[1][0] - r.x, premuto[1][1] - r.y), raggio)
                maschera = pygame.Surface(r.size, pygame.SRCALPHA)
                pygame.draw.rect(maschera, (255, 255, 255, 255), maschera.get_rect(),
                                 border_radius=8)
                onda.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                surf.blit(onda, r.topleft)
        lbl = (self.icon + "  " if self.icon else "") + self.label
        # il corpo segue l'altezza: i pulsantini da venti pixel del muretto non
        # possono avere la scritta dei pulsanti grandi, e nemmeno i loro margini
        corpo = 15 if r.h >= 30 else (12 if r.h >= 24 else 11)
        grasso = self.style in ("primary", "danger")
        f = T.font(corpo, grasso)
        img = T.render(T.ellipsize(lbl, f, r.w - (16 if r.w >= 70 else 6)), corpo, fg, grasso,
                       per=surf)
        surf.blit(img, img.get_rect(center=(r.centerx, r.centery - int(round(h * 0.6)))))


# dove e quando e' stato premuto ogni pulsante, per l'onda del clic
_PREMUTI: dict = {}

# l'ultimo pulsante su cui e' passato il mouse: il tocco si sente solo quando
# si arriva su uno nuovo, non a ogni movimento (e non quando la schermata
# ricostruisce i pulsanti sotto al mouse fermo)
_SFIORATO = [None, 0.0]


def _sfiorato(chiave) -> None:
    ora = fx.ora()
    if chiave != _SFIORATO[0] or ora - _SFIORATO[1] > 0.5:
        audio.suona("sfiora", 0.3)
    _SFIORATO[0], _SFIORATO[1] = chiave, ora


def _passo_tondo(x: float) -> float:
    """Il passo "da persona" piu' vicino: 1, 2 o 5 per la potenza di dieci giusta."""
    if x <= 0:
        return 1.0
    import math
    e = math.floor(math.log10(x))
    base = 10.0 ** e
    for m in (5.0, 2.0, 1.0):
        if m * base <= x + 1e-12:
            return m * base
    return base


def _decimali(fmt: str) -> int:
    """Quante cifre dopo la virgola mostra questo formato."""
    testa = fmt.split("}")[0]
    if "." in testa:
        cifre = testa.split(".")[1]
        cifre = "".join(c for c in cifre if c.isdigit())
        return int(cifre) if cifre else 0
    return 0


class Slider(Widget):
    """Barra con i due pulsantini ai lati.

    Trascinare va bene per capire dove si sta, ma per scegliere una cifra
    precisa serve poter fare un passo alla volta: da qui i due tasti, che
    tenuti premuti accelerano. Il passo si ricava dal formato - se il numero si
    legge con due decimali, il passo non e' mai piu' grosso di quello che si
    vede - e i valori restano sempre multipli tondi.
    """

    BTN = 22
    DELAY = 0.35            # quanto si aspetta prima che il tasto tenuto ripeta
    REPEAT = 0.055

    def __init__(self, rect, label, value=50.0, lo=0.0, hi=100.0, on_change=None,
                 fmt="{:.0f}", step=None):
        super().__init__(rect)
        self.label = label
        self.value = value
        self.lo, self.hi = lo, hi
        self.on_change = on_change
        self.drag = False
        self.fmt = fmt
        self.marker = None      # valore consigliato dagli ingegneri
        self.step = step if step else self._passo_auto()
        self._held = 0          # -1 meno, +1 piu', 0 fermo
        self._t = 0.0
        self._hover = 0

    # ------------------------------------------------------------- geometria
    def _passo_auto(self) -> float:
        """Il passo piu' fine che si riesce a mostrare, senza esagerare.

        Se la risoluzione del formato basta a coprire l'intervallo in un numero
        ragionevole di scatti la si usa tale e quale; altrimenti si arrotonda,
        perche' duemila clic per andare da un capo all'altro non li fa nessuno.
        """
        span = abs(self.hi - self.lo)
        res = 10.0 ** -_decimali(self.fmt)
        if span <= 0:
            return res
        return res if span / res <= 200 else max(res, _passo_tondo(span / 100.0))

    @property
    def label_w(self) -> int:
        """Su un cursore stretto l'etichetta cede spazio, ma non troppo."""
        quota = 0.36 if self.rect.w < 420 else 0.42
        return max(96, min(206, int(self.rect.w * quota)))

    @property
    def VAL_W(self) -> int:
        """Lo spazio per il numero. Non scende sotto quello che serve a
        scrivere una cifra con tre decimali e l'unita'."""
        return min(88, max(70, int(self.rect.w * 0.22)))

    @property
    def minus_rect(self):
        return pygame.Rect(self.rect.x + self.label_w, self.rect.centery - self.BTN // 2,
                           self.BTN, self.BTN)

    @property
    def track_rect(self):
        x = self.rect.x + self.label_w + self.BTN + 6
        w = self.rect.w - self.label_w - 2 * self.BTN - 12 - self.VAL_W
        return pygame.Rect(x, self.rect.centery - 4, max(24, w), 8)

    @property
    def plus_rect(self):
        return pygame.Rect(self.track_rect.right + 6, self.rect.centery - self.BTN // 2,
                           self.BTN, self.BTN)

    # ---------------------------------------------------------------- valore
    def _snap(self, v: float) -> float:
        """Sempre un multiplo tondo del passo, dentro gli estremi."""
        lo, hi = min(self.lo, self.hi), max(self.lo, self.hi)
        v = lo + round((v - lo) / self.step) * self.step
        return max(lo, min(hi, round(v, 6)))

    def _emit(self, v: float) -> None:
        v = self._snap(v)
        if v != self.value:
            self.value = v
            if self.on_change:
                self.on_change(self.value)

    def _frazione(self, v: float) -> float:
        """Dove sta `v` sulla barra, da 0 a 1. Sempre dentro: se il massimo
        scende sotto il valore - o sotto il minimo, quando i soldi finiscono -
        la barra resta piena invece di allungarsi di miliardi di pixel (su
        Windows pygame rifiuta il rettangolo e il gioco si fermava)."""
        span = self.hi - self.lo
        if span <= 1e-9:
            return 1.0 if v >= self.lo else 0.0
        return max(0.0, min(1.0, (v - self.lo) / span))

    def nudge(self, verso: int) -> None:
        self._emit(self.value + verso * self.step)

    def _set_from_x(self, x):
        tr = self.track_rect
        f = max(0.0, min(1.0, (x - tr.x) / max(1, tr.w)))
        self._emit(self.lo + f * (self.hi - self.lo))

    # ----------------------------------------------------------------- input
    def handle(self, ev) -> bool:
        if not (self.enabled and self.visible):
            return False
        if ev.type == pygame.MOUSEMOTION:
            self._hover = (-1 if tocco(self.minus_rect).collidepoint(ev.pos) else
                           1 if tocco(self.plus_rect).collidepoint(ev.pos) else 0)
            if self.drag:
                self._set_from_x(ev.pos[0])
                return True
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if tocco(self.minus_rect).collidepoint(ev.pos):
                self._held, self._t = -1, self.DELAY
                self.nudge(-1)
                return True
            if tocco(self.plus_rect).collidepoint(ev.pos):
                self._held, self._t = 1, self.DELAY
                self.nudge(1)
                return True
            if self.track_rect.inflate(12, 20).collidepoint(ev.pos):
                self.drag = True
                self._set_from_x(ev.pos[0])
                return True
        elif ev.type == pygame.MOUSEBUTTONUP:
            self.drag = False
            self._held = 0
        elif ev.type == pygame.MOUSEWHEEL:
            # la rotellina sopra la barra fa un passo, che e' il modo piu'
            # rapido di aggiustare una cifra senza mirare a un pulsantino
            # (un dito che striscia no: sta scorrendo la pagina, e ha y a zero)
            if self.rect.collidepoint(pygame.mouse.get_pos()) and ev.y:
                self.nudge(1 if ev.y > 0 else -1)
                return True
        return False

    def update(self, dt: float) -> None:
        if not self._held:
            return
        self._t -= dt
        while self._t <= 0.0:
            self.nudge(self._held)
            self._t += self.REPEAT

    # ------------------------------------------------------------------ draw
    def _draw_btn(self, surf, rect, segno) -> None:
        acceso = self._held == segno
        sopra = self._hover == segno
        bg = T.ACCENT if acceso else (T.PANEL_3 if sopra else T.PANEL_2)
        fg = (8, 14, 22) if acceso else (T.TEXT if sopra else T.DIM)
        if not self.enabled:
            bg, fg = T.PANEL, T.DIM_2
        T.panel(surf, rect, bg, radius=6, border=T.LINE)
        cx, cy = rect.center
        pygame.draw.line(surf, fg, (cx - 5, cy), (cx + 5, cy), 2)
        if segno > 0:
            pygame.draw.line(surf, fg, (cx, cy - 5), (cx, cy + 5), 2)

    def draw(self, surf) -> None:
        if not self.visible:
            return
        T.text(surf, self.label, (self.rect.x, self.rect.centery - 9), 15, T.DIM,
               maxw=self.label_w - 8)
        tr = self.track_rect
        pygame.draw.rect(surf, T.PANEL_3, tr, border_radius=4)
        f = self._frazione(self.value)
        pygame.draw.rect(surf, T.ACCENT, (tr.x, tr.y, int(tr.w * f), tr.h), border_radius=4)
        if self.marker is not None:
            mf = self._frazione(self.marker)
            mx = tr.x + int(tr.w * mf)
            pygame.draw.line(surf, T.GOLD, (mx, tr.y - 6), (mx, tr.bottom + 6), 2)
        cx = tr.x + int(tr.w * f)
        pygame.draw.circle(surf, T.WHITE, (cx, tr.centery), 8)
        pygame.draw.circle(surf, T.ACCENT, (cx, tr.centery), 5)
        self._draw_btn(surf, self.minus_rect, -1)
        self._draw_btn(surf, self.plus_rect, 1)
        T.text(surf, self.fmt.format(self.value), (self.rect.right, self.rect.centery - 9),
               15, T.TEXT, bold=True, align="right")


class ScrollList(Widget):
    """Lista scrollabile con righe disegnate da una callback.

    Si scorre con la rotellina o trascinando: il trascinamento serve al tocco,
    dove la rotellina non esiste.
    """

    TAP_SLOP = 8        # px di scivolamento ancora tollerati per un tocco

    def __init__(self, rect, row_h=34, draw_row=None, on_select=None, header_h=0, draw_header=None):
        super().__init__(rect)
        self.row_h = row_h
        self.items: list = []
        self.offset = 0.0
        self.selected = -1
        self.draw_row = draw_row
        self.draw_header = draw_header
        self.header_h = header_h
        self.on_select = on_select
        self.hover_idx = -1
        self.pressed = False        # trascinamento in corso (dito o mouse)
        self._grab_y = 0
        self._grab_offset = 0.0
        self._moved = 0.0

    @property
    def body(self):
        return pygame.Rect(self.rect.x, self.rect.y + self.header_h,
                           self.rect.w, self.rect.h - self.header_h)

    @property
    def max_offset(self):
        return max(0.0, len(self.items) * self.row_h - self.body.h)

    def handle(self, ev) -> bool:
        if not self.visible:
            return False
        if ev.type == pygame.MOUSEWHEEL:
            mx, my = pygame.mouse.get_pos()
            if self.rect.collidepoint(mx, my):
                self.offset = max(0.0, min(self.max_offset, self.offset - rotella(ev, 48)))
                return True
        elif ev.type == pygame.MOUSEMOTION:
            if self.pressed:
                # trascinamento: la lista segue il dito
                delta = ev.pos[1] - self._grab_y
                self._moved += abs(ev.rel[1]) if hasattr(ev, "rel") else abs(delta)
                self.offset = max(0.0, min(self.max_offset, self._grab_offset - delta))
                return True
            if self.body.collidepoint(ev.pos):
                self.hover_idx = int((ev.pos[1] - self.body.y + self.offset) // self.row_h)
            else:
                self.hover_idx = -1
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.body.collidepoint(ev.pos):
                self.pressed = True
                self._grab_y = ev.pos[1]
                self._grab_offset = self.offset
                self._moved = 0.0
                return True
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            if not self.pressed:
                return False
            self.pressed = False
            # se il dito e' scivolato si stava scorrendo, non scegliendo
            if self._moved <= self.TAP_SLOP and self.body.collidepoint(ev.pos):
                idx = int((ev.pos[1] - self.body.y + self.offset) // self.row_h)
                if 0 <= idx < len(self.items):
                    self.selected = idx
                    if self.on_select:
                        self.on_select(idx, self.items[idx])
            return True
        return False

    def draw(self, surf) -> None:
        if not self.visible:
            return
        if self.draw_header and self.header_h:
            self.draw_header(surf, pygame.Rect(self.rect.x, self.rect.y, self.rect.w, self.header_h))
        body = self.body
        prev = surf.get_clip()
        # dentro il ritaglio che c'e' gia', non al suo posto: la pagina ritaglia
        # quello che si vede, e una lista scorsa sopra il bordo della pagina si
        # disegnava sopra l'intestazione e la barra in alto
        surf.set_clip(body.clip(prev) if prev else body)
        first = max(0, int(self.offset // self.row_h))
        last = min(len(self.items), first + body.h // self.row_h + 2)
        # dove finisce la lista lo dice il suo riquadro, non le righe che ci
        # stanno sotto tagliate
        with T.fuori_conto():
            for i in range(first, last):
                y = body.y + i * self.row_h - self.offset
                r = pygame.Rect(body.x, int(y), body.w, self.row_h)
                if i == self.selected:
                    T.panel(surf, r.inflate(-4, -3), T.PANEL_3, radius=6)
                elif i == self.hover_idx:
                    T.panel(surf, r.inflate(-4, -3), T.PANEL_2, radius=6)
                if self.draw_row:
                    self.draw_row(surf, r, i, self.items[i])
        surf.set_clip(prev)
        if self.max_offset > 0:
            h = max(24, int(body.h * body.h / (len(self.items) * self.row_h)))
            y = body.y + int((body.h - h) * self.offset / self.max_offset)
            pygame.draw.rect(surf, T.PANEL_3, (self.rect.right - 6, y, 4, h), border_radius=2)


class Tabs(Widget):
    def __init__(self, rect, labels, on_change=None, w=150):
        super().__init__(rect)
        self.labels = labels
        self.index = 0
        self.on_change = on_change
        self.buttons = []
        x = rect[0]
        for i, lab in enumerate(labels):
            b = Button((x, rect[1], w, rect[3]), lab, style="tab")
            b.on_click = (lambda i=i: self.select(i))
            b.active = (i == 0)
            self.buttons.append(b)
            x += w + 4

    def select(self, i: int) -> None:
        self.index = i
        for j, b in enumerate(self.buttons):
            b.active = (j == i)
        if self.on_change:
            self.on_change(i)

    def handle(self, ev) -> bool:
        return any(b.handle(ev) for b in self.buttons)

    def draw(self, surf) -> None:
        for b in self.buttons:
            b.draw(surf)


class Toggle(Widget):
    def __init__(self, rect, label, value=False, on_change=None):
        super().__init__(rect)
        self.label = label
        self.value = value
        self.on_change = on_change

    def handle(self, ev) -> bool:
        if not self.enabled:
            return False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and tocco(self.rect).collidepoint(ev.pos):
            self.value = not self.value
            if self.on_change:
                self.on_change(self.value)
            return True
        return False

    def draw(self, surf) -> None:
        knob = pygame.Rect(self.rect.right - 52, self.rect.centery - 12, 46, 24)
        if not self.enabled:
            T.panel(surf, knob, T.PANEL, radius=12, border=T.LINE)
            pygame.draw.circle(surf, T.DIM_2, (knob.x + 13, knob.centery), 9)
            T.text(surf, self.label, (self.rect.x, self.rect.centery - 9), 15, T.DIM_2)
            return
        T.panel(surf, knob, T.OK if self.value else T.PANEL_3, radius=12)
        cx = knob.right - 13 if self.value else knob.x + 13
        pygame.draw.circle(surf, T.WHITE, (cx, knob.centery), 9)
        T.text(surf, self.label, (self.rect.x, self.rect.centery - 9), 15, T.TEXT)


class TextInput(Widget):
    """Campo di testo. Serve all'editor: e' l'unico modo per scrivere un valore
    qualunque senza inventarsi un cursore per ogni tipo di dato."""

    def __init__(self, rect, value="", on_commit=None, placeholder=""):
        super().__init__(rect)
        self.value = str(value)
        self.on_commit = on_commit
        self.placeholder = placeholder
        self.focused = False
        self.caret = 0.0

    def focus(self) -> None:
        self.focused = True
        pygame.key.set_repeat(320, 34)
        # Su un tablet la tastiera di sistema non si apre da sola: il gioco
        # gira dentro a un canvas, e un canvas non e' un campo di testo, quindi
        # il browser non ha niente da mettere a fuoco e nessun tasto arriva
        # mai. Si chiede al browser di aprire lui la casella di scrittura, che
        # e' l'unica cosa che su iPad fa comparire la tastiera per davvero.
        if IS_WEB:
            self._chiedi_al_browser()
        elif COME_IPAD:
            _apri_tastiera(self.rect)

    def _chiedi_al_browser(self) -> None:
        """Fa scrivere il testo al browser, che sa aprire la tastiera."""
        try:
            import platform          # iniettato da pygbag, non la stdlib
            testo = platform.window.prompt(self.placeholder or "Scrivi qui:", self.value)
        except Exception:
            return                   # niente browser: si scrive come sempre
        self.blur()
        if testo is None:
            return                   # annullato: si tiene quello che c'era
        self.value = str(testo)
        if self.on_commit:
            self.on_commit(self.value)

    def blur(self) -> None:
        self.focused = False

    def handle(self, ev) -> bool:
        if not self.enabled:
            return False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            dentro = self.rect.collidepoint(ev.pos)
            # sull'iPad la tastiera si puo' chiudere dal suo tasto, e il campo
            # non lo viene a sapere: ritoccarlo la riapre
            if dentro and (COME_IPAD or not self.focused):
                self.focus()
            elif not dentro and self.focused:
                self.blur()
            return dentro
        if self.focused and COME_IPAD and ev.type == pygame.TEXTINPUT:
            # la tastiera a schermo manda testo, non tasti: accenti compresi
            self.value += "".join(c for c in ev.text if c.isprintable())
            return True
        if not self.focused or ev.type != pygame.KEYDOWN:
            return False
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.on_commit:
                self.on_commit(self.value)
            if COME_IPAD:
                self.blur()          # Invio chiude anche la tastiera
            return True
        if ev.key == pygame.K_ESCAPE:
            self.blur()
            return True
        if ev.key == pygame.K_BACKSPACE:
            self.value = self.value[:-1]
            return True
        if COME_IPAD:
            return False             # le lettere sono gia' arrivate da TEXTINPUT
        ch = getattr(ev, "unicode", "")
        if ch and ch.isprintable():
            self.value += ch
            return True
        return False

    def update(self, dt: float) -> None:
        self.caret = (self.caret + dt) % 1.0

    def draw(self, surf) -> None:
        T.panel(surf, self.rect, T.PANEL_3 if self.focused else T.PANEL_2, radius=6,
                border=T.ACCENT if self.focused else T.LINE)
        if self.focused:
            _TASTIERA["campo"] = self.rect
        testo = self.value if self.value else self.placeholder
        col = T.TEXT if self.value else T.DIM_2
        T.text(surf, testo, (self.rect.x + 10, self.rect.centery - 9), 15, col,
               maxw=self.rect.w - 20)
        if self.focused and self.caret < 0.5:
            x = min(self.rect.right - 8, self.rect.x + 12 + T.width(self.value, 15))
            pygame.draw.line(surf, T.ACCENT, (x, self.rect.y + 7),
                             (x, self.rect.bottom - 7), 2)


def stat_row(surf, rect, label, value, maxv=100.0, colour=None, suffix="",
             show_bar=True, riferimento=None, colonna: int = 168):
    """Una riga etichetta-barra-numero. `riferimento` mette la tacca della media,
    `colonna` e' quanto spazio ha l'etichetta prima della barra."""
    # L'etichetta non passa mai sotto la barra. La colonna era fissa a 168
    # pixel, misurata col carattere stretto di prima: con Nunito "Trazione e
    # grip meccanico" ne prende 183 e finiva sopra la barra. Chi ha etichette
    # lunghe allarga la colonna; quello che non ci sta comunque si taglia.
    T.text(surf, label, (rect.x, rect.centery - 9), 14, T.DIM, maxw=colonna - 8)
    col = colour or T.stat_colour(value)
    if show_bar:
        T.bar(surf, (rect.x + colonna, rect.centery - 5, rect.w - colonna - 72, 10),
              value, maxv, col, riferimento=riferimento)
    T.text(surf, f"{value:.0f}{suffix}", (rect.right, rect.centery - 9), 15, col,
           bold=True, align="right")


def card(surf, rect, title, value, sub="", colour=None, accent=T.ACCENT):
    rect = pygame.Rect(rect)
    T.panel(surf, rect, T.PANEL, radius=10, border=T.LINE)
    pygame.draw.rect(surf, accent, (rect.x, rect.y + 8, 3, rect.h - 16))
    T.text(surf, title.upper(), (rect.x + 14, rect.y + 10), 11, T.DIM_2, bold=True,
           maxw=rect.w - 28)
    # il numero conta fino al suo valore quando la pagina compare
    value = fx.rotola_testo(("card", title, rect.x, rect.w), value)
    T.text(surf, value, (rect.x + 14, rect.y + 26), 24, colour or T.TEXT, bold=True,
           maxw=rect.w - 28)
    if sub:
        T.text(surf, sub, (rect.x + 14, rect.y + 58), 12, T.DIM, maxw=rect.w - 28)


# ============================================================ scorrimento
class Flow:
    """Cursore di scrittura: si scrive una riga dopo l'altra.

    Il problema delle schermate era sempre lo stesso: ogni blocco veniva
    piazzato a una distanza fissa dal bordo del pannello, calcolata a mano
    quando quel blocco e' stato scritto. Bastava che il blocco sopra crescesse
    di una riga - un testo piu' lungo, una specifica in piu', una frase che va
    a capo - e i due finivano uno sopra l'altro.

    Qui la posizione non la sceglie nessuno: la decide quello che c'e' scritto
    sopra. Ogni cosa scritta sposta il cursore di quanto ha occupato davvero, e
    due cose non possono sovrapporsi nemmeno volendo.

    Lo stesso codice serve a misurare e a disegnare: con `surf` a None non
    disegna niente ma il cursore avanza uguale, ed e' cosi' che il pannello sa
    quanto e' alto il contenuto prima di mostrarlo.
    """

    def __init__(self, surf, x: int, y: int, w: int, panel=None):
        self.surf = surf
        self.x = int(x)
        self.y = float(y)
        self.w = int(w)
        self.panel = panel      # per raccogliere i widget in fase di misura

    # ------------------------------------------------------------- testo
    def head(self, s: str, colour=T.DIM_2, gap: int = 6) -> None:
        """Titoletto di sezione."""
        if self.surf:
            T.text(self.surf, str(s).upper(), (self.x, int(self.y)), 12, colour,
                   bold=True, maxw=self.w)
        self.y += T.line_h(12) + gap

    def line(self, s: str, size: int = 13, colour=T.DIM, bold: bool = False,
             gap: int = 2, indent: int = 0) -> None:
        """Una riga sola: se non ci sta viene tagliata."""
        if self.surf:
            T.text(self.surf, s, (self.x + indent, int(self.y)), size, colour,
                   bold=bold, maxw=self.w - indent)
        self.y += T.line_h(size, bold) + gap

    def par(self, s: str, size: int = 12, colour=T.DIM_2, bold: bool = False,
            gap: int = 6, indent: int = 0) -> None:
        """Un testo che va a capo da solo quante volte serve."""
        righe = T.wrap(s, size, self.w - indent, bold)
        for riga in righe:
            if self.surf:
                T.text(self.surf, riga, (self.x + indent, int(self.y)), size, colour,
                       bold=bold)
            self.y += T.line_h(size, bold)
        self.y += gap

    def kv(self, k: str, v: str, size: int = 13, colour=T.TEXT, key_colour=T.DIM,
           gap: int = 4) -> None:
        """Etichetta a sinistra, valore a destra."""
        if self.surf:
            T.text(self.surf, k, (self.x, int(self.y)), size, key_colour,
                   maxw=self.w * 0.62)
            T.text(self.surf, v, (self.x + self.w, int(self.y)), size, colour,
                   bold=True, align="right", maxw=self.w * 0.42)
        self.y += T.line_h(size) + gap

    def bar_row(self, label: str, value: float, maxv: float = 100.0, colour=None,
                suffix: str = "", size: int = 13, gap: int = 5) -> None:
        h = T.line_h(size)
        if self.surf:
            stat_row(self.surf, pygame.Rect(self.x, int(self.y), self.w, h),
                     label, value, maxv, colour, suffix)
        self.y += h + gap

    # ----------------------------------------------------------- spazio
    def gap(self, n: int = 10) -> None:
        self.y += n

    def rule(self, gap: int = 8) -> None:
        if self.surf:
            pygame.draw.line(self.surf, T.LINE, (self.x, int(self.y)),
                             (self.x + self.w, int(self.y)))
        self.y += 1 + gap

    def box(self, h: int, gap: int = 8) -> pygame.Rect:
        """Riserva uno spazio e restituisce dove sta: per i disegni a mano."""
        r = pygame.Rect(self.x, int(self.y), self.w, int(h))
        self.y += h + gap
        return r

    # ---------------------------------------------------------- widget
    def widget(self, w, h: int | None = None, width: int | None = None,
               gap: int = 8):
        """Mette un widget nel flusso: la sua altezza fa spazio come il testo."""
        alt = int(h if h is not None else w.rect.h)
        larg = int(width if width is not None else self.w)
        w.rect = pygame.Rect(self.x, int(self.y), larg, alt)
        self.y += alt + gap
        if self.panel is not None:
            self.panel.widgets.append(w)
        return w

    def at(self, w, rect, register: bool = True):
        """Mette un widget dove dico io, senza toccare il cursore.

        Serve alle zone cliccabili sopra qualcosa che si disegna da solo: una
        riga di elenco, una casella di tabella, la sagoma della macchina.
        """
        w.rect = pygame.Rect(rect)
        if register and self.panel is not None:
            self.panel.widgets.append(w)
        return w

    def row(self, widgets: list, h: int = 34, gap: int = 8, spacing: int = 8):
        """Piu' widget affiancati sulla stessa riga."""
        widgets = [w for w in widgets if w is not None]
        if not widgets:
            return
        larg = (self.w - spacing * (len(widgets) - 1)) / len(widgets)
        x = self.x
        for w in widgets:
            w.rect = pygame.Rect(int(x), int(self.y), int(larg), h)
            if self.panel is not None:
                self.panel.widgets.append(w)
            x += larg + spacing
        self.y += h + gap


class ScrollPanel(Widget):
    """Un riquadro il cui contenuto puo' essere piu' alto dello spazio che ha.

    Quando il contenuto sfora non viene tagliato: si scorre, con la rotellina o
    trascinando col dito. Il contenuto lo scrive chi usa il pannello, con un
    `Flow`, e viene percorso due volte: una a vuoto per sapere quanto e' alto e
    dove finiscono i pulsanti, una per disegnarlo davvero.
    """

    TAP_SLOP = 8

    def __init__(self, rect, content=None, pad: int = 16, top: int = 14,
                 background=T.PANEL, border=T.LINE):
        super().__init__(rect)
        self.content = content
        self.pad = pad
        self.top = top
        self.background = background
        self.border = border
        self.offset = 0.0
        self.content_h = 0.0
        self.widgets: list = []
        self._grab_y = 0
        self._grab_offset = 0.0
        self._moved = 0.0
        self.pressed = False

    # ------------------------------------------------------------ misura
    @property
    def inner_w(self) -> int:
        return self.rect.w - 2 * self.pad

    @property
    def view_h(self) -> int:
        return self.rect.h - 2 * self.top

    @property
    def max_offset(self) -> float:
        return max(0.0, self.content_h - self.view_h)

    def layout(self) -> None:
        """Percorre il contenuto senza disegnarlo: altezza e posizione dei widget."""
        self.widgets = []
        if not self.content:
            self.content_h = 0.0
            return
        f = Flow(None, self.rect.x + self.pad, 0, self.inner_w, panel=self)
        self.content(f)
        self.content_h = f.y
        self.offset = max(0.0, min(self.max_offset, self.offset))

    # ------------------------------------------------------------ eventi
    # Quello che dentro un pannello si preme e si trascina: i cursori hanno
    # bisogno di ricevere subito la pressione, tutto il resto no. Cosi' si puo'
    # scorrere trascinando anche partendo da sopra un pulsante, come su un
    # telefono, senza che il pulsante scatti per sbaglio.
    PRESA_DIRETTA = (Slider, TextInput, ScrollList)

    def handle(self, ev) -> bool:
        if not (self.enabled and self.visible):
            return False
        dentro = hasattr(ev, "pos") and self.rect.collidepoint(ev.pos)

        if ev.type == pygame.MOUSEWHEEL:
            mx, my = pygame.mouse.get_pos()
            if self.rect.collidepoint(mx, my) and self.max_offset > 0:
                self.offset = max(0.0, min(self.max_offset, self.offset - rotella(ev, 54)))
                return True
            return False

        if ev.type == pygame.MOUSEMOTION:
            if self.pressed:
                delta = ev.pos[1] - self._grab_y
                self._moved += abs(getattr(ev, "rel", (0, 0))[1])
                self.offset = max(0.0, min(self.max_offset, self._grab_offset - delta))
                return True
            # il passaggio del mouse serve a tutti, dentro e fuori: e' cosi' che
            # un pulsante si spegne quando ce ne si allontana
            for w in self.widgets:
                w.handle(ev)
            return False

        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if not dentro:
                return False
            for w in self.widgets:
                if isinstance(w, self.PRESA_DIRETTA) and w.handle(ev):
                    return True
            if self.max_offset > 0:
                self.pressed = True
                self._grab_y = ev.pos[1]
                self._grab_offset = self.offset
                self._moved = 0.0
                return True
            for w in self.widgets:
                if w.handle(ev):
                    return True
            return True

        if ev.type == pygame.MOUSEBUTTONUP:
            era = self.pressed
            self.pressed = False
            for w in self.widgets:
                if isinstance(w, self.PRESA_DIRETTA):
                    w.handle(ev)
            if era and self._moved <= self.TAP_SLOP and dentro:
                # non si stava scorrendo: era un clic, e adesso si vede a cosa
                clic = pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                                          {"pos": ev.pos, "button": 1})
                for w in self.widgets:
                    if not isinstance(w, self.PRESA_DIRETTA) and w.handle(clic):
                        return True
                return True
            if era:
                return True
            for w in self.widgets:
                if not isinstance(w, self.PRESA_DIRETTA) and w.handle(ev):
                    return True
            return False

        for w in self.widgets:
            if w.handle(ev):
                return True
        return False

    def update(self, dt: float) -> None:
        for w in self.widgets:
            w.update(dt)

    # ------------------------------------------------------------ disegno
    def draw(self, surf) -> None:
        if not self.visible:
            return
        if self.background:
            T.panel(surf, self.rect, self.background, radius=10, border=self.border)
        if not self.content:
            return
        prev = surf.get_clip()
        surf.set_clip(self.rect.clip(prev) if prev else self.rect)
        # il contenuto si ripercorre a ogni disegno, e i widget si raccolgono
        # qui: cosi' quello che si vede e quello che risponde al mouse sono
        # sempre la stessa cosa, anche se nel frattempo la partita e' cambiata
        self.widgets = []
        cima = self.rect.y + self.top - self.offset
        f = Flow(surf, self.rect.x + self.pad, cima, self.inner_w, panel=self)
        self.content(f)
        self.content_h = f.y - cima
        for w in self.widgets:
            w.draw(surf)
        surf.set_clip(prev)
        if self.max_offset > 0:
            # la barra dice che sotto c'e' altro: senza, non si scopre
            h = max(28, int(self.view_h * self.view_h / max(1.0, self.content_h)))
            y = self.rect.y + self.top + int((self.view_h - h) * self.offset / self.max_offset)
            pygame.draw.rect(surf, T.PANEL_3, (self.rect.right - 7, y, 4, h),
                             border_radius=2)
