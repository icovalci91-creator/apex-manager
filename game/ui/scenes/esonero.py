"""Il proprietario ti ha mandato via: si sceglie da chi andare."""
from __future__ import annotations

import pygame

from ...core import ruoli
from .. import theme as T
from ..app import Scene
from ..widgets import Button


class EsoneroScene(Scene):
    def riposa(self) -> bool:
        return True

    def __init__(self, app):
        super().__init__(app)
        self.gs = app.gs
        self.vecchia = self.gs.player
        self.offerte = ruoli.offerte(self.gs)
        self.build()

    def _carte(self) -> list:
        w, h = self.app.screen.get_size()
        n = len(self.offerte)
        cw = min(340, (w - 80 - 20 * (n - 1)) // max(1, n))
        x0 = (w - n * cw - 20 * (n - 1)) // 2
        return [pygame.Rect(x0 + i * (cw + 20), 250, cw, min(300, h - 340)) for i in range(n)]

    def build(self) -> None:
        self.widgets = []
        for t, r in zip(self.offerte, self._carte()):
            self.widgets.append(Button((r.x + 16, r.bottom - 58, r.w - 32, 42),
                                       "Accetta", lambda t=t: self.scegli(t), "primary"))

    def on_resize(self) -> None:
        self.build()

    def scegli(self, t) -> None:
        self.app.toast(ruoli.cambia_squadra(self.gs, t.id))
        self.app.weekend = None
        self.app.pop()
        from .shell import GameShell
        self.app.replace(GameShell(self.app))
        self.app.autosalva(silenzioso=True)

    def draw(self, surf) -> None:
        w, _h = surf.get_size()
        T.text(surf, "SEI STATO ESONERATO", (w // 2, 60), 34, T.TEXT, bold=True, align="center")
        a = ruoli.accordo(self.gs)
        testo = (f"La {self.vecchia.name} ti aveva chiesto di arrivare "
                 f"{ruoli.frase_obiettivo(a['obiettivo'])}. Il proprietario ha perso la fiducia e "
                 f"ha scelto un altro. Pero' il telefono ha squillato: qualcuno ti vuole.")
        for i, riga in enumerate(T.wrap(testo, 15, min(760, w - 120))):
            T.text(surf, riga, (w // 2, 120 + i * 22), 15, T.DIM, align="center")
        for t, r in zip(self.offerte, self._carte()):
            col = T.hex_rgb(t.colour)
            T.panel(surf, r, T.PANEL_2, radius=10, border=T.mix(T.LINE, col, 0.6))
            pygame.draw.rect(surf, col, (r.x, r.y, r.w, 5), border_top_left_radius=10,
                             border_top_right_radius=10)
            T.text(surf, t.name, (r.x + 16, r.y + 20), 18, T.TEXT, bold=True, maxw=r.w - 32)
            y = r.y + 56
            motore = self.gs.engine_makers.get(t.engine, {}).get("name", "?")
            for k, v in (("Costruttori", f"{self.gs.position_of(t.id)}o posto"),
                         ("Reputazione", f"{t.reputation:.0f}"),
                         ("Motore", motore + (" in casa" if t.works else "")),
                         ("Ti chiedono", ruoli.frase_obiettivo(
                             ruoli.obiettivo_giusto(self.gs, t)))):
                T.text(surf, k, (r.x + 16, y), 13, T.DIM)
                T.text(surf, v, (r.right - 16, y), 13, T.TEXT, bold=True, align="right",
                       maxw=r.w - 130)
                y += 26
        super().draw(surf)
