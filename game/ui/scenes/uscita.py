"""La domanda che si fa quando si chiude la finestra a partita aperta."""
from __future__ import annotations

import pygame

from ... import storage
from .. import theme as T
from ..app import Scene
from ..widgets import Button


class UscitaScene(Scene):
    """Salvare, uscire lo stesso, o tornare a giocare."""

    def riposa(self) -> bool:
        return True

    def __init__(self, app):
        super().__init__(app)
        self.build()

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        x, y = w // 2 - 200, h // 2 - 40
        self.widgets = [
            Button((x, y, 400, 48), "Salva ed esci", self.salva, "primary"),
            Button((x, y + 58, 400, 44), "Esci senza salvare", self.esci, "danger"),
            Button((x, y + 112, 400, 44), "Torna alla partita", self.app.pop, "ghost"),
        ]

    def on_resize(self) -> None:
        self.build()

    def salva(self) -> None:
        gs = self.app.gs
        try:
            storage.write_save(storage.nome_di(gs), gs.to_dict())
        except Exception as exc:
            self.app.toast(f"Salvataggio non riuscito: {exc}")
            return
        self.esci()

    def esci(self) -> None:
        self.app.running = False

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.app.pop()
            return
        super().handle(ev)

    def draw(self, surf) -> None:
        w, h = surf.get_size()
        T.text(surf, "USCIRE DAL GIOCO?", (w // 2, h // 2 - 150), 36, T.TEXT, bold=True,
               align="center")
        T.text(surf, "Una gara lasciata a meta' riparte dalla griglia.",
               (w // 2, h // 2 - 90), 15, T.DIM, align="center")
        super().draw(surf)
