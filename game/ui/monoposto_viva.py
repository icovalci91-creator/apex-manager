"""Le forme delle monoposto: la Formula 1 del 2026 e la GEN4 di Formula E.

Le misure della Formula 1 vengono dal regolamento 2026: passo 3,4 metri, larga
1,9, ala davanti piu' stretta con due flap mobili sopra al piano, niente
convogliatori sopra le ruote, deviatori verticali davanti
alle pance, fondo quasi piatto col diffusore piu' alto, ala dietro a tre
elementi con le luci nelle paratie, e sotto niente piu' ala bassa. Le quote
fra una misura e l'altra sono prese dalle foto, e quello che cambia da una
squadra all'altra sta in `forme_squadre`.

Ogni macchina si costruisce a tre livelli di dettaglio, dalle stesse tabelle:
cosi' chi e' lontano (0, circa quattromila triangoli) ha la stessa sagoma di
chi e' vicino (2), e quando si passa dall'uno all'altro non si vede il salto.
Il livello 1 e' per chi e' vicino in Media, e per la vista di prima in Alta.

La livrea ci si stende sopra come dice `vernice3d`; le quote che la livrea deve
conoscere (dove sono i flap) stanno anche li'.
"""
from __future__ import annotations

import math
from array import array

from . import forme_squadre
from .monoposto import (CARBONIO, CARREGGIATA, CASCO, CERCHIO, GOMMA, HALO, LED, LIVREA,
                        LUCE, METALLO, PASSO, PASSO_FE, RAGGIO_CERCHIO, RAGGIO_CERCHIO_FE,
                        RAGGIO_RUOTA, RAGGIO_RUOTA_FE, SPECCHIO, TELECAMERA, TUTA, VISIERA, _cr,
                        _croce, _liscia, _Mesh, _norm, _sezione, _sub)


class _Fine(_Mesh):
    """Un modello che si smussa dappertutto, con quanti lati servono al suo
    livello di dettaglio."""
    smussate = tuple(range(14))
    smusso = math.cos(math.radians(38))

    def __init__(self, livello: int = 2):
        super().__init__()
        self.livello = livello

    def di(self, basso, medio, alto):
        return (basso, medio, alto)[self.livello]

    def tornio(self, cx, cy, profilo: list, parte: int, lati: int = 64, dentro=None) -> None:
        """Un solido di rotazione attorno all'asse della ruota: `profilo` e' una
        fila di (raggio, z), `dentro` un punto (raggio, z) interno."""
        rm, zm = dentro or (sum(p[0] for p in profilo) / len(profilo),
                            sum(p[1] for p in profilo) / len(profilo))
        giro = [(math.cos(2 * math.pi * k / lati), math.sin(2 * math.pi * k / lati))
                for k in range(lati)]
        for k in range(lati):
            (c0, s0), (c1, s1) = giro[k], giro[(k + 1) % lati]
            cm, sm = (c0 + c1) / 2, (s0 + s1) / 2
            via = (cx + rm * cm, cy + rm * sm, zm)
            for (r0, z0), (r1, z1) in zip(profilo, profilo[1:]):
                self.quad((cx + r0 * c0, cy + r0 * s0, z0), (cx + r0 * c1, cy + r0 * s1, z0),
                          (cx + r1 * c1, cy + r1 * s1, z1), (cx + r1 * c0, cy + r1 * s0, z1),
                          parte, via)

    def ruota(self, cx, cy, z0, z1, esterno: int, raggi, razze: int,
              coperchio: bool = False) -> None:
        """La gomma con la spalla tonda, il cerchio con le razze vere - dal 2026
        senza piu' il coperchio - e in fondo il disco del freno."""
        r, rc = raggi
        zc, m = (z0 + z1) / 2, (z1 - z0) / 2
        lati = self.di(16, 32, 56)
        # mezzo profilo della gomma, dal tallone al centro del battistrada
        mezzo = [(rc, 0.90), (rc + (r - rc) * 0.18, 0.985), (rc + (r - rc) * 0.42, 1.0),
                 (rc + (r - rc) * 0.66, 0.985), (rc + (r - rc) * 0.84, 0.94),
                 (rc + (r - rc) * 0.945, 0.865), (r * 0.995, 0.76), (r, 0.45), (r, 0.0)]
        if self.livello == 0:
            mezzo = [mezzo[0], mezzo[2], mezzo[5]]
        elif self.livello == 1:
            mezzo = [mezzo[k] for k in (0, 2, 4, 6, 8)]
        giro = [(a, zc - m * b) for a, b in mezzo] + [(a, zc + m * b) for a, b in mezzo[-2::-1]]
        self.tornio(cx, cy, giro, GOMMA, lati, ((r + rc) / 2, zc))
        interno, fuori = zc - esterno * m * 0.90, zc + esterno * m * 0.90
        e = esterno
        # di dentro la ruota e' chiusa dal tamburo
        self.tornio(cx, cy, [(rc, interno), (0.0, interno)], CARBONIO, self.di(10, 16, 32),
                    (rc * 0.5, interno + e * 0.5))
        # il canale del cerchio, che va giu' fino al tamburo del freno
        fondo = fuori - e * m * 1.05
        self.tornio(cx, cy, [(rc, fuori), (rc * 0.965, fuori + e * 0.005),
                             (rc * 0.945, fuori - e * 0.004)], CERCHIO, lati,
                    (rc * 0.96, fuori - e * 0.5))
        self.tornio(cx, cy, [(rc * 0.945, fuori - e * 0.004), (rc * 0.90, fuori - e * 0.03),
                             (rc * 0.88, fondo)], CERCHIO, lati, (rc * 3.0, (fuori + fondo) / 2))
        self.tornio(cx, cy, [(rc * 0.88, fondo), (0.0, fondo)], CARBONIO, self.di(10, 16, 32),
                    (rc * 0.5, fondo - e * 0.5))
        if self.livello:
            # il disco del freno, che dalle razze si intravede
            self.tornio(cx, cy, [(rc * 0.74, fondo + e * 0.02), (rc * 0.72, fondo + e * 0.035),
                                 (rc * 0.45, fondo + e * 0.035)], METALLO, lati // 2,
                        (rc * 0.5, fondo - e * 0.5))
        # le razze: partono dal mozzo, si aprono a forcella e arrivano al bordo
        zm = fuori - e * 0.052
        if coperchio:       # qualcuno le chiude con una scodella liscia
            self.tornio(cx, cy, [(rc * 0.90, fuori - e * 0.030), (rc * 0.62, zm + e * 0.004),
                                 (0.055, zm)], CERCHIO, lati, (rc * 0.3, zm - e * 0.5))
            razze = 0
        for k in range(razze):
            a = 2 * math.pi * k / razze
            if self.livello == 0:
                self._razza(cx, cy, a, a, 0.05, rc * 0.92, zm, fuori - e * 0.02, e, 0.016)
                continue
            meta, apre = rc * 0.50, math.pi / razze * 0.52
            self._razza(cx, cy, a, a, 0.045, meta, zm, zm + e * 0.012, e, 0.014)
            for s in (-1, 1):
                self._razza(cx, cy, a, a + s * apre, meta * 0.97, rc * 0.93, zm + e * 0.012,
                            fuori - e * 0.018, e, 0.0085)
        # il mozzo e il dado unico
        self.tornio(cx, cy, [(0.066, zm - e * 0.03), (0.062, zm + e * 0.006),
                             (0.036, zm + e * 0.012)], CERCHIO, self.di(8, 20, 28),
                    (0.02, zm - e * 0.5))
        self.tornio(cx, cy, [(0.036, zm + e * 0.012), (0.032, zm + e * 0.045),
                             (0.018, zm + e * 0.048), (0.0, zm + e * 0.030)], METALLO,
                    self.di(6, 12, 16), (0.01, zm - e * 0.5))

    def _razza(self, cx, cy, a0, a1, r0, r1, za, zb, lato, w) -> None:
        p0 = (cx + r0 * math.cos(a0), cy + r0 * math.sin(a0))
        p1 = (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1))
        d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        q = (-(p1[1] - p0[1]) / d * w, (p1[0] - p0[0]) / d * w)
        A, B = (p0[0] - q[0], p0[1] - q[1]), (p0[0] + q[0], p0[1] + q[1])
        E, F = (p1[0] - q[0], p1[1] - q[1]), (p1[0] + q[0], p1[1] + q[1])
        giu = lato * 0.026
        dentro = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (za + zb) / 2 - giu)
        self.quad((*A, za), (*E, zb), (*F, zb), (*B, za), CERCHIO, dentro)
        if self.livello:
            for s, t in ((A, E), (F, B)):
                zs, zt = (za, zb) if s is A else (zb, za)
                self.quad((*s, zs), (*t, zt), (*t, zt - giu), (*s, zs - giu), CERCHIO, dentro)

    def lama(self, a, b, corda: float, spesso: float, parte: int = CARBONIO) -> None:
        """Un braccio delle sospensioni: una lama con la corda lungo la
        macchina, tonda davanti e affilata dietro."""
        f = _norm(_sub(b, a))
        u = _norm((1.0 - f[0] * f[0], -f[0] * f[1], -f[0] * f[2]))     # avanti, di traverso
        w = _croce(f, u)
        taglio = ((0.5, 0.0), (0.35, 0.4), (0.0, 0.5), (-0.5, 0.0), (0.0, -0.5), (0.35, -0.4))
        if self.livello == 0:
            taglio = ((0.5, 0.0), (0.0, 0.5), (-0.5, 0.0), (0.0, -0.5))
        pa, pb = ([tuple(p[i] + u[i] * s * corda + w[i] * t * spesso for i in range(3))
                   for s, t in taglio] for p in (a, b))
        m = tuple((a[k] + b[k]) / 2 for k in range(3))
        for i in range(len(taglio)):
            j = (i + 1) % len(taglio)
            self.quad(pa[i], pa[j], pb[j], pb[i], parte, m)

    def tubo(self, punti: list, raggio: float, parte: int, lati: int = 14) -> None:
        """Un tubo che segue una curva, senza gradini nei gomiti."""
        lati = self.di(5, max(6, lati // 2), lati)
        anelli = []
        for k, p in enumerate(punti):
            f = _norm(_sub(punti[min(k + 1, len(punti) - 1)], punti[max(0, k - 1)]))
            u = _norm(_croce(f, (0.0, 1.0, 0.0) if abs(f[1]) < 0.95 else (1.0, 0.0, 0.0)))
            w = _croce(f, u)
            anelli.append([tuple(p[i] + (u[i] * math.cos(t) + w[i] * math.sin(t)) * raggio
                                 for i in range(3))
                           for t in (2 * math.pi * n / lati for n in range(lati))])
        for k in range(len(anelli) - 1):
            m = tuple((punti[k][i] + punti[k + 1][i]) / 2 for i in range(3))
            for i in range(lati):
                j = (i + 1) % lati
                self.quad(anelli[k][i], anelli[k][j], anelli[k + 1][j], anelli[k + 1][i], parte, m)

    def vela(self, bordi: list, spesso: float, parte: int) -> None:
        """Una lastra curva: `bordi` sono coppie (punto in basso, punto in
        alto) lungo il suo giro. Deviatori, bordi del fondo, paratie."""
        for (a, b), (c, d) in zip(bordi, bordi[1:]):
            n = _norm(_croce(_sub(c, a), _sub(b, a)))
            o = tuple(v * spesso / 2 for v in n)
            m = tuple((a[i] + b[i] + c[i] + d[i]) / 4 for i in range(3))

            def su(p, s):
                return tuple(p[i] + o[i] * s for i in range(3))
            self.quad(su(a, 1), su(c, 1), su(d, 1), su(b, 1), parte, m)
            self.quad(su(a, -1), su(c, -1), su(d, -1), su(b, -1), parte, m)
            if self.livello:
                self.quad(su(b, 1), su(d, 1), su(d, -1), su(b, -1), parte, m)
                self.quad(su(a, 1), su(c, 1), su(c, -1), su(a, -1), parte, m)

    def pelle(self, righe: list, spesso: float, parte: int) -> None:
        """Una lamiera che si piega in tutti i versi: `righe` e' una rete di punti,
        ogni riga lunga uguale. Parafanghi, vele, fianchi piegati."""
        su, giu = [], []
        n, k = len(righe), len(righe[0])
        for i in range(n):
            a, b = [], []
            for j in range(k):
                u = _sub(righe[min(i + 1, n - 1)][j], righe[max(i - 1, 0)][j])
                v = _sub(righe[i][min(j + 1, k - 1)], righe[i][max(j - 1, 0)])
                o = _norm(_croce(u, v))
                p = righe[i][j]
                a.append(tuple(p[q] + o[q] * spesso / 2 for q in range(3)))
                b.append(tuple(p[q] - o[q] * spesso / 2 for q in range(3)))
            su.append(a)
            giu.append(b)

        def lastra(a, b, c, d, da) -> None:
            m = tuple((a[q] + b[q] + c[q] + d[q]) / 4 for q in range(3))
            self.quad(a, b, c, d, parte, tuple(m[q] - da[q] for q in range(3)))
        for i in range(n - 1):
            for j in range(k - 1):
                a, b, c, d = su[i][j], su[i + 1][j], su[i + 1][j + 1], su[i][j + 1]
                e, f, g, h = giu[i][j], giu[i + 1][j], giu[i + 1][j + 1], giu[i][j + 1]
                o = tuple(a[q] - e[q] for q in range(3))
                lastra(a, b, c, d, o)
                lastra(e, f, g, h, tuple(-q for q in o))
        if not self.livello:
            return
        for i in range(n - 1):          # il taglio della lamiera, tutt'attorno
            for j, w in ((0, 1), (k - 1, k - 2)):
                lastra(su[i][j], su[i + 1][j], giu[i + 1][j], giu[i][j],
                       _sub(righe[i][j], righe[i][w]))
        for j in range(k - 1):
            for i, w in ((0, 1), (n - 1, n - 2)):
                lastra(su[i][j], su[i][j + 1], giu[i][j + 1], giu[i][j],
                       _sub(righe[i][j], righe[w][j]))

    def scocca(self, tabella: list, esp: float, parte: int, davanti=None, dietro=None) -> None:
        """Un corpo dalla tabella delle sue sezioni: x, mezza larghezza in
        basso e in alto, quota in basso e in alto."""
        lati = self.di(14, 24, 44)
        self.loft([(x, _sezione(wb, wt, y0, y1, esp, lati))
                   for x, wb, wt, y0, y1 in _liscia(tabella, self.di(1, 2, 4))],
                  parte, davanti, dietro)


def _abitacolo(m, y: float, casco: tuple, volante: tuple, largo: float, dx: float = 0.0) -> None:
    """La vasca, il bordo imbottito, il pilota col volante."""
    lati = m.di(10, 20, 28)
    m.loft([(0.53 + dx, _sezione(largo * 0.85, largo * 0.93, y - 0.20, y + 0.012, 2.8, lati)),
            (0.10 + dx, _sezione(largo * 0.93, largo * 1.03, y - 0.20, y + 0.024, 2.8, lati)),
            (-0.20 + dx, _sezione(largo * 0.90, largo * 0.92, y - 0.20, y + 0.027, 2.8, lati))],
           CARBONIO, CARBONIO, CARBONIO)
    x, h, _ = casco
    if m.livello:
        bordo = [(0.50, y + 0.010, 0.12), (0.42, y + 0.020, largo * 0.84),
                 (0.20, y + 0.030, largo * 1.0), (-0.04, y + 0.052, largo * 1.0),
                 (-0.17, y + 0.085, largo * 0.85)]
        for lato in (-1, 1):
            m.tubo([(a + dx, b, lato * c) for a, b, c in _liscia(bordo, m.di(1, 3, 4))], 0.026,
                   CARBONIO, 10)
    # il casco: un poco piu' lungo che largo, con la mentoniera e lo spoiler
    fette, spicchi = m.di(6, 9, 20), m.di(10, 16, 32)
    m.sfera(casco, 0.148, 0.140, 0.126, CASCO, fette, spicchi)
    m.sfera((x + 0.004, h, 0.0), 0.150, 0.143, 0.130, VISIERA, m.di(2, 4, 6), m.di(6, 12, 20),
            alto=(math.radians(66), math.radians(94)), giro=(math.radians(-66), math.radians(66)))
    if m.livello:
        m.loft([(x + 0.158, _sezione(0.030, 0.026, h - 0.085, h - 0.045, 2.6, 16)),
                (x + 0.095, _sezione(0.088, 0.088, h - 0.112, h - 0.028, 2.6, 16))], CASCO, CASCO,
               None)
        m.loft([(x - 0.10, _sezione(0.075, 0.060, h + 0.055, h + 0.088, 2.6, 16)),
                (x - 0.175, _sezione(0.060, 0.050, h + 0.048, h + 0.060, 2.6, 16))], CASCO, CASCO,
               CASCO)
    m.loft([(x + 0.13, _sezione(0.13, 0.09, h - 0.19, h - 0.10, 2.4, m.di(8, 14, 20))),
            (x - 0.14, _sezione(0.17, 0.12, h - 0.19, h - 0.07, 2.4, m.di(8, 14, 20)))], TUTA,
           TUTA, TUTA)
    if not m.livello:
        return
    vx, vy = volante
    m.scatola(vx - 0.012, vx + 0.02, vy - 0.045, vy + 0.045, -0.085, 0.085, CARBONIO)
    for lato in (-1, 1):
        m.sfera((vx - 0.01, vy, lato * 0.115), 0.035, 0.05, 0.035, TUTA, 6, 10)
        m.tubo([(vx - 0.03, vy - 0.02, lato * 0.12), (vx - 0.13, vy - 0.05, lato * 0.17),
                (vx - 0.26, vy - 0.02, lato * 0.18)], 0.038, TUTA, 12)


def _halo(m, avanti: float, alto: float, base: float, largo: float, centro: float = 0.03,
          piede: float = 0.09) -> None:
    """`centro` e' il centro dell'anello, `avanti` quanto sporge, `piede` quanto
    piu' avanti ancora il montante tocca la scocca."""
    anello, pezzi = [], m.di(13, 19, 37)
    for k in range(pezzi):
        t = math.radians(-108 + 216 * k / (pezzi - 1))
        anello.append((centro + avanti * math.cos(t), alto - 0.035 * (1 - math.cos(t)),
                       largo * math.sin(t)))
    coda = [(anello[-1][0] - 0.08, base + 0.06, anello[-1][2] * 1.02),
            (anello[-1][0] - 0.12, base, anello[-1][2] * 1.02)]
    testa = [(x, y, -z) for x, y, z in reversed(coda)]
    m.tubo(testa + anello + coda, 0.031, HALO)
    if m.livello == 2:
        # la carenatura: una lama sottile sopra al tubo, con l'aletta in cima
        m.vela([((x * 1.0 + 0.030 * math.cos(math.radians(-108 + 6 * k)), y + 0.022,
                  z * 1.09), (x + 0.012 * math.cos(math.radians(-108 + 6 * k)), y + 0.040, z * 1.02))
                for k, (x, y, z) in enumerate(anello)][4:-4], 0.008, HALO)
    # il montante davanti e' una lama, non un tubo: ci si guarda attraverso
    m.lama((centro + avanti + piede, base - 0.05, 0.0), (centro + avanti - 0.01, alto, 0.0), 0.10,
           0.036, HALO)


def _specchi(m, x: float, y: float, z: float, corpo: float) -> None:
    for lato in (-1, 1):
        if m.livello == 0:
            m.scatola(x - 0.09, x, y - 0.036, y + 0.036, *sorted((lato * (z - 0.09), lato * (z + 0.09))),
                      LIVREA)
        else:
            def guscio(dx, k):
                return (x + dx, [(q, lato * z + w) for q, w in _sezione(
                    0.095 * k, 0.095 * k, y - 0.037 * k, y + 0.037 * k, 3.4, m.di(8, 16, 24))])
            m.loft([guscio(0.0, 0.30), guscio(-0.01, 0.72), guscio(-0.035, 0.95),
                    guscio(-0.095, 1.0)], LIVREA, LIVREA, CARBONIO)
            m.loft([guscio(-0.0955, 0.90), guscio(-0.0965, 0.90)], SPECCHIO, None, SPECCHIO)
        m.lama((x - 0.055, y - 0.19, lato * (z + 0.05)), (x - 0.05, y - 0.03, lato * (z + 0.04)),
               0.06, 0.008)
        m.lama((x - 0.085, y - 0.09, lato * corpo), (x - 0.05, y - 0.005, lato * (z - 0.085)), 0.05,
               0.008)


def _sospensione(m, x, y_ruota, interno, lato, corpo, quote, tirante, larga) -> None:
    """I due triangoli, il tirante e lo sterzo: `quote` sono le altezze dei due
    bracci alla ruota, con quanto salgono verso la scocca."""
    for y, su in quote:
        m.lama((x + 0.27, y + su, corpo), (x + 0.02, y, interno), 0.080, 0.018)
        m.lama((x - 0.25, y + su - 0.02, corpo), (x - 0.02, y, interno), 0.080, 0.018)
    m.lama((x + 0.03, tirante, corpo), (x, y_ruota - 0.115, interno), 0.045, 0.022)
    if not m.livello:
        return
    m.lama((x + 0.13, y_ruota - 0.02, corpo), (x + 0.10, y_ruota - 0.02, interno), 0.06, 0.016)
    # il tamburo e la presa che porta l'aria ai freni
    m.tornio(x, y_ruota, [(0.0, interno - lato * 0.070), (0.150, interno - lato * 0.070),
                          (0.190, interno - lato * 0.045), (0.198, interno + lato * 0.03)],
             CARBONIO, m.di(0, 16, 36), (0.05, interno))

    def presa(z, mezza, y0, y1):
        return [(y, z + w) for y, w in _sezione(mezza, mezza, y0, y1, 4.0, m.di(0, 12, 16))]
    b = y_ruota
    m.loft([(x + 0.225, presa(interno - lato * 0.055, 0.036, b - 0.105, b + 0.095)),
            (x + 0.10, presa(interno - lato * 0.045, 0.046, b - 0.115, b + 0.105))], CARBONIO,
           None, CARBONIO)
    m.loft([(x + 0.226, presa(interno - lato * 0.055, 0.028, b - 0.092, b + 0.082)),
            (x + 0.17, presa(interno - lato * 0.055, 0.020, b - 0.08, b + 0.07))], CARBONIO,
           None, CARBONIO)


def _pancia(m, tavola: list, morso: float = 0.0, canale: float = 0.0) -> None:
    """Le pance: `tavola` ha x, bordo interno ed esterno, quota sotto, scavo,
    labbro e cima. Davanti finiscono in una bocca vera, col labbro e il buio;
    con `morso` il labbro di sopra sta piu' avanti di quello sotto (o, se e'
    negativo, piu' indietro), e `canale` scava una conca lungo il dorso."""
    for lato in (-1, 1):
        sezioni = []
        for x, zi, zo, y0, zs, yl, y1 in _liscia(tavola, m.di(1, 2, 4)):
            # la conca comincia dietro alla bocca e finisce prima della coda
            conca = max(0.0, 1.0 - ((x + 0.45) / 0.85) ** 2)
            giro = [(y0, zi), (y0, (zi + zs) / 2), (y0 + (yl - y0) * 0.30, zs),
                    (y0 + (yl - y0) * 0.72, zs + (zo - zs) * 0.45), (yl - 0.012, zo - 0.012),
                    (yl + (y1 - yl) * 0.30, zo), (yl + (y1 - yl) * 0.72, zo - 0.020),
                    (y1 - 0.006, zo - 0.075), (y1 - canale * conca, zi + (zo - zi) * 0.45),
                    (y1, zi)]
            n, liscio, fitto = len(giro), [], m.di(1, 2, 3)
            for i in range(n - 1):
                a, b, c, d = giro[max(0, i - 1)], giro[i], giro[i + 1], giro[min(n - 1, i + 2)]
                liscio += [_cr(a, b, c, d, t / fitto) for t in range(fitto)]
            sezioni.append((x, [(y, lato * z) for y, z in liscio + [giro[-1]]]))
        bocca = tavola[0][0]

        def sporge(x, y):
            return morso * (y - 0.58) / 0.10 * max(0.0, 1.0 - (bocca - x) / 0.40) ** 2
        prima = len(m.tris)
        m.loft(sezioni, LIVREA, None, None)
        x0, sez = sezioni[0]
        cy, cz = sum(p[0] for p in sez) / len(sez), sum(p[1] for p in sez) / len(sez)

        def dentro(x, k):
            return (x, [(cy + (y - cy) * k, cz + (z - cz) * k) for y, z in sez])
        if m.livello:
            m.loft([sezioni[0], dentro(x0 + 0.010, 0.96), dentro(x0 + 0.004, 0.90)], LIVREA)
        m.loft([dentro(x0 + 0.004, m.di(1.0, 0.90, 0.90)), dentro(x0 - 0.04, 0.84)], CARBONIO, None,
               CARBONIO)
        if morso:
            # la bocca inclinata: si spostano i punti gia' fatti, piu' che si e'
            # vicini al labbro
            for i in range(prima, len(m.tris)):
                a, b, c, parte, _ = m.tris[i]
                a, b, c = ((p[0] + sporge(p[0], p[1]), p[1], p[2]) for p in (a, b, c))
                m.tris[i] = (a, b, c, parte, _normale(a, b, c, m.tris[i][4]))


def _normale(a, b, c, verso) -> tuple:
    n = _norm(_croce(_sub(b, a), _sub(c, a)))
    return n if sum(p * q for p, q in zip(n, verso)) >= 0.0 else (-n[0], -n[1], -n[2])


def _fondo(m, contorno: list, alto: float, rampa: list, mezza: float, paratie: tuple) -> None:
    """Il fondo: la tavola col bordo arricciato, e dietro il diffusore."""
    fondo = _liscia(contorno, m.di(1, 2, 3))
    for (xa, wa), (xb, wb) in zip(fondo, fondo[1:]):
        for y, via in ((0.035, 1.0), (alto, -1.0)):
            m.quad((xa, y, -wa), (xa, y, wa), (xb, y, wb), (xb, y, -wb), CARBONIO,
                   ((xa + xb) / 2, via, 0.0))
    for lato in (-1, 1):
        m.vela([((x, 0.032, lato * w), (x, alto + 0.022 + 0.010 * math.sin(k * 1.3),
                                       lato * (w + 0.016)))
                for k, (x, w) in enumerate(fondo)], 0.010, CARBONIO)
    for (xa, ya), (xb, yb) in zip(rampa, rampa[1:]):
        m.quad((xa, ya, -mezza), (xa, ya, mezza), (xb, yb, mezza), (xb, yb, -mezza), CARBONIO,
               ((xa + xb) / 2, 2.0, 0.0))
        m.quad((xa, ya + 0.012, -mezza), (xa, ya + 0.012, mezza), (xb, yb + 0.012, mezza),
               (xb, yb + 0.012, -mezza), CARBONIO, ((xa + xb) / 2, -2.0, 0.0))
    fine, cima = rampa[-1]
    for z in paratie:
        m.piastra([(rampa[0][0], 0.035), (fine + 0.02, 0.070), (fine, cima + 0.010)]
                  + [(x, y + 0.010) for x, y in rampa[-2:0:-1]], 0.010, CARBONIO, z)


def _pezzo(livello: int, chiave, fai, *dati) -> array:
    """Un pezzo di macchina, costruito una volta sola: le undici squadre hanno
    in comune le ruote, le ali, l'abitacolo e il fondo, che sono anche i pezzi
    con piu' triangoli."""
    chiave = (livello, fai.__name__, chiave)
    if chiave not in _PEZZI:
        m = _Fine(livello)
        fai(m, *dati)
        _PEZZI[chiave] = m.vertici()
    return _PEZZI[chiave]


_PEZZI: dict = {}


def costruisci(livello: int = 2, squadra: str = "") -> array:
    """La Formula 1 del 2026, con le forme di quella squadra (`forme_squadre`).

    Le quote non sono a occhio: sono prese da foto di profilo delle macchine
    vere, agganciate ai mozzi delle ruote, che stanno a 3,4 metri per regola."""
    f = forme_squadre.forma(squadra)
    m = _Fine(livello)
    _carrozzeria(m, f)
    sospesa = (f["tirante"], f["braccio_dietro"])
    return (m.vertici() + _pezzo(livello, None, _comune)
            + _pezzo(livello, f["coperchi"], _quattro_ruote, f["coperchi"])
            + _pezzo(livello, sospesa, _sospensioni, *sospesa))


def _carrozzeria(m, f: dict) -> None:
    """Quello che cambia da una squadra all'altra: muso, cofano e pance."""
    # --- il muso e la cellula: basso e appuntito sopra all'ala, il dorso che
    # sale dritto fino all'halo, e sotto il ventre alto fra le ruote davanti
    m.scocca(forme_squadre.muso(f), 2.7, LIVREA, LIVREA, CARBONIO)
    # i piloni che reggono il muso
    zp = f["largo"] * 0.088
    for lato in (-1, 1):
        m.lama((f["punta"] - 0.13, 0.095, lato * zp), (f["punta"] - 0.16, 0.190, lato * zp), 0.17,
               0.014)

    # --- il cofano: la presa d'aria sopra la testa e il dorso alto, che resta
    # in quota fin quasi alle ruote dietro
    m.scocca(forme_squadre.cofano(f), 2.3, LIVREA, CARBONIO, CARBONIO)
    lati = m.di(10, 20, 28)
    basso, alto, b0, b1, esp = f["presa"]      # mezze larghezze, quote, squadratura

    def presa(x, k, y0=b0, y1=b1):
        return (x, _sezione(basso - k, alto - k, y0 + k, y1 - k, esp, lati))
    m.loft([presa(-0.030, 0.0), presa(-0.120, -0.010)], LIVREA, None, None)
    m.loft([presa(-0.030, 0.009), presa(-0.100, 0.018)], CARBONIO, None, CARBONIO)
    if m.livello:
        m.loft([presa(-0.030, 0.0), presa(-0.025, 0.004), presa(-0.030, 0.009)], LIVREA)
        # l'imbottitura dietro al casco, e il montante che divide la presa
        m.loft([(0.030, _sezione(0.125, 0.105, 0.710, 0.865, 3.0, lati)),
                (-0.120, _sezione(0.150, 0.120, 0.710, 0.878, 3.0, lati))], CARBONIO, CARBONIO,
               None)
        m.scatola(-0.100, -0.038, b0 + 0.008, b1 - 0.008, -0.005, 0.005, CARBONIO)
        if f["corna"]:          # le due prese piccole ai lati di quella grande
            for lato in (-1, 1):
                def corno(x, k):
                    return (x, [(y, z + lato * (basso + 0.040)) for y, z in _sezione(
                        0.026 * k, 0.020 * k, b0 - 0.055 * k, b0 + 0.045 * k, 2.4, m.di(0, 10, 14))])
                m.loft([corno(-0.075, 1.0), corno(-0.30, 0.9)], LIVREA, CARBONIO, None)
    # la telecamera sul suo gambo: nera sulla prima macchina, gialla sulla seconda
    m.scatola(-0.215, -0.125, b1 - 0.015, 1.085, -0.016, 0.016, CARBONIO)
    if m.livello:
        m.loft([(-0.085, _sezione(0.070, 0.070, 1.084, 1.108, 2.6, 16)),
                (-0.112, _sezione(0.098, 0.098, 1.076, 1.118, 2.6, 16)),
                (-0.200, _sezione(0.092, 0.092, 1.080, 1.114, 2.6, 16))], TELECAMERA, TELECAMERA,
               TELECAMERA)
    else:
        m.scatola(-0.200, -0.090, 1.076, 1.116, -0.095, 0.095, TELECAMERA)
    m.piastra(f["pinna"], 0.012, LIVREA)

    # --- le pance: la bocca, lo scavo sotto, la rampa verso il diffusore
    _pancia(m, forme_squadre.pancia(f), f["morso"], f["canale"])
    if m.livello:
        cime = forme_squadre.pancia(f)
        for lato in (-1, 1):
            for k in range(f["feritoie"]):      # le feritoie che buttano fuori il caldo
                x = -0.22 - 0.058 * k
                i = next(i for i in range(len(cime) - 1) if cime[i + 1][0] <= x)
                r0, r1 = cime[i], cime[i + 1]
                t = (r0[0] - x) / (r0[0] - r1[0])
                y, zo = (r0[j] + (r1[j] - r0[j]) * t for j in (6, 2))
                m.scatola(x - 0.020, x, y - 0.012, y + 0.005,
                          *sorted((lato * (zo * 0.52), lato * (zo * 0.70))), CARBONIO)


def _comune(m) -> None:
    """Quello che il regolamento fa uguale per tutti, o quasi: l'abitacolo con
    l'halo, il fondo, le due ali."""
    _abitacolo(m, 0.728, (0.170, 0.805, 0.0), (0.51, 0.690), 0.245, 0.15)
    _halo(m, 0.40, 0.915, 0.735, 0.272, 0.20, 0.34)

    # --- il fondo, e davanti alle pance il deviatore con le sue persiane
    _fondo(m, [(1.12, 0.30), (0.99, 0.55), (0.88, 0.700), (0.40, 0.745), (-0.40, 0.752),
               (-1.08, 0.745), (-1.32, 0.60), (-1.75, 0.52)], 0.058,
           [(-1.30, 0.058), (-1.50, 0.082), (-1.75, 0.170), (-2.05, 0.325)], 0.50,
           m.di((-0.50, 0.50), (-0.50, -0.26, 0.26, 0.50),
                (-0.50, -0.32, -0.14, 0.14, 0.32, 0.50)))
    alta = 0.40
    for lato in (-1, 1):
        m.vela([((0.985, 0.045, lato * 0.690), (0.955, alta, lato * 0.672)),
                ((0.900, 0.045, lato * 0.735), (0.880, alta, lato * 0.712)),
                ((0.810, 0.045, lato * 0.752), (0.800, alta * 0.94, lato * 0.730))], 0.014, CARBONIO)
        for k in range(m.di(2, 4, 4)):          # le persiane, una sopra l'altra
            passo = (alta - 0.09) / m.di(2, 4, 4)
            y, fondo = 0.060 + k * passo, 0.47 + 0.022 * k
            m.vela([((x, y, lato * z), (x, y + passo * 0.80, lato * (z + 0.004)))
                    for x, z in ((0.85, 0.735), (0.65, 0.738), (fondo, 0.715))], 0.010, CARBONIO)
        if m.livello:
            m.vela([((x, 0.050, lato * z), (x - 0.03, h, lato * (z + 0.02)))
                    for x, z, h in ((1.10, 0.36, 0.17), (0.94, 0.43, 0.27), (0.76, 0.49, 0.25),
                                    (0.62, 0.53, 0.15))], 0.010, CARBONIO)

    # --- l'ala davanti: il piano a freccia, che al centro sta sotto alla punta
    # del muso, e i due flap mobili, che verso fuori si allungano fino quasi
    # alla ruota
    def davanti(z):
        q = abs(z) / 0.86
        return (2.965 - 0.200 * q ** 1.5,
                0.080 + 0.040 * math.exp(-(z / 0.24) ** 2) + 0.018 * max(0.0, q - 0.55) ** 2 * 4)
    n, punti = m.di(6, 8, 14), m.di(3, 5, 10)
    m.ala([(z, *davanti(z), 0.215, 4.0) for z in (-0.86 + 1.72 * k / n for k in range(n + 1))],
          CARBONIO, 0.085, 0.045, punti)
    for lato in (-1, 1):
        for dx, dy, corda, cresce, a0, a1, z0 in (
                (0.196, 0.026, 0.170, 0.02, 15.0, 22.0, 0.140),
                (0.345, 0.080, 0.150, 0.115, 25.0, 38.0, 0.165)):
            sez, k1 = [], m.di(3, 5, 8)
            for k in range(k1 + 1):
                t = k / k1
                z = z0 + (0.838 - z0) * t
                x, y = davanti(z)
                y = 0.080 + 0.45 * (y - 0.080)
                sez.append((lato * z, x - dx, y + dy, corda + cresce * t * t, a0 + (a1 - a0)
                            * min(1.0, t * 1.3)))
            m.ala(sez, LIVREA, 0.095, 0.060, punti)
        # la paratia: uno scudo alto che arriva davanti alla ruota, col piede
        # che esce di lato
        h = 0.350
        piante = [(2.800, 0.848, 0.130, 0.0), (2.700, 0.852, h * 0.86, 0.01), (2.560, 0.856, h, 0.02),
                  (2.330, 0.862, h, 0.05), (2.110, 0.868, h * 0.94, 0.085)]
        m.vela([((a, 0.045, lato * b), (a + su, c, lato * (b - 0.012)))
                for a, b, c, su in _liscia(piante, m.di(1, 2, 3))], 0.013, LIVREA)
        m.vela([((a, 0.042, lato * 0.858), (a - 0.01, y, lato * z))
                for a, y, z in ((2.79, 0.048, 0.880), (2.62, 0.060, 0.930), (2.40, 0.085, 0.942),
                                (2.08, 0.070, 0.946))], 0.012, CARBONIO)
        if m.livello:
            # i supporti dei flap mobili
            for z in (0.33, 0.62):
                x1, y1 = davanti(z)
                m.piastra([(x1 - 0.13, y1 + 0.010), (x1 - 0.20, y1 + 0.048), (x1 - 0.225, y1 + 0.044),
                           (x1 - 0.20, y1 + 0.015)], 0.008, CARBONIO,
                          lato * z)
    if m.livello:
        m.tubo([(2.02, 0.55, 0.0), (2.03, 0.690, 0.0), (2.08, 0.698, 0.0)], 0.0055, METALLO, 8)
        for x, y in ((1.30, 0.680), (1.14, 0.690)):         # le antenne davanti all'halo
            m.lama((x, y, 0.0), (x - 0.03, y + 0.075, 0.0), 0.035, 0.006)

    # --- l'ala dietro: il piano e due flap fra due paratie che si stringono
    # verso il basso; la reggono i due colli di cigno
    q = [-0.488 + 0.976 * k / m.di(2, 4, 8) for k in range(m.di(2, 4, 8) + 1)]
    m.ala([(z, -1.955, 0.735 - 0.014 * math.cos(z * 3.1), 0.245, 9.0) for z in q], CARBONIO, 0.12,
          0.060, punti)
    m.ala([(z, -2.182, 0.785, 0.155, 28.0) for z in q], LIVREA, 0.10, 0.060, punti)
    m.ala([(z, -2.305, 0.859, 0.120, 42.0) for z in q], LIVREA, 0.10, 0.060, punti)
    for lato in (-1, 1):
        giro = [(-1.850, 0.690), (-1.835, 0.900), (-1.870, 0.938), (-2.430, 0.958), (-2.455, 0.940),
                (-2.410, 0.700), (-2.300, 0.425), (-2.260, 0.400), (-2.080, 0.400), (-1.930, 0.560)]
        m.piastra(giro, 0.014, LIVREA, lato * 0.496)
        m.vela([((-2.418, 0.720, lato * 0.486), (-2.452, 0.900, lato * 0.486)),
                ((-2.424, 0.720, lato * 0.506), (-2.458, 0.900, lato * 0.506))], 0.008, LUCE)
        m.lama((-2.03, 0.34, lato * 0.060), (-2.12, 0.58, lato * 0.060), 0.10, 0.014)
        m.lama((-2.12, 0.58, lato * 0.060), (-2.10, 0.845, lato * 0.060), 0.09, 0.014)
        m.lama((-2.10, 0.840, lato * 0.060), (-2.03, 0.758, lato * 0.060), 0.06, 0.014)
    m.scatola(-2.36, -2.06, 0.262, 0.345, -0.062, 0.062, CARBONIO)
    m.scatola(-2.372, -2.355, 0.275, 0.335, -0.048, 0.048, LUCE)        # la luce da pioggia
    lati = m.di(8, 16, 24)
    m.loft([(-1.95, _sezione(0.050, 0.050, 0.425, 0.525, 2.0, lati)),
            (-2.24, _sezione(0.054, 0.054, 0.430, 0.538, 2.0, lati))], METALLO, None, None)
    m.loft([(-2.240, _sezione(0.047, 0.047, 0.437, 0.531, 2.0, lati)),
            (-2.13, _sezione(0.044, 0.044, 0.437, 0.525, 2.0, lati))], CARBONIO, None, CARBONIO)

    _specchi(m, 0.665, 0.815, 0.585, 0.290)


def _assi() -> tuple:
    """(x del mozzo, larghezza della gomma) davanti e dietro."""
    return (PASSO / 2, 0.28), (-PASSO / 2, 0.375)


def _quattro_ruote(m, coperchi: int) -> None:
    """`coperchi`: 0 cerchi scoperti, 1 chiusi davanti, 2 davanti e dietro."""
    for x, larga in _assi():
        for lato in (-1, 1):
            # il filo esterno e' lo stesso davanti e dietro: 1,9 metri in tutto
            zc = lato * (CARREGGIATA / 2 + 0.17 - larga / 2)
            m.ruota(x, RAGGIO_RUOTA, zc - larga / 2, zc + larga / 2, lato,
                    (RAGGIO_RUOTA, RAGGIO_CERCHIO), m.di(7, 9, 9),
                    coperchi >= (1 if x > 0 else 2))


def _sospensioni(m, tirante: str, braccio_dietro: float) -> None:
    """Davanti il puntone parte dall'alto della scocca e spinge, o dal basso e
    tira; dietro cambia quanto sale il triangolo di sopra."""
    quote = (((0.245, 0.04), (0.480, 0.085)), ((0.225, 0.03), (0.450, braccio_dietro)))
    for (x, larga), q, su in zip(_assi(), quote, (0.300 if tirante == "tira" else 0.560, 0.455)):
        for lato in (-1, 1):
            zc = lato * (CARREGGIATA / 2 + 0.17 - larga / 2)
            _sospensione(m, x, RAGGIO_RUOTA, zc - lato * larga / 2, lato,
                         lato * (0.165 if x > 0 else 0.13), q, su, larga)


def costruisci_gen4(livello: int = 2) -> array:
    """La GEN4 di Formula E, misurata sulle foto ufficiali della presentazione.

    Le lunghezze vengono dalla foto dall'alto e le altezze da quella di fianco,
    agganciate ai mozzi delle ruote (3,08 metri). Quello che la fa riconoscere:
    il muso a cuneo che arriva fin sopra all'ala, i due parafanghi che dall'ala
    salgono davanti alle gomme, le pance larghe quanto la macchina che partono
    subito dietro alla ruota, le vele davanti alle ruote dietro, la pinna bassa e
    l'ala posteriore coi fianchi piegati a esse."""
    m = _Fine(livello)
    fronte, retro = PASSO_FE / 2, -PASSO_FE / 2
    punti, onda = m.di(4, 8, 12), m.di(1, 2, 4)
    # il cuneo del muso e la cellula
    m.scocca([
        (2.930, 0.070, 0.060, 0.195, 0.232), (2.895, 0.104, 0.090, 0.180, 0.258),
        (2.780, 0.122, 0.108, 0.172, 0.302), (2.460, 0.146, 0.128, 0.172, 0.400),
        (2.160, 0.170, 0.148, 0.180, 0.478), (1.800, 0.196, 0.170, 0.190, 0.555),
        (1.500, 0.218, 0.190, 0.190, 0.602), (1.140, 0.248, 0.218, 0.150, 0.636),
        (0.700, 0.300, 0.262, 0.100, 0.655), (0.200, 0.340, 0.295, 0.100, 0.662),
        (-0.250, 0.345, 0.300, 0.100, 0.655)], 3.4, LIVREA, LIVREA, CARBONIO)
    _abitacolo(m, 0.650, (0.065, 0.752, 0.0), (0.38, 0.610), 0.250, 0.03)
    _halo(m, 0.340, 0.890, 0.690, 0.292, 0.160, 0.330)
    # il cofano largo che si stringe in una coda col suo sfiato, la presa col
    # montante chiuso e la pinna che scende quasi dritta
    m.scocca([
        (-0.130, 0.330, 0.230, 0.300, 0.700), (-0.240, 0.440, 0.290, 0.260, 0.735),
        (-0.450, 0.470, 0.270, 0.230, 0.745), (-0.720, 0.440, 0.215, 0.215, 0.735),
        (-0.975, 0.390, 0.160, 0.210, 0.712), (-1.200, 0.325, 0.120, 0.210, 0.690),
        (-1.400, 0.250, 0.092, 0.220, 0.660), (-1.600, 0.165, 0.070, 0.250, 0.615),
        (-1.720, 0.110, 0.055, 0.290, 0.575)], 2.3, LIVREA, CARBONIO, CARBONIO)
    m.scocca([
        (-0.185, 0.100, 0.050, 0.690, 0.960), (-0.215, 0.135, 0.062, 0.670, 1.005),
        (-0.320, 0.165, 0.060, 0.640, 1.018), (-0.470, 0.160, 0.045, 0.620, 1.012),
        (-0.700, 0.130, 0.028, 0.600, 0.930), (-1.000, 0.085, 0.020, 0.560, 0.800),
        (-1.300, 0.045, 0.014, 0.520, 0.700)], 2.2, LIVREA, LIVREA, LIVREA)
    m.piastra([(-0.440, 1.010), (-0.640, 0.962), (-1.440, 0.808), (-1.480, 0.690),
               (-1.300, 0.600), (-0.500, 0.700)], 0.016, LIVREA)
    m.scatola(-0.205, -0.182, 0.930, 0.962, -0.020, 0.020, SPECCHIO)
    m.scatola(-0.375, -0.265, 1.012, 1.032, -0.055, 0.055, TELECAMERA)
    if livello:
        for lato in (-1, 1):
            m.tubo([(1.150, 0.612, lato * 0.226), (1.450, 0.588, lato * 0.205),
                    (1.730, 0.550, lato * 0.186)], 0.009, LED, 8)

    # le pance: dietro alla gomma davanti c'e' subito un fianco pieno fino al
    # fondo; piu' indietro si scava sotto, e poi si chiude a bottiglia
    tavola = [
        (1.205, 0.720, 0.820, 0.800, 0.110, 0.450, 0.440), (1.170, 0.640, 0.850, 0.840, 0.090, 0.505, 0.490),
        (1.050, 0.500, 0.866, 0.858, 0.075, 0.552, 0.535), (0.880, 0.330, 0.872, 0.864, 0.070, 0.585, 0.590),
        (0.620, 0.240, 0.874, 0.850, 0.070, 0.602, 0.630), (0.400, 0.240, 0.874, 0.730, 0.070, 0.606, 0.645),
        (0.100, 0.240, 0.870, 0.560, 0.070, 0.606, 0.655), (-0.180, 0.240, 0.842, 0.490, 0.070, 0.598, 0.660),
        (-0.550, 0.240, 0.700, 0.430, 0.070, 0.565, 0.640), (-0.880, 0.210, 0.540, 0.370, 0.075, 0.515, 0.600),
        (-1.200, 0.160, 0.390, 0.290, 0.085, 0.445, 0.540), (-1.500, 0.100, 0.250, 0.210, 0.100, 0.370, 0.450)]
    liscia = _liscia(tavola, m.di(1, 3, 6))
    for lato in (-1, 1):
        sezioni = []
        for x, zi, zo, zs, y0, y1, yi in liscia:
            h = y1 - y0
            giro = [(y0, zi), (y0, (zi + zs) / 2), (y0 + 0.02 * h, zs), (y0 + 0.30 * h, zs + (zo - zs) * 0.30),
                    (y0 + 0.62 * h, zo - 0.006), (y0 + 0.84 * h, zo), (y1 - 0.010, zo - 0.055),
                    (y1 + (yi - y1) * 0.30, zo - (zo - zi) * 0.36), (yi, zi)]
            n, fitto, tondo = len(giro), m.di(1, 2, 3), []
            for i in range(n - 1):
                a, b, c, d = giro[max(0, i - 1)], giro[i], giro[i + 1], giro[min(n - 1, i + 2)]
                tondo += [_cr(a, b, c, d, t / fitto) for t in range(fitto)]
            sezioni.append((x, [(y, lato * z) for y, z in tondo + [giro[-1]]]))
        m.loft(sezioni, LIVREA, LIVREA, CARBONIO)
        if livello:
            # le branchie sulla spalla: sei feritoie scure, una dietro l'altra
            for k in range(6):
                x = -0.150 - 0.075 * k
                q = next((a, b) for a, b in zip(liscia, liscia[1:]) if a[0] >= x >= b[0])
                t = (q[0][0] - x) / (q[0][0] - q[1][0])
                zo, y1 = (q[0][i] + (q[1][i] - q[0][i]) * t for i in (2, 5))
                m.pelle([[(x + 0.026, y1 - 0.110, lato * (zo + 0.006)), (x - 0.022, y1 - 0.110, lato * (zo - 0.002))],
                         [(x + 0.022, y1 - 0.030, lato * (zo - 0.008)), (x - 0.026, y1 - 0.030, lato * (zo - 0.020))],
                         [(x + 0.010, y1 + 0.014, lato * (zo - 0.085)), (x - 0.036, y1 + 0.014, lato * (zo - 0.100))]],
                        0.006, CARBONIO)
        # la vela davanti alla ruota dietro: il pannello verticale, che in cima
        # si piega verso il cofano, con la sua luce
        m.pelle([[(-0.660, 0.075, lato * 0.872), (-1.170, 0.075, lato * 0.880)],
                 [(-0.800, 0.360, lato * 0.872), (-1.165, 0.380, lato * 0.884)],
                 [(-0.885, 0.555, lato * 0.862), (-1.210, 0.640, lato * 0.872)],
                 [(-0.930, 0.580, lato * 0.810), (-1.250, 0.690, lato * 0.800)],
                 [(-1.030, 0.585, lato * 0.640), (-1.300, 0.690, lato * 0.560)],
                 [(-1.120, 0.560, lato * 0.440), (-1.330, 0.630, lato * 0.330)]], 0.014, LIVREA)
        if livello:
            m.tubo([(-1.060, 0.592, lato * 0.872), (-0.915, 0.562, lato * 0.874), (-0.885, 0.535, lato * 0.877),
                    (-0.790, 0.330, lato * 0.880), (-0.700, 0.140, lato * 0.880)], 0.009, LED, 8)

    _fondo(m, [(1.18, 0.40), (1.05, 0.860), (0.30, 0.876), (-1.12, 0.880), (-1.18, 0.580), (-1.80, 0.480)],
           0.056, [(-1.40, 0.056), (-1.70, 0.095), (-1.98, 0.165), (-2.20, 0.250)], 0.46,
           m.di((-0.46, 0.46), (-0.46, -0.19, 0.19, 0.46), (-0.46, -0.31, -0.13, 0.13, 0.31, 0.46)))

    # --- l'ala davanti: un piano solo, dritto in mezzo e poi a freccia
    m.ala([(z, 2.790 - 0.755 * max(0.0, abs(z) - 0.250), 0.120 + 0.010 * abs(z), 0.340 - 0.11 * abs(z), 3.0)
           for z in (-0.745, -0.50, -0.250, 0.0, 0.250, 0.50, 0.745)], LIVREA, 0.070, 0.030, punti)
    for z in (-0.100, 0.100):
        m.piastra([(2.740, 0.130), (2.520, 0.130), (2.480, 0.200), (2.700, 0.200)], 0.014, CARBONIO, z)

    def esterno(x):
        """Quanto sta in fuori la paratia: segue la freccia dell'ala."""
        return 0.740 + (2.420 - x) * 0.250
    for lato in (-1, 1):
        # il parafango: nasce dal fianco del muso e sale davanti alla gomma
        arco = [(0.135, 2.330, 2.150, 0.330, 0.352), (0.270, 2.315, 2.130, 0.318, 0.372),
                (0.440, 2.325, 2.060, 0.330, 0.430), (0.600, 2.345, 1.990, 0.375, 0.500),
                (0.720, 2.345, 1.955, 0.415, 0.545), (0.785, 2.320, 1.945, 0.425, 0.552)]
        righe = []
        for z, xa, xb, ya, yb in _liscia(arco, onda):
            righe.append([(xa + (xb - xa) * t, ya + (yb - ya) * t + 0.042 * math.sin(math.pi * t), lato * z)
                          for t in (0.0, 0.33, 0.66, 1.0)])
        righe.append([(x, y, lato * esterno(x)) for x, y in ((2.310, 0.395), (2.190, 0.440),
                                                             (2.070, 0.485), (1.950, 0.520))])
        m.pelle(righe, 0.016, LIVREA)

        def quadro(*punti_xy):
            m.pelle([[(x, y, lato * esterno(x)) for x, y in riga] for riga in punti_xy], 0.016, LIVREA)
        # la paratia e' una cornice: il montante davanti, il piede e la fascia
        quadro([(2.310, 0.395), (2.140, 0.420)], [(2.395, 0.250), (2.225, 0.250)],
               [(2.480, 0.118), (2.300, 0.118)])
        quadro([(2.310, 0.395), (1.950, 0.520)], [(2.200, 0.355), (1.960, 0.420)])
        quadro([(2.480, 0.118), (1.985, 0.112)], [(2.430, 0.175), (1.985, 0.185)])
        m.pelle([[(1.960, 0.470, lato * esterno(1.96)), (1.945, 0.460, lato * 0.62)],
                 [(1.990, 0.120, lato * esterno(1.99)), (2.010, 0.130, lato * 0.62)]], 0.010, CARBONIO)
        # il flap in mezzo, staccato dal muso
        m.ala([(lato * 0.285, 2.560, 0.205, 0.190, 24.0), (lato * 0.45, 2.530, 0.212, 0.200, 25.0),
               (lato * 0.690, 2.440, 0.222, 0.190, 25.0)], CARBONIO, 0.09, 0.05, punti)
        for z in (0.290, 0.560):
            m.piastra([(2.540, 0.125), (2.400, 0.125), (2.400, 0.270), (2.520, 0.215)], 0.010, CARBONIO,
                      lato * z)

    # --- l'ala dietro: il piano che si piega e diventa fianco, il fianco che
    # rientra e poi si riapre, e il flap appoggiato sopra
    def piano(z):
        q = abs(z) / 0.52
        return 0.742 + 0.062 * q * q * (3 - 2 * q)
    zeta = [-0.52 + 1.04 * k / m.di(4, 8, 16) for k in range(m.di(4, 8, 16) + 1)]
    m.ala([(z, -2.160, piano(z), 0.310, 7.0) for z in zeta], LIVREA, 0.085, 0.050, punti)
    m.ala([(z * 1.14, -2.425, piano(z) + 0.075, 0.205, 20.0) for z in zeta], LIVREA, 0.090, 0.050, punti)
    for z in (-0.20, 0.20):
        m.piastra([(-2.400, 0.780), (-2.500, 0.800), (-2.560, 0.905), (-2.470, 0.890)], 0.008, CARBONIO, z)
    fianco = [(0.804, 0.518, -2.160, -2.462), (0.800, 0.556, -2.120, -2.460), (0.768, 0.580, -2.040, -2.452),
              (0.700, 0.562, -1.955, -2.425), (0.600, 0.492, -1.870, -2.372), (0.500, 0.432, -1.830, -2.318),
              (0.400, 0.424, -1.835, -2.275), (0.290, 0.450, -1.880, -2.240), (0.185, 0.482, -1.940, -2.205)]
    for lato in (-1, 1):
        lungo = _liscia(fianco, onda)
        m.pelle([[(xa + (xb - xa) * t, y, lato * (z + 0.012 * math.sin(math.pi * t)))
                  for t in (0.0, 0.25, 0.5, 0.75, 1.0)] for y, z, xa, xb in lungo], 0.015, LIVREA)
        # le alette in cima, verso l'esterno
        m.pelle([[(-2.425, 0.868, lato * 0.590), (-2.620, 0.945, lato * 0.590)],
                 [(-2.450, 0.850, lato * 0.640), (-2.625, 0.905, lato * 0.655)]], 0.012, LIVREA)
        for a, b in ((0.690, 0.515), (0.385, 0.195)):
            tratto = [(xb - 0.010, y, lato * z) for y, z, _xa, xb in lungo if b <= y <= a]
            if len(tratto) > 1:
                m.tubo(tratto, 0.011, LUCE, 8)
        m.lama((-1.930, 0.430, lato * 0.075), (-2.290, 0.765, lato * 0.085), 0.170, 0.020)
    m.ala([(z, -2.020, 0.470, 0.230, 6.0) for z in (-0.430, 0.0, 0.430)], CARBONIO, 0.09, 0.05, punti)
    # la struttura d'urto, con in fondo il pannello di luci
    m.scocca([(-1.560, 0.170, 0.150, 0.180, 0.470), (-1.900, 0.105, 0.090, 0.270, 0.460),
              (-2.270, 0.058, 0.058, 0.310, 0.440)], 4.0, CARBONIO, CARBONIO, CARBONIO)
    m.scatola(-2.292, -2.268, 0.308, 0.442, -0.056, 0.056, LUCE)

    _specchi(m, 0.690, 0.722, 0.455, 0.285)
    if livello:
        for lato in (-1, 1):
            m.tubo([(0.698, 0.722, lato * 0.385), (0.692, 0.722, lato * 0.525)], 0.008, LED, 8)
    for x, larga, quote, tirante in ((fronte, 0.30, ((0.245, 0.02), (0.460, 0.03)), 0.500),
                                     (retro, 0.35, ((0.220, 0.03), (0.430, -0.02)), 0.425)):
        for lato in (-1, 1):
            # il filo esterno e' lo stesso davanti e dietro: 1,80 in tutto
            zc = lato * (0.90 - larga / 2)
            m.ruota(x, RAGGIO_RUOTA_FE, zc - larga / 2, zc + larga / 2, lato,
                    (RAGGIO_RUOTA_FE, RAGGIO_CERCHIO_FE), m.di(6, 8, 10))
            # l'anello liscio che chiude il cerchio: le razze si vedono in mezzo
            f, rc = zc + lato * larga * 0.45, RAGGIO_CERCHIO_FE
            m.tornio(x, RAGGIO_RUOTA_FE, [(rc * 0.93, f - lato * 0.012), (rc * 0.58, f - lato * 0.030)],
                     CERCHIO, m.di(16, 32, 56), (rc * 0.7, f - lato * 0.5))
            _sospensione(m, x, RAGGIO_RUOTA_FE, zc - lato * larga / 2, lato,
                         lato * (0.200 if x > 0 else 0.14), quote, tirante, larga)
    return m.vertici()


_FATTE: dict = {}


def quale(tipo: str, squadra: str) -> str:
    """La forma che tocca a questa squadra: "" e' quella di base."""
    return squadra if tipo != "fe" and squadra in forme_squadre.FORME else ""


def mesh(tipo: str = "f1", livello: int = 2, squadra: str = "") -> array:
    """Il modello, costruito una volta sola: `livello` 0 per chi sta lontano,
    1 per la vista di prima, 2 per chi si guarda da vicino. In Formula E la
    scocca e' uguale per tutti, e la squadra non conta."""
    squadra = quale(tipo, squadra)
    chiave = (tipo, livello, squadra)
    if chiave not in _FATTE:
        _FATTE[chiave] = costruisci_gen4(livello) if tipo == "fe" else costruisci(livello, squadra)
    return _FATTE[chiave]
