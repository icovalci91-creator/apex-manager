"""Riunioni: i cinque punti del lunedi', e l'accordo fra chi mette i soldi e chi guida.

La prima vista e' la riunione tecnica: dove siamo, cosa stiamo facendo, cosa non
va, cosa si puo' fare, dove andiamo. La seconda e' la squadra: chi sei tu, cosa
ha deciso il team principal e perche', quanto si fidano l'uno dell'altro.
"""
from __future__ import annotations

import pygame

from ... import config as C
from ...core import intesa, riunione as R, ruoli, tavolo
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Tabs, Toggle
from . import persone as P
from .alla_guida import AllaGuida

VISTE = ("Riunione tecnica", "Squadra e accordo", "Alla guida")
COLORI = {"bene": T.OK, "male": T.BAD, "": T.ACCENT}


class RiunioniPage(AllaGuida, Page):
    def __init__(self, shell):
        super().__init__(shell)
        self.vista = 0
        self.punto = 0
        self.imporre = False
        self.da = 0              # da quale candidato comincia l'elenco

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        tabs = Tabs((r.x, r.y, 588, 36), list(VISTE), None, 194)
        tabs.index = self.vista
        for i, b in enumerate(tabs.buttons):
            b.active = i == self.vista
        tabs.on_change = self._cambia
        self.widgets.append(tabs)
        (self._build_tecnica, self._build_squadra, self._build_guida)[self.vista](r, r.y + 48)

    def _cambia(self, i) -> None:
        self.vista, self.imporre = i, False
        self.scroll = 0.0
        self.layout(self.view)

    def _bottone(self, rect, testo, fa, stile="normal", attivo=True):
        b = Button(rect, testo, fa, stile)
        b.enabled = attivo
        self.widgets.append(b)
        return b

    # -------------------------------------------------------- la riunione tecnica
    def _build_tecnica(self, r, y) -> None:
        bw = (r.w - 32) / 5
        for i, (_k, lab) in enumerate(R.PUNTI):
            b = self._bottone((r.x + i * (bw + 8), y, bw, 38), f"{i + 1}. {lab}",
                              lambda i=i: self._punto(i), "tab")
            b.active = i == self.punto
        y += 50
        self.chiave = R.PUNTI[self.punto][0]
        self.voci = R.leggi(self.gs, self.team, self.chiave)
        self.sx = pygame.Rect(r.x, y, int(r.w * 0.66), 430)
        self.dx = pygame.Rect(self.sx.right + 12, y, r.right - self.sx.right - 12, 430)
        self.guida = ruoli.decide(self.gs, "tavolo")
        w = self.sx.w - 32
        yy = self.sx.y + 40
        self.posti = []
        st = R.stato(self.gs, self.team)
        for v in self.voci:
            azione = self.chiave == "soluzioni"
            wf = w - (170 if azione else 0)
            testo = v["frase"] if azione else f'"{v["frase"]}"'
            alto = (P.altezza_citazione(testo, w) if not azione else
                    max(74, 50 + len(T.wrap(testo, 13, wf - 30)) * T.line_h(13)
                        + (18 if not v["attiva"] and v["perche"] else 0)))
            q = pygame.Rect(self.sx.x + 16, yy, w, alto)
            self.posti.append((v, q))
            if azione:
                presa = any(p["id"] == v["id"] for p in st["prese"])
                b = self._bottone((q.right - 150, q.centery - 17, 136, 34),
                                  "Approvata" if presa else "Approva",
                                  lambda v=v: self._approva(v), "primary",
                                  v["attiva"] and not presa and self.guida
                                  and len(st["prese"]) < R.QUANTE)
                b.active = presa
            yy += alto + 8
        fondo = max(yy + 60, y + 430)
        self.sx.h = self.dx.h = fondo - y
        if self.punto < len(R.PUNTI) - 1:
            self._bottone((self.sx.right - 216, self.sx.bottom - 50, 200, 36),
                          f"Avanti: {R.PUNTI[self.punto + 1][1].lower()}",
                          lambda: self._punto(self.punto + 1), "normal")
        if tavolo.aperta(self.team) and self.chiave in ("problemi", "soluzioni") and self.guida:
            self._bottone((self.sx.x + 16, self.sx.bottom - 50, 210, 36), "Vai al tavolo tecnico",
                          lambda: self.shell.go("tavolo"), "primary")
        self.content_h = self.sx.bottom - r.y + 8

    def _punto(self, i) -> None:
        self.punto = i
        self.scroll = 0.0
        self.layout(self.view)

    def _approva(self, v) -> None:
        ok, msg = R.approva(self.gs, self.team, v["id"])
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _draw_tecnica(self, surf) -> None:
        sx, dx, gs, team = self.sx, self.dx, self.gs, self.team
        T.panel(surf, sx, T.PANEL, radius=10, border=T.LINE)
        pista = gs.next_track
        T.text(surf, f"PUNTO {self.punto + 1} DI {len(R.PUNTI)}", (sx.x + 16, sx.y + 13), 12,
               T.DIM_2, bold=True)
        T.text(surf, f"prossima gara: {pista.gp}" if pista else "stagione finita",
               (sx.right - 16, sx.y + 13), 12, T.DIM, align="right", maxw=sx.w * 0.6)
        for v, q in self.posti:
            col = COLORI.get(v["tono"], T.ACCENT)
            if self.chiave != "soluzioni":
                P.citazione(surf, q.x, q.y, q.w, v["chi"], v["ruolo"], v["frase"], col)
                continue
            T.panel(surf, q, T.PANEL_2, radius=8, rilievo=False)
            pygame.draw.rect(surf, T.ACCENT, (q.x + 1, q.y + 9, 3, q.h - 18), border_radius=2)
            wf = q.w - 170
            T.text(surf, v["titolo"], (q.x + 15, q.y + 8), 14, T.TEXT, bold=True, maxw=wf - 20)
            chi = v["chi"] + (f"  \u00b7  {v['costo']:.1f} M$" if v["costo"] else "")
            T.text(surf, chi, (q.x + 15, q.y + 27), 12, T.DIM, maxw=wf - 20)
            y = q.y + 45
            y += T.paragraph(surf, v["frase"], (q.x + 15, y), 13, T.DIM, wf - 30)
            if not v["attiva"] and v["perche"]:
                T.text(surf, v["perche"], (q.x + 15, y + 1), 12, T.WARN, maxw=wf - 20)
        if not self.posti:
            T.paragraph(surf, "Questa settimana nessuno ha proposte nuove da portare al tavolo.",
                        (sx.x + 16, sx.y + 48), 13, T.DIM, sx.w - 32)
        # a destra: quello che si e' deciso oggi, e i verbali delle altre volte
        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        st = R.stato(gs, team)
        x, w, y = dx.x + 16, dx.w - 32, dx.y + 13
        T.text(surf, "DECISO OGGI", (x, y), 12, T.DIM_2, bold=True)
        T.text(surf, f"{len(st['prese'])} su {R.QUANTE}", (dx.right - 16, y), 12, T.DIM,
               align="right")
        y += 24
        if not st["prese"]:
            testo = ("Si possono approvare due soluzioni a riunione: il resto della settimana "
                     "qualcuno deve anche farle." if self.guida else
                     f"Decide {ruoli.capo(team)}. Tu ascolti, e dalla vista Squadra e accordo "
                     f"puoi dire la tua.")
            y += T.paragraph(surf, testo, (x, y), 13, T.DIM, w)
        for p in st["prese"]:
            y += T.paragraph(surf, p["titolo"], (x, y), 13, T.OK, w, bold=True) + 4
        y += 14
        T.text(surf, "I VERBALI", (x, y), 12, T.DIM_2, bold=True)
        y += 24
        vecchi = [v for v in st["verbali"]
                  if (v["gara"], v["stagione"]) != (gs.round, gs.season)]
        if not vecchi:
            T.paragraph(surf, "Qui restano le decisioni delle riunioni passate.", (x, y), 13,
                        T.DIM, w)
        for v in reversed(vecchi):
            alto = 20 + sum(len(T.wrap(p, 12, w)) for p in v["prese"]) * T.line_h(12) + 10
            if y + alto > dx.bottom - 10:
                break
            T.text(surf, f"{v['stagione']}, dopo {v['gara']} gare", (x, y), 12, T.TEXT, bold=True)
            y += 19
            for p in v["prese"]:
                y += T.paragraph(surf, p, (x, y), 12, T.DIM, w)
            y += 10

    # ---------------------------------------------------------- squadra e accordo
    def _build_squadra(self, r, y) -> None:
        cw = (r.w - 24) / 3
        self.ruoli = []
        for i, k in enumerate(("proprietario", "principal", "entrambi")):
            q = pygame.Rect(int(r.x + i * (cw + 12)), y, int(cw), 62)
            self._bottone(q, "", lambda k=k: self._ruolo(k), "invisible")
            self.ruoli.append((k, q))
        y += 74
        self.sx = pygame.Rect(r.x, y, int(r.w * 0.58), 560)
        self.dx = pygame.Rect(self.sx.right + 12, y, r.right - self.sx.right - 12, 560)
        self.fresca = self._fresca()
        q = self.fresca
        sx = self.sx
        if q:
            sx.h = self.dx.h = max(560, self._alto_decisione(q, sx.w - 32) + 122)
        self.y_azioni = sx.bottom - 118
        solo_p = ruoli.solo_proprietario(self.gs)
        if q and solo_p:
            attiva = not q["passate"]
            bw = (sx.w - 32 - 16) / 3
            if self.imporre:
                y0 = self.y_azioni + 22
                scelte = [k for k in tavolo.SCELTE if k != q["scelta"]]
                for i, k in enumerate(scelte):
                    self._bottone((sx.x + 16 + i * (bw + 8), y0, bw, 38),
                                  {"a": "Il primo", "b": "Il secondo", "misto": "Gruppo misto",
                                   "td": "Il dir. tecnico"}[k],
                                  lambda k=k: self._imponi(k), "danger")
                self._bottone((sx.x + 16, y0 + 46, bw, 32), "Lascia stare",
                              lambda: self._imporre(False), "ghost")
            else:
                y0 = self.y_azioni + 22
                if not q["presente"]:
                    self._bottone((sx.x + 16, y0, sx.w - 32, 38), "Entra in riunione",
                                  self._entra, "primary", attiva)
                    y0 += 46
                self._bottone((sx.x + 16, y0, bw, 36), "Chiedi spiegazioni", self._spiega,
                              "normal", not q["spiegato"])
                self._bottone((sx.x + 24 + bw, y0, bw, 36), "Metti piu' soldi", self._soldi,
                              "normal", attiva and not q["soldi"])
                self._bottone((sx.x + 32 + 2 * bw, y0, bw, 36), "Imponi la tua idea",
                              lambda: self._imporre(True), "danger", attiva)
        dx = self.dx
        bw = (dx.w - 40) / 2
        yb = dx.bottom - 50
        if solo_p:
            self.widgets.append(Toggle((dx.x + 16, yb - 42, dx.w - 32, 28),
                                       "Anche soldi e sede li gestiscono loro",
                                       self.gs.mandato, self._mandato))
            self._bottone((dx.x + 16, yb, bw, 36), "Parlagli", self._parla)
            self._bottone((dx.x + 24 + bw, yb, (bw - 6) / 2, 36), "Chiedi -",
                          lambda: self._obiettivo(1))
            self._bottone((dx.x + 30 + bw + (bw - 6) / 2, yb, (bw - 6) / 2, 36), "Chiedi +",
                          lambda: self._obiettivo(-1))
        elif ruoli.solo_principal(self.gs):
            self._bottone((dx.x + 16, yb, bw, 36), "Parlagli", self._parla)
            self._bottone((dx.x + 24 + bw, yb, bw, 36), "Chiedi un investimento", self._chiedi,
                          "primary")
        self.content_h = sx.bottom - r.y + 8

    def _fresca(self):
        st = tavolo.stato(self.team)
        voci = st["attese"] or st["storia"]
        return st["corrente"] or (voci[-1] if voci else None)

    def _ruolo(self, k) -> None:
        if k == self.gs.ruolo:
            return
        if {k, self.gs.ruolo} == {"proprietario", "entrambi"}:
            # fra questi due non si sceglie un'etichetta: si cambia chi guida
            self._cambia(2)
            return
        self.app.toast(ruoli.imposta(self.gs, k)[1])
        self.build()

    def _fatto(self, esito) -> None:
        ok, msg = esito
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "team")
        self.imporre = False
        self.build()

    def _entra(self) -> None:
        self.fresca["presente"] = True
        self.app.toast("Sei in riunione: adesso vedi come vanno davvero le cose fra loro.")
        self.build()

    def _spiega(self) -> None:
        q = self.fresca
        q["spiegato"] = True
        self.build()

    def _soldi(self) -> None:
        self._fatto(tavolo.metti_soldi(self.gs, self.team))

    def _imporre(self, v) -> None:
        self.imporre = v
        self.build()

    def _imponi(self, k) -> None:
        self._fatto(tavolo.imponi(self.gs, self.team, k))

    def _mandato(self, v) -> None:
        self.gs.mandato = bool(v)
        self.app.toast("Ci pensano il team principal e i responsabili: tu puoi sempre metterci "
                       "mano." if v else "Sponsor, sede, organico e programmi li decidi tu.")

    def _parla(self) -> None:
        self._fatto(ruoli.parla(self.gs))

    def _obiettivo(self, verso) -> None:
        self._fatto(ruoli.sposta_obiettivo(self.gs, verso))

    def _chiedi(self) -> None:
        self._fatto(ruoli.chiedi_struttura(self.gs, self._struttura()))

    def _struttura(self) -> str:
        from ...core import facilities
        pronte = [k for k in facilities.priorities(self.team)
                  if self.team.facilities.get(k, 60.0) < 99]
        return pronte[0] if pronte else "factory"

    def _draw_squadra(self, surf) -> None:
        gs = self.gs
        mouse = pygame.mouse.get_pos()
        for k, q in self.ruoli:
            mio = k == gs.ruolo
            T.panel(surf, q, T.PANEL_2 if mio or q.collidepoint(mouse) else T.PANEL, radius=10,
                    border=T.ACCENT if mio else T.LINE)
            T.text(surf, ruoli.nome(k), (q.x + 16, q.y + 9), 16, T.TEXT if mio else T.DIM,
                   bold=True, maxw=q.w - 120)
            T.text(surf, ruoli.RUOLI[k][1], (q.x + 16, q.y + 34), 12, T.DIM, maxw=q.w - 28)
            if mio:
                P.etichette(surf, q.right - 14 - T.width("il tuo ruolo", 11, True) - 18,
                            q.y + 9, [("il tuo ruolo", T.ACCENT)])
        self._decisione(surf)
        self._squadra(surf)

    def _decisione(self, surf) -> None:
        sx, q, team, gs = self.sx, self.fresca, self.team, self.gs
        T.panel(surf, sx, T.PANEL, radius=10, border=T.LINE)
        x, w = sx.x + 16, sx.w - 32
        solo_p = ruoli.solo_proprietario(gs)
        T.text(surf, "L'ULTIMA QUESTIONE SUL TAVOLO", (x, sx.y + 13), 12, T.DIM_2, bold=True)
        if q is None:
            T.paragraph(surf, "Non e' ancora arrivato niente sul tavolo tecnico. Le questioni "
                              "fra reparti nascono durante la stagione, di solito il lunedi' "
                              "dopo una gara.", (x, sx.y + 40), 13, T.DIM, w)
            return
        if solo_p:
            T.text(surf, "sei presente" if q["presente"] else "te la raccontano",
                   (sx.right - 16, sx.y + 13), 12, T.OK if q["presente"] else T.WARN,
                   align="right")
        m = tavolo.meta(q)
        T.text(surf, m["titolo"], (x, sx.y + 34), 18, T.TEXT, bold=True, maxw=w)
        y = sx.y + 68
        for lato, col in (("a", P.MOTORE), ("b", P.TELAIO)):
            s = tavolo.persona(team, q, lato)
            chi = intesa.NOMI_RUOLO.get(s.role, "") if s else ""
            y += P.citazione(surf, x, y, w, q[f"nome_{lato}"], chi, m["v" + lato], col) + 8
        if not q["scelta"]:
            T.paragraph(surf, "Aspettano te: la decisione si prende al tavolo tecnico.",
                        (x, y + 6), 13, T.WARN, w)
            return
        lab = 110
        righe = self._righe(q, w)
        alto = self._alto_box(righe)
        r = pygame.Rect(x, y, w, alto)
        T.panel(surf, r, T.PANEL_2, radius=9, border=T.ACCENT, rilievo=False)
        firma = {"tu": "HAI DECISO TU", "proprietario": "HAI IMPOSTO TU"}.get(
            q["chi"], f"HA DECISO {q['chi'].upper()}")
        T.text(surf, firma, (r.x + 15, r.y + 9), 12, T.ACCENT, bold=True, maxw=w - 30)
        T.text(surf, tavolo.etichetta(q, q["scelta"]), (r.x + 15, r.y + 28), 16, T.TEXT,
               bold=True, maxw=w - 30)
        yy = r.y + 56
        for a, b in righe:
            T.text(surf, a, (r.x + 15, yy), 13, T.DIM)
            for t in b:
                T.text(surf, t, (r.x + 15 + lab, yy), 13, T.TEXT)
                yy += T.line_h(13)
            yy += 7
        if solo_p:
            T.text(surf, "SCEGLI TU, AL POSTO SUO" if self.imporre else "COSA PUOI FARE TU",
                   (x, self.y_azioni), 12, T.BAD if self.imporre else T.DIM_2, bold=True)

    def _righe(self, q, w) -> list:
        """La decisione voce per voce, con le righe gia' mandate a capo."""
        team = self.team
        voci = [("Perche'", q["perche"] or "l'hai deciso tu")]
        p = tavolo.previsione(team, q, q["scelta"])
        voci.append(("Cosa rischia", {
            "misto": "un banco occupato e gente tolta ad altri lavori",
            "td": "che nessuno dei due la senta come una decisione sua"}.get(
                q["scelta"], f"{q['nome_' + (p['offeso'] or 'b')]} ci e' rimasto male")))
        voci.append(("Cosa promette", self._promessa(q, p)))
        chi = {"proprietario": "tu: l'hai imposta", "tu": "tu"}.get(
            q["chi"], f"{ruoli.capo(team)}: se non arriva, pesa su di lui")
        voci.append(("Chi risponde", chi))
        if q["esito"] is not None:
            e = q["esito"]
            voci.append(("Com'e' andata", "e' stata la scelta giusta" if e > 0.12 else
                         "era la strada sbagliata" if e < -0.12 else "non ha cambiato niente"))
        return [(a, T.wrap(b, 13, w - 140)) for a, b in voci]

    @staticmethod
    def _alto_box(righe) -> int:
        return 62 + sum(len(b) * T.line_h(13) + 7 for _a, b in righe)

    def _alto_decisione(self, q, w) -> int:
        """Da dove comincia lo spazio sotto alla decisione."""
        m = tavolo.meta(q)
        y = 68 + sum(P.altezza_citazione(f'"{m[k]}"', w) + 8 for k in ("va", "vb"))
        return y + (self._alto_box(self._righe(q, w)) if q["scelta"] else 40) + 16

    def _promessa(self, q, p) -> str:
        """Quello che il team principal dice di aspettarsi. Senza chiedere, lo
        dice come gli conviene; a chi chiede, dice i numeri."""
        s = p["resa"]
        if ruoli.solo_proprietario(self.gs) and not q["spiegato"]:
            return "che andra' bene. Per sapere quanto ci crede, chiediglielo"
        return (f"i dati la danno {s * 100:+.0f} su 100, "
                + ("e ci crede davvero" if s > 0.35 else
                   "ma ammette che e' una scommessa" if s > 0 else
                   "e lo sa anche lui che va contro i numeri"))

    def _squadra(self, surf) -> None:
        dx, gs, team = self.dx, self.gs, self.team
        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        x, w, y = dx.x + 16, dx.w - 32, dx.y + 13
        solo_p = ruoli.solo_proprietario(gs)
        T.text(surf, "COME LAVORA LA SQUADRA", (x, y), 12, T.DIM_2, bold=True)
        if solo_p:
            vero = ruoli.presente(gs)
            T.text(surf, "visto da te" if vero else "come te la racconta lui", (dx.right - 16, y),
                   12, T.OK if vero else T.WARN, align="right")
        y += 23
        coppie = sorted(intesa.coppie(team), key=lambda c: -c[3])[:4]
        for a, b, v, _p in coppie:
            v = ruoli.raccontata(gs, v)
            col = P.colore_intesa(v)
            T.text(surf, f"{intesa.NOMI_RUOLO[a.role]} e {intesa.NOMI_RUOLO[b.role].lower()}",
                   (x, y), 13, T.TEXT, maxw=w * 0.62)
            T.text(surf, intesa.parola(v), (dx.right - 16, y), 13, col, bold=True, align="right")
            T.bar(surf, (x, y + 20, w, 6), v, 100, col)
            y += 35
        y += 3
        pygame.draw.line(surf, T.LINE, (x, y), (dx.right - 16, y))
        y += 10
        T.text(surf, "I TECNICI LAVORANO AL MASSIMO?", (x, y), 12, T.DIM_2, bold=True)
        y += 22
        for nome, q, parole in ruoli.al_massimo(gs, team):
            if nome == "Intesa":
                continue
            y += P.riga(surf, dx, y, nome, parole,
                        T.OK if q > 0.62 else T.WARN if q > 0.40 else T.BAD)
        pygame.draw.line(surf, T.LINE, (x, y + 2), (dx.right - 16, y + 2))
        y += 12
        bene, tot = tavolo.riuscite(team)
        if gs.ruolo == "entrambi":
            T.text(surf, "RISPONDI TU DI TUTTO", (x, y), 12, T.DIM_2, bold=True)
            y += 22
            y += P.riga(surf, dx, y, "Decisioni riuscite", f"{bene} su {tot}")
            T.paragraph(surf, "Non hai un capo e non hai un parafulmine: se finiscono i soldi, "
                              "finisce la squadra.", (x, y + 4), 12, T.DIM, w)
            return
        a = ruoli.accordo(gs)
        T.text(surf, f"IL TUO ACCORDO CON {ruoli.capo(team).upper()}" if solo_p else
               "IL TUO ACCORDO COL PROPRIETARIO", (x, y), 12, T.DIM_2, bold=True, maxw=w)
        y += 22
        posto = gs.position_of(team.id)
        y += P.riga(surf, dx, y, "Obiettivo", ruoli.frase_obiettivo(a["obiettivo"]))
        y += P.riga(surf, dx, y, "Adesso", f"{posto}o, con {team.points:.0f} punti",
                    T.OK if posto <= a["obiettivo"] else T.WARN)
        f = a["fiducia"]
        y += P.riga(surf, dx, y, "La tua fiducia" if solo_p else "La sua fiducia",
                    f"{f:.0f} su 100", T.OK if f > 58 else T.WARN if f > ruoli.AVVISO else T.BAD)
        y += P.riga(surf, dx, y, "Decisioni riuscite", f"{bene} su {tot}")
        if ruoli.solo_principal(gs):
            T.text(surf, f"Chiederesti: {C.FACILITIES[self._struttura()]['label'].lower()}",
                   (x, dx.bottom - 70), 12, T.DIM, maxw=w)

    def draw(self, surf) -> None:
        (self._draw_tecnica, self._draw_squadra, self._draw_guida)[self.vista](surf)
        super().draw(surf)
