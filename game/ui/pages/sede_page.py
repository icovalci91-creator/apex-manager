"""Sede e tecnologie: il plastico della fabbrica, e quello che c'e' dentro.

Si gira attorno alla sede, si sceglie un edificio e si apre il suo albero: cosa
c'e' gia', cosa si puo' mettere, cosa cambia e quanto ferma. L'elenco di prima,
col confronto con la griglia, sta nella seconda vista.
"""
from __future__ import annotations

import pygame

from ... import config as C
from ...core import economy, facilities, ruoli
from ...core import tecnologie as X
from .. import officina3d, sede3d
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Tabs
from . import persone as P
from .riquadro3d import Riquadro3D
from .world_pages import FacilitiesPage

VISTE = ("La sede", "Elenco e griglia")
NODO = 50
SALTO = 20


class SedePage(Riquadro3D, FacilitiesPage):

    def __init__(self, shell):
        super().__init__(shell)
        self.vista = 0
        self.fac = "windtunnel"
        self.tec = ""
        self.prepara_3d()
        self.angolo = 62.0
        self._ancore = {}

    # ------------------------------------------------------------ costruzione
    def _corpo(self) -> pygame.Rect:
        r = self.rect
        return pygame.Rect(r.x, r.y + 48, r.w, r.h - 48)

    def build(self) -> None:
        r = self.rect
        self.riq3d = pygame.Rect(0, 0, 0, 0)
        if self.vista == 1:
            super().build()
            self._scelta_vista(r)
            return
        self.widgets = []
        self._scelta_vista(r)
        y = r.y + 48
        alto = max(340, min(500, self.view.h - 150))
        self.riq3d = pygame.Rect(r.x, y, int(r.w * 0.60), alto)
        self.dx = pygame.Rect(self.riq3d.right + 12, y, r.right - self.riq3d.right - 12, 100)
        # gli edifici si scelgono anche da qui: chi non ha il 3D usa questi
        w = (self.riq3d.w - 24) / 5
        for i, (k, meta) in enumerate(C.FACILITIES.items()):
            b = self._bottone((r.x + (i % 5) * (w + 6), self.riq3d.bottom + 10 + (i // 5) * 32,
                               w, 28), meta["label"], lambda k=k: self._scegli(k), "tab")
            b.active = k == self.fac
        self.lavori = pygame.Rect(r.x, self.riq3d.bottom + 82, self.riq3d.w, 118)
        self._build_struttura()
        fondo = max(self.lavori.bottom, self.dx.bottom)
        self.dx.h = fondo - self.dx.y
        self.lavori.h = fondo - self.lavori.y
        self.content_h = fondo - r.y + 8

    def _scelta_vista(self, r) -> None:
        tabs = Tabs((r.x, r.y, 360, 36), list(VISTE), None, 178)
        tabs.index = self.vista
        for i, b in enumerate(tabs.buttons):
            b.active = i == self.vista
        tabs.on_change = self._cambia_vista
        self.widgets.append(tabs)

    def _bottone(self, rect, testo, fa, stile="normal", attivo=True):
        b = Button(rect, testo, fa, stile)
        b.enabled = attivo
        self.widgets.append(b)
        return b

    def _livelli_albero(self) -> list:
        """Le tecnologie di questa struttura, una lista per gradino."""
        mie = X.di_struttura(self.team, self.fac)
        prof = {}
        for k in mie:                       # in TEC chi serve viene sempre prima
            prof[k] = 1 + max((prof[s] for s in X.TEC[k]["serve"] if s in prof), default=-1)
        righe = [[] for _ in range(max(prof.values(), default=0) + 1)]
        for k in mie:
            righe[prof[k]].append(k)
        return righe

    def _build_struttura(self) -> None:
        gs, team, dx, k = self.gs, self.team, self.dx, self.fac
        x, w = dx.x + 16, dx.w - 32
        costruita = facilities.is_built(team, k)
        lvl = float(team.facilities.get(k, 60.0))
        cant = X.cantiere_in(team, k)
        y = dx.y + 98
        self._bottone((x, y, w, 36), self._testo_livello(lvl, costruita, cant),
                      lambda: self.upgrade(self.fac), "normal", not cant and lvl < 99)
        y += 58
        self.y_albero = y
        self.nodi = {}
        if not costruita:
            dx.h = y + 40 - dx.y
            return
        righe = self._livelli_albero()
        for riga in righe:
            n = len(riga)
            larga = min(260, (w - 12 * (n - 1)) / n)
            x0 = dx.x + (dx.w - larga * n - 12 * (n - 1)) / 2
            for i, t in enumerate(riga):
                q = pygame.Rect(int(x0 + i * (larga + 12)), int(y), int(larga), NODO)
                self.nodi[t] = q
                self._bottone(q, "", lambda t=t: self._scegli_tec(t), "invisible").libero = True
            y += NODO + SALTO
        if self.tec not in self.nodi:
            self.tec = self._primo(righe)
        self.scheda = pygame.Rect(x, y, w, self._alta_scheda(w))
        ok, _why = X.puo_comprare(gs, team, self.tec)
        self._bottone((self.scheda.x + 14, self.scheda.bottom - 48, w - 28, 36),
                      self._testo_compra(), self._compra, "primary", ok)
        dx.h = self.scheda.bottom + 14 - dx.y

    def _primo(self, righe) -> str:
        """Quella da mostrare aprendo: la prima che si puo' prendere, o l'ultima."""
        mie = X.possedute(self.team)
        tutte = [t for riga in righe for t in riga]
        libere = [t for t in tutte if t not in mie]
        pronte = [t for t in libere if X.puo_comprare(self.gs, self.team, t)[0]]
        return (pronte or libere or tutte)[0]

    def _testo_livello(self, lvl, costruita, cant) -> str:
        if cant:
            return "Cantiere in corso"
        if not costruita:
            return f"Costruiscila: {facilities.build_cost(self.fac):.0f} M$"
        if lvl >= 99:
            return "Al massimo"
        prezzo = facilities.cost(lvl, C.FACILITIES[self.fac]["cost"])
        return f"Alza il livello: +{facilities.gain(lvl):.1f} per {prezzo:.1f} M$"

    def _testo_compra(self) -> str:
        mie = X.possedute(self.team)
        if self.tec in mie:
            if X.TEC[self.tec]["costo"] == 0.0 or mie[self.tec] <= X.NUOVA:
                return "Gia' in casa"
            return f"Rimettila a nuovo: {X.prezzo(self.team, self.tec):.1f} M$"
        return f"Metti in cantiere: {X.prezzo(self.team, self.tec):.1f} M$"

    def _righe_scheda(self) -> list:
        gs, team, t = self.gs, self.team, self.tec
        m, mie = X.TEC[t], X.possedute(team)
        righe = [("Cosa cambia", x, T.OK) for x in X.descrivi(t)] or [
            ("Cosa cambia", "e' la base: apre tutto il resto", T.DIM)]
        if m["costo"] == 0.0:
            return righe
        if t in mie:
            f = X.freschezza(team, t)
            righe.append(("Rende ancora", f"{f * 100:.0f}% di quando era nuova",
                          T.OK if f > 0.8 else T.WARN))
        else:
            righe.append(("Quanto ci vuole", "subito, nella sosta invernale" if X.d_inverno(gs)
                          else f"{m['gare']} gare", T.TEXT))
            if not X.d_inverno(gs):
                righe.append(("Intanto", "la struttura rende il "
                              f"{(1 - X.CHIUSA) * 100:.0f}% in meno", T.WARN))
        q = X.mani(team, t)
        if q < 0.99:
            righe.append(("Chi la usa", f"manca gente: rende il {q * 100:.0f}%", T.WARN))
        return righe

    def _alta_scheda(self, w) -> int:
        m = X.TEC[self.tec]
        finto = pygame.Rect(0, 0, w, 10)
        alto = 40 + len(T.wrap(m["desc"], 13, w - 28)) * T.line_h(13) + 10
        for a, b, _c in self._righe_scheda():
            spazio = finto.w - 32 - T.width(a, 13) - 14
            alto += 25 if T.width(b, 13, True) <= spazio else 25 + 17 * len(
                T.wrap(b, 13, finto.w - 32, True))
        why = X.puo_comprare(self.gs, self.team, self.tec)[1]
        if why:
            alto += len(T.wrap(why, 12, w - 28)) * T.line_h(12) + 4
        return alto + 58

    # ------------------------------------------------------------------ azioni
    def _cambia_vista(self, i) -> None:
        self.vista = i
        self.scroll = 0.0
        self.layout(self.view)

    def _scegli(self, k) -> None:
        self.fac, self.tec = k, ""
        self.layout(self.view)

    def _scegli_tec(self, t) -> None:
        self.tec = t
        self.build()

    def upgrade(self, key: str) -> None:
        super().upgrade(key)
        self.layout(self.view)

    def _compra(self) -> None:
        ok, msg = X.compra(self.gs, self.team, self.tec)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "team")
        self.layout(self.view)

    def _tocca(self, pos) -> None:
        vicini = [((x - pos[0]) ** 2 + (y - pos[1]) ** 2, k)
                  for k, (x, y) in self._ancore.items()]
        if vicini and min(vicini)[0] < 80 ** 2:
            self._scegli(min(vicini)[1])

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        if self.vista == 1:
            self.in_lavorazione = False
            super().draw(surf)
            return
        team, q = self.team, self.riq3d
        livelli = {k: round(float(v)) for k, v in team.facilities.items()}
        tecno = set(X.possedute(team))
        cant = {c["fac"] for c in X.cantieri(team)}
        chiave = ("sede", team.id, self.fac, tuple(sorted(livelli.items())),
                  tuple(sorted(tecno)), tuple(sorted(cant)))
        fatto = self._disegna_3d(surf, chiave, lambda: sede3d.scena(
            livelli, tecno, cant, T.hex_rgb(team.colour), self.fac, T.ACCENT), sede3d.SGUARDO)
        T.text(surf, "Trascina per girarle attorno, clicca un edificio per entrarci",
               (q.x + 16, q.bottom - 24), 12, T.DIM_2, maxw=q.w - 32)
        self._ancore = {}
        if fatto:
            self._etichette(surf, q, livelli, cant)
        self._cantieri(surf)
        self._struttura(surf)
        Page.draw(self, surf)

    def _etichette(self, surf, q, livelli, cant) -> None:
        punti = {k: v for k, v in sede3d.ancore().items() if facilities.is_built(self.team, k)}
        posti = self.giostra.proietta(self._angolo_foto, list(punti.values()))
        dentro = {k: (q.x + 2 + x * (q.w - 4), q.y + 2 + y * (q.h - 4))
                  for k, (x, y) in zip(punti, posti)}
        self._ancore = dentro
        occupati = []
        # dal piu' lontano al piu' vicino: chi sta davanti si legge per ultimo, e
        # chi finirebbe sopra a un altro sale finche' trova posto
        for k, (x, y) in sorted(dentro.items(), key=lambda kv: -kv[1][1]):
            acceso = k == self.fac
            nome = C.FACILITIES[k]["label"]
            col = T.WARN if k in cant else T.ACCENT if acceso else T.stat_colour(livelli[k], 60, 88)
            testo = f"{nome}  {livelli[k]}"
            w = T.width(testo, 12, True) + 18
            r = pygame.Rect(int(x - w / 2), int(y - 34), int(w), 22)
            r.clamp_ip(pygame.Rect(q.x + 8, q.y + 30, q.w - 16, q.h - 40))
            for _ in range(14):
                sotto = next((o for o in occupati if o.colliderect(r)), None)
                if sotto is None:
                    break
                r.bottom = sotto.top - 3
            occupati.append(r)
            pygame.draw.aaline(surf, T.mix(T.PANEL, col, 0.7), (r.centerx, r.bottom), (x, y))
            pygame.draw.circle(surf, col, (int(x), int(y)), 3)
            T.panel(surf, r, T.PANEL_2 if acceso else T.PANEL, radius=7, border=col,
                    rilievo=False)
            T.text(surf, testo, (r.x + 9, r.y + 4), 12, T.WHITE if acceso else T.TEXT, bold=True)

    def _cantieri(self, surf) -> None:
        gs, team, q = self.gs, self.team, self.lavori
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        resto, tetto = economy.capex_left(gs, team), economy.capex_limit(gs, team)
        T.text(surf, "CANTIERI APERTI", (q.x + 16, q.y + 13), 12, T.DIM_2, bold=True)
        T.text(surf, f"budget costruzioni {resto:.1f} M$ di {tetto:.0f} in "
                     f"{economy.CAPEX_WINDOW} stagioni", (q.right - 16, q.y + 13), 12,
               T.OK if resto > tetto * 0.3 else T.WARN, align="right", maxw=q.w - 170)
        y = q.y + 38
        for c in X.cantieri(team):
            fatte = c["totali"] - c["mancano"]
            T.text(surf, c["nome"], (q.x + 16, y), 13, T.TEXT, bold=True, maxw=q.w * 0.45)
            T.text(surf, f"pronto fra {c['mancano']} gare" if c["mancano"] > 1 else
                   "pronto alla prossima", (q.right - 16, y), 13, T.WARN, align="right")
            T.bar(surf, (q.x + 16, y + 20, q.w - 32, 6), fatte + 0.15, c["totali"], T.WARN)
            y += 36
        if not X.cantieri(team):
            testo = ("Adesso la fabbrica e' ferma: quello che ordini si fa durante la sosta, "
                     "senza rallentare nessuno." if X.d_inverno(gs) else
                     "Nessuno. A stagione in corso un cantiere dura qualche gara e la struttura "
                     "rende meno; d'inverno si fa tutto durante la sosta.")
            y += T.paragraph(surf, testo, (q.x + 16, y), 13, T.DIM, q.w - 32)
        t = X.consiglio(gs, team)
        if t and y + 40 < q.bottom:
            chi = team.role("technical_director")
            T.paragraph(surf, f"{chi.name if chi else 'Il reparto'} comincerebbe da: "
                              f"{X.TEC[t]['label'].lower()}, "
                              f"{C.FACILITIES[X.TEC[t]['fac']]['label'].lower()}.",
                        (q.x + 16, y + 6), 13, T.ACCENT, q.w - 32)

    def _struttura(self, surf) -> None:
        gs, team, dx, k = self.gs, self.team, self.dx, self.fac
        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        x, w = dx.x + 16, dx.w - 32
        T.text(surf, C.FACILITIES[k]["label"], (x, dx.y + 12), 20, T.WHITE, bold=True,
               maxw=w - 60)
        if not facilities.is_built(team, k):
            T.paragraph(surf, "Non ce l'abbiamo: si va a girare a casa d'altri. Costruirla la "
                              "paga il gruppo, fuori da tutti e due i tetti.",
                        (x, dx.y + 44), 13, T.DIM, w)
            return
        lvl = float(team.facilities.get(k, 60.0))
        T.text(surf, f"{lvl:.0f}", (dx.right - 16, dx.y + 12), 20, T.stat_colour(lvl, 60, 88),
               bold=True, align="right")
        stato, eta = facilities.state_label(team, k)
        perde = facilities.decay_of(lvl, eta)
        T.text(surf, stato + ("" if perde <= 0.01 else f", perde {perde:.1f} l'anno"),
               (x, dx.y + 42), 13, T.OK if perde <= 0.01 else T.WARN, maxw=w)
        posto = 1 + sum(1 for t in gs.teams.values()
                        if float(t.facilities.get(k, 0.0)) > lvl)
        T.text(surf, f"{posto}a in griglia", (x, dx.y + 64), 13, T.DIM, maxw=w)
        T.text(surf, "LE TECNOLOGIE", (x, self.y_albero - 18), 12, T.DIM_2, bold=True)
        mie = X.possedute(team)
        for t, q in self.nodi.items():
            for s in X.TEC[t]["serve"]:
                if s in self.nodi:
                    a = self.nodi[s]
                    m = q.top - SALTO // 2
                    col = T.OK if t in mie else T.mix(T.PANEL, T.DIM, 0.6)
                    pygame.draw.lines(surf, col, False, [(a.centerx, a.bottom), (a.centerx, m),
                                                         (q.centerx, m), (q.centerx, q.top)], 2)
        corso = X.cantiere_in(team, k)
        for t, q in self.nodi.items():
            self._nodo(surf, t, q, mie, corso)
        self._scheda(surf)

    def _nodo(self, surf, t, q, mie, corso) -> None:
        m = X.TEC[t]
        if t in mie:
            f = X.freschezza(self.team, t)
            col, sotto = ((T.OK, "in casa") if f > 0.8 else
                          (T.WARN, f"invecchiata: rende il {f * 100:.0f}%"))
        elif corso and corso.get("id") == t:
            col, sotto = T.WARN, f"in cantiere, {corso['mancano']} gare"
        elif all(s in mie for s in m["serve"]):
            manca = float(self.team.facilities.get(m["fac"], 0.0)) < m["livello"]
            col = T.DIM if manca else T.ACCENT
            sotto = f"serve il livello {m['livello']}" if manca else f"{m['costo']:.1f} M$"
        else:
            col, sotto = T.DIM_2, "non ancora"
        T.panel(surf, q, T.PANEL_3 if t == self.tec else T.PANEL_2, radius=8,
                border=T.WHITE if t == self.tec else col, rilievo=False)
        chiaro = t in mie or col == T.ACCENT or t == self.tec
        T.text(surf, m["label"], (q.x + 11, q.y + 7), 13, T.TEXT if chiaro else T.DIM, bold=True,
               maxw=q.w - 20)
        T.text(surf, sotto, (q.x + 11, q.y + 27), 12, col, maxw=q.w - 20)

    def _scheda(self, surf) -> None:
        q, m = self.scheda, X.TEC[self.tec]
        T.panel(surf, q, T.PANEL_2, radius=9, border=T.LINE, rilievo=False)
        x, w, y = q.x + 14, q.w - 28, q.y + 12
        T.text(surf, m["label"], (x, y), 16, T.TEXT, bold=True, maxw=w)
        y += 28
        y += T.paragraph(surf, m["desc"], (x, y), 13, T.DIM, w) + 8
        for a, b, c in self._righe_scheda():
            y += P.riga(surf, q, y, a, b, c)
        why = X.puo_comprare(self.gs, self.team, self.tec)[1]
        if why and not (self.tec in X.possedute(self.team)):
            T.paragraph(surf, why if ruoli.decide(self.gs, "facilities") else
                        ruoli.chi_decide(self.gs, "facilities") + ". " + why, (x, y + 2), 12,
                        T.WARN, w)

    def riposa(self) -> bool:
        return not self.in_lavorazione
