"""Palette, font e helper di disegno."""
from __future__ import annotations

import pygame

from .. import config as C
from . import hd

BG        = (10, 13, 20)
PANEL     = (19, 25, 35)
PANEL_2   = (26, 34, 48)
PANEL_3   = (34, 44, 61)
LINE      = (44, 56, 76)
TEXT      = (231, 238, 248)
DIM       = (137, 151, 172)
DIM_2     = (95, 107, 126)
ACCENT    = (0, 200, 255)
OK        = (53, 196, 106)
WARN      = (245, 166, 35)
BAD       = (229, 72, 77)
GOLD      = (226, 183, 78)
WHITE     = (255, 255, 255)

# I caratteri viaggiano col gioco invece di essere presi dal sistema: su
# Windows si vedeva il font di Windows, su Linux un altro e nel browser un
# altro ancora, e le stesse schermate venivano fuori diverse. Sono tutti a
# licenza aperta e impacchettati qui dentro:
#   Nunito            per il testo e i titoli: tondo, moderno, e con le
#                     lettere aperte si legge bene anche piccolo
#   IBM Plex Mono     per i numeri che scorrono, con le cifre tutte della
#                     stessa larghezza: i tempi sul giro non ballano
#   Titillium Web     per la grafica della televisione in gara: e' il
#                     carattere che la Formula 1 ha usato in TV dal 2011 al 2017
_FONTS: dict = {}
_DIR = C.ROOT / "assets" / "fonts"
_FILE = {
    ("sans", False): "Nunito-SemiBold.ttf",
    ("sans", True): "Nunito-ExtraBold.ttf",
    ("mono", False): "IBMPlexMono-Regular.ttf",
    ("mono", True): "IBMPlexMono-SemiBold.ttf",
    ("titolo", True): "Nunito-Black.ttf",
    ("tv", False): "TitilliumWeb-SemiBold.ttf",
    ("tv", True): "TitilliumWeb-Bold.ttf",
    ("tv_nero", True): "TitilliumWeb-Black.ttf",
}
SCALA = 1.0
# Da qui in su una scritta in grassetto e' un titolo, e i titoli vanno nel
# taglio piu' pieno.
TITOLO_DA = 20
# Il corpo minimo. Le pagine chiedevano scritte da nove, dieci, undici pixel:
# su un portatile non si leggevano. Adesso i corpi piccoli crescono - di piu'
# i piu' piccoli - e da quindici in su si resta come si e' chiesto.
_CORPO = {8: 11, 9: 11, 10: 12, 11: 12, 12: 13, 13: 14, 14: 15}
# Nunito nei titoli e' piu' largo del condensato che c'era: lo si tiene un
# poco piu' piccolo, cosi' i titoli restano nel loro spazio.
TITOLO_SCALA = 0.88

# quando i file non ci sono - un sorgente incompleto - si torna al sistema
_FALLBACK = {"sans": "Segoe UI,Inter,DejaVu Sans,Arial",
             "mono": "Consolas,DejaVu Sans Mono,Courier New",
             "titolo": "Segoe UI Semibold,Inter,DejaVu Sans,Arial",
             "tv": "Segoe UI Semibold,Inter,DejaVu Sans,Arial",
             "tv_nero": "Segoe UI Black,Inter,DejaVu Sans,Arial"}


# Lo stile della televisione: mentre si disegna la gara, tutto il testo che
# non e' un numero incolonnato passa a Titillium Web, al corpo esatto che si
# chiede. La gara e' tarata al pixel, e Titillium e' largo quanto il
# carattere per cui e' stata disegnata: le scritte restano nel loro spazio.
_TV = [False]


class stile_tv:
    """`with T.stile_tv():` - quello che si disegna dentro ha il carattere
    della grafica televisiva."""

    def __enter__(self):
        self._prima = _TV[0]
        _TV[0] = True
        return self

    def __exit__(self, *_a):
        _TV[0] = self._prima
        return False


def in_tv() -> bool:
    return _TV[0]


def corpo(size: int) -> int:
    """Il corpo vero di una scritta chiesta a `size`."""
    return _CORPO.get(size, max(11, size))


def _faccia(size: int, bold: bool, mono: bool) -> tuple:
    """(carattere, corpo vero) di una scritta chiesta a `size`."""
    if _TV[0] and not mono:
        return ("tv_nero" if bold and size >= TITOLO_DA else "tv"), size
    if mono:
        return "mono", corpo(size)
    if bold and size >= TITOLO_DA:
        return "titolo", int(round(size * TITOLO_SCALA * SCALA))
    return "sans", int(round(corpo(size) * SCALA))


def font(size: int, bold: bool = False, mono: bool = False) -> pygame.font.Font:
    key = (size, bold, mono, _TV[0])
    f = _FONTS.get(key)
    if f is None:
        faccia, c = _faccia(size, bold, mono)
        f = _carica(faccia, bold, c)
        _FONTS[key] = f
    return f


def font_hd(size: int, bold: bool, mono: bool, scala: float) -> pygame.font.Font:
    """Lo stesso carattere, al corpo vero dello schermo ad alta definizione."""
    key = (size, bold, mono, _TV[0], scala)
    f = _FONTS.get(key)
    if f is None:
        faccia, c = _faccia(size, bold, mono)
        f = _carica(faccia, bold, max(1, int(round(c * scala))))
        _FONTS[key] = f
    return f


def font_tv(size: int, bold: bool = True, nero: bool = False) -> pygame.font.Font:
    """Il carattere della grafica televisiva di gara, al corpo esatto."""
    key = ("tv", size, bold, nero)
    f = _FONTS.get(key)
    if f is None:
        f = _carica("tv_nero" if nero else "tv", True if nero else bold, size)
        _FONTS[key] = f
    return f


def _carica(faccia: str, bold: bool, corpo: int) -> pygame.font.Font:
    nome = _FILE.get((faccia, bold))
    if nome:
        strada = _DIR / nome
        if strada.exists():
            return pygame.font.Font(str(strada), corpo)
    try:
        return pygame.font.SysFont(_FALLBACK[faccia], corpo, bold=bold)
    except Exception:
        # nel browser senza font di sistema resta quello incluso in pygame
        f = pygame.font.Font(None, corpo)
        f.set_bold(bold)
        return f


# Le etichette sono quasi tutte identiche da un frame all'altro: rasterizzarle
# ogni volta era il costo principale del disegno. Il tetto tiene a bada le
# stringhe che cambiano di continuo, come i distacchi durante la gara.
_SURFS: dict = {}
_SURF_MAX = 3000


def render(s: str, size: int = 16, colour=TEXT, bold: bool = False,
           mono: bool = False, per=None) -> pygame.Surface:
    """La scritta come immagine. Con `per` - la superficie su cui finira' - la
    scritta si fa gia' alla risoluzione vera, se quella e' la tela ad alta
    definizione: e' cosi' che il testo resta nitido."""
    scala = per.S if hd.attiva(per) else 1.0
    key = (s, size, bold, mono, tuple(colour), _TV[0], scala)
    img = _SURFS.get(key)
    if img is None:
        if len(_SURFS) >= _SURF_MAX:
            _SURFS.clear()
        f = font(size, bold, mono) if scala == 1.0 else font_hd(size, bold, mono, scala)
        img = f.render(s, True, colour)
        if _TV[0] and not mono:
            # Titillium ha sopra le lettere un margine piu' alto: lo si toglie,
            # cosi' la scritta cade dove cadeva quella per cui e' tarata la gara
            taglio = min(img.get_height() - 1, int(round(size * 0.14 * scala)))
            if taglio > 0:
                img = img.subsurface((0, taglio, img.get_width(),
                                      img.get_height() - taglio)).copy()
        if scala != 1.0:
            img = hd.avvolgi(img, scala)
        _SURFS[key] = img
    return img


# --- quanto in basso arriva il disegno ------------------------------------
# Le pagine sono scritte a coordinate fisse e non sanno dire quanto sono alte.
# Invece di chiederglielo una per una - e sbagliarsi quando una cresce - si
# guarda dove arriva l'inchiostro: chi disegna accende il conto prima e lo
# legge dopo. Serve a decidere se una pagina deve scorrere.
_INK = [0.0]
_INK_ON = [False]


def ink_start() -> None:
    _INK[0] = 0.0
    _INK_ON[0] = True


def ink_stop() -> float:
    _INK_ON[0] = False
    return _INK[0]


def _ink(y: float) -> None:
    if _INK_ON[0] and y > _INK[0]:
        _INK[0] = y


class fuori_conto:
    """`with T.fuori_conto():` - quello che si disegna dentro non sposta il
    fondo della pagina. Serve alle liste che scorrono: le righe che il loro
    riquadro taglia non si vedono, e non devono allungare la pagina. Contate,
    lasciavano sotto ai pannelli una striscia vuota da scorrere."""

    def __enter__(self):
        self._prima = _INK_ON[0]
        _INK_ON[0] = False
        return self

    def __exit__(self, *_a):
        _INK_ON[0] = self._prima
        return False


def text(surf, s: str, pos, size: int = 16, colour=TEXT, bold: bool = False,
         mono: bool = False, align: str = "left", maxw: int | None = None):
    f = font(size, bold, mono)
    s = str(s)
    if maxw:
        s = ellipsize(s, f, maxw)
    img = render(s, size, colour, bold, mono, per=surf)
    r = img.get_rect()
    _ink(pos[1] + r.h)
    if align == "left":
        r.topleft = pos
    elif align == "center":
        r.midtop = pos
    else:
        r.topright = pos
    surf.blit(img, r)
    return r


def width(s: str, size: int = 16, bold: bool = False, mono: bool = False) -> int:
    """Larghezza di una stringa: serve a piazzare il cursore nel campo di testo."""
    return font(size, bold, mono).size(str(s))[0]


_ELLIPSIS: dict = {}


def ellipsize(s: str, f: pygame.font.Font, maxw: int) -> str:
    # il taglio misura la stringa un carattere alla volta: senza cache lo
    # rifarebbe a ogni frame per ogni etichetta troncata
    key = (s, id(f), maxw)
    out = _ELLIPSIS.get(key)
    if out is None:
        if len(_ELLIPSIS) >= _SURF_MAX:
            _ELLIPSIS.clear()
        out = s
        if f.size(s)[0] > maxw:
            while out and f.size(out + "...")[0] > maxw:
                out = out[:-1]
            out += "..."
        _ELLIPSIS[key] = out
    return out


_WRAP: dict = {}


def wrap(s: str, size: int = 13, maxw: int = 200, bold: bool = False,
         mono: bool = False) -> list:
    """Spezza un testo in righe che ci stanno in `maxw`.

    Prima ogni pagina si spezzava le frasi per conto suo, a mano, contando le
    righe a occhio: e' cosi' che due blocchi finivano uno sopra l'altro. Qui la
    misura si fa una volta sola e si tiene in cache, e chi scrive sa quante
    righe occupera'.
    """
    key = (s, size, maxw, bold, mono, _TV[0])
    out = _WRAP.get(key)
    if out is not None:
        return out
    if len(_WRAP) >= _SURF_MAX:
        _WRAP.clear()
    f = font(size, bold, mono)
    righe, cur = [], ""
    for parola in str(s).split():
        prova = (cur + " " + parola).strip()
        if cur and f.size(prova)[0] > maxw:
            righe.append(cur)
            cur = parola
        else:
            cur = prova
    if cur or not righe:
        righe.append(cur)
    _WRAP[key] = righe
    return righe


def paragraph(surf, s: str, pos, size: int = 12, colour=DIM_2, maxw: int = 200,
              bold: bool = False, leading: int = 0) -> int:
    """Scrive un testo mandandolo a capo, e dice quanto spazio ha occupato.

    `text(..., maxw=...)` taglia la frase con i puntini: va bene per
    un'etichetta, non per una spiegazione. Qui la frase si legge tutta.
    """
    y = pos[1]
    passo = line_h(size, bold) + leading
    for riga in wrap(s, size, maxw, bold):
        text(surf, riga, (pos[0], y), size, colour, bold=bold)
        y += passo
    return y - pos[1]


# L'interlinea non si chiede al carattere: cambiando faccia cambierebbe, e
# tutte le pagine sono misurate su quella. Un quinto in piu' del corpo e' il
# passo con cui sono state scritte, e con cui restano leggibili.
INTERLINEA = 1.16


def line_h(size: int, bold: bool = False) -> int:
    """Altezza di una riga di testo, interlinea compresa."""
    # Il quinto in piu' si prende sul corpo che si disegna davvero, non su
    # quello chiesto. Quando i corpi piccoli sono cresciuti (_CORPO) il passo e'
    # rimasto sul numero chiesto: una scritta da 13 si disegnava a 14 con le
    # righe ogni 15 pixel, una da 9 a 11 con le righe ogni 10, e le righe di
    # un paragrafo finivano una addosso all'altra. I titoli, che si disegnano
    # piu' piccoli di come si chiedono, tengono il passo di prima.
    vero = _faccia(size, bold, False)[1]
    return int(round(max(size, vero) * INTERLINEA))


# Quanto si schiarisce il bordo superiore di un pannello. E' poco, ed e' il
# punto: un pannello piatto su un fondo piatto non ha spessore, e venti
# rettangoli uguali diventano una parete. Il filo di luce in alto - dove
# batterebbe una luce di studio - basta a far capire che sono lastre appoggiate
# una sull'altra, senza aggiungere una riga di bordo che chiuderebbe tutto in
# gabbie.
RILIEVO = 0.16


def _schiarisci(colour, q: float) -> tuple:
    return tuple(min(255, int(c + (255 - c) * q)) for c in colour[:3])


# Le lastre sono vetro sotto una luce di studio: un filo piu' chiare in alto
# e un filo piu' scure in basso, con il bordo di luce sopra e un contorno
# appena acceso tutto attorno. Quelle grandi proiettano un'ombra morbida
# sullo sfondo, ed e' l'ombra che le stacca l'una dall'altra meglio di una
# riga. Ogni lastra si dipinge una volta per misura e colore e poi si incolla:
# una schermata ne ha a centinaia, e a ogni fotogramma.
_LASTRE: dict = {}
_LASTRE_PIXEL = [0]
LASTRE_MAX_PIXEL = 14_000_000
RAGGIO = 1.6               # quanto si arrotondano gli angoli rispetto a quelli chiesti
OMBRA_DA = (140, 56)        # da questa misura in su una lastra fa ombra
VETRO = 212                 # e quanto e' piena: il resto e' lo sfondo che passa


def _lastra(w: int, h: int, colour, radius: int, border, width: int,
            rilievo: bool) -> pygame.Surface:
    chiave = (w, h, colour, radius, border, width, rilievo)
    img = _LASTRE.get(chiave)
    if img is not None:
        return img
    img = pygame.Surface((w, h), pygame.SRCALPHA)
    if rilievo and h >= 12:
        # le lastre grandi sono di vetro: lasciano passare un poco la luce
        # dello sfondo, e lo sfondo si muove
        vetro = VETRO if (w >= OMBRA_DA[0] and h >= OMBRA_DA[1]) else 255
        alto = _schiarisci(colour, 0.07)
        basso = mix(colour, (0, 0, 0), 0.12)
        for y in range(h):
            q = y / max(1.0, h - 1.0)
            pygame.draw.line(img, (*mix(alto, basso, q ** 0.8), vetro), (0, y), (w, y))
        maschera = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(maschera, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)
        img.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        if w >= 24:
            # il contorno appena acceso, e il filo di luce in alto che sfuma
            # verso i due lati, come un riflesso sul bordo di una lastra
            pygame.draw.rect(img, (*_schiarisci(colour, 0.10), 255), (0, 0, w, h), 1,
                             border_radius=radius)
            filo = _schiarisci(colour, RILIEVO + 0.16)
            for x in range(radius, w - radius):
                q = 1.0 - abs((x - radius) / max(1, w - 2 * radius) * 2.0 - 1.0)
                img.set_at((x, 0), (*mix(_schiarisci(colour, 0.10), filo, q ** 0.7), 255))
    else:
        pygame.draw.rect(img, colour, (0, 0, w, h), border_radius=radius)
    if border:
        pygame.draw.rect(img, border, (0, 0, w, h), width, border_radius=radius)
    _LASTRE_PIXEL[0] += w * h
    if _LASTRE_PIXEL[0] > LASTRE_MAX_PIXEL:
        _LASTRE.clear()
        _LASTRE_PIXEL[0] = w * h
    _LASTRE[chiave] = img
    return img


def panel(surf, rect, colour=PANEL, radius: int = 10, border=None, width: int = 1,
          rilievo: bool = True):
    _ink(rect[1] + rect[3])
    r = pygame.Rect(rect)
    if r.w <= 0 or r.h <= 0:
        return
    # tutto piu' tondo: gli angoli chiesti crescono di meta', senza mai
    # superare la meta' del lato corto
    radius = min(int(round(radius * RAGGIO)), min(r.w, r.h) // 2)
    colour = tuple(colour)
    if len(colour) > 3 or r.w * r.h > 3_000_000:
        # trasparente, o grande come la finestra: si dipinge e basta
        pygame.draw.rect(surf, colour, r, border_radius=radius)
        if border:
            pygame.draw.rect(surf, border, r, width, border_radius=radius)
        return
    if rilievo and r.w >= OMBRA_DA[0] and r.h >= OMBRA_DA[1]:
        from . import fx
        fx.proietta(surf, r, radius, 18, 7, 150)
    if hd.attiva(surf):
        # la lastra si fa alla risoluzione vera: bordi e angoli netti
        v = surf.rett(r)
        chiave = (v.w, v.h, colour, radius, border, width, rilievo, surf.S)
        img = _LASTRE_HD.get(chiave)
        if img is None:
            if len(_LASTRE_HD) > 400:
                _LASTRE_HD.clear()
            img = hd.avvolgi(_lastra(v.w, v.h, colour, surf.v(radius),
                                     tuple(border) if border else None,
                                     max(1, surf.v(width)), rilievo), surf.S)
            _LASTRE_HD[chiave] = img
        surf.blit(img, r.topleft)
        return
    surf.blit(_lastra(r.w, r.h, colour, radius, tuple(border) if border else None,
                      width, rilievo), r.topleft)


_LASTRE_HD: dict = {}


# --- il colore della squadra ----------------------------------------------
# Una partita con la Ferrari e una con la Williams si vedevano identiche: il
# colore della scuderia compariva in un filo di sei pixel e basta. Qui lo si
# tiene da parte una volta - con una versione schiarita per quando deve
# reggere del testo, che un blu notte su fondo scuro non si legge - e lo usano
# la barra in alto, la voce di menu aperta e i segni di appartenenza.
_SQUADRA = [ACCENT, ACCENT]


def _luminanza(c) -> float:
    """Luminanza relativa sRGB: quella con cui si misura davvero il contrasto."""
    v = []
    for x in c[:3]:
        x /= 255.0
        v.append(x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4)
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrasto(a, b) -> float:
    """Rapporto di contrasto fra due colori, da 1 (uguali) a 21."""
    la, lb = _luminanza(a), _luminanza(b)
    lo, hi = sorted((la, lb))
    return (hi + 0.05) / (lo + 0.05)


# Sotto questo rapporto contro il fondo una scritta grande non si legge piu'.
# Il rosso Ferrari sta a 3,7 e va benissimo com'e'; un blu notte sta a 1,4 e
# va alzato, se no il nome della squadra sparisce nel nero.
CONTRASTO_MIN = 3.2


def set_squadra(colour) -> None:
    """Registra il colore della scuderia del giocatore."""
    c = tuple(colour[:3])
    _SQUADRA[0], _SQUADRA[1] = c, leggibile(c)


def leggibile(c) -> tuple:
    """Un colore di squadra che si vede su fondo scuro."""
    # lo si alza solo se serve davvero, e quel tanto che basta: schiarire un
    # colore che si legge gia' vuol dire buttare via l'identita' della squadra
    vivo = tuple(c[:3])
    for _ in range(12):
        if contrasto(vivo, BG) >= CONTRASTO_MIN:
            break
        vivo = _schiarisci(vivo, 0.12)
    return vivo


def squadra() -> tuple:
    """Il colore della scuderia, come'e'."""
    return _SQUADRA[0]


def squadra_viva() -> tuple:
    """Lo stesso colore, ma sempre leggibile su fondo scuro."""
    return _SQUADRA[1]


# --- il fondo ---------------------------------------------------------------
# Un fondo a tinta unita su tutta la finestra e' una parete. Una sfumatura
# appena percettibile dall'alto in basso da' profondita' e non si nota: si
# nota quando non c'e'.
FONDO_GIU = (6, 8, 13)


def sfondo(surf) -> None:
    """Lo sfondo di tutte le schermate: la sfumatura, la trama, le luci dello
    studio - una del colore della squadra - e le scie che passano piano."""
    from . import fx
    fx.sfondo(surf, BG, FONDO_GIU, squadra(), ACCENT)


# Il segno del riferimento sulla barra: la tacca che dice dov'e' la media
# della griglia. Senza, una barra risponde solo a "quanto", che e' meta' della
# domanda: ottantacinque di aerodinamica non vuol dire niente finche' non si sa
# se gli altri stanno a settanta o a novantadue. Con la tacca la risposta si
# legge senza pensarci.
# Due colori e non uno: la tacca cade sopra il riempimento quando si sta sopra
# la media e sul fondo vuoto quando si sta sotto, e un grigio solo sparisce in
# uno dei due casi. Quella scura si vede sul verde, quella chiara sul fondo.
TACCA = (150, 164, 188)
TACCA_SOPRA = (18, 24, 34)


def bar(surf, rect, value: float, maxv: float = 100.0, colour=ACCENT, bg=PANEL_3,
        radius: int = 4, riferimento: float | None = None):
    from . import fx
    _ink(rect[1] + rect[3])
    pygame.draw.rect(surf, bg, rect, border_radius=radius)
    frac = max(0.0, min(1.0, value / maxv if maxv else 0.0))
    # quando la pagina e' appena comparsa la barra cresce fino al suo valore
    mostra = frac * fx.entrata()
    if mostra > 0:
        r = pygame.Rect(rect[0], rect[1], max(2, int(rect[2] * mostra)), rect[3])
        colour = tuple(colour[:3])
        if r.w >= 6 and r.h >= 4:
            if hd.attiva(surf):
                v = surf.rett(r)
                chiave = (v.w, v.h, colour, radius, surf.S)
                img = _RIEMPIMENTI_HD.get(chiave)
                if img is None:
                    if len(_RIEMPIMENTI_HD) > 600:
                        _RIEMPIMENTI_HD.clear()
                    img = hd.avvolgi(_riempimento(v.w, v.h, colour, surf.v(radius)), surf.S)
                    _RIEMPIMENTI_HD[chiave] = img
                surf.blit(img, r.topleft)
            else:
                surf.blit(_riempimento(r.w, r.h, colour, radius), r.topleft)
            if r.h >= 5 and not fx.LEGGERO:
                # la punta accesa
                fx.splendi(surf, (r.right - 1, r.centery), max(6, r.h * 2), colour, 0.45)
        else:
            pygame.draw.rect(surf, colour, r, border_radius=radius)
    if riferimento is not None and maxv and rect[2] >= 30:
        q = max(0.02, min(0.98, riferimento / maxv))
        x = int(rect[0] + rect[2] * q)
        # la tacca sborda di un pixel sopra e sotto: dentro alla barra si
        # confonderebbe con il riempimento proprio dove serve leggerla
        col = TACCA_SOPRA if q <= frac else TACCA
        pygame.draw.rect(surf, col, (x, rect[1] - 1, 2, rect[3] + 2))


_RIEMPIMENTI: dict = {}


_RIEMPIMENTI_HD: dict = {}


def _riempimento(w: int, h: int, colour, radius: int) -> pygame.Surface:
    """Il pieno di una barra: piu' scuro all'attacco, vivo in punta, con un
    filo di luce sopra."""
    chiave = (w, h, colour, radius)
    img = _RIEMPIMENTI.get(chiave)
    if img is None:
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        scuro = mix(colour, (0, 0, 0), 0.35)
        chiaro = _schiarisci(colour, 0.12)
        for x in range(w):
            q = x / max(1.0, w - 1.0)
            pygame.draw.line(img, mix(scuro, chiaro, q ** 1.4), (x, 0), (x, h))
        pygame.draw.line(img, _schiarisci(colour, 0.40), (0, 0), (w, 0))
        maschera = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(maschera, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)
        img.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        if len(_RIEMPIMENTI) > 3000:
            _RIEMPIMENTI.clear()
        _RIEMPIMENTI[chiave] = img
    return img


def stat_colour(v: float, lo: float = 55.0, hi: float = 90.0):
    if v >= hi:
        return OK
    if v >= (lo + hi) / 2:
        return (150, 200, 90)
    if v >= lo:
        return WARN
    return BAD


def hex_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t: float) -> tuple:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def fmt_time(t: float) -> str:
    if t is None or t >= 999 or t <= 0:
        return "--:--.---"
    m, s = divmod(t, 60)
    if m >= 60:
        h, m = divmod(int(m), 60)
        return f"{h}:{int(m):02d}:{s:06.3f}"
    return f"{int(m)}:{s:06.3f}"


def fmt_race(t: float) -> str:
    """Durata di una gara: ore, minuti, secondi.

    fmt_time e' fatto per i giri e sopra i 999 secondi si arrende: il tempo del
    vincitore di un gran premio non e' un giro, sono quasi due ore.
    """
    if t is None or t <= 0:
        return "--:--.---"
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    if h >= 1:
        return f"{int(h)}:{int(m):02d}:{s:06.3f}"
    return f"{int(m)}:{s:06.3f}"


def fmt_gap(g: float) -> str:
    if g is None:
        return "--"
    if g >= 60:
        m, s = divmod(g, 60)
        return f"+{int(m)}:{s:06.3f}"
    return f"+{g:.3f}"


def fmt_money(m: float) -> str:
    if abs(m) >= 1000:
        return f"{m/1000:.2f} Mld$"
    return f"{m:.2f} M$"
