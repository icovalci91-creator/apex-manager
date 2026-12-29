"""Rivali: cosa si e' capito delle macchine degli altri, e che idee ne vengono."""
from __future__ import annotations

import pygame

from ...core import osservazione as OSS
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button
from . import persone as P

RIGA_H = 44


class RivaliPage(Page):
    def __init__(self, shell):
        super().__init__(shell)
        self.scelto = ""

    def _altro(self):
        gs = self.gs
        if self.scelto not in gs.teams or self.scelto == self.team.id:
            self.scelto = OSS.guardato(gs, self.team).id
        return gs.teams[self.scelto]

    def _ordine(self) -> list:
        return sorted((t for t in self.gs.teams.values() if t is not self.team),
                      key=lambda t: self.gs.position_of(t.id))

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        altro = self._altro()
        self.sx = pygame.Rect(r.x, r.y, int(r.w * 0.36), 70 + RIGA_H * (len(self.gs.teams) - 1))
        self.righe = []
        for i, t in enumerate(self._ordine()):
            q = pygame.Rect(self.sx.x + 10, self.sx.y + 58 + i * RIGA_H, self.sx.w - 20,
                            RIGA_H - 6)
            b = Button(q, "", lambda t=t: self._scegli(t), "invisible")
            b.libero = True
            self.widgets.append(b)
            self.righe.append((t, q))
        x = self.sx.right + 12
        self.dx = pygame.Rect(x, r.y, r.right - x, self.sx.h)
        primo = OSS.guardato(self.gs, self.team) is altro
        b = Button((self.dx.right - 226, self.dx.y + 14, 210, 34),
                   "Lo seguiamo per primo" if primo else "Seguitelo per primo",
                   self._segui, "tab" if primo else "primary")
        b.active, b.azione = primo, True
        self.widgets.append(b)
        self.idee = OSS.spunti(self.gs, self.team, altro)[:3]
        self.lettura = (OSS.lettura(self.gs, self.team, altro)
                        if OSS.conoscenza(self.team, altro) >= OSS.SOGLIA else [])
        self.y_idee = self.dx.y + 320
        self.dx.h = max(self.sx.h, 356 + 58 * max(1, len(self.idee)))
        for i, v in enumerate(self.idee):
            b = Button((self.dx.right - 156, self.y_idee + 30 + i * 58 + 11, 128, 32),
                       "Al banco", lambda v=v: self._prova(v), "normal")
            self.widgets.append(b)
        self.content_h = max(self.sx.bottom, self.dx.bottom) - r.y + 8

    def _scegli(self, t) -> None:
        self.scelto = t.id
        self.build()

    def _segui(self) -> None:
        self.team.osserva_chi = "" if self.team.osserva_chi == self.scelto else self.scelto
        self.build()

    def _prova(self, v) -> None:
        self.shell.go("officina")
        self.shell.pages["officina"].da_spunto(v["tid"], v["part"], v["disegno"])

    def draw(self, surf) -> None:
        team, altro = self.team, self._altro()
        T.panel(surf, self.sx, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "QUANTO NE SAPPIAMO", (self.sx.x + 16, self.sx.y + 12), 12, T.DIM_2,
               bold=True)
        T.text(surf, "Foto, settori e velocita' raccolti nei weekend",
               (self.sx.x + 16, self.sx.y + 32), 12, T.DIM_2, maxw=self.sx.w - 32)
        mouse = pygame.mouse.get_pos()
        primo = OSS.guardato(self.gs, team)
        for t, q in self.righe:
            k = OSS.conoscenza(team, t)
            if t is altro or q.collidepoint(mouse):
                T.panel(surf, q, T.PANEL_3 if t is altro else T.PANEL_2, radius=8,
                        rilievo=False)
            pygame.draw.rect(surf, T.hex_rgb(t.colour), (q.x + 6, q.y + 8, 4, q.h - 16),
                             border_radius=2)
            nome = t.short + ("  \u00b7  il piu' seguito" if t is primo else "")
            T.text(surf, nome, (q.x + 18, q.y + 3), 13, T.TEXT, bold=t is altro,
                   maxw=q.w - 80)
            T.text(surf, f"{k * 100:.0f}%", (q.right - 10, q.y + 3), 13,
                   T.OK if k >= OSS.SOGLIA else T.DIM, bold=True, align="right")
            T.bar(surf, (q.x + 18, q.y + 24, q.w - 28, 6), k * 100, 100,
                  T.ACCENT if k >= OSS.SOGLIA else T.DIM_2)
        self._scheda(surf, altro)
        super().draw(surf)

    def _scheda(self, surf, altro) -> None:
        r, team = self.dx, self.team
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        x, w = r.x + 16, r.w - 32
        T.text(surf, altro.name, (x, r.y + 16), 20, T.TEXT, bold=True, maxw=w - 230)
        T.text(surf, f"{self.gs.position_of(altro.id)}a nel mondiale costruttori",
               (x, r.y + 44), 13, T.DIM)
        k = OSS.conoscenza(team, altro)
        if not self.lettura:
            T.paragraph(surf, f"Su questa macchina abbiamo raccolto il {k * 100:.0f}% di quello "
                              f"che serve per capirla. Sotto il {OSS.SOGLIA * 100:.0f}% sono "
                              f"solo belle foto: ci vuole ancora qualche weekend, o piu' "
                              f"attenzione da parte dei nostri.",
                        (x, r.y + 82), 13, T.DIM, w)
            return
        T.text(surf, "DOVE CI E' DAVANTI, E DOVE NO", (x, r.y + 80), 12, T.DIM_2, bold=True)
        pista = self.gs.next_track or self.gs.tracks[-1]
        T.text(surf, f"secondi al giro a {pista.name}", (r.right - 16, r.y + 80), 12, T.DIM_2,
               align="right", maxw=w * 0.5)
        y = r.y + 104
        massimo = max(0.05, max(abs(v) + m for _n, v, m in self.lettura))
        centro = x + 130 + (w - 230) // 2
        mezza = (w - 230) // 2
        pygame.draw.line(surf, T.LINE, (centro, y), (centro, y + 6 * 32 - 6))
        for nome, v, largo in self.lettura:
            T.text(surf, nome.capitalize(), (x, y + 4), 13, T.DIM)
            lungo = max(2, int(abs(v) / massimo * mezza))
            col = T.BAD if v > 0 else T.OK
            pygame.draw.rect(surf, col, (centro if v > 0 else centro - lungo, y + 5, lungo, 14),
                             border_radius=3)
            m = int(largo / massimo * mezza)
            cx = centro + int(v / massimo * mezza)
            pygame.draw.line(surf, T.TEXT, (cx - m, y + 12), (cx + m, y + 12), 1)
            T.text(surf, ("davanti " if v > 0 else "dietro ") + f"{abs(v):.2f}",
                   (r.right - 16, y + 4), 13, col, bold=True, align="right")
            y += 32
        T.text(surf, "La riga sottile e' di quanto ci si puo' sbagliare.", (x, y - 2), 11,
               T.DIM_2)
        y = self.y_idee
        T.text(surf, "IDEE CHE SI POSSONO PROVARE", (x, y), 12, T.DIM_2, bold=True)
        if not self.idee:
            T.paragraph(surf, "Per ora niente: o i loro pezzi non sono migliori dei nostri, o "
                              "quell'idea l'abbiamo gia' usata.", (x, y + 24), 13, T.DIM, w)
        for i, v in enumerate(self.idee):
            q = pygame.Rect(x, y + 24 + i * 58, w, 52)
            T.panel(surf, q, T.PANEL_2, radius=8, rilievo=False)
            T.text(surf, OSS.nome_pezzo(v["part"]), (q.x + 14, q.y + 7), 14, T.TEXT, bold=True,
                   maxw=q.w - 170)
            c = v["calza"]
            P.etichette(surf, q.x + 14, q.y + 27, [
                (f"{v['gap']:.0f} punti piu' del nostro", T.ACCENT),
                (f"calza al {c * 100:.0f}%", T.OK if c > 0.6 else T.WARN if c > 0.35 else T.BAD),
            ], q.w - 170)
