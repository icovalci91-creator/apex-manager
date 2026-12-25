"""Le forme delle monoposto: la Formula 1 del 2026 e la Gen3 Evo di Formula E.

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
from .monoposto import (CARBONIO, CARREGGIATA, CARREGGIATA_FE, CASCO, CERCHIO, GOMMA, HALO, LIVREA,
                        LUCE, METALLO, PASSO, PASSO_FE, RAGGIO_CERCHIO, RAGGIO_CERCHIO_FE,
                        RAGGIO_RUOTA, RAGGIO_RUOTA_FE, SPECCHIO, TELECAMERA, TUTA, VISIERA, _cr,
                        _croce, _liscia, _Mesh, _norm, _sezione, _sub)


class _Fine(_Mesh):
    """Un modello che si smussa dappertutto, con quanti lati servono al suo
    livello di dettaglio."""
    smussate = tuple(range(13))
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


def costruisci_gen3(livello: int = 2) -> array:
    """La Gen3 Evo di Formula E: a punta di freccia, col muso basso e stretto,
    le pance corte tagliate a spigolo, niente presa d'aria (non c'e' niente da
    far respirare) e dietro le due derive che riparano le ruote e reggono l'ala."""
    m = _Fine(livello)
    m.smusso = math.cos(math.radians(32))
    fronte, retro = PASSO_FE / 2, -PASSO_FE / 2
    m.scocca([
        (2.560, 0.055, 0.045, 0.110, 0.140), (2.500, 0.100, 0.070, 0.095, 0.185),
        (2.250, 0.135, 0.085, 0.100, 0.265), (1.900, 0.165, 0.110, 0.115, 0.365),
        (1.450, 0.205, 0.150, 0.125, 0.485), (0.950, 0.262, 0.205, 0.110, 0.595),
        (0.500, 0.305, 0.250, 0.100, 0.645), (0.050, 0.330, 0.268, 0.100, 0.665),
        (-0.250, 0.325, 0.240, 0.100, 0.665), (-0.600, 0.290, 0.180, 0.100, 0.610),
        (-1.000, 0.240, 0.130, 0.105, 0.530), (-1.450, 0.180, 0.090, 0.125, 0.440),
        (-1.900, 0.130, 0.070, 0.155, 0.370), (-2.220, 0.095, 0.055, 0.185, 0.330)],
        2.0, LIVREA, LIVREA, CARBONIO)
    _abitacolo(m, 0.655, (0.02, 0.757, 0.0), (0.35, 0.615), 0.235)
    _halo(m, 0.33, 0.885, 0.655, 0.262)
    # il roll-bar chiuso e il dorso a lama
    m.scocca([
        (-0.170, 0.120, 0.070, 0.640, 0.860), (-0.230, 0.150, 0.066, 0.560, 0.935),
        (-0.420, 0.170, 0.040, 0.480, 0.925), (-0.800, 0.150, 0.024, 0.430, 0.810),
        (-1.250, 0.112, 0.018, 0.370, 0.655), (-1.700, 0.075, 0.016, 0.320, 0.505),
        (-2.050, 0.050, 0.014, 0.300, 0.400)], 1.8, LIVREA, CARBONIO, CARBONIO)
    m.scatola(-0.335, -0.265, 0.925, 0.950, -0.015, 0.015, CARBONIO)
    m.scatola(-0.345, -0.245, 0.945, 0.980, -0.080, 0.080, TELECAMERA)

    # le pance: lo spigolo vivo a meta' altezza, che dietro si stringe
    for lato in (-1, 1):
        def pancia(x, zi, zo, y0, ys, y1):
            return (x, [(y, lato * z) for y, z in (
                (y0, zi), (y0, zi + (zo - zi) * 0.62), (ys - 0.03, zo - 0.012), (ys, zo),
                (ys + (y1 - ys) * 0.45, zo - (zo - zi) * 0.20), (y1, zi + (zo - zi) * 0.25), (y1, zi))])
        sezioni = [pancia(0.720, 0.250, 0.500, 0.250, 0.370, 0.520),
                   pancia(0.550, 0.250, 0.590, 0.170, 0.360, 0.548),
                   pancia(0.200, 0.255, 0.655, 0.130, 0.335, 0.540),
                   pancia(-0.250, 0.250, 0.640, 0.115, 0.300, 0.500),
                   pancia(-0.700, 0.225, 0.540, 0.110, 0.255, 0.425),
                   pancia(-1.100, 0.185, 0.385, 0.110, 0.205, 0.330),
                   pancia(-1.400, 0.140, 0.235, 0.110, 0.165, 0.245)]
        sezioni = _liscia(sezioni, m.di(1, 2, 4))
        m.loft(sezioni, LIVREA, None, None)
        x0, sez = sezioni[0]
        cy, cz = sum(p[0] for p in sez) / len(sez), sum(p[1] for p in sez) / len(sez)

        def bocca(x, k):
            return (x, [(cy + (y - cy) * k, cz + (z - cz) * k) for y, z in sez])
        m.loft([sezioni[0], bocca(x0 + 0.004, 0.90)], LIVREA)
        m.loft([bocca(x0 + 0.004, 0.90), bocca(x0 - 0.05, 0.80)], CARBONIO, None, CARBONIO)

    _fondo(m, [(1.15, 0.30), (0.90, 0.56), (0.45, 0.655), (-0.80, 0.665), (-1.15, 0.58),
               (-1.75, 0.46)], 0.056, [(-1.30, 0.056), (-1.60, 0.080), (-1.90, 0.150),
                                       (-2.18, 0.260)], 0.44,
           m.di((-0.44, 0.44), (-0.44, -0.18, 0.18, 0.44), (-0.44, -0.27, -0.09, 0.09, 0.27, 0.44)))

    # l'ala davanti: a freccia, larga quanto la macchina, che nasce dalla punta
    def davanti(z):
        q = abs(z) / 0.83
        return 2.600 - 0.250 * q ** 1.25, 0.070 + 0.014 * q
    n, punti = m.di(6, 10, 16), m.di(4, 8, 12)
    m.ala([(z, *davanti(z), 0.250 - 0.03 * abs(z), 4.0)
           for z in (-0.83 + 1.66 * k / n for k in range(n + 1))], LIVREA, 0.085, 0.035, punti)
    for lato in (-1, 1):
        sez = []
        for z in (0.20, 0.40, 0.60, 0.815):
            x, y = davanti(z)
            sez.append((lato * z, x - 0.205, y + 0.048, 0.150, 20.0))
        m.ala(sez, LIVREA, 0.095, 0.055, punti)
        x, _ = davanti(0.83)
        m.vela([((a, 0.036, lato * b), (a - 0.02, c, lato * (b - 0.02))) for a, b, c in _liscia(
            [(x + 0.03, 0.825, 0.095), (x - 0.12, 0.834, 0.175), (x - 0.28, 0.842, 0.225),
             (x - 0.40, 0.848, 0.205)], m.di(1, 2, 4))], 0.013, LIVREA)
        # le derive dietro: una paratia che sale dal fondo, dietro alla ruota
        zc = CARREGGIATA_FE / 2
        for z, sporge in ((zc + 0.135, 0.0), (zc - 0.155, 0.05)):
            m.piastra([(-1.830, 0.070), (-2.235, 0.070), (-2.330 + sporge, 0.330),
                       (-2.420 + sporge, 0.700), (-2.270 + sporge, 0.735), (-1.930, 0.640),
                       (-1.880, 0.560), (-1.910, 0.350)], 0.014, LIVREA, lato * z)
        m.vela([((-2.232, 0.070, lato * (zc - 0.155)), (-2.232, 0.070, lato * (zc + 0.135))),
                ((-2.300, 0.330, lato * (zc - 0.155)), (-2.328, 0.330, lato * (zc + 0.135)))], 0.012,
               CARBONIO)
        m.vela([((-1.925, 0.625, lato * (zc - 0.155)), (-1.925, 0.638, lato * (zc + 0.135))),
                ((-2.100, 0.680, lato * (zc - 0.155)), (-2.100, 0.688, lato * (zc + 0.135)))], 0.012,
               LIVREA)
        m.scatola(-2.426, -2.412, 0.560, 0.690, *sorted((lato * (zc + 0.128), lato * (zc + 0.142))),
                  LUCE)
        m.lama((-2.05, 0.30, lato * 0.10), (-2.20, 0.700, lato * 0.30), 0.12, 0.018)
    m.ala([(z, -2.130, 0.690, 0.200, 9.0) for z in (-0.86, -0.4, 0.0, 0.4, 0.86)], LIVREA, 0.12,
          0.055, punti)
    m.ala([(z, -2.310, 0.732, 0.130, 26.0) for z in (-0.86, -0.4, 0.0, 0.4, 0.86)], LIVREA, 0.10,
          0.055, punti)
    m.scatola(-2.250, -2.215, 0.235, 0.300, -0.05, 0.05, LUCE)
    _specchi(m, 0.470, 0.720, 0.525, 0.265)
    for x, larga, quote, tirante in ((fronte, 0.26, ((0.235, 0.02), (0.430, 0.02)), 0.455),
                                     (retro, 0.30, ((0.215, 0.03), (0.410, -0.02)), 0.415)):
        for lato in (-1, 1):
            zc = lato * CARREGGIATA_FE / 2
            m.ruota(x, RAGGIO_RUOTA_FE, zc - larga / 2, zc + larga / 2, lato,
                    (RAGGIO_RUOTA_FE, RAGGIO_CERCHIO_FE), m.di(6, 8, 8))
            _sospensione(m, x, RAGGIO_RUOTA_FE, zc - lato * larga / 2, lato,
                         lato * (0.165 if x > 0 else 0.14), quote, tirante, larga)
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
        _FATTE[chiave] = costruisci_gen3(livello) if tipo == "fe" else costruisci(livello, squadra)
    return _FATTE[chiave]
