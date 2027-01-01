"""La tappa di endurance dal muretto: soste, piloti, ritmo."""
from __future__ import annotations

import pygame

from ...core import titoli, wec as WEC
from ...sim import endurance as EN
from .. import fx, segnali, trackdraw
from .. import theme as T
from ..app import Scene
from ..widgets import Button, Toggle

# quanti secondi di gara passano in uno dei nostri
SPEEDS = [0, 60, 240, 900, 3600]
SPEED_LABELS = ["II", "1 min/s", "4 min/s", "15 min/s", "1 h/s"]
SALTO = 7200.0
# le tappe che corrono su un circuito che il gioco ha gia' disegnato. Le Mans e
# il Fuji non ci sono, e al loro posto c'e' un anello: serve a vedere chi e'
# vicino a chi, non dove sono le curve
SEDI = {"qatar": "lusail", "imola": "imola", "spa": "spa", "saopaulo": "interlagos",
        "cota": "cota", "bahrain": "bahrain"}
AVVISO_S = 420.0            # quanto prima della sosta il muretto chiede cosa fare
COLORI = ((230, 60, 60), (240, 200, 60), (90, 170, 250), (120, 220, 130), (200, 120, 240),
          (250, 150, 70), (120, 220, 220), (220, 220, 230), (180, 140, 100), (150, 160, 180))


def _ore(s: float) -> str:
    s = int(max(0.0, s))
    return f"{s // 3600}:{s % 3600 // 60:02d}"


class EnduranceScene(Scene):
    def __init__(self, app, tappa: dict):
        super().__init__(app)
        self.gs = app.gs
        self.tappa = tappa
        self.team = self.gs.player
        self.cl = WEC.classe(self.team)
        self.sim = None
        self.fatto = False
        self.racconto = ""
        self.speed_idx = 2
        self.salto = False
        self._chiave = None
        tutte = list(self.gs.tracks) + list(self.gs.candidates)
        self.track = next((t for t in tutte if t.id == SEDI.get(tappa.get("id"))), None)
        self.build()

    def riposa(self) -> bool:
        return self.sim is None or self.sim.finita

    @property
    def noi(self):
        return next(v for v in self.sim.vetture if v.nostra)

    # ------------------------------------------------------------ costruzione
    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.widgets = []
        if self.sim is None:
            self.widgets += [
                Button((w - 300, h - 62, 260, 42), "Al muretto", self.via, "primary"),
                Button((w - 576, h - 62, 260, 42), "Simula e basta", self.simula, "normal"),
                Button((40, h - 62, 160, 42), "Torna indietro", self.app.pop, "ghost")]
        elif self.sim.finita:
            self.widgets.append(Button((w - 300, h - 62, 260, 42), "Torna al quartier generale",
                                       self.app.pop, "primary"))
        else:
            self._build_gara(w, h)

    def _pannello(self) -> pygame.Rect:
        w, h = self.app.screen.get_size()
        return pygame.Rect(w - 28 - 470, 84, 470, h - 84 - 72)

    def _build_gara(self, w: int, h: int) -> None:
        for i, lab in enumerate(SPEED_LABELS):
            b = Button((28 + i * 88, h - 56, 82, 36), lab, style="tab")
            b.on_click = (lambda i=i: self.velocita(i))
            b.active = i == self.speed_idx and not self.salto
            self.widgets.append(b)
        self.widgets.append(Button((28 + 5 * 88 + 10, h - 56, 170, 36), "Simula fino alla fine",
                                   self.fino_in_fondo, "ghost"))
        v, r = self.noi, self._pannello()
        self.widgets.append(Toggle((r.x, h - 54, r.w, 32), "Ci pensa il capo del muretto",
                                   v.delegata, on_change=self.delega))
        if v.stato != "gira" or v.delegata:
            return
        y = r.bottom - 176
        bw = (r.w - 32 - 16) / 3
        for k, ritmo in enumerate((-1, 0, 1)):
            b = Button((r.x + 16 + k * (bw + 8), y, bw, 30), EN.RITMO_NOMI[ritmo], style="tab")
            b.on_click = (lambda q=ritmo: self.ritmo(q))
            b.active = v.ritmo == ritmo
            self.widgets.append(b)
        # la prossima sosta: chi sale, le gomme, le riparazioni
        y += 56
        bw = (r.w - 32 - 24) / 4
        for k in range(-1, 3):
            if k == v.volante:
                continue
            posto = [-1] + [i for i in range(3) if i != v.volante]
            lab = "Resta lui" if k < 0 else v.equipaggio[k].nome
            b = Button((r.x + 16 + posto.index(k) * (bw * 4 / 3 + 8), y, bw * 4 / 3, 28), lab,
                       style="tab")
            b.on_click = (lambda k=k: self.sale(k))
            b.active = v.sale == k
            self.widgets.append(b)
        y += 34
        meta = (r.w - 40) / 2
        self.widgets.append(Button((r.x + 16, y, meta, 28), self._gomma_scelta(),
                                   self.gira_gomma, "normal",
                                   tip="Cosa si monta alla prossima sosta: un clic per cambiare"))
        self.widgets.append(Toggle((r.x + 24 + meta, y, meta, 28), "Riparazioni", v.ripara,
                                   on_change=lambda x: setattr(self.noi, "ripara", bool(x))))
        self.widgets.append(Button((r.x + 16, y + 36, r.w - 32, 36),
                                   "Annulla la sosta" if v.box_ora else "BOX A FINE GIRO",
                                   self.box, "danger" if v.box_ora else "primary"))

    def on_resize(self) -> None:
        self.build()

    # ------------------------------------------------------------------ azioni
    def via(self) -> None:
        self.sim = EN.crea(self.gs, self.team, self.tappa)
        self.noi.delegata = False
        self.build()

    def simula(self) -> None:
        """La tappa come si e' sempre fatta: un messaggio e via."""
        self.app.pop()
        self.app.toast(WEC.avanza(self.gs))
        self.app.autosalva(silenzioso=True)
        self.app.scene.enter()

    def velocita(self, i: int) -> None:
        self.speed_idx, self.salto = i, False
        self.build()

    def fino_in_fondo(self) -> None:
        self.noi.delegata = True         # chi salta avanti lascia fare al muretto
        self.salto = True
        self.build()

    def delega(self, x) -> None:
        self.noi.delegata = bool(x)
        self.build()

    def ritmo(self, q: int) -> None:
        self.noi.ritmo = q
        self.build()

    def sale(self, k: int) -> None:
        self.noi.sale = k
        self.build()

    def _gomma_scelta(self) -> str:
        """Cosa succede alle gomme alla prossima sosta, in tre parole."""
        v, sim = self.noi, self.sim
        if not v.gomme_nuove:
            return "Gomme: restano queste"
        if v.prossima == "pioggia":
            return "Gomme: da pioggia"
        if v.treni <= 0:
            return "Gomme: le meno usate"
        return f"Gomme: {EN.SLICK[v.prossima]['nome'].lower()}"

    def gira_gomma(self) -> None:
        """Le mescole che ci sono, una dopo l'altra, e poi tenere quelle montate."""
        v, sim = self.noi, self.sim
        slick = list(sim.mescole) if v.treni > 0 else \
            [v.prossima if v.prossima in sim.mescole else sim.migliore(v)]
        # con l'acqua in pista, o in arrivo, la scommessa la fa chi gioca
        voci = [""] + slick + (["pioggia"] if sim.pioggia > 0 or sim.acqua > 0.02 else [])
        ora = voci.index(v.prossima) if v.gomme_nuove and v.prossima in voci else 0
        nuova = voci[(ora + 1) % len(voci)]
        v.gomme_nuove = bool(nuova)
        v.prossima = nuova or v.prossima
        self.build()

    def box(self) -> None:
        self.noi.box_ora = not self.noi.box_ora
        self.build()

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.sim is None or self.sim.finita:
            return
        self.sim.update(SALTO * dt if self.salto else SPEEDS[self.speed_idx] * dt)
        v = self.noi
        # i comandi si rifanno quando cambia quello che mostrano, non sempre
        chiave = (v.stato, v.delegata, v.volante, v.box_ora, v.soste, v.prossima)
        if chiave != self._chiave:
            self._chiave = chiave
            self.build()
        if self.sim.finita:
            self._arrivo()

    def _arrivo(self) -> None:
        if self.fatto:
            return
        self.fatto = True
        self.racconto = WEC.avanza(self.gs, {self.cl: EN.esito(self.sim)})
        v = self.noi
        dove = "ritirati" if v.stato == "ritirata" else f"{v.posto}o di classe"
        self.gs.push(f"{self.tappa.get('nome', 'Endurance')}: {dove}. {self.racconto}", "gara")
        self.app.autosalva()
        self.build()

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        w, h = surf.get_size()
        T.panel(surf, (0, 0, w, 68), T.PANEL_2, radius=0)
        T.text(surf, self.tappa.get("nome", "Endurance").upper(), (28, 10), 24, T.TEXT, bold=True)
        T.text(surf, f"{self.tappa.get('circuito', '')} - {WEC.scheda(self.cl).get('nome', '')}",
               (28, 42), 14, T.DIM)
        if self.sim is None:
            self._prima(surf, w, h)
        elif self.sim.finita:
            self._fine(surf, w, h)
        else:
            self._gara(surf, w, h)
        super().draw(surf)

    def _gomme_della_tappa(self) -> str:
        ore = float(self.tappa.get("durata_h", 6))
        treni = EN.treni_gara(ore)
        nomi = [EN.SLICK[m]["nome"].lower() for m in EN.porta(self.tappa, self.cl)]
        quali = nomi[0] if len(nomi) == 1 else ", ".join(nomi[:-1]) + " e " + nomi[-1]
        return (f"Slick: {quali}, {treni} treni nuovi in tutto. Escono fredde dai box: il primo "
                "giro si va piano, e di piu' con la dura.")

    def _prima(self, surf, w: int, h: int) -> None:
        sx = pygame.Rect(28, 88, int((w - 72) * 0.5), h - 88 - 84)
        dx = pygame.Rect(sx.right + 16, 88, w - 28 - sx.right - 16, sx.h)
        for r, titolo in ((sx, "LA NOSTRA MACCHINA"), (dx, "GLI AVVERSARI")):
            T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
            T.text(surf, titolo, (r.x + 18, r.y + 14), 12, T.DIM_2, bold=True)
        eq = WEC.piloti(self.gs, self.team)
        y = sx.y + 42
        T.text(surf, titoli.nome(self.gs, self.team, "wec") or self.team.short, (sx.x + 18, y), 20, T.TEXT, bold=True)
        y += 34
        for i in range(3):
            d = eq[i] if i < len(eq) else None
            T.text(surf, d.name if d else "professionista ingaggiato per la gara",
                   (sx.x + 18, y), 15, T.TEXT if d else T.DIM_2, maxw=sx.w - 110)
            T.text(surf, f"{d.overall:.0f}" if d else "70", (sx.right - 18, y), 15,
                   T.GOLD if d else T.DIM_2, bold=True, align="right")
            y += 24
        y += 12
        ore = float(self.tappa.get("durata_h", 6))
        for riga in (f"Si corre per {ore:.0f} ore. Un pieno dura circa cinquantacinque minuti, un "
                     "treno di gomme due turni, il secondo a fatica.",
                     self._gomme_della_tappa(),
                     "Un pilota rende il suo per un paio d'ore, poi cala e sbaglia di piu'; a "
                     "quattro ore deve scendere.",
                     "Con la safety car fermarsi costa meno, e i box sono aperti. Con la Full "
                     "Course Yellow la corsia e' chiusa: si entra solo in emergenza.",
                     "L'acqua sale e scende un po' alla volta: sotto il 25% conviene la slick. "
                     "Doppiare le LMGT3 costa qualche decimo, di piu' di notte."
                     if self.cl == "hypercar" else
                     "L'acqua sale e scende un po' alla volta: sotto il 25% conviene la slick. "
                     "Farsi doppiare dalle Hypercar costa qualche decimo a giro.",
                     "Al volante della strategia ci sei tu. Se vuoi, in qualunque momento lasci "
                     "fare al capo del muretto."):
            y += T.paragraph(surf, riga, (sx.x + 18, y), 14, T.DIM, sx.w - 36) + 8
        campo = sorted(WEC.stato(self.gs)["classi"][self.cl]["campo"], key=lambda c: -c["forza"])
        y = dx.y + 44
        passo = min(34, (dx.h - 60) / max(1, len(campo)))
        for c in campo:
            nostra = c["id"] == self.team.id
            T.text(surf, c["nome"], (dx.x + 18, y), 15, T.TEXT if nostra else T.DIM, bold=nostra,
                   maxw=170)
            T.bar(surf, (dx.x + 200, y + 5, dx.w - 270, 9), c["forza"], 100,
                  T.squadra_viva() if nostra else T.DIM_2)
            T.text(surf, f"{c['forza']:.0f}", (dx.right - 18, y), 15, T.TEXT, bold=True,
                   align="right")
            y += passo

    def _colore(self, v):
        if v.nostra:
            return T.squadra_viva()
        return COLORI[self.sim.vetture.index(v) % len(COLORI)]

    def _torre(self, surf, r, righe_max: int = 99) -> None:
        sim = self.sim
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        ordine = sim.ordine()
        primo = ordine[0]
        rh = min(32.0, (r.h - 40) / max(1, len(ordine)))
        larga = r.w >= 600
        col_pil, col_en, col_so = r.x + 196, r.right - 132, r.right - 16
        for x, lab, al in ((r.x + 46, "SQUADRA", "left"), (col_pil, "AL VOLANTE", "left"),
                           (col_en - 22, "DISTACCO", "right"), (col_en, "ENERGIA", "left"),
                           (col_so, "SOSTE", "right")):
            T.text(surf, lab, (x, r.y + 12), 10, T.DIM_2, bold=True, align=al)
        y = r.y + 32
        for i, v in enumerate(ordine, 1):
            if v.nostra:
                pygame.draw.rect(surf, T.PANEL_3, (r.x + 8, y, r.w - 16, rh - 2), border_radius=5)
            ty = y + rh / 2 - 10
            fuori = v.stato == "ritirata"
            T.text(surf, str(i), (r.x + 32, ty), 14, T.DIM, align="right")
            pygame.draw.rect(surf, self._colore(v), (r.x + 38, y + 5, 3, rh - 12))
            T.text(surf, v.nome, (r.x + 46, ty), 14, T.DIM_2 if fuori else T.TEXT, bold=v.nostra,
                   maxw=122 if v.bandiera else 140)
            if v.bandiera and not fuori:
                segnali.disegna(surf, v.bandiera, (col_pil - 26, ty + 4), 12, mossa=False)
            # con le gomme da pioggia il nome e' azzurro
            T.text(surf, v.pilota.nome, (col_pil, ty), 12,
                   (110, 180, 250) if v.mescola == "pioggia" else T.DIM,
                   maxw=110 if larga else 86)
            if fuori:
                testo, col = f"RIT {v.motivo}", T.BAD
            elif v.in_box > 0:
                testo, col = "AI BOX", T.WARN
            elif v is primo:
                testo, col = f"{int(max(0, v.giri))} giri", T.TEXT
            else:
                giri = int(primo.giri - v.giri)
                testo = f"+{giri} giri" if giri > 1 else (
                    "+1 giro" if giri else f"+{sim.distacco(primo, v):.1f}")
                col = T.TEXT
            T.text(surf, testo, (col_en - 22, ty), 13, col, align="right", maxw=130)
            if not fuori:
                T.bar(surf, (col_en, y + rh / 2 - 5, 64, 8), v.energia * 100, 100,
                      T.stat_colour(v.energia * 100, 15, 40))
            T.text(surf, str(v.soste), (col_so, ty), 13, T.DIM, align="right")
            y += rh

    def _gara(self, surf, w: int, h: int) -> None:
        sim = self.sim
        # il tempo che resta, grande, e in che condizioni si corre
        T.text(surf, _ore(sim.resta), (w - 28, 8), 28, T.TEXT, bold=True, align="right")
        T.text(surf, "ore alla fine", (w - 28, 44), 12, T.DIM, align="right")
        x = w - 150
        larga = segnali.cartello(surf, sim.stato_pista(), x, 17)
        x -= larga + 8 if larga else 0
        acqua = f"{100 * sim.acqua:.0f}%"
        for vero, scritta, fondo in ((sim.pioggia > 0, f"PIOGGIA  acqua {acqua}", (24, 70, 130)),
                                     (sim.pioggia <= 0 and sim.acqua > 0.02,
                                      f"SI ASCIUGA  acqua {acqua}", (28, 78, 96)),
                                     (sim.notte, "NOTTE", (40, 36, 84))):
            if vero:
                larga = T.width(scritta, 14, True) + 28
                x -= larga + 8
                T.panel(surf, (x, 18, larga, 32), fondo, radius=8, rilievo=False)
                T.text(surf, scritta, (x + larga // 2, 25), 14, T.WHITE, bold=True,
                       align="center")
        pan = self._pannello()
        sx = pygame.Rect(28, 84, pan.x - 28 - 16, 0)
        righe = len(sim.vetture)
        sx.h = int(min(40 + righe * 32, (h - 84 - 72) * 0.66))
        self._torre(surf, sx)
        cr = pygame.Rect(sx.x, sx.bottom + 12, sx.w, pan.bottom - sx.bottom - 12)
        self._cronaca(surf, cr)
        T.panel(surf, pan, T.PANEL, radius=10, border=T.LINE)
        comandi = 0 if self.noi.delegata or self.noi.stato != "gira" else 196
        stato_h = 150
        mappa = pygame.Rect(pan.x + 8, pan.y + 8, pan.w - 16, pan.h - comandi - stato_h - 12)
        if mappa.h >= 70:
            self._mappa(surf, mappa)
        self._nostra(surf, pygame.Rect(pan.x, mappa.bottom, pan.w, stato_h))
        if comandi:
            y = pan.bottom - 196
            T.text(surf, "RITMO", (pan.x + 16, y + 2), 10, T.DIM_2, bold=True)
            T.text(surf, f"ALLA PROSSIMA SOSTA SALE  (ferma {sim.costo_sosta(self.noi):.0f} s)",
                   (pan.x + 16, y + 58), 10, T.DIM_2, bold=True)

    def _cronaca(self, surf, r) -> None:
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        quante = max(1, int((r.h - 16) // 19))
        tinte = {"warn": T.WARN, "dnf": T.BAD, "sc": T.GOLD, "flag": T.OK, "pit": T.ACCENT,
                 "gialla": T.GOLD, "verde": T.OK, "rossa": T.BAD, "arancio": segnali.ARANCIO,
                 "bianconera": T.TEXT, "pen": T.WARN}
        for i, (t, testo, tipo) in enumerate(reversed(self.sim.cronaca[-quante:])):
            y = r.y + 8 + i * 19
            T.text(surf, _ore(t), (r.x + 48, y), 12, T.DIM_2, align="right")
            T.text(surf, testo, (r.x + 58, y), 13, tinte.get(tipo, T.DIM), maxw=r.w - 74)

    def _mappa(self, surf, r) -> None:
        if self.track is not None:
            trackdraw.draw_track(surf, self.track, r, width=7, kerb=False)
            pts = trackdraw.fit_points(self.track, r)
            dove = lambda f: trackdraw.car_pos(pts, f)
        else:
            import math
            c, rx, ry = r.center, r.w * 0.40, r.h * 0.36
            giro = [(c[0] + rx * math.cos(a / 60 * math.tau), c[1] + ry * math.sin(a / 60 * math.tau))
                    for a in range(60)]
            pygame.draw.lines(surf, trackdraw.ASFALTO, True, giro, 7)
            dove = lambda f: (c[0] + rx * math.cos(f * math.tau - math.pi / 2),
                              c[1] + ry * math.sin(f * math.tau - math.pi / 2))
        for v in sorted(self.sim.vetture, key=lambda v: v.nostra):
            if v.stato != "gira":
                continue
            x, y = dove(v.giri % 1.0)
            raggio = 6 if v.nostra else 4
            pygame.draw.circle(surf, T.BG, (x, y), raggio + 2)
            pygame.draw.circle(surf, self._colore(v), (x, y), raggio)

    def _nostra(self, surf, r) -> None:
        sim, v = self.sim, self.noi
        T.text(surf, f"{v.posto}o  {v.nome}", (r.x + 16, r.y + 4), 19, T.TEXT, bold=True,
               maxw=r.w - 200)
        if v.stato == "ritirata":
            T.text(surf, f"Ritirata: {v.motivo}", (r.x + 16, r.y + 34), 15, T.BAD)
            return
        ordine = sim.ordine()
        i = ordine.index(v)
        vicini = []
        if i:
            vicini.append(f"davanti {sim.distacco(ordine[i - 1], v):.0f} s")
        if i + 1 < len(ordine) and ordine[i + 1].stato == "gira":
            vicini.append(f"dietro {sim.distacco(v, ordine[i + 1]):.0f} s")
        T.text(surf, ", ".join(vicini), (r.right - 16, r.y + 9), 13, T.DIM, align="right")
        turno = v.turno_h
        T.text(surf, f"Al volante {v.pilota.nome}, da {_ore(turno * 3600)}", (r.x + 16, r.y + 32),
               14, T.WARN if turno > EN.FRESCO_H else T.DIM)
        y = r.y + 58
        for lab, val, nota in (
                ("Energia", v.energia, f"{sim.autonomia_s(v) / 60:.0f} min"),
                (EN.NOMI_GOMMA[v.mescola], v.gomma,
                 f"{v.gomma * 100:.0f}%, {v.treni} nuov{'o' if v.treni == 1 else 'i'}"),
                ("Carrozzeria", 1.0 - v.danno, f"{(1.0 - v.danno) * 100:.0f}%")):
            T.text(surf, lab, (r.x + 16, y), 13, T.DIM)
            T.bar(surf, (r.x + 110, y + 5, r.w - 224, 9), val * 100, 100,
                  T.stat_colour(val * 100, 15, 45))
            T.text(surf, nota, (r.right - 16, y), 13, T.TEXT, align="right")
            y += 21
        messaggio, col = "", T.DIM
        if v.in_box > 0:
            messaggio, col = f"Ai box, ancora {v.in_box:.0f} s", T.WARN
        elif sim.sbagliata(v):
            messaggio, col = ("Con le slick si galleggia: conviene fermarsi" if v.mescola != "pioggia"
                              else "La pista e' quasi asciutta: e' il momento delle slick"), T.BAD
        elif sim.autonomia_s(v) < AVVISO_S < sim.resta and not v.delegata:
            messaggio, col = "Fra poco ci si ferma: scegli gomme e pilota", T.GOLD
        elif v.bandiera == "arancio":
            messaggio, col = "Nera e arancione: a fine giro si rientra a riparare", T.BAD
        elif not sim.box_aperti:
            messaggio, col = "Corsia dei box chiusa", T.WARN
        elif v.freddo > 0:
            messaggio, col = f"Gomme fredde: questo giro costa {v.freddo:.0f} secondi", T.WARN
        elif sim.neutra == "sc" and v.energia < 0.7 and not v.delegata:
            messaggio, col = "Safety car: adesso la sosta costa quasi la meta'", T.GOLD
        T.text(surf, messaggio, (r.x + 16, y + 2), 13, col, bold=True, maxw=r.w - 32)

    def _fine(self, surf, w: int, h: int) -> None:
        r = pygame.Rect(28, 84, int((w - 72) * 0.58), h - 84 - 84)
        self._torre(surf, r)
        dx = pygame.Rect(r.right + 16, r.y, w - 28 - r.right - 16, r.h)
        T.panel(surf, dx, T.PANEL, radius=10, border=T.LINE)
        v = self.noi
        fx.splendi(surf, (dx.x + 80, dx.y + 60), 120, T.squadra_viva(), 0.2)
        T.text(surf, "RITIRATI" if v.stato == "ritirata" else f"{v.posto}o DI CLASSE",
               (dx.x + 20, dx.y + 18), 30, T.GOLD if v.posto <= 3 else T.TEXT, bold=True)
        y = dx.y + 66
        T.text(surf, f"{int(max(0, v.giri))} giri, {v.soste} soste, partiti {v.griglia}i",
               (dx.x + 20, y), 15, T.DIM)
        y += 34
        T.text(surf, "ORE AL VOLANTE", (dx.x + 20, y), 11, T.DIM_2, bold=True)
        y += 20
        for p in v.equipaggio:
            T.text(surf, p.nome, (dx.x + 20, y), 14, T.TEXT, maxw=dx.w - 100)
            T.text(surf, _ore(p.guidate_h * 3600), (dx.right - 20, y), 14, T.TEXT, align="right")
            y += 22
        y += 14
        y += T.paragraph(surf, self.racconto, (dx.x + 20, y), 14, T.DIM, dx.w - 40) + 14
        T.text(surf, "CLASSIFICA DEL MONDIALE", (dx.x + 20, y), 11, T.DIM_2, bold=True)
        y += 20
        for i, (c, punti, _v) in enumerate(WEC.classifica(self.gs, self.cl), 1):
            if y > dx.bottom - 24:
                break
            nostra = c["id"] == self.team.id
            T.text(surf, f"{i}  {c['nome']}", (dx.x + 20, y), 13, T.TEXT if nostra else T.DIM,
                   bold=nostra)
            T.text(surf, f"{punti:.0f}", (dx.right - 20, y), 13, T.TEXT if nostra else T.DIM,
                   align="right")
            y += 20
