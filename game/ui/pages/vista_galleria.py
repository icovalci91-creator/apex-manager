"""La vista Galleria dell'Officina: l'aria attorno alla macchina mentre la si disegna.

A destra si muovono le scelte di un pezzo, a sinistra cambiano i filetti e le
pressioni, sotto i chili che fa ogni pezzo. I disegni sono gli stessi del banco:
quello che piace qui si porta di la' e si mette in cantiere.
"""
from __future__ import annotations

import pygame

from ... import config as C
from ...core import galleria as G
from ...model import concetti as DIS
from .. import flussi3d, officina3d
from .. import theme as T
from ..widgets import Slider

ASPETTA = 180               # millisecondi fermi prima di rifare i conti
PEZZI = ("front_wing", "floor", "rear_wing", "sidepods", "chassis", "cooling", "active_aero",
         "suspension", "brakes", "gearbox")
NOMI = {"front_wing": "Ala ant.", "floor": "Fondo", "rear_wing": "Ala post.",
        "sidepods": "Fiancate", "chassis": "Telaio", "cooling": "Raffreddam.",
        "active_aero": "Aero attiva", "suspension": "Sospensioni", "brakes": "Freni",
        "gearbox": "Cambio"}


class VistaGalleria:
    """Mixin di OfficinaPage: usa `bozze`, `_bozza`, `_bottone` e il riquadro 3D."""

    def prepara_galleria(self) -> None:
        self.solo = False                # un pezzo solo, o tutta la macchina
        self.modo_aria = "pressione"
        self._aria = None                # (firma, lettura)
        self._mosso = 0

    def _cambi(self) -> dict:
        """I disegni sul banco che non sono quelli montati."""
        fuori = {}
        for k, b in self.bozze.items():
            if k not in self.team.car.parts:
                continue
            d = DIS.pulito(k, b)
            if d != (self.team.car.parts[k].disegno or {"concetto": "equilibrato"}):
                fuori[k] = {"disegno": d}
        return fuori

    # ------------------------------------------------------------ costruzione
    def _build_galleria(self, r, y) -> None:
        alto = max(330, min(520, self.view.h - 190))
        self.riq3d = q = pygame.Rect(r.x, y, int(r.w * (0.64 if r.w > 1000 else 0.58)), alto)
        yy = q.bottom - 42
        for i, (lab, v) in enumerate((("Tutta intera", False), ("Solo il pezzo", True))):
            self._bottone((q.x + 12 + i * 142, yy, 136, 30), lab, lambda v=v: self._solo(v),
                          "tab", self.solo == v)
        for i, (lab, v) in enumerate((("Pressione", "pressione"), ("Cosa cambia", "cambia"))):
            self._bottone((q.right - 236 + i * 112, yy, 106 if i == 0 else 112, 30), lab,
                          lambda v=v: self._modo(v), "tab", self.modo_aria == v)
        dx = pygame.Rect(q.right + 12, y, r.right - q.right - 12, 100)
        x, w = dx.x + 14, dx.w - 28
        bw = (w - 6) / 2
        yy = dx.y + 36
        for i, k in enumerate(PEZZI):
            self._bottone((x + (i % 2) * (bw + 6), yy + (i // 2) * 30, bw, 26), NOMI[k],
                          lambda k=k: self._scegli(k), "tab", k == self.part)
        yy += 5 * 30 + 28
        self.y_forma = yy - 20
        bozza = self._bozza()
        self.righe_scelte = []
        for k, meta in DIS.SCELTE[self.part].items():
            s = Slider((x, yy, w, 26), meta["label"], float(bozza.get(k, 0.0)) * 100.0, -100, 100,
                       on_change=lambda v, k=k: self._muovi(k, v), fmt="{:+.0f}", step=10)
            s.libero = True
            self.widgets.append(s)
            self.righe_scelte.append((yy + 26, meta, s))
            yy += 50
        self.y_totali = yy + 8
        self._bottone((x, yy + 176, bw, 34), "Com'era", self._com_era, "ghost").libero = True
        self._bottone((x + bw + 6, yy + 176, bw, 34), "Portalo al banco",
                      lambda: self._cambia_vista(1), "primary").libero = True
        fondo = max(yy + 224, q.bottom + 12 + 172)
        dx.h = fondo - dx.y
        self.riq_dx = dx
        self.riq_sx = pygame.Rect(q.x, q.bottom + 12, q.w, fondo - q.bottom - 12)
        self.content_h = fondo - r.y + 8

    def _solo(self, v) -> None:
        self.solo = v
        self.build()

    def _modo(self, v) -> None:
        self.modo_aria = v
        self.build()

    def _com_era(self) -> None:
        self.bozze.pop(self.part, None)
        self.build()

    # ----------------------------------------------------------------- disegno
    def _lettura(self) -> tuple:
        """I conti, rifatti quando il cursore si ferma. Torna (lettura, firma)."""
        cambi = self._cambi()
        firma = repr(sorted((k, sorted(c["disegno"].items())) for k, c in cambi.items()))
        firma += f"|{self.gs.round}|{self.gs.season}|{self.team.id}"
        firma += repr([round(p.effective, 1) for p in self.team.car.parts.values()])
        ora = pygame.time.get_ticks()
        if self._aria is None or self._aria[0] != firma:
            if self._aria is None:
                self._mosso = -ASPETTA
            elif getattr(self, "_attesa", "") != firma:
                self._attesa, self._mosso = firma, ora
            if self._aria is None or ora - self._mosso >= ASPETTA:
                self._aria = (firma, G.leggi(self.gs, self.team, cambi), cambi)
        return self._aria[1], self._aria[0], self._aria[0] != firma, self._aria[2]

    def _draw_galleria(self, surf) -> None:
        gs, team, q = self.gs, self.team, self.riq3d
        e, firma, sospeso, cambi = self._lettura()
        prima = self._disegni()
        dopo = dict(prima, **{k: c["disegno"] for k, c in cambi.items()})
        part = self.part if self.solo else ""
        chiave = ("aria", firma, part, self.modo_aria)

        def scena():
            pezzi, sguardo = flussi3d.scena(
                team.id, prima, dopo, {k: v["carico"] for k, v in e["prima"].items()},
                {k: v["carico"] for k, v in e["dopo"].items()}, part, e["precisione"],
                self.modo_aria, T.ACCENT)
            self.giostra.sguardo = sguardo
            return pezzi

        self._disegna_3d(surf, chiave, scena, dict(officina3d.SGUARDO_MONTATA))
        self.in_lavorazione = self.in_lavorazione or sospeso
        T.text(surf, "Un modello semplice dell'aria, con le "
                     "differenze accentuate", (q.x + 16, q.y + 10), 12, T.DIM_2, maxw=q.w - 32)
        self._legenda(surf, q)
        self._pannello_aria(surf, e)
        self._pannello_pezzi(surf, e)

    def _legenda(self, surf, q) -> None:
        cambia = self.modo_aria == "cambia"
        scala = flussi3d._CAMBIO if cambia else flussi3d._SCALA
        x, y, w = q.x + 16, q.y + 34, 130
        a, b = scala[0][0], scala[-1][0]
        if flussi3d.np is not None:
            col = flussi3d.colora(flussi3d.np.linspace(a, b, w), scala)
            for i, c in enumerate(col):
                pygame.draw.line(surf, tuple(int(255 * min(1.0, v) ** .4545) for v in c),
                                 (x + i, y), (x + i, y + 7))
        T.text(surf, "scende" if cambia else "aspira", (x, y + 10), 11, T.DIM)
        T.text(surf, "sale" if cambia else "spinge", (x + w, y + 10), 11, T.DIM, align="right")

    def _pannello_aria(self, surf, e) -> None:
        dx = self.riq_dx
        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        x, w = dx.x + 14, dx.w - 28
        T.text(surf, "IL PEZZO", (x, dx.y + 13), 12, T.DIM_2, bold=True)
        T.text(surf, "LA FORMA", (x, self.y_forma), 12, T.DIM_2, bold=True)
        for yy, meta, s in self.righe_scelte:
            mezzo = (s.plus_rect.right - s.minus_rect.x) / 2 - 4
            T.text(surf, meta["meno"], (s.minus_rect.x, yy), 11, T.DIM_2, maxw=mezzo)
            T.text(surf, meta["piu"], (s.plus_rect.right, yy), 11, T.DIM_2, align="right",
                   maxw=mezzo)
        y = self.y_totali
        for nome, cosa, su in (("Carico a 250 all'ora", "carico", True),
                               ("Resistenza", "resistenza", False)):
            a, b = G.totale(e["prima"], cosa), G.totale(e["dopo"], cosa)
            d = b - a
            T.text(surf, nome, (x, y), 13, T.DIM)
            T.text(surf, f"{b:.0f} kg", (x + w, y), 14, T.TEXT, bold=True, align="right")
            if abs(d) >= 0.05:
                T.text(surf, f"{d:+.1f}", (x + w - 74, y + 1), 13,
                       T.OK if (d > 0) == su else T.BAD, bold=True, align="right")
            y += 24
        s = e["secondi"]
        T.text(surf, "Sulla prossima pista", (x, y + 4), 13, T.DIM)
        T.text(surf, f"{s:+.3f} s" if s else "uguale", (x + w, y + 2), 17,
               T.OK if s < -0.0005 else T.BAD if s > 0.0005 else T.TEXT, bold=True,
               align="right")
        y += 30
        if s:
            T.text(surf, f"piu' o meno {e['margine']:.3f}", (x + w, y), 12, T.DIM, align="right")
        y += 20
        p = e["precisione"]
        T.paragraph(surf, f"I nostri strumenti vedono l'aria al {p * 100:.0f}%. "
                    + ("Con bilancia, laser e vortici si vede meglio." if p < 0.8 else
                       "Meglio di cosi' e' difficile."), (x, y), 12, T.DIM_2, w)

    def _pannello_pezzi(self, surf, e) -> None:
        q = self.riq_sx
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        mw = (q.w - 48) / 2
        for i, (titolo, cosa, bene) in enumerate((
                ("CHI FA IL CARICO", "carico", 1), ("CHI LO PAGA IN RETTILINEO",
                                                    "resistenza", -1))):
            x = q.x + 16 + i * (mw + 16)
            T.text(surf, titolo, (x, q.y + 12), 12, T.DIM_2, bold=True, maxw=mw)
            voci = [(k, e["prima"][k][cosa], e["dopo"][k][cosa]) for k in e["prima"]]
            voci = [v for v in voci if abs(v[1]) > 0.5 or abs(v[2] - v[1]) > 0.05]
            voci.sort(key=lambda v: (v[0] == "", -v[2]))
            cima = max([abs(v[2]) for v in voci] + [1.0])
            y = q.y + 34
            for k, a, b in voci:
                if y + 18 > q.bottom - 6:
                    break
                d = b - a
                nome = NOMI.get(k, "Tutti insieme")
                T.text(surf, nome, (x, y), 12, T.WHITE if k == self.part else T.DIM, maxw=92)
                bx, bw = x + 98, mw - 98 - 104
                T.bar(surf, (bx, y + 5, max(20, bw), 7), max(0.0, b), cima, T.ACCENT)
                T.text(surf, f"{b:.0f}", (x + mw - 52, y), 12, T.TEXT, bold=True, align="right")
                if abs(d) >= 0.05:
                    T.text(surf, f"{d:+.1f}", (x + mw, y), 12,
                           T.OK if d * bene > 0 else T.BAD, bold=True, align="right")
                y += 21
