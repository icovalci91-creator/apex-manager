"""Pagina Livrea: la macchina di quest'anno, e come la si vuole dipinta.

Ogni inverno arriva un ritocco da solo. Chi vuole altro lo sceglie qui fino
alla prima gara, guardando la macchina girare: si cambia e si torna indietro
quante volte si vuole.
"""
from __future__ import annotations

import pygame

from ...core import livrea as L
from .. import officina3d, theme as T
from ..scenes.shell import Page
from ..widgets import Button
from .riquadro3d import Riquadro3D


class LivreaPage(Riquadro3D, Page):

    def __init__(self, shell):
        super().__init__(shell)
        self.giro = 0
        self.prepara_3d()

    def refresh(self) -> None:
        self.build()

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        w = min(360, int(r.w * 0.34))
        alto = max(r.h, 470)
        self.riq3d = pygame.Rect(r.x, r.y, r.w - w - 14, alto)
        self.lato = pygame.Rect(r.right - w, r.y, w, alto)
        ok = L.si_cambia(self.gs)[0]
        ora = L.di(self.team).get("scelta", "")
        y = self.lato.y + 104
        for k, nome, _ in L.SCELTE:
            b = Button((self.lato.x + 16, y, w - 32, 34), nome, lambda k=k: self._scegli(k, 0))
            b.active, b.enabled = k == ora, ok
            self.widgets.append(b)
            y += 70
        b = Button((self.lato.x + 16, y + 4, w - 32, 36), "Un'altra idea", self._altra, "primary")
        b.enabled = ok and ora in ("evoluzione", "rottura", "omaggio")
        self.widgets.append(b)
        self.content_h = alto + 8

    def _scegli(self, k: str, giro: int) -> None:
        self.giro = giro
        ok, msg = L.scegli(self.gs, self.team, k, giro)
        if not ok:
            self.app.toast(msg)
        self.build()

    def _altra(self) -> None:
        self._scegli(L.di(self.team).get("scelta") or "evoluzione", self.giro + 1)

    def draw(self, surf) -> None:
        team, q, c = self.team, self.riq3d, self.lato
        sguardo = dict(officina3d.SGUARDO_AUTO)
        sguardo["lontano"] *= max(1.0, min(1.25, (820.0 / max(1, q.w)) ** 0.5))
        self._disegna_3d(surf, ("livrea", team.id), lambda: officina3d.scena_auto(
            team.id, {}, "", False, T.ACCENT), sguardo)
        T.text(surf, "Trascina per girarle attorno", (q.x + 16, q.y + 10), 12, T.DIM_2,
               maxw=q.w - 32)
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        x, w = c.x + 16, c.w - 32
        T.text(surf, f"LIVREA {self.gs.season}", (x, c.y + 12), 12, T.DIM_2, bold=True)
        T.text(surf, L.descrivi(team), (x, c.y + 32), 18, T.WHITE, bold=True, maxw=w)
        ok, why = L.si_cambia(self.gs)
        T.paragraph(surf, "Si cambia fino alla prima gara, e si torna indietro quanto si vuole."
                    if ok else why, (x, c.y + 60), 12, T.DIM if ok else T.WARN, w)
        y = c.y + 104
        for _k, _n, frase in L.SCELTE:
            T.paragraph(surf, frase, (x, y + 37), 11, T.DIM, w)
            y += 70
        super().draw(surf)
