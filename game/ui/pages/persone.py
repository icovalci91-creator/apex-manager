"""I pezzi di disegno che le pagine delle persone hanno in comune."""
from __future__ import annotations

import pygame

from .. import theme as T

MOTORE = (0, 200, 255)
TELAIO = (245, 166, 35)


def colore_intesa(v: float) -> tuple:
    return T.OK if v >= 62 else T.WARN if v >= 44 else T.BAD


def altezza_citazione(frase: str, w: int) -> int:
    return 34 + len(T.wrap(frase, 13, w - 30)) * T.line_h(13) + 10


def citazione(surf, x: int, y: int, w: int, nome: str, ruolo: str, frase: str,
              colore, virgolette: bool = True) -> int:
    """Una persona che parla: il nome nel suo colore, e quello che dice. Torna
    quanto e' alta."""
    if virgolette:
        frase = f'"{frase}"'
    h = altezza_citazione(frase, w)
    r = pygame.Rect(int(x), int(y), int(w), int(h))
    T.panel(surf, r, T.PANEL_2, radius=8, rilievo=False)
    pygame.draw.rect(surf, colore, (r.x + 1, r.y + 9, 3, r.h - 18), border_radius=2)
    T.text(surf, nome + (f"  \u00b7  {ruolo.lower()}" if ruolo else ""), (r.x + 15, r.y + 9), 13,
           colore, bold=True, maxw=r.w - 30)
    T.paragraph(surf, frase, (r.x + 15, r.y + 30), 13, T.TEXT, r.w - 30)
    return h


def etichette(surf, x: int, y: int, voci, maxw: int = 9999) -> int:
    """Una fila di pillole colorate: (testo, colore). Torna quanto e' larga."""
    x0 = x
    for testo, col in voci:
        w = T.width(testo, 11, True) + 18
        if x + w - x0 > maxw:
            break
        r = pygame.Rect(int(x), int(y), int(w), 21)
        T.panel(surf, r, T.mix(T.PANEL, col, 0.22), radius=7, rilievo=False,
                border=T.mix(T.PANEL, col, 0.75))
        T.text(surf, testo, (r.x + 9, r.y + 4), 11, T.mix(col, T.WHITE, 0.25), bold=True)
        x += w + 6
    return int(x - x0)


def riga(surf, r, y: int, chiave: str, valore: str, colore=T.TEXT) -> int:
    """Chiave a sinistra, valore a destra: se non ci sta va a capo sotto."""
    spazio = r.w - 32 - T.width(chiave, 13) - 14
    T.text(surf, chiave, (r.x + 16, y), 13, T.DIM)
    if T.width(valore, 13, True) <= spazio:
        T.text(surf, valore, (r.right - 16, y), 13, colore, bold=True, align="right")
        return 25
    righe = T.wrap(valore, 13, r.w - 32, True)
    for i, t in enumerate(righe):
        T.text(surf, t, (r.right - 16, y + 18 + i * 17), 13, colore, bold=True, align="right")
    return 25 + 17 * len(righe)
