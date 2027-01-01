"""Il riquadro con la macchina in 3D, per le pagine che ne hanno bisogno.

La giostra e' una sola per tutto il gioco (`officina3d.giostra`): qui sta il
giro del mouse, la foto giusta da mettere nel riquadro e cosa fare quando si
esce dalla pagina. Chi lo usa eredita da qui prima che da `Page`.
"""
from __future__ import annotations

import pygame

from .. import hd, livree, officina3d
from .. import theme as T
from ..widgets import Button

AUTO_3D = 46.0              # da dove si guarda all'inizio: di tre quarti davanti


class Riquadro3D:

    def prepara_3d(self) -> None:
        self.angolo = AUTO_3D
        self.gira_da = None             # (x del mouse, angolo) mentre si trascina
        self.giostra = officina3d.giostra()
        self.riq3d = pygame.Rect(0, 0, 0, 0)
        self._tela = (None, None)
        self._foglio_wec = (None, None)
        self._stirata = (None, None)
        self.in_lavorazione = False

    def _livrea(self, fe: bool = False):
        chiave = (fe, id(self.gs), self.team.id, self.gs.season,
                  tuple(getattr(d, "sponsor", "") for d in self.team.deals),
                  (self.team.fe_title or {}).get("sponsor", ""),
                  tuple((self.team.livrea or {}).items()))
        if self._tela[0] != chiave:
            self._tela = (chiave, livree.disegna(self.gs, self.team, fe))
        return self._tela[1]

    def _adesivi(self):
        """I marchi della hypercar, nella loro tela: la rifa' se cambia chi paga."""
        t = self.team
        nome = ("wec", id(self.gs), t.id, tuple(getattr(d, "sponsor", "") for d in t.deals),
                (t.wec_title or {}).get("sponsor", ""))
        if self._foglio_wec[0] != nome:
            self._foglio_wec = (nome, livree.adesivi_wec(self.gs, t))
        return self._foglio_wec

    def lascia(self) -> None:
        """Si cambia pagina: le foto pesano decine di MB, e si rifanno in fretta."""
        self.giostra.libera()
        self._stirata = (None, None)
        self.gira_da = None
        self.in_lavorazione = False

    def _tocca(self, pos) -> None:
        """Un clic fermo sul riquadro: chi vuole ci fa qualcosa."""

    def handle(self, ev) -> None:
        q = self.riq3d
        if q.w and hasattr(ev, "pos"):
            if ev.type == pygame.MOUSEMOTION and self.gira_da is not None:
                x, a = self.gira_da
                self.angolo = (a + (ev.pos[0] - x) * 0.45) % 360.0
                return
            if ev.type == pygame.MOUSEBUTTONUP and self.gira_da is not None:
                fermo = abs(ev.pos[0] - self.gira_da[0]) < 4
                self.gira_da = None
                if fermo:
                    self._tocca(ev.pos)
                return
            if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and q.collidepoint(ev.pos)
                    and self.view.collidepoint(ev.pos)
                    and not any(isinstance(w, Button) and w.rect.collidepoint(ev.pos)
                                for w in self.widgets)):
                self.gira_da = (ev.pos[0], self.angolo)
                return
        super().handle(ev)

    def _disegna_3d(self, surf, chiave, scena, sguardo, fe: bool = False,
                    tela=None) -> bool:
        """Mette la foto giusta nel riquadro, e ne scatta qualcuna che manca.
        `tela` e' per le macchine che non portano la livrea di `livree`: (nome, immagine)."""
        q = self.riq3d
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        if not officina3d.disponibile() or self.giostra.guasta:
            T.paragraph(surf, "Su questo computer l'officina in 3D non parte: i pezzi si "
                              "scelgono dai pulsanti, e il resto funziona uguale.",
                        (q.x + 20, q.centery - 16), 13, T.DIM, q.w - 40)
            self.in_lavorazione = False
            return False
        scala = float(getattr(surf, "S", 1.0))
        dentro = q.inflate(-4, -4)
        misura = (int(dentro.w * scala), int(dentro.h * scala))
        nome, tela = tela or (None, self._livrea(fe))
        self.giostra.prepara((nome or self._tela[0], chiave), scena, tela, misura, sguardo, T.PANEL,
                             T.squadra())
        self.giostra.lavora(self.angolo)
        self.in_lavorazione = self.giostra.manca() > 0 or self.gira_da is not None
        foto, angolo = self.giostra.foto(self.angolo)
        if foto is None:
            return False
        # la foto si stira una volta per angolo, non a ogni ridisegno
        segno = (self.giostra.chiave, angolo, misura)
        if self._stirata[0] != segno:
            im = foto if foto.get_size() == misura else pygame.transform.smoothscale(
                foto, misura)
            self._stirata = (segno, hd.avvolgi(im, scala) if scala != 1.0 else im)
        surf.blit(self._stirata[1], dentro.topleft)
        self._angolo_foto = angolo
        return True
