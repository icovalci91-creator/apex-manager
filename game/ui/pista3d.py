"""Il circuito in tre dimensioni: la geometria, senza disegnarla.

Qui si costruisce quello che sta fermo - il nastro d'asfalto, i cordoli, le
vie di fuga, il terreno, l'acqua, i palazzi, gli alberi, i parcheggi - come un
elenco di triangoli. Non si tocca OpenGL: chi disegna e' `vista3d`, che questo
elenco lo carica una volta sulla scheda video. Tenerli separati vuol dire poter
costruire e controllare la geometria anche su una macchina senza scheda video.

Lo stile e' quello di una foto da satellite ridisegnata a mano: la geometria
porta le forme grosse, e ogni triangolo dice di che *materiale* e' fatto - prato,
campi, citta', acqua, tetti, folla - cosi' che i dettagli fini (i solchi dei
campi, le siepi, le strisce del prato tagliato, le strade fra gli isolati) li
dipinga la scheda video pixel per pixel, a qualunque distanza.

Il mondo ha la x verso est, la y verso l'alto e la z verso sud, in metri veri:
e' il piano della carta del tracciato (`track._metri`, con il nord a y
positiva) coricato in terra, con l'altezza presa dal profilo altimetrico vero.
"""
from __future__ import annotations

import math
import random
from array import array

from . import dintorni

# Quanto si esagera il dislivello: una volta e mezza rende leggibili i cento
# metri di Spa senza trasformare le Ardenne nelle Dolomiti.
ESAGERA_Z = 1.5
MEZZA_PISTA = 7.5          # metri: un nastro da quindici
CORDOLO = 1.6
RAGGIO_CURVA = 130.0       # sotto questo raggio un pezzo di pista e' una curva
LIVELLO_ACQUA = -1.2
TERRA_MIN = -0.3           # sotto questa quota, fuori dall'acqua, non si scende
BLOCCO = 110.0             # il lato di un isolato in citta', strada compresa

# Le famiglie di suolo della mappa vera, nell'ordine in cui si stendono: chi
# viene dopo copre chi viene prima (un parco in un quartiere resta parco).
C_NIENTE, C_URBANO, C_CAMPI, C_VERDE, C_SABBIA, C_BOSCO, C_ACQUA = 0, 1, 2, 3, 4, 5, 6
_STESURA = (("urbano", C_URBANO), ("campi", C_CAMPI), ("verde", C_VERDE),
            ("sabbia", C_SABBIA), ("bosco", C_BOSCO), ("acqua", C_ACQUA))

# I materiali: stessi numeri nello shader di `vista3d`.
M_PIANO, M_TERRA, M_SABBIA, M_CITTA = 0, 1, 2, 3
M_ASFALTO, M_TETTO, M_CHIOMA, M_PARCHEGGIO, M_FOLLA = 5, 6, 7, 8, 9
M_GHIAIA, M_ACQUA, M_STRADA, M_VETRO = 10, 11, 12, 13

# L'ambiente attorno al tracciato: una scelta di messa in scena, non una
# misura. Un circuito nuovo senza voce prende la campagna.
BIOMI = {
    "melbourne": "parco", "shanghai": "parco", "suzuka": "bosco",
    "bahrain": "deserto", "jeddah": "citta", "miami": "citta",
    "montreal": "parco", "monaco": "citta", "barcelona": "parco",
    "redbullring": "bosco", "silverstone": "parco", "spa": "bosco",
    "hungaroring": "parco", "zandvoort": "dune", "monza": "bosco",
    "madrid": "citta", "baku": "citta", "singapore": "citta",
    "cota": "parco", "mexico": "citta", "interlagos": "citta",
    "lasvegas": "citta", "lusail": "deserto", "yasmarina": "deserto",
    # i candidati e le piste private
    "imola": "parco", "portimao": "parco", "mugello": "bosco", "istanbul": "parco",
    "sepang": "parco", "hockenheim": "bosco", "kyalami": "parco", "paulricard": "parco",
    "nurburgring": "bosco", "buenosaires": "parco", "tsukuba": "parco",
    "fiorano": "parco", "pista_privata": "parco",
    # la Formula E corre in citta': sui piazzali, fra i palazzi, lungo il porto
    "tempelhof": "aeroporto", "excel": "citta", "tokyobs": "citta", "ancol": "citta",
    "portland": "parco", "anhembi": "citta", "jarama": "deserto", "diriyah": "deserto",
    "genova": "citta", "osaka": "citta", "reforma": "citta", "kalasatama": "citta",
}
# Chi corre fra i muri: niente ghiaia, niente vie di fuga, cemento e reti.
CITTADINI = ("citta", "aeroporto")

# L'acqua che si vede davvero dall'alto: il lago dentro Albert Park e il
# bacino del canottaggio a Montreal, il mare dalla parte dove sta (in gradi
# dal nord, in senso orario). Solo dove si e' sicuri di che parte sia.
ACQUA = {
    "melbourne": ("lago",), "montreal": ("lago",),
    "monaco": ("mare", 140), "baku": ("mare", 165), "jeddah": ("mare", 270),
    "singapore": ("mare", 110), "zandvoort": ("mare", 285),
    "excel": ("mare", 200), "tokyobs": ("mare", 170), "ancol": ("mare", 0),
    "genova": ("mare", 190), "kalasatama": ("mare", 80), "osaka": ("mare", 250),
}

PALETTE = {
    "parco":   dict(terra=(0.33, 0.47, 0.22), fuga=14.0, colline=7.0, mat=M_TERRA),
    "bosco":   dict(terra=(0.28, 0.43, 0.20), fuga=14.0, colline=22.0, mat=M_TERRA),
    "deserto": dict(terra=(0.80, 0.67, 0.47), fuga=16.0, colline=5.0, mat=M_SABBIA),
    "dune":    dict(terra=(0.46, 0.53, 0.30), fuga=10.0, colline=14.0, mat=M_TERRA),
    "citta":   dict(terra=(0.56, 0.56, 0.54), fuga=3.0, colline=0.0, mat=M_CITTA),
    "aeroporto": dict(terra=(0.42, 0.51, 0.29), fuga=4.0, colline=0.0, mat=M_TERRA),
}
CEMENTO = (0.63, 0.63, 0.61)

ASFALTO = (0.21, 0.22, 0.24)
FUGA_ASFALTO = (0.36, 0.37, 0.40)
GHIAIA = (0.66, 0.59, 0.45)
ROSSO = (0.74, 0.12, 0.12)
BIANCO = (0.90, 0.90, 0.92)
# i colori delle motorhome nel paddock: uno per scuderia, piu' o meno
SQUADRE = [(0.80, 0.10, 0.12), (0.95, 0.50, 0.05), (0.05, 0.25, 0.55), (0.10, 0.65, 0.60),
           (0.05, 0.40, 0.25), (0.10, 0.35, 0.80), (0.92, 0.92, 0.94), (0.20, 0.30, 0.70),
           (0.85, 0.85, 0.87), (0.55, 0.60, 0.65), (0.15, 0.15, 0.18)]


def bioma(track) -> str:
    return BIOMI.get(getattr(track, "id", ""), "parco")


def _norm(v):
    d = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / d, v[1] / d, v[2] / d)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _smooth(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class _Rumore:
    """Rumore a reticolo, liscio: colline, boschi, la costa."""

    def __init__(self, seme: int):
        self.seme = seme

    def _h(self, i: int, j: int) -> float:
        n = (i * 374761393 + j * 668265263 + self.seme * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return (n & 0xFFFF) / 65535.0

    def __call__(self, x: float, y: float) -> float:
        i, j = math.floor(x), math.floor(y)
        fx, fy = _smooth(x - i), _smooth(y - j)
        a, b = self._h(i, j), self._h(i + 1, j)
        c, d = self._h(i, j + 1), self._h(i + 1, j + 1)
        return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy

    def ottave(self, x: float, y: float) -> float:
        return 0.65 * self(x, y) + 0.35 * self(x * 2.3 + 17.0, y * 2.3 - 9.0)


class Geometria:
    """Tutto quello che non si muove, pronto per la scheda video.

    `vert` e' un array di float, tredici per vertice: posizione, normale,
    colore, bagliore (quanto e' acceso di notte), materiale, un parametro
    del materiale (la distanza dalla pista per il terreno, la posizione
    trasversale per l'asfalto) e quanto bosco c'e' sotto, per il terreno.
    """

    def __init__(self, track, dettaglio: bool = False):
        self.track = track
        # con il dettaglio (qualita' Alta e Ultra) i modelli attorno alla pista
        # sono veri: alberi con il tronco, gradinate, box con i garage e le
        # vetrate, cartelloni, postazioni dei commissari
        self.dettaglio = dettaglio
        self.bioma = bioma(track)
        self.pal = PALETTE[self.bioma]
        self.notte = bool(getattr(track, "night", False))
        self.vert = array("f")
        seme = sum(ord(c) * (k + 1) for k, c in enumerate(track.id))
        self.rng = random.Random(seme)
        self.rumore = _Rumore(seme % 9973 + 3)
        self.fuga = self.pal["fuga"]
        # i dintorni veri, se qualcuno li ha scaricati: se no si inventano
        self.osm = dintorni.carica(track)
        self.fonte = self.osm["fonte"] if self.osm else None
        self.strade = []
        self._punti(track)
        self._indice()
        self._corsia_box()
        self._prepara_acqua()
        self._terreno()
        self._aeroporto()
        self._pista()
        self._box()
        self._tribune()
        if dettaglio:
            self._cartelloni()
            self._postazioni()
        if self.osm:
            self._osm_costruito()
        else:
            self._strade()
            self._citta()
        self._alberi()
        self._fari()
        self._portale()

    # ------------------------------------------------------------ il nastro
    def _punti(self, track) -> None:
        pts = track._metri
        n = len(pts)
        q = list(getattr(track, "quota", []) or [])
        giro = max(1.0, track.length_km * 1000.0)
        zmin = min(q) if q else 0.0

        def z(i):
            if not q:
                return 0.0
            x = (i * track.ds % giro) / giro * len(q)
            k = int(x)
            a = x - k
            return (q[k % len(q)] * (1 - a) + q[(k + 1) % len(q)] * a - zmin) * ESAGERA_Z

        self.n = n
        self.P = [(pts[i][0], z(i), -pts[i][1]) for i in range(n)]
        self.F, self.R = [], []
        for i in range(n):
            a, b = self.P[(i - 2) % n], self.P[(i + 2) % n]
            f = _norm((b[0] - a[0], b[1] - a[1], b[2] - a[2]))
            fh = _norm((f[0], 0.0, f[2]))
            self.F.append(f)
            self.R.append((-fh[2], 0.0, fh[0]))
        # la curvatura con il segno: positiva quando si gira a destra
        K = []
        for i in range(n):
            a, b = self.F[(i - 3) % n], self.F[(i + 3) % n]
            K.append((a[2] * b[0] - a[0] * b[2]) / (6 * track.ds))
        self.K = [sum(K[(i + k) % n] for k in range(-4, 5)) / 9.0 for i in range(n)]
        xs = [p[0] for p in self.P]
        zs = [p[2] for p in self.P]
        self.cx = (min(xs) + max(xs)) / 2
        self.cz = (min(zs) + max(zs)) / 2
        self.span = max(max(xs) - min(xs), max(zs) - min(zs))
        self.cy = sum(p[1] for p in self.P) / n
        # quanto largo e' il mondo attorno: il terreno, il bosco, la citta'
        self.ext = self.span * 0.5 + max(550.0, self.span * 0.5)

    def _indice(self) -> None:
        """Una griglia di caselle da 50 metri: chi sta vicino alla pista."""
        self.cella = 50.0
        self.celle: dict = {}
        for i in range(0, self.n, 2):
            x, _, z = self.P[i]
            k = (int(x // self.cella), int(z // self.cella))
            self.celle.setdefault(k, []).append(i)
        passo = max(1, self.n // 64)
        self.campioni = [self.P[i] for i in range(0, self.n, passo)]

    def vicino(self, x: float, z: float, r: float = 90.0) -> tuple:
        """(distanza dal nastro, quota piu' bassa della pista li' vicino)."""
        c = self.cella
        kx, kz = int(x // c), int(z // c)
        giri = int(r // c) + 1
        best = r * r
        zb = None
        for dx in range(-giri, giri + 1):
            for dz in range(-giri, giri + 1):
                for i in self.celle.get((kx + dx, kz + dz), ()):
                    p = self.P[i]
                    d = (p[0] - x) ** 2 + (p[2] - z) ** 2
                    if d < best:
                        best = d
                    if d < r * r and (zb is None or p[1] < zb):
                        zb = p[1]
        return math.sqrt(best), zb

    # --------------------------------------------------------- le primitive
    def tri(self, a, b, c, col, glow=0.0, nor=None, mat=M_PIANO, par=(0.0, 0.0, 0.0),
            aux=(0.0, 0.0, 0.0)) -> None:
        if nor is None:
            nor = _norm(_cross((b[0] - a[0], b[1] - a[1], b[2] - a[2]),
                               (c[0] - a[0], c[1] - a[1], c[2] - a[2])))
            if nor[1] < 0:
                nor = (-nor[0], -nor[1], -nor[2])
        nors = nor if isinstance(nor[0], tuple) else (nor, nor, nor)
        g = glow if isinstance(glow, tuple) else (glow, glow, glow)
        pr = par if isinstance(par, tuple) else (par, par, par)
        v = self.vert
        for p, nn, gl, pp, ax in zip((a, b, c), nors, g, pr, aux):
            v.extend((p[0], p[1], p[2], nn[0], nn[1], nn[2], col[0], col[1], col[2],
                      gl, mat, pp, ax))

    def quad(self, a, b, c, d, col, glow=0.0, nor=None, mat=M_PIANO, par=0.0) -> None:
        g = glow if isinstance(glow, tuple) else (glow,) * 4
        pr = par if isinstance(par, tuple) else (par,) * 4
        self.tri(a, b, c, col, (g[0], g[1], g[2]), nor, mat, (pr[0], pr[1], pr[2]))
        self.tri(a, c, d, col, (g[0], g[2], g[3]), nor, mat, (pr[0], pr[2], pr[3]))

    def scatola(self, x, y, z, lungo, largo, alto, ang, col, glow_lati=0.0, tetto=None,
                mat_tetto=M_TETTO, mat_lati=M_PIANO) -> None:
        """Un parallelepipedo girato di `ang` attorno all'asse verticale."""
        ca, sa = math.cos(ang), math.sin(ang)
        ang4 = [(-lungo / 2, -largo / 2), (lungo / 2, -largo / 2),
                (lungo / 2, largo / 2), (-lungo / 2, largo / 2)]
        base = [(x + ca * u - sa * w, z + sa * u + ca * w) for u, w in ang4]
        b = [(p[0], y, p[1]) for p in base]
        t = [(p[0], y + alto, p[1]) for p in base]
        self.quad(t[0], t[1], t[2], t[3], tetto or col, 0.0, (0, 1, 0), mat_tetto)
        for k in range(4):
            j = (k + 1) % 4
            ex, ez = base[j][0] - base[k][0], base[j][1] - base[k][1]
            nor = _norm((ez, 0.0, -ex))
            mx, mz = (base[j][0] + base[k][0]) / 2 - x, (base[j][1] + base[k][1]) / 2 - z
            if nor[0] * mx + nor[2] * mz < 0:
                nor = (-nor[0], 0.0, -nor[2])
            self.quad(b[k], b[j], t[j], t[k], _mix(col, (0, 0, 0), 0.12), glow_lati, nor,
                      mat_lati)

    # ---------------------------------------------------------------- acqua
    def _prepara_acqua(self) -> None:
        """Dove sta l'acqua: il lago dentro al giro o il mare da una parte."""
        self.acqua = ACQUA.get(self.track.id)
        self.lago_righe = None
        self.mare_dir = None
        if self.osm:
            o = self.osm
            self.acqua = ("mappa",) if (o["acqua"] or o["fiumi"] or o["costa"]) else None
            return
        if not self.acqua:
            return
        if self.acqua[0] == "mare":
            b = math.radians(self.acqua[1])
            self.mare_dir = (math.sin(b), -math.cos(b))
            self.mare_c = max(p[0] * self.mare_dir[0] + p[2] * self.mare_dir[1] for p in self.P) + 45
            return
        # il lago: per ogni riga del terreno, i tratti che stanno dentro al giro
        self.lago_righe = {}

    def _dentro_giro(self, z: float) -> list:
        """I tratti di una riga orizzontale che stanno dentro al tracciato."""
        tagli = []
        P, n = self.P, self.n
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]
            if (a[2] <= z) != (b[2] <= z):
                t = (z - a[2]) / (b[2] - a[2])
                tagli.append(a[0] + (b[0] - a[0]) * t)
        tagli.sort()
        return [(tagli[k], tagli[k + 1]) for k in range(0, len(tagli) - 1, 2)]

    def bagnato(self, x: float, z: float, d: float) -> float:
        """0 asciutto .. 1 sott'acqua, con una riva che sfuma."""
        if not self.acqua:
            return 0.0
        if self.acqua[0] == "mare":
            s = x * self.mare_dir[0] + z * self.mare_dir[1] - self.mare_c
            s += (self.rumore(x / 260.0 + 7, z / 260.0) - 0.5) * 70
            return _smooth(s / 50.0)
        righe = self.lago_righe
        k = round(z, 1)
        tratti = righe.get(k)
        if tratti is None:
            tratti = righe[k] = self._dentro_giro(z)
        if not any(a <= x <= b for a, b in tratti):
            return 0.0
        return _smooth((d - 70.0) / 45.0)

    # --------------------------------------------------------------- terreno
    def altezza_base(self, x: float, z: float) -> tuple:
        num = den = 0.0
        dmin = 1e18
        for px, py, pz in self.campioni:
            d2 = (px - x) ** 2 + (pz - z) ** 2
            dmin = min(dmin, d2)
            w = 1.0 / (d2 + 300.0 ** 2)
            num += w * py
            den += w
        return num / den, math.sqrt(dmin)

    def _altezza(self, x: float, z: float, acqua: float | None = None) -> tuple:
        """(quota, distanza dalla pista, quanto e' acqua).

        `acqua`, se c'e', viene dalla mappa vera; se no la si deduce da dove
        dovrebbe stare il lago o il mare.
        """
        base, lontano = self.altezza_base(x, z)
        amp = self.pal["colline"]
        colline = (self.rumore.ottave(x / 420.0, z / 420.0) - 0.45) * 2.0 * amp
        base += colline * _smooth((lontano - 120.0) / 600.0)
        d, zn = self.vicino(x, z, 130.0)
        if zn is None:
            h = base
            d = min(lontano, 5000.0)
        else:
            bordo = MEZZA_PISTA + CORDOLO + self.fuga + 4.0
            tetto = zn - 0.35
            if d <= bordo:
                h = tetto
            else:
                t = _smooth((d - bordo) / 120.0)
                h = tetto * (1 - t) + base * t
        h = max(h, TERRA_MIN)
        if acqua is None:
            w = self.bagnato(x, z, d)
        else:
            # sotto alla pista l'acqua non ci va mai: un ponte e' un ponte
            w = acqua * _smooth((d - MEZZA_PISTA - CORDOLO - self.fuga - 6.0) / 18.0)
        if w > 0:
            h = h * (1 - w) + (LIVELLO_ACQUA - 2.0) * w
        return h, d, w

    def _terreno(self) -> None:
        ext = self.ext
        G = 150
        passo = ext * 2 / G
        self.t_ext, self.t_G, self.t_passo = ext, G, passo
        x0, z0 = self.cx - ext, self.cz - ext
        bosco = self.bioma in ("bosco", "parco") and not self.osm
        soglia = 0.52 if self.bioma == "bosco" else 0.66
        CL = WM = None
        if self.osm:
            CL, WM = self._mappa_osm(G, passo, x0, z0)
        self.t_CL = CL
        H, D, W, BO = [], [], [], []
        for gx in range(G + 1):
            rh, rd, rw, rb = [], [], [], []
            for gz in range(G + 1):
                x, z = x0 + gx * passo, z0 + gz * passo
                h, d, w = self._altezza(x, z, WM[gx][gz] if WM else None)
                # verso il bordo della griglia si scende piano alla pianura
                bordo = _smooth(min(gx, gz, G - gx, G - gz) / (G * 0.1))
                if w < 0.5:
                    h = h * bordo + TERRA_MIN * (1 - bordo)
                rh.append(h)
                rd.append(d)
                rw.append(w)
                b = 0.0
                if bosco and w < 0.01:
                    m = self.rumore(x / 520.0 + 31, z / 520.0 - 5)
                    b = _smooth((m - soglia) / 0.05)
                    b *= _smooth((d - MEZZA_PISTA - self.fuga - 30) / 25.0)
                elif CL and w < 0.01 and CL[gx][gz] == C_BOSCO:
                    b = _smooth((d - MEZZA_PISTA - self.fuga - 12) / 20.0)
                rb.append(b)
            H.append(rh)
            D.append(rd)
            W.append(rw)
            BO.append(rb)
        self.t_H = H
        self.t_B = BO
        self.t_D = D
        # le normali dei vertici, dal pendio: il terreno e' liscio, non a gradini
        N = [[None] * (G + 1) for _ in range(G + 1)]
        for gx in range(G + 1):
            for gz in range(G + 1):
                hl = H[max(0, gx - 1)][gz]
                hr = H[min(G, gx + 1)][gz]
                hd = H[gx][max(0, gz - 1)]
                hu = H[gx][min(G, gz + 1)]
                N[gx][gz] = _norm((hl - hr, 2 * passo, hd - hu))
        base = self.pal["terra"]
        mat_base = self.pal["mat"]
        notte = self.notte
        self.bosco_celle = []
        for gx in range(G):
            for gz in range(G):
                ang = ((gx, gz), (gx + 1, gz), (gx + 1, gz + 1), (gx, gz + 1))
                pos = [(x0 + i * passo, H[i][j], z0 + j * passo) for i, j in ang]
                nor = [N[i][j] for i, j in ang]
                dist = [D[i][j] for i, j in ang]
                bo = [BO[i][j] for i, j in ang]
                col = base
                if sum(bo) > 1.2:
                    self.bosco_celle.append((gx, gz))
                glow = 0.0
                if notte:
                    luce = lambda dd: (1.0 - _smooth((dd - 15.0) / 110.0)) * 0.7  # noqa: E731
                    glow = tuple(luce(dd) for dd in dist)
                mat = mat_base
                if CL:
                    classi = [CL[i][j] for i, j in ang]
                    mat, col = self._suolo(max(set(classi), key=classi.count), mat_base, base)
                    # i campi veri si dipingono come campi; il resto no: dove
                    # la mappa non dice niente non si inventano poderi
                    par = tuple(5000.0 if c == C_CAMPI else
                                (0.0 if mat == M_CITTA else min(dd, 300.0))
                                for c, dd in zip(classi, dist))
                else:
                    par = tuple(min(dd, 5000.0) for dd in dist)
                g = glow if isinstance(glow, tuple) else (glow,) * 4
                self.tri(pos[0], pos[1], pos[2], col, (g[0], g[1], g[2]),
                         (nor[0], nor[1], nor[2]), mat, (par[0], par[1], par[2]),
                         (bo[0], bo[1], bo[2]))
                self.tri(pos[0], pos[2], pos[3], col, (g[0], g[2], g[3]),
                         (nor[0], nor[2], nor[3]), mat, (par[0], par[2], par[3]),
                         (bo[0], bo[2], bo[3]))
        self._pianura(base, mat_base)
        if self.acqua:
            L = self.span * 60
            y = LIVELLO_ACQUA
            self.quad((self.cx - L, y, self.cz - L), (self.cx + L, y, self.cz - L),
                      (self.cx + L, y, self.cz + L), (self.cx - L, y, self.cz + L),
                      (0.10, 0.26, 0.32), 0.0, (0, 1, 0), M_ACQUA)

    def _pianura(self, col, mat) -> None:
        """La pianura attorno alla griglia, fino all'orizzonte - senza il mare.

        E' una cornice, non un quadrato pieno: sotto alla griglia non deve
        passare, se no copre il lago.
        """
        L = self.span * 60
        e = self.t_ext - 1.0
        cx, cz = self.cx, self.cz
        cornice = [
            [(cx - L, cz - L), (cx + L, cz - L), (cx + L, cz - e), (cx - L, cz - e)],
            [(cx - L, cz + e), (cx + L, cz + e), (cx + L, cz + L), (cx - L, cz + L)],
            [(cx - L, cz - e), (cx - e, cz - e), (cx - e, cz + e), (cx - L, cz + e)],
            [(cx + e, cz - e), (cx + L, cz - e), (cx + L, cz + e), (cx + e, cz + e)],
        ]
        y = TERRA_MIN - 0.02
        for poli in cornice:
            if self.mare_dir is not None:
                poli = self._taglia_mare(poli)
            for k in range(1, len(poli) - 1):
                a, b, c3 = poli[0], poli[k], poli[k + 1]
                self.tri((a[0], y, a[1]), (b[0], y, b[1]), (c3[0], y, c3[1]), col, 0.0,
                         (0, 1, 0), mat, 5000.0)

    def _taglia_mare(self, poli: list) -> list:
        """La parte di un poligono che resta dalla parte della terra."""
        dx, dz = self.mare_dir
        c = self.mare_c + 20

        def lato(p):
            return p[0] * dx + p[1] * dz - c

        fuori = []
        for k in range(len(poli)):
            a, b = poli[k], poli[(k + 1) % len(poli)]
            if lato(a) <= 0:
                fuori.append(a)
            if (lato(a) <= 0) != (lato(b) <= 0):
                t = lato(a) / (lato(a) - lato(b))
                fuori.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return fuori

    def terra(self, x: float, z: float) -> float:
        """L'altezza del terreno costruito, per chi deve appoggiarci qualcosa."""
        gx = (x - (self.cx - self.t_ext)) / self.t_passo
        gz = (z - (self.cz - self.t_ext)) / self.t_passo
        G = self.t_G
        if not (0 <= gx < G and 0 <= gz < G):
            return TERRA_MIN
        i, j = int(gx), int(gz)
        fx, fz = gx - i, gz - j
        H = self.t_H
        a = H[i][j] + (H[i + 1][j] - H[i][j]) * fx
        b = H[i][j + 1] + (H[i + 1][j + 1] - H[i][j + 1]) * fx
        return a + (b - a) * fz

    def all_asciutto(self, x: float, z: float) -> bool:
        return self.terra(x, z) > LIVELLO_ACQUA + 0.4

    # ----------------------------------------------------------------- pista
    def _fascia(self, da: float, a: float, alza: float, colore, glow=0.0, mat=M_PIANO,
                par=None) -> None:
        """Una striscia parallela al nastro, da `da` ad `a` metri dal centro.

        `colore` e' un colore fisso o una funzione dell'indice del punto che
        restituisce un colore, o None dove la striscia non c'e'.
        """
        P, R, n = self.P, self.R, self.n
        pr = (0.0, 0.0, 0.0, 0.0) if par is None else par
        for i in range(n):
            j = (i + 1) % n
            col = colore(i) if callable(colore) else colore
            if col is None:
                continue
            m = mat(i) if callable(mat) else mat
            pi, pj, ri, rj = P[i], P[j], R[i], R[j]
            q = [(pi[0] + ri[0] * da, pi[1] + alza, pi[2] + ri[2] * da),
                 (pj[0] + rj[0] * da, pj[1] + alza, pj[2] + rj[2] * da),
                 (pj[0] + rj[0] * a, pj[1] + alza, pj[2] + rj[2] * a),
                 (pi[0] + ri[0] * a, pi[1] + alza, pi[2] + ri[2] * a)]
            self.quad(q[0], q[1], q[2], q[3], col, glow, (0, 1, 0), m, pr)

    def _muro(self, off: float, alto: float, colore, glow: float = 0.0) -> None:
        P, R, n = self.P, self.R, self.n
        for i in range(n):
            j = (i + 1) % n
            col = colore(i) if callable(colore) else colore
            pi, pj, ri, rj = P[i], P[j], R[i], R[j]
            a = (pi[0] + ri[0] * off, pi[1], pi[2] + ri[2] * off)
            b = (pj[0] + rj[0] * off, pj[1], pj[2] + rj[2] * off)
            s = 1 if off > 0 else -1
            nor = (-ri[0] * s, 0.0, -ri[2] * s)
            self.quad(a, b, (b[0], b[1] + alto, b[2]), (a[0], a[1] + alto, a[2]), col, glow, nor)
            self.quad((a[0], a[1] + alto, a[2]), (b[0], b[1] + alto, b[2]),
                      (b[0] + rj[0] * 0.4 * s, b[1] + alto, b[2] + rj[2] * 0.4 * s),
                      (a[0] + ri[0] * 0.4 * s, a[1] + alto, a[2] + ri[2] * 0.4 * s),
                      col, glow, (0, 1, 0))

    def _pista(self) -> None:
        g = 1.0 if self.notte else 0.0
        K = self.K
        curva = 1.0 / RAGGIO_CURVA
        m = MEZZA_PISTA
        f = self.fuga

        # fra i muri di una citta' la ghiaia non c'e': c'e' il marciapiede
        ghiaia = self.bioma not in CITTADINI

        def fuga(lato):
            def mat(i):
                return M_GHIAIA if ghiaia and lato * K[i] < -curva * 0.8 else M_PIANO

            def col(i):
                return GHIAIA if ghiaia and lato * K[i] < -curva * 0.8 else FUGA_ASFALTO
            return col, mat

        for lato, da, a in ((1, m + CORDOLO, m + CORDOLO + f), (-1, -m - CORDOLO - f, -m - CORDOLO)):
            col, mat = fuga(lato)
            self._fascia(da, a, 0.04, col, g, mat)
        # l'asfalto sa dove sta la traiettoria: il parametro e' la posizione
        # trasversale, da -1 a 1, e lo shader ci scurisce la gommatura
        self._fascia(-m, m, 0.10, ASFALTO, g, M_ASFALTO, (-1.0, -1.0, 1.0, 1.0))

        def cordolo(i):
            if abs(K[i]) < curva:
                return None
            return ROSSO if (i // 2) % 2 else BIANCO

        def striscia(i):
            return None if abs(K[i]) >= curva else BIANCO
        self._fascia(m, m + CORDOLO, 0.14, cordolo, g)
        self._fascia(-m - CORDOLO, -m, 0.14, cordolo, g)
        self._fascia(m - 0.5, m, 0.15, striscia, g)
        self._fascia(-m, -m + 0.5, 0.15, striscia, g)
        self._fascia(-m, m, 0.18, lambda i: BIANCO if i == 0 else None, g)
        for k in range(20):
            i = (-(3 + k * 2)) % self.n
            lato = -1 if k % 2 == 0 else 1
            p, r, fw = self.P[i], self.R[i], self.F[i]
            cx, cz = p[0] + r[0] * lato * 3.2, p[2] + r[2] * lato * 3.2
            y = p[1] + 0.18
            a = (cx - r[0] * 1.2, y, cz - r[2] * 1.2)
            b = (cx + r[0] * 1.2, y, cz + r[2] * 1.2)
            self.quad(a, b, (b[0] + fw[0] * 0.5, y, b[2] + fw[2] * 0.5),
                      (a[0] + fw[0] * 0.5, y, a[2] + fw[2] * 0.5), BIANCO, g, (0, 1, 0))
        citta = self.bioma in CITTADINI

        def barriera(i):
            if citta:
                return BIANCO if (i // 6) % 2 else (0.20, 0.34, 0.62)
            return (0.62, 0.64, 0.67)
        alto = 1.3 if citta else 1.0
        self._muro(m + CORDOLO + f, alto, barriera, g * 0.7)
        self._muro(-(m + CORDOLO + f), alto, barriera, g * 0.7)

    # ------------------------------------------------------------------- box
    def _corsia_box(self) -> None:
        """La corsia dei box, riportata dal disegno 2D ai metri del mondo."""
        box = getattr(self.track, "pit_points", None) or []
        pts = self.track._metri
        self.box_P = []
        if len(box) < 4:
            return
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        w = max(xs) - min(xs) or 1.0
        h = max(ys) - min(ys) or 1.0
        scala = 1.0 / max(w, h)
        ox, oy = min(xs), min(ys)
        cx = (1.0 - w * scala) / 2.0
        cy = (1.0 - h * scala) / 2.0
        for px, py in box:
            x = (px - cx) / scala + ox
            y = ((1.0 - py) - cy) / scala + oy
            _, zb = self.vicino(x, -y, 120.0)
            self.box_P.append((x, (zb if zb is not None else 0.0), -y))

    def _box(self) -> None:
        B = self.box_P
        self.paddock = None
        if len(B) < 4:
            return
        g = 1.0 if self.notte else 0.0
        largo = 6.0
        lati = []
        for k in range(len(B) - 1):
            a, b = B[k], B[k + 1]
            f = _norm((b[0] - a[0], 0.0, b[2] - a[2]))
            lati.append((-f[2], 0.0, f[0]))
        lati.append(lati[-1])
        mid = B[len(B) // 2]
        lm = lati[len(B) // 2]
        d, _ = self.vicino(mid[0] + lm[0] * 20, mid[2] + lm[2] * 20)
        d2, _ = self.vicino(mid[0] - lm[0] * 20, mid[2] - lm[2] * 20)
        verso = 1.0 if d > d2 else -1.0
        for k in range(len(B) - 1):
            a, b = B[k], B[k + 1]
            ra, rb = lati[k], lati[k + 1]
            y = max(a[1], b[1]) + 0.12
            q = [(a[0] - ra[0] * largo, y, a[2] - ra[2] * largo),
                 (b[0] - rb[0] * largo, y, b[2] - rb[2] * largo),
                 (b[0] + rb[0] * largo, y, b[2] + rb[2] * largo),
                 (a[0] + ra[0] * largo, y, a[2] + ra[2] * largo)]
            self.quad(q[0], q[1], q[2], q[3], (0.26, 0.27, 0.30), g, (0, 1, 0))
        n = len(B)
        k0, k1 = int(n * 0.22), int(n * 0.78)
        for k in range(k0, k1, 3):
            a, b = B[k], B[min(n - 1, k + 3)]
            ang = math.atan2(b[2] - a[2], b[0] - a[0])
            r = lati[k]
            x = (a[0] + b[0]) / 2 + r[0] * verso * (largo + 9)
            z = (a[2] + b[2]) / 2 + r[2] * verso * (largo + 9)
            lungo = math.hypot(b[0] - a[0], b[2] - a[2]) + 0.4
            if self.dettaglio:
                # +w della scatola e' il lato `r`: la corsia sta dall'altra parte
                self._garage(x, a[1], z, lungo, ang, -verso, SQUADRE[(k // 3) % len(SQUADRE)])
                # il muretto dei box, dalla parte della pista, con le pensiline
                mx = (a[0] + b[0]) / 2 - r[0] * verso * (largo + 0.7)
                mz = (a[2] + b[2]) / 2 - r[2] * verso * (largo + 0.7)
                self.scatola(mx, a[1], mz, lungo, 0.5, 1.1, ang, (0.70, 0.71, 0.74))
                if (k // 3) % 2 == 0:
                    for u in (-2.0, 2.0):
                        self.scatola(mx + math.cos(ang) * u, a[1], mz + math.sin(ang) * u,
                                     0.2, 0.2, 2.6, ang, (0.25, 0.26, 0.29))
                    self.scatola(mx, a[1] + 2.6, mz, 5.5, 2.4, 0.3, ang, (0.25, 0.26, 0.29),
                                 0.0, (0.30, 0.31, 0.34), M_PIANO)
            else:
                self.scatola(x, a[1], z, lungo, 16, 11, ang, (0.80, 0.81, 0.84),
                             0.6 if self.notte else 0.0, (0.86, 0.87, 0.89))
        # il paddock, dietro ai box: un piazzale con le motorhome in fila
        a, b = B[k0], B[k1]
        ang = math.atan2(b[2] - a[2], b[0] - a[0])
        r = lati[(k0 + k1) // 2]
        lungo = math.hypot(b[0] - a[0], b[2] - a[2])
        px = (a[0] + b[0]) / 2 + r[0] * verso * (largo + 50)
        pz = (a[2] + b[2]) / 2 + r[2] * verso * (largo + 50)
        py = (a[1] + b[1]) / 2
        ca, sa = math.cos(ang), math.sin(ang)
        angoli = [(px + ca * u - sa * w, pz + sa * u + ca * w)
                  for u in (-lungo / 2, 0, lungo / 2) for w in (-35, 0, 35)]
        if not all(self.all_asciutto(x, z) for x, z in angoli):
            return
        self.paddock = (px, pz, ang)
        self._piazzale(px, py, pz, lungo, 70, ang, M_PIANO, (0.30, 0.31, 0.34), g)
        for fila in (-18, 12):
            for j, u in enumerate(range(int(-lungo / 2) + 12, int(lungo / 2) - 12, 26)):
                x = px + ca * u - sa * fila
                z = pz + sa * u + ca * fila
                col = SQUADRE[(j + (fila > 0) * 5) % len(SQUADRE)]
                self.scatola(x, py + 0.2, z, 20, 9, 6 + (j % 3), ang, col,
                             0.5 if self.notte else 0.0, _mix(col, (1, 1, 1), 0.35))

    def _garage(self, x, y, z, lungo, ang, corsia: float, squadra) -> None:
        """Un pezzo dell'edificio dei box: i garage a piano terra con i portoni
        aperti sulla corsia, la fascia col colore della squadra, il piano delle
        vetrate e il tetto che sporge sulla corsia. `corsia` e' il lato (+1 o
        -1, lungo l'asse corto) che guarda la corsia dei box."""
        ca, sa = math.cos(ang), math.sin(ang)
        notte = self.notte

        def P(u, w, h):
            return (x + ca * u - sa * w, y + h, z + sa * u + ca * w)
        muro = (0.80, 0.81, 0.84)
        self.scatola(x, y, z, lungo, 16, 5.0, ang, muro, 0.0, (0.55, 0.56, 0.58))
        self.scatola(x, y + 5.0, z, lungo, 15.0, 4.2, ang, (0.14, 0.20, 0.27),
                     0.9 if notte else 0.0, (0.55, 0.56, 0.58), M_TETTO, M_VETRO)
        # il tetto sporge di due metri verso la corsia
        self.scatola(x - sa * corsia * 1.5, y + 9.2, z + ca * corsia * 1.5, lungo + 0.1, 19.0,
                     0.7, ang, (0.88, 0.89, 0.91), 0.0, (0.86, 0.87, 0.89))
        wl = corsia * 8.06
        nor = (-sa * corsia, 0.0, ca * corsia)
        n = max(1, int(lungo // 6.5))
        L = lungo / 2
        for k in range(n):
            u0 = -L + k * lungo / n + 0.6
            u1 = -L + (k + 1) * lungo / n - 0.6
            # dentro al garage: scuro di giorno, acceso di notte
            self.quad(P(u0, wl, 0.1), P(u1, wl, 0.1), P(u1, wl, 4.1), P(u0, wl, 4.1),
                      (0.13, 0.14, 0.16), 2.5 if notte else 0.0, nor)
        self.quad(P(-L, wl, 4.3), P(L, wl, 4.3), P(L, wl, 4.95), P(-L, wl, 4.95), squadra,
                  0.8 if notte else 0.0, nor)

    def _piazzale(self, x, y, z, lungo, largo, ang, mat, col, glow=0.0) -> None:
        """Un rettangolo piatto appoggiato sul terreno (parcheggi, paddock)."""
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(-lungo / 2, -largo / 2), (lungo / 2, -largo / 2), (lungo / 2, largo / 2),
               (-lungo / 2, largo / 2)]
        q = [(x + ca * u - sa * w, z + sa * u + ca * w) for u, w in pts]
        alto = max([self.terra(px, pz) for px, pz in q] + [y]) + 0.15
        self.quad(*[(px, alto, pz) for px, pz in q], col, glow, (0, 1, 0), mat)
        # un gradino sotto, cosi' non resta sospeso sui pendii
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]
            ya, yb = self.terra(*a) - 0.3, self.terra(*b) - 0.3
            self.quad((a[0], ya, a[1]), (b[0], yb, b[1]), (b[0], alto, b[1]),
                      (a[0], alto, a[1]), (0.40, 0.40, 0.40), 0.0)

    # --------------------------------------------------------------- tribune
    def _tribuna(self, i: int, lato: float, lungo: float, colore) -> bool:
        p, r, fw = self.P[i], self.R[i], self.F[i]
        dist = MEZZA_PISTA + CORDOLO + self.fuga + 6
        x0, z0 = p[0] + r[0] * lato * dist, p[2] + r[2] * lato * dist
        # dietro a una tribuna in un tornante c'e' l'altro pezzo di pista
        for u in (-lungo / 2, 0.0, lungo / 2):
            for v in (4.0, 18.0):
                x = x0 + fw[0] * u + r[0] * lato * v
                z = z0 + fw[2] * u + r[2] * lato * v
                if self.vicino(x, z, 40.0)[0] < MEZZA_PISTA + CORDOLO + self.fuga + 2:
                    return False
        y = self.terra(x0, z0) - 0.3
        prof = 18.0
        basso, alto = 1.5, 13.0
        fx, fz = fw[0], fw[2]
        rx, rz = r[0] * lato, r[2] * lato

        def pt(u, v, h):
            return (x0 + fx * u + rx * v, y + h, z0 + fz * u + rz * v)
        L = lungo / 2
        a, b = pt(-L, 0, basso), pt(L, 0, basso)
        c, d = pt(L, prof, alto), pt(-L, prof, alto)
        g = 0.7 if self.notte else 0.0
        grigio = (0.62, 0.63, 0.66)
        if self.dettaglio:
            self._gradinate(pt, L, prof, basso, alto, colore, g, (rx, rz), (fx, fz))
        else:
            self.quad(a, b, c, d, colore, g, None, M_FOLLA)
            self.quad(pt(-L, 0, 0), a, d, pt(-L, prof, 0), grigio, 0.0, (-fx, 0, -fz))
            self.quad(pt(L, 0, 0), b, c, pt(L, prof, 0), grigio, 0.0, (fx, 0, fz))
        self.quad(pt(-L, 0, 0), pt(L, 0, 0), b, a, grigio, g, (-rx, 0, -rz))
        self.quad(pt(-L, prof, 0), pt(L, prof, 0), c, d, grigio, 0.0, (rx, 0, rz))
        self.quad(pt(-L, prof * 0.3, alto + 5), pt(L, prof * 0.3, alto + 5),
                  pt(L, prof + 1, alto + 4), pt(-L, prof + 1, alto + 4), (0.90, 0.91, 0.93), g,
                  None, M_TETTO)
        if self.dettaglio:
            # il bordo del tetto nel colore della tribuna, e i piloni dietro
            self.quad(pt(-L, prof * 0.3, alto + 4.3), pt(L, prof * 0.3, alto + 4.3),
                      pt(L, prof * 0.3, alto + 5), pt(-L, prof * 0.3, alto + 5),
                      _mix(colore, (1, 1, 1), 0.15), g, (-rx, 0, -rz))
            ang = math.atan2(fz, fx)
            k = max(2, int(lungo // 14) + 1)
            for j in range(k):
                u = -L + 1.0 + (lungo - 2.0) * j / (k - 1)
                x, yy, z = pt(u, prof + 0.4, 0)
                self.scatola(x, y, z, 0.7, 0.7, alto + 4.2, ang, (0.55, 0.56, 0.60))
        return True

    def _gradinate(self, pt, L, prof, basso, alto, colore, g, r, f) -> None:
        """I gradoni di una tribuna, con la gente seduta e le scale grigie che
        salgono fra i settori; i fianchi seguono gli scalini."""
        n = 10
        grigio = (0.62, 0.63, 0.66)
        scala = (0.72, 0.72, 0.74)
        dietro = (-r[0], 0.0, -r[1])
        su = (0.0, 1.0, 0.0)
        settori = max(1, int(2 * L // 18))
        corsie = [-L + 2 * L * s / settori for s in range(1, settori)]
        for k in range(n):
            v0, v1 = prof * k / n, prof * (k + 1) / n
            h0 = basso + (alto - basso) * k / n
            h1 = basso + (alto - basso) * (k + 1) / n
            # l'alzata e la pedata, con la gente
            self.quad(pt(-L, v0, h0), pt(L, v0, h0), pt(L, v0, h1), pt(-L, v0, h1),
                      _mix(colore, (0, 0, 0), 0.25), g, dietro, M_FOLLA)
            self.quad(pt(-L, v0, h1), pt(L, v0, h1), pt(L, v1, h1), pt(-L, v1, h1), colore, g,
                      su, M_FOLLA)
            for u in corsie:
                self.quad(pt(u - 0.7, v0 - 0.02, h1 + 0.03), pt(u + 0.7, v0 - 0.02, h1 + 0.03),
                          pt(u + 0.7, v1, h1 + 0.03), pt(u - 0.7, v1, h1 + 0.03), scala, g, su)
            for lato, nor in ((-L, (-f[0], 0, -f[1])), (L, (f[0], 0, f[1]))):
                self.quad(pt(lato, v0, 0), pt(lato, v1, 0), pt(lato, v1, h1), pt(lato, v0, h1),
                          grigio, 0.0, nor)

    def _tribune_via(self, colori) -> None:
        """Quelle del traguardo, di fronte ai box."""
        verso = -1.0
        if self.box_P:
            mid = self.box_P[len(self.box_P) // 2]
            p, r = self.P[0], self.R[0]
            verso = -1.0 if (mid[0] - p[0]) * r[0] + (mid[2] - p[2]) * r[2] > 0 else 1.0
        for k, i in enumerate(range(-40, 50, 18)):
            self._tribuna(i % self.n, verso, 80.0, colori[k % len(colori)])

    def _tribune(self) -> None:
        colori = [(0.22, 0.34, 0.64), (0.72, 0.18, 0.18), (0.86, 0.74, 0.22), (0.20, 0.54, 0.42)]
        self._tribune_via(colori)
        fatte = []
        for i in range(0, self.n, 3):
            if abs(self.K[i]) > 1.0 / 60.0 and all(abs(i - j) > 120 for j in fatte):
                lato = -1.0 if self.K[i] > 0 else 1.0
                if self._tribuna(i, lato, 70.0, colori[len(fatte) % len(colori)]):
                    fatte.append(i)
            if len(fatte) >= 7:
                break

    # ---------------------------------------------------------------- strade
    def _libero(self, x: float, z: float, margine: float) -> bool:
        d, _ = self.vicino(x, z, margine + 5)
        if d < margine:
            return False
        for b in self.box_P[::4]:
            if (b[0] - x) ** 2 + (b[2] - z) ** 2 < (margine + 30) ** 2:
                return False
        if self.paddock and (self.paddock[0] - x) ** 2 + (self.paddock[1] - z) ** 2 < 120 ** 2:
            return False
        return self.all_asciutto(x, z)

    def _strade(self) -> None:
        """Le strade d'accesso e i parcheggi: in citta' le strade le fa la griglia."""
        self.strade = []
        rng = self.rng
        if self.bioma == "citta":
            return
        partenza = (self.paddock[0], self.paddock[1]) if self.paddock else (self.cx, self.cz)
        g = 0.6 if self.notte else 0.0
        for k in range(3):
            ang = math.atan2(partenza[1] - self.cz, partenza[0] - self.cx) + (k - 1) * 1.1
            x, z = partenza
            punti = []
            for _ in range(200):
                x += math.cos(ang) * 18
                z += math.sin(ang) * 18
                ang += rng.uniform(-0.12, 0.12)
                if math.hypot(x - self.cx, z - self.cz) > self.ext * 1.1:
                    break
                if punti or self._libero(x, z, MEZZA_PISTA + self.fuga + 20):
                    if punti and not self._libero(x, z, MEZZA_PISTA + self.fuga + 20):
                        break
                    punti.append((x, z))
            if len(punti) > 4:
                self.strade.append(punti)
                self._nastro(punti, 7.0, (0.30, 0.31, 0.33), M_STRADA, g)
        # i parcheggi dei tifosi, lungo le strade
        for strada in self.strade:
            for j in range(4, min(len(strada) - 2, 40), 9):
                x, z = strada[j]
                a, b = strada[j - 1], strada[j + 1]
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                ox, oz = -math.sin(ang) * 60, math.cos(ang) * 60
                cx, cz = x + ox, z + oz
                if self._libero(cx, cz, 90):
                    mat = M_PARCHEGGIO
                    col = (0.30, 0.31, 0.33) if self.bioma == "deserto" else (0.36, 0.37, 0.38)
                    self._piazzale(cx, self.terra(cx, cz), cz, 110, 70, ang, mat, col, g)

    def _nastro(self, punti, largo, col, mat, glow=0.0) -> None:
        # un rettilineo lungo, appoggiato al terreno solo agli estremi, finisce
        # sotto alle colline che ha in mezzo: lo si spezza ogni quindici metri
        fitti = [punti[0]]
        for b in punti[1:]:
            a = fitti[-1]
            pezzi = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 15.0))
            fitti += [(a[0] + (b[0] - a[0]) * t / pezzi, a[1] + (b[1] - a[1]) * t / pezzi)
                      for t in range(1, pezzi + 1)]
        punti = fitti
        for k in range(len(punti) - 1):
            a, b = punti[k], punti[k + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dx, dz) or 1.0
            rx, rz = -dz / d * largo / 2, dx / d * largo / 2
            # sopra all'acqua la strada e' un ponte: non ci si tuffa
            ya = max(self.terra(*a), LIVELLO_ACQUA + 0.4) + 0.6
            yb = max(self.terra(*b), LIVELLO_ACQUA + 0.4) + 0.6
            self.quad((a[0] - rx, ya, a[1] - rz), (b[0] - rx, yb, b[1] - rz),
                      (b[0] + rx, yb, b[1] + rz), (a[0] + rx, ya, a[1] + rz),
                      col, glow, (0, 1, 0), mat)

    # --------------------------------------------------------------- aeroporto
    def _aeroporto(self) -> None:
        """Un circuito disegnato sul piazzale di un aeroporto, come a Tempelhof.

        Sotto la pista una distesa di cemento a lastre; da una parte il
        terminal lungo e curvo, con gli hangar; dall'altra, nell'erba, le due
        piste di volo con le loro strisce. Tutto allineato al rettilineo del
        traguardo, perche' e' li' che il circuito e' stato disegnato.
        """
        if self.bioma != "aeroporto" or self.osm:
            # con la mappa vera il piazzale, il terminal e le piste ci sono gia'
            return
        f = self.F[0]
        ux, uz = _norm((f[0], 0.0, f[2]))[0], _norm((f[0], 0.0, f[2]))[2]
        vx, vz = -uz, ux

        def locale(x, z):
            dx, dz = x - self.cx, z - self.cz
            return dx * ux + dz * uz, dx * vx + dz * vz

        def mondo(u, v):
            return self.cx + u * ux + v * vx, self.cz + u * uz + v * vz
        us = [locale(p[0], p[2]) for p in self.P]
        u0, u1 = min(p[0] for p in us) - 80, max(p[0] for p in us) + 80
        v0, v1 = min(p[1] for p in us) - 70, max(p[1] for p in us) + 70
        y = max(self.terra(*mondo(u, v)) for u in (u0, u1) for v in (v0, v1)) + 0.02
        # il piazzale, a lastre: una griglia di quadrati appena diversi
        lastra = 40.0
        rng = self.rng
        nu, nv = int((u1 - u0) / lastra) + 1, int((v1 - v0) / lastra) + 1
        for a in range(nu):
            for b in range(nv):
                ua, va = u0 + a * lastra, v0 + b * lastra
                t = rng.uniform(-0.03, 0.03)
                col = tuple(c + t for c in CEMENTO)
                q = [mondo(ua, va), mondo(ua + lastra, va), mondo(ua + lastra, va + lastra),
                     mondo(ua, va + lastra)]
                self.quad(*[(x, y, z) for x, z in q], col, 0.0, (0, 1, 0), M_PIANO)
        # il terminal: un arco lungo di palazzi bassi dietro al piazzale
        g = 0.5 if self.notte else 0.0
        raggio = (u1 - u0) * 0.9
        centro_v = v1 + 40 + raggio
        pezzi = 14
        for k in range(pezzi):
            a = (k - (pezzi - 1) / 2) / pezzi * 1.1
            u = math.sin(a) * raggio
            v = centro_v - math.cos(a) * raggio
            x, z = mondo(u, v)
            ang = math.atan2(uz, ux) + a
            self.scatola(x, self.terra(x, z) - 0.5, z, raggio * 1.1 / pezzi * 1.05, 34, 22,
                         ang, (0.80, 0.74, 0.62), g, (0.52, 0.52, 0.50))
            # gli hangar, sporgenti verso il piazzale
            if k % 3 == 1:
                hx, hz = mondo(u, v - 34)
                self.scatola(hx, self.terra(hx, hz) - 0.5, hz, 60, 40, 16, ang,
                             (0.70, 0.70, 0.68), g * 0.5, (0.45, 0.47, 0.50))
        # le due piste di volo, nell'erba dall'altra parte
        for k, dv in enumerate((180.0, 420.0)):
            v = v0 - dv
            lung = max(1800.0, (u1 - u0) * 1.6)
            a, b = -lung / 2, lung / 2
            q = [mondo(a, v - 30), mondo(b, v - 30), mondo(b, v + 30), mondo(a, v + 30)]
            yy = max(self.terra(x, z) for x, z in q) + 0.05
            self.quad(*[(x, yy, z) for x, z in q], (0.30, 0.31, 0.32), 0.0, (0, 1, 0), M_STRADA)
            passo = 60.0
            u = a + 30
            while u < b - 30:
                q = [mondo(u, v - 0.8), mondo(u + 30, v - 0.8), mondo(u + 30, v + 0.8),
                     mondo(u, v + 0.8)]
                self.quad(*[(x, yy + 0.05, z) for x, z in q], BIANCO, 0.0, (0, 1, 0))
                u += passo
            # la bretella che la collega al piazzale
            x0, z0 = mondo(a + 200 + k * 300, v + 30)
            x1, z1 = mondo(a + 200 + k * 300, v0)
            self._nastro([(x0, z0), (x1, z1)], 22.0, (0.33, 0.34, 0.35), M_STRADA)

    # ------------------------------------------------------------------ citta
    def _citta(self) -> None:
        """Gli isolati: le strade le dipinge lo shader, qui si alzano i palazzi."""
        if self.bioma != "citta":
            return
        rng = self.rng
        B = BLOCCO
        strada = 16.0
        k0 = int(self.ext / B)
        mediterranea = self.track.id in ("monaco", "baku", "madrid", "genova", "anhembi")
        tinte = ([(0.86, 0.78, 0.66), (0.80, 0.56, 0.42), (0.90, 0.86, 0.78), (0.74, 0.70, 0.62)]
                 if mediterranea else
                 [(0.62, 0.64, 0.68), (0.72, 0.72, 0.70), (0.52, 0.55, 0.60), (0.80, 0.80, 0.78)])
        for ix in range(-k0, k0 + 1):
            for iz in range(-k0, k0 + 1):
                bx, bz = self.cx + (ix + 0.5) * B, self.cz + (iz + 0.5) * B
                interno = B - strada
                tipo = rng.random()
                centro = math.hypot(bx - self.cx, bz - self.cz) / (self.span * 0.8)
                # l'isolato si divide in due o quattro lotti
                parti = 2 if tipo < 0.5 else 1
                lato = interno / parti
                for u in range(parti):
                    for v in range(parti):
                        lx = bx - interno / 2 + (u + 0.5) * lato
                        lz = bz - interno / 2 + (v + 0.5) * lato
                        # vicino alla pista il palazzo si stringe fin quasi ai
                        # muri: in un circuito cittadino le case stanno li'
                        libero = MEZZA_PISTA + CORDOLO + self.fuga + 5
                        d, _ = self.vicino(lx, lz, lato + libero + 10)
                        largo = min(lato, 2.0 * (d - libero) / 1.45)
                        if largo < 14 or not self._libero(lx, lz, libero):
                            continue
                        if rng.random() < 0.10:
                            # un giardino fra i palazzi
                            for _ in range(5):
                                self._chioma(lx + rng.uniform(-lato / 3, lato / 3),
                                             lz + rng.uniform(-lato / 3, lato / 3),
                                             rng.uniform(4, 6), (0.20, 0.38, 0.16))
                            continue
                        alto = 10 + rng.random() ** 2.2 * 80 * max(0.3, 1.25 - centro)
                        col = rng.choice(tinte)
                        acceso = (0.25 + rng.random() * 0.5) if self.notte else 0.0
                        w = largo - rng.uniform(4, 10)
                        y = self.terra(lx, lz) - 0.5
                        self.scatola(lx, y, lz, w, w * rng.uniform(0.7, 1.0), alto, 0.0, col,
                                     acceso, _mix(col, (0.3, 0.3, 0.3), 0.25))
                        if alto > 25 and rng.random() < 0.6:
                            # gli impianti sul tetto: da sopra fanno la citta'
                            self.scatola(lx + rng.uniform(-w / 5, w / 5), y + alto,
                                         lz + rng.uniform(-w / 5, w / 5), w * 0.3, w * 0.25,
                                         3.0, 0.0, (0.55, 0.56, 0.58))

    # ------------------------------------------------------ la mappa vera
    def _mappa_osm(self, G: int, passo: float, x0: float, z0: float) -> tuple:
        """Stende le aree della mappa sui vertici del terreno.

        Restituisce la famiglia di suolo di ogni vertice e quanto e' acqua
        (0..1, sfumata sulla riva). Le aree si riempiono riga per riga, come
        si colora un disegno: per ogni riga della griglia si trovano i punti
        in cui il bordo la attraversa, e fra un ingresso e un'uscita si e'
        dentro.
        """
        o = self.osm
        CL = [[C_NIENTE] * (G + 1) for _ in range(G + 1)]
        for chiave, classe in _STESURA:
            for poli in o[chiave]:
                self._riempi(CL, poli, classe, G, passo, x0, z0)
        # i fiumi disegnati come linee: acqua per mezza larghezza di qua e di la'
        for linea, largo in o["fiumi"]:
            for k in range(len(linea) - 1):
                self._striscia(CL, linea[k], linea[k + 1], largo / 2 + passo * 0.4,
                               C_ACQUA, G, passo, x0, z0)
        mare = self._mare_da_costa(G, passo, x0, z0)
        acqua = [[1.0 if (CL[i][j] == C_ACQUA or (mare and mare[i][j])) else 0.0
                  for j in range(G + 1)] for i in range(G + 1)]
        for i in range(G + 1):
            for j in range(G + 1):
                if acqua[i][j] and CL[i][j] != C_ACQUA:
                    CL[i][j] = C_ACQUA
        # la riva si sfuma su un giro di vertici, cosi' non viene a gradini
        liscia = [[0.0] * (G + 1) for _ in range(G + 1)]
        for i in range(G + 1):
            for j in range(G + 1):
                tot = n = 0
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        a, b = i + di, j + dj
                        if 0 <= a <= G and 0 <= b <= G:
                            tot += acqua[a][b]
                            n += 1
                liscia[i][j] = _smooth((tot / n - 0.2) / 0.6)
        return CL, liscia

    @staticmethod
    def _riempi(CL, poli, classe, G, passo, x0, z0) -> None:
        if len(poli) < 3:
            return
        zs = [p[1] for p in poli]
        j0 = max(0, int((min(zs) - z0) / passo))
        j1 = min(G, int((max(zs) - z0) / passo) + 1)
        n = len(poli)
        for j in range(j0, j1 + 1):
            z = z0 + j * passo
            tagli = []
            for k in range(n):
                a, b = poli[k], poli[(k + 1) % n]
                if (a[1] <= z) != (b[1] <= z):
                    tagli.append(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
            tagli.sort()
            for k in range(0, len(tagli) - 1, 2):
                i0 = max(0, int(math.ceil((tagli[k] - x0) / passo)))
                i1 = min(G, int(math.floor((tagli[k + 1] - x0) / passo)))
                for i in range(i0, i1 + 1):
                    CL[i][j] = classe

    @staticmethod
    def _striscia(CL, a, b, r, classe, G, passo, x0, z0) -> None:
        i0 = max(0, int((min(a[0], b[0]) - r - x0) / passo))
        i1 = min(G, int((max(a[0], b[0]) + r - x0) / passo) + 1)
        j0 = max(0, int((min(a[1], b[1]) - r - z0) / passo))
        j1 = min(G, int((max(a[1], b[1]) + r - z0) / passo) + 1)
        dx, dz = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dz * dz or 1e-9
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                x, z = x0 + i * passo, z0 + j * passo
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / l2))
                if (x - a[0] - dx * t) ** 2 + (z - a[1] - dz * t) ** 2 <= r * r:
                    CL[i][j] = classe

    def _mare_da_costa(self, G, passo, x0, z0):
        """Da che parte della linea di costa c'e' il mare, vertice per vertice.

        In OpenStreetMap la costa si percorre con la terra a sinistra e il
        mare a destra. Si guarda da che parte stanno i vertici vicini alla
        costa, e poi quel verdetto si allarga a tutta la griglia, un giro di
        vertici alla volta: ogni vertice prende il lato del pezzo di costa
        che gli arriva per primo, che e' il piu' vicino.
        """
        costa = [c for c in self.osm["costa"] if len(c) >= 2]
        if not costa:
            return None
        lato = {}
        vicino = {}
        r = passo * 1.6
        for c in costa:
            for k in range(len(c) - 1):
                a, b = c[k], c[k + 1]
                ex, ez = b[0] - a[0], b[1] - a[1]
                l2 = ex * ex + ez * ez or 1e-9
                i0 = max(0, int((min(a[0], b[0]) - r - x0) / passo))
                i1 = min(G, int((max(a[0], b[0]) + r - x0) / passo) + 1)
                j0 = max(0, int((min(a[1], b[1]) - r - z0) / passo))
                j1 = min(G, int((max(a[1], b[1]) + r - z0) / passo) + 1)
                for i in range(i0, i1 + 1):
                    for j in range(j0, j1 + 1):
                        x, z = x0 + i * passo, z0 + j * passo
                        t = max(0.0, min(1.0, ((x - a[0]) * ex + (z - a[1]) * ez) / l2))
                        d = (x - a[0] - ex * t) ** 2 + (z - a[1] - ez * t) ** 2
                        if d > r * r or d >= vicino.get((i, j), 1e18):
                            continue
                        vicino[(i, j)] = d
                        # in coordinate da carta (nord = -z): a destra e' mare
                        lato[(i, j)] = ex * (-(z - a[1])) - (-ez) * (x - a[0]) < 0
        if not lato:
            return None
        mare = [[None] * (G + 1) for _ in range(G + 1)]
        coda = []
        for (i, j), m in lato.items():
            mare[i][j] = m
            coda.append((i, j))
        testa = 0
        while testa < len(coda):
            i, j = coda[testa]
            testa += 1
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a <= G and 0 <= b <= G and mare[a][b] is None:
                    mare[a][b] = mare[i][j]
                    coda.append((a, b))
        somma = [0.0, 0.0]
        quanti = 0
        for i in range(G + 1):
            for j in range(G + 1):
                if mare[i][j]:
                    somma[0] += x0 + i * passo - self.cx
                    somma[1] += z0 + j * passo - self.cz
                    quanti += 1
        if quanti > (G + 1) ** 2 * 0.02:
            d = math.hypot(*somma) or 1.0
            self.mare_dir = (somma[0] / d, somma[1] / d)
            punti = [p for c in costa for p in c]
            self.mare_c = sum(p[0] * self.mare_dir[0] + p[1] * self.mare_dir[1]
                              for p in punti) / len(punti)
        return mare

    def _suolo(self, classe: int, mat_base: int, base) -> tuple:
        """Il materiale e il colore di un pezzo di terreno, dalla sua famiglia."""
        if classe == C_URBANO:
            return M_CITTA, (0.55, 0.55, 0.53)
        if classe == C_VERDE:
            return M_TERRA, (0.33, 0.49, 0.23)
        if classe == C_CAMPI:
            return M_TERRA, (0.40, 0.50, 0.26)
        if classe == C_SABBIA:
            return M_SABBIA, (0.82, 0.74, 0.56)
        if classe == C_BOSCO:
            return M_TERRA, (0.26, 0.40, 0.19)
        if mat_base == M_CITTA:
            return M_CITTA, (0.52, 0.53, 0.51)
        return mat_base, base

    def _lontano_da_pista(self, punti, margine: float) -> bool:
        return all(self.vicino(x, z, margine + 5)[0] >= margine for x, z in punti)

    @staticmethod
    def _triangola(poli: list) -> list:
        """Un poligono semplice in triangoli, tagliando le orecchie una a una."""
        n = len(poli)
        if n < 3:
            return []
        area = sum(poli[k][0] * poli[(k + 1) % n][1] - poli[(k + 1) % n][0] * poli[k][1]
                   for k in range(n))
        idx = list(range(n)) if area > 0 else list(range(n))[::-1]
        tri = []

        def dentro(p, a, b, c):
            d1 = (p[0] - b[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (p[1] - b[1])
            d2 = (p[0] - c[0]) * (b[1] - c[1]) - (b[0] - c[0]) * (p[1] - c[1])
            d3 = (p[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (p[1] - a[1])
            return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

        giri = 0
        while len(idx) > 3 and giri < n * n:
            giri += 1
            m = len(idx)
            for k in range(m):
                i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
                a, b, c = poli[i0], poli[i1], poli[i2]
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 0:
                    continue
                if any(dentro(poli[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                    continue
                tri.append((i0, i1, i2))
                idx.pop(k)
                break
            else:
                break
        if len(idx) == 3:
            tri.append(tuple(idx))
        return tri

    def _osm_costruito(self) -> None:
        """Palazzi, strade, ferrovie e parcheggi veri."""
        o = self.osm
        g = 0.6 if self.notte else 0.0
        margine = MEZZA_PISTA + CORDOLO + self.fuga + 2.0
        box = self.box_P[::3]

        def vicino_ai_box(x, z):
            if any((b[0] - x) ** 2 + (b[2] - z) ** 2 < 32 ** 2 for b in box):
                return True
            pd = getattr(self, "paddock", None)
            return bool(pd) and (pd[0] - x) ** 2 + (pd[1] - z) ** 2 < 110 ** 2

        lim = self.t_ext
        dentro = lambda x, z: abs(x - self.cx) < lim and abs(z - self.cz) < lim  # noqa: E731
        for poli, largo in o["strade"]:
            punti = [p for p in poli if dentro(*p)]
            tratto = []
            for p in punti + [None]:
                if p is not None and self.vicino(p[0], p[1], margine + largo)[0] >= margine + largo / 2:
                    tratto.append(p)
                    continue
                if len(tratto) >= 2:
                    col = (0.36, 0.37, 0.39) if largo >= 11 else (0.30, 0.31, 0.33)
                    self._nastro(tratto, largo, col, M_STRADA, g)
                tratto = []
        for linea in o["ferrovie"]:
            punti = [p for p in linea if dentro(*p)]
            if len(punti) >= 2 and self._lontano_da_pista(punti[::4], margine):
                self._nastro(punti, 4.0, (0.38, 0.35, 0.31), M_PIANO)
        for poli in o["parcheggi"]:
            if not all(dentro(*p) for p in poli) or not self._lontano_da_pista(poli, margine):
                continue
            y = max(self.terra(x, z) for x, z in poli) + 0.2
            for a, b, c in self._triangola(poli):
                self.tri((poli[a][0], y, poli[a][1]), (poli[b][0], y, poli[b][1]),
                         (poli[c][0], y, poli[c][1]), (0.34, 0.35, 0.37), g, (0, 1, 0),
                         M_PARCHEGGIO)
        # i piazzali di cemento - quello di un aeroporto, le piazze pedonali -
        # anche sotto la pista: ci si corre sopra
        for poli in o.get("piazzali", []):
            if len(poli) < 3 or not all(dentro(*p) for p in poli):
                continue
            y = max(self.terra(x, z) for x, z in poli) + 0.05
            for a, b, c in self._triangola(poli):
                self.tri((poli[a][0], y, poli[a][1]), (poli[b][0], y, poli[b][1]),
                         (poli[c][0], y, poli[c][1]), (0.58, 0.58, 0.56), g, (0, 1, 0),
                         M_PIANO)
        mediterranea = self.track.id in ("monaco", "baku", "madrid", "barcelona")
        tinte = ([(0.86, 0.78, 0.66), (0.80, 0.56, 0.42), (0.90, 0.86, 0.78), (0.74, 0.70, 0.62)]
                 if mediterranea else
                 [(0.62, 0.64, 0.68), (0.72, 0.72, 0.70), (0.52, 0.55, 0.60), (0.80, 0.80, 0.78),
                  (0.66, 0.50, 0.42)])
        fatti = 0
        # prima i palazzi piu' vicini alla pista: e' la' che si guarda
        edifici = sorted(o["edifici"], key=lambda e: (e[0][0][0] - self.cx) ** 2
                         + (e[0][0][1] - self.cz) ** 2)
        for poli, alto in edifici:
            if fatti >= 12000 or len(poli) < 3 or not all(dentro(*p) for p in poli):
                continue
            cx = sum(p[0] for p in poli) / len(poli)
            cz = sum(p[1] for p in poli) / len(poli)
            if vicino_ai_box(cx, cz) or not self._lontano_da_pista(poli, margine):
                continue
            if not self.all_asciutto(cx, cz):
                continue
            y = min(self.terra(x, z) for x, z in poli) - 0.4
            h = alto + (self.terra(cx, cz) - y)
            tinta = tinte[int(abs(cx * 7.3 + cz * 3.1)) % len(tinte)]
            acceso = (0.25 + (int(abs(cx + cz)) % 5) * 0.1) if self.notte else 0.0
            self._edificio(poli, y, h, tinta, acceso)
            fatti += 1

    def _edificio(self, poli, y, alto, col, acceso) -> None:
        tetto = _mix(col, (0.3, 0.3, 0.3), 0.25)
        for a, b, c in self._triangola(poli):
            self.tri((poli[a][0], y + alto, poli[a][1]), (poli[b][0], y + alto, poli[b][1]),
                     (poli[c][0], y + alto, poli[c][1]), tetto, 0.0, (0, 1, 0), M_TETTO)
        cx = sum(p[0] for p in poli) / len(poli)
        cz = sum(p[1] for p in poli) / len(poli)
        muro = _mix(col, (0, 0, 0), 0.12)
        n = len(poli)
        for k in range(n):
            a, b = poli[k], poli[(k + 1) % n]
            ex, ez = b[0] - a[0], b[1] - a[1]
            nor = _norm((ez, 0.0, -ex))
            if nor[0] * ((a[0] + b[0]) / 2 - cx) + nor[2] * ((a[1] + b[1]) / 2 - cz) < 0:
                nor = (-nor[0], 0.0, -nor[2])
            self.quad((a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + alto, b[1]),
                      (a[0], y + alto, a[1]), muro, acceso, nor)

    # ----------------------------------------------------------------- alberi
    def _chioma(self, x: float, z: float, r: float, col, alto: float | None = None,
                fitto: bool = False) -> None:
        """Un albero visto dall'alto: una chioma tonda, bassa, a facce."""
        if self.dettaglio:
            self._albero(x, z, r, col, alto, fitto)
            return
        y = self.terra(x, z)
        alto = alto or r * 1.8
        lati = 7
        a0 = self.rng.random()
        anello = [(x + math.cos(a0 + k * 2 * math.pi / lati) * r, y + alto * 0.45,
                   z + math.sin(a0 + k * 2 * math.pi / lati) * r) for k in range(lati)]
        basso = [(x + math.cos(a0 + (k + 0.5) * 2 * math.pi / lati) * r * 0.7, y + alto * 0.1,
                  z + math.sin(a0 + (k + 0.5) * 2 * math.pi / lati) * r * 0.7) for k in range(lati)]
        cima = (x, y + alto, z)
        for k in range(lati):
            a, b = anello[k], anello[(k + 1) % lati]
            self.tri(a, b, cima, col, 0.0, None, M_CHIOMA)
            c = basso[k]
            nor = _norm((c[0] - x, -0.3 * r, c[2] - z))
            self.tri(a, c, b, _mix(col, (0, 0, 0), 0.2), 0.0, nor, M_CHIOMA)

    def _alberi(self) -> None:
        rng = self.rng
        passo = self.t_passo
        x0, z0 = self.cx - self.t_ext, self.cz - self.t_ext
        verdi = [(0.16, 0.32, 0.13), (0.20, 0.38, 0.15), (0.13, 0.28, 0.12), (0.24, 0.40, 0.17)]
        tetto = 5200
        fatti = 0
        # i boschi: fitti, chiome che si toccano
        celle = sorted(self.bosco_celle, key=lambda c: self.t_D[c[0]][c[1]])
        per_cella = max(1, int((passo / 11.0) ** 2))
        B = self.t_B
        for gx, gz in celle:
            for _ in range(per_cella):
                if fatti >= tetto:
                    break
                fx, fz = rng.random(), rng.random()
                a = B[gx][gz] + (B[gx + 1][gz] - B[gx][gz]) * fx
                b = B[gx][gz + 1] + (B[gx + 1][gz + 1] - B[gx][gz + 1]) * fx
                if rng.random() > a + (b - a) * fz:
                    continue
                x = x0 + (gx + fx) * passo
                z = z0 + (gz + fz) * passo
                self._chioma(x, z, rng.uniform(5.5, 8.5), rng.choice(verdi), None, True)
                fatti += 1
        # gli alberi sparsi e i filari lungo le strade
        sparsi = {"parco": 700, "bosco": 500, "dune": 260}.get(self.bioma, 0)
        tentativi = 0
        CL = self.t_CL
        if CL:
            sparsi = 1400
        while sparsi > 0 and tentativi < 12000 and fatti < tetto + 1400:
            tentativi += 1
            x = self.cx + rng.uniform(-self.ext, self.ext)
            z = self.cz + rng.uniform(-self.ext, self.ext)
            if CL:
                i = int(round((x - x0) / passo))
                j = int(round((z - z0) / passo))
                if not (0 <= i <= self.t_G and 0 <= j <= self.t_G) or CL[i][j] != C_VERDE:
                    continue
            if not self._libero(x, z, MEZZA_PISTA + self.fuga + 14):
                continue
            r = rng.uniform(3.0, 6.5) if self.bioma != "dune" else rng.uniform(1.8, 3.0)
            self._chioma(x, z, r, rng.choice(verdi))
            sparsi -= 1
            fatti += 1
        for strada in self.strade:
            for j in range(0, len(strada) - 1, 3):
                if self.bioma == "deserto" or rng.random() < 0.55:
                    continue
                a, b = strada[j], strada[j + 1]
                dx, dz = b[0] - a[0], b[1] - a[1]
                d = math.hypot(dx, dz) or 1.0
                for s in (-1, 1):
                    x, z = a[0] - dz / d * 8 * s, a[1] + dx / d * 8 * s
                    if self._libero(x, z, MEZZA_PISTA + self.fuga + 10):
                        self._chioma(x, z, rng.uniform(3.5, 5.0), rng.choice(verdi))
        # nel deserto le palme stanno dove c'e' l'uomo: paddock e strade
        if self.bioma == "deserto" and self.paddock:
            px, pz, _ = self.paddock
            for _ in range(60):
                x, z = px + rng.uniform(-260, 260), pz + rng.uniform(-260, 260)
                if self._libero(x, z, MEZZA_PISTA + self.fuga + 10):
                    self._chioma(x, z, rng.uniform(3.0, 4.0), (0.28, 0.42, 0.18), 10.0)

    # ------------------------------------------------- alberi con il dettaglio
    def _albero(self, x: float, z: float, r: float, col, alto: float | None, fitto: bool) -> None:
        """Un albero vero: il tronco (nei boschi fitti non si vede, e si
        risparmia) e la chioma tonda e bitorzoluta; nei boschi di montagna
        anche gli abeti, e nel deserto le palme."""
        rng = self.rng
        y = self.terra(x, z)
        if self.bioma == "deserto" and alto:
            self._palma(x, y, z, r, col, alto)
            return
        alto = alto or r * 1.8
        tronco = (0.30, 0.23, 0.16)
        if self.bioma == "bosco" and rng.random() < 0.35:
            scuro = _mix(col, (0.02, 0.10, 0.06), 0.35)
            if not fitto:
                self._tronco(x, y, z, r * 0.08, alto * 0.35, tronco)
            self._cono(x, y + alto * 0.18, z, r * 0.9, alto * 0.62, scuro)
            self._cono(x, y + alto * 0.55, z, r * 0.62, alto * 0.62, scuro)
            return
        if not fitto:
            self._tronco(x, y, z, r * 0.09, alto * 0.5, tronco)
        self._palla(x, y + alto * 0.62, z, r, alto * 0.42, col)

    def _tronco(self, x, y, z, r, alto, col, lati: int = 5) -> None:
        a0 = self.rng.random()
        for k in range(lati):
            a, b = a0 + k * 2 * math.pi / lati, a0 + (k + 1) * 2 * math.pi / lati
            na, nb = (math.cos(a), 0.0, math.sin(a)), (math.cos(b), 0.0, math.sin(b))
            pa0 = (x + na[0] * r, y - 0.3, z + na[2] * r)
            pb0 = (x + nb[0] * r, y - 0.3, z + nb[2] * r)
            pa1 = (x + na[0] * r * 0.65, y + alto, z + na[2] * r * 0.65)
            pb1 = (x + nb[0] * r * 0.65, y + alto, z + nb[2] * r * 0.65)
            self.tri(pa0, pb0, pb1, col, 0.0, (na, nb, nb))
            self.tri(pa0, pb1, pa1, col, 0.0, (na, nb, na))

    def _cono(self, x, y, z, r, alto, col, lati: int = 7) -> None:
        """Un palco di abete: il cono con la gonna scura sotto."""
        a0 = self.rng.random()
        cima = (x, y + alto, z)
        base = []
        for k in range(lati):
            a = a0 + k * 2 * math.pi / lati
            rr = r * self.rng.uniform(0.88, 1.12)
            base.append(((x + math.cos(a) * rr, y, z + math.sin(a) * rr),
                         _norm((math.cos(a) * alto, r, math.sin(a) * alto))))
        sotto = _mix(col, (0, 0, 0), 0.35)
        centro = (x, y + alto * 0.12, z)
        for k in range(lati):
            (pa, na), (pb, nb) = base[k], base[(k + 1) % lati]
            self.tri(pa, pb, cima, col, 0.0, (na, nb, (0.0, 1.0, 0.0)), M_CHIOMA)
            self.tri(pa, centro, pb, sotto, 0.0, (0.0, -1.0, 0.0), M_CHIOMA)

    def _palla(self, x, yc, z, r, ry, col, lati: int = 7) -> None:
        """Una chioma: un ellissoide a facce, con i bordi mossi."""
        rng = self.rng
        a0 = rng.random()
        anelli = []
        for t in (0.95, 1.95):          # in radianti dalla cima: 55 e 110 gradi circa
            anello = []
            for k in range(lati):
                a = a0 + (k + 0.5 * (t > 1)) * 2 * math.pi / lati
                j = rng.uniform(0.85, 1.15)
                d = (math.sin(t) * math.cos(a), math.cos(t), math.sin(t) * math.sin(a))
                anello.append(((x + d[0] * r * j, yc + d[1] * ry * j, z + d[2] * r * j),
                               _norm((d[0] / r, d[1] / ry, d[2] / r))))
            anelli.append(anello)
        cima = ((x, yc + ry * rng.uniform(0.9, 1.1), z), (0.0, 1.0, 0.0))
        fondo = ((x, yc - ry * 0.75, z), (0.0, -1.0, 0.0))
        sotto = _mix(col, (0, 0, 0), 0.25)
        su, giu = anelli
        for k in range(lati):
            j = (k + 1) % lati
            self.tri(su[k][0], su[j][0], cima[0], col, 0.0, (su[k][1], su[j][1], cima[1]),
                     M_CHIOMA)
            self.tri(su[k][0], giu[k][0], su[j][0], col, 0.0, (su[k][1], giu[k][1], su[j][1]),
                     M_CHIOMA)
            self.tri(su[j][0], giu[k][0], giu[j][0], sotto, 0.0,
                     (su[j][1], giu[k][1], giu[j][1]), M_CHIOMA)
            self.tri(giu[k][0], fondo[0], giu[j][0], sotto, 0.0,
                     (giu[k][1], fondo[1], giu[j][1]), M_CHIOMA)

    def _palma(self, x, y, z, r, col, alto) -> None:
        """Una palma: il fusto che si piega un poco e il ciuffo di foglie."""
        rng = self.rng
        ang = rng.random() * 2 * math.pi
        piega = rng.uniform(0.6, 1.6)
        mezzo = (x + math.cos(ang) * piega * 0.3, y + alto * 0.5, z + math.sin(ang) * piega * 0.3)
        cima = (x + math.cos(ang) * piega, y + alto, z + math.sin(ang) * piega)
        fusto = (0.42, 0.34, 0.24)
        for a, b, ra, rb in (((x, y - 0.3, z), mezzo, 0.28, 0.22), (mezzo, cima, 0.22, 0.18)):
            for k in range(5):
                t0, t1 = k * 2 * math.pi / 5, (k + 1) * 2 * math.pi / 5
                n0 = (math.cos(t0), 0.0, math.sin(t0))
                n1 = (math.cos(t1), 0.0, math.sin(t1))
                self.quad((a[0] + n0[0] * ra, a[1], a[2] + n0[2] * ra),
                          (a[0] + n1[0] * ra, a[1], a[2] + n1[2] * ra),
                          (b[0] + n1[0] * rb, b[1], b[2] + n1[2] * rb),
                          (b[0] + n0[0] * rb, b[1], b[2] + n0[2] * rb), fusto, 0.0,
                          _norm((n0[0] + n1[0], 0.0, n0[2] + n1[2])))
        lungo = r * 1.5
        for k in range(7):
            a = ang + k * 2 * math.pi / 7 + rng.uniform(-0.2, 0.2)
            d = (math.cos(a), math.sin(a))
            q = (-d[1], d[0])
            m = (cima[0] + d[0] * lungo * 0.5, cima[1] + 0.5, cima[2] + d[1] * lungo * 0.5)
            punta = (cima[0] + d[0] * lungo, cima[1] - 1.4, cima[2] + d[1] * lungo)
            w = 0.75
            self.tri(cima, (m[0] + q[0] * w, m[1], m[2] + q[1] * w), punta, col, 0.0, None,
                     M_CHIOMA)
            self.tri(cima, punta, (m[0] - q[0] * w, m[1], m[2] - q[1] * w), col, 0.0, None,
                     M_CHIOMA)

    # ------------------------------------------------------ lungo le barriere
    def _libero_lungo(self, i: int, lato: float, dist: float, mezzo: float,
                      prof: float) -> bool:
        """Se accanto al punto `i`, a `dist` metri dal centro, c'e' posto per
        qualcosa largo `2 * mezzo` e profondo `prof`: niente altra pista, niente
        acqua, niente box."""
        p, r, fw = self.P[i], self.R[i], self.F[i]
        cx, cz = p[0] + r[0] * lato * dist, p[2] + r[2] * lato * dist
        for u in (-mezzo, 0.0, mezzo):
            for v in (0.0, prof):
                x = cx + fw[0] * u + r[0] * lato * v
                z = cz + fw[2] * u + r[2] * lato * v
                if self.vicino(x, z, 40.0)[0] < dist - 1.0 or not self.all_asciutto(x, z):
                    return False
        return not any((b[0] - cx) ** 2 + (b[2] - cz) ** 2 < 45 ** 2 for b in self.box_P[::3])

    def _cartelloni(self) -> None:
        """I cartelloni pubblicitari sui rettilinei, appena dietro alle barriere,
        rivolti alla pista: il colore dello sponsor con il marchio in mezzo."""
        colori = [(0.82, 0.08, 0.10), (0.05, 0.28, 0.62), (0.96, 0.76, 0.06), (0.10, 0.10, 0.12),
                  (0.02, 0.52, 0.34), (0.94, 0.94, 0.95), (0.92, 0.42, 0.04), (0.42, 0.10, 0.55)]
        passo = max(1, int(round(48.0 / max(0.5, self.track.ds))))
        dist = MEZZA_PISTA + CORDOLO + self.fuga + 2.2
        g = 0.9 if self.notte else 0.0
        k = 0
        for i in range(0, self.n, passo):
            if abs(self.K[i]) > 1.0 / 350.0:
                continue
            lato = 1.0 if (i // passo) % 2 else -1.0
            if not self._libero_lungo(i, lato, dist, 6.5, 1.0):
                continue
            p, r, fw = self.P[i], self.R[i], self.F[i]
            cx, cz = p[0] + r[0] * lato * dist, p[2] + r[2] * lato * dist
            y = self.terra(cx, cz)
            rl = (r[0] * lato, r[2] * lato)

            def P(u, v, h):
                return (cx + fw[0] * u + rl[0] * v, y + h, cz + fw[2] * u + rl[1] * v)
            fondo = colori[k % len(colori)]
            marchio = colori[(k * 3 + 2) % len(colori)]
            if marchio == fondo:
                marchio = colori[(k * 3 + 3) % len(colori)]
            verso_pista = (-rl[0], 0.0, -rl[1])
            self.quad(P(-6, 0, 0.9), P(6, 0, 0.9), P(6, 0, 3.1), P(-6, 0, 3.1), fondo, g,
                      verso_pista)
            self.quad(P(-3.6, -0.03, 1.45), P(3.6, -0.03, 1.45), P(3.6, -0.03, 2.55),
                      P(-3.6, -0.03, 2.55), marchio, g, verso_pista)
            self.quad(P(-6, 0.12, 0.9), P(6, 0.12, 0.9), P(6, 0.12, 3.1), P(-6, 0.12, 3.1),
                      (0.40, 0.41, 0.44), 0.0, (rl[0], 0.0, rl[1]))
            ang = math.atan2(fw[2], fw[0])
            for u in (-5.0, 0.0, 5.0):
                x, _, z = P(u, 0.06, 0.0)
                self.scatola(x, y, z, 0.15, 0.15, 0.9, ang, (0.30, 0.31, 0.34))
            k += 1

    def _postazioni(self) -> None:
        """Le casette dei commissari di percorso, ogni tre o quattrocento metri."""
        passo = max(1, int(round(330.0 / max(0.5, self.track.ds))))
        dist = MEZZA_PISTA + CORDOLO + self.fuga + 3.5
        for i in range(passo // 2, self.n, passo):
            lato = -1.0 if self.K[i] > 0 else 1.0     # all'esterno della curva
            if not self._libero_lungo(i, lato, dist, 1.5, 2.5):
                continue
            p, r, fw = self.P[i], self.R[i], self.F[i]
            x = p[0] + r[0] * lato * (dist + 1.2)
            z = p[2] + r[2] * lato * (dist + 1.2)
            y = self.terra(x, z)
            ang = math.atan2(fw[2], fw[0])
            self.scatola(x, y, z, 2.4, 2.4, 2.5, ang, (0.90, 0.90, 0.92),
                         0.6 if self.notte else 0.0, (0.95, 0.48, 0.06))

    # ------------------------------------------------------------------ fari
    def _fari(self) -> None:
        """Le torri dei fari lungo il giro, per le gare di notte."""
        if not self.notte:
            return
        for k, i in enumerate(range(0, self.n, 24)):
            lato = 1 if k % 2 else -1
            p, r = self.P[i], self.R[i]
            dist = MEZZA_PISTA + CORDOLO + self.fuga + 4
            x, z = p[0] + r[0] * lato * dist, p[2] + r[2] * lato * dist
            y = self.terra(x, z)
            self.scatola(x, y, z, 0.8, 0.8, 26.0, 0.0, (0.35, 0.36, 0.40))
            ang = math.atan2(r[2], r[0])
            self.scatola(x, y + 26.0, z, 2.0, 5.0, 2.2, ang, (1.0, 0.95, 0.80), 1.6,
                         (1.0, 0.95, 0.80), M_PIANO)

    def _portale(self) -> None:
        """Il portale del via, sopra al traguardo."""
        p, r = self.P[0], self.R[0]
        g = 1.0 if self.notte else 0.0
        largo = MEZZA_PISTA + 3.0
        scuro = (0.14, 0.15, 0.18)
        for lato in (-1, 1):
            x, z = p[0] + r[0] * largo * lato, p[2] + r[2] * largo * lato
            self.scatola(x, p[1], z, 1.2, 1.2, 9.0, 0.0, scuro, 0.0, None, M_PIANO)
        ang = math.atan2(r[2], r[0])
        self.scatola(p[0], p[1] + 8.0, p[2], largo * 2 + 1.2, 1.4, 1.6, ang, scuro, g, None,
                     M_PIANO)
        if self.dettaglio:
            # i cinque semafori del via, appesi sotto al portale
            for k in range(-2, 3):
                x, z = p[0] + r[0] * k * 1.3, p[2] + r[2] * k * 1.3
                self.scatola(x, p[1] + 6.6, z, 0.9, 0.6, 1.4, ang, (0.06, 0.06, 0.07), g,
                             None, M_PIANO)

    # --------------------------------------------------------- lungo il giro
    def sul_giro(self, frazione: float, laterale: float = 0.0) -> tuple:
        """(posizione, direzione) a questa frazione del giro, in metri."""
        n = self.n
        f = (frazione % 1.0) * n
        i = int(f) % n
        j = (i + 1) % n
        t = f - int(f)
        a, b = self.P[i], self.P[j]
        r = self.R[i]
        pos = (a[0] + (b[0] - a[0]) * t + r[0] * laterale,
               a[1] + (b[1] - a[1]) * t,
               a[2] + (b[2] - a[2]) * t + r[2] * laterale)
        return pos, self.F[i]
