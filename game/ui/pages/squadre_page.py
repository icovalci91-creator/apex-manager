"""Le tre squadre della casa: chi le guida, cosa sanno, e cosa si passano.

Una colonna per campionato, coi suoi responsabili e il suo mestiere, e sotto i
ponti fra l'una e l'altra. I conti li fa `core/esperienza.py`.
"""
from __future__ import annotations

import pygame

from ...core import esperienza as E
from ...core import formulae as FE
from ...core import titoli
from ...core import wec as WEC
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Toggle

PONTI = (("fe", "f1", "L'elettrico corso tutte le domeniche arriva alla power unit"),
         ("wec", "f1", "Quello che si rompe dopo dieci ore, in un gran premio non si scopre"),
         ("fe", "wec", "Il recupero e l'energia servono anche in ventiquattro ore"))
ALTA, ALTO_PONTE = 424, 196


class SquadrePage(Page):

    def __init__(self, shell):
        super().__init__(shell)
        self.cerca = None               # (serie, ruolo) di chi si sta sostituendo

    def refresh(self) -> None:
        self.build()

    def build(self) -> None:
        r, gs, team = self.rect, self.gs, self.team
        s = E.stato(gs, team)
        self.widgets = []
        if self.cerca and not E.aperta(team, self.cerca[0]):
            self.cerca = None
        w = (r.w - 24) // 3
        self.colonne = [(k, pygame.Rect(r.x + i * (w + 12), r.y, w, ALTA))
                        for i, k in enumerate(E.SERIE)]
        for serie, q in self.colonne:
            if not E.aperta(team, serie):
                self.widgets.append(Button((q.x + 16, q.y + 150, q.w - 32, 36), "Apri il programma",
                                           lambda p="formulae" if serie == "fe" else "wec":
                                           self.shell.go(p)))
                continue
            if serie == "f1":
                continue
            for i, (ruolo, _n, _p, _v) in enumerate(E.gente(gs, team, serie)):
                b = Button((q.right - 86, q.y + 48 + i * 48, 72, 28), "Cambia",
                           lambda c=(serie, ruolo): self._apri(c), "ghost")
                b.active = self.cerca == (serie, ruolo)
                self.widgets.append(b)
        y = r.y + ALTA + 12
        self.riq_cerca = None
        if self.cerca:
            q = self.riq_cerca = pygame.Rect(r.x, y, r.w, 128)
            cw = (q.w - 32 - 16) // 3
            for i, (_p, costo) in enumerate(E.candidati(gs, team, *self.cerca)):
                self.widgets.append(Button((q.x + 16 + i * (cw + 8), q.bottom - 44, cw, 32),
                                           f"Prendi ({costo:.1f} M$)",
                                           lambda i=i: self._assumi(i)))
            self.widgets.append(Button((q.right - 96, q.y + 8, 80, 26), "Chiudi",
                                       lambda: self._apri(None), "ghost"))
            y = q.bottom + 12
        self.ponti = []
        for i, (a, b, frase) in enumerate(PONTI):
            q = pygame.Rect(r.x + i * (w + 12), y, w, ALTO_PONTE)
            self.ponti.append((a, b, frase, q))
            bt = Button((q.x + 16, q.bottom - 46, q.w - 32, 32),
                        f"Scambia ingegneri ({E.SCAMBIO_COSTO:.1f} M$)",
                        lambda a=a, b=b: self._scambia(a, b))
            bt.enabled = E.puo_scambiare(gs, team, a, b)[0] and not s["auto"]
            self.widgets.append(bt)
        y += ALTO_PONTE + 12
        self.riq_effetti = pygame.Rect(r.x, y, r.w, 176)
        self.widgets.append(Toggle((r.x + 16, self.riq_effetti.bottom - 38, min(420, r.w - 32), 28),
                                   "Gli scambi li decidono i responsabili", s["auto"], self._auto))
        self.content_h = self.riq_effetti.bottom - r.y + 8

    # ------------------------------------------------------------------ azioni
    def _apri(self, c) -> None:
        self.cerca = None if c == self.cerca else c
        self.build()

    def _detto(self, ok, msg) -> None:
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _assumi(self, i) -> None:
        ok, msg = E.assumi(self.gs, self.team, *self.cerca, i)
        if ok:
            self.cerca = None
        self._detto(ok, msg)

    def _scambia(self, a, b) -> None:
        self._detto(*E.scambia(self.gs, self.team, a, b))

    def _auto(self, v) -> None:
        E.stato(self.gs, self.team)["auto"] = bool(v)
        self.build()

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        gs, team = self.gs, self.team
        for serie, q in self.colonne:
            self._colonna(surf, serie, q)
        if self.riq_cerca:
            self._candidati(surf, self.riq_cerca)
        s = E.stato(gs, team)
        for a, b, frase, q in self.ponti:
            T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
            x, w = q.x + 16, q.w - 32
            aperto = E.aperta(team, a) and E.aperta(team, b)
            v = E.ponte(gs, team, a, b)
            T.text(surf, f"{E.NOMI[a]} e {E.NOMI[b]}", (x, q.y + 12), 15, T.WHITE, bold=True,
                   maxw=w - 50)
            T.text(surf, f"{v * 100:.0f}%", (q.right - 16, q.y + 12), 15,
                   T.OK if v > .5 else T.WARN if v > .1 else T.DIM, bold=True, align="right")
            T.bar(surf, (x, q.y + 38, w, 7), v, 1.0, T.ACCENT)
            y = q.y + 54 + T.paragraph(surf, frase + ".", (x, q.y + 54), 12, T.DIM, w) + 4
            via = next((z for z in s["scambi"] if E.ponte_id(z["da"], z["a"]) == E.ponte_id(a, b)),
                       None)
            nota = ("Servono tutti e due i programmi." if not aperto else
                    f"Ingegneri in prestito ancora per {via['gare']} gare." if via else
                    "Cresce da solo a ogni stagione insieme.")
            T.text(surf, nota, (x, min(y, q.bottom - 68)), 12, T.TEXT if via else T.DIM_2, maxw=w)
        self._effetti(surf, self.riq_effetti)
        super().draw(surf)

    def _colonna(self, surf, serie, q) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        x, w = q.x + 16, q.w - 32
        nome = {"f1": team.name, "fe": titoli.nome(gs, team, "fe"),
                "wec": titoli.nome(gs, team, "wec")}[serie]
        T.text(surf, E.NOMI[serie], (x, q.y + 10), 17, T.WHITE, bold=True, maxw=w)
        if not E.aperta(team, serie):
            T.paragraph(surf, "Qui non abbiamo una squadra. Aprendo il programma nasce coi suoi "
                              "tre responsabili, e quello che impara resta in casa.",
                        (x, q.y + 44), 13, T.DIM, w)
            return
        quanti = {"f1": "", "fe": f"{FE.ingegneri(team)} ingegneri",
                  "wec": f"{WEC.ingegneri(team)} ingegneri"}[serie]
        if quanti:
            T.text(surf, quanti, (q.right - 16, q.y + 14), 12, T.DIM, align="right")
        y = q.y + 46
        spazio = 96 if serie != "f1" else 40
        for _r, posto, chi, vale in E.gente(gs, team, serie):
            T.text(surf, chi, (x, y), 14, T.TEXT, bold=True, maxw=w - spazio - 4)
            T.text(surf, posto, (x, y + 18), 11, T.DIM, maxw=w - spazio - 4)
            T.text(surf, f"{vale:.0f}", (q.right - (92 if serie != "f1" else 16), y + 4), 14,
                   T.stat_colour(vale), bold=True, align="right")
            y += 48
        pygame.draw.line(surf, T.LINE, (x, y), (q.right - 16, y))
        T.text(surf, "Cosa sa fare", (x, y + 10), 12, T.DIM_2, bold=True)
        y += 32
        for k, (lab, _d) in E.CAMPI.items():
            v = E.sa(gs, team, serie, k)
            T.text(surf, lab, (x, y), 13, T.TEXT, maxw=w - 40)
            T.text(surf, f"{v:.0f}", (q.right - 16, y), 13, T.TEXT, bold=True, align="right")
            T.bar(surf, (x, y + 20, w, 7), v, 100.0,
                  T.OK if v > 60 else T.WARN if v > 35 else T.DIM)
            y += 44

    def _candidati(self, surf, q) -> None:
        serie, ruolo = self.cerca
        T.panel(surf, q, T.PANEL_2, radius=10, border=T.squadra_viva())
        posto = next(n for r, n, _c in E.CAPI[serie] if r == ruolo)
        T.text(surf, f"{posto}, {E.NOMI[serie]}: chi e' disponibile", (q.x + 16, q.y + 12), 15,
               T.WHITE, bold=True, maxw=q.w - 130)
        cw = (q.w - 32 - 16) // 3
        for i, (p, _costo) in enumerate(E.candidati(self.gs, self.team, serie, ruolo)):
            x = q.x + 16 + i * (cw + 8)
            T.text(surf, p["nome"], (x, q.y + 42), 14, T.TEXT, bold=True, maxw=cw - 40)
            T.text(surf, f"{p['vale']:.0f}", (x + cw - 6, q.y + 42), 14, T.stat_colour(p["vale"]),
                   bold=True, align="right")
            T.text(surf, f"{p['eta']} anni", (x, q.y + 60), 12, T.DIM)

    def _effetti(self, surf, q) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Cosa porta in pista", (q.x + 16, q.y + 10), 16, T.WHITE, bold=True)
        pu = E.spinta_pu(gs, team)
        ritmo = (E.ritmo_pu(gs, team) - 1.0) * 100.0
        righe = [("Power unit, dall'elettrico imparato fuori dalla Formula 1: tetto, e ritmo al "
                  "banco", f"{pu:+.1f}, {ritmo:+.0f}%" if team.works else "motore comprato",
                  pu > 0)]
        for serie, da in (("fe", "elettrico"), ("wec", "durata")):
            if E.aperta(team, serie):
                v = E.spinta(gs, team, serie)
                righe.append((f"Tetto del programma {E.NOMI[serie]}, da mestiere e responsabili",
                              f"{v:+.1f}", v > 0))
                p = E.passaggio(gs, team, serie, da)
                righe.append((f"Quanto della stagione {E.NOMI[serie]} arriva alla monoposto",
                              f"{p * 100:.0f}%", p >= 1.0))
        y = q.y + 38
        for a, b, bene in righe[:5]:
            T.text(surf, a, (q.x + 16, y), 12, T.DIM, maxw=q.w - 170)
            T.text(surf, b, (q.right - 16, y), 13, T.OK if bene else T.TEXT, bold=True,
                   align="right")
            y += 19
