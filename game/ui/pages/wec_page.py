"""Pagina Endurance: il terzo campionato, e il piu' caro.

Quello che si guarda qui non e' la Formula E con altri nomi. Li' c'e' un tetto
di spesa che protegge anche chi va piano; qui non c'e' niente che protegga
nessuno. Si sceglie una classe - Hypercar o LMGT3 - si mette dentro la gente
che si vuole, e si scopre a dicembre se il conto torna.

E c'e' una cosa che gli altri due campionati non hanno: quello che si impara
qui torna dentro alla monoposto di Formula 1. Non velocita': roba che dura.
"""
from __future__ import annotations

import pygame

from ...core import omologa, titoli, wec as WEC
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Slider, card


# Il testo dell'invito: serve a scriverlo e, prima, a misurarlo.
INVITO = ("L'endurance non ha un tetto di spesa: ha un mercato, e i numeri "
          "sono grossi in tutte e due le direzioni. Un programma Hypercar "
          "che vince Le Mans firma contratti che ripagano i quaranta "
          "milioni e avanza; uno che arriva quinto di classe li brucia "
          "tutti. In LMGT3 si rischia un quinto e si impara la meta'.")
NOTA_CLASSIFICA = ("Le gare lunghe - Le Mans, il Bahrain, il Qatar - pagano una "
                   "volta e mezza, ed e' li' che il mondiale si decide. Le "
                   "ventiquattro ore contano il triplo in affidabilita': una "
                   "macchina fragile non le finisce.")


class WecPage(Page):
    # Quanto deve essere alto il pannello del programma perche' le voci di spesa
    # non finiscano sotto il pulsante di chiusura: manopole, spese, totale,
    # sponsor e quello che torna in Formula 1 arrivano a 443 dall'alto, il
    # pulsante ne prende 58 dal basso. Era alto quanto la finestra e basta, e a
    # 1180x680 ne aveva 378
    ALTO_PROGRAMMA = 514
    RIGA_CLASSIFICA = 24

    def __init__(self, shell):
        super().__init__(shell)
        self.classe = "lmgt3"
        self.tipo, self.telaio = "lmh", omologa.TELAI[0]

    # ------------------------------------------------------------ costruzione
    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.left = pygame.Rect(r.x, r.y + 92, r.w * 0.50, r.h - 92)
        self.right = pygame.Rect(r.x + r.w * 0.52, r.y + 92, r.w * 0.48 - 4, r.h - 92)
        # i due pannelli sono alti quanto la finestra, e di piu' quando quello
        # che ci va dentro non ci sta: allora la pagina scorre
        alto = max(self.left.h, self._alto_sinistra(), self._alto_destra())
        self.left.h = self.right.h = alto
        team = self.team
        if not WEC.ha(team):
            q = self._invito_quote()
            larg = (self.left.w - 44) / 2
            for i, cl in enumerate(WEC.classi()):
                b = Button((self.left.x + 16 + i * (larg + 12), q["classi"],
                            larg, 30), WEC.scheda(cl).get("nome", cl).upper(),
                           (lambda k=cl: self.scegli(k)), "tab")
                b.active = (self.classe == cl)
                self.widgets.append(b)
            if self.classe == "hypercar":
                for i, (k, v) in enumerate(omologa.TIPI.items()):
                    b = Button((self.left.x + 16 + i * (larg + 12), q["tipo"], larg, 28), v[0],
                               (lambda k=k: self.scegli_tipo(k)), "tab")
                    b.active = self.tipo == k
                    self.widgets.append(b)
                if self.tipo == "lmdh":
                    lt = (self.left.w - 32 - 18) / 4
                    for i, k in enumerate(omologa.TELAI):
                        b = Button((self.left.x + 16 + i * (lt + 6), q["telaio"], lt, 28), k,
                                   (lambda k=k: self.scegli_tipo("lmdh", k)), "tab")
                        b.active = self.telaio == k
                        self.widgets.append(b)
            b = Button((self.left.x + 16, q["iscrivi"], self.left.w - 32, 44),
                       f"ISCRIVI LA SQUADRA ({WEC.costo_ingresso(team, self.classe):.0f} M$)",
                       self.apri, "primary")
            b.enabled = WEC.puo_aprire(self.gs, team, self.classe)[0]
            self.widgets.append(b)
            return
        self.slider = Slider((self.left.x + 16, self.left.y + 150, self.left.w - 32, 34),
                             "Ingegneri del programma",
                             value=WEC.ingegneri(team), lo=WEC.ingegneri_minimi(team),
                             hi=WEC.ingegneri_massimi(team), step=1, fmt="{:.0f}",
                             on_change=self.set_ingegneri)
        self.widgets.append(self.slider)
        massimo_dev = WEC.dev_budget_massimo(team)
        self.slider_dev = Slider((self.left.x + 16, self.left.y + 192, self.left.w - 32, 34),
                                 "Budget sviluppo a gara", value=WEC.dev_budget(team),
                                 lo=0.0, hi=max(0.1, massimo_dev), step=0.1,
                                 fmt="{:.1f} M$", on_change=self.set_dev_budget)
        self.widgets.append(self.slider_dev)
        self.widgets.append(Button((self.left.x + 16, self.left.bottom - 58,
                                    self.left.w - 32, 40),
                                   "Chiudi il programma", self.chiudi, "danger"))

    # ------------------------------------------------------------------ misure
    def _invito_quote(self) -> dict:
        """Dove cade ogni pezzo dell'invito, misurato sul testo vero.

        A quote fisse la nota della classe - tre righe a 1180 - arrivava fino
        ai pulsanti delle classi. Le stesse quote servono a build() per i
        comandi e a draw() per le scritte.
        """
        c = self.left
        larga = c.w - 32
        y = c.y + 44 + len(T.wrap(INVITO, 13, larga)) * T.line_h(13) + 16
        q = {"nome": y}
        y += 20
        q["nota"] = y
        nota = WEC.scheda(self.classe).get("nota", "")
        y += len(T.wrap(nota, 12, larga)) * T.line_h(12) + 14
        q["classi"] = y
        y += 30 + 12
        if self.classe == "hypercar":
            q["tipo"] = y
            y += 28 + 8
            q["telaio"] = y
            y += 28 + 12 if self.tipo == "lmdh" else 0
            q["nota_tipo"] = y
            y += len(T.wrap(self._nota_tipo(), 12, larga)) * T.line_h(12) + 12
        q["iscrivi"] = y
        y += 44 + 14
        q["perche"] = y
        _ok, perche = WEC.puo_aprire(self.gs, self.team, self.classe)
        q["fondo"] = y + len(T.wrap(perche, 13, larga)) * T.line_h(13) + 16
        return q

    def _nota_tipo(self) -> str:
        if self.tipo == "lmh":
            return ("Una LMH e' tutta nostra, telaio e ibrido compresi: vale di piu', "
                    "e si paga per intero.")
        return (f"Una LMDh parte dal telaio di un fornitore e dall'ibrido uguale per tutti: "
                f"la gestione costa il {(1 - omologa.SCONTO_LMDH) * 100:.0f}% in meno e si "
                "rompe un po' meno, ma il tetto e' piu' basso.")

    def _alto_sinistra(self) -> int:
        if not WEC.ha(self.team):
            return self._invito_quote()["fondo"] - self.left.y
        return self.ALTO_PROGRAMMA

    def _alto_destra(self) -> int:
        larga = self.right.w - 32
        if WEC.ha(self.team):
            n = len(WEC.classifica(self.gs, WEC.classe(self.team)))
            return (44 + n * self.RIGA_CLASSIFICA + 12
                    + len(T.wrap(NOTA_CLASSIFICA, 12, larga)) * T.line_h(12) + 14)
        y = 44
        for _cl in WEC.classi():
            y += 20 + 4 * 18 + 10
        nota = str((WEC.corrente().get("resa", {}) or {}).get("_nota", ""))
        return y + 28 + len(T.wrap(nota, 12, larga)) * T.line_h(12) + 14

    # ------------------------------------------------------------------ azioni
    def scegli(self, cl: str) -> None:
        self.classe = cl
        self.shell.build()

    def scegli_tipo(self, tipo: str, telaio: str = "") -> None:
        self.tipo, self.telaio = tipo, telaio or self.telaio
        self.shell.build()

    def apri(self) -> None:
        nome = f"{self.team.short} Endurance"
        self.app.toast(WEC.apri(self.gs, self.team, nome, self.classe,
                                *((self.tipo, self.telaio if self.tipo == "lmdh" else "")
                                  if self.classe == "hypercar" else ())))
        self.shell.build()

    def set_ingegneri(self, v: float) -> None:
        self.team.wec_ingegneri = int(round(v))

    def set_dev_budget(self, v: float) -> None:
        self.team.wec_dev_budget = round(float(v), 2)

    def chiudi(self) -> None:
        self.app.toast(WEC.chiudi(self.gs, self.team))
        self.shell.build()

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        r = self.rect
        T.text(surf, "MONDIALE ENDURANCE", (r.x + 4, r.y + 4), 22, T.TEXT, bold=True)
        reg = WEC.corrente()
        T.text(surf, f"{reg.get('etichetta','')} - {reg.get('gare',0)} gare, "
                     f"da sei a ventiquattro ore",
               (r.x + 4, r.y + 34), 13, T.DIM)
        T.text(surf, "Qui non si vince col giro secco: si vince arrivando. "
                     "E quello che si impara torna dentro alla monoposto.",
               (r.x + 4, r.y + 56), 12, T.DIM_2, maxw=r.w - 20)
        if WEC.ha(self.team):
            self._programma(surf, self.left)
            self._classifica(surf, self.right)
        else:
            self._invito(surf, self.left)
            self._classi(surf, self.right)
        self.content_h = max(self.left.bottom, self.right.bottom) - r.y + 12
        # e i comandi sopra a tutto: senza questa riga la pagina si
        # disegnava intera ma cursori e pulsanti restavano invisibili
        super().draw(surf)

    def _invito(self, surf, c) -> None:
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "NON SIAMO ISCRITTI", (c.x + 16, c.y + 14), 15, T.TEXT, bold=True)
        T.paragraph(surf, INVITO, (c.x + 16, c.y + 44), 13, T.DIM, maxw=c.w - 32)
        s = WEC.scheda(self.classe)
        ok, perche = WEC.puo_aprire(self.gs, self.team, self.classe)
        q = self._invito_quote()
        T.text(surf, s.get("nome", "").upper(), (c.x + 16, q["nome"]), 14, T.ACCENT,
               bold=True)
        T.paragraph(surf, s.get("nota", ""), (c.x + 16, q["nota"]), 12, T.DIM,
                    maxw=c.w - 32)
        if self.classe == "hypercar":
            T.paragraph(surf, self._nota_tipo(), (c.x + 16, q["nota_tipo"]), 12, T.DIM,
                        maxw=c.w - 32)
        T.paragraph(surf, perche, (c.x + 16, q["perche"]), 13, T.OK if ok else T.BAD,
                    maxw=c.w - 32)

    def _classi(self, surf, c) -> None:
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "LE DUE CLASSI", (c.x + 16, c.y + 12), 14, T.TEXT, bold=True)
        y = c.y + 44
        for cl, s in WEC.classi().items():
            T.text(surf, s.get("nome", cl), (c.x + 16, y), 14, T.ACCENT, bold=True)
            y += 20
            for eti, val in (
                    ("Ingresso", f"{float(s.get('ingresso_meur', 0)) * WEC.cambio():.1f} M$"),
                    ("Gestione a stagione",
                     f"{float(s.get('gestione_meur', 0)) * WEC.cambio():.0f} M$ "
                     f"piu' gli ingegneri"),
                    ("Ingegneri", f"da {(s.get('ingegneri') or [0, 0])[0]} "
                                  f"a {(s.get('ingegneri') or [0, 0])[1]}"),
                    ("In pista", f"{s.get('vetture', 0)} vetture, "
                                 f"{s.get('costruttori', 0)} marchi")):
                T.text(surf, eti, (c.x + 24, y), 12, T.DIM_2)
                T.text(surf, str(val), (c.right - 16, y), 12, T.TEXT, align="right")
                y += 18
            y += 10
        # e cosa lascia alla Formula 1, che e' il motivo vero per farlo
        r = WEC.corrente().get("resa", {}) or {}
        T.text(surf, "COSA TORNA IN FORMULA 1", (c.x + 16, y + 8), 12, T.GOLD,
               bold=True)
        T.paragraph(surf, str(r.get("_nota", "")), (c.x + 16, y + 28), 12, T.DIM,
                    maxw=c.w - 32)

    def _programma(self, surf, c) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        s = WEC.scheda(WEC.classe(team))
        T.text(surf, titoli.nome(gs, team, "wec").upper(), (c.x + 16, c.y + 12), 16, T.TEXT, bold=True)
        T.text(surf, f"classe {s.get('nome', '')}", (c.x + 16, c.y + 34), 12, T.DIM_2)
        if getattr(team, "wec_lemans", 0):
            T.text(surf, "CAMPIONI A LE MANS", (c.right - 16, c.y + 14), 13, T.GOLD,
                   bold=True, align="right")
        larg = (c.w - 44) / 3
        card(surf, (c.x + 16, c.y + 56, larg, 62), "PROGRAMMA",
             f"{WEC.livello(team):.0f}", f"tetto {WEC.muro(gs, team):.0f}")
        pos = int(getattr(team, "wec_posizione", 0) or 0)
        card(surf, (c.x + 28 + larg, c.y + 56, larg, 62), "MONDIALE",
             f"{pos}o" if pos else "-", f"{getattr(team, 'wec_punti', 0):.0f} punti")
        conto = WEC.bilancio(gs, team)
        card(surf, (c.x + 40 + 2 * larg, c.y + 56, larg, 62), "BILANCIO",
             f"{conto:+.1f}", "M$ a stagione", colour=T.OK if conto >= 0 else T.BAD)
        y = c.y + 236
        T.text(surf, "Qui non c'e' un tetto che fermi il conto: si puo' spendere "
                     "quanto si vuole, e si puo' fallire.",
               (c.x + 16, y), 12, T.DIM_2, maxw=c.w - 32)
        y += 28
        costo = WEC.costo_stagione(gs, team)
        gare = int(WEC.corrente().get("gare", 8))
        for eti, val in (
                ("Struttura, trasferte, equipaggi",
                 float(s.get("gestione_meur", 0)) * WEC.cambio()
                 * omologa.sconto(gs, team)),
                (f"Ingegneri ({WEC.ingegneri(team)})",
                 WEC.ingegneri(team) * float(s.get("costo_ingegnere_meur", 0.08))
                 * WEC.cambio()),
                (f"Sviluppo ({WEC.dev_budget(team):.1f} M$ a gara)",
                 WEC.dev_budget(team) * gare)):
            T.text(surf, eti, (c.x + 16, y), 12, T.DIM)
            T.text(surf, f"{val:.1f} M$", (c.right - 16, y), 12, T.DIM, mono=True,
                   align="right")
            y += 19
        T.text(surf, "Totale", (c.x + 16, y + 4), 13, T.TEXT, bold=True)
        T.text(surf, f"{costo:.1f} M$", (c.right - 16, y + 4), 13, T.TEXT, mono=True,
               align="right", bold=True)
        y += 30
        T.text(surf, f"Sponsor e montepremi: {WEC.entrate(gs, team):.1f} M$",
               (c.x + 16, y), 12, T.OK)
        y += 20
        imparato = WEC.resa(gs, team)
        if imparato:
            T.text(surf, "COSA PORTIAMO IN FORMULA 1", (c.x + 16, y), 11, T.GOLD,
                   bold=True)
            y += 18
            for eti, chiave in (("Affidabilita'", "affidabilita"),
                                ("Efficienza", "efficienza"),
                                ("Squadra ai box", "meccanici")):
                T.text(surf, eti, (c.x + 16, y), 12, T.DIM_2)
                T.text(surf, f"+{imparato.get(chiave, 0):.2f} a stagione",
                       (c.right - 16, y), 12, T.ACCENT, mono=True, align="right")
                y += 18

    def _classifica(self, surf, c) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        cl = WEC.classe(team)
        T.text(surf, f"MONDIALE {WEC.scheda(cl).get('nome', '').upper()}",
               (c.x + 16, c.y + 12), 14, T.TEXT, bold=True)
        st = WEC.stato(gs)
        T.text(surf, f"{st.get('round', 0)} gare su {WEC.corrente().get('gare', 8)}",
               (c.right - 16, c.y + 14), 12, T.DIM_2, align="right")
        righe = WEC.classifica(gs, cl)
        y = c.y + 44
        rh = self.RIGA_CLASSIFICA
        for i, (r, punti, vitt) in enumerate(righe, 1):
            mio = r.get("team_id") == team.id
            if mio:
                T.panel(surf, (c.x + 8, y - 1, c.w - 16, rh - 1), T.PANEL_3, radius=4)
            col = T.TEXT if mio else T.DIM
            T.text(surf, str(i), (c.x + 34, y), 12, T.GOLD if i <= 3 else T.DIM_2,
                   align="right")
            T.text(surf, r["nome"], (c.x + 44, y), 13, col, bold=mio, maxw=c.w - 140)
            if vitt:
                T.text(surf, f"{vitt}v", (c.right - 74, y), 11, T.GOLD, mono=True,
                       align="right")
            T.text(surf, f"{punti:.0f}", (c.right - 16, y), 12, col, mono=True,
                   align="right", bold=mio)
            y += rh
        # in fondo al pannello, alta quanto e' davvero: a 72 pixel fissi dal
        # fondo una quarta riga sarebbe uscita dal pannello
        alta = len(T.wrap(NOTA_CLASSIFICA, 12, c.w - 32)) * T.line_h(12)
        T.paragraph(surf, NOTA_CLASSIFICA, (c.x + 16, c.bottom - 14 - alta), 12,
                    T.DIM_2, maxw=c.w - 32)
