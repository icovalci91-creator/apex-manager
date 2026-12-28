"""La guida alla prima stagione, aperta: i passi, il perche', e dove andare."""
from __future__ import annotations

import pygame

from ...core import guida as G
from .. import theme as T
from ..app import Scene
from ..widgets import Button


class GuidaScene(Scene):
    def __init__(self, app, shell):
        super().__init__(app)
        self.shell = shell
        self.build()

    def riposa(self) -> bool:
        return True

    def _misure(self) -> tuple:
        w, h = self.app.screen.get_size()
        larga = min(900, w - 80)
        passo = min(62, (h - 104 - 84) // len(G.PASSI))
        return (w - larga) // 2, 104, larga, passo

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        x, y, larga, passo = self._misure()
        self.widgets = []
        primo = True
        for chiave, _t, _p, pagina, fatto in G.stato(self.app.gs):
            if not fatto:
                b = Button((x + larga - 100, y + (passo - 32) // 2 - 2, 88, 30), "Vai",
                           style="primary" if primo else "normal")
                b.on_click = (lambda p=pagina: self.vai(p))
                self.widgets.append(b)
                primo = False
            y += passo
        self.widgets.append(Button((x, h - 62, 220, 40), "Non mi serve, chiudila",
                                   self.chiudi, "ghost"))
        self.widgets.append(Button((x + larga - 220, h - 62, 220, 40), "Torna al gioco",
                                   self.app.pop, "primary"))

    def on_resize(self) -> None:
        self.build()

    def vai(self, pagina: str) -> None:
        self.app.pop()
        if pagina:
            self.shell.go(pagina)
        else:
            self.shell.goto_weekend()

    def chiudi(self) -> None:
        self.app.gs.guida["chiusa"] = True
        self.app.pop()
        self.shell.build()
        self.app.toast("Guida chiusa. Si riapre dal Menu.")

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.app.pop()
            return
        super().handle(ev)

    def draw(self, surf) -> None:
        w, _h = surf.get_size()
        x, y, larga, passo = self._misure()
        fatti, tot = G.conta(self.app.gs)
        T.text(surf, "La prima stagione, un passo alla volta", (x, 28), 26, T.TEXT, bold=True)
        T.text(surf, f"Fatti {fatti} su {tot}. Si spuntano da soli quando le cose sono fatte.",
               (x, 64), 14, T.DIM)
        for _k, titolo, perche, _pagina, fatto in G.stato(self.app.gs):
            r = pygame.Rect(x, y, larga, passo - 6)
            T.panel(surf, r, T.PANEL if fatto else T.PANEL_2, radius=8, rilievo=False)
            c = (r.x + 24, r.centery)
            if fatto:
                pygame.draw.circle(surf, T.OK, c, 9)
                pygame.draw.lines(surf, T.BG, False, [(c[0] - 4, c[1]), (c[0] - 1, c[1] + 3),
                                                      (c[0] + 4, c[1] - 4)], 2)
            else:
                pygame.draw.circle(surf, T.DIM_2, c, 9, 2)
            T.text(surf, titolo, (r.x + 48, r.y + 6), 15, T.DIM if fatto else T.TEXT, bold=True)
            T.text(surf, perche, (r.x + 48, r.y + 27), 12, T.DIM_2 if fatto else T.DIM,
                   maxw=larga - 170)
            y += passo
        super().draw(surf)
