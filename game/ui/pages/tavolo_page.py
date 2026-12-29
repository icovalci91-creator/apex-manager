"""Tavolo tecnico: chi non e' d'accordo, su cosa, e chi si capisce con chi.

A sinistra la macchina con acceso il pezzo di cui si discute, e sotto la rete
delle persone. A destra la questione della settimana e le quattro strade. Le
regole stanno in `core/tavolo.py` e `core/intesa.py`.
"""
from __future__ import annotations

import pygame

from ... import config as C
from ...core import intesa, ruoli, tavolo
from .. import officina3d
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Toggle
from . import persone as P
from .riquadro3d import Riquadro3D

# dove sta ognuno nella rete, in quote del riquadro
POSTI = {
    "team_principal": (0.80, 0.13), "technical_director": (0.46, 0.13),
    "head_of_aero": (0.13, 0.34), "head_of_strategy": (0.87, 0.47),
    "chief_designer": (0.35, 0.60), "head_of_powertrain": (0.66, 0.60),
    "performance_engineer": (0.13, 0.86), "chief_mechanic": (0.80, 0.88),
}
CARTA_H = 74


class TavoloPage(Riquadro3D, Page):
    def __init__(self, shell):
        super().__init__(shell)
        self.prepara_3d()

    def _questione(self):
        """Quella aperta, se no l'ultima decisa: (questione, e' ancora da decidere)."""
        q = tavolo.aperta(self.team)
        if q:
            return q, True
        voci = tavolo.stato(self.team)["attese"]
        return (voci[-1], False) if voci else (None, False)

    def _testi(self, q, w) -> int:
        """Quanto occupano titolo, spiegazione e le due frasi."""
        m = tavolo.meta(q)
        return (64 + len(T.wrap(m["testo"], 13, w)) * T.line_h(13) + 10
                + sum(P.altezza_citazione(f'"{m[k]}"', w) + 8 for k in ("va", "vb")))

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        larga = int(r.w * 0.56)
        self.riq3d = pygame.Rect(r.x, r.y, larga, 300)
        self.riq_rete = pygame.Rect(r.x, r.y + 312, larga, 270)
        self.riq_dx = pygame.Rect(r.x + larga + 12, r.y, r.w - larga - 12, 582)
        dx = self.riq_dx
        q, aperta = self._questione()
        self.carte = []
        x, w = dx.x + 16, dx.w - 32
        if q and aperta:
            y = dx.y + self._testi(q, w) + 24
            for k in tavolo.SCELTE:
                ok, why = tavolo.puo(self.gs, self.team, k)
                b = Button((x, y, w, CARTA_H - 8), "", lambda k=k: self._decidi(k), "invisible")
                b.enabled = ok
                self.widgets.append(b)
                self.carte.append((k, b.rect, ok, why))
                y += CARTA_H
            dx.h = max(dx.h, y + 86 - dx.y)
        elif q:
            dx.h = max(dx.h, self._testi(q, w) + 300)
        auto = Toggle((x, dx.bottom - 40, w, 28), "Ci pensa il team principal",
                      self.team.tavolo_auto or self.team.auto_dev, self._auto)
        auto.enabled = not self.team.auto_dev
        self.widgets.append(auto)
        self.content_h = max(dx.bottom, self.riq_rete.bottom) - r.y + 8

    def _decidi(self, k) -> None:
        ok, msg = tavolo.decidi(self.gs, self.team, k)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _auto(self, v) -> None:
        self.team.tavolo_auto = bool(v)

    # ---------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        q, aperta = self._questione()
        part = q["part"] if q else ""
        disegni = {k: p.disegno for k, p in self.team.car.parts.items()}
        chiave = ("tavolo", self.team.id, part, repr(sorted(disegni.items())))
        sguardo = dict(officina3d.SGUARDO_AUTO)
        sguardo["lontano"] *= max(1.0, min(1.25, (820.0 / max(1, self.riq3d.w)) ** 0.5))
        self._disegna_3d(surf, chiave, lambda: officina3d.scena_auto(
            self.team.id, disegni, part, True, T.ACCENT), sguardo)
        r = self.riq3d
        T.text(surf, "DI COSA SI DISCUTE" if q else "LA MACCHINA", (r.x + 16, r.y + 12), 12,
               T.DIM_2, bold=True)
        if q:
            T.text(surf, C.CAR_PARTS[part]["label"], (r.right - 16, r.y + 12), 13, T.ACCENT,
                   bold=True, align="right")
        self._rete(surf, q if aperta else None)
        T.panel(surf, self.riq_dx, T.PANEL, radius=10, border=T.LINE)
        if q is None:
            self._niente(surf)
        elif aperta:
            self._aperta(surf, q)
        else:
            self._decisa(surf, q)
        super().draw(surf)

    def _rete(self, surf, q) -> None:
        r, team = self.riq_rete, self.team
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "QUANTO SI CAPISCONO", (r.x + 16, r.y + 12), 12, T.DIM_2, bold=True)
        nota = ("come te lo raccontano" if ruoli.solo_proprietario(self.gs)
                and not ruoli.presente(self.gs) else "")
        T.text(surf, nota, (r.right - 16, r.y + 12), 12, T.WARN, align="right")
        q2 = pygame.Rect(r.x + 8, r.y + 36, r.w - 16, r.h - 42)
        nodi, dove = {}, {}
        for ruolo, (fx, fy) in POSTI.items():
            s = team.role(ruolo)
            if s is None:
                continue
            w = max(T.width(s.last, 12, True), T.width(intesa.NOMI_RUOLO[ruolo], 11)) + 22
            w = min(w, int(q2.w * 0.27))
            n = pygame.Rect(0, 0, w, 38)
            n.center = (int(q2.x + fx * q2.w), int(q2.y + fy * q2.h))
            n.clamp_ip(q2)
            nodi[s.id], dove[s.id] = (s, ruolo), n
        for a, b, v, _p in intesa.coppie(team):
            v = ruoli.raccontata(self.gs, v)
            pa, pb = dove[a.id].center, dove[b.id].center
            col = P.colore_intesa(v)
            pygame.draw.line(surf, T.mix(T.PANEL, col, 0.75), pa, pb, 3)
            mezzo = ((pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2)
            t = pygame.Rect(0, 0, 28, 17)
            t.center = mezzo
            pygame.draw.rect(surf, T.PANEL, t, border_radius=6)
            T.text(surf, f"{v:.0f}", (mezzo[0], t.y + 1), 12, col, bold=True, align="center")
        for sid, (s, ruolo) in nodi.items():
            n = dove[sid]
            in_mezzo = q is not None and sid in (q["a"], q["b"])
            T.panel(surf, n, T.PANEL_3, radius=8, rilievo=False,
                    border=T.BAD if in_mezzo else T.LINE)
            T.text(surf, s.last, (n.centerx, n.y + 4), 12, T.TEXT, bold=True, align="center",
                   maxw=n.w - 10)
            T.text(surf, intesa.NOMI_RUOLO[ruolo], (n.centerx, n.y + 20), 11, T.DIM,
                   align="center", maxw=n.w - 10)

    def _intestazione(self, surf, q, sopra: str) -> int:
        dx, m = self.riq_dx, tavolo.meta(q)
        x, w = dx.x + 16, dx.w - 32
        T.text(surf, sopra, (x, dx.y + 12), 12, T.DIM_2, bold=True)
        T.text(surf, m["titolo"], (x, dx.y + 32), 17, T.TEXT, bold=True, maxw=w)
        y = dx.y + 64
        y += T.paragraph(surf, m["testo"], (x, y), 13, T.DIM, w) + 10
        for lato, col in (("a", P.MOTORE), ("b", P.TELAIO)):
            s = tavolo.persona(self.team, q, lato)
            chi = intesa.NOMI_RUOLO.get(s.role, "") if s else ""
            y += P.citazione(surf, x, y, w, q[f"nome_{lato}"], chi, m["v" + lato], col) + 8
        return y

    def _aperta(self, surf, q) -> None:
        y = self._intestazione(surf, q, "LA QUESTIONE DELLA SETTIMANA")
        dx, team = self.riq_dx, self.team
        T.text(surf, "COSA SI FA", (dx.x + 16, y + 2), 12, T.DIM_2, bold=True)
        mouse = pygame.mouse.get_pos()
        punti = 100.0
        for k, r, ok, why in self.carte:
            p = tavolo.previsione(team, q, k)
            sopra = ok and r.collidepoint(mouse)
            T.panel(surf, r, T.PANEL_3 if sopra else T.PANEL_2, radius=9,
                    border=T.ACCENT if sopra else T.LINE, rilievo=False)
            T.text(surf, tavolo.etichetta(q, k), (r.x + 14, r.y + 9), 14,
                   T.TEXT if ok else T.DIM_2, bold=True, maxw=r.w - 28)
            if not ok:
                T.text(surf, why, (r.x + 14, r.y + 36), 12, T.WARN, maxw=r.w - 28)
                continue
            s = p["resa"] * punti
            voci = [(f"dai dati {s:+.0f}", T.OK if s > 12 else T.BAD if s < -12 else T.DIM),
                    (f"intesa {p['intesa']:+.0f}", T.OK if p["intesa"] > 0 else T.BAD)]
            if p["offeso"]:
                voci.append((f"{q['nome_' + p['offeso']].split()[-1]} ci resta male", T.WARN))
            if p["costo"]:
                voci.append((f"{p['costo']:.1f} M$ e un banco", T.WARN))
            if k == "td":
                td = team.role("technical_director")
                voci.append((f"sviluppo {td.development:.0f}" if td else "nessuno in carica",
                             T.DIM))
            P.etichette(surf, r.x + 14, r.y + 36, voci, r.w - 24)
        yy = self.carte[-1][1].bottom + 6
        T.text(surf, "Se non decidi prima della gara, sceglie il direttore tecnico.",
               (dx.x + 16, yy), 12, T.DIM_2, maxw=dx.w - 32)

    def _decisa(self, surf, q) -> None:
        y = self._intestazione(surf, q, "GIA' DECISO")
        dx = self.riq_dx
        resta = tavolo.VERDETTO - q["passate"]
        y += 4
        T.text(surf, tavolo.etichetta(q, q["scelta"]), (dx.x + 16, y), 16, T.ACCENT, bold=True,
               maxw=dx.w - 32)
        y += 28
        chi = "tu" if q["chi"] == "tu" else q["chi"]
        y += P.riga(surf, dx, y, "Ha deciso", chi)
        if q["perche"]:
            y += P.riga(surf, dx, y, "Perche'", q["perche"])
        y += P.riga(surf, dx, y, "Si sapra' com'e' andata",
                    f"fra {resta} {'gara' if resta == 1 else 'gare'}")
        self._storia(surf, y + 10)

    def _niente(self, surf) -> None:
        dx = self.riq_dx
        T.text(surf, "IL TAVOLO E' LIBERO", (dx.x + 16, dx.y + 12), 12, T.DIM_2, bold=True)
        y = dx.y + 36
        y += T.paragraph(surf, "Questa settimana i reparti sono d'accordo, o almeno lo dicono. "
                               "Quando due di loro vogliono due macchine diverse la questione "
                               "arriva qui, e qualcuno deve decidere.",
                         (dx.x + 16, y), 13, T.DIM, dx.w - 32) + 14
        self._storia(surf, y)

    def _storia(self, surf, y) -> None:
        dx, team = self.riq_dx, self.team
        fondo = dx.bottom - 50
        if team.works:
            T.text(surf, "Motore e telaio disegnati insieme", (dx.x + 16, y), 13, T.DIM)
            v = intesa.integrazione_di(team)
            T.text(surf, f"{v * 100:.0f}%", (dx.right - 16, y), 13, T.TEXT, bold=True,
                   align="right")
            T.bar(surf, (dx.x + 16, y + 21, dx.w - 32, 7), v * 100, 100,
                  P.colore_intesa(v * 100))
            y += 42
        bene, tot = tavolo.riuscite(team)
        if not tot:
            return
        T.text(surf, "COM'E' ANDATA FINORA", (dx.x + 16, y), 12, T.DIM_2, bold=True)
        T.text(surf, f"{bene} riuscite su {tot}", (dx.right - 16, y), 12, T.DIM, align="right")
        y += 22
        for q in reversed(tavolo.stato(team)["storia"]):
            if y + 36 > fondo:
                break
            e = q["esito"] or 0.0
            col = T.OK if e > 0.12 else T.BAD if e < -0.12 else T.DIM
            pygame.draw.circle(surf, col, (dx.x + 22, y + 9), 4)
            T.text(surf, tavolo.meta(q)["titolo"], (dx.x + 36, y), 13, T.TEXT, maxw=dx.w - 60)
            T.text(surf, tavolo.etichetta(q, q["scelta"]), (dx.x + 36, y + 17), 12, T.DIM,
                   maxw=dx.w - 60)
            y += 40
