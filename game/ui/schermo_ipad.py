"""Lo schermo dell'iPad, alla sua risoluzione vera.

iOS ragiona in "punti": un iPad Air da 11 pollici e' largo 1180 punti e 2360
pixel. `pygame.display.set_mode` apre una superficie in punti e lascia che sia
iOS a ingrandirla, sfocando le scritte. `pygame.Window` sa invece chiedere i
pixel veri, e la `Tela` di `hd` ci disegna sopra alla scala giusta.

I tocchi restano in punti: `densita` e' quanti pixel fa un punto.
"""
from __future__ import annotations

import os

import pygame


class Schermo:
    def __init__(self, titolo: str):
        # solo in orizzontale, da tutti e due i lati
        os.environ.setdefault("SDL_IOS_ORIENTATIONS", "LandscapeLeft LandscapeRight")
        misura = pygame.display.get_desktop_sizes()[0]
        self.finestra = pygame.Window(titolo, (max(misura), min(misura)),
                                      fullscreen_desktop=True, allow_high_dpi=True)
        self.superficie = self.finestra.get_surface()

    @property
    def densita(self) -> float:
        return self.superficie.get_width() / max(1, self.finestra.size[0])

    def aggiorna(self) -> None:
        """Dopo un cambio di misura la superficie di prima non vale piu'."""
        self.superficie = self.finestra.get_surface()

    def mostra(self) -> None:
        self.finestra.flip()
