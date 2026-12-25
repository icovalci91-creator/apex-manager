"""Il circuito per la vista 3D realistica: la geometria attorno alla pista.

Eredita da `pista3d.Geometria` quello che resta uguale - il nastro, il terreno, le
strade vere, l'acqua - e rifa' quello che si guarda da vicino: l'erba fino al
bordo dell'asfalto e la ghiaia solo in fondo alle curve, i cordoli bombati, il
guard rail a tre onde o il muro di cemento, le reti con i pali, i pannelli con i
marchi, le tribune con la gente, i palazzi con le finestre, i garage aperti.

Tre cose non finiscono fra i triangoli del mondo ma in elenchi a parte, perche'
le disegna la scheda video ripetendo un modello solo: gli alberi (`piante`), gli
spettatori (`gente`) e - trasparenti, da disegnare per ultime - le reti (`rete`).
Cosi' un bosco da quarantamila alberi pesa otto numeri ad albero.

Ogni vertice dice il suo materiale (i numeri qui sotto, gli stessi di
`shader3d.FS_MONDO`) e dove si trova sulla superficie: `par` e' di solito la
misura di traverso o in altezza, `aux` i metri lungo il giro.
"""
from __future__ import annotations

import math
from array import array

import numpy as np

from . import luoghi, pista3d as G
from .pista3d import CORDOLO, MEZZA_PISTA, _mix

FUGA, CORDOLO_3D, MURO = 20, 21, 22
FACCIATA, CARTELLO, GOMME, RETE = 24, 25, 26, 27
ERBA_BORDO, LAMPADA, TRAGUARDO, PALO = 29, 30, 31, 32
ACCESO = 33                             # fa luce anche di giorno: le gallerie
GUARD_RAIL = 122

BORDO = MEZZA_PISTA + CORDOLO           # dove finisce il cordolo, dal centro
CARTELLI = 8                            # quanti marchi diversi sui pannelli
ALTA_RETE = 3.5
GENTE_MAX = 28000
# i tipi di via di fuga, punto per punto
PRATO, STRETTA, GHIAIA, CITTA = range(4)

# dove crescono anche le palme, in mezzo agli altri alberi
PALME = ("singapore", "miami", "jeddah", "ancol", "yasmarina")


class Circuito(G.Geometria):
    """La geometria di un circuito, con i dettagli della vista realistica."""

    def __init__(self, track, piante_max: int = 42000):
        self.piante_max = piante_max
        self.piante: list = []      # x, y, z, larga, alta, girata, tinta, specie
        self.gente: list = []       # x, y, z, verso dove guarda, caso, caso, notte, colore
        self.rete = array("f")
        self._tribune_dove: list = []
        self.voci = luoghi.leggi(track)     # i luoghi veri, con il nome
        super().__init__(track, True)
        # con le tribune vere certi circuiti arrivano a quarantacinquemila
        # persone: sopra a GENTE_MAX si lascia qualche posto vuoto in piu'
        if len(self.gente) > GENTE_MAX:
            self.gente = self.rng.sample(self.gente, GENTE_MAX)

    # ------------------------------------------------- strisce lungo il giro
    def _nastro_lungo(self, profilo, colore, materiale: int, dove=None, glow: float = 0.0,
                      in_rete: bool = False) -> None:
        """Una striscia che segue la pista. `profilo` e' il suo taglio: una
        fila di (metri dal centro, metri sopra la pista, par); `dove` dice in
        quali punti del giro c'e'."""
        n = self.n
        P, R, S = self._np_P, self._np_R, self._np_S
        idx = np.arange(n) if dove is None else np.nonzero(dove)[0]
        if not len(idx):
            return
        dopo = (idx + 1) % n
        if callable(colore):
            col = np.array([colore(i) for i in idx], float)
        else:
            col = np.tile(np.array(colore, float), (len(idx), 1))
        uno = np.ones(len(idx))
        su = np.array((0.0, 1.0, 0.0))
        fuori = self.rete if in_rete else self.vert
        for (o0, h0, p0), (o1, h1, p1) in zip(profilo, profilo[1:]):
            q = (P[idx] + R[idx] * o0 + su * h0, P[dopo] + R[dopo] * o0 + su * h0,
                 P[dopo] + R[dopo] * o1 + su * h1, P[idx] + R[idx] * o1 + su * h1)
            if o0 == o1:            # una parete: guarda la pista
                nor = R[idx] * -np.sign(o0)
            else:                   # un piano, magari inclinato
                nor = R[idx] * -(h1 - h0) * np.sign(o1 - o0) + su * abs(o1 - o0)
            nor = nor / np.linalg.norm(nor, axis=1)[:, None]
            par = (p0, p0, p1, p1)
            lungo = (S[idx], S[idx + 1], S[idx + 1], S[idx])
            righe = [np.column_stack([q[k], nor, col, uno * glow, uno * materiale,
                                      uno * par[k], lungo[k]]) for k in (0, 1, 2, 0, 2, 3)]
            fuori.frombytes(np.stack(righe, 1).astype(np.float32).tobytes())

    def _pannello(self, a, b, basso: float, alto: float, marca: int, glow: float, nor) -> None:
        """Un pannello con il marchio `marca` fra i punti `a` e `b`."""
        col = (marca / CARTELLI, 1.0, 1.0)
        p = ((a[0], a[1] + basso, a[2]), (b[0], b[1] + basso, b[2]),
             (b[0], b[1] + alto, b[2]), (a[0], a[1] + alto, a[2]))
        self.tri(p[0], p[1], p[2], col, glow, nor, CARTELLO, (0.0, 1.0, 1.0), (0.0, 0.0, 1.0))
        self.tri(p[0], p[2], p[3], col, glow, nor, CARTELLO, (0.0, 1.0, 0.0), (0.0, 1.0, 1.0))

    # ---------------------------------------------------------------- pista
    def _vie_di_fuga(self) -> None:
        """Che cosa c'e' di fianco alla pista, lato per lato: prato sui
        rettilinei; in fondo alle curve asfalto e ghiaia all'esterno e una
        striscia d'asfalto all'interno; in citta' asfalto fino al muro."""
        soglia = 0.8 / G.RAGGIO_CURVA
        k = np.array(self.K)
        # la curva si allarga di qualche punto: la via di fuga comincia prima
        forte = np.zeros(self.n)
        for passo in range(-9, 10):
            vicina = np.roll(k, passo)
            forte = np.where(np.abs(vicina) > np.abs(forte), vicina, forte)
        self.curva = forte
        self.tipo = {}
        for lato in (1, -1):
            tipo = np.where(lato * forte < -soglia, GHIAIA,
                            np.where(lato * forte > soglia, STRETTA, PRATO))
            if self.bioma == "deserto":     # niente prato: asfalto e sabbia
                tipo = np.where(tipo == PRATO, STRETTA, tipo)
            if self.bioma in G.CITTADINI:
                tipo = np.full(self.n, CITTA)
            self.tipo[lato] = tipo

    def _pista(self) -> None:
        P = self._np_P = np.array(self.P)
        self._np_R = np.array(self.R)
        self._np_S = np.r_[0.0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]
        self._vie_di_fuga()
        g = 1.0 if self.notte else 0.0
        m, f = MEZZA_PISTA, self.fuga
        curva = 1.0 / G.RAGGIO_CURVA
        citta = self.bioma in G.CITTADINI
        deserto = self.bioma == "deserto"
        terra = self.pal["terra"]
        mat_terra = G.M_SABBIA if deserto else ERBA_BORDO
        K = np.array(self.K)
        for lato in (1, -1):
            t = self.tipo[lato]
            # il terreno arriva fino all'asfalto, un filo piu' in basso
            self._nastro_lungo([(lato * m, 0.06, 0), (lato * (BORDO + f + 3), 0.02, 14)], terra,
                               mat_terra, t == PRATO, g)
            self._nastro_lungo([(lato * m, 0.08, 0), (lato * (BORDO + 1.6), 0.08, 3.2)],
                               G.FUGA_ASFALTO, FUGA, t == STRETTA, g)
            self._nastro_lungo([(lato * (BORDO + 1.6), 0.06, 3), (lato * (BORDO + f + 3), 0.02, 16)],
                               terra, mat_terra, t == STRETTA, g)
            self._nastro_lungo([(lato * m, 0.08, 0), (lato * (BORDO + f * 0.42), 0.08, 7)],
                               G.FUGA_ASFALTO, FUGA, t == GHIAIA, g)
            self._nastro_lungo([(lato * (BORDO + f * 0.42), 0.07, 0), (lato * (BORDO + f), 0.07, 8)],
                               G.GHIAIA, FUGA if deserto else G.M_GHIAIA, t == GHIAIA, g)
            self._nastro_lungo([(lato * m, 0.08, 0), (lato * (BORDO + f), 0.08, 4)],
                               (0.30, 0.31, 0.33), FUGA, t == CITTA, g)
            # il cordolo, bombato, e la riga bianca
            self._nastro_lungo([(lato * (m - 0.02), 0.10, 0), (lato * (m + 0.9), 0.155, 0.55),
                                (lato * BORDO, 0.12, 1)], G.ROSSO, CORDOLO_3D,
                               np.abs(K) > curva * 0.55, g)
            self._nastro_lungo([(lato * (m - 0.32), 0.115, 0), (lato * (m - 0.14), 0.115, 1)],
                               (0.92, 0.92, 0.92), G.M_PIANO, None, g)
            self._barriera(lato, citta, t, K, g)
        self._nastro_lungo([(-m, 0.10, -1), (-m / 2, 0.10, -0.5), (0, 0.10, 0), (m / 2, 0.10, 0.5),
                            (m, 0.10, 1)], G.ASFALTO, G.M_ASFALTO, None, g)
        primo = np.zeros(self.n, bool)
        primo[0] = True
        self._nastro_lungo([(-m, 0.125, 0), (m, 0.125, 1)], (0.95, 0.95, 0.95), TRAGUARDO, primo, g)
        self._griglia(g)

    def _barriera(self, lato: int, citta: bool, tipo, K, g: float) -> None:
        o = lato * (BORDO + self.fuga)
        if citta:
            cemento = (0.72, 0.72, 0.70)
            self._nastro_lungo([(o, 0, 0), (o, 1.05, 1.05)], cemento, MURO, None, g)
            self._nastro_lungo([(o, 1.05, 1.05), (o + lato * 0.35, 1.05, 1.05)], cemento, MURO,
                               None, g)
        else:
            self._nastro_lungo([(o, 0, 0), (o, 1.02, 1.02)], (0.66, 0.68, 0.70), GUARD_RAIL,
                               None, g)
            # le pile di gomme dove si va a sbattere davvero
            dove = (tipo == GHIAIA) & (lato * K < -1.1 / G.RAGGIO_CURVA)
            self._nastro_lungo([(o - lato, 0, 0), (o - lato, 1.0, 1.0),
                                (o - lato * 0.1, 1.0, 1.6)], (0.1, 0.1, 0.1), GOMME, dove, g)
        x = o + lato * 0.3
        self._nastro_lungo([(x, 1.0, 0), (x, ALTA_RETE, ALTA_RETE - 1.0)], (0.5, 0.52, 0.55), RETE,
                           None, g, in_rete=True)
        self._pali(o + lato * 0.34)

    def _pali(self, off: float) -> None:
        """I pali della rete, ognuno due lame in croce."""
        P, R = self._np_P + self._np_R * off, self._np_R
        F = np.array(self.F)
        su = np.array((0.0, ALTA_RETE + 0.1, 0.0))
        uno = np.ones(self.n)
        col = np.tile((0.42, 0.44, 0.47), (self.n, 1))
        for asse, nor in ((F, -R * math.copysign(1.0, off)), (R, -F)):
            a, b = P - asse * 0.045, P + asse * 0.045
            q = (a, b, b + su, a + su)
            righe = [np.column_stack([q[k], nor, col, uno * 0, uno * PALO, uno * 0, uno * 0])
                     for k in (0, 1, 2, 0, 2, 3)]
            self.rete.frombytes(np.stack(righe, 1).astype(np.float32).tobytes())

    def _griglia(self, g: float) -> None:
        """Le venti piazzole del via."""
        for k in range(20):
            i = (-(3 + k * 2)) % self.n
            lato = -1 if k % 2 == 0 else 1
            p, r, fw = self.P[i], self.R[i], self.F[i]

            def pt(u, v):
                x = lato * 3.2 + u
                return (p[0] + r[0] * x + fw[0] * v, p[1] + 0.12 + fw[1] * v,
                        p[2] + r[2] * x + fw[2] * v)
            for u0, u1, v0, v1 in ((-1.35, 1.35, 0.0, 0.14), (-1.35, -1.21, -1.6, 0.0),
                                   (1.21, 1.35, -1.6, 0.0)):
                self.quad(pt(u0, v0), pt(u1, v0), pt(u1, v1), pt(u0, v1), G.BIANCO, g, (0, 1, 0))

    # -------------------------------------------------------------- tribune
    def _tribune(self) -> None:
        if not luoghi.tribune(self):
            super()._tribune()

    def _tribuna(self, i: int, lato: float, lungo: float, colore) -> bool:
        fatta = super()._tribuna(i, lato, lungo, colore)
        if fatta:
            # ci si segna dov'e': gli alberi non ci crescono dentro
            p, r, fw = self.P[i], self.R[i], self.F[i]
            d = BORDO + self.fuga + 15
            for u in range(-int(lungo / 2), int(lungo / 2) + 1, 10):
                self._tribune_dove.append((p[0] + r[0] * lato * d + fw[0] * u,
                                           p[2] + r[2] * lato * d + fw[2] * u))
        return fatta

    def _gradinate(self, pt, L, prof, basso, alto, colore, g, r, f) -> None:
        """I gradoni di cemento con la gente seduta, e i pannelli davanti."""
        gradoni = max(5, min(20, round(prof / 1.12)))
        rng = self.rng
        cemento = (0.55, 0.56, 0.58)
        dietro, su = (-r[0], 0.0, -r[1]), (0.0, 1.0, 0.0)
        settori = max(1, int(2 * L // 16))
        corsie = [-L + 2 * L * k / settori for k in range(1, settori)]
        for k in range(gradoni):
            v0, v1 = prof * k / gradoni, prof * (k + 1) / gradoni
            h0 = basso + (alto - basso) * k / gradoni
            h1 = basso + (alto - basso) * (k + 1) / gradoni
            self.quad(pt(-L, v0, h0), pt(L, v0, h0), pt(L, v0, h1), pt(-L, v0, h1), cemento,
                      g * 0.7, dietro)
            self.quad(pt(-L, v0, h1), pt(L, v0, h1), pt(L, v1, h1), pt(-L, v1, h1), cemento,
                      g * 0.7, su)
            for u, nor in ((-L, (-f[0], 0, -f[1])), (L, (f[0], 0, f[1]))):
                self.quad(pt(u, v0, h0 - 1.2), pt(u, v1, h1 - 1.2), pt(u, v1, h1), pt(u, v0, h1),
                          cemento, 0.0, nor)
            u = -L + 0.4
            while u < L - 0.3:
                if all(abs(u - c) > 0.75 for c in corsie):
                    # nove posti su dieci sono occupati; -1 e' il sedile vuoto
                    chi = rng.random() if rng.random() < 0.90 else -1.0
                    self.gente.append((*pt(u, v0 + 0.62, h1), dietro[0], dietro[2], chi,
                                       rng.random(), g, *colore))
                u += 0.56
        quanti = max(1, int(2 * L // 10))
        for k in range(quanti):
            a, b = -L + 2 * L * k / quanti, -L + 2 * L * (k + 1) / quanti
            marca = ((k // 2) * 3 + int(abs(colore[0] * 50))) % CARTELLI
            self._pannello(pt(a, -0.06, 0.0), pt(b, -0.06, 0.0), basso - 1.0, basso + 0.6, marca,
                           g, dietro)

    def _cartelloni(self) -> None:
        """I pannelli dietro alla barriera, a file di sette con lo stesso marchio."""
        g = 1.0 if self.notte else 0.0
        dist = BORDO + self.fuga + 1.4
        passo = max(1, int(round(15.0 / max(0.5, self.track.ds))))
        for i in range(0, self.n, passo):
            for lato in (1.0, -1.0):
                fila = i // passo
                if (fila + (5 if lato > 0 else 0)) % 14 >= 7:
                    continue
                if not self._libero_lungo(i, lato, dist, 7.0, 1.0):
                    continue
                p, r, fw = self.P[i], self.R[i], self.F[i]
                c = (p[0] + r[0] * lato * dist, p[1], p[2] + r[2] * lato * dist)
                a = tuple(c[k] - fw[k] * 7.0 for k in range(3))
                b = tuple(c[k] + fw[k] * 7.0 for k in range(3))
                marca = (fila // 7 * 3 + (lato > 0)) % CARTELLI
                self._pannello(a, b, 1.25, 2.75, marca, g, (-r[0] * lato, 0.0, -r[2] * lato))

    # --------------------------------------------------------------- alberi
    def _chioma(self, x, z, r, col, alto=None, fitto=False) -> None:
        """Un albero: qui si segna solo dove sta, quanto e' grande e che
        specie e'. Lo disegnano le istanze (vedi `vista_viva`)."""
        if len(self.piante) >= self.piante_max:
            return
        rng = self.rng
        if any((x - a) ** 2 + (z - b) ** 2 < 420.0 for a, b in self._tribune_dove):
            return
        y = self.terra(x, z) - 0.2
        giro, tinta = rng.random() * 2 * math.pi, rng.random()
        if self.bioma == "deserto" or (self.track.id in PALME and rng.random() < 0.45):
            self.piante.append((x, y, z, 13.0 * rng.uniform(0.8, 1.2), 13.0, giro, tinta, 4))
            return
        caso = rng.random()
        if self.bioma == "bosco" and self.track.id not in ("monza", "mugello"):
            specie = 3 if caso < 0.62 else (0 if caso < 0.82 else 1)
        else:
            specie = 0 if caso < 0.45 else (1 if caso < 0.75 else 2)
        h = r * (3.1 if specie == 3 else 2.35) * rng.uniform(0.9, 1.15)
        self.piante.append((x, y, z, h, h, giro, tinta, specie))

    def _osm_costruito(self) -> None:
        # i luoghi simbolo prima, cosi' i palazzi generici lasciano il posto
        luoghi.costruisci(self)
        super()._osm_costruito()

    def _alberi(self) -> None:
        if not self.osm:
            luoghi.costruisci(self)
        super()._alberi()
        # i boschi si infittiscono: un'istanza costa quasi niente
        rng = self.rng
        B, passo = self.t_B, self.t_passo
        x0, z0 = self.cx - self.t_ext, self.cz - self.t_ext
        celle = sorted(self.bosco_celle, key=lambda c: self.t_D[c[0]][c[1]])
        for gx, gz in celle:
            vicina = self.t_D[gx][gz] < passo * 2 + 60.0
            for _ in range(int((passo / 7.5) ** 2)):
                if len(self.piante) >= self.piante_max:
                    return
                fx, fz = rng.random(), rng.random()
                a = B[gx][gz] + (B[gx + 1][gz] - B[gx][gz]) * fx
                b = B[gx][gz + 1] + (B[gx + 1][gz + 1] - B[gx][gz + 1]) * fx
                if rng.random() > a + (b - a) * fz:
                    continue
                x, z = x0 + (gx + fx) * passo, z0 + (gz + fz) * passo
                if vicina and self.vicino(x, z, 45.0)[0] < BORDO + self.fuga + 9.0:
                    continue
                self._chioma(x, z, rng.uniform(5.0, 8.5), None)

    # -------------------------------------------------------------- palazzi
    def _parete(self, a, b, y: float, alto: float, col, acceso: float, nor) -> None:
        """Una facciata: lo shader ci dipinge piani e finestre, in metri."""
        lungo = math.hypot(b[0] - a[0], b[1] - a[1])
        p = ((a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + alto, b[1]), (a[0], y + alto, a[1]))
        self.tri(p[0], p[1], p[2], col, acceso, nor, FACCIATA, (0.0, lungo, lungo),
                 (0.0, 0.0, alto))
        self.tri(p[0], p[2], p[3], col, acceso, nor, FACCIATA, (0.0, lungo, 0.0),
                 (0.0, alto, alto))

    def _edificio(self, poli, y, alto, col, acceso) -> None:
        tetto = _mix(col, (0.3, 0.3, 0.3), 0.25)
        for a, b, c in self._triangola(poli):
            self.tri((poli[a][0], y + alto, poli[a][1]), (poli[b][0], y + alto, poli[b][1]),
                     (poli[c][0], y + alto, poli[c][1]), tetto, 0.0, (0, 1, 0), G.M_TETTO)
        # da che parte e' fuori lo dice il verso in cui gira il contorno: con
        # il centro, una pianta a L sbaglierebbe
        area = sum(poli[k - 1][0] * poli[k][1] - poli[k][0] * poli[k - 1][1]
                   for k in range(len(poli)))
        verso = 1.0 if area > 0 else -1.0
        for k in range(len(poli)):
            a, b = poli[k - 1], poli[k]
            ex, ez = b[0] - a[0], b[1] - a[1]
            d = math.hypot(ex, ez)
            if d > 0.05:
                self._parete(a, b, y, alto, col, acceso, (ez / d * verso, 0.0, -ex / d * verso))

    def _citta(self) -> None:
        """Gli isolati inventati: gli stessi, ma i palazzi hanno le finestre."""
        semplice = self.scatola

        def scatola(x, y, z, lungo, largo, alto, ang, col, glow_lati=0.0, tetto=None, *resto,
                    **altro):
            if alto < 5:
                semplice(x, y, z, lungo, largo, alto, ang, col, glow_lati, tetto, *resto, **altro)
                return
            u, w = lungo / 2, largo / 2
            self._edificio([(x - u, z - w), (x + u, z - w), (x + u, z + w), (x - u, z + w)], y,
                           alto, col, glow_lati)
        self.scatola = scatola
        try:
            super()._citta()
        finally:
            del self.scatola

    def _garage(self, x, y, z, lungo, ang, corsia: float, squadra) -> None:
        """Un pezzo di box: i garage aperti e illuminati, il piano delle
        vetrate, il tetto che sporge sulla corsia."""
        ca, sa = math.cos(ang), math.sin(ang)
        g = 1.0 if self.notte else 0.0

        def P(u, w, h):
            return (x + ca * u - sa * w, y + h, z + sa * u + ca * w)
        muro = (0.86, 0.87, 0.89)
        nor = (-sa * corsia, 0.0, ca * corsia)
        L = lungo / 2
        self.scatola(x, y + 4.4, z, lungo, 16, 1.0, ang, muro, g * 0.4)
        self.scatola(x + sa * corsia * 6, y, z - ca * corsia * 6, lungo, 3, 4.6, ang, muro)
        self.scatola(x, y + 5.4, z, lungo, 14, 4.0, ang, muro)
        a, b = P(-L, corsia * 7.05, 0), P(L, corsia * 7.05, 0)
        self._parete((a[0], a[2]), (b[0], b[2]), y + 5.5, 3.8, (0.12, 0.16, 0.20), g, nor)
        self.scatola(x - sa * corsia * 1.5, y + 9.4, z + ca * corsia * 1.5, lungo + 0.05, 20, 0.45,
                     ang, (0.93, 0.94, 0.95))
        n = max(1, int(lungo // 6))
        for k in range(n + 1):
            q = P(-L + lungo * k / n, corsia * 4, 0)
            self.scatola(q[0], y, q[2], 0.5, 8, 4.4, ang, muro, g * 0.4)
        self.quad(P(-L, corsia * -3, 0.13), P(L, corsia * -3, 0.13), P(L, corsia * 8, 0.13),
                  P(-L, corsia * 8, 0.13), (0.62, 0.64, 0.66), 1.4 * g + 0.35, (0, 1, 0))
        self.quad(P(-L, corsia * -3.4, 0.1), P(L, corsia * -3.4, 0.1), P(L, corsia * -3.4, 4.4),
                  P(-L, corsia * -3.4, 4.4), _mix(squadra, (0.8, 0.8, 0.8), 0.3), 1.4 * g + 0.3, nor)
        self.quad(P(-L, corsia * 8.05, 4.35), P(L, corsia * 8.05, 4.35), P(L, corsia * 8.05, 5.45),
                  P(-L, corsia * 8.05, 5.45), squadra, g, nor)

    # ----------------------------------------------------------------- fari
    def _fari(self) -> None:
        """Le torri faro, una ogni nove punti, con cinque lampade l'una."""
        if not self.notte:
            return
        dist = BORDO + self.fuga + 3
        for k, i in enumerate(range(0, self.n, 9)):
            lato = 1 if k % 2 else -1
            p, r, fw = self.P[i], self.R[i], self.F[i]
            x, z = p[0] + r[0] * lato * dist, p[2] + r[2] * lato * dist
            if self.vicino(x, z, 40.0)[0] < dist - 1.5:
                continue            # in mezzo a un altro pezzo di pista
            y = self.terra(x, z)
            ang = math.atan2(fw[2], fw[0])
            self.scatola(x, y, z, 0.45, 0.45, 17.0, ang, (0.35, 0.36, 0.40))
            self.scatola(x - r[0] * lato, y + 17, z - r[2] * lato, 6, 0.5, 0.4, ang,
                         (0.30, 0.31, 0.34))
            for u in (-2.2, -1.1, 0.0, 1.1, 2.2):
                self.scatola(x + fw[0] * u - r[0] * lato * 1.3, y + 16.75,
                             z + fw[2] * u - r[2] * lato * 1.3, 0.8, 0.35, 0.55, ang,
                             (1.0, 0.97, 0.90), 1.0, (0.3, 0.3, 0.3), G.M_PIANO, LAMPADA)

    # ------------------------------------------------------ per chi disegna
    def distanze(self, lato: int = 640):
        """La distanza dalla pista su una mappa quadrata, e il suo riquadro
        (x, z, larghezza, altezza): serve all'erba e alle luci della notte."""
        ext = self.t_ext
        x0, z0, largo = self.cx - ext, self.cz - ext, 2 * ext
        c = (np.arange(lato, dtype=np.float32) + 0.5) / lato * largo
        P = self._np_P.astype(np.float32)
        # si calcola solo dove serve: a blocchi, ognuno con i punti che gli stanno vicini
        fuori = np.full((lato, lato), 255.0, np.float32)
        passo = 32
        for j in range(0, lato, passo):
            zz = z0 + c[j:j + passo]
            for i in range(0, lato, passo):
                xx = x0 + c[i:i + passo]
                mx, mz = (xx[0] + xx[-1]) / 2, (zz[0] + zz[-1]) / 2
                raggio = 255.0 + (xx[-1] - xx[0])
                q = P[(np.abs(P[:, 0] - mx) < raggio) & (np.abs(P[:, 2] - mz) < raggio)]
                if not len(q):
                    continue
                # dal segmento, non dal punto: se no le strisce d'erba ballano
                k = q + (np.roll(self._np_P, -1, 0).astype(np.float32)[
                    (np.abs(P[:, 0] - mx) < raggio) & (np.abs(P[:, 2] - mz) < raggio)] - q) * 0.5
                q = np.concatenate([q, k])
                d2 = ((xx[None, :, None] - q[None, None, :, 0]) ** 2
                      + (zz[:, None, None] - q[None, None, :, 2]) ** 2).min(axis=2)
                fuori[j:j + passo, i:i + passo] = np.minimum(np.sqrt(d2), 255.0)
        return fuori, (x0, z0, largo, largo)

    def terra_np(self, x, z):
        """Come `terra`, per tanti punti insieme."""
        H = getattr(self, "_np_H", None)
        if H is None:
            H = self._np_H = np.array(self.t_H, dtype=float)
        gx = (x - (self.cx - self.t_ext)) / self.t_passo
        gz = (z - (self.cz - self.t_ext)) / self.t_passo
        ok = (gx >= 0) & (gz >= 0) & (gx < self.t_G) & (gz < self.t_G)
        i = np.clip(gx.astype(int), 0, self.t_G - 1)
        j = np.clip(gz.astype(int), 0, self.t_G - 1)
        fx, fz = gx - i, gz - j
        a = H[i, j] + (H[i + 1, j] - H[i, j]) * fx
        b = H[i, j + 1] + (H[i + 1, j + 1] - H[i, j + 1]) * fx
        return np.where(ok, a + (b - a) * fz, G.TERRA_MIN)

    def ciuffi(self, x, z, caso):
        """Dove cresce l'erba, fra i punti dati: (x, y, z, alta) dei buoni."""
        P, R = self._np_P, self._np_R
        mx, mz = float(x.mean()), float(z.mean())
        raggio = max(float(np.ptp(x)), float(np.ptp(z))) + 60.0
        vicini = np.nonzero((np.abs(P[:, 0] - mx) < raggio) & (np.abs(P[:, 2] - mz) < raggio))[0]
        y = self.terra_np(x, z)
        alta = caso.uniform(1.0, 2.4, len(x))
        buoni = y > G.LIVELLO_ACQUA + 0.5
        if len(vicini):
            d2 = (x[:, None] - P[vicini, 0]) ** 2 + (z[:, None] - P[vicini, 2]) ** 2
            i = vicini[np.argmin(d2, axis=1)]
            off = (x - P[i, 0]) * R[i, 0] + (z - P[i, 2]) * R[i, 2]
            d = np.sqrt(d2.min(axis=1))
            tipo = np.where(off > 0, self.tipo[1][i], self.tipo[-1][i])
            muro = BORDO + self.fuga
            libero = np.select([tipo == PRATO, tipo == STRETTA],
                               [d > MEZZA_PISTA + 0.25, d > BORDO + 1.7], d > muro + 0.3)
            buoni &= libero & (np.abs(d - muro) > 0.25)
            dentro = d < muro + 3.0
            y = np.where(dentro, P[i, 1] + 0.03, y)
            # fra la pista e la barriera l'erba e' tagliata
            alta = np.where(d < muro - 0.5, caso.uniform(0.5, 0.95, len(x)), alta)
        return np.column_stack([x, y, z, alta])[buoni]
