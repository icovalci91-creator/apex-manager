"""La vista Alla guida di Riunioni: chi si siede al muretto, e come si cambia.

A sinistra chi c'e' adesso e cosa si puo' fare di lui, a destra chi potrebbe
prendere il suo posto. Prima di parlarci si vede solo una forbice: il voto vero,
il carattere e le richieste escono dal colloquio.
"""
from __future__ import annotations

import pygame

from ...core import intesa, passaggio as G, ruoli
from .. import theme as T
from . import persone as P

RIGA = 92
QUANTI = 12


class AllaGuida:
    """Mixin di RiunioniPage: usa le sue `sx`, `dx`, `_bottone` e `_fatto`."""

    def _build_guida(self, r, y) -> None:
        gs = self.gs
        self.sx = pygame.Rect(r.x, y, int(r.w * 0.36), 470)
        self.dx = pygame.Rect(self.sx.right + 12, y, r.right - self.sx.right - 12, 470)
        sx, dx = self.sx, self.dx
        x, w = sx.x + 16, sx.w - 32
        tutti = [] if ruoli.solo_principal(gs) else G.candidati(gs)
        visti = G.ricerca(gs)["visti"]
        # chi si e' gia' visto resta in cima, poi quelli che bastano per questa
        # squadra: con ottanta nomi in fila non si sceglie, si scorre
        buoni = [s for s in tutti if G.forbice(gs, s)[1] >= G.soglia(self.team)]
        tutti = ([s for s in tutti if s.id in visti] + [s for s in buoni if s.id not in visti])
        self.file = tutti[self.da:self.da + QUANTI]
        self.quanti = len(tutti)
        yy = dx.y + 62
        self.righe = []
        for s in self.file:
            q = pygame.Rect(dx.x + 12, yy, dx.w - 24, RIGA)
            self.righe.append((s, q))
            visto = s.id in visti
            if visto:
                ok = G.puo_proporre(gs, s)[0]
                self._bottone((q.right - 132, q.y + 28, 118, 36), "Proponi",
                              lambda s=s: self._proponi(s), "primary", ok)
            else:
                self._bottone((q.right - 132, q.y + 28, 118, 36), "Colloquio",
                              lambda s=s: self._colloquio(s), "normal",
                              G.colloqui_rimasti(gs) > 0)
            yy += RIGA + 8
        if self.quanti > QUANTI:
            b = self._bottone((dx.x + 12, yy + 4, 120, 34), "Precedenti",
                              lambda: self._pagina(-QUANTI), "ghost", self.da > 0)
            c = self._bottone((dx.right - 132, yy + 4, 120, 34), "Altri",
                              lambda: self._pagina(QUANTI), "ghost",
                              self.da + QUANTI < self.quanti)
            b.libero = c.libero = True
            yy += 46
        self.y_scelte = sx.y + 268
        yb = self.y_scelte + 26
        if ruoli.solo_proprietario(gs):
            capo = ruoli.capo(self.team)
            self._testi = [
                (yb, "Il posto diventa tuo, e con lui la responsabilita' del risultato."),
                (yb + 98, f"{capo} aiuta e conserva lo stipendio, ma d'inverno puo' andarsene."),
                (yb + 192, f"Buonuscita {G.buonuscita(gs):.1f} M$. Il mestiere lo impari "
                           f"gara dopo gara.")]
            fermo = bool(G._bloccato(gs))
            self._bottone((x, yb + 52, w, 38), "Guido io, lui fa il vice",
                          lambda: self._fatto(G.prendi_il_posto(gs, True)), "primary",
                          not fermo)
            self._bottone((x, yb + 146, w, 38), "Guido io, lui va via",
                          lambda: self._fatto(G.prendi_il_posto(gs, False)), "danger",
                          not fermo)
        elif gs.ruolo == "entrambi":
            v = G.vice(gs)
            self._testi = [(yb, "Per tornare solo proprietario serve un team principal "
                                "all'altezza: parlaci, e se ti convince proponigli il posto.")]
            if v is not None:
                self._testi.append((yb + 74, f"Oppure lo ridai a {v.name}, che e' gia' in casa."))
                self._bottone((x, yb + 126, w, 38), "Ridagli il posto",
                              lambda: self._fatto(G.lascia_al_vice(gs)), "primary",
                              G.all_altezza(gs, v) and not G._bloccato(gs))
        else:
            self._testi = [(yb, "Il team principal sei tu, e il posto lo assegna il "
                                "proprietario. La squadra si cambia solo se lui cambia te.")]
        fondo = max(sx.y + 540, yy + 8)
        sx.h = 540
        dx.h = fondo - dx.y
        self.content_h = max(sx.bottom, dx.bottom) - r.y + 8

    def _pagina(self, verso) -> None:
        self.da = max(0, min(max(0, self.quanti - 1), self.da + verso))
        self.scroll = 0.0
        self.layout(self.view)

    def _colloquio(self, s) -> None:
        self.app.toast(G.colloquio(self.gs, s)[1])
        self.da = 0
        self.build()

    def _proponi(self, s) -> None:
        self._fatto(G.proponi(self.gs, s))

    def _draw_guida(self, surf) -> None:
        gs, team, sx, dx = self.gs, self.team, self.sx, self.dx
        T.panel(surf, sx, T.PANEL, radius=10, border=T.LINE)
        x, w, y = sx.x + 16, sx.w - 32, sx.y + 13
        T.text(surf, "AL MURETTO ADESSO", (x, y), 12, T.DIM_2, bold=True)
        s = team.role("team_principal")
        io = ruoli.solo_principal(gs) or G.sono_io(team) or gs.ruolo == "entrambi"
        T.text(surf, "Tu" if io else s.name if s else "Nessuno", (x, y + 22), 20, T.TEXT,
               bold=True, maxw=w)
        sotto = (f"con {s.name} come vice" if gs.ruolo == "entrambi" and G.vice(gs) else
                 "da solo, senza un vice" if io else
                 f"sotto contratto fino al {s.contract_until}" if s else "")
        if not ruoli.solo_principal(gs):
            T.text(surf, sotto, (x, y + 50), 13, T.DIM, maxw=w)
        y += 78
        if s is not None:
            v = G.valore(gs, s)
            y += P.riga(surf, sx, y, "Voto al muretto", f"{v:.0f}",
                        T.OK if v >= G.soglia(team) else T.WARN)
            y += P.riga(surf, sx, y, "Quello che serve qui", f"{G.soglia(team):.0f}")
            if s.id != G.IO:
                y += P.riga(surf, sx, y, "Ingaggio", f"{s.salary:.1f} M$")
        y += P.riga(surf, sx, y, "Obiettivo", ruoli.frase_obiettivo(
            ruoli.accordo(gs)["obiettivo"]))
        if team.consegne:
            y += P.riga(surf, sx, y, "La squadra si abitua", f"ancora {team.consegne} gare", T.WARN)
        T.text(surf, "COSA PUOI FARE", (x, self.y_scelte), 12, T.DIM_2, bold=True)
        for yy, testo in self._testi:
            T.paragraph(surf, testo, (x, yy), 13, T.DIM, w)

        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        x, y = dx.x + 16, dx.y + 13
        T.text(surf, "CHI POTREBBE GUIDARLA", (x, y), 12, T.DIM_2, bold=True)
        if ruoli.solo_principal(gs):
            T.paragraph(surf, "La ricerca la fa il proprietario.", (x, y + 28), 13, T.DIM,
                        dx.w - 32)
            return
        T.text(surf, f"colloqui questa settimana: {G.colloqui_rimasti(gs)}",
               (dx.right - 16, y), 12, T.DIM, align="right")
        T.text(surf, "Il voto vero, il carattere e le richieste si scoprono parlandoci.",
               (x, y + 21), 13, T.DIM, maxw=dx.w - 32)
        for s, q in self.righe:
            self._candidato(surf, s, q)

    def _candidato(self, surf, s, q) -> None:
        gs = self.gs
        visto = s.id in G.ricerca(gs)["visti"]
        a, b = G.forbice(gs, s)
        basta = G.all_altezza(gs, s)
        T.panel(surf, q, T.PANEL_2, radius=8, rilievo=False)
        col = T.DIM_2 if not visto else T.OK if basta else T.WARN
        pygame.draw.rect(surf, col, (q.x + 1, q.y + 9, 3, q.h - 18), border_radius=2)
        x, w = q.x + 15, q.w - 160
        voto = f"{a:.0f}" if visto else f"fra {a:.0f} e {b:.0f}"
        lv = T.width(voto, 15, True) + 12
        T.text(surf, s.name, (x, q.y + 8), 15, T.TEXT, bold=True, maxw=w - lv)
        T.text(surf, voto, (x + w - 4, q.y + 8), 15, col if visto else T.DIM, bold=True,
               align="right")
        altra = gs.teams.get(s.team or "")
        dove = f"alla {altra.short}" if altra else "libero"
        fisso = f"{s.age} anni  \u00b7  {dove}  \u00b7  {G.ingaggio(s):.1f} M$ l'anno"
        if altra:
            fisso += f"  \u00b7  indennizzo {G.costo(gs, s):.1f} M$"
        T.text(surf, fisso, (x, q.y + 30), 12, T.DIM, maxw=w)
        if not visto:
            T.text(surf, s.nota or (f"Al muretto della {altra.short}" if altra else
                                   "Nel paddock lo conoscono in pochi"), (x, q.y + 50), 13,
                   T.DIM, maxw=w)
            return
        c = intesa.carattere(s)
        nome, _cosa = G.RICHIESTE[G.richiesta(s)]
        T.text(surf, f"{c.capitalize()}. Vuole: {nome.lower()}", (x, q.y + 49), 13, T.TEXT, maxw=w)
        voglia = G.voglia(gs, s)
        ok, why = G.puo_proporre(gs, s)
        # se ci si sta, si dice quanto; se non si puo', il motivo viene prima
        testo = G.parole_voglia(voglia) if ok else why
        T.text(surf, testo, (x, q.y + 68), 13,
               T.WARN if not ok else T.OK if voglia > 0.55 else T.WARN if voglia > 0.15
               else T.BAD, maxw=w)
