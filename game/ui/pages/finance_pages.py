"""Pagina Finanze: bilancio mese per mese, per anno, e accordi commerciali."""
from __future__ import annotations

import pygame

from ...core import economy, proprieta as PR, sponsors as SP, titoli as TI
from .. import loghi, theme as T
from ..scenes.shell import Page
from ..widgets import Button, ScrollList, Slider, Tabs, card


class FinancePage(Page):
    def __init__(self, shell):
        super().__init__(shell)
        self.tab = 0
        self.sel_sponsor = None
        self.sel_deal = None
        self.f_fascia = ""           # i filtri del mercato: fascia, gruppo, ordine
        self.f_gruppo = 0
        self.f_ordine = 0
        self.f_tutti = False         # anche chi adesso direbbe di no
        self.ask = 10.0
        self.years = 3
        self.sel_title: dict = {}    # il marchio scelto in ogni serie
        self._elenchi: dict = {}

    # ------------------------------------------------------------ costruzione
    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.tabs = Tabs((r.x, r.y, r.w, 34), ["Bilancio", "Sponsor", "Title sponsor"],
                         on_change=self._switch, w=170)
        self.tabs.index = self.tab
        for i, b in enumerate(self.tabs.buttons):
            b.active = (i == self.tab)
        self.widgets.append(self.tabs)
        if self.tab == 0:
            self._build_bilancio()
        elif self.tab == 1:
            self._build_sponsor()
        else:
            self._build_title()

    def _switch(self, i: int) -> None:
        self.tab = i
        self.build()

    def _build_bilancio(self) -> None:
        pass

    # La trattativa sotto l'elenco degli sponsor, dall'alto: nome, fascia e
    # descrizione, i due cursori, il pulsante, la valutazione e i bonus. I
    # cursori stavano a 54, sotto una descrizione che arriva a 60; e a 1180x680
    # valutazione e bonus finivano sotto il fondo del pannello
    TRATTATIVA_CURSORI = 62
    TRATTATIVA_ALTA = 228
    FILTRI = 68                 # le due righe di filtri sopra l'elenco
    FASCE = (("", "Tutte"), ("title", "Title"), ("primary", "Principali"),
             ("secondary", "Secondari"), ("technical", "Tecnici"))
    ORDINI = ("offerta", "anni", "nome")

    def _pannelli_sponsor(self) -> tuple:
        """I due pannelli della scheda sponsor e dove comincia la trattativa:
        alti quanto la finestra, o quanto serve alla trattativa."""
        r = self.rect
        left = pygame.Rect(r.x, r.y + 46, r.w * 0.46, r.h - 46)
        right = pygame.Rect(r.x + r.w * 0.48, r.y + 46, r.w * 0.52 - 4, r.h - 46)
        oy = int(right.y + 46 + self.FILTRI + self._alto_elenco())
        left.h = right.h = max(right.h, oy + self.TRATTATIVA_ALTA + 14 - right.y)
        return left, right, oy

    def _alto_elenco(self) -> int:
        # almeno cinque righe anche sul portatile: sotto non si sceglie, si fruga
        return int(max(5 * 42, self.rect.h - 106 - self.FILTRI - self.TRATTATIVA_ALTA))

    def _filtri(self, right) -> None:
        x, y = right.x + 12, right.y + 38
        w = (right.w - 24 - 4 * 4) / 5
        for i, (k, nome) in enumerate(self.FASCE):
            b = Button((int(x + i * (w + 4)), y, int(w), 28), nome,
                       lambda k=k: self._filtra(f_fascia=k), "tab")
            b.active = self.f_fascia == k
            self.widgets.append(b)
        y += 32
        n = len(SP.GRUPPI) + 1
        g = right.w - 24 - 2 * 116 - 8
        self.widgets += [
            Button((x, y, 28, 28), "<", lambda: self._filtra(f_gruppo=(self.f_gruppo - 1) % n)),
            Button((x + g - 28, y, 28, 28), ">",
                   lambda: self._filtra(f_gruppo=(self.f_gruppo + 1) % n)),
            Button((x + g + 4, y, 116, 28), f"Per {self.ORDINI[self.f_ordine]}",
                   lambda: self._filtra(f_ordine=(self.f_ordine + 1) % len(self.ORDINI))),
            Button((x + g + 124, y, 116, 28), "Tutti i marchi" if self.f_tutti else "Chi firma",
                   lambda: self._filtra(f_tutti=not self.f_tutti))]
        self._gruppo_r = pygame.Rect(x + 32, y, g - 64, 28)

    def _filtra(self, **k) -> None:
        for nome, v in k.items():
            setattr(self, nome, v)
        self.market.offset = 0.0
        self.build()

    def _gruppo(self) -> str:
        return "" if not self.f_gruppo else list(SP.GRUPPI)[self.f_gruppo - 1]

    def _build_sponsor(self) -> None:
        r = self.rect
        left, right, oy = self._pannelli_sponsor()
        self._filtri(right)
        prima = getattr(self, "market", None)
        self.market = ScrollList((right.x + 12, right.y + 40 + self.FILTRI, right.w - 24,
                                  self._alto_elenco()),
                                 row_h=42, draw_row=self._row_sponsor,
                                 on_select=self._pick_sponsor)
        self.widgets.append(self.market)
        cy = oy + self.TRATTATIVA_CURSORI
        self.s_val = Slider((right.x + 16, cy, right.w - 32, 28), "Cifra richiesta",
                            self.ask, 0.5, 110.0, on_change=self._set_ask, fmt="{:.1f} M$")
        self.s_yrs = Slider((right.x + 16, cy + 36, right.w - 32, 28), "Durata",
                            self.years, 1, 6, on_change=self._set_years, fmt="{:.0f} anni")
        self.widgets += [self.s_val, self.s_yrs]
        self.widgets.append(Button((right.x + 16, cy + 76, 230, 38),
                                   "Presenta la proposta", self.offer, "primary"))

        su = 92 if self.team.marchio_casa else 40     # sotto al marchio di casa, se c'e'
        self.mine = ScrollList((left.x + 12, left.y + su, left.w - 24, left.h - 60 - su),
                               row_h=46, draw_row=self._row_deal, on_select=self._pick_deal)
        self.widgets.append(self.mine)
        self.widgets.append(Button((left.x + 12, left.bottom - 50, 250, 36),
                                   "Rescindi il selezionato", self.terminate, "danger"))
        self._fill()
        if prima is not None:            # la pagina si rifa' spesso: l'elenco resta dov'era
            self.market.offset = min(prima.offset, self.market.max_offset)

    def _fill(self) -> None:
        gs, team = self.gs, self.team
        self.mine.items = sorted(team.deals, key=lambda d: -d.value)
        self._dice = {s["id"]: SP.will_talk(gs, team, s) for s in gs.sponsor_pool}
        self._offre = {s["id"]: SP.offer_value(gs, team, s) for s in gs.sponsor_pool}
        self._quanti = sum(ok for ok, _ in self._dice.values())
        g = self._gruppo()
        pool = [s for s in gs.sponsor_pool
                if (self.f_tutti or self._dice[s["id"]][0])
                and self.f_fascia in ("", s["tier"]) and (not g or SP.gruppo(s) == g)]
        pool.sort(key=(lambda s: -self._offre[s["id"]],
                       lambda s: (-s.get("years", [2, 4])[1], -self._offre[s["id"]]),
                       lambda s: s["name"].lower())[self.f_ordine])
        self.market.items = pool
        if pool and self.sel_sponsor not in pool:
            self._pick_sponsor(0, pool[0])
        elif not pool:
            self.sel_sponsor = None
        if self.sel_sponsor in pool:
            self.market.selected = pool.index(self.sel_sponsor)

    # ------------------------------------------------------------------ azioni
    def _set_ask(self, v) -> None:
        self.ask = v

    def _set_years(self, v) -> None:
        self.years = int(round(v))

    def _pick_sponsor(self, i, s) -> None:
        self.sel_sponsor = s
        self.ask = SP.offer_value(self.gs, self.team, s)
        self.s_val.value = self.ask
        lo, hi = s.get("years", [2, 4])
        self.years = lo
        self.s_yrs.value = lo

    def _pick_deal(self, i, d) -> None:
        self.sel_deal = d

    def offer(self) -> None:
        if not self.sel_sponsor:
            return
        esito, msg = SP.negotiate(self.gs, self.team, self.sel_sponsor,
                                  round(self.ask, 1), self.years)
        self.app.toast(msg)
        if esito == "accepted":
            self.gs.push(msg, "team")
            self.build()

    def terminate(self) -> None:
        if not self.sel_deal or self.sel_deal not in self.team.deals:
            self.app.toast("Seleziona prima un accordo in corso.")
            return
        ok, msg = SP.terminate(self.gs, self.team, self.sel_deal)
        self.app.toast(msg)
        if ok:
            self.sel_deal = None
            self.build()

    def refresh(self) -> None:
        self.build()

    # -------------------------------------------------------- i title sponsor
    TITLE_ALTO = 150            # la testata di ogni colonna: nome, logo, contratto
    TITLE_RIGA = 40

    def _colonne(self) -> list:
        """Una colonna per serie, coi marchi che firmerebbero adesso."""
        r = self.rect
        w = (r.w - 28) // 3
        h = max(r.h - 82, self.TITLE_ALTO + 120)
        return [(k, pygame.Rect(r.x + i * (w + 12), r.y + 78, w, h))
                for i, k in enumerate(("f1", "fe", "wec"))]

    def _candidati(self, serie: str) -> list:
        gs, team = self.gs, self.team
        if serie == "f1":
            if any(d.tier == "title" for d in team.deals):
                return []
            c = [(s, SP.offer_value(gs, team, s)) for s in gs.sponsor_pool
                 if s["tier"] == "title" and SP.will_talk(gs, team, s)[0]]
            return sorted(c, key=lambda x: -x[1])
        if not TI.ha(team, serie) or TI.contratto(team, serie):
            return []
        return [(s, TI.offerta(gs, team, serie, s)) for s in TI.candidati(gs, team, serie)]

    def _build_title(self) -> None:
        self._title = {}
        for serie, c in self._colonne():
            voci = self._title[serie] = self._candidati(serie)
            if voci:
                y = c.y + self.TITLE_ALTO + 28
                elenco = ScrollList((c.x + 8, y, c.w - 16, c.bottom - y - 52),
                                    row_h=self.TITLE_RIGA,
                                    draw_row=lambda surf, r, i, x, k=serie:
                                    self._riga_title(surf, r, k, *x),
                                    on_select=lambda i, x, k=serie: self._scegli_title(k, x[0]))
                elenco.items = voci
                ids = [s["id"] for s, _ in voci]
                i = ids.index(self.sel_title[serie]) if self.sel_title.get(serie) in ids else 0
                elenco.selected = i
                prima = self._elenchi.get(serie)
                if prima is not None:
                    elenco.offset = min(prima.offset, elenco.max_offset)
                self._elenchi[serie] = elenco
                s, v = voci[i]
                self.widgets += [elenco, Button(
                    (c.x + 12, c.bottom - 44, c.w - 24, 34), f"Firma {s['name']}: {v:.1f} M$",
                    lambda s=s, k=serie, v=v: self._firma_title(k, s, v), "primary")]
            if serie != "f1" and TI.ha(self.team, serie) and TI.contratto(self.team, serie):
                self.widgets.append(Button(
                    (c.x + 12, c.y + self.TITLE_ALTO + 32, c.w - 24, 32),
                    f"Rescindi (penale {TI.penale(self.team, serie):.1f} M$)",
                    lambda k=serie: self._lascia_title(k), "danger"))

    def _scegli_title(self, serie: str, s: dict) -> None:
        self.sel_title[serie] = s["id"]
        self.build()

    def _riga_title(self, surf, r, serie: str, s: dict, v: float) -> None:
        q = pygame.Rect(r.x + 8, r.y + 5, 84, r.h - 10)
        x = q.right + 10
        if not loghi.targhetta(surf, s, q):
            x = q.x
        T.text(surf, s["name"], (x, r.y + 3), 14, T.TEXT, maxw=r.right - 76 - x)
        lo = s.get("years", [2, 4])[0]
        T.text(surf, f"da {lo} " + ("anno" if lo == 1 else "anni")
               + (", affine" if serie != "f1" and TI.affine(serie, s) else ""),
               (x, r.y + 21), 11, T.DIM, maxw=r.right - 76 - x)
        T.text(surf, f"{v:.1f} M$", (r.right - 12, r.y + 10), 14, T.GOLD, bold=True, align="right")

    def _firma_title(self, serie: str, s: dict, v: float) -> None:
        if serie == "f1":
            _, msg = SP.negotiate(self.gs, self.team, s, v, s.get("years", [2, 4])[0])
        else:
            _, msg = TI.firma(self.gs, self.team, serie, s)
        self.app.toast(msg)
        self.gs.push(msg, "team")
        self.build()

    def _lascia_title(self, serie: str) -> None:
        self.app.toast(TI.lascia(self.gs, self.team, serie)[1])
        self.build()

    def _draw_title(self, surf) -> None:
        gs, team, r = self.gs, self.team, self.rect
        casa = team.marchio_casa
        T.text(surf, f"{casa['name']} c'e' sempre, sul cofano e sul muso. Chi firma qui gli si "
                     "affianca: entra nel nome, e va sulle pance e sull'ala." if casa else
                     "Chi firma qui entra nel nome della squadra, e va sul cofano e sull'ala. "
                     "Ogni serie ha il suo.", (r.x + 2, r.y + 48), 13, T.DIM, maxw=r.w - 8)
        for serie, c in self._colonne():
            T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
            x, w = c.x + 16, c.w - 32
            T.text(surf, {"f1": "FORMULA 1", "fe": "FORMULA E", "wec": "ENDURANCE"}[serie],
                   (x, c.y + 12), 12, T.DIM_2, bold=True)
            if serie == "f1":
                nome = team.name
                d = next((d for d in team.deals if d.tier == "title"), None)
                chi, v, anni = (d.sponsor, d.value, d.years_left) if d else ("", 0.0, 0)
            else:
                nome = TI.nome(gs, team, serie)
                d = TI.contratto(team, serie)
                chi, v, anni = d.get("sponsor", ""), d.get("valore", 0.0), d.get("anni", 0)
            if serie != "f1" and not TI.ha(team, serie):
                T.paragraph(surf, "Qui non corriamo. Quando si apre il programma si puo' vendere "
                                  "anche il suo nome.", (x, c.y + 40), 13, T.DIM, w)
                continue
            T.text(surf, nome, (x, c.y + 32), 17, T.WHITE, bold=True, maxw=w)
            s = SP.find(gs, chi)
            if s:
                q = pygame.Rect(x, c.y + 62, min(170, w // 2), 56)
                if not loghi.targhetta(surf, s, q, 7):
                    T.text(surf, s["name"], (x, c.y + 78), 16, T.GOLD, bold=True, maxw=q.w)
                T.text(surf, f"{v:.1f} M$/anno", (c.right - 16, c.y + 66), 16, T.GOLD,
                       bold=True, align="right")
                T.text(surf, "ultimo anno" if anni <= 1 else f"ancora {anni} anni",
                       (c.right - 16, c.y + 92), 12, T.WARN if anni <= 1 else T.DIM, align="right")
                if serie == "f1":
                    T.paragraph(surf, "Per rescindere si passa dalla scheda Sponsor.",
                                (x, c.y + self.TITLE_ALTO + 10), 12, T.DIM_2, w)
                continue
            T.paragraph(surf, "Nessun title sponsor: il nome resta quello di casa"
                        + (", e manca un quarto delle entrate dagli sponsor." if serie != "f1"
                           else "."), (x, c.y + 62), 13, T.WARN, w)
            y = c.y + self.TITLE_ALTO
            voci = self._title.get(serie, [])
            T.text(surf, f"CHI FIRMEREBBE: {len(voci)}" if voci else "Nessuno si siede al tavolo, per ora.",
                   (x, y + 6), 12, T.DIM_2, bold=bool(voci))

    # -------------------------------------------------------------- righe
    def _targa(self, surf, s, rect) -> int:
        """Il logo in testa alla riga. Ritorna da dove comincia il testo."""
        if s and rect.w > 330 and loghi.targhetta(
                surf, s, (rect.x + 16, rect.y + 6, 78, rect.h - 12)):
            return rect.x + 104
        return rect.x + 18

    def _row_deal(self, surf, rect, i, d) -> None:
        gs = self.gs
        s = SP.find(gs, d.sponsor)
        col = {"title": T.GOLD, "primary": T.ACCENT,
               "secondary": T.OK, "technical": T.DIM}.get(d.tier, T.DIM)
        pygame.draw.rect(surf, col, (rect.x + 6, rect.y + 8, 3, rect.h - 16))
        x = self._targa(surf, s, rect)
        T.text(surf, s["name"] if s else d.sponsor, (x, rect.y + 4), 15,
               T.TEXT, bold=True, maxw=rect.right - 130 - x)
        T.text(surf, SP.TIER_LABEL.get(d.tier, ""), (x, rect.y + 24), 12, col)
        T.text(surf, f"{d.value:.1f} M$/anno", (rect.right - 14, rect.y + 4), 15,
               T.GOLD, bold=True, align="right")
        anni = "ultimo anno" if d.years_left <= 1 else f"ancora {d.years_left} anni"
        T.text(surf, anni, (rect.right - 14, rect.y + 25), 12,
               T.WARN if d.years_left <= 1 else T.DIM, align="right")

    def _row_sponsor(self, surf, rect, i, s) -> None:
        gs, team = self.gs, self.team
        col = {"title": T.GOLD, "primary": T.ACCENT,
               "secondary": T.OK, "technical": T.DIM}.get(s["tier"], T.DIM)
        pygame.draw.rect(surf, col, (rect.x + 6, rect.y + 8, 3, rect.h - 16))
        x = self._targa(surf, s, rect)
        ok, perche = self._dice.get(s["id"], (True, ""))
        T.text(surf, s["name"], (x, rect.y + 3), 15, T.TEXT if ok else T.DIM,
               maxw=rect.right - 100 - x)
        T.text(surf, f"{SP.TIER_LABEL[s['tier']]} - {s['sector']} - {SP.fascia(s).lower()}"
               if ok else perche,
               (x, rect.y + 23), 12, T.DIM if ok else T.WARN, maxw=rect.right - 100 - x)
        T.text(surf, f"{self._offre.get(s['id'], 0.0):.1f} M$", (rect.right - 14, rect.y + 3),
               15, T.GOLD if ok else T.DIM_2, bold=True, align="right")
        lo, hi = s.get("years", [2, 4])
        T.text(surf, f"{lo}-{hi} anni", (rect.right - 14, rect.y + 24), 12, T.DIM,
               align="right")

    # ------------------------------------------------------------------ draw
    def draw(self, surf) -> None:
        if self.tab == 0:
            self._draw_bilancio(surf)
        elif self.tab == 1:
            self._draw_sponsor(surf)
        else:
            self._draw_title(surf)
        super().draw(surf)

    def _draw_bilancio(self, surf) -> None:
        r, gs, team = self.rect, self.gs, self.team
        anno = gs.season
        tot = economy.season_summary(team, anno)
        cw = (r.w - 48) / 4
        y0 = r.y + 46
        card(surf, (r.x, y0, cw, 86), "Liquidita'", T.fmt_money(team.cash),
             "cassa disponibile oggi", accent=T.OK if team.cash > 0 else T.BAD,
             colour=T.TEXT if team.cash > 0 else T.BAD)
        card(surf, (r.x + cw + 16, y0, cw, 86), f"Entrate {anno}",
             f"{tot['in']:.1f} M$", "sponsor, premi, cessioni", accent=T.OK)
        card(surf, (r.x + 2 * (cw + 16), y0, cw, 86), f"Uscite {anno}",
             f"{tot['out']:.1f} M$", "tutte le voci di costo", accent=T.BAD)
        prev = economy.cap_forecast(gs, team)
        col_r = (T.BAD if prev["rischio"] > 0.4 else
                 T.WARN if prev["rischio"] > 0.12 else T.OK)
        card(surf, (r.x + 3 * (cw + 16), y0, cw, 86), "Tetto di spesa a fine anno",
             f"{prev['previsto']:.0f} / {prev['limite']:.0f}",
             f"+/-{prev['errore']:.0f} M$  -  rischio di sforare {prev['rischio']*100:.0f}%",
             colour=col_r, accent=T.GOLD)

        # ---- mese per mese
        righe_mesi = [m for m in economy.by_month(team, anno) if m["in"] or m["out"]]
        anni = economy.by_year(team)[-6:]
        alt_sx = 52 + 22 * len(righe_mesi) + 30 + 20 * len(anni) + 16
        left = pygame.Rect(r.x, y0 + 100, r.w * 0.46, alt_sx)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, f"MESE PER MESE - {anno}", (left.x + 16, left.y + 12), 12,
               T.DIM_2, bold=True)
        for lab, x in (("MESE", 16), ("ENTRATE", 150), ("USCITE", 232), ("SALDO", 320)):
            T.text(surf, lab, (left.x + x, left.y + 32), 11, T.DIM_2, bold=True)
        righe = righe_mesi
        picco = max([max(m["in"], m["out"]) for m in righe] + [1.0])
        yy = left.y + 52
        for m in righe:
            T.text(surf, m["label"], (left.x + 16, yy), 13, T.TEXT)
            T.text(surf, f"{m['in']:.2f}", (left.x + 222, yy), 13, T.OK, align="right")
            T.text(surf, f"{m['out']:.2f}", (left.x + 305, yy), 13, T.BAD, align="right")
            T.text(surf, f"{m['net']:+.2f}", (left.x + 400, yy), 13,
                   T.OK if m["net"] >= 0 else T.BAD, bold=True, align="right")
            # barra a due colori: entrate sopra, uscite sotto
            bw = left.w - 440
            if bw > 40:
                T.bar(surf, (left.x + 416, yy + 3, int(bw * m["in"] / picco), 6), 100, 100, T.OK)
                T.bar(surf, (left.x + 416, yy + 11, int(bw * m["out"] / picco), 6), 100, 100, T.BAD)
            yy += 22
        yy += 8
        T.text(surf, "ANNO PER ANNO", (left.x + 16, yy), 12, T.DIM_2, bold=True)
        yy += 22
        for a in anni:
            T.text(surf, str(a["season"]), (left.x + 16, yy), 13, T.TEXT, bold=True)
            T.text(surf, f"{a['in']:.1f}", (left.x + 222, yy), 13, T.OK, align="right")
            T.text(surf, f"{a['out']:.1f}", (left.x + 305, yy), 13, T.BAD, align="right")
            T.text(surf, f"{a['net']:+.1f}", (left.x + 400, yy), 13,
                   T.OK if a["net"] >= 0 else T.BAD, bold=True, align="right")
            yy += 20

        # ---- chi c'e' dietro alla squadra, sotto ai conti
        self._proprieta(surf, pygame.Rect(left.x, left.bottom + 12, left.w, 0))

        # ---- il conto del direttore finanziario
        right = pygame.Rect(r.x + r.w * 0.48, y0 + 100, r.w * 0.52 - 4, r.h - 146)
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        cfo = team.role("financial_director")
        T.text(surf, "TETTO DI SPESA", (right.x + 16, right.y + 12), 12, T.DIM_2, bold=True)
        T.text(surf, cfo.name if cfo else "nessun direttore finanziario",
               (right.right - 16, right.y + 12), 11,
               T.DIM_2 if cfo else T.BAD, align="right")
        yy = right.y + 36
        for lab, val, colr in (
                ("Gia' speso", f"{prev['speso']:.1f} M$", T.TEXT),
                ("Impegnato sui pacchetti aperti", f"{prev['impegnato']:.1f} M$", T.WARN),
                (f"Costi fissi delle {prev['gare']} gare che restano",
                 f"{prev['fissi']:.1f} M$", T.DIM),
                ("Previsione a fine stagione",
                 f"{prev['previsto']:.1f} su {prev['limite']:.0f}", col_r),
                ("Margine", f"{prev['margine']:+.1f} M$  (+/-{prev['errore']:.0f})", col_r),
                ("Si puo' ancora impegnare",
                 f"{economy.spendable(gs, team):.1f} M$", T.OK)):
            T.text(surf, lab, (right.x + 16, yy), 13, T.DIM, maxw=right.w * 0.6)
            T.text(surf, val, (right.right - 16, yy), 13, colr, bold=True, align="right")
            yy += 22
        # la barra: quanto del tetto e' gia' impegnato, e dove finisce la stima
        bar = pygame.Rect(right.x + 16, yy + 8, right.w - 32, 14)
        T.panel(surf, bar, T.PANEL_3, radius=4)
        lim = max(1.0, prev["limite"])
        pygame.draw.rect(surf, T.ACCENT,
                         (bar.x, bar.y, int(bar.w * min(1.0, prev["speso"] / lim)), bar.h),
                         border_radius=4)
        pygame.draw.rect(surf, T.WARN,
                         (bar.x + int(bar.w * min(1.0, prev["speso"] / lim)), bar.y,
                          int(bar.w * min(1.0, prev["impegnato"] / lim)), bar.h))
        px = bar.x + int(bar.w * min(1.15, prev["previsto"] / lim))
        pygame.draw.line(surf, col_r, (px, bar.y - 5), (px, bar.bottom + 5), 3)
        yy += 34
        _c, frase = economy.cap_advice(gs, team)
        T.text(surf, frase, (right.x + 16, yy), 13, col_r, maxw=right.w - 32)
        yy += 30

        T.text(surf, "DA DOVE ARRIVANO", (right.x + 16, yy), 12, T.DIM_2, bold=True)
        entrate = economy.by_category(team, anno, "in")
        mx_in = max([v["amount"] for v in entrate] + [1.0])
        yy += 24
        for v in entrate:
            T.text(surf, v["label"], (right.x + 16, yy), 13, T.TEXT, maxw=250)
            T.bar(surf, (right.x + 280, yy + 4, right.w - 380, 8), v["amount"], mx_in, T.OK)
            T.text(surf, f"{v['amount']:.1f}", (right.right - 16, yy), 13, T.TEXT,
                   bold=True, align="right")
            yy += 22
        yy += 14
        T.text(surf, "DOVE VANNO", (right.x + 16, yy), 12, T.DIM_2, bold=True)
        yy += 24
        uscite = economy.by_category(team, anno, "out")
        mx_out = max([v["amount"] for v in uscite] + [1.0])
        for v in uscite:
            T.text(surf, v["label"], (right.x + 16, yy), 13, T.TEXT, maxw=250)
            T.bar(surf, (right.x + 280, yy + 4, right.w - 380, 8), v["amount"], mx_out, T.BAD)
            T.text(surf, f"{v['amount']:.1f}", (right.right - 16, yy), 13, T.TEXT,
                   bold=True, align="right")
            yy += 22



    # ------------------------------------------------------- il proprietario
    def _proprieta(self, surf, c) -> int:
        """Chi c'e' dietro alla squadra, e quanto e' disposto a metterci.

        Non e' colore: quello che mette il proprietario e' il conto che decide
        se una squadra cresce o resta dov'e'. Il montepremi e gli sponsor
        pagano la stagione; questi soldi la fanno diventare piu' forte.
        """
        gs, team = self.gs, self.team
        d = PR.numeri(team)
        c = pygame.Rect(c.x, c.y, c.w, 40 + 22 * len(PR.ATTRIBUTI) + 78)
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "LA PROPRIETA'", (c.x + 16, c.y + 12), 12, T.DIM_2, bold=True)
        T.text(surf, PR.etichetta(team), (c.right - 16, c.y + 12), 12, T.GOLD,
               align="right", bold=True)
        y = c.y + 38
        for a in PR.ATTRIBUTI:
            v = d[a]
            T.text(surf, PR.ETICHETTE[a], (c.x + 16, y), 13, T.DIM, maxw=120)
            T.bar(surf, (c.x + 150, y + 5, c.w - 210, 8), v, 10,
                  T.stat_colour(v, 4, 8))
            T.text(surf, f"{v}", (c.right - 16, y - 1), 13, T.TEXT, bold=True,
                   align="right", mono=True)
            y += 22
        y += 8
        messo = economy.apporto_proprietario(gs, team)
        T.text(surf, "Mette quest'anno", (c.x + 16, y), 13, T.DIM)
        T.text(surf, f"{messo:.0f} M$", (c.right - 16, y - 1), 14, T.OK, bold=True,
               align="right")
        y += 20
        T.text(surf, "Potrebbe arrivare a", (c.x + 16, y), 13, T.DIM_2)
        T.text(surf, f"{PR.massimo_annuo(team):.0f} M$ l'anno",
               (c.right - 16, y - 1), 13, T.DIM, align="right")
        y += 22
        T.paragraph(surf, PR.riassunto(team), (c.x + 16, y), 12, T.DIM_2, c.w - 32)
        return c.bottom

    def _draw_sponsor(self, surf) -> None:
        gs, team = self.gs, self.team
        left, right, oy = self._pannelli_sponsor()
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        tot = SP.annual_income(team)
        T.text(surf, f"I NOSTRI ACCORDI  -  {tot:.1f} M$ ALL'ANNO",
               (left.x + 16, left.y + 12), 12, T.DIM_2, bold=True)

        casa = team.marchio_casa
        if casa:
            riga = pygame.Rect(left.x + 12, left.y + 40, left.w - 24, 46)
            pygame.draw.rect(surf, T.GOLD, (riga.x + 6, riga.y + 8, 3, riga.h - 16))
            x = self._targa(surf, casa, riga)
            T.text(surf, casa["name"], (x, riga.y + 4), 15, T.TEXT, bold=True,
                   maxw=riga.right - 130 - x)
            T.text(surf, "Casa madre: sempre sulla macchina", (x, riga.y + 24),
                   12, T.GOLD, maxw=riga.right - 14 - x)
            T.text(surf, "fisso", (riga.right - 14, riga.y + 4), 15, T.GOLD, bold=True,
                   align="right")

        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, f"MERCATO: {self._quanti} SU {len(gs.sponsor_pool)} CI STANNO",
               (right.x + 16, right.y + 12), 12, T.DIM_2, bold=True, maxw=right.w - 210)
        T.text(surf, self._gruppo() or "Tutti i settori",
               (self._gruppo_r.centerx, self._gruppo_r.y + 6), 13, T.TEXT, bold=True,
               align="center", maxw=self._gruppo_r.w)
        appeal = SP.team_appeal(gs, team)
        T.text(surf, f"appeal commerciale {appeal*100:.0f}/100",
               (right.right - 16, right.y + 12), 12,
               T.stat_colour(appeal * 100, 40, 75), bold=True, align="right")

        s = self.sel_sponsor
        if s:
            equo = SP.offer_value(gs, team, s)
            T.text(surf, s["name"], (right.x + 16, oy), 18, T.TEXT, bold=True)
            # la scritta del marchio, nei suoi colori, come andrebbe sulla macchina
            colori = s.get("colori") or []
            if len(colori) == 2:
                scritta = T.render(s.get("scritta", s["name"]), 13, T.hex_rgb(colori[1]),
                                   bold=True, per=surf)
                box = pygame.Rect(0, 0, scritta.get_width() + 16, 22)
                box.topright = (right.right - 16, oy + 1)
                pygame.draw.rect(surf, T.hex_rgb(colori[0]), box, border_radius=4)
                surf.blit(scritta, scritta.get_rect(center=box.center))
            T.text(surf, f"{SP.fascia(s)} - {SP.cosa_guarda(s)}", (right.x + 16, oy + 24), 12,
                   T.GOLD, bold=True, maxw=right.w - 32)
            T.text(surf, s["desc"], (right.x + 16, oy + 42), 12, T.DIM, maxw=right.w - 32)
            col = T.OK if self.ask <= equo * 1.05 else (
                T.WARN if self.ask <= equo * 1.35 else T.BAD)
            giudizio = ("dovrebbe accettare" if self.ask <= equo * 1.05 else
                        "proveranno a trattare" if self.ask <= equo * 1.35 else
                        "si alzeranno dal tavolo")
            sotto = oy + self.TRATTATIVA_CURSORI + 128
            ok, perche = self._dice.get(s["id"], (True, ""))
            if not ok:
                col = T.WARN
            T.text(surf, f"Valutazione equa {equo:.1f} M$/anno - {giudizio}" if ok else perche,
                   (right.x + 16, sotto), 13, col, bold=True, maxw=right.w - 32)
            bonus = (f"bonus: {s['bonus_win']:.2f} a vittoria, {s['bonus_podium']:.2f} "
                     f"a podio, {s['bonus_title']:.1f} per il titolo")
            T.text(surf, bonus, (right.x + 16, sotto + 20), 12, T.DIM, maxw=right.w - 32)
        else:
            T.text(surf, "Nessun marchio con questi filtri: hai gli spazi pieni, oppure "
                         "chi e' libero non tratta con noi.",
                   (right.x + 16, oy), 13, T.DIM, maxw=right.w - 32)
