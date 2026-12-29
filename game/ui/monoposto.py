"""Gli attrezzi con cui si costruiscono le monoposto, dal codice.

Non c'e' un modello scaricato: la macchina si fa a sezioni, come la si
disegnerebbe su un foglio a quadretti partendo dalle quote del regolamento
2026. Qui ci sono le quote, i materiali e i modi di fare una superficie - il
solido che passa per delle sezioni, l'ala col profilo vero, la lastra, il
tubo; le due macchine, Formula 1 e Formula E, stanno in `monoposto_viva`.

Ogni superficie dice di che cosa e' fatta - livrea, carbonio, gomma, cerchio,
casco, halo - e lo shader (`vernice3d`) la colora con i colori della squadra.
La carrozzeria e' smussata (le normali si mediano dove due facce si incontrano
ad angolo dolce), gli spigoli veri restano vivi.

Il riferimento e' quello della macchina: x in avanti (il muso), y in alto,
z a destra; l'origine e' a terra, a meta' fra i due assi.
"""
from __future__ import annotations

import math
from array import array

# i materiali: stessi numeri nello shader delle macchine (`vernice3d`)
(LIVREA, SECONDA, CARBONIO, GOMMA, CERCHIO, CASCO, HALO, VISIERA, METALLO, SPECCHIO, LUCE, TUTA,
 TELECAMERA, LED) = range(14)

PASSO = 3.4            # interasse, metri
CARREGGIATA = 1.58     # fra i centri delle ruote
RAGGIO_RUOTA = 0.355   # 710 mm di diametro
RAGGIO_CERCHIO = 0.235  # diciotto pollici, con la spalla attorno
LUNGHEZZA = 5.6        # da punta a punta, per chi deve sapere quanto e' grande

# le parti che si smussano: la vernice e il casco. Carbonio, gomma e halo no,
# lo spigolo li' e' vero
SMUSSATE = (LIVREA, SECONDA, CASCO)
SMUSSO_COS = math.cos(math.radians(48))


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _croce(u, v):
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def _norm(v):
    d = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / d, v[1] / d, v[2] / d)


class _Mesh:
    # quali parti si smussano, e fino a che angolo: vedi `monoposto_viva`, che
    # ne vuole di piu'
    smussate, smusso = SMUSSATE, SMUSSO_COS

    def __init__(self):
        self.tris = []          # (a, b, c, parte, normale della faccia)

    def tri(self, a, b, c, parte: int, fuori=None) -> None:
        """Un triangolo; `fuori` e' un punto interno: la faccia guarda via da li'."""
        n = _croce(_sub(b, a), _sub(c, a))
        if n[0] * n[0] + n[1] * n[1] + n[2] * n[2] < 1e-16:
            return
        n = _norm(n)
        if fuori is not None:
            m = ((a[0] + b[0] + c[0]) / 3 - fuori[0], (a[1] + b[1] + c[1]) / 3 - fuori[1],
                 (a[2] + b[2] + c[2]) / 3 - fuori[2])
            if n[0] * m[0] + n[1] * m[1] + n[2] * m[2] < 0:
                b, c = c, b
                n = (-n[0], -n[1], -n[2])
        self.tris.append((a, b, c, parte, n))

    def quad(self, a, b, c, d, parte: int, fuori=None) -> None:
        self.tri(a, b, c, parte, fuori)
        self.tri(a, c, d, parte, fuori)

    def loft(self, sezioni: list, parte: int, tappo_davanti=None, tappo_dietro=None) -> None:
        """Un solido che passa per delle sezioni: (x, [(y, z), ...]), tutte con
        lo stesso numero di punti. I tappi hanno la loro parte (o nessuno)."""
        for (x0, s0), (x1, s1) in zip(sezioni, sezioni[1:]):
            n = len(s0)
            cy = (sum(p[0] for p in s0) + sum(p[0] for p in s1)) / (2 * n)
            cz = (sum(p[1] for p in s0) + sum(p[1] for p in s1)) / (2 * n)
            centro = ((x0 + x1) / 2, cy, cz)
            for i in range(n):
                j = (i + 1) % n
                self.quad((x0, s0[i][0], s0[i][1]), (x0, s0[j][0], s0[j][1]),
                          (x1, s1[j][0], s1[j][1]), (x1, s1[i][0], s1[i][1]), parte, centro)
        for (x, s), p, dx in ((sezioni[0], tappo_davanti, -1.0), (sezioni[-1], tappo_dietro, 1.0)):
            if p is None:
                continue
            cy = sum(q[0] for q in s) / len(s)
            cz = sum(q[1] for q in s) / len(s)
            for i in range(len(s)):
                j = (i + 1) % len(s)
                # il tappo guarda fuori dal solido: quello davanti verso il primo
                # estremo, quello dietro verso l'ultimo
                self.tri((x, cy, cz), (x, s[i][0], s[i][1]), (x, s[j][0], s[j][1]), p,
                         (x - dx * 0.5 * (1 if sezioni[0][0] < sezioni[-1][0] else -1), cy, cz))

    def scatola(self, x0, x1, y0, y1, z0, z1, parte: int) -> None:
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        p = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        facce = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
        for f in facce:
            self.quad(*(p[k] for k in f), parte, c)

    def piastra(self, punti: list, spessore: float, parte: int, zc: float = 0.0) -> None:
        """Una lastra sottile col contorno `punti` (nel piano x-y), spessa lungo z
        e centrata in `zc`: paratie, pinne."""
        z0 = zc - spessore / 2
        z1 = zc + spessore / 2
        dentro = (sum(p[0] for p in punti) / len(punti), sum(p[1] for p in punti) / len(punti),
                  zc)
        for z in (z0, z1):
            for i in range(1, len(punti) - 1):
                a, b, c = punti[0], punti[i], punti[i + 1]
                self.tri((a[0], a[1], z), (b[0], b[1], z), (c[0], c[1], z), parte, dentro)
        for i in range(len(punti)):
            j = (i + 1) % len(punti)
            a, b = punti[i], punti[j]
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                      parte, dentro)

    def cilindro_z(self, cx, cy, z0, z1, r, parte: int, lati: int = 14) -> None:
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a))
               for a in (2 * math.pi * k / lati for k in range(lati))]
        c = (cx, cy, (z0 + z1) / 2)
        for i in range(lati):
            j = (i + 1) % lati
            (xa, ya), (xb, yb) = pts[i], pts[j]
            self.quad((xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1), parte, c)
            self.tri((cx, cy, z0), (xa, ya, z0), (xb, yb, z0), parte, c)
            self.tri((cx, cy, z1), (xa, ya, z1), (xb, yb, z1), parte, c)

    def trave(self, a, b, spessore: float, parte: int, lati: int = 6) -> None:
        """Un tubo da a a b: le sospensioni, l'halo."""
        f = _norm(_sub(b, a))
        aiuto = (0.0, 1.0, 0.0) if abs(f[1]) < 0.9 else (1.0, 0.0, 0.0)
        u = _norm(_croce(f, aiuto))
        w = _norm(_croce(f, u))
        giro = [(math.cos(2 * math.pi * k / lati), math.sin(2 * math.pi * k / lati))
                for k in range(lati)]
        pa = [tuple(a[i] + (u[i] * s + w[i] * t) * spessore for i in range(3)) for s, t in giro]
        pb = [tuple(b[i] + (u[i] * s + w[i] * t) * spessore for i in range(3)) for s, t in giro]
        for i in range(lati):
            j = (i + 1) % lati
            # il centro si prende sulla retta, all'altezza della faccia
            m = tuple((a[k] + b[k]) / 2 for k in range(3))
            self.quad(pa[i], pa[j], pb[j], pb[i], parte, m)

    def sfera(self, c, rx, ry, rz, parte: int, fette: int = 10, spicchi: int = 14,
              alto=(0.0, math.pi), giro=(0.0, 2 * math.pi)) -> None:
        """Un ellissoide, o un suo spicchio: `alto` va dalla cima (0) al fondo
        (pi greco), `giro` parte dal davanti (0, verso x)."""
        def punto(t, p):
            return (c[0] + rx * math.sin(t) * math.cos(p), c[1] + ry * math.cos(t),
                    c[2] + rz * math.sin(t) * math.sin(p))
        for i in range(fette):
            t0 = alto[0] + (alto[1] - alto[0]) * i / fette
            t1 = alto[0] + (alto[1] - alto[0]) * (i + 1) / fette
            for k in range(spicchi):
                p0 = giro[0] + (giro[1] - giro[0]) * k / spicchi
                p1 = giro[0] + (giro[1] - giro[0]) * (k + 1) / spicchi
                self.quad(punto(t0, p0), punto(t0, p1), punto(t1, p1), punto(t1, p0), parte, c)

    def ala(self, sezioni: list, parte: int, spessore: float = 0.10, curva: float = 0.04,
            punti: int = 10) -> None:
        """Un'ala con il profilo vero, tirata lungo z: `sezioni` sono
        (z, x, y, corda, angolo) - il bordo d'attacco in (x, y), la corda in
        metri, l'angolo in gradi (il bordo d'uscita sale). Fra una sezione e
        l'altra l'ala si allarga, sale o si svergola."""
        anelli = []
        for z, x, y, corda, angolo in sorted(sezioni):
            su, giu = _profilo(x, y, corda, angolo, spessore, curva, punti)
            anelli.append((z, su, giu, su + giu[::-1][:-1]))
        # il giro del profilo e' antiorario visto da +z: le facce guardano fuori
        # senza bisogno di un punto interno, che in un'ala curva non c'e'
        for (za, _, _, ra), (zb, _, _, rb) in zip(anelli, anelli[1:]):
            for i in range(len(ra)):
                j = (i + 1) % len(ra)
                self.quad((*ra[i], za), (*ra[j], za), (*rb[j], zb), (*rb[i], zb), parte)
        for (z, su, giu, _), verso in ((anelli[0], -1), (anelli[-1], 1)):
            for k in range(len(su) - 1):
                q = [(*su[k], z), (*su[k + 1], z), (*giu[k + 1], z), (*giu[k], z)]
                self.quad(*(q if verso > 0 else q[::-1]), parte)

    # ------------------------------------------------------------------ fine
    def vertici(self) -> array:
        """Sette float per vertice, con le normali smussate dove serve."""
        vicine: dict = {}
        for idx, (a, b, c, parte, n) in enumerate(self.tris):
            if parte not in self.smussate:
                continue
            for p in (a, b, c):
                k = (parte, round(p[0], 3), round(p[1], 3), round(p[2], 3))
                vicine.setdefault(k, []).append(n)
        out = array("f")
        for a, b, c, parte, n in self.tris:
            for p in (a, b, c):
                nn = n
                if parte in self.smussate:
                    k = (parte, round(p[0], 3), round(p[1], 3), round(p[2], 3))
                    somma = [0.0, 0.0, 0.0]
                    for m in vicine.get(k, ()):
                        if m[0] * n[0] + m[1] * n[1] + m[2] * n[2] >= self.smusso:
                            somma[0] += m[0]
                            somma[1] += m[1]
                            somma[2] += m[2]
                    nn = _norm(somma) if any(somma) else n
                out.extend((p[0], p[1], p[2], nn[0], nn[1], nn[2], float(parte)))
        return out


def _sezione(larga_basso: float, larga_alto: float, basso: float, alto: float,
             esp: float = 2.6, punti: int = 18) -> list:
    """Una sezione tonda-quadrata (una superellisse), piu' larga in basso."""
    yc, h = (basso + alto) / 2, (alto - basso) / 2
    out = []
    for k in range(punti):
        t = 2 * math.pi * k / punti
        c, s = math.cos(t), math.sin(t)
        y = yc + h * math.copysign(abs(s) ** (2 / esp), s)
        q = (y - basso) / max(1e-6, alto - basso)
        w = larga_basso + (larga_alto - larga_basso) * q
        z = w * math.copysign(abs(c) ** (2 / esp), c)
        out.append((y, z))
    return out


def _profilo(x, y, corda, angolo, spessore=0.10, curva=0.04, punti=10):
    """Un profilo alare (i NACA a quattro cifre) dal bordo d'attacco in (x, y)
    all'indietro: il dorso e il ventre, ognuno dal bordo d'attacco a quello
    d'uscita. La curvatura e' rovesciata - la pancia in giu' - perche' l'ala
    di una monoposto spinge verso terra; `angolo` alza il bordo d'uscita."""
    ca, sa = math.cos(math.radians(angolo)), math.sin(math.radians(angolo))
    su, giu = [], []
    for k in range(punti + 1):
        s = 0.5 * (1.0 - math.cos(math.pi * k / punti))   # fitto ai bordi
        yt = 5 * spessore * (0.2969 * math.sqrt(s) - 0.1260 * s - 0.3516 * s * s
                             + 0.2843 * s ** 3 - 0.1015 * s ** 4)
        yt = max(yt, 0.0015 / corda) if k else 0.0
        yc = -4.0 * curva * s * (1.0 - s)
        lx = -s * corda
        for lista, segno in ((su, 1.0), (giu, -1.0)):
            ly = (yc + segno * yt) * corda
            lista.append((x + lx * ca + ly * sa, y - lx * sa + ly * ca))
    return su, giu


def _cr(a, b, c, d, t):
    """Catmull-Rom fra b e c, su numeri o su tuple e liste di numeri."""
    if isinstance(b, (tuple, list)):
        return type(b)(_cr(*q, t) for q in zip(a, b, c, d))
    t2, t3 = t * t, t * t * t
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2
                  + (3 * b - a - 3 * c + d) * t3)


def _liscia(righe: list, passi: int) -> list:
    """Le righe di una tabella di sezioni, con `passi - 1` sezioni in piu' fra
    una e l'altra, sulla curva morbida che passa per tutte."""
    if passi <= 1:
        return list(righe)
    n = len(righe)
    out = []
    for i in range(n - 1):
        a, b, c, d = righe[max(0, i - 1)], righe[i], righe[i + 1], righe[min(n - 1, i + 2)]
        for k in range(passi):
            out.append(_cr(a, b, c, d, k / passi))
    out.append(righe[-1])
    return out


# ------------------------------------------------------------ la GEN4
# La Formula E dal 2026/27. Le misure sono quelle annunciate: lunga 5,54 metri,
# larga 1,80, alta poco piu' di un metro, passo 3,08. Dalla Gen3 cambia faccia:
# e' tornata una monoposto normale, con due ali vere e le pance lunghe.
PASSO_FE = 3.08
CARREGGIATA_FE = 1.50
RAGGIO_RUOTA_FE = 0.345
RAGGIO_CERCHIO_FE = 0.235
LUNGHEZZA_FE = 5.54


def ruote(tipo: str) -> tuple:
    """Mezzo passo e raggio delle ruote: lo shader ci trova i mozzi."""
    return (PASSO_FE / 2, RAGGIO_RUOTA_FE) if tipo == "fe" else (PASSO / 2, RAGGIO_RUOTA)


def mesh(dettaglio: bool = False) -> array:
    """La monoposto per la vista di prima e per chi sta lontano: quella leggera,
    o con `dettaglio` quella di mezzo. Le forme stanno in `monoposto_viva`."""
    from . import monoposto_viva
    return monoposto_viva.mesh("f1", 1 if dettaglio else 0)


def mesh_fe(dettaglio: bool = False) -> array:
    """La GEN4 di Formula E, come `mesh`."""
    from . import monoposto_viva
    return monoposto_viva.mesh("fe", 1 if dettaglio else 0)
