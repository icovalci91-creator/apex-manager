"""Il confronto delle strategie, in griglia: sette piani e quanto valgono."""
from __future__ import annotations

import pygame

from ... import config as C
from ...sim import strategia as ST
from .. import theme as T
from ..app import Scene
from ..widgets import Button

RIGA = 46


class StrategiaScene(Scene):
    """Una riga per piano, dal migliore al peggiore, per una macchina alla volta."""

    def __init__(self, app, sim):
        super().__init__(app)
        self.sim = sim
        self.nostre = [e for e in sim.entrants if e.is_player]
        self.i = 0
        self.conti: dict = {}
        self.build()

    def riposa(self) -> bool:
        c = self._conto()
        return c is None or c.finito

    # ---------------------------------------------------------------- i conti
    @property
    def auto(self):
        return self.nostre[self.i] if self.nostre else None

    def _conto(self):
        e = self.auto
        if e is None or not ST.si_puo(self.sim, e):
            return None
        if e.driver_id not in self.conti:
            self.conti[e.driver_id] = ST.Confronto(self.sim, e)
        return self.conti[e.driver_id]

    def update(self, dt: float) -> None:
        super().update(dt)
        c = self._conto()
        if c is not None and not c.finito:
            c.avanti()                   # un piano a fotogramma: lo schermo resta vivo
            if c.finito:
                self.build()

    def _in_uso(self, p) -> bool:
        e = self.auto
        return p.partenza == e.tyre and [tuple(s) for s in e.plan] == p.soste

    def usa(self, p) -> None:
        ST.monta(self.sim, self.auto, p)
        self.app.toast(f"{self.auto.name}: si parte con la "
                       f"{C.COMPOUNDS[p.partenza]['label'].lower()}, "
                       f"{len(p.soste)} {'sosta' if len(p.soste) == 1 else 'soste'}.")
        self.build()

    def scegli(self, i: int) -> None:
        self.i = i
        self.build()

    # ------------------------------------------------------------- costruzione
    def _tavola(self) -> pygame.Rect:
        w, h = self.app.screen.get_size()
        return pygame.Rect(40, 128, w - 80, h - 128 - 116)

    def _passo(self) -> int:
        return int(min(RIGA, (self._tavola().h - 40) / ST.QUANTE))

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.widgets = []
        for i, e in enumerate(self.nostre):
            b = Button((40 + i * 208, 80, 200, 34), f"{e.name}  P{e.grid}", style="tab")
            b.on_click = (lambda i=i: self.scegli(i))
            b.active = (i == self.i)
            self.widgets.append(b)
        c, r = self._conto(), self._tavola()
        if c is not None and c.finito:
            for k, p in enumerate(c.piani):
                uso = self._in_uso(p)
                b = Button((r.right - 104, r.y + 36 + k * self._passo() + 4, 90, 28),
                           "In uso" if uso else "Usa", style="tab" if uso else "normal")
                b.on_click = (lambda p=p: self.usa(p))
                b.active, b.enabled = uso, not uso
                self.widgets.append(b)
        self.widgets.append(Button((w - 260, h - 62, 220, 40), "Torna in griglia",
                                   self.app.pop, "primary"))

    def on_resize(self) -> None:
        self.build()

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.app.pop()
            return
        super().handle(ev)

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        w, h = surf.get_size()
        T.text(surf, "Strategie a confronto", (40, 26), 26, T.TEXT, bold=True)
        T.text(surf, f"{self.sim.track.name}, {self.sim.laps} giri", (w - 40, 36), 14, T.DIM,
               align="right")
        r = self._tavola()
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        c = self._conto()
        if c is None:
            T.text(surf, "Con l'acqua in pista non c'e' un piano da confrontare: "
                         "decide il cielo.", (r.x + 20, r.y + 20), 15, T.TEXT)
        elif not c.finito:
            T.text(surf, f"Il muretto sta correndo la gara: piano {c.fatti + 1} di "
                         f"{len(c.piani)}", (r.x + 20, r.y + 20), 15, T.TEXT)
            T.bar(surf, (r.x + 20, r.y + 50, r.w - 40, 10), c.fatti, max(1, len(c.piani)),
                  T.ACCENT)
        else:
            self._righe(surf, r, c)
        note = ["Ogni piano e' corso dalla macchina da sola, poi rifatto in "
                f"{ST.PROVE} domeniche con safety car, traffico e gomme che durano piu' o meno.",
                "Il muretto resta libero di anticipare o allungare: per impedirglielo c'e' "
                "PIANO BLOCCATO nel foglio strategia, in gara.",
                f"Cielo: {self.sim.weather.forecast_label()}. Se piove, il piano si straccia."]
        for i, riga in enumerate(note):
            T.text(surf, riga, (44, r.bottom + 12 + i * 20), 13,
                   T.DIM if i < 2 else T.WARN, maxw=w - 90 if i < 1 else w - 320)
        super().draw(surf)

    def _righe(self, surf, r, c) -> None:
        # le colonne, da destra: il pulsante, la domenica storta, quanto vince,
        # quanto costa in media. Quello che resta e' la striscia dei treni
        x_storta, x_vince, x_media = r.right - 124, r.right - 230, r.right - 330
        striscia_w = x_media - 112 - (r.x + 20)
        T.text(surf, "PIANO", (r.x + 20, r.y + 14), 11, T.DIM_2, bold=True)
        for x, lab in ((x_media, "IN MEDIA"), (x_vince, "E' IL MIGLIORE"),
                       (x_storta, "SE VA STORTA")):
            T.text(surf, lab, (x, r.y + 14), 11, T.DIM_2, bold=True, align="right")
        for k, p in enumerate(c.piani):
            y = r.y + 36 + k * self._passo()
            if self._in_uso(p):
                pygame.draw.rect(surf, T.PANEL_3, (r.x + 8, y, r.w - 16, self._passo() - 4),
                                 border_radius=6)
            tagli = [0] + [g for g, _m in p.soste] + [self.sim.laps]
            for a, b, m in zip(tagli, tagli[1:], p.mescole):
                x0 = r.x + 20 + striscia_w * a / self.sim.laps
                x1 = r.x + 20 + striscia_w * b / self.sim.laps
                col = C.COMPOUNDS[m]["colour"]
                pygame.draw.rect(surf, T.mix(col, T.PANEL, 0.35), (x0, y + 5, x1 - x0 - 3, 22),
                                 border_radius=5)
                T.text(surf, f"{C.COMPOUNDS[m]['label'][0]} {b - a}", ((x0 + x1) / 2, y + 8), 12,
                       (12, 14, 18) if sum(col) > 380 else T.WHITE, bold=True, align="center")
            if p.nostro and self._passo() >= 42:
                T.text(surf, "il piano del muretto", (r.x + 22, y + 28), 10, T.DIM_2)
            T.text(surf, "il piu' rapido" if p.medio < 0.05 else f"+{p.medio:.1f} s",
                   (x_media, y + 8), 14, T.GOLD if p.medio < 0.05 else T.TEXT, bold=True,
                   align="right")
            T.text(surf, f"{p.vince * 100:.0f}%", (x_vince, y + 8), 14,
                   T.OK if p.vince >= 0.25 else T.DIM, align="right")
            T.text(surf, f"+{p.peggio:.1f} s", (x_storta, y + 8), 14, T.DIM, align="right")
