"""La settimana: sette giorni in fila, e quello che aspetta una risposta.

A sinistra l'agenda dal lunedi' alla gara, tre fasce per giorno. A destra la
cosa di cui ci si sta occupando: una questione da decidere, o una mezza giornata
da assegnare. Si va avanti un giorno per volta, o si parte e basta: quello che
resta aperto lo decide chi ne risponde. Le regole stanno in `core/settimana.py`.
"""
from __future__ import annotations

import pygame

from ...core import settimana as S
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Toggle
from . import persone as P

GIORNI = ("Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom")
DOVE = ("in sede", "in sede", "in sede", "in viaggio", "in pista", "in pista", "gara")
FASCE = ("mattina", "pomeriggio", "sera")
CARTA_H = 58


def _toni() -> dict:
    return {"scelta": T.ACCENT, "caso": T.BAD, "fatto": T.OK, "pista": T.GOLD,
            "viaggio": T.DIM, "lavoro": T.LINE_2 if hasattr(T, "LINE_2") else T.DIM_2}


class SettimanaPage(Page):
    def __init__(self, shell):
        super().__init__(shell)
        self.sel = ""
        self._quando = None

    # ------------------------------------------------------------ cosa si guarda
    def _attuale(self) -> str:
        """La voce scelta, se vale ancora; se no la piu' urgente."""
        gs, team = self.gs, self.team
        s = S.stato(gs, team)
        ora = (gs.season, gs.round, s["giorno"], len(S.aperti(gs, team)))
        if ora != self._quando:
            self._quando, self.sel = ora, ""
        if self.sel:
            return self.sel
        for c in S.aperti(gs, team):
            if S.mia(gs, team, S.CASI[c["tipo"]].area):
                return f"caso:{s['casi'].index(c)}"
        if S.mia(gs, team, "tavolo"):
            for quale, voce in S.SESSIONI.items():
                if quale not in s["fatto"] and quale not in s["piano"] \
                        and voce[0] >= s["giorno"]:
                    return f"sessione:{quale}"
        return ""

    # ------------------------------------------------------------- costruzione
    def build(self) -> None:
        r, gs, team = self.rect, self.gs, self.team
        self.widgets = []
        self.carte = []
        self.celle = []
        if S.ferma(gs):
            self.content_h = 0
            return
        s = S.stato(gs, team)
        self.voci = S.agenda(gs, team)
        largo = int(r.w * (0.66 if r.w > 1000 else 0.63))
        alto = max(400, min(560, self.view.h - 70))
        self.riq = q = pygame.Rect(r.x, r.y, largo, alto)
        passo = (q.w - 20) / 7
        self.testa_y = q.y + 34
        y0, hh = q.y + 78, (q.h - 88) / 3
        for (g, f), v in self.voci.items():
            c = pygame.Rect(int(q.x + 10 + g * passo) + 2, int(y0 + f * hh) + 2,
                            int(passo) - 4, int(hh) - 4)
            self.celle.append((c, g, f, v))
            if v[3]:
                b = Button(c, "", lambda m=v[3]: self._apri(m), "invisible")
                b.libero = True
                self.widgets.append(b)
        y = q.bottom + 12
        g = s["giorno"]
        pista = gs.next_track
        if g < S.PARTITI:
            lab = (f"Avanti: {S.GIORNI[g + 1]}" if g + 1 < S.PARTITI else
                   f"Si parte per {pista.name}")
            b = Button((q.x, y, 260, 38), lab, self._avanti, "primary")
            b.libero = True
            self.widgets.append(b)
        t = Toggle((q.x + 280, y + 5, min(330, q.w - 290), 28), "Ci pensano i responsabili",
                   team.settimana_auto, self._auto)
        self.widgets.append(t)

        self.riq_dx = dx = pygame.Rect(q.right + 12, r.y, r.right - q.right - 12, 100)
        x, w = dx.x + 16, dx.w - 32
        self.att = a = self._attuale()
        y = dx.y + 40
        if a.startswith("caso:"):
            y = self._build_caso(s["casi"][int(a[5:])], x, y, w)
        elif a.startswith("sessione:"):
            y = self._build_sessione(a[9:], x, y, w)
        else:
            y += 26 + len(T.wrap(self._vuoto()[1], 13, w)) * T.line_h(13) + 20
        dx.h = y - dx.y
        fondo = max(dx.bottom + 12 + 150, self.riq.bottom + 50)
        self.riq_storia = pygame.Rect(dx.x, dx.bottom + 12, dx.w, fondo - dx.bottom - 12)
        self.content_h = fondo - r.y + 8

    def _build_caso(self, c, x, y, w) -> int:
        gs, team = self.gs, self.team
        titolo, testo = S.racconta(gs, team, c)
        if c["scelta"]:
            titolo = c["titolo"]
            testo = c["esito"]
        self.testi = (titolo, testo)
        y += len(T.wrap(titolo, 17, w, True)) * T.line_h(17) + 6
        y += len(T.wrap(testo, 13, w)) * T.line_h(13) + 14
        if c["scelta"]:
            return y + 74
        mia = S.mia(gs, team, S.CASI[c["tipo"]].area)
        for k, nome, nota, costo, ok, why in S.scelte(gs, team, c):
            b = Button((x, y, w, CARTA_H - 8), "", lambda k=k, c=c: self._decidi(c, k),
                       "invisible")
            b.enabled = ok and mia
            self.widgets.append(b)
            if costo:
                nota = f"{costo:.2f} M$, {nota}"
            self.carte.append((b.rect, nome, nota if ok else why, ok and mia, False))
            y += CARTA_H
        if mia:
            chi = S.responsabile(team, c)
            self.widgets.append(Button((x, y + 4, w, 32), f"Lascia fare a {chi.name}" if chi
                                       else "Lascia fare al reparto",
                                       lambda c=c: self._lascia(c), "ghost"))
            y += 40
        return y + 34

    def _build_sessione(self, quale, x, y, w) -> int:
        gs, team = self.gs, self.team
        s = S.stato(gs, team)
        g, _ruolo, titolo, voci = S.SESSIONI[quale]
        fatto = s["fatto"].get(quale)
        ora, scelto = S.scelta_sessione(gs, team, quale)
        testo = (f"Fatto: {fatto[1]}." if fatto else
                 f"Una mezza giornata sola, {S.GIORNI[g]}: si fa una cosa, e le altre "
                 f"aspettano la settimana prossima.")
        self.testi = (titolo, testo)
        y += T.line_h(17) + 6 + len(T.wrap(testo, 13, w)) * T.line_h(13) + 14
        mia = S.mia(gs, team, "tavolo")
        for k, nome, nota in voci:
            ok, why = S.puo_sessione(gs, team, quale, k)
            b = Button((x, y, w, CARTA_H - 8), "", lambda k=k: self._assegna(quale, k),
                       "invisible")
            b.enabled = ok and mia and not fatto
            self.widgets.append(b)
            su = (fatto[0] if fatto else ora) == k
            self.carte.append((b.rect, nome, nota if ok else why,
                               su or (ok and mia and not fatto), su))
            y += CARTA_H
        self.scelto = scelto
        return y + 30

    # ------------------------------------------------------------------ azioni
    def _apri(self, m: str) -> None:
        if m.startswith("pagina:"):
            self.shell.go(m[7:])
            return
        self.sel = m
        self.build()

    def _decidi(self, c, k) -> None:
        ok, msg = S.decidi(self.gs, self.team, c, k)
        self.app.toast(msg)
        if ok:
            self.gs.push(f"{c['titolo']}: {c['nome'].lower()}. {msg}", "settimana")
        self._tieni(c)

    def _lascia(self, c) -> None:
        msg = S._delega(self.gs, self.team, c)
        if msg:
            self.app.toast(msg)
            self.gs.push(msg, "settimana")
        self._tieni(c)

    def _tieni(self, c) -> None:
        """Dopo aver deciso si resta li' a leggere com'e' andata."""
        s = S.stato(self.gs, self.team)
        self._quando = (self.gs.season, self.gs.round, s["giorno"],
                        len(S.aperti(self.gs, self.team)))
        self.sel = f"caso:{s['casi'].index(c)}"
        self.build()

    def _assegna(self, quale, k) -> None:
        ok, why = S.assegna(self.gs, self.team, quale, k)
        if not ok:
            self.app.toast(why)
        self.sel = f"sessione:{quale}"
        self.build()

    def _avanti(self) -> None:
        msgs = S.avanti(self.gs, self.team)
        for m in msgs:
            self.gs.push(m, "settimana")
        if msgs:
            self.app.toast(msgs[-1])
        self.scroll = 0.0
        self.build()
        if S.stato(self.gs, self.team)["giorno"] >= S.PARTITI:
            self.shell.goto_weekend()

    def _auto(self, v) -> None:
        self.team.settimana_auto = bool(v)
        self.build()

    # ----------------------------------------------------------------- disegno
    def _vuoto(self) -> tuple:
        s = S.stato(self.gs, self.team)
        if s["giorno"] >= S.PARTITI:
            return "Siamo in viaggio", ("L'agenda e' chiusa: il resto si decide in pista, "
                                        "dal pulsante del prossimo evento.")
        return "Niente in sospeso", ("Per oggi non c'e' altro da decidere. Si puo' andare "
                                     "avanti di un giorno, o partire quando si vuole.")

    def draw(self, surf) -> None:
        r = self.rect
        if S.ferma(self.gs):
            T.panel(surf, pygame.Rect(r.x, r.y, r.w, 110), T.PANEL, radius=10, border=T.LINE)
            T.text(surf, "Il campionato e' finito", (r.x + 18, r.y + 18), 18, T.TEXT, bold=True)
            T.paragraph(surf, "D'inverno l'agenda la fa la macchina nuova. Le settimane di "
                              "gara ricominciano con la prima della stagione.",
                        (r.x + 18, r.y + 50), 13, T.DIM, r.w - 36)
            super().draw(surf)
            return
        s = S.stato(self.gs, self.team)
        self._griglia(surf, s)
        self._destra(surf, s)
        self._storia(surf, s)
        super().draw(surf)

    def _griglia(self, surf, s) -> None:
        q, pista = self.riq, self.gs.next_track
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "DAL LUNEDI' ALLA GARA", (q.x + 16, q.y + 11), 12, T.DIM_2, bold=True)
        if pista is not None:
            T.text(surf, f"la settimana di {pista.name}", (q.right - 16, q.y + 11), 12, T.DIM,
                   align="right")
        passo = (q.w - 20) / 7
        for i, (g, d) in enumerate(zip(GIORNI, DOVE)):
            c = pygame.Rect(int(q.x + 10 + i * passo) + 2, self.testa_y, int(passo) - 4, 40)
            oggi = i == s["giorno"]
            T.panel(surf, c, T.PANEL_3 if oggi else T.PANEL_2, radius=8, rilievo=False,
                    border=T.ACCENT if oggi else T.LINE)
            T.text(surf, g, (c.centerx, c.y + 4), 13, T.TEXT if i >= s["giorno"] else T.DIM_2,
                   bold=True, align="center")
            T.text(surf, d, (c.centerx, c.y + 21), 11, T.DIM, align="center", maxw=c.w - 6)
        piene = {(g, f) for _c, g, f, _v in self.celle}
        y0, hh = q.y + 78, (q.h - 88) / 3
        for g in range(7):
            for f in range(3):
                if (g, f) not in piene:
                    c = pygame.Rect(int(q.x + 10 + g * passo) + 2, int(y0 + f * hh) + 2,
                                    int(passo) - 4, int(hh) - 4)
                    T.panel(surf, c, T.mix(T.PANEL, T.PANEL_2, 0.35), radius=8, rilievo=False)
                    T.text(surf, FASCE[f], (c.centerx, c.centery - 7), 11, T.DIM_2,
                           align="center")
        toni = _toni()
        for c, g, _f, (titolo, sotto, tono, m) in self.celle:
            passata = g < s["giorno"] and tono != "caso"
            su = m and m == self.att
            T.panel(surf, c, T.PANEL_3 if su else T.PANEL_2, radius=8, rilievo=False,
                    border=T.ACCENT if su else T.LINE)
            col = toni[tono]
            pygame.draw.rect(surf, T.mix(T.PANEL, col, 0.45) if passata else col,
                             (c.x + 8, c.y + 8, c.w - 16, 3), border_radius=2)
            y = c.y + 17
            righe = T.wrap(titolo, 12, c.w - 14, True)
            posto = max(1, (c.h - 24) // T.line_h(12))
            for t in righe[:posto]:
                T.text(surf, t, (c.x + 8, y), 12, T.DIM if passata else T.TEXT, bold=True,
                       maxw=c.w - 12)
                y += T.line_h(12)
            for t in T.wrap(sotto, 11, c.w - 14) if sotto else ():
                if y + T.line_h(11) > c.bottom - 4:
                    break
                T.text(surf, t, (c.x + 8, y + 2), 11, T.DIM, maxw=c.w - 12)
                y += T.line_h(11)

    def _destra(self, surf, s) -> None:
        dx, a = self.riq_dx, self.att
        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        x, w, y = dx.x + 16, dx.w - 32, dx.y + 13
        c = s["casi"][int(a[5:])] if a.startswith("caso:") else None
        g = s["giorno"]
        testa = S.GIORNI[g].upper() if g < S.PARTITI else "IN VIAGGIO"
        T.text(surf, f"ADESSO  \u00b7  {testa}", (x, y), 12, T.DIM_2, bold=True)
        if c is not None and not c["scelta"]:
            T.text(surf, f"entro {S.GIORNI[c['scade']]}", (dx.right - 16, y), 12,
                   T.BAD if c["scade"] <= g else T.WARN, bold=True, align="right")
        y = dx.y + 40
        titolo, testo = self.testi if a else self._vuoto()
        for t in T.wrap(titolo, 17, w, True):
            T.text(surf, t, (x, y), 17, T.TEXT, bold=True)
            y += T.line_h(17)
        T.paragraph(surf, testo, (x, y + 6), 13, T.DIM, w)
        for q, nome, nota, ok, su in self.carte:
            sopra = ok and not su and q.collidepoint(pygame.mouse.get_pos())
            T.panel(surf, q, T.PANEL_3 if (su or sopra) else T.PANEL_2, radius=9,
                    rilievo=False, border=T.ACCENT if su else T.LINE)
            T.text(surf, nome, (q.x + 14, q.y + 7), 14, T.TEXT if ok else T.DIM_2, bold=True,
                   maxw=q.w - 28)
            T.text(surf, nota, (q.x + 14, q.y + 28), 12, T.DIM if ok else T.DIM_2,
                   maxw=q.w - 28)
        if c is not None:
            chi = S.responsabile(self.team, c)
            if c["scelta"]:
                P.riga(surf, dx, dx.bottom - 72, "Si e' fatto", c["nome"])
                P.riga(surf, dx, dx.bottom - 48, "Deciso da", c["chi"])
                T.text(surf, c["perche"], (x, dx.bottom - 24), 12, T.DIM_2, maxw=w)
            elif chi is not None:
                T.text(surf, f"Se nessuno decide, lo fa {chi.name}", (x, dx.bottom - 27), 12,
                       T.DIM_2, maxw=w)
        elif a.startswith("sessione:"):
            quale = a[9:]
            if quale not in s["fatto"]:
                T.text(surf, "Scelto da te" if self.scelto else
                       "Lo ha proposto il reparto: si puo' cambiare", (x, dx.bottom - 25), 12,
                       T.DIM_2, maxw=w)

    def _storia(self, surf, s) -> None:
        q = self.riq_storia
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "COM'E' ANDATA", (q.x + 16, q.y + 12), 12, T.DIM_2, bold=True)
        y, w = q.y + 36, q.w - 32
        if not s["storia"]:
            T.paragraph(surf, "Le decisioni prese finiscono qui, con quello che ne e' uscito.",
                        (q.x + 16, y), 13, T.DIM_2, w)
            return
        for c in reversed(s["storia"]):
            righe = T.wrap(c["esito"], 12, w)
            h = 19 + len(righe) * T.line_h(12) + 10
            if y + h > q.bottom - 4:
                break
            chi = "" if c["chi"] == "tu" else c["chi"].split(" ")[-1]
            T.text(surf, c["titolo"], (q.x + 16, y), 13, T.TEXT, bold=True,
                   maxw=w - (T.width(chi, 11) + 10 if chi else 0))
            if chi:
                T.text(surf, chi, (q.right - 16, y + 1), 11, T.DIM_2, align="right")
            T.paragraph(surf, c["esito"], (q.x + 16, y + 19), 12, T.DIM, w)
            y += h
