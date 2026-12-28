"""L'analisi della gara: le posizioni giro per giro, i distacchi, il passo."""
from __future__ import annotations

import math

import pygame

from ... import config as C
from ...core import guida as GUIDA
from ...sim import analisi as AN
from .. import grafica_gara as GG
from .. import theme as T
from ..app import Scene
from ..widgets import Button, Tabs

SCHEDE = ("Posizioni", "Distacchi", "Passo e soste")
LISTA_W = 200


def apri_analisi(app) -> None:
    if app.gs is not None and app.gs.analisi:
        GUIDA.segna(app.gs, "analisi")
        app.push(AnalisiScene(app, app.gs.analisi))


class AnalisiScene(Scene):
    """Tre fogli sulla stessa gara. A destra l'ordine d'arrivo: chi si clicca
    si accende, e gli altri restano sullo sfondo a fare da paragone."""

    def __init__(self, app, dati: dict):
        super().__init__(app)
        self.dati = dati
        self.scheda = 0
        self.accesi = {a["id"] for a in dati["auto"] if a["nostra"]}
        if not self.accesi and dati["auto"]:
            self.accesi = {dati["auto"][0]["id"]}
        self.pos = AN.posizioni(dati)
        self.dist = AN.distacchi(dati)
        self.stint = {a["id"]: AN.stint(dati, a) for a in dati["auto"]}
        self.box = {a["id"]: AN.persi_ai_box(dati, a) for a in dati["auto"]}
        self.letture = AN.letture(dati)
        # due macchine per squadra hanno lo stesso colore: la seconda si
        # schiarisce, se no sul grafico sono la stessa riga
        self.colori, viste = {}, set()
        for a in dati["auto"]:
            col = T.leggibile(a["colore"])
            if a["squadra"] in viste:
                col = T.mix(col, (255, 255, 255), 0.45)
            viste.add(a["squadra"])
            self.colori[a["id"]] = col
        self.build()

    def riposa(self) -> bool:
        return True

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.tabs = Tabs((40, 78, 0, 34), SCHEDE, self._vai, w=150)
        self.tabs.index = self.scheda
        for i, b in enumerate(self.tabs.buttons):
            b.active = (i == self.scheda)
        self.widgets = [self.tabs, Button((w - 220, h - 56, 180, 38), "Chiudi",
                                          self.app.pop, "primary")]

    def on_resize(self) -> None:
        self.build()

    def _vai(self, i: int) -> None:
        self.scheda = i

    # ------------------------------------------------------------- dove sta cosa
    def _rett(self, w: int, h: int) -> tuple:
        basso = 74 + 20 * len(self.letture)
        foglio = pygame.Rect(40, 122, w - 80, h - 122 - basso)
        return foglio, pygame.Rect(foglio.right - LISTA_W, foglio.y, LISTA_W, foglio.h)

    def _riga(self, lista) -> float:
        return min(24.0, (lista.h - 40) / max(1, len(self.dati["auto"])))

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.app.pop()
            return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.scheda < 2:
            _f, lista = self._rett(*self.app.screen.get_size())
            i = int((ev.pos[1] - lista.y - 34) // self._riga(lista))
            if lista.collidepoint(ev.pos) and 0 <= i < len(self.dati["auto"]):
                self.accesi ^= {self.dati["auto"][i]["id"]}
                return
        super().handle(ev)

    # ------------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        w, h = surf.get_size()
        T.text(surf, f"{self.dati['titolo']} - Analisi", (40, 26), 26, T.TEXT, bold=True,
               maxw=w - 200)
        T.text(surf, f"stagione {self.dati['stagione']}, {self.dati['giri']} giri",
               (w - 40, 36), 14, T.DIM, align="right")
        foglio, lista = self._rett(w, h)
        T.panel(surf, foglio, T.PANEL, radius=10, border=T.LINE)
        if self.scheda == 2:
            self._passo(surf, foglio)
        else:
            self._grafico(surf, pygame.Rect(foglio.x, foglio.y, foglio.w - LISTA_W, foglio.h))
            self._lista(surf, lista)
        y = foglio.bottom + 12
        for riga in self.letture:
            T.text(surf, riga, (44, y), 14, T.TEXT, maxw=w - 90)
            y += 20
        super().draw(surf)

    def _lista(self, surf, r) -> None:
        T.text(surf, "CLICCA PER ACCENDERE", (r.x + 6, r.y + 12), 10, T.DIM_2, bold=True)
        rh, y = self._riga(r), r.y + 34
        for a in self.dati["auto"]:
            su = a["id"] in self.accesi
            if su:
                pygame.draw.rect(surf, T.PANEL_3, (r.x + 2, y - 1, r.w - 12, rh - 1),
                                 border_radius=4)
            pygame.draw.rect(surf, self.colori[a["id"]], (r.x + 8, y + 2, 4, rh - 7))
            T.text(surf, "RIT" if a["ritiro"] else str(a["arrivo"]), (r.x + 38, y), 12,
                   T.DIM_2, align="right")
            T.text(surf, a["nome"], (r.x + 46, y), 12, T.TEXT if su else T.DIM, bold=su,
                   maxw=r.w - 62)
            y += rh

    def _grafico(self, surf, r) -> None:
        """Le due schede coi giri in orizzontale: posizioni o distacchi."""
        dati, giri = self.dati, max(1, self.dati["giri"])
        posti = self.scheda == 0
        area = pygame.Rect(r.x + 56, r.y + 38, r.w - 76, r.h - 72)
        T.text(surf, "POSTO IN GARA, GIRO PER GIRO" if posti
               else "SECONDI DAL PRIMO, GIRO PER GIRO", (r.x + 16, r.y + 12), 11, T.DIM_2,
               bold=True)

        def px(giro):
            return area.x + area.w * giro / giri
        # i giri dietro la safety car: una fascia, che spiega da sola perche'
        # li' i distacchi si azzerano
        for g in dati["neutri"]:
            pygame.draw.rect(surf, (58, 50, 22),
                             (px(g - 1), area.y, area.w / giri + 1, area.h))
        if dati["neutri"]:
            T.text(surf, "in giallo safety car e virtual", (area.right, r.y + 12), 11,
                   T.WARN, align="right")
        passo = next(p for p in (1, 2, 5, 10, 20) if giri / p <= 12)
        for g in range(0, giri + 1, passo):
            pygame.draw.line(surf, T.LINE, (px(g), area.y), (px(g), area.bottom))
            T.text(surf, "via" if g == 0 else str(g), (px(g), area.bottom + 8), 11, T.DIM_2,
                   align="center")
        if posti:
            n = len(dati["auto"])
            fondo = float(max(1, n - 1))
            tacche = [(p - 1, str(p)) for p in (1, 5, 10, 15, 20) if p <= n]
            serie = {k: [(i, p - 1) for i, p in enumerate(v)] for k, v in self.pos.items()}
        else:
            # la scala la fanno quelli che lottano: un doppiato a un minuto e
            # mezzo schiaccerebbe tutti gli altri contro il bordo
            finali = sorted(v[-1] for a in dati["auto"]
                            for v in [self.dist[a["id"]]] if len(v) == giri)
            guida = [max(self.dist[k]) for k in self.accesi if len(self.dist[k]) > 2]
            fondo = max(12.0, finali[min(len(finali) - 1, 9)] if finali else 60.0,
                        min(max(guida, default=0.0), 120.0)) * 1.06
            unita = next(u for u in (2, 5, 10, 20, 30, 60) if fondo / u <= 8)
            tacche = [(k * unita, f"{k * unita} s") for k in range(int(fondo // unita) + 1)]
            serie = {k: [(i, d) for i, d in enumerate(v, 1)] for k, v in self.dist.items()}
        for v, scritta in tacche:
            y = area.y + area.h * v / fondo
            pygame.draw.line(surf, T.LINE, (area.x, y), (area.right, y))
            T.text(surf, scritta, (area.x - 10, y - 8), 11, T.DIM_2, align="right")
        prima = surf.get_clip()
        surf.set_clip(area.inflate(12, 12).clip(prima))
        # prima lo sfondo e poi gli accesi, che devono stare sopra
        for a in sorted(dati["auto"], key=lambda a: a["id"] in self.accesi):
            su = a["id"] in self.accesi
            col = self.colori[a["id"]] if su else T.mix(self.colori[a["id"]], T.PANEL, 0.58)
            punti = [(px(g), area.y + area.h * v / fondo) for g, v in serie[a["id"]]]
            if len(punti) > 1:
                pygame.draw.lines(surf, col, False, punti, 3 if su else 1)
            if not su:
                continue
            primo_giro = serie[a["id"]][0][0] if serie[a["id"]] else 0
            for s in a["soste"]:
                i = s - primo_giro
                if 0 <= i < len(punti):
                    pygame.draw.circle(surf, T.PANEL, punti[i], 6)
                    pygame.draw.circle(surf, col, punti[i], 6, 2)
            if a["ritiro"] and punti:
                x, y = punti[-1]
                pygame.draw.line(surf, T.BAD, (x - 5, y - 5), (x + 5, y + 5), 3)
                pygame.draw.line(surf, T.BAD, (x - 5, y + 5), (x + 5, y - 5), 3)
        surf.set_clip(prima)
        T.text(surf, "cerchio: sosta", (r.x + 250, r.y + 12), 11, T.DIM_2)

    def _passo(self, surf, r) -> None:
        """Un rigo per macchina: i treni di gomme, il passo, il calo."""
        T.text(surf, "TRENI DI GOMME: GIRI, PASSO, QUANTO CAMBIA A GIRO", (r.x + 250, r.y + 12),
               11, T.DIM_2, bold=True, maxw=r.w - 400)
        T.text(surf, "PERSI AI BOX", (r.right - 16, r.y + 12), 11, T.DIM_2, bold=True,
               align="right")
        quanti = max([len(v) for v in self.stint.values()] + [3])
        larga = (r.w - 250 - 96) / quanti
        rh, y = min(26.0, (r.h - 40) / max(1, len(self.dati["auto"]))), r.y + 34
        # il passo migliore di tutti si mette in evidenza, come sui monitor
        migliore = min((s["passo"] for v in self.stint.values() for s in v
                        if s["passo"] and s["a"] - s["da"] >= 5), default=0.0)
        for a in self.dati["auto"]:
            if a["nostra"]:
                pygame.draw.rect(surf, T.PANEL_3, (r.x + 8, y - 1, r.w - 16, rh - 1),
                                 border_radius=4)
            pygame.draw.rect(surf, self.colori[a["id"]], (r.x + 14, y + 2, 4, rh - 7))
            T.text(surf, "RIT" if a["ritiro"] else str(a["arrivo"]), (r.x + 46, y), 12,
                   T.DIM_2, align="right")
            T.text(surf, a["nome"], (r.x + 54, y), 13, T.TEXT, bold=a["nostra"], maxw=180)
            for i, s in enumerate(self.stint[a["id"]]):
                x = r.x + 250 + larga * i
                if s["gomma"]:
                    GG.gomma(surf, (int(x + 8), int(y + rh / 2 - 2)), 6,
                             C.COMPOUNDS[s["gomma"]]["colour"], "")
                T.text(surf, f"{s['da']}-{s['a']}", (x + 22, y), 12, T.DIM, maxw=48)
                if s["passo"] is None:
                    continue
                T.text(surf, T.fmt_time(s["passo"]), (x + 70, y), 12,
                       T.GOLD if s["passo"] == migliore else T.TEXT, maxw=larga - 72)
                if s["calo"] is not None and larga >= 182 and math.isfinite(s["calo"]):
                    T.text(surf, f"{s['calo']:+.2f}", (x + 138, y), 12,
                           T.BAD if s["calo"] > 0.08 else T.DIM_2)
            if self.box[a["id"]] > 0:
                T.text(surf, f"{self.box[a['id']]:.1f} s", (r.right - 16, y), 12, T.DIM,
                       align="right")
            y += rh
