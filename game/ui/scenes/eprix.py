"""L'E-Prix visto dal muretto.

E' la stessa gara della Formula 1 - la mappa, la torre, la cronaca, i due
pannelli delle nostre macchine - ma quello che si guarda e' un'altra cosa. Qui
non ci sono gomme che si consumano ne' benzina da caricare: c'e' una batteria
che si svuota, e tre numeri che decidono la corsa.

  * quanta energia resta, e di quanti giri si e' avanti o indietro sul bisogno
  * quanto Attack Mode si ha ancora in mano, e quanto ne resta acceso adesso
  * se il Pit Boost e' fatto, e se no se siamo dentro alla finestra per farlo

Il muretto e' quello della Formula 1: gli stessi cinque ordini, lo stesso
passo, la stessa possibilita' di lasciare tutto al Team Principal. Le due
manopole in piu' sono quelle che il regolamento aggiunge qui.
"""
from __future__ import annotations

import time

import pygame

from ...core import formulae as FE
from ...sim import eprix as EP
from ...sim import analisi as AN
from ...sim import muretto as MU
from ...sim.weekend import Weather
from .. import grafica_gara as GG
from .. import theme as T
from .. import bandiere, fx, muretto_fe, segnali, trackdraw
from ..app import Scene
from ..mappa3d import Mappa3D
from .analisi import apri_analisi
from ..muretto_base import Vetrina
from ..widgets import Button

SPEEDS = [0, 1, 4, 12, 40]


def _orologio(s: float) -> str:
    m, sec = divmod(max(0.0, s), 60.0)
    return f"{int(m)}:{int(sec):02d}"


class EPrixScene(Mappa3D, Scene):
    # i pannelli sotto alla mappa: chi li chiude li ritrova chiusi alla gara dopo
    analisi_aperta = True

    def __init__(self, app, track, formato: str = "eprix"):
        super().__init__(app)
        self.gs = app.gs
        self.track = track
        self.formato = formato
        self.sim = None
        self.treno = "qualifica"
        self.speed_idx = 2
        self.pts = None
        self.pts_rect = None
        self._etichette = []
        self.result_rows = []
        self.applicato = False
        # la qualifica si guarda: prima i due gruppi, poi i duelli uno per uno
        self.fase = "prep"          # prep | quali | gara | fine
        self.q_passo = 0            # a che punto e' il racconto della qualifica
        self.q_prog = 0.0           # quanto e' andato avanti il passo in corso
        self.vetrina = Vetrina()
        self.storia_energia: dict = {}     # {pilota: [(giro, quota di energia)]}
        self._init_3d()
        self.build()

    # ------------------------------------------------------------ costruzione
    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.widgets = []
        self._mappa = None
        self._righe_torre = None
        if self.sim is None:
            self._build_prep(w, h)
        elif self.fase == "quali":
            self._build_quali(w, h)
        elif self.sim.finished:
            self._build_fine(w, h)
        else:
            self._build_gara(w, h)

    def _build_prep(self, w: int, h: int) -> None:
        self.widgets.append(Button((w // 2 - 130, h - 98, 260, 46),
                                   "VIA ALL'E-PRIX", self.via, "primary"))
        # dove va il treno nuovo: e' l'unica scelta di gomme che c'e' in Formula E
        r = self._riquadro_treno(w, h)
        meta = (r.w - 8) // 2
        for i, (k, (nome, _nota)) in enumerate(EP.SCELTE_TRENO.items()):
            b = Button((r.x + i * (meta + 8), r.y, meta, 32), nome, style="tab")
            b.on_click = (lambda k=k: self.scegli_treno(k))
            b.active = self.treno == k
            self.widgets.append(b)
        self.widgets.append(Button((40, h - 74, 140, 34), "Torna indietro",
                                   self.esci, "ghost"))

    def _riquadro_treno(self, w: int, h: int) -> pygame.Rect:
        x = 40 + int((w - 80) * 0.54) + 20
        return pygame.Rect(x, h - 110 - 96, w - 40 - 20 - x, 32)

    def scegli_treno(self, quale: str) -> None:
        self.treno = quale
        self.build()

    def _build_quali(self, w: int, h: int) -> None:
        muretto_fe.costruisci_quali(self, w, h)

    def quali_finita(self) -> bool:
        return self.q_passo >= len(self._passi_quali())

    def _build_fine(self, w: int, h: int) -> None:
        self.widgets.append(Button((w // 2 + 8, h - 74, 200, 40), "Chiudi",
                                   self.esci, "primary"))
        self.widgets.append(Button((w // 2 - 208, h - 74, 200, 40), "Analisi della gara",
                                   lambda: apri_analisi(self.app), "normal"))

    def _build_gara(self, w: int, h: int) -> None:
        muretto_fe.costruisci_gara(self, w, h)

    def cambia_analisi(self) -> None:
        """I pannelli sotto alla mappa, o la mappa a tutta altezza."""
        EPrixScene.analisi_aperta = not self.analisi_aperta
        self.build()

    MODI_TORRE = ("INTERVALLO", "DISTACCO", "ULTIMO GIRO")

    def _rect_gara(self, w: int, h: int) -> tuple:
        """La mappa, la cronaca e il tabellone, per chi ci disegna sopra."""
        p = muretto_fe.posti_gara(self, w, h)
        return p["mappa"], p["riga"], p["torre"]

    def cambia_torre(self) -> None:
        modi = self.MODI_TORRE
        self.modo_torre = modi[(modi.index(getattr(self, "modo_torre", modi[0])) + 1)
                               % len(modi)]

    # ------------------------------------------------------------------ azioni
    def via(self) -> None:
        w = Weather.generate(self.track, self.gs.rng)
        self.sim = EP.make_eprix(self.gs, self.track, self.gs.player,
                                 formato=self.formato, weather=w, treno=self.treno)
        self.speed_idx = 1
        self.fase = "quali"
        self.q_passo = 0
        self.q_prog = 0.0
        self.storia_energia = {e.driver_id: [(0, 1.0)] for e in self.sim.entrants}
        self.build()

    # ------------------------------------------------------------- la qualifica
    # Quanti secondi dura un passo, dal vivo: prima i due gruppi, poi un duello
    # per volta. E' lo spettacolo della Formula E: otto piloti a eliminazione
    # diretta, uno contro uno, e chi perde e' fuori. Guardarlo scorrere tutto
    # insieme non sarebbe guardarlo; chi ha fretta ha i tasti del tempo.
    GRUPPI_S = 6.0
    DUELLO_S = 6.5
    POSA = 1.3               # il passo finisce a uno, e il risultato resta un po' li'

    def _passi_quali(self) -> list:
        """Il racconto della qualifica: prima i gruppi, poi un duello per volta."""
        if not self.sim or not hasattr(self.sim, "qualifica"):
            return []
        return ["gruppi"] + list(self.sim.qualifica["duelli"])

    def salta_quali(self) -> None:
        self.q_passo = len(self._passi_quali())
        self.q_prog = 0.0
        self.build()

    def prossimo_duello(self) -> None:
        self.q_passo = min(self.q_passo + 1, len(self._passi_quali()))
        self.q_prog = 0.0
        self.build()

    def al_via(self) -> None:
        self.fase = "gara"
        self.speed_idx = 2
        self.semaforo = fx.Semaforo(len(self.track.id))
        self.build()

    def esci(self) -> None:
        self.app.pop()
        from .shell import GameShell
        if isinstance(self.app.scene, GameShell):
            self.app.scene.enter()

    def set_speed(self, i: int) -> None:
        self.speed_idx = i
        self.build()

    def salta(self) -> None:
        """Fino al traguardo senza fermare lo schermo (vedi `update`)."""
        self.semaforo = None
        if self.sim:
            self.salto = True

    def delegato(self) -> bool:
        if not self.sim:
            return False
        nostre = [e for e in self.sim.entrants if e.is_player]
        return bool(nostre) and all(e.delegato for e in nostre)

    def delega(self) -> None:
        if not self.sim:
            return
        acceso = not self.delegato()
        for e in self.sim.entrants:
            if not e.is_player:
                continue
            e.delegato = acceso
            if acceso:
                e.passo_manuale = None
                e.domanda = None
                e.ordine = "libero"
                e.ordine_da = -99
        capo = self.gs.player._s("head_of_strategy", "strategy", 60.0)
        self.app.toast(f"Gara al Team Principal. Capo strategia: {capo:.0f}."
                       if acceso else "Il muretto torna a te.")
        self.build()

    def chiedi_scambio(self) -> None:
        """"Lascialo passare": si chiede, e poi si vede cosa risponde."""
        vive = [e for e in self.sim.entrants if e.is_player and e.status == "running"]
        if len(vive) < 2:
            return
        vive.sort(key=lambda e: e.position)
        davanti, dietro = vive[0], vive[1]
        risposta = MU.chiedi_scambio(self.sim, davanti, dietro)
        self.sim.radio_say(davanti, f"Lascia passare {dietro.code}.", "muretto")
        if risposta:
            self.sim.radio_say(davanti, risposta, "pilota")
        self.app.toast(f"{davanti.name}: {risposta}" if risposta else "Ordine dato.")
        self.build()

    def tieni_posizioni(self) -> None:
        """Le posizioni sono queste: fra le nostre due non si combatte piu'."""
        nostre = [e for e in self.sim.entrants if e.is_player]
        acceso = not all(e.tieni_posizioni for e in nostre if e.status == "running")
        for e in nostre:
            e.tieni_posizioni = acceso
            if acceso:
                MU.chiudi_scambio(e)
            self.sim.radio_say(e, "Tenete le posizioni." if acceso
                               else "Siete liberi di correre.", "muretto")
        self.app.toast("Ordine di tenere le posizioni." if acceso
                       else "Piloti liberi di correre.")
        self.build()

    def set_ordine(self, driver_id: str, ordine: str) -> None:
        for e in self.sim.entrants:
            if e.driver_id != driver_id:
                continue
            e.ordine = "libero" if e.ordine == ordine else ordine
            e.ordine_da = e.lap
            self.sim.radio_say(e, MU.ORDINI[e.ordine]["radio"], "muretto")
        self.build()

    def set_push(self, driver_id: str, value) -> None:
        for e in self.sim.entrants:
            if e.driver_id == driver_id:
                e.passo_manuale = value
                if value is not None:
                    e.push_mode = value
        self.build()

    def attack(self, driver_id: str) -> None:
        for e in self.sim.entrants:
            if e.driver_id == driver_id and self.sim.chiedi_attack(e):
                self.app.toast(f"{e.name}: Attack Mode al prossimo passaggio.")
        self.build()

    def boost(self, driver_id: str) -> None:
        for e in self.sim.entrants:
            if e.driver_id == driver_id and self.sim.chiedi_boost(e):
                self.app.toast(f"{e.name}: Pit Boost appena siamo in finestra.")
        self.build()

    def rispondi(self, driver_id: str, scelta: str) -> None:
        self.sim.rispondi(driver_id, scelta)
        self.build()

    def on_resize(self) -> None:
        self.pts = None
        self.build()

    # -------------------------------------------------------------------- loop
    def _scheda_3d(self, driver_id):
        """La scheda sul plastico: posizione, nome, batteria, distacco."""
        info = super()._scheda_3d(driver_id)
        e = next((x for x in self._entranti_3d() if x.driver_id == driver_id), None)
        if info is None or e is None:
            return info
        carica = e.carica()
        info["dato"] = ("ATTACK " if e.attack_attivo > 0 else "") + f"{int(round(carica * 100))}%"
        info["colore"] = ((183, 96, 255) if e.attack_attivo > 0 else
                          (90, 220, 120) if carica > 0.25 else (255, 170, 60))
        sim = self.sim
        if e.status == "pitting":
            info["distacco"] = "BOX"
        elif e.position == 1:
            info["distacco"] = "PRIMO"
        elif sim is not None:
            primo = sim.order()[0]
            passo = sim.track_len / max(20.0, e.last_lap or e.base_lap)
            info["distacco"] = GG.distacco_fra(sim, primo, e, passo).lower()
        return info

    def _livree_3d(self) -> tuple:
        """Una tela per squadra: la nostra con i nostri sponsor, le altre con
        i colori e i marchi che hanno davvero."""
        from .. import livree
        tele, indice = [], {}
        for e in self._entranti_3d():
            if e.team_id in indice:
                continue
            team = self.gs.teams.get(e.team_id)
            tele.append(livree.disegna(self.gs, team, True) if team is not None
                        else livree.disegna_fe(e.squadra, e.colour))
            indice[e.team_id] = len(tele) - 1
        return tele, indice

    def _livrea_3d(self, driver_id, colore) -> tuple:
        from .. import livree
        e = next((x for x in self._entranti_3d() if x.driver_id == driver_id), None)
        if e is None:
            return super()._livrea_3d(driver_id, colore)
        team = self.gs.teams.get(e.team_id)
        base = livree.livrea_di(team) if team is not None else livree.livrea_fe(e.squadra, colore)
        return base + (getattr(self, "_indice_livree", {}).get(e.team_id, -1),)

    def in_pista(self) -> bool:
        return self.fase == "gara" and self.sim is not None and not self.sim.finished

    def _elettrico_3d(self) -> bool:
        return True

    def update(self, dt: float) -> None:
        super().update(dt)
        self._dt = dt
        if self.v3d is not None:
            self.v3d.aggiorna(dt)
        if self.in_pista():
            self._suono_pista()
        if getattr(self, "traguardo", None) is not None:
            self.traguardo.update(dt)
            if self.traguardo.finito:
                self.traguardo = None
        semaforo = getattr(self, "semaforo", None)
        if semaforo is not None:
            semaforo.update(dt)
            if semaforo.finito:
                self.semaforo = None
            if semaforo.ferma:
                return
        if not self.sim:
            return
        if self.fase == "quali":
            if not self.quali_finita():
                dura = self.DUELLO_S if self.q_passo else self.GRUPPI_S
                self.q_prog += dt * SPEEDS[self.speed_idx] / dura
                if self.q_prog >= self.POSA:
                    self.prossimo_duello()
            return
        if self.sim.finished:
            return
        if getattr(self, "salto", False):
            # a passi da due secondi, quanti ne stanno in un fotogramma
            fine = time.perf_counter() + 0.03
            while not self.sim.finished and time.perf_counter() < fine:
                self.sim.update(2.0)
                self._segna_energia()
        else:
            mult = SPEEDS[self.speed_idx]
            if not mult:
                return
            passo = dt * mult
            n = max(1, int(passo / 2.0) + 1)
            for _ in range(n):
                self.sim.update(passo / n)
                self._segna_energia()
                if self.sim.finished:
                    break
        if self.sim.finished:
            self._fine()
        else:
            # i pulsanti dicono cose che cambiano mentre si corre (l'energia, i
            # giri d'Attack), ma non sessanta volte al secondo: rifarli a ogni
            # fotogramma costava, e un clic lungo perdeva il suo pulsante
            self._rifai = getattr(self, "_rifai", 0.0) + dt
            if self._rifai >= 0.25:
                self._rifai = 0.0
                self.build()

    def _segna_energia(self) -> None:
        """Quanta energia aveva ognuno a ogni passaggio: e' il grafico del piano."""
        for e in self.sim.entrants:
            s = self.storia_energia.setdefault(e.driver_id, [(0, 1.0)])
            if e.lap > s[-1][0]:
                s.append((e.lap, e.carica()))

    def _fine(self) -> None:
        """La gara e' finita: il risultato entra nel campionato.

        E' il pezzo che mancava. Prima la gara si correva e finiva li': la
        classifica del mondiale la faceva un conto separato a dicembre, e
        vincere un E-Prix non serviva a niente. Adesso la gara corsa vale come
        quelle simulate, con gli stessi punti e nella stessa classifica.
        """
        if self.applicato:
            return
        self.applicato = True
        sim = self.sim
        ordine = sim.order()
        if ordine:
            podio = any(e.is_player for e in ordine[:3])
            self.traguardo = fx.Traguardo(f"VINCE {ordine[0].name.upper()}",
                                          f"{self.track.gp}  -  {ordine[0].squadra}",
                                          festa=podio, colore=tuple(ordine[0].colour[:3]),
                                          seme=len(self.track.id))
        # il distacco si legge dal tempo del primo classificato: chi e'
        # ritirato non ne ha uno, chi ha vinto parte da zero
        vincitore = next((e for e in ordine if e.status == "finished"), None)
        base = vincitore.finished_time if vincitore is not None else 0.0
        giri = vincitore.lap if vincitore is not None else 0
        self.result_rows = [
            {"pos": i, "code": e.code, "name": e.name, "squadra": e.squadra,
             "status": e.status, "energia": e.carica(), "attack": e.attack_usi,
             "boost": e.boost_fatto,
             "distacco": (e.finished_time - base) if e.status == "finished" else None,
             "giri_meno": max(0, giri - e.lap),
             "tempo": e.finished_time if e.status == "finished" else None}
            for i, e in enumerate(ordine, 1)]
        # chi ha fatto la pole e chi il giro veloce: sono punti iridati anche
        # quelli, e vanno segnati come in una gara simulata
        pole = min(ordine, key=lambda e: e.grid).driver_id if ordine else ""
        veloce = next((e.driver_id for e in ordine if e.code == sim.best_lap_by), "")
        FE.registra(self.gs, [e.driver_id for e in ordine], pole=pole,
                    veloce=veloce, team=self.gs.player)
        self.gs.analisi = AN.da_gara(self.gs, sim, self.track.gp)
        st = FE.stato(self.gs, self.gs.player)
        if st["storia"]:
            st["storia"][-1]["corsa"] = True
        self.build()
        self.app.autosalva()

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        w, h = surf.get_size()
        if self.sim is None:
            self._draw_prep(surf, w, h)
        elif self.fase == "quali":
            with T.stile_tv():
                muretto_fe.disegna_quali(self, surf)
                super().draw(surf)
        elif self.sim.finished:
            self._draw_fine(surf, w, h)
        else:
            # la gara si guarda come in televisione, anche nel carattere
            with T.stile_tv():
                muretto_fe.disegna_gara(self, surf)
                super().draw(surf)
        if self.sim is None or (self.fase != "quali" and self.sim.finished):
            super().draw(surf)
        if getattr(self, "semaforo", None) is not None and self.fase == "gara":
            self.semaforo.draw(surf, self._rect_gara(w, h)[0])
        if getattr(self, "traguardo", None) is not None:
            self.traguardo.draw(surf, surf.get_rect())

    def _draw_prep(self, surf, w: int, h: int) -> None:
        reg = FE.corrente()
        f = (reg.get("formati") or {}).get(self.formato, {})
        larga = bandiere.disegna(surf, self.track.flag, (40, 42), 16)
        x0 = 40 + (larga + 12 if larga else 0)
        T.text(surf, self.track.gp.upper(), (x0, 34), 26, T.TEXT, bold=True)
        T.text(surf, f"{self.track.name} - {self.track.length_km:.3f} km, "
                     f"{self.track.corners} curve", (x0, 68), 15, T.DIM)
        r = pygame.Rect(40, 110, w - 80, h - 220)
        mappa = pygame.Rect(r.x, r.y, int(r.w * 0.52), r.h)
        T.panel(surf, mappa, (13, 17, 24), radius=10, border=T.LINE)
        pts = trackdraw.fit_points(self.track, mappa.inflate(-40, -40))
        trackdraw.draw_track(surf, self.track, mappa, width=12, pts=pts)
        c = pygame.Rect(r.x + int(r.w * 0.54), r.y, int(r.w * 0.46), r.h)
        T.panel(surf, c, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, f.get("nome", "E-Prix").upper(), (c.x + 20, c.y + 18), 20,
               T.TEXT, bold=True)
        y = c.y + 52
        tec = FE.tecnico()
        for eti, val in (
                ("Durata", f"{f.get('durata_min')} minuti piu' un giro"),
                ("Pit Boost", "obbligatorio" if f.get("pit_boost") else "non previsto"),
                ("Potenza", f"{tec.get('potenza_gara_kw')} kW, "
                            f"{tec.get('potenza_attack_kw')} in Attack Mode"),
                ("Energia", f"{tec.get('batteria_kwh')} kWh"),
                ("Note del circuito", "")):
            T.text(surf, eti, (c.x + 20, y), 13, T.DIM_2)
            if val:
                T.text(surf, val, (c.right - 20, y), 13, T.TEXT, align="right")
            y += 24
        T.paragraph(surf, getattr(self.track, "nota", "") or "", (c.x + 20, y),
                    13, T.DIM, maxw=c.w - 40)
        q = self._riquadro_treno(w, h)
        T.text(surf, "I due treni da asciutto: uno e' andato nelle prove", (q.x, q.y - 24),
               13, T.DIM_2, maxw=q.w)
        T.paragraph(surf, EP.SCELTE_TRENO[self.treno][1], (q.x, q.bottom + 8), 13, T.DIM,
                    maxw=q.w)

    def _draw_fine(self, surf, w: int, h: int) -> None:
        T.text(surf, f"{self.track.gp.upper()} - RISULTATO", (40, 30), 24, T.TEXT,
               bold=True)
        r = pygame.Rect(40, 78, w - 80, h - 160)
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        y = r.y + 16
        T.text(surf, "POS  PILOTA", (r.x + 18, y), 11, T.DIM_2, bold=True)
        T.text(surf, "SQUADRA", (r.x + 240, y), 11, T.DIM_2, bold=True)
        T.text(surf, "DISTACCO", (r.x + 540, y), 11, T.DIM_2, bold=True, align="right")
        T.text(surf, "ENERGIA", (r.x + 620, y), 11, T.DIM_2, bold=True)
        T.text(surf, "ATTACK", (r.x + 710, y), 11, T.DIM_2, bold=True)
        T.text(surf, "BOOST", (r.x + 790, y), 11, T.DIM_2, bold=True)
        y += 22
        rh = max(16, min(26, (r.h - 60) / max(1, len(self.result_rows))))
        for riga in self.result_rows:
            mio = riga["squadra"] == getattr(self.gs.player, "fe_nome", "")
            col = T.TEXT if mio else T.DIM
            T.text(surf, str(riga["pos"]), (r.x + 40, y), 13, T.GOLD if mio else T.DIM_2,
                   align="right")
            T.text(surf, riga["name"], (r.x + 56, y), 13, col, bold=mio, maxw=170)
            T.text(surf, riga["squadra"], (r.x + 240, y), 12, col, maxw=300)
            if riga["status"] == "retired":
                T.text(surf, "RITIRATO", (r.x + 540, y), 12, T.BAD, align="right")
            elif riga["pos"] == 1:
                T.text(surf, _orologio(riga["tempo"]), (r.x + 540, y), 12, T.GOLD,
                       mono=True, align="right", bold=mio)
            else:
                meno = riga["giri_meno"]
                T.text(surf, f"+{meno} {'giro' if meno == 1 else 'giri'}" if meno
                       else f"+{riga['distacco']:.1f}s", (r.x + 540, y), 12, col,
                       mono=True, align="right")
            if riga["status"] != "retired":
                T.text(surf, f"{riga['energia'] * 100:.0f}%", (r.x + 620, y), 12, col)
                T.text(surf, str(riga["attack"]), (r.x + 720, y), 12, col)
                T.text(surf, "si" if riga["boost"] else "NO", (r.x + 800, y), 12,
                       col if riga["boost"] else T.BAD)
            y += rh

    # ------------------------------------------------------------- la gara viva
    def _alone_3d(self, driver_id):
        # chi ha l'Attack Mode acceso si vede: e' la cosa che cambia la gara
        e = next((x for x in self.sim.entrants if x.driver_id == driver_id), None)
        return (183, 96, 255) if e is not None and e.attack_attivo > 0 else None

    def handle(self, ev) -> None:
        if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.sim is not None
                and self.fase == "gara" and getattr(self, "_torre_testa", None) is not None
                and self._torre_testa.collidepoint(ev.pos)):
            self.cambia_torre()
            return
        semaforo = getattr(self, "semaforo", None)
        if semaforo is not None and semaforo.ferma and ev.type == pygame.MOUSEBUTTONDOWN:
            w, h = self.app.screen.get_size()
            if self._rect_gara(w, h)[0].collidepoint(ev.pos):
                semaforo.salta()
                return
        if getattr(self, "traguardo", None) is not None and ev.type == pygame.MOUSEBUTTONDOWN:
            self.traguardo = None
        if self.sim is not None and self.fase == "gara" and self._mano_3d(ev):
            return
        super().handle(ev)

    def _disegna_mappa(self, surf, vista) -> None:
        sim = self.sim
        self._senza_aiuto = True
        vive = [e for e in sim.order() if e.status != "retired"]
        quote = {e.driver_id: self.track.pos_at(e.lap_fraction(sim.track_len)) for e in vive}
        if self._in_3d():
            auto = [(e.driver_id, quote[e.driver_id], e.colour, e.is_player, e.code,
                     e.status == "pitting", e.is_player or e.position <= 3)
                    for e in reversed(vive)]
            if self._mappa_3d(surf, vista, auto):
                return
        pygame.draw.rect(surf, (10, 13, 32), vista)
        # sotto ai tasti della vista e sopra alla riga di cronaca
        vista = pygame.Rect(vista.x, vista.y + 34, vista.w, vista.h - 68)
        if self.pts is None or self.pts_rect != tuple(vista):
            self.pts = trackdraw.fit_points(self.track, vista.inflate(-30, -16))
            self.pts_rect = tuple(vista)
        trackdraw.draw_track(surf, self.track, vista, width=14, pts=self.pts)
        segnali.sulla_pista(surf, sim, self.track, lambda q: trackdraw.car_pos(self.pts, q, 0.0))
        self._etichette = []
        mezzo = max(0.0, trackdraw.nastro_px(self.track, vista, 14) / 2 - 1.0)
        lat = self._laterali(list(quote.items()), self._forzati_2d(quote, vista, mezzo))
        self._safety_car_2d(surf, mezzo)
        for e in reversed(vive):
            quota = quote[e.driver_id]
            x, y = trackdraw.car_pos(self.pts, quota, lat[e.driver_id] * mezzo)
            mio = e.is_player
            r = 7 if mio else 5
            if e.status == "pitting":
                pygame.draw.circle(surf, (90, 90, 100), (int(x), int(y)), r + 2)
            # chi ha l'Attack Mode acceso si vede: e' la cosa che cambia la gara
            if e.attack_attivo > 0:
                pygame.draw.circle(surf, (183, 96, 255), (int(x), int(y)), r + 3)
            pygame.draw.circle(surf, e.colour, (int(x), int(y)), r)
            pygame.draw.circle(surf, (10, 14, 20), (int(x), int(y)), r, 1)
            # la sigla solo se c'e' posto: quando due macchine sono incollate
            # il pallino basta, e due nomi sovrapposti non li legge nessuno
            if (mio or e.position <= 3) and self._spazio(int(x) + 9, int(y) - 8):
                T.text(surf, e.code, (int(x) + 9, int(y) - 8), 12,
                       T.TEXT if mio else T.DIM)

    def _spazio(self, x: int, y: int) -> bool:
        """Se in quel punto della mappa ci sta una sigla senza pestarne un'altra."""
        r = pygame.Rect(x - 2, y - 2, 34, 18)
        if any(r.colliderect(a) for a in self._etichette):
            return False
        self._etichette.append(r)
        return True
