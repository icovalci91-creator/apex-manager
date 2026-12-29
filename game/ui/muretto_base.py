"""Quello che i tre muretti hanno in comune: pannelli, tasti e grafici.

Formula 1, Formula E ed endurance hanno ognuna la sua schermata del weekend,
perche' ognuna si decide su una cosa diversa: la sosta e i distacchi, l'energia,
gli stint. I materiali pero' sono gli stessi - una lastra con la sua ombra, un
tasto che si accende, una barra - e cambiano solo le tinte e la forma, che stanno
in un `Tema`. Cosi' una correzione fatta qui vale per tutte e tre.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import pygame

from .. import config as C
from . import fx, hd
from . import theme as T
from .widgets import _PREMUTI, Button, tocco

VIOLA = (183, 96, 255)
BIANCO = (255, 255, 255)
NERO = (10, 10, 14)
# viola il migliore di tutti, verde il proprio migliore, giallo tutto il resto
SETTORE = {"viola": VIOLA, "verde": (53, 196, 106), "giallo": (245, 196, 80)}


@dataclass(frozen=True)
class Tema:
    """Le tinte e la forma di una categoria."""
    fondo: tuple
    pan: tuple                    # la lastra di un pannello
    pan2: tuple                   # un tasto spento, il binario di una barra
    filo: tuple                   # i bordi
    accento: tuple                # quello che e' acceso
    dim: tuple = (160, 166, 184)
    dim2: tuple = (124, 129, 148)
    raggio: int = 5
    taglio: int = 0               # l'angolo smussato della Formula E, in punti


# ---------------------------------------------------------------- le lastre
_LASTRE: dict = {}


def _sagoma(r: pygame.Rect, tema: Tema) -> list | None:
    """I vertici della lastra con due angoli tagliati, o None se e' tonda."""
    k = min(tema.taglio, r.w // 3, r.h // 3)
    if k <= 0:
        return None
    return [(r.x, r.y), (r.right - k, r.y), (r.right, r.y + k), (r.right, r.bottom),
            (r.x + k, r.bottom), (r.x, r.bottom - k)]


def lastra(surf, rect, tema: Tema, colore=None, tinta=None, bordo=None, ombra: bool = True,
           forza: float = 0.30) -> pygame.Rect:
    """Una lastra di vetro scuro: piu' chiara in alto, col filo di luce sul bordo.

    Con `tinta` il colore della squadra entra da sinistra e sfuma. L'immagine si
    fa una volta per misura e colore e poi si riusa: la schermata la incolla a
    ogni fotogramma, e rifarla costerebbe piu' di tutto il resto.
    """
    r = pygame.Rect(rect)
    if r.w <= 2 or r.h <= 2:
        return r
    colore = tuple(colore or tema.pan)
    bordo = tuple(bordo or tema.filo)
    if ombra and r.w >= 60 and r.h >= 40:
        fx.proietta(surf, r, 6, 10, 4, 120)
    scala = surf.S if hd.attiva(surf) else 1.0
    chiave = (r.w, r.h, colore, tinta, bordo, tema.raggio, tema.taglio, round(forza, 2), scala)
    img = _LASTRE.get(chiave)
    if img is None:
        if len(_LASTRE) > 300:
            _LASTRE.clear()
        img = hd.nitida(surf, r.size,
                        lambda s: _dipingi(s, r.size, tema, colore, tinta, bordo, forza))
        _LASTRE[chiave] = img
    surf.blit(img, r.topleft)
    return r


def _dipingi(s, misura: tuple, tema: Tema, colore, tinta, bordo, forza: float) -> None:
    w, h = misura
    tutta = pygame.Rect(0, 0, w, h)
    punti = _sagoma(tutta, tema)

    def forma(su, col, spessore=0):
        if punti:
            # il contorno sta dentro di mezzo punto, se no la tela lo taglia
            dentro = [(min(x, w - 1), min(y, h - 1)) for x, y in punti]
            pygame.draw.polygon(su, col, dentro if spessore else punti, spessore)
        else:
            pygame.draw.rect(su, col, tutta, spessore, border_radius=tema.raggio)
    chiaro = T.mix(colore, BIANCO, 0.055)
    scuro = T.mix(colore, (0, 0, 0), 0.16)
    for y in range(h):
        pygame.draw.rect(s, T.mix(chiaro, scuro, y / max(1, h - 1)), (0, y, w, 1))
    if tinta:
        velo = hd.Tela((w, h), s.S, pygame.SRCALPHA)
        larga = int(w * 0.75)
        for x in range(larga):
            a = int(255 * forza * (1.0 - x / larga) ** 1.5)
            pygame.draw.rect(velo, (*tinta[:3], a), (x, 0, 1, h))
        s.blit(velo, (0, 0))
    maschera = hd.Tela((w, h), s.S, pygame.SRCALPHA)
    forma(maschera, (255, 255, 255, 255))
    s.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    forma(s, bordo, 1)
    # il filo di luce in alto: e' quello che fa sembrare la lastra di vetro
    fine = w - (tema.taglio or tema.raggio) - 1
    pygame.draw.line(s, T.mix(bordo, BIANCO, 0.22), (tema.raggio, 0), (fine, 0))


def pannello(surf, rect, tema: Tema, titolo: str = "", nota: str = "", **come) -> pygame.Rect:
    """Una lastra con la sua intestazione. Restituisce lo spazio che resta."""
    r = lastra(surf, rect, tema, **come)
    if not titolo:
        return r
    pygame.draw.rect(surf, tema.accento, (r.x + 1, r.y + 9, 3, 12))
    T.text(surf, titolo, (r.x + 11, r.y + 6), 12, BIANCO, bold=True)
    libero = r.w - 30 - T.width(titolo, 12, bold=True)
    if nota and libero > 40:
        T.text(surf, nota, (r.right - 10, r.y + 7), 11, tema.dim2, align="right", maxw=libero)
    return pygame.Rect(r.x, r.y + 28, r.w, r.h - 28)


# ------------------------------------------------- i pannelli che cambiano piano
class Vetrina:
    """I pannelli di analisi, ridisegnati qualche volta al secondo.

    Un grafico dei distacchi cambia una volta al giro: rifarlo sessanta volte al
    secondo scaldava il portatile per niente. Qui il pannello si dipinge su una
    tela sua e la schermata la incolla.
    """

    def __init__(self):
        self.tele: dict = {}

    def mostra(self, surf, nome: str, rect, disegna, ogni: float = 0.25) -> None:
        r = pygame.Rect(rect)
        if r.w <= 2 or r.h <= 2:
            return
        fx.proietta(surf, r, 6, 10, 4, 120)
        scala = surf.S if hd.attiva(surf) else 1.0
        ora = time.perf_counter()
        voce = self.tele.get(nome)
        if voce is None or voce[1] != (r.w, r.h, scala) or ora - voce[2] >= ogni:
            tela = (hd.Tela(r.size, scala, pygame.SRCALPHA) if hd.attiva(surf)
                    else pygame.Surface(r.size, pygame.SRCALPHA))
            disegna(tela, pygame.Rect(0, 0, r.w, r.h))
            voce = self.tele[nome] = (tela, (r.w, r.h, scala), ora)
        surf.blit(voce[0], r.topleft)


# ---------------------------------------------------------------- i tasti
class Tasto(Button):
    """Un tasto del muretto: piccolo, con la parola intera, e acceso si vede.

    Il comportamento e' quello di ogni altro pulsante del gioco; cambia come si
    disegna, perche' qui i tasti sono trenta per volta e le pillole grandi delle
    pagine non ci starebbero. `forte` e' per quelli che fanno succedere qualcosa
    (ai box, la risposta alla radio): sono sempre del loro colore.
    """

    def __init__(self, rect, label, on_click=None, tema: Tema | None = None, attivo=False,
                 acceso=True, forte=None, gomma: str = "", tip=""):
        super().__init__(rect, label, on_click, "tab", tip=tip)
        self.tema = tema
        self.active = bool(attivo)
        self.enabled = bool(acceso)
        self.forte = forte
        self.gomma = gomma

    def draw(self, surf) -> None:
        if not self.visible:
            return
        r, tema = self.rect, self.tema
        sopra = self.enabled and (self.hover or tocco(r).collidepoint(pygame.mouse.get_pos()))
        h = fx.verso(("m",) + self._chiave(), 1.0 if sopra else 0.0, 14.0)
        pieno = self.forte or (tema.accento if self.active else None)
        if pieno and self.enabled:
            fondo = T.mix(pieno, BIANCO, 0.16 * h)
            scritta = NERO if T._luminanza(pieno) > 0.30 else BIANCO
            bordo = T.mix(pieno, BIANCO, 0.35)
        elif self.active:
            # spento ma scelto: chi ha delegato vede cosa ha scelto il muretto
            fondo, scritta = T.mix(tema.pan2, tema.accento, 0.40), T.mix(tema.dim, BIANCO, 0.4)
            bordo = T.mix(tema.filo, tema.accento, 0.5)
        elif self.enabled:
            fondo = T.mix(tema.pan2, tema.filo, 0.75 * h)
            scritta, bordo = T.mix((205, 210, 222), BIANCO, h), T.mix(tema.filo, BIANCO, 0.3 * h)
        else:
            fondo, scritta, bordo = T.mix(tema.pan, tema.pan2, 0.45), tema.dim2, tema.pan2
        piccolo = _tema_tasto(tema, r.h)
        if pieno and self.enabled and not fx.LEGGERO:
            fx.splendi(surf, r.center, int(max(r.w * 0.6, r.h)), pieno, 0.10 + 0.14 * h)
        lastra(surf, r, piccolo, colore=fondo, bordo=bordo, ombra=False)
        premuto = _PREMUTI.get(self._chiave())
        if premuto is not None:
            q = (fx.ora() - premuto[0]) / 0.35
            if q >= 1.0:
                _PREMUTI.pop(self._chiave(), None)
            else:
                fx.splendi(surf, r.center, int(r.w * (0.4 + q)), BIANCO, 0.35 * (1.0 - q))
        x = r.centerx
        if self.gomma:
            gomma(surf, (r.centerx if not self.label else r.x + 14, r.centery), self.gomma,
                  max(7, min(8, r.h // 2 - 2)), spenta=not self.enabled)
            x = r.centerx + 9
        if self.label:
            corpo = 13 if r.h >= 28 else (12 if r.h >= 22 else 11)
            spazio = r.w - (30 if self.gomma else 6)
            while corpo > 9 and T.width(self.label, corpo, bold=True) > spazio:
                corpo -= 1
            f = T.font(corpo, True)
            img = T.render(T.ellipsize(self.label, f, spazio), corpo, scritta, True, per=surf)
            surf.blit(img, img.get_rect(center=(x, r.centery)))


def vesti(scena, da: int, tema: Tema) -> None:
    """Mette il vestito del muretto ai pulsanti normali aggiunti da `da` in poi:
    i tasti della vista e il foglio strategia li costruisce qualcun altro."""
    for k in range(da, len(scena.widgets)):
        b = scena.widgets[k]
        if type(b) is Button:
            t = Tasto(b.rect, b.label, b.on_click, tema, b.active, b.enabled,
                      forte=T.ACCENT if b.style == "primary" else None, tip=b.tip)
            scena.widgets[k] = t


_TASTI: dict = {}


def _tema_tasto(tema: Tema, alto: int) -> Tema:
    """Le stesse tinte, con l'angolo in proporzione a un tasto."""
    t = _TASTI.get((tema, alto))
    if t is None:
        t = Tema(tema.fondo, tema.pan, tema.pan2, tema.filo, tema.accento, tema.dim, tema.dim2,
                 min(tema.raggio, alto // 2), min(tema.taglio, alto // 4))
        _TASTI[(tema, alto)] = t
    return t


def fila(scena, rect, tema: Tema, voci, acceso: bool = True, stacco: int = 3) -> None:
    """Una riga di tasti larghi uguali. Ogni voce: (scritta, scelta, azione, aiuto)."""
    r = pygame.Rect(rect)
    largo = (r.w - stacco * (len(voci) - 1)) / max(1, len(voci))
    for k, (scritta, scelta, azione, aiuto) in enumerate(voci):
        x0 = round(r.x + k * (largo + stacco))
        x1 = round(r.x + k * (largo + stacco) + largo)
        scena.widgets.append(Tasto((x0, r.y, x1 - x0, r.h), scritta, azione, tema, scelta,
                                   acceso, tip=aiuto))


def in_riga(scena, x: int, y: int, h: int, tema: Tema, voci, destra: int = 0) -> int:
    """I comandi in fondo allo schermo, uno dopo l'altro, larghi quanto serve.

    Se non ci stanno si stringono tutti insieme, invece di uscire dal bordo.
    Ogni voce: (scritta, azione, scelta, acceso, aiuto).
    """
    larghe = [T.width(v[0], 13, bold=True) + 26 for v in voci]
    spazio = destra - x - 6 * (len(voci) - 1) if destra else 0
    if destra and sum(larghe) > spazio > 0:
        larghe = [w * spazio / sum(larghe) for w in larghe]
    for (scritta, azione, scelta, acceso, aiuto), w in zip(voci, larghe):
        scena.widgets.append(Tasto((round(x), y, int(w), h), scritta, azione, tema, scelta,
                                   acceso, tip=aiuto))
        x += w + 6
    return round(x)


def velocita(scena, x: int, y: int, h: int, tema: Tema, scritte) -> int:
    """I tasti del tempo: fermo, dal vivo, e quanto in fretta."""
    for i, s in enumerate(scritte):
        scena.widgets.append(Tasto((x + i * 50, y, 46, h), s, (lambda k=i: scena.set_speed(k)),
                                   tema, i == scena.speed_idx))
    return x + 50 * len(scritte) + 8


# ---------------------------------------------------------------- i segni
def gomma(surf, centro, mescola: str, raggio: int = 6, spenta: bool = False) -> None:
    """Il cerchio della mescola. Da otto punti in su c'e' anche la lettera."""
    meta = C.COMPOUNDS.get(mescola) or C.COMPOUNDS["medium"]
    col = meta["colour"]
    if spenta:
        col = T.mix(col, (40, 42, 52), 0.55)
    centro = (int(centro[0]), int(centro[1]))
    pygame.draw.circle(surf, NERO, centro, raggio + 1)
    pygame.draw.circle(surf, col, centro, raggio, 2)
    if raggio >= 7:
        T.text(surf, meta["label"][0].upper(), (centro[0], centro[1] - 7), 10,
               (150, 154, 168) if spenta else BIANCO, bold=True, align="center")


def posto(surf, r, scritta: str, colore) -> None:
    """Il blocco della posizione, nel colore della macchina."""
    r = pygame.Rect(r)
    T.panel(surf, r, colore, radius=3, rilievo=False)
    T.text(surf, scritta, (r.centerx, r.centery - 14), 20,
           NERO if T._luminanza(colore) > 0.42 else BIANCO, bold=True, align="center")


def livello(q: float, alto: float = 0.45, basso: float = 0.2) -> tuple:
    return T.OK if q > alto else (T.WARN if q > basso else T.BAD)


def etichetta(surf, x: int, y: int, testo: str, colore, destra: bool = False) -> int:
    """Una targhetta piena. Restituisce quanto e' larga."""
    w = T.width(testo, 11, bold=True) + 12
    if destra:
        x -= w
    pygame.draw.rect(surf, colore, (x, y, w, 17), border_radius=3)
    T.text(surf, testo, (x + w // 2, y + 2), 11, NERO if T._luminanza(colore) > 0.22 else BIANCO,
           bold=True, align="center")
    return w


def tratteggio(surf, colore, a, b, passo: int = 5, spesso: int = 1) -> None:
    lunga = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(lunga / passo))
    for k in range(0, n, 2):
        q0, q1 = k / n, min(1.0, (k + 1) / n)
        pygame.draw.line(surf, colore, (a[0] + (b[0] - a[0]) * q0, a[1] + (b[1] - a[1]) * q0),
                         (a[0] + (b[0] - a[0]) * q1, a[1] + (b[1] - a[1]) * q1), spesso)


# ---------------------------------------------------------------- i grafici
def passo_tacche(ampiezza: float, quante: int = 5) -> float:
    """Ogni quanto mettere una tacca, con numeri tondi."""
    for q in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500):
        if ampiezza / q <= quante:
            return q
    return max(1.0, ampiezza / quante)


def curva(surf, colore, punti: list, spesso: int = 2) -> None:
    """Una linea coi bordi morbidi: quella spessa di pygame ha i gradini."""
    if len(punti) < 2:
        if punti:
            pygame.draw.circle(surf, colore, punti[0], spesso)
        return
    pygame.draw.lines(surf, colore, False, punti, spesso)
    pygame.draw.aalines(surf, colore, False, punti)
    if spesso >= 2:
        pygame.draw.aalines(surf, colore, False, [(x, y + spesso / 2) for x, y in punti])


def separa(voci: list, stacco: int, alto: float, basso: float) -> list:
    """Le scritte in fondo alle linee, scostate quel tanto che si leggano tutte.

    `voci` sono liste col posto voluto al primo elemento, che viene cambiato.
    """
    voci.sort(key=lambda v: v[0])
    for i, v in enumerate(voci):
        v[0] = max(v[0], alto if i == 0 else voci[i - 1][0] + stacco)
    limite = basso
    for v in reversed(voci):
        v[0] = min(v[0], limite)
        limite = v[0] - stacco
    return voci


# ---------------------------------------------------------------- la radio
def radio(surf, r, tema: Tema, e, sim, larghe: int = 0) -> None:
    """La riga della radio in fondo al pannello di una macchina.

    Quando il pilota ha fatto una domanda si legge quella, coi giri che restano
    per rispondere: i due tasti li mette chi costruisce la schermata.
    """
    r = pygame.Rect(r)
    pygame.draw.rect(surf, T.mix(tema.fondo, (0, 0, 0), 0.25), r,
                     border_bottom_left_radius=tema.raggio, border_bottom_right_radius=tema.raggio)
    y = r.centery - 9
    domanda = getattr(e, "domanda", None) if e.status != "retired" else None
    if r.h >= 40:
        _radio_alta(surf, r, tema, e, sim, domanda)
        return
    if domanda:
        resta = max(0, domanda["scadenza"] - e.lap)
        w = etichetta(surf, r.x + 10, y, f"{e.code} CHIEDE", T.GOLD)
        T.text(surf, domanda["testo"], (r.x + 20 + w, y), 13, BIANCO,
               maxw=r.w - w - larghe - 72)
        T.text(surf, f"{resta} g", (r.right - larghe - 14, y + 1), 12, T.WARN, bold=True,
               align="right")
        return
    m = sim.radio_of(e.driver_id)
    if not m:
        T.text(surf, "radio in silenzio", (r.x + 12, y + 1), 12, tema.dim2)
        return
    muro = m["chi"] == "muretto"
    chi = "MURETTO" if muro else e.code
    T.text(surf, chi, (r.x + 12, y + 1), 11, T.ACCENT if muro else T.GOLD, bold=True)
    T.text(surf, m["text"], (r.x + 74, y), 12, (205, 210, 222), maxw=r.w - 88)


def _radio_alta(surf, r, tema: Tema, e, sim, domanda) -> None:
    """La radio su due righe, dove il pannello e' stretto e il testo non ci sta in
    una: il messaggio va a capo, e sotto a una domanda ci stanno i tasti."""
    if domanda:
        T.text(surf, e.code, (r.x + 12, r.y + 3), 11, T.GOLD, bold=True)
        T.text(surf, domanda["testo"], (r.x + 44, r.y + 2), 12, BIANCO, maxw=r.w - 90)
        T.text(surf, f"{max(0, domanda['scadenza'] - e.lap)} g", (r.right - 12, r.y + 2), 12,
               T.WARN, bold=True, align="right")
        return
    m = sim.radio_of(e.driver_id)
    if not m:
        T.text(surf, "radio in silenzio", (r.x + 12, r.centery - 8), 12, tema.dim2)
        return
    muro = m["chi"] == "muretto"
    q = T.text(surf, "MURETTO" if muro else e.code, (r.x + 12, r.y + 5), 11,
               T.ACCENT if muro else T.GOLD, bold=True)
    x = q.right + 10
    righe = T.wrap(m["text"], 12, r.right - 10 - x)
    for i, riga in enumerate(righe[:2]):
        if i == 1 and len(righe) > 2:
            riga += " ..."
        T.text(surf, riga, (x, r.y + 4 + i * 17), 12, (205, 210, 222), maxw=r.right - 8 - x)


def risposte(scena, r, tema: Tema, e, larga: int = 96) -> int:
    """I due tasti per rispondere al pilota, dentro alla riga della radio."""
    if not getattr(e, "domanda", None):
        return 0
    r = pygame.Rect(r)
    opzioni = e.domanda["opzioni"]
    if r.h >= 40:                       # sotto alla domanda, larghi tutta la riga
        w = (r.w - 24 - 4 * (len(opzioni) - 1)) // len(opzioni)
        for k, (lab, chiave) in enumerate(opzioni):
            scena.widgets.append(Tasto((r.x + 12 + k * (w + 4), r.y + 20, w, r.h - 23), lab,
                                       (lambda d=e.driver_id, c=chiave: scena.rispondi(d, c)),
                                       tema, forte=T.ACCENT if k == len(opzioni) - 1 else None))
        return 0
    x = r.right - 6
    for k, (lab, chiave) in enumerate(reversed(opzioni)):
        x -= larga
        scena.widgets.append(Tasto((x, r.y + 2, larga, r.h - 4), lab,
                                   (lambda d=e.driver_id, c=chiave: scena.rispondi(d, c)),
                                   tema, forte=None if k else T.ACCENT))
        x -= 4
    return r.right - x


def fatto(surf, r, tipo: str, colore, testo: str, coda: str = "") -> None:
    """Una riga di cronaca sopra alla mappa."""
    r = pygame.Rect(r)
    velo = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(velo, (8, 9, 14, 225), velo.get_rect(), border_radius=5)
    surf.blit(velo, r.topleft)
    larga = T.width(tipo, 11, bold=True) + 18
    pygame.draw.rect(surf, colore, (r.x, r.y, larga, r.h), border_top_left_radius=5,
                     border_bottom_left_radius=5)
    T.text(surf, tipo, (r.x + larga // 2, r.centery - 8), 11, NERO, bold=True, align="center")
    fine = T.width(coda, 11, bold=True) if coda else 0
    T.text(surf, testo, (r.x + larga + 10, r.centery - 9), 13, BIANCO,
           maxw=r.w - larga - 30 - fine)
    if coda:
        T.text(surf, coda, (r.right - 10, r.centery - 8), 11, (150, 160, 178), bold=True,
               align="right")
