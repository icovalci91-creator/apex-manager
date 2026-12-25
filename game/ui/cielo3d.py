"""Il cielo della vista 3D realistica, e la luce che se ne ricava.

La foto a 360 gradi (vedi `risorse3d`) si gira fino a portare il sole dove
serve - di fianco al rettilineo, basso quanto basta a fare ombre lunghe - e
sotto l'orizzonte si stende il colore del terreno, che e' quello che la vernice
delle macchine deve riflettere guardando in giu'. La foto "sereno" non si usa:
dentro ha degli alberi veri, alti venti gradi, che dietro alla pista sembrano
montagne. Quelle buone sono le due di solo cielo, "nuvoloso" e "coperto".

Dal cielo esce anche la luce diffusa: per ogni direzione, quanta ne arriva da
tutta la mezza volta che quella direzione vede.
"""
from __future__ import annotations

import math

import numpy as np

from . import risorse3d

_FOTO: dict = {}


def _foto(nome: str):
    """La foto del cielo, esposta sulla sua mediana, e dov'e' il sole (0-1)."""
    if nome not in _FOTO:
        percorso = risorse3d.cartella() / "cieli" / f"{nome}.hdr"
        img = risorse3d.leggi_hdr(percorso)
        h, w = img.shape[:2]
        lum = img[: h // 2].mean(axis=2)
        _, x = np.unravel_index(int(np.argmax(lum)), lum.shape)
        # il disco del sole va via: la sua luce la mette il gioco, e lasciarlo
        # nella foto la conterebbe due volte
        img = np.minimum(img / max(1e-4, float(np.median(lum))), 9.0)
        _FOTO[nome] = (img, (x + 0.5) / w)
    return _FOTO[nome]


def _campiona(img, y, x):
    """Lettura bilineare, girando in orizzontale e fermandosi in verticale."""
    h, w = img.shape[:2]
    y = np.clip(y, 0, h - 1.001)
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    x1 = (x0 + 1) % w
    x0 = x0 % w
    a = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    b = img[y0 + 1][:, x0] * (1 - fx) + img[y0 + 1][:, x1] * fx
    return a * (1 - fy) + b * fy


def giorno(nome: str, azimut: float, suolo, scala: float):
    """Il cielo di giorno con il sole ad `azimut` (radianti dal nord). None se
    la foto non c'e'."""
    try:
        img, u0 = _foto(nome)
    except Exception:
        return None
    h, w = img.shape[:2]
    alto = (0.5 - (np.arange(h) + 0.5) / h) * math.pi
    # il cielo si schiaccia un poco verso l'orizzonte: piu' nuvole lontane,
    # e un sole piu' basso di quello della foto
    vero = (math.pi / 2) * (np.clip(alto, 0.002, None) / (math.pi / 2)) ** 0.72
    u = (np.arange(w) + 0.5) / w - (azimut / (2 * math.pi) + 0.5) + u0
    fuori = _campiona(img, (0.5 - vero / math.pi) * h - 0.5, (u % 1.0) * w - 0.5) * scala
    fuori[alto < 0] = suolo
    return fuori.astype(np.float32)


def _macchie(h: int, w: int, liscio_y: float, liscio_x: float, seme: int):
    """Rumore sfumato che si richiude ai bordi: le nuvole della notte."""
    r = np.fft.rfft2(np.random.default_rng(seme).normal(size=(h, w)))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    r *= np.exp(-2 * math.pi ** 2 * ((fy * liscio_y) ** 2 + (fx * liscio_x) ** 2))
    n = np.fft.irfft2(r, s=(h, w))
    return n / max(1e-9, float(n.std()))


def notte(citta: float):
    """Il cielo di notte: scuro, con il chiarore della citta' verso l'orizzonte."""
    h, w = 512, 1024
    alto = np.clip((0.5 - (np.arange(h) + 0.5) / h) * math.pi, 0, None)
    u = np.arange(w) / w * 2 * math.pi
    fuori = np.ones((h, w, 1)) * np.array((0.010, 0.014, 0.030))
    chiaro = np.exp(-alto * 5.5)[:, None] * (1 + 0.35 * np.sin(u * 2 + 1)
                                             + 0.2 * np.sin(u * 5))[None, :]
    fuori = fuori + chiaro[..., None] * np.array((0.085, 0.066, 0.070)) * citta
    nubi = np.clip(_macchie(h, w, 6, 22, 3) * 0.45 + _macchie(h, w, 2.5, 9, 4) * 0.15 + 0.35,
                   0, 1.6)
    fuori += (nubi * np.exp(-alto * 1.6)[:, None])[..., None] \
        * np.array((0.022, 0.021, 0.028)) * citta
    fuori[alto <= 0] = 0.02
    return fuori.astype(np.float32)


def crepuscolo(azimut: float):
    """Il cielo mezz'ora dopo il tramonto: arancio dove il sole e' andato giu',
    poi rosa, e blu profondo sopra la testa."""
    h, w = 512, 1024
    alto = np.clip((0.5 - (np.arange(h) + 0.5) / h) * math.pi, 0, None)[:, None]
    u = ((np.arange(w) + 0.5) / w - 0.5) * 2 * math.pi
    verso = (0.5 + 0.5 * np.cos(u - azimut))[None, :]       # 1 dalla parte del sole
    blu = np.array((0.030, 0.055, 0.140))
    fuori = np.ones((h, w, 1)) * blu * (0.75 + 0.6 * np.exp(-alto * 1.8))[..., None]
    fuori += (np.exp(-alto * 3.2) * (0.25 + 0.75 * verso))[..., None] \
        * np.array((0.200, 0.095, 0.110))
    fuori += (np.exp(-alto * 8.0) * verso ** 3)[..., None] * np.array((1.150, 0.430, 0.090))
    # nuvole a strisce, accese da sotto
    nubi = np.clip(_macchie(h, w, 4, 40, 8) * 0.5 + _macchie(h, w, 2, 14, 9) * 0.2 - 0.25, 0, 1)
    nubi = nubi * np.exp(-((alto - 0.28) / 0.22) ** 2)
    fuori += nubi[..., None] * (np.array((0.420, 0.150, 0.100)) * verso[..., None] ** 2
                                + np.array((0.020, 0.018, 0.035)))
    fuori[alto[:, 0] <= 0] = 0.03
    return fuori.astype(np.float32)


def diffusa(cielo):
    """La luce diffusa per ogni direzione, su una mappa piccola (32 x 64)."""
    h, w = 32, 64
    piccolo = cielo.reshape(h, cielo.shape[0] // h, w, cielo.shape[1] // w, 3).mean(axis=(1, 3))
    v = (np.arange(h) + 0.5) / h * math.pi
    u = ((np.arange(w) + 0.5) / w - 0.5) * 2 * math.pi
    uno = np.ones(w)
    d = np.stack([np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), uno),
                  -np.outer(np.sin(v), np.cos(u))], axis=-1).reshape(-1, 3)
    peso = np.outer(np.sin(v), uno).ravel() * (math.pi / h) * (2 * math.pi / w)
    k = np.clip(d @ d.T, 0, None) * peso[None] / math.pi
    return (k @ piccolo.reshape(-1, 3)).reshape(h, w, 3).astype(np.float32)
