"""Le prove collettive di inizio anno, dal muretto.

La schermata e' quella delle prove libere di un gran premio: stessa mappa,
stesso tabellone, stessi settori. Cambia quello che ci sta attorno: una
macchina sola, un programma da scegliere per ogni mezza giornata, e nessuna
griglia alla fine. Alle prove ci vanno tutti e non si saltano; si puo' pero'
lasciare che la squadra le faccia da sola.
"""
from __future__ import annotations

import pygame

from ...core import ruoli
from ...core import testing as TT
from ...sim import collettive as K
from .. import trackdraw
from .. import theme as T
from ..app import Scene
from ..widgets import Button
from .weekend import WeekendScene

# quattro ore sono lunghe: qui si puo' correre di piu' che nelle libere
VELOCITA = (0, 4, 12, 40, 160)
SCRITTE = ("II", "x4", "x12", "x40", "x160")
CONSIGLIATO = "affidabilita"


class CollettiveScene(WeekendScene):
    """Riusa il turno in pista del fine settimana, e nient'altro di lui."""

    def __init__(self, app):
        # non si passa dal costruttore del weekend, che aprirebbe la prima gara
        Scene.__init__(self, app)
        self.gs = app.gs
        self.indice = K.stato(self.gs)["indice"]
        self.ses = K.sessione(self.gs)
        self.track = self.ses["track"]
        self.stage = "prove"
        self.ws = None
        self.sim = self.turno = None
        self.speed_idx = 3
        self.pts = self.pts_rect = None
        self.piano_aperto = False
        self.semaforo = self.traguardo = None
        self.programma = CONSIGLIATO
        self.pilota = ""
        self.da_solo = False
        self._init_3d()
        self.build()

    # ------------------------------------------------------------ costruzione
    @property
    def st(self) -> dict:
        return self.gs.test_inverno

    @property
    def finita(self) -> bool:
        return bool(self.st.get("finita"))

    def _riquadri(self, w: int, h: int) -> tuple:
        sx = pygame.Rect(28, 84, int((w - 72) * 0.54), h - 84 - 84)
        return sx, pygame.Rect(sx.right + 16, 84, w - 28 - sx.right - 16, sx.h)

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.widgets = []
        self.pts = self.pts_rect = None
        self._mappa = self._righe_torre = None
        if self.turno is not None:
            self._build_turno(w, h)
            return
        if self.finita:
            self.widgets.append(Button((w - 300, h - 62, 260, 42),
                                       "Torna al quartier generale", self.esci, "primary"))
            return
        self.widgets += [
            Button((28, h - 62, 150, 42), "Torna indietro", self.esci, "ghost"),
            Button((w - 288, h - 62, 260, 42), "In pista", self.in_pista_ora, "primary"),
            Button((w - 500, h - 62, 200, 42), "Simula il turno", self.simula, "normal"),
            Button((w - 742, h - 62, 230, 42), "Fa tutto la squadra", self.tutto, "ghost")]
        self.widgets[-1].enabled = self.widgets[-2].enabled = not self.da_solo
        self.widgets[1].enabled = not self.da_solo
        if not ruoli.decide(self.gs, "gara"):
            # il programma dei test lo fa chi guida la squadra: il proprietario
            # viene a vedere com'e' andata
            self.widgets[1].enabled = self.widgets[2].enabled = False
        sx, _dx = self._riquadri(w, h)
        bw = (sx.w - 32 - 24) / 4
        for i, (k, meta) in enumerate(K.PROGRAMMI.items()):
            b = Button((sx.x + 16 + i * (bw + 8), sx.y + 74, bw, 34), meta["label"], style="tab")
            b.on_click = (lambda k=k: self._scegli(k))
            b.active = k == self.programma
            self.widgets.append(b)
            b.enabled = ruoli.decide(self.gs, "gara")
        chi = self._chi_sale()
        piloti = self.gs.lineup_of(self.gs.player_team)
        pw = (sx.w - 32 - 8 * max(0, len(piloti) - 1)) / max(1, len(piloti))
        for i, d in enumerate(piloti):
            b = Button((sx.x + 16 + i * (pw + 8), sx.y + 190, pw, 34), d.name, style="tab")
            b.on_click = (lambda d=d: self._sale(d.id))
            b.active = chi is not None and d.id == chi.id
            b.enabled = ruoli.decide(self.gs, "gara")
            self.widgets.append(b)

    def _chi_sale(self):
        return K.pilota_di(self.gs, self.gs.player, int(self.st.get("turno", 0)), self.pilota)

    def _build_turno(self, w: int, h: int) -> None:
        y = h - 74
        for i, lab in enumerate(SCRITTE):
            b = Button((40 + i * 62, y, 56, 34), lab, style="tab")
            b.on_click = (lambda i=i: self.set_speed(i))
            b.active = i == self.speed_idx
            self.widgets.append(b)
        self.widgets.append(Button((40 + 5 * 62 + 16, y, 210, 34), "Vai alla fine del turno",
                                   self.skip_turno, "ghost"))
        self._comandi_vista(self._turno_rect(w, h))

    # ------------------------------------------------------------------ azioni
    def _scegli(self, k: str) -> None:
        self.programma = k
        self.build()

    def _sale(self, driver_id: str) -> None:
        self.pilota = driver_id
        self.build()

    def esci(self) -> None:
        self.app.pop()
        self.app.scene.enter()

    def set_speed(self, i: int) -> None:
        self.speed_idx = i
        self.build()

    def in_pista_ora(self) -> None:
        self.turno = K.TurnoTest(self.gs, self.programma, self.pilota)
        self.ws = self.turno.ws
        self.build()

    def simula(self) -> None:
        K.corri_turno(self.gs, self.programma, self.pilota)
        self._dopo()

    def tutto(self) -> None:
        # un turno per fotogramma, cosi' lo schermo resta vivo
        self.da_solo = True
        self.build()

    def _dopo(self) -> None:
        self.pilota = ""                  # il turno dopo tocca all'altro
        if self.finita:
            self.da_solo = False
        self.app.autosalva(silenzioso=not self.finita)
        self.build()

    def _on_turno_end(self) -> None:
        if self.turno is None:
            return
        self.turno.applica()
        self.turno = None
        self._dopo()

    def update(self, dt: float) -> None:
        self._dt = dt
        if self.v3d is not None:
            self.v3d.aggiorna(dt)
        if self.da_solo and not self.finita:
            K.corri_turno(self.gs)
            self._dopo()
            return
        if self.turno is None:
            return
        if not self.turno.finita:
            self._suono_pista()
            passo = dt * VELOCITA[self.speed_idx]
            n = max(1, int(passo / 2.0) + 1)
            for _ in range(n if passo else 0):
                self.turno.update(passo / n)
        if self.turno.finita:
            self._on_turno_end()

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        if self.turno is not None:
            self._draw_turno(surf)
        else:
            self._draw_foglio(surf)
        Scene.draw(self, surf)

    def _titolo_turno(self) -> str:
        return f"PROVE COLLETTIVE, {self.turno.nome_fase}"

    def _draw_foglio(self, surf) -> None:
        w, h = surf.get_size()
        gs, st = self.gs, self.st
        sessioni = TT.preseason_sessions(gs)
        T.panel(surf, (0, 0, w, 68), T.PANEL_2, radius=0)
        T.text(surf, "PROVE COLLETTIVE", (28, 10), 24, T.TEXT, bold=True)
        T.text(surf, f"{self.track.name}, {self.ses['periodo']} - sessione {self.indice + 1} "
                     f"di {len(sessioni)}, {self.ses['days']} giorni",
               (28, 42), 14, T.DIM, maxw=w * 0.6)
        turno, totali = int(st.get("turno", 0)), self.ses["days"] * 2
        testo = "FINITE" if self.finita else K.nome_turno(turno)
        T.text(surf, testo, (w - 28, 20), 22, T.ACCENT, bold=True, align="right")
        sx, dx = self._riquadri(w, h)
        for r in (sx, dx):
            T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        # le mezze giornate, una tacca ciascuna
        lw = (sx.w - 32 - 6 * (totali - 1)) / totali
        for i in range(totali):
            col = T.OK if i < turno else (T.ACCENT if i == turno else T.PANEL_3)
            pygame.draw.rect(surf, col, (sx.x + 16 + i * (lw + 6), sx.y + 18, lw, 6),
                             border_radius=3)
        if self.finita:
            y = sx.y + 44
        else:
            T.text(surf, "COSA FACCIAMO", (sx.x + 16, sx.y + 46), 12, T.DIM_2, bold=True)
            T.paragraph(surf, K.PROGRAMMI[self.programma]["desc"], (sx.x + 16, sx.y + 118), 13,
                        T.DIM, sx.w - 32)
            T.text(surf, "CHI SALE", (sx.x + 16, sx.y + 168), 12, T.DIM_2, bold=True)
            y = sx.y + 244
        y = self._quanto_sappiamo(surf, sx, y)
        self._quaderno(surf, sx, y)
        self._tabellone(surf, dx)

    def _quanto_sappiamo(self, surf, r, y: int) -> int:
        noi = self.gs.player
        bw = (r.w - 48) / 2
        for i, (lab, v) in enumerate((("Vettura capita", noi.car_understanding),
                                      ("Correlazione galleria-pista", noi.correlation))):
            x = r.x + 16 + i * (bw + 16)
            T.text(surf, lab, (x, y), 13, T.DIM, maxw=bw - 50)
            T.text(surf, f"{v * 100:.0f}%", (x + bw, y), 14, T.TEXT, bold=True, align="right")
            T.bar(surf, (x, y + 21, bw, 7), v * 100, 100, T.OK)
        return y + 46

    def _quaderno(self, surf, r, y: int) -> None:
        T.text(surf, "QUADERNO DEGLI INGEGNERI", (r.x + 16, y), 12, T.DIM_2, bold=True)
        y += 22
        note = self.st.get("note") or ["Prima mezza giornata: si comincia piano, e si guarda "
                                       "che tutto stia attaccato."]
        for riga in note:
            alto = len(T.wrap(riga, 13, r.w - 32)) * T.line_h(13)
            if y + alto > r.bottom - 8:
                break
            y += T.paragraph(surf, riga, (r.x + 16, y), 13, T.DIM, r.w - 32) + 6

    def _tabellone(self, surf, r) -> None:
        righe = K.classifica(self.gs, self.st)
        T.text(surf, "IL TABELLONE DELLA SESSIONE", (r.x + 16, r.y + 14), 12, T.DIM_2, bold=True)
        mappa_h = 120 if r.h >= 560 else 0
        if mappa_h:
            trackdraw.draw_minimap(surf, self.track, (r.right - 176, r.y + 10, 160, mappa_h),
                                   colour=(58, 70, 92), width=3)
        y = r.y + 40 + mappa_h
        c_giri, c_gap, c_t = r.right - 16, r.right - 76, r.right - 156
        for x, lab in ((c_t, "TEMPO"), (c_gap, "DAL 1o"), (c_giri, "GIRI")):
            T.text(surf, lab, (x, y), 11, T.DIM_2, bold=True, align="right")
        T.text(surf, "SQUADRA", (r.x + 54, y), 11, T.DIM_2, bold=True)
        y += 20
        nota = ("Quanta benzina c'e' dentro lo sa solo chi l'ha messa: questi tempi dicono "
                "poco, i giri molto di piu'.")
        nota_h = len(T.wrap(nota, 12, r.w - 32)) * T.line_h(12) + 12
        rh = min(34.0, (r.bottom - nota_h - y) / max(1, len(righe)))
        primo = righe[0]["t"] if righe else 0.0
        piu_giri = max((v["giri"] for v in righe), default=0)
        for i, v in enumerate(righe, 1):
            t = v["team"]
            nostra = t.is_player
            if nostra:
                T.panel(surf, (r.x + 8, y, r.w - 16, rh - 2), T.PANEL_3, radius=6)
            ty = y + rh / 2 - 10
            T.text(surf, str(i) if v["t"] > 0 else "-", (r.x + 32, ty), 14, T.DIM, align="right")
            pygame.draw.rect(surf, T.hex_rgb(t.colour), (r.x + 40, y + 5, 3, max(4, rh - 12)))
            T.text(surf, t.short, (r.x + 54, ty), 14, T.TEXT if nostra else T.DIM, bold=nostra,
                   maxw=104)
            # chi ha fatto il tempo ci sta solo dove la colonna e' larga
            if v["pilota"] is not None and c_t - 80 - (r.x + 164) >= 90:
                T.text(surf, v["pilota"].short, (r.x + 164, ty + 1), 12, T.DIM_2,
                       maxw=c_t - 84 - (r.x + 164))
            if v["t"] > 0:
                T.text(surf, T.fmt_time(v["t"]), (c_t, ty), 13, T.TEXT, mono=True, align="right")
                if v["t"] > primo:
                    T.text(surf, f"+{v['t'] - primo:.3f}", (c_gap, ty), 12, T.DIM, mono=True,
                           align="right")
            T.text(surf, str(v["giri"]), (c_giri, ty), 13,
                   T.OK if v["giri"] == piu_giri and piu_giri else (T.WARN if v["fermi"]
                                                                    else T.TEXT),
                   bold=True, align="right")
            y += rh
        T.paragraph(surf, nota, (r.x + 16, r.bottom - nota_h + 2), 12, T.DIM_2, r.w - 32)
