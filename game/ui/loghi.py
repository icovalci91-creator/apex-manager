"""I marchi degli sponsor: il disegno vero, quando c'e'.

Ogni marchio ha due file in `assets/loghi/`: `<id>.png`, coi suoi colori, e
`<id>_tinta.png`, che e' solo la forma. Sulle macchine vere si fa lo stesso: il
logo a colori sta dove il fondo lo fa leggere, se no si passa alla versione
bianca o nera. Le targhe - la conchiglia, il mattoncino, il rombo - il loro
fondo se lo portano dietro, e restano a colori dappertutto.

Chi non ha il disegno torna a essere una scritta: ci pensa chi chiama.
"""
from __future__ import annotations

import numpy as np
import pygame

from .. import config as C
from . import theme as T

CARTELLA = C.ROOT / "assets" / "loghi"
TARGHE = {"shell", "hp", "lenovo", "lego", "salesforce", "dhl", "eni", "gulf", "martini",
          "barilla", "liquimoly", "beta", "mapei", "rauch", "dow", "tagheuer", "mercadolibre",
          "axa", "chevron", "converse", "dewalt", "fanta", "gopro", "henkel", "hilti", "illy",
          "kfc", "lipton", "miro", "philips", "redbull", "redbulltoro",
          "stanley", "uniqlo", "zeiss"}
LEGGIBILE = 2.6           # contrasto sotto al quale un colore si perde nel fondo
_CACHE: dict = {}
TENUTI = 150              # disegni aperti insieme: tutti quanti peserebbero trecento MB


def _metti_via(k, v):
    """In cache, buttando i piu' vecchi quando sono troppi."""
    while len(_CACHE) >= TENUTI:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[k] = v
    return v


def chiave(s) -> str:
    """Il nome del file: l'id dello sponsor, o la scritta ridotta alle lettere."""
    if isinstance(s, dict):
        s = s.get("id") or s.get("scritta") or s.get("name") or ""
    return "".join(c for c in str(s).lower() if c.isascii() and c.isalnum())


def _carica(nome: str):
    if nome not in _CACHE:
        img = None
        f = CARTELLA / f"{nome}.png"
        try:
            if nome and f.is_file():
                img = pygame.image.load(str(f))
                img = pygame.image.frombytes(pygame.image.tobytes(img, "RGBA"), img.get_size(), "RGBA")
        except Exception:                    # un file rovinato vale come uno che manca
            img = None
        return _metti_via(nome, img)
    return _CACHE[nome]


def c_e(s) -> bool:
    return _carica(chiave(s)) is not None


def _forma(nome: str):
    """La sola forma, come opacita' da 0 a 255. Senza il file a parte si prende
    quella del logo a colori."""
    k = (nome, "forma")
    if k not in _CACHE:
        img = _carica(nome)
        a = np.frombuffer(pygame.image.tobytes(img, "RGBA"), np.uint8)[3::4]
        misura = img.get_size()
        f = CARTELLA / f"{nome}_tinta.png"
        try:
            if f.is_file():
                t = pygame.image.load(str(f))
                a = np.frombuffer(pygame.image.tobytes(t, "RGB"), np.uint8)[::3]
                misura = t.get_size()
        except Exception:
            pass
        return _metti_via(k, (a.copy(), misura))
    return _CACHE[k]


def _tinta(nome: str, colore):
    k = (nome, tuple(colore[:3]))
    if k not in _CACHE:
        a, misura = _forma(nome)
        b = np.empty((len(a), 4), np.uint8)
        b[:, :3] = colore[:3]
        b[:, 3] = a
        return _metti_via(k, pygame.image.frombytes(b.tobytes(), misura, "RGBA"))
    return _CACHE[k]


def _luce(rgb):
    """La luminanza di ogni punto, come `theme._luminanza`."""
    x = rgb.astype("f4") / 255.0
    x = np.where(x <= 0.03928, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return x @ np.array([0.2126, 0.7152, 0.0722], "f4")


def _si_legge(img, sotto) -> float:
    """Quanta parte del disegno stacca da quello che ha sotto, punto per punto:
    una livrea cambia tinta a meta' di una scritta, e la media non lo dice."""
    p = pygame.transform.smoothscale(img, sotto.get_size())
    q = np.frombuffer(pygame.image.tobytes(p, "RGBA"), np.uint8).reshape(-1, 4)
    f = np.frombuffer(pygame.image.tobytes(sotto, "RGB"), np.uint8).reshape(-1, 3)
    pieni = q[:, 3] > 120
    if not pieni.any():
        return 0.0
    a, b = _luce(q[pieni, :3]), _luce(f[pieni])
    return float(((np.maximum(a, b) + .05) / (np.minimum(a, b) + .05) >= LEGGIBILE).mean())


def scegli(s, sotto):
    """Il disegno giusto per il pezzo di tela `sotto`: a colori se si legge quasi
    tutto, se no nella tinta che si legge di piu'."""
    nome = chiave(s)
    img = _carica(nome)
    if img is None or nome in TARGHE or _si_legge(img, sotto) >= 0.80:
        return img
    return max((_tinta(nome, c) for c in ((245, 245, 245), (15, 15, 18))),
               key=lambda i: _si_legge(i, sotto))


def metti(tela, s, box, sborda: float = 1.0) -> bool:
    """Il logo dentro al riquadro, il piu' grande possibile. `sborda` lascia ai
    segni compatti, tondi o quadrati, un po' d'altezza in piu': in una striscia
    larga e bassa se no sparirebbero. Falso se il disegno non c'e'."""
    box = pygame.Rect(box)
    if box.w < 4 or box.h < 4:
        return False
    img = _carica(chiave(s))
    if img is None:
        return False
    w, h = img.get_size()
    alto = box.h * (sborda if w < 2.2 * h else 1.0)
    z = min(box.w / w, alto / h)
    r = pygame.Rect(0, 0, max(1, int(w * z)), max(1, int(h * z)))
    r.center = box.center
    # quello che c'e' sotto, in piccolo: basta per decidere
    dove = r.clip(tela.get_rect())
    if not dove.w or not dove.h:
        return True
    sotto = pygame.transform.scale(tela.subsurface(dove), (64, max(8, min(64, 64 * r.h // r.w))))
    tela.blit(pygame.transform.smoothscale(scegli(s, sotto), r.size), r)
    return True


def targhetta(surf, s, r, raggio: int = 5) -> bool:
    """Il logo a colori su una targhetta chiara, per gli elenchi delle pagine."""
    if not c_e(s):
        return False
    r = pygame.Rect(r)
    pygame.draw.rect(surf, (244, 245, 247), r, border_radius=raggio)
    return metti(surf, s, r.inflate(-10, -8))
