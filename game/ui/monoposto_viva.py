"""Le monoposto della vista realistica, da Alta in su.

Le quote e il riferimento sono quelli di `monoposto` - la livrea ci si stende
sopra allo stesso modo - ma la carrozzeria si guarda da vicino: le pance hanno
il labbro che sporge e lo scavo sotto, la bocca dei radiatori e' un buco vero,
le ali sono profili separati con la fessura in mezzo e le estremita' che
arretrano, le gomme hanno la spalla tonda, i bracci delle sospensioni sono
lame e non tubi, e in macchina ci sono il volante e le mani del pilota.

Le ombre continuano a farle i modelli di prima: a terra non si distinguono, e
costano un quarto.
"""
from __future__ import annotations

import math
from array import array

from .monoposto import (CARBONIO, CARREGGIATA, CASCO, CERCHIO, GOMMA, HALO, LIVREA, PASSO,
                        RAGGIO_CERCHIO, RAGGIO_RUOTA, SECONDA, _cr, _croce, _liscia, _Mesh,
                        _norm, _sezione, _sub, costruisci_fe)


class _Fine(_Mesh):
    """Un modello che si smussa dappertutto, con le ruote e i bracci fatti
    meglio."""
    smussate = (LIVREA, SECONDA, CASCO, CARBONIO, GOMMA, CERCHIO, HALO)
    smusso = math.cos(math.radians(38))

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

    def ruota(self, cx, cy, z0, z1, esterno: int, parte_gomma, parte_cerchio,
              lati: int = 24, raggi=None, razze: int = 0) -> None:
        r, rc = raggi or (RAGGIO_RUOTA, RAGGIO_CERCHIO)
        zc, m = (z0 + z1) / 2, (z1 - z0) / 2
        # mezzo profilo della gomma, dal tallone al centro del battistrada
        mezzo = [(rc, 0.90), (rc + (r - rc) * 0.18, 0.985), (rc + (r - rc) * 0.42, 1.0),
                 (rc + (r - rc) * 0.66, 0.985), (rc + (r - rc) * 0.84, 0.94),
                 (rc + (r - rc) * 0.945, 0.865), (r * 0.995, 0.76), (r, 0.45), (r, 0.0)]
        giro = [(a, zc - m * b) for a, b in mezzo] + [(a, zc + m * b) for a, b in mezzo[-2::-1]]
        self.tornio(cx, cy, giro, parte_gomma, 64, ((r + rc) / 2, zc))
        # dentro: il cerchio con la canna, la copertura quasi piena e il dado
        for lato in (-1, 1):
            z = zc + lato * m * 0.90
            if lato != esterno:
                self.tornio(cx, cy, [(rc, z), (0.10, z - lato * 0.05), (0.0, z - lato * 0.05)],
                            CARBONIO, 40, (rc * 0.5, z - lato * 0.5))
                continue
            self.tornio(cx, cy, [(rc, z), (rc * 0.955, z + lato * 0.004), (rc * 0.93, z),
                                 (rc * 0.905, z - lato * 0.045)], parte_cerchio, 64,
                        (rc * 0.95, z - lato * 0.5))
            self.tornio(cx, cy, [(rc * 0.905, z - lato * 0.045), (0.05, z - lato * 0.075),
                                 (0.0, z - lato * 0.075)], CARBONIO, 48,
                        (rc * 0.5, z - lato * 0.5))
            n = razze or 10
            for k in range(n):
                a = 2 * math.pi * k / n
                for da in (-0.13, 0.13):        # razze a forcella
                    self._razza(cx, cy, a, a + da, 0.055, rc * 0.915, z - lato * 0.052, lato,
                                parte_cerchio)
            self.tornio(cx, cy, [(0.072, z - lato * 0.075), (0.066, z - lato * 0.035),
                                 (0.040, z - lato * 0.026), (0.036, z - lato * 0.002),
                                 (0.0, z - lato * 0.002)], parte_cerchio, 24,
                        (0.02, z - lato * 0.5))

    def _razza(self, cx, cy, a0, a1, r0, r1, z, lato, parte) -> None:
        p0 = (cx + r0 * math.cos(a0), cy + r0 * math.sin(a0))
        p1 = (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1))
        d = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        q = (-(p1[1] - p0[1]) / d, (p1[0] - p0[0]) / d)
        cima, base = z + lato * 0.004, z - lato * 0.03
        w0, w1 = 0.013, 0.010
        A, B = (p0[0] - q[0] * w0, p0[1] - q[1] * w0), (p0[0] + q[0] * w0, p0[1] + q[1] * w0)
        E, F = (p1[0] - q[0] * w1, p1[1] - q[1] * w1), (p1[0] + q[0] * w1, p1[1] + q[1] * w1)
        dentro = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (cima + base) / 2)
        self.quad((*A, cima), (*E, cima), (*F, cima), (*B, cima), parte, dentro)
        for s, t in ((A, E), (F, B)):
            self.quad((*s, cima), (*t, cima), (*t, base), (*s, base), parte, dentro)

    def trave(self, a, b, spessore: float, parte: int, lati: int = 6) -> None:
        super().trave(a, b, spessore, parte, 14 if parte == HALO else 10)

    def lama(self, a, b, corda: float, spesso: float, parte: int = CARBONIO) -> None:
        """Un braccio delle sospensioni: una lama con la corda lungo la
        macchina, tonda davanti e affilata dietro."""
        f = _norm(_sub(b, a))
        u = _norm((1.0 - f[0] * f[0], -f[0] * f[1], -f[0] * f[2]))     # avanti, di traverso
        w = _croce(f, u)
        taglio = ((0.5, 0.0), (0.35, 0.4), (0.0, 0.5), (-0.5, 0.0), (0.0, -0.5), (0.35, -0.4))
        pa, pb = ([tuple(p[i] + u[i] * s * corda + w[i] * t * spesso for i in range(3))
                   for s, t in taglio] for p in (a, b))
        m = tuple((a[k] + b[k]) / 2 for k in range(3))
        for i in range(len(taglio)):
            j = (i + 1) % len(taglio)
            self.quad(pa[i], pa[j], pb[j], pb[i], parte, m)

    def tubo(self, punti: list, raggio: float, parte: int, lati: int = 14) -> None:
        """Un tubo che segue una curva, senza gradini nei gomiti."""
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
            self.quad(su(b, 1), su(d, 1), su(d, -1), su(b, -1), parte, m)


def _pilota(m, casco, r=(0.15, 0.14, 0.13), volante=(0.36, 0.665)) -> None:
    """Il casco con la visiera, il collare, il volante e i guanti."""
    m.sfera(casco, *r, CASCO, 20, 32)
    m.sfera(casco, r[0] * 1.03, r[1] * 1.03, r[2] * 1.03, CARBONIO, 6, 20,
            alto=(math.radians(68), math.radians(98)), giro=(math.radians(-64), math.radians(64)))
    x, y, _ = casco
    m.loft([(x + 0.13, _sezione(0.13, 0.09, y - 0.19, y - 0.10, 2.4, 20)),
            (x - 0.14, _sezione(0.17, 0.12, y - 0.19, y - 0.07, 2.4, 20))], CARBONIO, CARBONIO,
           CARBONIO)
    vx, vy = volante
    m.scatola(vx - 0.012, vx + 0.02, vy - 0.045, vy + 0.045, -0.085, 0.085, CARBONIO)
    for lato in (-1, 1):
        m.sfera((vx - 0.01, vy, lato * 0.115), 0.035, 0.05, 0.035, CARBONIO, 8, 12)
        m.tubo([(vx - 0.03, vy - 0.02, lato * 0.12), (vx - 0.13, vy - 0.05, lato * 0.17),
                (vx - 0.26, vy - 0.02, lato * 0.18)], 0.038, SECONDA, 12)


def _halo(m, avanti: float, alto: float, base: float, largo: float) -> None:
    anello = []
    for k in range(37):
        t = math.radians(-108 + 216 * k / 36)
        anello.append((0.03 + avanti * math.cos(t), alto - 0.035 * (1 - math.cos(t)),
                       largo * math.sin(t)))
    coda = [(anello[-1][0] - 0.08, base + 0.06, anello[-1][2] * 1.02),
            (anello[-1][0] - 0.12, base, anello[-1][2] * 1.02)]
    testa = [(x, y, -z) for x, y, z in reversed(coda)]
    m.tubo(testa + anello + coda, 0.028, HALO)
    # il montante davanti e' una lama, non un tubo: ci si guarda attraverso
    m.lama((0.03 + avanti + 0.09, base - 0.02, 0.0), (0.03 + avanti - 0.01, alto, 0.0), 0.10,
           0.034, HALO)


def costruisci() -> array:
    """La Formula 1 del 2026."""
    m = _Fine()
    fronte, retro = PASSO / 2, -PASSO / 2

    # --- la scocca, dal muso allo scarico
    scocca = [
        (2.93, 0.050, 0.045, 0.200, 0.255), (2.88, 0.095, 0.080, 0.185, 0.275),
        (2.62, 0.130, 0.105, 0.175, 0.335), (2.25, 0.155, 0.125, 0.165, 0.415),
        (1.85, 0.185, 0.150, 0.155, 0.505), (1.40, 0.215, 0.175, 0.135, 0.600),
        (0.95, 0.265, 0.215, 0.115, 0.660), (0.50, 0.320, 0.265, 0.105, 0.695),
        (0.05, 0.350, 0.285, 0.105, 0.715), (-0.22, 0.350, 0.165, 0.105, 0.985),
        (-0.42, 0.335, 0.135, 0.110, 1.000), (-0.70, 0.300, 0.105, 0.120, 0.940),
        (-1.05, 0.250, 0.080, 0.130, 0.810), (-1.45, 0.195, 0.065, 0.150, 0.655),
        (-1.85, 0.140, 0.055, 0.180, 0.515), (-2.20, 0.100, 0.050, 0.225, 0.420),
        (-2.42, 0.070, 0.045, 0.265, 0.365)]
    m.loft([(x, _sezione(wb, wt, y0, y1, 2.35, 44)) for x, wb, wt, y0, y1 in _liscia(scocca, 4)],
           LIVREA, LIVREA, CARBONIO)
    m.loft([(0.53, _sezione(0.20, 0.225, 0.52, 0.730, 2.8, 28)),
            (0.10, _sezione(0.23, 0.255, 0.52, 0.742, 2.8, 28)),
            (-0.20, _sezione(0.22, 0.225, 0.52, 0.745, 2.8, 28))], CARBONIO, CARBONIO, CARBONIO)
    # il bordo imbottito dell'abitacolo
    bordo = [(0.50, 0.725, 0.12), (0.42, 0.735, 0.205), (0.20, 0.745, 0.250),
             (-0.04, 0.765, 0.252), (-0.18, 0.80, 0.215)]
    for lato in (-1, 1):
        m.tubo([(x, y, lato * z) for x, y, z in _liscia(bordo, 4)], 0.024, CARBONIO, 10)
    _pilota(m, (0.02, 0.81, 0.0))
    _halo(m, 0.34, 0.935, 0.70, 0.27)
    # la bocca del motore: il labbro e il buco
    m.loft([(-0.165, _sezione(0.120, 0.095, 0.875, 0.990, 2.6, 28)),
            (-0.235, _sezione(0.140, 0.115, 0.860, 1.005, 2.6, 28))], LIVREA, CARBONIO, None)
    m.loft([(-0.160, _sezione(0.100, 0.078, 0.888, 0.977, 2.6, 28)),
            (-0.166, _sezione(0.104, 0.082, 0.885, 0.980, 2.6, 28))], CARBONIO, CARBONIO, None)
    m.scatola(-0.42, -0.31, 1.005, 1.045, -0.085, 0.085, CARBONIO)
    # la pinna
    m.piastra([(-0.75, 0.90), (-0.95, 0.90), (-1.60, 0.72), (-2.02, 0.60), (-2.02, 0.44),
               (-1.60, 0.58)], 0.012, LIVREA)

    # --- le pance: labbro in alto, scavo sotto, e la rampa che scende dietro
    tavola = [  # x, interno, esterno, sotto, scavo, labbro, cima
        (0.62, 0.27, 0.690, 0.40, 0.44, 0.545, 0.615), (0.50, 0.27, 0.735, 0.30, 0.50, 0.535, 0.622),
        (0.20, 0.27, 0.760, 0.17, 0.50, 0.505, 0.615), (-0.20, 0.26, 0.755, 0.14, 0.52, 0.440, 0.580),
        (-0.60, 0.24, 0.715, 0.13, 0.54, 0.345, 0.505), (-1.00, 0.21, 0.610, 0.12, 0.50, 0.255, 0.405),
        (-1.40, 0.17, 0.440, 0.11, 0.38, 0.195, 0.310), (-1.80, 0.12, 0.240, 0.11, 0.21, 0.160, 0.225)]
    for lato in (-1, 1):
        sezioni = []
        for x, zi, zo, y0, zs, yl, y1 in _liscia(tavola, 4):
            giro = [(y0, zi), (y0, (zi + zs) / 2), (y0 + (yl - y0) * 0.30, zs),
                    (y0 + (yl - y0) * 0.72, zs + (zo - zs) * 0.45), (yl - 0.012, zo - 0.012),
                    (yl + (y1 - yl) * 0.25, zo), (yl + (y1 - yl) * 0.70, zo - 0.028),
                    (y1 - 0.004, zo - 0.10), (y1, zi + (zo - zi) * 0.45), (y1, zi)]
            n, liscio = len(giro), []
            for i in range(n - 1):
                a, b, c, d = giro[max(0, i - 1)], giro[i], giro[i + 1], giro[min(n - 1, i + 2)]
                liscio += [_cr(a, b, c, d, t / 3) for t in range(3)]
            sezioni.append((x, [(y, lato * z) for y, z in liscio + [giro[-1]]]))
        m.loft(sezioni, SECONDA, None, None)
        # la bocca dei radiatori: il labbro gira dentro e finisce nel buio
        x0, sez = sezioni[0]
        cy, cz = sum(p[0] for p in sez) / len(sez), sum(p[1] for p in sez) / len(sez)

        def dentro(x, k):
            return (x, [(cy + (y - cy) * k, cz + (z - cz) * k) for y, z in sez])
        m.loft([sezioni[0], dentro(x0 + 0.012, 0.95), dentro(x0 + 0.004, 0.88)], SECONDA)
        m.loft([dentro(x0 + 0.004, 0.88), dentro(x0 - 0.02, 0.84)], CARBONIO, None, CARBONIO)
        for k in range(9):
            x = -0.10 - 0.062 * k
            y = 0.587 - 0.012 * k - 0.0011 * k * k
            m.scatola(x - 0.024, x, y - 0.004, y + 0.007, *sorted((lato * 0.335, lato * 0.455)),
                      CARBONIO)

    # --- il fondo: la tavola, il bordo arricciato, i deviatori davanti
    fondo = _liscia([(1.22, 0.34), (0.98, 0.66), (0.60, 0.765), (-0.40, 0.780), (-1.15, 0.775),
                     (-1.42, 0.60), (-2.02, 0.50)], 3)
    for (xa, wa), (xb, wb) in zip(fondo, fondo[1:]):
        for y, via in ((0.035, 1.0), (0.062, -1.0)):
            m.quad((xa, y, -wa), (xa, y, wa), (xb, y, wb), (xb, y, -wb), CARBONIO,
                   ((xa + xb) / 2, via, 0.0))
    for lato in (-1, 1):
        m.vela([((x, 0.035, lato * w), (x, 0.085 + 0.02 * math.sin(k * 1.3), lato * (w + 0.018)))
                for k, (x, w) in enumerate(fondo)], 0.010, CARBONIO)
        for z, alto, arretra in ((0.40, 0.30, 0.0), (0.54, 0.27, 0.07), (0.67, 0.36, 0.14)):
            punti = [(1.24 - arretra, z - 0.05), (1.06 - arretra, z), (0.86 - arretra, z + 0.05),
                     (0.70 - arretra, z + 0.07)]
            m.vela([((x, 0.055, lato * w), (x - 0.03, alto - 0.05 * k, lato * (w + 0.012)))
                    for k, (x, w) in enumerate(_liscia(punti, 3)[:])
                    if alto - 0.05 * k > 0.09], 0.010, CARBONIO)
    rampa = [(-1.50, 0.062), (-1.75, 0.095), (-2.00, 0.175), (-2.30, 0.310)]
    for (xa, ya), (xb, yb) in zip(rampa, rampa[1:]):
        m.quad((xa, ya, -0.50), (xa, ya, 0.50), (xb, yb, 0.50), (xb, yb, -0.50), CARBONIO,
               ((xa + xb) / 2, -1.0, 0.0))
    for z in (-0.50, -0.30, -0.12, 0.12, 0.30, 0.50):
        m.piastra([(-1.55, 0.045), (-2.30, 0.075), (-2.32, 0.315), (-2.00, 0.18), (-1.75, 0.10)],
                  0.010, CARBONIO, z)

    # --- l'ala anteriore: tre profili separati, che ai lati arretrano e si alzano
    def anteriore(z):
        q = abs(z) / 0.93
        return 2.985 - 0.16 * q ** 1.8, 0.074 + 0.022 * max(0.0, q - 0.45) ** 2 * 4
    passi = [-0.93 + 1.86 * k / 16 for k in range(17)]
    m.ala([(z, *anteriore(z), 0.255, 2.0 + 5.0 * min(1.0, abs(z) / 0.45)) for z in passi],
          LIVREA, 0.085, 0.035, 14)
    for lato in (-1, 1):
        for parte, dx, dy, corda, a0, a1, z0 in (
                (CARBONIO, 0.232, 0.030, 0.170, 13.0, 19.0, 0.15),
                (SECONDA, 0.375, 0.078, 0.150, 22.0, 30.0, 0.19)):
            sez = []
            for k in range(9):
                t = k / 8
                z = z0 + (0.915 - z0) * t
                x, y = anteriore(z)
                sez.append((lato * z, x - dx, y + dy * (0.75 + 0.25 * min(1.0, t * 3)), corda,
                            a0 + (a1 - a0) * min(1.0, t * 1.6)))
            m.ala(sez, parte, 0.095, 0.055, 12)
        # la paratia, che si apre in fuori, e il suo piede
        x, _ = anteriore(0.93)
        piante = [(x + 0.03, 0.93, 0.115), (x - 0.12, 0.938, 0.20), (x - 0.30, 0.945, 0.262),
                  (x - 0.46, 0.950, 0.275), (x - 0.56, 0.952, 0.245)]
        m.vela([((a, 0.045, lato * b), (a - 0.015, c, lato * (b - 0.012)))
                for a, b, c in _liscia(piante, 4)], 0.014, LIVREA)
        m.scatola(x - 0.50, x - 0.02, 0.040, 0.050, *sorted((lato * 0.86, lato * 0.955)), CARBONIO)
        m.lama((2.74, 0.085, lato * 0.075), (2.72, 0.24, lato * 0.070), 0.14, 0.014)
        m.scatola(1.90, 2.02, 0.455, 0.495, *sorted((lato * 0.13, lato * 0.18)), CARBONIO)
    m.trave((2.30, 0.41, 0.0), (2.32, 0.52, 0.0), 0.006, CARBONIO)     # il tubo di Pitot

    # --- l'ala posteriore
    q = [-0.505 + 1.01 * k / 8 for k in range(9)]
    m.ala([(z, -2.30, 0.800 - 0.012 * math.cos(z * 3.1), 0.285, 8.0) for z in q], LIVREA, 0.12,
          0.055, 14)
    m.ala([(z, -2.555, 0.892, 0.185, 29.0) for z in q], SECONDA, 0.10, 0.055, 14)
    m.ala([(-0.42, -2.32, 0.400, 0.13, 6.0), (0.42, -2.32, 0.400, 0.13, 6.0)], CARBONIO, 0.12, 0.04)
    m.ala([(-0.42, -2.44, 0.445, 0.10, 22.0), (0.42, -2.44, 0.445, 0.10, 22.0)], CARBONIO, 0.12,
          0.04)
    for lato in (-1, 1):
        giro = [(-2.255, 0.80), (-2.275, 0.905), (-2.34, 0.965), (-2.60, 1.035), (-2.74, 1.045),
                (-2.80, 1.00), (-2.80, 0.62), (-2.77, 0.46), (-2.68, 0.345), (-2.52, 0.33),
                (-2.42, 0.42), (-2.33, 0.62)]
        m.piastra(giro, 0.016, LIVREA, lato * 0.512)
        m.lama((-2.36, 0.33, lato * 0.055), (-2.42, 0.86, lato * 0.055), 0.11, 0.016)
    m.scatola(-2.50, -2.455, 0.325, 0.395, -0.045, 0.045, SECONDA)      # la luce rossa
    m.loft([(-2.36, _sezione(0.052, 0.052, 0.385, 0.489, 2.0, 24)),
            (-2.50, _sezione(0.058, 0.058, 0.385, 0.501, 2.0, 24))], CERCHIO, None, CARBONIO)

    # --- gli specchietti
    for lato in (-1, 1):
        def guscio(x, k):
            return (x, [(y, lato * 0.565 + z) for y, z in _sezione(
                0.092 * k, 0.092 * k, 0.792 - 0.036 * k, 0.792 + 0.036 * k, 3.4, 24)])
        m.loft([guscio(0.505, 0.30), guscio(0.495, 0.72), guscio(0.47, 0.95), guscio(0.41, 1.0)],
               SECONDA, SECONDA, CARBONIO)
        m.lama((0.45, 0.60, lato * 0.66), (0.455, 0.76, lato * 0.62), 0.05, 0.008)
        m.lama((0.42, 0.70, lato * 0.28), (0.455, 0.785, lato * 0.48), 0.05, 0.008)

    # --- ruote, freni e sospensioni
    for x, larga, quote in ((fronte, 0.30, (0.25, 0.47)), (retro, 0.385, (0.23, 0.44))):
        for lato in (-1, 1):
            zc = lato * CARREGGIATA / 2
            m.ruota(x, RAGGIO_RUOTA, zc - larga / 2, zc + larga / 2, lato, GOMMA, CERCHIO,
                    razze=9)
            interno = zc - lato * larga / 2
            corpo = lato * (0.17 if x > 0 else 0.15)
            for y in quote:
                su = 0.05 if y > 0.35 else 0.0
                m.lama((x + 0.27, y + su, corpo), (x + 0.02, y, interno), 0.075, 0.018)
                m.lama((x - 0.25, y + su - 0.02, corpo), (x - 0.02, y, interno), 0.075, 0.018)
            m.lama((x + 0.03, 0.52 if x > 0 else 0.48, corpo), (x, 0.24, interno), 0.05, 0.022)
            m.lama((x + 0.12, 0.33, corpo), (x + 0.10, 0.33, interno), 0.06, 0.016)
            m.tornio(x, RAGGIO_RUOTA, [(0.0, interno - lato * 0.075), (0.15, interno - lato * 0.075),
                                       (0.185, interno - lato * 0.05), (0.19, interno + lato * 0.03)],
                     CARBONIO, 36, (0.05, interno))
            m.loft([(x + 0.23, _presa(interno - lato * 0.055, 0.036, 0.25, 0.44)),
                    (x + 0.10, _presa(interno - lato * 0.045, 0.046, 0.24, 0.45))], CARBONIO,
                   CARBONIO, CARBONIO)
    return m.vertici()


def _presa(z, mezza, y0, y1) -> list:
    return [(y, z + w) for y, w in _sezione(mezza, mezza, y0, y1, 4.0, 16)]


def costruisci_gen3() -> array:
    """La Formula E: la forma a spigoli e' quella di prima, con le ruote, il
    pilota e gli smussi nuovi."""
    m = _Fine()
    m.smusso = math.cos(math.radians(30))
    _halo(m, 0.33, 0.885, 0.655, 0.26)
    _pilota(m, (0.02, 0.76, 0.0), (0.151, 0.141, 0.131), (0.35, 0.615))
    return costruisci_fe(True, m)


_FATTE: dict = {}


def mesh(tipo: str = "f1") -> array:
    """Il modello per la vista realistica, costruito una volta sola."""
    if tipo not in _FATTE:
        _FATTE[tipo] = costruisci_gen3() if tipo == "fe" else costruisci()
    return _FATTE[tipo]
