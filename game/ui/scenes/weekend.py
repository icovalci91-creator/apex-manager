"""Weekend di gara: prove libere, qualifica, sprint e gara con vista 2D dal vivo."""
from __future__ import annotations

import time

import pygame

from ... import config as C
from ...core import ruoli, season as SEASON, settimana
from ...core import tyres as TY
from ...sim import session as S
from ...sim import hotlap as HOT
from ...sim.weekend import Weather
from ...sim import pace as PACE
from ...sim import benzina, gomme, lunghi
from ...sim import analisi as AN
from ...sim import muretto as MU
from .. import grafica_gara as GG
from .. import theme as T
from .. import bandiere, fx, trackdraw
from ..app import Scene
from ..mappa3d import Mappa3D
from .analisi import apri_analisi
from ..widgets import Button

SPEEDS = [0, 1, 4, 12, 40]
# "Simula fino alla fine": quanto tempo di calcolo per fotogramma (secondi)
SALTO_PER_FOTOGRAMMA = 0.03
SPEED_LABELS = ["II", "x1", "x4", "x12", "x40"]

# I colori del tabellone: viola il migliore di tutti, verde il migliore suo,
# giallo tutto il resto. Sono quelli della televisione, e si leggono senza
# doverli spiegare.
VIOLA = (183, 96, 255)
_SETT = {"viola": VIOLA, "verde": (53, 196, 106), "giallo": (245, 196, 80)}
_ZONA = {"lente": "curva lenta", "medie": "curva media", "veloci": "curva veloce",
         "trazione": "in trazione", "frenata": "in frenata",
         "rettilinei": "a tutto gas", "box": "corsia box"}

STAGE_LAB = {"prove": "PROVE LIBERE", "sq": "SPRINT QUALIFYING", "sprint": "SPRINT",
             "assetto": "ASSETTO E VETTURA", "qualifica": "QUALIFICA", "gara": "GARA",
             "fine": "RISULTATI"}


class WeekendScene(Mappa3D, Scene):
    def __init__(self, app):
        super().__init__(app)
        gs = app.gs
        self.gs = gs
        self.track = gs.next_track
        # un fine settimana lasciato a meta' si riprende da dov'era, anche dopo
        # aver ricaricato: se no la sprint si rigiocava e i punti si sommavano
        ripreso = gs.weekend
        if (ripreso is None or ripreso.track is not self.track
                or ripreso.gara != gs.round):
            ripreso = None
            # si parte: quello che in agenda era rimasto aperto si chiude adesso
            settimana.chiudi(gs)
            gs.weekend = S.WeekendState(track=self.track, gara=gs.round,
                                        weather=Weather.generate(self.track, gs.rng))
        self.ws = gs.weekend
        # il weekend comincia prima di scendere in pista: si scelgono le gomme.
        # Con la sprint in programma il fine settimana ha due qualifiche: la
        # Sprint Qualifying schiera la sprint, poi si rimette mano alla macchina
        # e la qualifica vera schiera il gran premio.
        self.stage = self.ws.fase if ripreso is not None else "gomme"
        # gomme|prove|sq|sprint|assetto|qualifica|gara|fine
        self.tyre_pick = TY.suggested(self.track)
        self.sim = None
        self.turno = None          # il turno in pista che si sta guardando
        self.speed_idx = 2
        self.result_rows = []
        self.sprint_rows = []
        self.sprint_notes = []
        self.pts = None
        self.pts_rect = None
        self._init_3d()
        self.applied = False
        # il foglio strategia: aperto sopra alla gara, e di chi si sta guardando
        self.piano_aperto = False
        self.piano_di = ""
        self.sprint_pending = self.track.sprint and not self.ws.sprint_done
        # la scena resta viva anche se si esce a cambiare l'assetto: il weekend
        # non si ricomincia da capo solo per essere passati dalla pagina Vettura
        app.weekend = self
        # il proprietario la gara la guarda: gomme, assetto e muretto sono di
        # chi e' pagato per farlo
        self.spettatore = not ruoli.decide(gs, "gara")
        if self.spettatore and self.stage == "gomme":
            TY.allocate(gs, self.ws, self.tyre_pick)
            self.stage = "prove"
        # la preparazione delle squadre del computer e' gia' stata fatta quando
        # il calendario e' avanzato: qui si corre e basta
        self.build()

    # ------------------------------------------------------------ costruzione
    def build(self) -> None:
        self.ws.fase = self.stage
        w, h = self.app.screen.get_size()
        self.widgets = []
        self.pts = None
        self.pts_rect = None
        self._mappa = None
        self._righe_torre = None
        if self.stage == "gomme":
            self._build_tyres(w, h)
        elif self.turno is not None:
            self._build_turno(w, h)
        elif self.sim is not None:
            self._build_race(w, h)
        else:
            self._build_prep(w, h)

    def _build_prep(self, w: int, h: int) -> None:
        bw, bh = 260, 44
        x = w - bw - 40
        y = h - 140
        if self.stage == "prove":
            tot = S.practice_sessions(self.track)
            self.widgets.append(Button((x, y - 56, bw, bh),
                                       f"Prove libere {min(tot, self.ws.practice_done + 1)}/{tot}",
                                       self.do_practice, "normal"))
            avanti = "Vai alla Sprint Qualifying" if self.sprint_pending else "Vai alla qualifica"
            self.widgets.append(Button((x, y, bw, bh), avanti, self.to_quali, "primary"))
            if not self.spettatore:
                self.widgets.append(Button((x - bw - 16, y, bw, bh), "Assetto e vettura",
                                           self.open_setup, "ghost"))
            self._build_distance(x - bw - 16, y - 56, bw)
            self._build_lunghi(self._riquadro_lunghi(w, h))
        elif self.stage == "sq":
            self.widgets.append(Button((x, y, bw, bh), "Disputa la Sprint Qualifying",
                                       self.do_sprint_quali, "primary"))
        elif self.stage == "assetto":
            # fra sprint e qualifica il parco chiuso si riapre: e' l'ultima
            # occasione per correggere quello che la sprint ha fatto vedere
            self.widgets.append(Button((x, y, bw, bh), "Vai alla qualifica",
                                       self.to_quali, "primary"))
            if not self.spettatore:
                self.widgets.append(Button((x - bw - 16, y, bw, bh), "Assetto e vettura",
                                           self.open_setup, "ghost"))
            self._bottone_analisi((x - 2 * (bw + 16), y, bw, bh), "Analisi della sprint")
        elif self.stage == "qualifica":
            self.widgets.append(Button((x, y, bw, bh), "Disputa la qualifica",
                                       self.do_quali, "primary"))
        elif self.stage in ("sprint", "gara"):
            lab = "Vai alla Sprint" if self.stage == "sprint" else "Vai in griglia"
            self.widgets.append(Button((x, y, bw, bh), lab, self.start_race, "primary"))
            if self.stage == "gara" and not self.spettatore:
                self.widgets.append(Button((x - bw - 16, y, bw, bh), "Confronta le strategie",
                                           self.confronta, "normal"))
        elif self.stage == "fine":
            self.widgets.append(Button((x, y, bw, bh), "Torna al quartier generale",
                                       self.finish, "primary"))
            self._bottone_analisi((x - bw - 16, y, bw, bh), "Analisi della gara")
        if self.stage != "fine":           # a gara finita non c'e' niente da abbandonare
            self.widgets.append(Button((40, h - 96, 180, 40), "Abbandona", self.app.pop,
                                       "ghost"))

    # ------------------------------------------------------------- gomme
    def _build_tyres(self, w: int, h: int) -> None:
        left = pygame.Rect(28, 92, w * 0.42, h - 190)
        self.tyre_buttons = []
        if not self.ws.tyres_published:
            y = left.y + 120
            for m in TY.MESCOLE:
                # ancorati al bordo destro del pannello: su finestre strette la
                # colonna "quanti set in tutto" arrivava a coprirli
                meno = Button((left.right - 250, y, 34, 30), "-")
                meno.on_click = (lambda k=m: self._bump(k, -1))
                piu = Button((left.right - 190, y, 34, 30), "+")
                piu.on_click = (lambda k=m: self._bump(k, +1))
                self.widgets += [meno, piu]
                y += 40
            self.widgets.append(Button((left.x + 20, left.bottom - 118, 240, 38),
                                       "Consiglio degli ingegneri", self.suggest_tyres,
                                       "ghost"))
            b = Button((left.x + 20, left.bottom - 68, 300, 44),
                       "Consegna la scelta", self.confirm_tyres, "primary")
            b.enabled = TY.is_valid(self.track, self.tyre_pick)[0]
            self.widgets.append(b)
        else:
            self.widgets.append(Button((w - 300, h - 140, 260, 44),
                                       "Vai alle prove libere", self.to_practice,
                                       "primary"))
        self.widgets.append(Button((40, h - 96, 180, 40), "Abbandona", self.app.pop, "ghost"))

    def _bottone_analisi(self, rect, scritta: str) -> None:
        if self.gs.analisi:
            self.widgets.append(Button(rect, scritta, lambda: apri_analisi(self.app), "normal"))

    def _bump(self, mescola: str, verso: int) -> None:
        n = self.tyre_pick.get(mescola, 0) + verso
        liberi = TY.free_sets(self.track)
        usati = sum(self.tyre_pick.values()) - self.tyre_pick.get(mescola, 0)
        self.tyre_pick[mescola] = max(0, min(liberi - usati, n))
        self.build()

    def suggest_tyres(self) -> None:
        self.tyre_pick = TY.suggested(self.track)
        self.build()

    def confirm_tyres(self) -> None:
        ok, why = TY.is_valid(self.track, self.tyre_pick)
        if not ok:
            self.app.toast(why)
            return
        TY.allocate(self.gs, self.ws, self.tyre_pick)
        self.app.toast("Scelte consegnate: adesso sono pubbliche per tutti.")
        self.build()

    def to_practice(self) -> None:
        self.stage = "prove"
        self.build()

    DISTANCES = [0.25, 0.50, 0.75, 1.00]

    def _build_distance(self, x: int, y: int, bw: int) -> None:
        """Scelta della durata della gara, in percentuale su quella reale."""
        self.dist_label_at = (x, y - 22)
        n = len(self.DISTANCES)
        gap = 6
        cw = (bw - gap * (n - 1)) / n
        for i, f in enumerate(self.DISTANCES):
            b = Button((x + i * (cw + gap), y, cw, 34), f"{f * 100:.0f}%", style="tab")
            b.on_click = (lambda v=f: self.set_distance(v))
            b.active = abs(self.gs.race_distance - f) < 0.01
            self.widgets.append(b)

    def set_distance(self, value: float) -> None:
        self.gs.race_distance = value
        laps = S.race_laps(self.gs, self.track, "gp")
        self.app.toast(f"Gare al {value * 100:.0f}%: {self.track.gp} su {laps} giri")
        self.build()

    def _build_race(self, w: int, h: int) -> None:
        bx = 40
        by = h - 74
        for i, lab in enumerate(SPEED_LABELS):
            b = Button((bx + i * 62, by, 56, 34), lab, style="tab")
            b.on_click = (lambda i=i: self.set_speed(i))
            b.active = (i == self.speed_idx)
            self.widgets.append(b)
        # I comandi della squadra, in fondo. Su una finestra stretta le
        # etichette si accorciano invece di uscire dal bordo: sono cinque
        # pulsanti e devono starci tutti, perche' toglierne uno vuol dire
        # togliere una cosa che si puo' fare
        x = bx + 5 * 62 + 16
        corta = w < 1180
        nostre = [e for e in self.sim.entrants
                  if e.team_id == self.gs.player_team and e.status == "running"]
        delegata = self.delegato()
        comandi = [
            ("FINE" if corta else "Simula fino alla fine", 78 if corta else 176,
             self.skip_to_end, "ghost", False, True, ""),
            ("PIANO", 80 if corta else 92, self.apri_piano, "tab",
             self.piano_aperto, True, "Il foglio strategia: le soste, e da li' si "
                                      "riscrivono"),
            ("TEAM PR." if corta else "TEAM PRINCIPAL", 112 if corta else 168,
             self.delega, "tab", delegata, True,
             "La gara la gestisce lui: ordini, soste, passo, energia"),
        ]
        if len(nostre) >= 2:
            comandi.append(("SCAMBIO", 90 if corta else 100, self.chiedi_scambio,
                            "normal", False, not delegata,
                            "Lascialo passare: si chiede, non si impone"))
            comandi.append(("FERMI" if corta else "TIENI LE POSIZIONI",
                            78 if corta else 152, self.tieni_posizioni, "tab",
                            all(e.tieni_posizioni for e in nostre), not delegata,
                            "Fra le nostre due non si combatte piu'"))
        for lab, larg, cb, stile, attivo, acceso, tip in comandi:
            b = Button((x, by, larg, 34), lab, cb, stile, tip=tip)
            b.active = attivo
            b.enabled = acceso
            self.widgets.append(b)
            x += larg + 8
        if self.piano_aperto:
            # con il foglio aperto dietro non si clicca niente: e' un pannello
            # sopra alla gara, non una finestra da cui sfuggono i click
            self._build_piano(w, h)
            return
        mappa, _riga, torre = self._race_rects(w, h)
        self._comandi_vista(pygame.Rect(torre.right + 4, mappa.y, mappa.right - torre.right - 4,
                                        mappa.h))
        # i comandi dell'energia stanno dentro al pannello della vettura, che
        # e' dove si guardano i megajoule: non in fondo insieme a tutto il resto
        from ...sim import energia as EN
        for e, r in self._pannelli_barra(w, h):
            px, xm, yy = self._comandi_barra(r)
            mia = not e.delegato
            for modo in EN.MODI:
                b = Button((px, yy, 46, 20), EN.ETICHETTA[modo][:3], style="tab")
                b.on_click = (lambda k=e.driver_id, m=modo: self.set_energia(k, m))
                b.active = (e.energy_mode == modo)
                b.enabled = mia
                self.widgets.append(b)
                px += 49
            # i due modi di rimettere energia in cassa: alzando il piede o
            # tenendo il gas spalancato
            for chiave, lab, acceso in (("lift", "L&C", e.lift_coast),
                                        ("super", "SUP", e.superclip)):
                b = Button((px, yy, 46, 20), lab, style="tab")
                b.on_click = (lambda k=e.driver_id, c=chiave: self.set_energia(k, c))
                b.active = acceso
                b.enabled = mia
                self.widgets.append(b)
                px += 49
            # e le mappature del motore, che sono l'altra manopola
            for mappa in EN.MAPPE:
                b = Button((xm, yy, 54, 20), EN.CORTO_MAPPA[mappa], style="tab")
                b.on_click = (lambda k=e.driver_id, m=mappa: self.set_mappa(k, m))
                b.active = (e.mappa == mappa)
                b.enabled = mia
                self.widgets.append(b)
                xm += 57
            self._comandi_ordini(e, r)

    # --------------------------------------------------------------- ordini
    def _comandi_ordini(self, e, r) -> None:
        """La riga degli ordini dentro al pannello: cosa si chiede al pilota.

        Sta li' e non in fondo insieme a tutto il resto perche' e' la cosa che
        si guarda insieme a gomme, benzina e batteria: un ordine si sceglie
        vedendo quanta gomma resta, non guardando l'orologio.
        """
        due = self.due_righe()
        mia = not e.delegato
        x = r.x + 16
        y = r.y + 130
        largo = (46 if r.w >= 430 else 40) if due else 38
        for chiave in MU.ELENCO:
            b = Button((x, y, largo, 20), MU.ORDINI[chiave]["corto"], style="tab",
                       tip=MU.ORDINI[chiave]["nota"])
            b.on_click = (lambda k=e.driver_id, o=chiave: self.set_ordine(k, o))
            b.active = (e.ordine == chiave)
            b.enabled = mia
            self.widgets.append(b)
            x += largo + 3
        # passo e sosta: sotto se c'e' spazio, di fianco se non ce n'e'
        self._comandi_sosta(e, r, y if not due else r.y + 154,
                            (x + 12) if not due else (r.x + 62), due)
        # e se il pilota ha chiesto qualcosa alla radio, le due risposte
        # stanno li' dove si legge la domanda: non in un menu da cercare
        if e.domanda:
            larghe = 104 if r.w >= 430 else 88
            qx = r.right - 16
            for k, (lab, chiave) in enumerate(reversed(e.domanda["opzioni"])):
                qx -= larghe
                stile = "normal" if k else "primary"
                self.widgets.append(Button(
                    (qx, r.bottom - 28, larghe, 24), lab,
                    (lambda d=e.driver_id, c=chiave: self.rispondi(d, c)), stile))
                qx -= 6

    # -------------------------------------------------------- foglio strategia
    # Le mescole fra cui gira il foglio, in ordine di durezza. Le due da acqua
    # ci sono perche' una sosta programmata sotto la pioggia annunciata e' una
    # cosa che si scrive prima, non un'emergenza da risolvere in corsa.
    MESCOLE_PIANO = ("soft", "medium", "hard", "inter", "wet")
    PIANO_W = 520
    PIANO_RIGA = 30

    def piano_rect(self, w: int, h: int):
        alto = 150 + self.PIANO_RIGA * 5
        return pygame.Rect((w - self.PIANO_W) // 2, max(70, (h - alto) // 2 - 30),
                           self.PIANO_W, alto)

    def apri_piano(self) -> None:
        self.piano_aperto = not self.piano_aperto
        if self.piano_aperto and not self.piano_di:
            nostre = self._nostre()
            self.piano_di = nostre[0].driver_id if nostre else ""
        self.build()

    def _nostre(self) -> list:
        if not self.sim:
            return []
        return [e for e in self.sim.entrants if e.team_id == self.gs.player_team]

    def _pilota_piano(self):
        for e in self._nostre():
            if e.driver_id == self.piano_di:
                return e
        return None

    def _build_piano(self, w: int, h: int) -> None:
        """I comandi del foglio: una riga per sosta, e si sposta a mano."""
        r = self.piano_rect(w, h)
        nostre = self._nostre()
        e = self._pilota_piano()
        if e is None:
            return
        x = r.x + 16
        for n in nostre:
            b = Button((x, r.y + 44, 118, 26), n.code + f"  P{n.position}", style="tab")
            b.on_click = (lambda k=n.driver_id: self.piano_su(k))
            b.active = (n.driver_id == self.piano_di)
            self.widgets.append(b)
            x += 126
        b = Button((r.right - 16 - 150, r.y + 44, 150, 26), "PIANO BLOCCATO", style="tab",
                   tip="Il muretto non sposta piu' le soste per undercut o overcut")
        b.on_click = self.blocca_piano
        b.active = e.piano_bloccato
        self.widgets.append(b)
        y = r.y + 92
        for i, (giro, comp) in enumerate(list(e.plan)[:5]):
            self.widgets.append(Button((r.x + 100, y, 28, 24), "-",
                                       (lambda k=i: self.sposta_sosta(k, -1)), "tab"))
            self.widgets.append(Button((r.x + 132, y, 28, 24), "+",
                                       (lambda k=i: self.sposta_sosta(k, +1)), "tab"))
            bx = r.x + 176
            for m in self.MESCOLE_PIANO:
                b = Button((bx, y, 26, 24), C.COMPOUNDS[m]["label"][0].upper(), style="tab")
                b.on_click = (lambda k=i, mm=m: self.mescola_sosta(k, mm))
                b.active = (m == comp)
                self.widgets.append(b)
                bx += 29
            self.widgets.append(Button((r.right - 16 - 60, y, 60, 24), "TOGLI",
                                       (lambda k=i: self.togli_sosta(k)), "ghost"))
            y += self.PIANO_RIGA
        if len(e.plan) < 5:
            if not e.plan:
                y += self.PIANO_RIGA          # sotto a "nessuna sosta in programma"
            self.widgets.append(Button((r.x + 16, y + 4, 150, 26), "+ aggiungi sosta",
                                       self.aggiungi_sosta, "normal"))
        self.widgets.append(Button((r.right - 16 - 96, r.bottom - 42, 96, 30), "CHIUDI",
                                   self.apri_piano, "primary"))

    def piano_su(self, driver_id: str) -> None:
        self.piano_di = driver_id
        self.build()

    def blocca_piano(self) -> None:
        e = self._pilota_piano()
        if e is not None:
            e.piano_bloccato = not e.piano_bloccato
        self.build()

    def sposta_sosta(self, i: int, verso: int) -> None:
        e = self._pilota_piano()
        if e is None or i >= len(e.plan):
            return
        giro, comp = e.plan[i]
        giro = max(e.lap + 1, min(self.sim.laps - 1, giro + verso))
        e.plan[i] = (giro, comp)
        e.plan.sort()
        self.build()

    def mescola_sosta(self, i: int, mescola: str) -> None:
        e = self._pilota_piano()
        if e is None or i >= len(e.plan):
            return
        e.plan[i] = (e.plan[i][0], mescola)
        self.build()

    def togli_sosta(self, i: int) -> None:
        e = self._pilota_piano()
        if e is None or i >= len(e.plan):
            return
        del e.plan[i]
        self.build()

    def aggiungi_sosta(self) -> None:
        e = self._pilota_piano()
        if e is None:
            return
        ultimo = e.plan[-1][0] if e.plan else e.lap
        giro = max(e.lap + 1, min(self.sim.laps - 1, ultimo + 12))
        e.plan.append((giro, self.sim._pick_compound(e)))
        e.plan.sort()
        self.build()

    def _comandi_sosta(self, e, r, y: int, px: int, due: bool) -> None:
        """Il passo e la sosta: le due manopole che si toccano di continuo.

        Il passo e' risparmia, lascia fare al muretto, attacca. Quello di mezzo
        non e' "normale", e' "decidi tu": il muretto guarda quanta benzina resta
        e chi si ha intorno, e stringe o allunga da solo.
        """
        largo_p = 30 if due else 24
        mia = not e.delegato
        attuale = self._passo_di(e.driver_id)
        for lab, val in (("-", 0.90), ("=", None), ("+", 1.10)):
            b = Button((px, y, largo_p, 20), lab, style="tab")
            b.on_click = (lambda k=e.driver_id, v=val: self.set_push(k, v))
            b.active = (val == attuale)
            b.enabled = mia
            self.widgets.append(b)
            px += largo_p + 3
        # e la sosta: il box e con che gomma. Sceglierla e' meta' dell'undercut,
        # e fino a ieri la sceglieva il muretto da solo
        mescole = self._mescole_box()
        largo_m = 26 if due else 22
        serve = 44 + 6 + len(mescole) * (largo_m + 3)
        if r.right - 16 - serve < px + 20:
            mescole = ()
            serve = 44
        bx = r.right - 16 - serve
        b = Button((bx, y, 44, 20), "BOX", (lambda k=e.driver_id: self.force_pit(k)),
                   "normal", tip="Box al prossimo passaggio, gomma scelta dal muretto")
        b.enabled = mia
        self.widgets.append(b)
        bx += 50
        for m in mescole:
            resta = (TY.in_casa(e) or {}).get(m)
            b = Button((bx, y, largo_m, 20), C.COMPOUNDS[m]["label"][0].upper(),
                       style="tab",
                       tip=f"Box con {C.COMPOUNDS[m]['label'].lower()}"
                           + (f": {resta} set buoni" if resta is not None else ""))
            b.on_click = (lambda k=e.driver_id, mm=m: self.force_pit(k, mm))
            b.active = (e.tyre == m)
            b.enabled = mia
            self.widgets.append(b)
            bx += largo_m + 3

    def _mescole_box(self) -> tuple:
        """Che gomme ha senso montare adesso: dipende da quanta acqua c'e'."""
        bagnato = getattr(self.sim, "bagnato", 0.0)
        if bagnato > 0.42:
            return ("inter", "wet")
        if bagnato > 0.06:
            return ("medium", "inter", "wet")
        return ("soft", "medium", "hard")

    def set_ordine(self, driver_id: str, ordine: str) -> None:
        """Cosa si chiede al pilota da qui in avanti."""
        if not self.sim:
            return
        for e in self.sim.entrants:
            if e.driver_id != driver_id:
                continue
            e.ordine = "libero" if e.ordine == ordine else ordine
            e.ordine_da = e.lap
            self.sim.radio_say(e, MU.ORDINI[e.ordine]["radio"], "muretto")
        self.build()

    def delegato(self) -> bool:
        """Se la gara e' in mano al Team Principal."""
        if not self.sim:
            return False
        nostre = [e for e in self.sim.entrants if e.is_player]
        return bool(nostre) and all(e.delegato for e in nostre)

    def delega(self) -> None:
        """Passa la gara al Team Principal, o se la riprende il giocatore.

        Delegando si molla tutto: gli ordini, le soste, il passo, l'energia e
        le mappature tornano al muretto, e le manopole che si erano toccate si
        rimettono su "decide lui". Non e' mezzo delegare: o la gara e' tua o e'
        sua, se no non si capisce piu' di chi e' la colpa.
        """
        if not self.sim:
            return
        if self.spettatore and self.delegato():
            self.app.toast(f"Il muretto e' di {ruoli.capo(self.gs.player)}: tu la guardi.")
            return
        acceso = not self.delegato()
        for e in self.sim.entrants:
            if not e.is_player:
                continue
            e.delegato = acceso
            if acceso:
                e.passo_manuale = None
                e.energy_manual = False
                e.mappa_manuale = False
                e.domanda = None
                e.ordine = "libero"
                e.ordine_da = -99
        capo = self.gs.player._s("head_of_strategy", "strategy", 60.0)
        if acceso:
            self.app.toast(f"Gara al Team Principal. Capo strategia: {capo:.0f}.")
        else:
            self.app.toast("Il muretto torna a te.")
        self.build()

    def chiedi_scambio(self) -> None:
        """"Lascialo passare": si chiede, e poi si vede cosa risponde."""
        if not self.sim:
            return
        nostre = [e for e in self.sim.entrants
                  if e.team_id == self.gs.player_team and e.status == "running"]
        if len(nostre) < 2:
            return
        nostre.sort(key=lambda e: e.position)
        davanti, dietro = nostre[0], nostre[1]
        risposta = MU.chiedi_scambio(self.sim, davanti, dietro)
        self.sim.radio_say(davanti, f"Lascia passare {dietro.code}.", "muretto")
        if risposta:
            self.sim.radio_say(davanti, risposta, "pilota")
        self.app.toast(f"{davanti.name}: {risposta}" if risposta else "Ordine dato.")
        self.build()

    def tieni_posizioni(self) -> None:
        """Le posizioni sono queste: fra le nostre due non si combatte piu'."""
        if not self.sim:
            return
        nostre = [e for e in self.sim.entrants if e.team_id == self.gs.player_team]
        acceso = not all(e.tieni_posizioni for e in nostre if e.status == "running")
        for e in nostre:
            e.tieni_posizioni = acceso
            if acceso:
                MU.chiudi_scambio(e)
        for e in nostre:
            self.sim.radio_say(e, "Tenete le posizioni." if acceso
                               else "Siete liberi di correre.", "muretto")
        self.app.toast("Ordine di tenere le posizioni." if acceso
                       else "Piloti liberi di correre.")
        self.build()

    def rispondi(self, driver_id: str, scelta: str) -> None:
        """La risposta alla domanda che il pilota ha fatto alla radio."""
        if self.sim:
            self.sim.rispondi(driver_id, scelta)
        self.build()

    def _comandi_barra(self, r):
        """Dove stanno i pulsanti dentro al pannello: energia, mappature, riga."""
        return r.x + 16, r.right - 16 - 168, r.y + 104

    def set_mappa(self, driver_id: str, mappa: str) -> None:
        """La mappatura del motore la sceglie il muretto, e da qui in poi resta."""
        if not self.sim:
            return
        from ...sim import energia
        for e in self.sim.entrants:
            if e.driver_id != driver_id:
                continue
            e.mappa = mappa
            e.mappa_manuale = True
            e.mappa_delta = energia.passo_mappa(self.sim, e)
            self.sim.radio_say(e, f"Mappa {energia.ETICHETTA_MAPPA[mappa].lower()}.",
                               "muretto")
        self.build()

    def set_energia(self, driver_id: str, modo: str) -> None:
        """Il muretto prende in mano la batteria: da qui non decide piu' da solo."""
        if not self.sim:
            return
        from ...sim import energia
        for e in self.sim.entrants:
            if e.driver_id != driver_id:
                continue
            if modo == "lift":
                e.lift_coast = not e.lift_coast
            elif modo == "super":
                e.superclip = not e.superclip
            else:
                e.energy_mode = modo
            e.energy_manual = True
            if modo == "lift":
                nome = "lift and coast " + ("acceso" if e.lift_coast else "spento")
            elif modo == "super":
                nome = "ricarica a gas spalancato " + ("accesa" if e.superclip else "spenta")
            else:
                nome = energia.ETICHETTA[modo].lower()
            self.sim.radio_say(e, f"Passiamo a {nome}.", "muretto")
        self.build()

    def on_resize(self) -> None:
        self.build()

    def enter(self) -> None:
        # si puo' rientrare dopo essere passati dalla pagina Vettura: la
        # finestra potrebbe essere cambiata, e i pulsanti vanno rifatti
        self.build()

    # ------------------------------------------------------------------ azioni
    def open_setup(self) -> None:
        """Torna alla pagina Vettura senza chiudere il weekend.

        La scena resta appesa all'app: rientrando dal pulsante "Vai al weekend"
        si riprende da dove si era, con le gomme gia' consegnate e le prove
        gia' fatte.
        """
        from .shell import GameShell
        for s in self.app.scenes:
            if isinstance(s, GameShell):
                s.go("car")
                self.app.pop()
                return

    def do_practice(self) -> None:
        if self.ws.practice_done >= S.practice_sessions(self.track):
            self.app.toast("Prove libere terminate: in un weekend sprint ce n'e' una sola."
                           if self.track.sprint else "Prove libere terminate.")
            return
        self.turno = HOT.LapSession(self.gs, self.ws, "prove")
        self.speed_idx = 3
        self.build()

    def to_quali(self) -> None:
        # dalle prove libere di un weekend sprint non si va in qualifica: prima
        # c'e' la Sprint Qualifying, e la qualifica arriva dopo la sprint
        self.stage = "sq" if (self.sprint_pending and self.stage == "prove") else "qualifica"
        self.build()

    def do_sprint_quali(self) -> None:
        self.turno = HOT.LapSession(self.gs, self.ws, "sprint")
        self.speed_idx = 3
        self.build()

    def do_quali(self) -> None:
        self.turno = HOT.LapSession(self.gs, self.ws, "gp")
        self.speed_idx = 3
        self.build()

    def _gara_pronta(self, kind: str):
        """La gara schierata. Chi ha confrontato le strategie l'ha gia': e'
        quella, col piano che ha scelto."""
        if getattr(self, "sim_pronta", None) is None:
            self.sim_pronta = S.make_race(self.gs, self.ws, kind=kind)
        return self.sim_pronta

    def confronta(self) -> None:
        from .strategia import StrategiaScene
        self.app.push(StrategiaScene(self.app, self._gara_pronta("gp")))

    def start_race(self) -> None:
        kind = "sprint" if self.stage == "sprint" else "gp"
        self.sim = self._gara_pronta(kind)
        self.sim_pronta = None
        self.applied = False
        self.salto = False
        if self.spettatore and not self.delegato():
            self.delega()
        # si parte dal semaforo: cinque rosse, e poi via
        self.semaforo = fx.Semaforo(self.gs.round * 31 + len(kind))
        self.speed_idx = 2
        self.build()

    def set_speed(self, i: int) -> None:
        self.speed_idx = i
        self.build()

    def skip_to_end(self) -> None:
        """La gara fino in fondo, ma senza fermare lo schermo: prima si faceva
        tutta in un colpo e il gioco restava immobile per qualche secondo.
        Adesso scorre a tutta velocita' sotto gli occhi (vedi `update`)."""
        self.semaforo = None
        if self.sim:
            self.salto = True

    def force_pit(self, driver_id: str, mescola: str = "") -> None:
        """Box al prossimo passaggio, con la gomma che si vuole.

        Senza mescola la sceglie il muretto come ha sempre fatto; con la
        mescola la sceglie il giocatore, ed e' li' che l'undercut smette di
        essere una cosa che capita e diventa una cosa che si decide.
        """
        if not self.sim:
            return
        for e in self.sim.entrants:
            if e.driver_id == driver_id and e.status == "running":
                comp = mescola or self.sim._pick_compound(e)
                e.box_richiesto = comp
                self.app.toast(f"{e.name}: box, {C.COMPOUNDS[comp]['label'].lower()}.")
        self.build()

    def _passo_di(self, driver_id: str):
        """Come e' impostato il passo di quella vettura: None = lo fa il muretto."""
        if not self.sim:
            return None
        for e in self.sim.entrants:
            if e.driver_id == driver_id:
                return e.passo_manuale
        return None

    def set_push(self, driver_id: str, value: float | None) -> None:
        """Il passo lo prende in mano il giocatore, o lo si ridà al muretto."""
        if not self.sim:
            return
        for e in self.sim.entrants:
            if e.driver_id == driver_id:
                e.passo_manuale = value
                if value is not None:
                    e.push_mode = value
        self.build()

    def finish(self) -> None:
        self.app.weekend = None
        self.app.pop()
        from .shell import GameShell
        if isinstance(self.app.scene, GameShell):
            self.app.scene.enter()
        if self.gs.pending_votes and self.gs.phase != "offseason":
            from .commission import CommissionScene
            self.app.push(CommissionScene(self.app))

    # ------------------------------------------------------------------- loop
    def in_pista(self) -> bool:
        """C'e' un turno o una gara in corso: la musica tace, si sente la pista."""
        return bool((self.sim and not self.sim.finished)
                    or (self.turno and not self.turno.finita))

    def update(self, dt: float) -> None:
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
                # col rosso acceso non si muove nessuno
                return
        if self.turno and not self.turno.finita:
            mult = SPEEDS[self.speed_idx]
            if mult:
                # a passo troppo largo il turno salterebbe interi pezzi di
                # giro: si avanza a spezzoni, come per la gara
                step = dt * mult
                n = max(1, int(step / 2.0) + 1)
                for _ in range(n):
                    self.turno.update(step / n)
            if self.turno.finita:
                self._on_turno_end()
            return
        if self.sim and not self.sim.finished:
            if getattr(self, "salto", False):
                # avanti a passi da un secondo, quanti ne stanno in un
                # fotogramma: lo schermo resta vivo e la gara corre
                fine = time.perf_counter() + SALTO_PER_FOTOGRAMMA
                while not self.sim.finished and time.perf_counter() < fine:
                    self.sim.update(1.0)
            else:
                mult = SPEEDS[self.speed_idx]
                if mult:
                    step = dt * mult
                    n = max(1, int(step / 0.6) + 1)
                    for _ in range(n):
                        self.sim.update(step / n)
            if self.sim.finished:
                self.salto = False
                self._on_race_end()

    def _on_race_end(self) -> None:
        if self.applied or not self.sim:
            return
        self.applied = True
        kind = self.sim.kind
        SEASON.apply_result(self.gs, self.ws, self.sim, kind=kind)
        win = self.sim.result_order()[0]
        dove = f"Sprint di {self.track.gp}" if kind == "sprint" else self.track.gp
        # la bandiera a scacchi; e se una delle nostre e' sul podio, la festa
        podio = any(e.team_id == self.gs.player_team for e in self.sim.result_order()[:3])
        squadra = self.gs.teams.get(win.team_id)
        self.traguardo = fx.Traguardo(
            f"VINCE {win.name.upper()}",
            f"{dove}  -  {squadra.short if squadra else ''}",
            festa=podio, colore=T.hex_rgb(squadra.colour) if squadra else T.ACCENT,
            seme=self.gs.round)
        self.gs.push(f"{dove}: vince {win.name} ({self.gs.teams[win.team_id].short}).", "gara")
        self.result_rows = self.sim.result_order()
        self.gs.analisi = AN.da_gara(self.gs, self.sim, dove)
        if kind == "sprint":
            self.sprint_pending = False
            self.ws.sprint_done = True
            self.sprint_rows = self.result_rows
            # la gara ha detto qualcosa sulla macchina: si arriva alla qualifica
            # sapendone di piu', e c'e' ancora tempo per cambiare
            self.sprint_notes = S.learn_from_sprint(self.gs, self.ws)
            self.sim = None
            self.stage = "assetto"
            self.build()
        else:
            SEASON.after_race(self.gs)
            self.stage = "fine"
            self.sim = None
            self.build()
        self.app.autosalva()

    # ------------------------------------------------------------------ draw
    def draw(self, surf) -> None:
        if self.stage == "gomme":
            self._draw_tyres(surf)
            super().draw(surf)
            return
        if self.turno:
            self._draw_turno(surf)
        elif self.sim:
            # la gara si guarda come in televisione, anche nel carattere
            with T.stile_tv():
                self._draw_race(surf)
                super().draw(surf)
        else:
            self._draw_prep(surf)
        if not self.sim or self.turno:
            super().draw(surf)
        w, h = surf.get_size()
        if getattr(self, "semaforo", None) is not None and self.sim:
            self.semaforo.draw(surf, self._race_rects(w, h)[0])
        if getattr(self, "traguardo", None) is not None:
            self.traguardo.draw(surf, surf.get_rect())

    # ------------------------------------------------------------ preparazione
    @staticmethod
    def _mescola_in_breve(track, mescola: str) -> str:
        """Il numero della mescola e quanto vale in gara contro la media."""
        nome = TY.GAMMA[TY.nomination(track)[mescola] - 1]
        if mescola == "medium":
            return nome
        d = TY.distacco_gara(track, mescola) * float(getattr(track, "grip_rel", 1.0))
        return f"{nome}  {d:+.1f} s"

    def _draw_tyres(self, surf) -> None:
        w, h = surf.get_size()
        gs, tr, ws = self.gs, self.track, self.ws
        pygame.draw.rect(surf, T.PANEL_2, (0, 0, w, 72))
        T.text(surf, tr.gp.upper(), (28, 12), 24, T.TEXT, bold=True)
        T.text(surf, f"{tr.name} - mescole portate dal fornitore: "
                     f"{TY.nomination_label(tr)}"
                     + (f", massimo {TY.limite(tr)} giri per treno" if TY.limite(tr) else ""),
               (28, 42), 14, T.DIM)
        T.text(surf, "SCELTA DELLE GOMME", (w - 28, 20), 22, T.ACCENT, bold=True,
               align="right")

        left = pygame.Rect(28, 92, w * 0.42, h - 190)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "LA NOSTRA SCELTA", (left.x + 20, left.y + 16), 12, T.DIM_2, bold=True)
        liberi = TY.free_sets(tr)
        messi = sum(self.tyre_pick.values())
        nom = TY.nomination(tr)
        T.text(surf, f"{liberi} set liberi, piu' i {sum(TY.OBBLIGATORI.values())} "
                     f"del regolamento", (left.x + 20, left.y + 44), 13, T.DIM,
               maxw=left.w - 170)
        T.text(surf, f"assegnati {messi} su {liberi}", (left.right - 20, left.y + 44), 13,
               T.OK if messi == liberi else T.WARN, bold=True, align="right")

        y = left.y + 120
        for m in TY.MESCOLE:
            n = self.tyre_pick.get(m, 0)
            tot = n + TY.OBBLIGATORI[m]
            col = {"soft": (225, 6, 0), "medium": (255, 214, 0),
                   "hard": (235, 235, 235)}[m]
            pygame.draw.circle(surf, col, (left.x + 34, y + 15), 11, 4)
            T.text(surf, TY.LABEL[m], (left.x + 56, y + 6), 16, T.TEXT, bold=True)
            T.text(surf, self._mescola_in_breve(tr, m), (left.x + 150, y + 8), 13, T.DIM,
                   maxw=left.w - 380)
            if not ws.tyres_published:
                T.text(surf, f"{n}", (left.right - 200, y + 4), 18, T.TEXT, bold=True,
                       align="right")
            T.text(surf, f"{tot} set in tutto", (left.right - 20, y + 8), 13, T.DIM,
                   align="right")
            y += 40

        if not ws.tyres_published:
            T.text(surf, "Chi carica morbide fa un giro secco migliore e finisce le gomme",
                   (left.x + 20, left.bottom - 176), 12, T.DIM_2, maxw=left.w - 40)
            T.text(surf, "in gara; chi carica dure vive peggio il venerdi' e meglio la",
                   (left.x + 20, left.bottom - 160), 12, T.DIM_2, maxw=left.w - 40)
            T.text(surf, "domenica. Consegnata la scelta non si torna indietro.",
                   (left.x + 20, left.bottom - 144), 12, T.DIM_2, maxw=left.w - 40)
        else:
            T.text(surf, "Scelta consegnata e pubblicata.", (left.x + 20, left.bottom - 144),
                   13, T.OK, maxw=left.w - 40)

        right = pygame.Rect(w * 0.44 + 28, 92, w * 0.56 - 60, h - 190)
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "SCELTE DI TUTTI", (right.x + 20, right.y + 16), 12, T.DIM_2, bold=True)
        if not ws.tyres_published:
            T.text(surf, "Le scelte si consegnano insieme e vengono pubblicate tutte",
                   (right.x + 20, right.y + 60), 14, T.DIM, maxw=right.w - 40)
            T.text(surf, "in una volta: finche' non consegniamo la nostra, cosa hanno",
                   (right.x + 20, right.y + 80), 14, T.DIM, maxw=right.w - 40)
            T.text(surf, "in mano gli altri non lo sa nessuno.",
                   (right.x + 20, right.y + 100), 14, T.DIM, maxw=right.w - 40)
            return
        T.text(surf, "morbide   medie   dure", (right.right - 20, right.y + 16), 11,
               T.DIM_2, align="right")
        yy = right.y + 46
        ordine = sorted(gs.teams.values(), key=lambda t: t.last_position)
        for team in ordine:
            st = TY.full_stock_from(ws.tyre_choice.get(team.id, {}))
            mio = team.is_player
            T.panel(surf, (right.x + 16, yy, right.w - 32, 26),
                    T.PANEL_3 if mio else T.PANEL_2, radius=6)
            pygame.draw.rect(surf, T.hex_rgb(team.colour), (right.x + 20, yy + 5, 3, 16))
            T.text(surf, team.short, (right.x + 32, yy + 5), 14,
                   T.TEXT if mio else T.DIM, bold=mio, maxw=right.w * 0.4)
            x = right.right - 150
            for m, col in (("soft", (225, 6, 0)), ("medium", (255, 214, 0)),
                           ("hard", (235, 235, 235))):
                T.text(surf, f"{st[m]}", (x, yy + 5), 15, col, bold=True, align="right")
                x += 48
            yy += 30

    def _draw_prep(self, surf) -> None:
        w, h = surf.get_size()
        gs, tr, ws = self.gs, self.track, self.ws
        pygame.draw.rect(surf, T.PANEL_2, (0, 0, w, 72))
        T.text(surf, tr.gp.upper(), (28, 12), 24, T.TEXT, bold=True)
        # nelle fasi della sprint la distanza che conta e' quella della sprint
        if self.stage in ("sq", "sprint"):
            dist = f"sprint su {S.race_laps(gs, tr, 'sprint')} giri"
        else:
            laps = S.race_laps(gs, tr, "gp")
            dist = f"{laps} giri" if laps == tr.laps else f"{laps} giri su {tr.laps}"
        # il programma del weekend occupa la destra della barra: la riga delle
        # condizioni si ferma prima invece di finirci sopra
        largo = self._programma(surf, w)
        T.text(surf, f"{tr.name} - {tr.length_km:.3f} km - {dist} - {ws.weather.label}, "
                     f"{ws.weather.air_temp:.0f}C aria, {ws.weather.track_temp:.0f}C "
                     f"asfalto, vento {ws.weather.wind:.0f} km/h",
               (28, 42), 14, T.DIM, maxw=w - 68 - largo)
        # se un componente contingentato e' agli sgoccioli lo si deve sapere
        # prima di scendere in pista, non quando si rompe
        from ...core import penalties as PEN
        allarmi = []
        for d in gs.lineup_of(gs.player_team):
            if d.pu_wear <= PEN.SOGLIA_ROTTURA:
                allarmi.append(f"{d.short}: power unit al {d.pu_wear:.0f}%")
            if d.gearbox_wear <= PEN.SOGLIA_ROTTURA:
                allarmi.append(f"{d.short}: cambio al {d.gearbox_wear:.0f}%")
        if allarmi:
            T.text(surf, "DA SOSTITUIRE:  " + "   ".join(allarmi[:3]),
                   (28, 62), 12, T.BAD, bold=True, maxw=w * 0.6)
        if self.stage == "prove" and getattr(self, "dist_label_at", None):
            T.text(surf, "DURATA DELLA GARA", self.dist_label_at, 11, T.DIM_2, bold=True)
        T.text(surf, STAGE_LAB.get(self.stage, ""), (w - 28, 14), 22, T.ACCENT,
               bold=True, align="right")

        left = pygame.Rect(28, 92, w * 0.42, h - 190)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        # finite le libere il disegno della pista lascia il posto ai tempi: e'
        # quello che si guarda per capire dove si e' finiti
        if self.stage == "prove" and ws.practice_times:
            self._tempi_prove(surf, pygame.Rect(left.x + 16, left.y + 12,
                                                left.w - 32, left.h - 116))
        else:
            # sotto ci sono previsione e gomme: la pista si ferma prima
            trackdraw.draw_track(surf, tr, pygame.Rect(left.x + 12, left.y + 10, left.w - 24,
                                                       left.h - 102), width=10)
        # cosa dicono i radar per la domenica: e' l'informazione su cui si
        # decide se rischiare o no
        prev = ws.weather.forecast_label()
        acqua = "pioggia" in prev or "acquazzone" in prev
        T.text(surf, f"PREVISIONE: {prev}", (left.x + 20, left.bottom - 84), 11,
               T.WARN if acqua else T.DIM_2, bold=True, maxw=left.w - 40)
        # quanta gomma c'e' sull'asfalto: e' il motivo per cui i tempi calano
        # turno dopo turno anche senza toccare niente
        gomma = max(0.0, (ws.rubber - PACE.PISTA_VERDE)
                    / (PACE.PISTA_GOMMATA - PACE.PISTA_VERDE))
        T.text(surf, f"PISTA GOMMATA AL {gomma*100:.0f}%", (left.right - 20, left.bottom - 62),
               11, T.stat_colour(gomma * 100, 25, 70), bold=True, align="right")
        # quello che resta nel camion: da qui in poi non se ne aggiunge
        if ws.tyre_stock:
            T.text(surf, f"GOMME RIMASTE  ({TY.nomination_label(tr)})",
                   (left.x + 20, left.bottom - 62), 11, T.DIM_2, bold=True)
            x = left.x + 20
            for d in gs.drivers_of(gs.player_team):
                st = TY.stock_of(ws, d.id)
                T.text(surf, d.short, (x, left.bottom - 40), 13, T.DIM, maxw=110)
                xx = x + 96
                for m, col in (("soft", (225, 6, 0)), ("medium", (255, 214, 0)),
                               ("hard", (235, 235, 235))):
                    T.text(surf, f"{st.get(m, 0)}", (xx, left.bottom - 40), 15, col,
                           bold=True)
                    xx += 26
                usati = sum(1 for u in (ws.tyre_used or {}).get(d.id, ())
                            if u[1] <= TY.USATO_BUONO)
                if usati:
                    T.text(surf, f"+{usati} us.", (xx, left.bottom - 38), 12, T.DIM_2)
                x += 226

        right = pygame.Rect(w * 0.44 + 28, 92, w * 0.56 - 60, h - 190)
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)

        if self.stage == "prove":
            T.text(surf, "LAVORO SULL'ASSETTO", (right.x + 20, right.y + 16), 12, T.DIM_2, bold=True)
            from ...core import setup as SETUP
            pt = gs.player
            q = SETUP.believed_quality(pt)
            err = SETUP.paper_error(pt, tr, pt.sim_sessions)
            T.text(surf, f"Sessioni completate: {ws.practice_done}/{S.practice_sessions(tr)}",
                   (right.x + 20, right.y + 40), 16, T.TEXT)
            T.text(surf, f"{pt.sim_sessions} al simulatore prima di partire",
                   (right.right - 20, right.y + 42), 13, T.DIM_2, align="right")
            T.text(surf, "Vicinanza al riferimento", (right.x + 20, right.y + 70), 14, T.DIM)
            T.bar(surf, (right.x + 220, right.y + 74, 220, 12), q * 100)
            T.text(surf, f"{q*100:.0f}%", (right.x + 456, right.y + 66), 17,
                   T.stat_colour(q * 100, 60, 88), bold=True)
            T.text(surf, f"e il riferimento stesso vale +/-{err:.0f} punti: la pista lo "
                         f"corregge sessione dopo sessione",
                   (right.x + 20, right.y + 92), 12, T.DIM_2, maxw=right.w - 40)
            y = right.y + 122
            fine = self._riquadro_lunghi(w, h).y - 10
            for line in (ws.practice_notes or ["Nessuna sessione ancora disputata."]):
                if y + 20 > fine:
                    break
                T.text(surf, line, (right.x + 20, y), 14, T.TEXT if not line.startswith("-") else T.DIM,
                       maxw=right.w - 40)
                y += 22
            y += 12
            if y + 18 < fine:
                T.text(surf, "Puoi regolare l'assetto dalla pagina Vettura, oppure delegare al "
                             "reparto.", (right.x + 20, y), 13, T.DIM_2, maxw=right.w - 40)
            self._draw_lunghi(surf, self._riquadro_lunghi(w, h))
        elif self.stage == "sprint" and ws.sprint_quali_done:
            self._draw_grid(surf, right, "GRIGLIA DELLA SPRINT", ws.sprint_grid,
                            ws.sprint_times, ws.sprint_pole, [], ws.sprint_phase,
                            "sprint")
        elif self.stage == "gara" and ws.quali_done:
            self._draw_grid(surf, right, "GRIGLIA DI PARTENZA", ws.grid,
                            ws.quali_times, ws.pole, ws.grid_notes, ws.quali_phase,
                            "gp")
        elif self.stage == "assetto" and not self.sprint_rows:
            # ripreso da un salvataggio: l'ordine d'arrivo e' gia' fra i risultati
            T.text(surf, "SPRINT DISPUTATA", (right.x + 20, right.y + 16), 12, T.DIM_2,
                   bold=True)
            T.paragraph(surf, "Il parco chiuso e' aperto: si puo' correggere la macchina "
                              "prima della qualifica.",
                        (right.x + 20, right.y + 44), 16, T.TEXT, maxw=right.w - 40)
        elif self.stage == "assetto":
            self._draw_results(surf, right, self.sprint_rows, "sprint",
                               "ORDINE D'ARRIVO DELLA SPRINT", self.sprint_notes[:3])
        elif self.stage == "sq":
            T.text(surf, "SPRINT QUALIFYING", (right.x + 20, right.y + 16), 12, T.DIM_2,
                   bold=True)
            alto = T.paragraph(surf, "Si decide la griglia della sprint, e basta quella.",
                               (right.x + 20, right.y + 44), 16, T.TEXT, maxw=right.w - 40)
            yy = self._pannello_turni(surf, right, right.y + 56 + alto, "sprint")
            self._pannello_programma(surf, right, yy + 10)
        elif self.stage == "qualifica":
            T.text(surf, "QUALIFICA DEL GRAN PREMIO", (right.x + 20, right.y + 16), 12,
                   T.DIM_2, bold=True)
            testo = ("Da qui in poi la macchina e' in parco chiuso: quello che c'era da "
                     "cambiare andava cambiato adesso." if ws.sprint_done
                     else "Si decide la griglia del gran premio.")
            alto = T.paragraph(surf, testo, (right.x + 20, right.y + 44), 16, T.TEXT,
                               maxw=right.w - 40)
            yy = self._pannello_turni(surf, right, right.y + 56 + alto, "gp")
            self._pannello_programma(surf, right, yy + 10)
        elif self.stage == "fine":
            self._draw_results(surf, right, self.result_rows, "gp", "ORDINE D'ARRIVO")

    # ---------------------------------------------- i lunghi del venerdi'
    def _riquadro_lunghi(self, w: int, h: int) -> pygame.Rect:
        """Sopra ai pulsanti, in fondo al pannello di destra."""
        return pygame.Rect(int(w * 0.44) + 48, h - 336, int(w * 0.56) - 100, 124)

    def _build_lunghi(self, r) -> None:
        """Per ogni macchina, su che mescola si fa il prossimo lungo."""
        self.previste = lunghi.previsione(self.gs, self.ws, self.gs.player)
        if self.spettatore or self.ws.practice_done >= S.practice_sessions(self.track):
            return
        for i, d in enumerate(self.gs.drivers_of(self.gs.player_team)[:2]):
            scelto = (self.ws.lungo_scelto or {}).get(d.id, "")
            x = r.right - 152
            for m, testo in (("", "Auto"), ("soft", "S"), ("medium", "M"), ("hard", "H")):
                largo = 50 if not m else 28
                b = Button((x, r.y + 30 + i * 30, largo, 24), testo, style="tab",
                           tip="Decide il muretto" if not m
                           else f"Lungo sulla {TY.LABEL[m].lower()}")
                b.on_click = (lambda k=d.id, mm=m: self.scegli_lungo(k, mm))
                b.active = scelto == m
                b.enabled = not m or TY.stock_of(self.ws, d.id).get(m, 0) > 0
                self.widgets.append(b)
                x += largo + 5

    def scegli_lungo(self, driver_id: str, mescola: str) -> None:
        self.ws.lungo_scelto[driver_id] = mescola
        self.build()

    def _draw_lunghi(self, surf, r) -> None:
        """Quello che i lunghi hanno detto finora: giri attesi, e di quanto ci si
        puo' sbagliare. E' con questi numeri che la domenica si scrive il piano."""
        gs, ws, tr = self.gs, self.ws, self.track
        T.text(surf, "QUANTO DURANO LE GOMME", (r.x, r.y + 6), 11, T.DIM_2, bold=True)
        giri = (ws.lunghi.get(gs.player_team) or {}).get("giri", {})
        for i, (m, attesi, dubbio) in enumerate(self.previste):
            y = r.y + 32 + i * 22
            pygame.draw.circle(surf, C.COMPOUNDS[m]["colour"], (r.x + 8, y + 8), 6, 3)
            T.text(surf, TY.LABEL[m], (r.x + 22, y), 13, T.TEXT)
            T.text(surf, f"{attesi:.0f} giri", (r.x + 142, y), 13, T.TEXT, bold=True,
                   align="right")
            T.text(surf, f"+/- {max(1.0, dubbio):.0f}", (r.x + 152, y), 13,
                   T.OK if dubbio < 0.05 * attesi else T.WARN)
            T.text(surf, f"{giri.get(m, 0)} provati", (r.x + 204, y), 12, T.DIM_2)
        if ws.limite_giri:
            T.text(surf, f"Il fornitore impone un massimo di {ws.limite_giri} giri per treno, "
                         "prove comprese.", (r.x, r.y + 102), 12, T.WARN, maxw=r.w)
        if not self.spettatore and ws.practice_done < S.practice_sessions(tr):
            T.text(surf, "PROSSIMO LUNGO", (r.right, r.y + 6), 11, T.DIM_2, bold=True,
                   align="right")
            for i, d in enumerate(gs.drivers_of(gs.player_team)[:2]):
                T.text(surf, d.code, (r.right - 160, r.y + 35 + i * 30), 13, T.DIM,
                       align="right")

    def _tempi_prove(self, surf, rect) -> None:
        """La classifica delle libere: chi ha girato, in quanto, e a che distacco."""
        gs, ws = self.gs, self.ws
        T.text(surf, f"TEMPI DELLE LIBERE {ws.practice_done}", (rect.x, rect.y), 11,
               T.DIM_2, bold=True)
        ordine = sorted(ws.practice_times.items(), key=lambda kv: kv[1])
        primo = ordine[0][1] if ordine else 0.0
        rh = max(14.0, min(22.0, (rect.h - 26) / max(1, len(ordine))))
        dim = 13 if rh >= 18 else 12
        y = rect.y + 24
        for i, (did, t) in enumerate(ordine, 1):
            d = gs.drivers.get(did)
            if not d:
                continue
            team = gs.teams[d.team]
            mio = (team.id == gs.player_team)
            if mio:
                T.panel(surf, (rect.x - 6, int(y) - 2, rect.w + 12, int(rh)),
                        T.PANEL_3, radius=5)
            T.text(surf, str(i), (rect.x + 20, int(y)), dim, T.DIM, align="right")
            pygame.draw.rect(surf, T.hex_rgb(team.colour),
                             (rect.x + 28, int(y) + 2, 3, max(9, int(rh) - 6)))
            T.text(surf, d.short, (rect.x + 40, int(y)), dim, T.TEXT if mio else T.DIM,
                   bold=mio, maxw=rect.w * 0.42)
            T.text(surf, T.fmt_time(t), (rect.right - 84, int(y)), dim, T.TEXT,
                   mono=True, align="right")
            if i > 1:
                T.text(surf, f"+{t - primo:.3f}", (rect.right, int(y)), dim, T.DIM_2,
                       mono=True, align="right")
            y += rh

    def _pannello_turni(self, surf, right, y: int, quale: str) -> int:
        """I tre turni della qualifica, con durata, tagli e gomme obbligate."""
        turni = S.SEGMENTI["sprint" if quale == "sprint" else "gp"]
        T.text(surf, "COME FUNZIONA", (right.x + 20, y), 11, T.DIM_2, bold=True)
        y += 22
        for i, (nome, minuti, giri, mescola) in enumerate(turni):
            T.text(surf, nome, (right.x + 20, y), 13, T.ACCENT, bold=True, maxw=60)
            fuori = ("si eliminano gli ultimi sei" if i < 2
                     else "si gioca la pole position")
            gomma = (f" - obbligo di {TY.LABEL[mescola].lower()}" if mescola else "")
            T.text(surf, f"{minuti} minuti, {fuori}{gomma}", (right.x + 80, y + 1), 12,
                   T.DIM, maxw=right.w - 110)
            y += 22
        return y

    def _pannello_programma(self, surf, right, y: int) -> None:
        """Il programma del fine settimana spiegato riga per riga."""
        gs = self.gs
        n_punti = len(gs.regulations["sporting"].get("sprint_points",
                                                     [8, 7, 6, 5, 4, 3, 2, 1]))
        tot = S.practice_sessions(self.track)
        prove = "una sola, poi si va in parco chiuso" if tot == 1 else f"{tot} sessioni"
        voci = [("prove", "PROVE LIBERE", prove)]
        if self.track.sprint:
            voci += [
                ("sq", "SPRINT QUALIFYING", "decide la griglia della sprint"),
                ("sprint", "SPRINT", f"cento chilometri senza soste, punti ai primi {n_punti}"),
                ("assetto", "ASSETTO", "il parco chiuso si riapre: ultima occasione "
                                       "per correggere la macchina"),
            ]
        voci += [("qualifica", "QUALIFICA", "decide la griglia del gran premio, "
                                            "e qui si scontano le penalizzazioni"),
                 ("gara", "GRAN PREMIO", "la domenica")]
        chiavi = [k for k, _, _ in voci]
        ora = chiavi.index(self.stage) if self.stage in chiavi else len(chiavi)
        T.text(surf, "PROGRAMMA DEL FINE SETTIMANA", (right.x + 20, y), 11, T.DIM_2,
               bold=True)
        y += 24
        for i, (_k, lab, spiega) in enumerate(voci):
            col = T.ACCENT if i == ora else (T.OK if i < ora else T.TEXT)
            T.text(surf, lab, (right.x + 20, y), 13, col, bold=True, maxw=180)
            T.text(surf, spiega, (right.x + 210, y + 1), 12,
                   T.DIM if i >= ora else T.DIM_2, maxw=right.w - 236)
            y += 26

    def _programma(self, surf, w: int) -> int:
        """Il programma del fine settimana, con la sessione di adesso accesa.

        Ritorna quanto spazio ha preso, cosi' chi scrive a sinistra sa dove
        deve fermarsi.
        """
        tappe = [("prove", "PROVE")]
        if self.track.sprint:
            tappe += [("sq", "SPRINT QUALIFYING"), ("sprint", "SPRINT"),
                      ("assetto", "ASSETTO")]
        tappe += [("qualifica", "QUALIFICA"), ("gara", "GARA")]
        fatte = [k for k, _ in tappe]
        ora = fatte.index(self.stage) if self.stage in fatte else len(fatte)
        pezzi = []
        for i, (_k, lab) in enumerate(tappe):
            col = T.ACCENT if i == ora else (T.DIM_2 if i > ora else T.OK)
            pezzi.append((lab, col))
        largo = sum(T.width(lab, 11, bold=True) for lab, _ in pezzi) + 14 * (len(pezzi) - 1)
        x = w - 28 - largo
        for i, (lab, col) in enumerate(pezzi):
            T.text(surf, lab, (x, 46), 11, col, bold=True)
            x += T.width(lab, 11, bold=True)
            if i < len(pezzi) - 1:
                T.text(surf, "-", (x + 5, 46), 11, T.DIM_2)
                x += 14
        return largo

    @staticmethod
    def _riga_alta(rect, righe: int, riservato: int = 0) -> float:
        """Altezza di riga che fa stare tutte le righe dentro il pannello.

        Una griglia di ventidue macchine non ci sta a passo fisso: meglio
        stringere le righe che finire sotto ai pulsanti. Si tolgono l'altezza
        dell'intestazione e la striscia dei pulsanti in fondo.
        """
        return max(14.0, min(25.0, (rect.h - 98 - riservato) / max(1, righe)))

    def _draw_grid(self, surf, right, titolo: str, griglia: list, tempi: dict,
                   pole: str, note: list, fasi: dict | None = None,
                   quale: str = "gp") -> None:
        gs = self.gs
        T.text(surf, titolo, (right.x + 20, right.y + 16), 12, T.DIM_2, bold=True)
        note = note[:4]
        if note:
            T.text(surf, "PENALIZZAZIONI IN GRIGLIA", (right.right - 20, right.y + 16),
                   11, T.WARN, bold=True, align="right")
        y = right.y + 44
        fasi = fasi or {}
        nomi = [x[0] for x in S.SEGMENTI["sprint" if quale == "sprint" else "gp"]]
        # una riga di stacco dove finisce un turno: si vede a colpo d'occhio chi
        # e' uscito in Q1 e chi si e' giocato la pole
        stacchi = 0
        if fasi:
            stacchi = len({fasi.get(d, 0) for d in griglia}) - 1
        rh = self._riga_alta(right, len(griglia), 20 * len(note) + 18 * stacchi)
        dim = 14 if rh >= 20 else 13
        p0 = tempi.get(pole, 0)
        prima = None
        for i, did in enumerate(griglia, 1):
            fase = fasi.get(did)
            if fase is not None and prima is not None and fase != prima:
                eti = f"eliminati in {nomi[fase]}"
                largo = T.width(eti, 10, bold=True)
                pygame.draw.line(surf, T.LINE, (right.x + 20, int(y) + 8),
                                 (right.right - 32 - largo, int(y) + 8))
                T.text(surf, eti, (right.right - 20, int(y) + 2), 10, T.DIM_2,
                       bold=True, align="right")
                y += 18
            prima = fase
            d = gs.drivers[did]
            t = gs.teams[d.team]
            hl = (t.id == gs.player_team)
            if hl:
                T.panel(surf, (right.x + 12, int(y) - 2, right.w - 24, int(rh)),
                        T.PANEL_3, radius=5)
            T.text(surf, f"{i}", (right.x + 40, int(y)), dim, T.DIM, align="right")
            pygame.draw.rect(surf, T.hex_rgb(t.colour),
                             (right.x + 50, int(y) + 2, 3, max(10, int(rh) - 6)))
            T.text(surf, d.name, (right.x + 62, int(y)), dim, T.TEXT, maxw=170)
            T.text(surf, t.short, (right.x + 246, int(y) + 1), 12, T.DIM, maxw=110)
            tt = tempi.get(did, 0)
            T.text(surf, T.fmt_time(tt), (right.x + 430, int(y)), 13, T.TEXT, mono=True)
            if i > 1:
                T.text(surf, f"+{tt - p0:.3f}", (right.right - 20, int(y)), 13, T.DIM,
                       mono=True, align="right")
            y += rh
        for nota in note:
            T.text(surf, "- " + nota, (right.x + 20, int(y) + 6), 12, T.WARN,
                   maxw=right.w - 40)
            y += 18

    def _draw_results(self, surf, rect, rows: list, kind: str = "gp",
                      titolo: str = "ORDINE D'ARRIVO", note: list | None = None) -> None:
        """La classifica di una gara, sprint o gran premio che sia."""
        gs = self.gs
        T.text(surf, titolo, (rect.x + 20, rect.y + 16), 12, T.DIM_2, bold=True)
        if kind == "sprint":
            T.text(surf, "il parco chiuso si riapre fino alla qualifica",
                   (rect.right - 20, rect.y + 16), 11, T.OK, bold=True, align="right")
        note = note or []
        alte = (18 * len(note) + 12) if note else 0
        y = rect.y + 44
        rh = self._riga_alta(rect, len(rows), alte)
        dim = 14 if rh >= 20 else 13
        lead = rows[0].finished_time if rows and rows[0].status == "finished" else 0
        giri = rows[0].lap if rows else 0
        for i, e in enumerate(rows, 1):
            d = gs.drivers.get(e.driver_id)
            t = gs.teams[e.team_id]
            hl = (t.id == gs.player_team)
            if hl:
                T.panel(surf, (rect.x + 12, int(y) - 2, rect.w - 24, int(rh)),
                        T.PANEL_3, radius=5)
            T.text(surf, f"{i}", (rect.x + 40, int(y)), dim, T.DIM, align="right")
            pygame.draw.rect(surf, T.hex_rgb(t.colour),
                             (rect.x + 50, int(y) + 2, 3, max(10, int(rh) - 6)))
            T.text(surf, d.name if d else e.name, (rect.x + 62, int(y)), dim, T.TEXT, maxw=170)
            T.text(surf, t.short, (rect.x + 246, int(y) + 1), 12, T.DIM, maxw=100)
            if e.status == "finished":
                meno = giri - e.lap
                txt = (T.fmt_race(e.finished_time) if i == 1 else
                       f"+{meno} {'giro' if meno == 1 else 'giri'}" if meno > 0 else
                       f"+{e.finished_time - lead:.3f}")
                T.text(surf, txt, (rect.x + 420, int(y)), 13, T.TEXT, mono=True)
            else:
                T.text(surf, f"RIT - {e.dnf_reason}", (rect.x + 420, int(y)), 12, T.BAD, maxw=170)
            pts = SEASON.points_for(gs, i, kind) if e.status == "finished" else 0
            if pts:
                T.text(surf, f"{pts:.0f}", (rect.right - 20, int(y)), dim, T.GOLD,
                       bold=True, align="right")
            y += rh
        y += 10
        for riga in note:
            T.text(surf, riga, (rect.x + 20, int(y)), 12,
                   T.DIM if riga.startswith("-") else T.TEXT, maxw=rect.w - 40)
            y += 18

    # ------------------------------------------------------------------- gara
    # Quanto spazio si prende la barra in basso con le due macchine, e quanto
    # ne resta alla cronaca sopra di lei.
    BARRA_H = 134
    # in gara la barra ha una riga in piu' delle prove: quella della power
    # unit, con i modi della batteria e le mappature del motore
    # la barra e' cresciuta: sotto ai comandi dell'energia adesso ci sono gli
    # ordini - la cosa che si guarda di piu' - e il passo con la sosta. Stanno
    # dentro al pannello della vettura e non in fondo insieme a tutto il resto
    # perche' si scelgono guardando la gomma e la benzina, che sono li' sopra.
    # Su una finestra bassa pero' l'altezza la vuole il tabellone, che ha
    # ventidue righe da mostrare: li' i comandi si stringono su una riga sola.
    BARRA_GARA_H = 212
    BARRA_GARA_STRETTA = 186
    ALTEZZA_DUE_RIGHE = 700
    CRONACA_H = 62

    TORRE_W = 270

    def _race_rects(self, w: int, h: int) -> tuple:
        """Dove stanno la mappa, la cronaca e il tabellone durante la gara.

        La mappa si prende tutto lo schermo fra la testata e i pannelli delle
        nostre macchine; il tabellone le sta sopra a sinistra, come in
        televisione, e la cronaca e' una riga sola in fondo alla mappa.
        """
        barra_y = h - 84 - self.barra_h(h)
        mappa = pygame.Rect(12, 64, w - 24, barra_y - 72)
        torre = pygame.Rect(mappa.x + 10, mappa.y + 10, self.TORRE_W, mappa.h - 20)
        riga = pygame.Rect(torre.right + 14, mappa.bottom - 42,
                           mappa.right - torre.right - 28, 32)
        return mappa, riga, torre

    def _draw_race(self, surf) -> None:
        w, h = surf.get_size()
        self._race_header(surf, w)
        barra_y = h - 84 - self.barra_h(h)
        mappa, riga, torre = self._race_rects(w, h)
        self._race_map(surf, mappa)
        self._race_tower(surf, torre)
        self._race_events(surf, riga)
        self._race_bar(surf, pygame.Rect(20, barra_y, w - 40, self.barra_h(h)))
        if self.piano_aperto:
            self._draw_piano(surf)

    def _auto_seguita(self):
        """Di chi si guarda l'ultimo giro: la propria macchina messa meglio.

        In una gara si tiene d'occhio il proprio tempo, non quello del primo:
        e' l'unico modo di sapere se il passo che si sta tenendo basta. Se in
        pista non c'e' nessuna macchina propria, si guarda chi sta davanti.
        """
        sim = self.sim
        mie = [e for e in sim.entrants if e.is_player and e.status == "running"]
        if mie:
            return min(mie, key=lambda e: e.position)
        vive = [e for e in sim.entrants if e.status == "running"]
        return min(vive, key=lambda e: e.position) if vive else None

    def _race_header(self, surf, w: int) -> None:
        sim = self.sim
        pygame.draw.rect(surf, T.PANEL_2, (0, 0, w, 58))
        lap = min(sim.leader_lap + 1, sim.laps)
        # la bandiera del paese accanto al nome del circuito, come in TV
        larga = bandiere.disegna(surf, self.track.flag, (24, 14), 13)
        x0 = 24 + (larga + 10 if larga else 0)
        T.text(surf, f"{self.track.name.upper()}  -  GIRO {lap}/{sim.laps}", (x0, 10), 20,
               T.TEXT, bold=True)
        sessione = "SPRINT" if sim.kind == "sprint" else "GRAN PREMIO"
        T.text(surf, f"{sessione}  -  {sim.weather.label}", (24, 38), 13,
               T.GOLD if sim.kind == "sprint" else T.DIM)
        x = 260
        if sim.meteo_prog:
            giro, forza = sim.meteo_prog[0]
            cosa = "pioggia" if forza > 0.05 else "asciutto"
            # i giri a schermo si contano da uno, come sul tabellone
            testo = f"previsione: {cosa} dal giro {giro + 1}"
            T.text(surf, testo, (x, 38), 13, T.WARN)
            x += T.width(testo, 13) + 24
        # il giro piu' veloce della gara sta in alto come in televisione, e
        # sotto ci sta l'ultimo giro chiuso dalla propria macchina: sono i due
        # numeri che si guardano insieme, uno dice dov'e' il riferimento e
        # l'altro a che distanza ci si sta girando adesso. Stanno a destra
        # perche' in mezzo, quando serve, ci va il cartello della safety car
        if sim.best_lap > 0:
            righe = [("GIRO VELOCE", f"{sim.best_lap_by}  {T.fmt_time(sim.best_lap)}",
                      VIOLA, True)]
            mio = self._auto_seguita()
            if mio is not None and mio.giro_scorso > 0:
                col = (VIOLA if abs(mio.giro_scorso - sim.best_lap) < 0.002 else
                       T.OK if abs(mio.giro_scorso - mio.best_lap) < 0.002 else T.TEXT)
                righe.append(("ULTIMO GIRO", f"{mio.code}  {T.fmt_time(mio.giro_scorso)}",
                              col, False))
            larga = max(T.width(v, 13, mono=True) for _, v, _, _ in righe)
            destra = w - 24
            for i, (lab, val, col, grasso) in enumerate(righe):
                T.text(surf, val, (destra, 20 + i * 20), 13, col, mono=True,
                       bold=grasso, align="right")
                T.text(surf, lab, (destra - larga - 12, 22 + i * 20), 11, T.DIM_2,
                       bold=True, align="right")
        if sim.sospesa_t > 0 or sim.rossa_chiesta:
            T.panel(surf, (w // 2 - 130, 12, 260, 34), (150, 20, 24), radius=6)
            T.text(surf, "GARA SOSPESA" if sim.sospesa_t > 0 else "BANDIERA ROSSA",
                   (w // 2, 20), 16, T.WHITE, bold=True, align="center")
        elif sim.safety_car > 0:
            lab = "VIRTUAL SAFETY CAR" if sim.vsc else "SAFETY CAR"
            T.panel(surf, (w // 2 - 110, 12, 220, 34), (120, 96, 20), radius=6)
            T.text(surf, lab, (w // 2, 20), 16, (255, 235, 120), bold=True, align="center")

    def _entranti_3d(self) -> list:
        if self.sim:
            return list(self.sim.entrants)
        return [p.e for p in self.turno.piste.values()] if self.turno else []

    def _livrea_3d(self, driver_id, colore) -> tuple:
        e = next((x for x in self._entranti_3d() if x.driver_id == driver_id), None)
        team = self.gs.teams.get(e.team_id) if e is not None else None
        if team is None:
            return super()._livrea_3d(driver_id, colore)
        from ..livree import livrea_di
        indice = getattr(self, "_indice_livree", {}).get(team.id, -1)
        return livrea_di(team) + (indice,)

    def _livree_3d(self) -> tuple:
        from .. import livree
        squadre = list(self.gs.teams.values())
        return [livree.disegna(self.gs, t) for t in squadre], {t.id: k for k, t in enumerate(squadre)}

    def _meteo_3d(self):
        return self.sim.weather if self.sim else (self.turno.weather if self.turno else None)

    def _scheda_3d(self, driver_id):
        """La scheda sul plastico: posizione, nome, gomma e vita, distacco."""
        info = super()._scheda_3d(driver_id)
        e = next((x for x in self._entranti_3d() if x.driver_id == driver_id), None)
        if info is None or e is None:
            return info
        mescola = C.COMPOUNDS.get(e.tyre, {})
        vita = e.vita_gomma() if hasattr(e, "vita_gomma") else 1.0
        info["dato"] = f"{e.tyre[:1].upper()} {int(round(vita * 100))}%"
        info["colore"] = tuple(mescola.get("colour", (255, 255, 255)))
        sim = self.sim
        if sim is None:
            return info
        if e.status == "pitting":
            info["distacco"] = "BOX"
        elif e.position == 1:
            info["distacco"] = "PRIMO"
        else:
            primo = sim.order()[0]
            passo = sim.track_len / max(20.0, e.last_lap or e.base_lap)
            info["distacco"] = GG.distacco_fra(sim, primo, e, passo).lower()
        return info

    def _tempo_3d(self) -> float:
        if self.sim:
            return self.sim.time
        return self.turno.t if self.turno else 0.0

    def _mano_bloccata(self) -> bool:
        return self.piano_aperto

    def handle(self, ev) -> None:
        if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.sim
                and getattr(self, "_torre_testa", None) is not None
                and self._torre_testa.collidepoint(ev.pos)):
            self.cambia_torre()
            return
        semaforo = getattr(self, "semaforo", None)
        if (semaforo is not None and semaforo.ferma and ev.type == pygame.MOUSEBUTTONDOWN
                and self._race_rects(*self.app.screen.get_size())[0].collidepoint(ev.pos)):
            # chi ha fretta clicca sulla mappa e il semaforo si spegne subito
            semaforo.salta()
            return
        if getattr(self, "traguardo", None) is not None and ev.type == pygame.MOUSEBUTTONDOWN:
            self.traguardo = None
        if self._mano_3d(ev):
            return
        super().handle(ev)

    # ------------------------------------------------------------ la pista 2D
    def _race_map(self, surf, vista) -> None:
        sim, gs = self.sim, self.gs
        # il tabellone sta sopra alla mappa, a sinistra: il circuito si
        # inquadra nel resto, e le scritte della regia si spostano di la'
        occupato = self.TORRE_W + 20
        self._margine_sx = occupato
        self._senza_aiuto = True
        if self._in_3d():
            auto = []
            for e in reversed(sim.order()):
                if e.status == "retired":
                    continue
                mio = (e.team_id == gs.player_team)
                auto.append((e.driver_id, self.track.pos_at(e.lap_fraction(sim.track_len)),
                             e.colour, mio, e.code, e.status == "pitting", mio or e.position <= 3))
            if self._mappa_3d(surf, vista, auto):
                return
        T.panel(surf, vista, (13, 17, 24), radius=10, border=T.LINE)
        vista = pygame.Rect(vista.x + occupato, vista.y, vista.w - occupato, vista.h - 44)
        if self.pts is None or self.pts_rect != tuple(vista):
            self.pts = trackdraw.fit_points(self.track, vista.inflate(-30, -30))
            self.pts_rect = tuple(vista)
        trackdraw.draw_track(surf, self.track, vista, width=14, pts=self.pts)
        self._marca_zone(surf)
        # le sigle sul disegno si danno fastidio quando le macchine sono
        # incollate: chi non ha spazio resta senza nome, il pallino basta
        self._etichette = []
        self._marca_settori(surf)
        vive = [e for e in sim.order() if e.status != "retired"]
        # dove si trova adesso non e' "quanto tempo e' passato": in fondo al
        # rettilineo copre trecento metri in tre secondi e nel tornante ne
        # copre trenta. La mappa del giro nel tempo dice il punto giusto
        quote = {e.driver_id: self.track.pos_at(e.lap_fraction(sim.track_len)) for e in vive}
        mezzo = max(0.0, trackdraw.nastro_px(self.track, vista, 14) / 2 - 1.0)
        lat = self._laterali(list(quote.items()), self._forzati_2d(quote, vista, mezzo))
        self._safety_car_2d(surf, mezzo)
        for e in reversed(vive):
            quota = quote[e.driver_id]
            x, y = trackdraw.car_pos(self.pts, quota, lat[e.driver_id] * mezzo)
            mio = (e.team_id == gs.player_team)
            r = 7 if mio else 5
            if e.status == "pitting":
                pygame.draw.circle(surf, (90, 90, 100), (int(x), int(y)), r + 2)
            pygame.draw.circle(surf, e.colour, (int(x), int(y)), r)
            pygame.draw.circle(surf, (10, 14, 20), (int(x), int(y)), r, 1)
            if (mio or e.position <= 3) and self._spazio(int(x) + 9, int(y) - 8):
                T.text(surf, e.code, (int(x) + 9, int(y) - 8), 12,
                       T.WHITE if mio else T.DIM, bold=mio)

    def _marca_zone(self, surf) -> None:
        """I punti dove si passa, accesi sul nastro d'asfalto.

        Non sono decorazione: sono gli stessi che la gara usa per decidere se
        un attacco si puo' nemmeno tentare. Chi guarda vede subito perche' a
        Monza si passa e a Monte Carlo no.
        """
        zone = getattr(self.track, "zone_ala", [])[:3]
        for z in zone:
            a, b = z["attacco"], z["fine"]
            passo = 0.004
            quanti = int((((b - a) % 1.0) or 1.0) / passo) + 1
            punti = [trackdraw.car_pos(self.pts, (a + i * passo) % 1.0, 0.0)
                     for i in range(quanti + 1)]
            col = T.mix((0, 200, 255), (40, 52, 70), 1.0 - 0.75 * z["qualita"])
            if len(punti) > 1:
                pygame.draw.lines(surf, col, False, punti, 4)

    def _spazio(self, x: int, y: int) -> bool:
        """C'e' posto per una sigla qui, o ce n'e' gia' una addosso?"""
        for ax, ay in self._etichette:
            if abs(ax - x) < 34 and abs(ay - y) < 13:
                return False
        self._etichette.append((x, y))
        return True

    def _marca_settori(self, surf) -> None:
        """I due traguardi di settore sul disegno della pista."""
        a, b = self.track.sector_time
        for quota, lab in ((0.0, "S1"), (a, "S2"), (b, "S3")):
            x, y = trackdraw.car_pos(self.pts, self.track.pos_at(quota), 0.0)
            x2, y2 = trackdraw.car_pos(self.pts, self.track.pos_at(quota), 16.0)
            pygame.draw.line(surf, (86, 102, 128), (x, y), (x2, y2), 2)
            self._etichette.append((int(x2) + 3, int(y2) - 7))
            T.text(surf, lab, (int(x2) + 3, int(y2) - 7), 10, (110, 128, 156), bold=True)

    def _race_events(self, surf, riga) -> None:
        """La cronaca: una riga sola in fondo alla mappa (vedi grafica_gara)."""
        GG.riga_cronaca(surf, riga, self.sim.events, self)

    # -------------------------------------------------------- torre dei tempi
    MODI_TORRE = ("INTERVALLO", "DISTACCO", "GOMME")

    def cambia_torre(self) -> None:
        """Il tabellone gira fra intervallo, distacco dal primo e gomme."""
        modi = self.MODI_TORRE
        self.modo_torre = modi[(modi.index(getattr(self, "modo_torre", modi[0])) + 1)
                               % len(modi)]

    def _race_tower(self, surf, tower) -> None:
        """Il tabellone come in televisione: la testata col giro, e sotto una
        riga per macchina - posizione, colore della squadra, sigla, e a destra
        l'intervallo da chi sta davanti (o il distacco dal primo, o le gomme:
        si cambia con un clic sulla testata). Le nostre righe sono accese."""
        sim, gs = self.sim, self.gs
        order = sim.order()
        modo = getattr(self, "modo_torre", self.MODI_TORRE[0])
        leader = order[0] if order else None
        migliore = getattr(sim, "best_lap_by", "")
        righe = []
        for i, e in enumerate(order, 1):
            fuori = e.status == "retired"
            tag = None
            if e.under_review > 0:
                tag = ("INV", T.WARN)
            elif e.penalty_pending > 0:
                tag = (f"+{e.penalty_pending:.0f}s", (255, 120, 90))
            elif e.override_t > 0:
                tag = ("OVR", VIOLA)
            elif e.scarica:
                tag = ("0 MJ", T.BAD)
            elif e.clipping:
                tag = ("CLIP", T.WARN)
            if fuori:
                valore = ("RIT", T.BAD)
            elif e.status == "pitting":
                valore = ("BOX", T.ACCENT)
            elif modo == "GOMME":
                valore = (f"{int(e.giri_gomma)} giri", (200, 206, 218))
            elif i == 1:
                valore = ("LEADER" if modo == "INTERVALLO" else "PRIMO", (200, 206, 218))
            else:
                rif = leader if modo == "DISTACCO" else order[i - 2]
                valore = (GG.distacco_fra(sim, rif, e,
                                          max(20.0, sim.track_len / max(30.0, e.last_lap))),
                          T.WHITE)
            righe.append({"code": e.code, "colour": e.colour, "fuori": fuori, "tag": tag,
                          "mio": e.team_id == gs.player_team,
                          "viola": e.code == migliore and not fuori, "valore": valore,
                          "icona": ("gomma", C.COMPOUNDS[e.tyre]["colour"],
                                    e.tyre[:1].upper())})
        giro = min(sim.leader_lap + 1, sim.laps)
        self._torre_testa, y0, rh = GG.torre(surf, tower, ("GIRO", f"{giro}", f"/{sim.laps}"),
                                             modo, righe)
        self._righe_torre = (tower, y0, rh, [e.driver_id for e in order])

    # ------------------------------------------------- la barra delle due auto
    def _gomma_a_parole(self, e) -> str:
        """La gomma montata in una riga: quanto le resta, da che parte finisce
        e se sta perdendo per il calore invece che per il consumo."""
        giri = int(e.giri_gomma)
        testo = (f"In macchina: {TY.LABEL.get(e.tyre, C.COMPOUNDS[e.tyre]['label']).lower()} di {giri} "
                 f"{'giro' if giri == 1 else 'giri'}, vita al {100 * e.vita_gomma():.0f}%")
        if gomme.limite(e):
            testo += f", finisce prima {gomme.limite(e)}"
        caldo = gomme.calore(self.sim, e)
        if caldo >= 0.10:
            testo += f"; il calore costa {caldo:.1f} s al giro, rallentando in parte torna"
        return testo + "."

    def _draw_piano(self, surf) -> None:
        """Il foglio strategia: le soste scritte, e da qui si riscrivono.

        E' quello che il muretto ha davanti per tutta la gara e che fino a ieri
        il giocatore non vedeva: quando si entra, con che gomma, e cosa resta
        nel camion per farlo.
        """
        w, h = surf.get_size()
        velo = pygame.Surface((w, h), pygame.SRCALPHA)
        velo.fill((6, 9, 14, 190))
        surf.blit(velo, (0, 0))
        r = self.piano_rect(w, h)
        T.panel(surf, r, T.PANEL_2, radius=12, border=T.ACCENT)
        e = self._pilota_piano()
        T.text(surf, "FOGLIO STRATEGIA", (r.x + 16, r.y + 14), 17, T.TEXT, bold=True)
        if e is None:
            return
        sim = self.sim
        T.text(surf, f"giro {e.lap + 1}/{sim.laps}", (r.right - 16, r.y + 16), 13,
               T.DIM_2, align="right")
        y = r.y + 92
        if not e.plan:
            T.text(surf, "Nessuna sosta in programma: si va fino in fondo cosi'.",
                   (r.x + 16, y + 4), 13, T.DIM)
            y += self.PIANO_RIGA
        for i, (giro, comp) in enumerate(list(e.plan)[:5]):
            fatta = giro <= e.lap
            col = T.WARN if fatta else T.TEXT
            T.text(surf, f"{i + 1}a", (r.x + 16, y + 5), 13, T.DIM_2)
            T.text(surf, f"giro {giro}", (r.x + 94, y + 4), 14, col, align="right")
            pygame.draw.circle(surf, C.COMPOUNDS[comp]["colour"],
                               (r.x + 176 + 5 * 29 + 12, y + 12), 6)
            y += self.PIANO_RIGA
        # cosa resta nel camion: senza quello il foglio e' un desiderio
        T.text(surf, self._gomma_a_parole(e), (r.x + 16, r.y + 74), 12, T.DIM, maxw=r.w - 32)
        if e.stock:
            resta = "  ".join(f"{C.COMPOUNDS[m]['label'][0].upper()}{n}"
                              for m, n in e.stock.items() if n > 0) or "nessuna nuova"
            buoni = [f"{C.COMPOUNDS[m]['label'][0].upper()} {100 * (1 - c):.0f}%"
                     for m, c, *_g in sorted(e.usati or (), key=lambda u: u[1]) if c <= TY.USATO_BUONO]
            if buoni:
                resta += "   usate: " + "  ".join(buoni[:5])
            T.text(surf, f"nel camion: {resta}", (r.x + 16, r.bottom - 66), 12, T.DIM_2,
                   maxw=r.w - 32)
        nota = ("Piano bloccato: il muretto non lo sposta piu' per undercut o "
                "overcut. Safety car e pioggia restano sue."
                if e.piano_bloccato else
                "Il muretto puo' anticipare o allungare queste soste se conviene.")
        T.text(surf, nota, (r.x + 16, r.bottom - 46), 12, T.DIM, maxw=r.w - 130)

    def due_righe(self, h: int = 0) -> bool:
        """Se c'e' altezza per tenere ordini e passo su due righe separate."""
        h = h or self.app.screen.get_size()[1]
        return h >= self.ALTEZZA_DUE_RIGHE

    def barra_h(self, h: int = 0) -> int:
        return self.BARRA_GARA_H if self.due_righe(h) else self.BARRA_GARA_STRETTA

    def _pannelli_barra(self, w: int, h: int) -> list:
        """Dove finisce il pannello di ognuna delle nostre due macchine."""
        gs = self.gs
        nostre = [e for e in (self.sim.entrants if self.sim else [])
                  if e.team_id == gs.player_team]
        if not nostre:
            return []
        alta = self.barra_h(h)
        barra = pygame.Rect(20, h - 84 - alta, w - 40, alta)
        larga = (barra.w - 12 * (len(nostre) - 1)) / len(nostre)
        return [(e, pygame.Rect(barra.x + i * (larga + 12), barra.y, larga, barra.h))
                for i, e in enumerate(nostre)]

    def _race_bar(self, surf, barra) -> None:
        """Le nostre due macchine viste da dentro il box.

        Quello che si guarda davvero mentre la gara va avanti: a quanto sta
        andando, cosa ha sotto, quanta benzina resta, che tempo ha fatto e cosa
        ha appena detto alla radio.
        """
        for e, r in self._pannelli_barra(*surf.get_size()):
            self._pannello_vettura(surf, r, e)

    def _pannello_vettura(self, surf, r, e) -> None:
        """Il pannello di una nostra macchina, come una grafica di gara.

        In alto il blocco della posizione nel colore della squadra, il nome in
        grande e il tachimetro; sotto gomma, benzina, i tempi con i parziali
        colorati e la batteria, a segmenti. I comandi stanno sotto, al loro
        posto: li mette build()."""
        sim = self.sim
        colore = tuple(e.colour[:3])
        GG.fondo_pannello(surf, r, colore)
        stretto = r.w < 430
        # ---- riga uno: la posizione, il nome, il tachimetro
        pos = f"P{e.position}"
        GG.parallelogramma(surf, pygame.Rect(r.x + 12, r.y + 8, 58, 28), colore)
        T.text(surf, pos, (r.x + 41, r.y + 11), 20, T.WHITE, bold=True, align="center")
        parti = e.name.split()
        cognome = GG.cognome(e.name)
        T.text(surf, cognome, (r.x + 80, r.y + 7), 19, T.WHITE, bold=True, maxw=170)
        larga_c = min(170, T.width(cognome, 19, bold=True))
        squadra = self.gs.teams.get(e.team_id)
        T.text(surf, (parti[0] + "  -  " if len(parti) > 1 else "")
               + (squadra.short.upper() if squadra else ""),
               (r.x + 80, r.y + 29), 10, (170, 178, 194), bold=True)
        stato = {"pitting": ("AI BOX", T.ACCENT), "retired": ("RITIRATO", T.BAD)}.get(e.status)
        tx = r.x + 92 + larga_c
        if stato:
            GG.pastiglia(surf, tx, r.y + 11, stato[0], stato[1])
        elif not stretto:
            T.text(surf, _ZONA.get(sim.zone_of(e), "").upper(), (tx, r.y + 13), 10,
                   (150, 160, 178), bold=True)
        if e.damage > 6:
            GG.pastiglia(surf, r.right - 176, r.y + 11, f"DANNI {e.damage:.0f}%", T.BAD)
        v = sim.speed_of(e)
        GG.arco(surf, (r.right - 140, r.y + 22), 13, min(1.0, v / 350.0), colore)
        T.text(surf, f"{v:.0f}", (r.right - 42, r.y + 4), 26, T.WHITE, bold=True, mono=True,
               align="right")
        T.text(surf, "KM/H", (r.right - 12, r.y + 16), 10, (150, 160, 178), bold=True,
               align="right")
        # ---- riga due: gomma e benzina
        y = r.y + 40
        comp = C.COMPOUNDS[e.tyre]
        GG.gomma(surf, (r.x + 24, y + 7), 8, comp["colour"], e.tyre[:1].upper())
        eta = int(e.giri_gomma)
        T.text(surf, f"{comp['label'].upper()}  {eta} {'GIRO' if eta == 1 else 'GIRI'}",
               (r.x + 38, y + 1), 11, (215, 222, 234), bold=True)
        vita = e.vita_gomma()
        lato = gomme.limite(e)
        GG.segmenti(surf, pygame.Rect(r.x + 150, y + 3, 52 if lato else 78, 9), vita,
                  T.OK if vita > 0.45 else (T.WARN if vita > 0.18 else T.BAD), 10)
        if lato:
            # quale assale finisce prima: la vita e' la sua
            T.text(surf, "ANT" if lato == "davanti" else "POST", (r.x + 206, y + 1), 10,
                   (150, 160, 178), bold=True)
        giri_b = e.fuel / max(0.01, sim.burn_per_lap)
        restano = sim.laps - e.lap
        if getattr(sim, "senza_benzina", False):
            T.text(surf, "SENZA BENZINA: tutto quello che c'e' e' in batteria",
                   (r.x + 240, y), 12, T.DIM_2, maxw=r.w - 260)
        else:
            T.text(surf, "BENZINA", (r.x + 240, y + 1), 10, (150, 160, 178), bold=True)
            GG.segmenti(surf, pygame.Rect(r.x + 296, y + 3, 72, 9),
                      min(1.0, giri_b / max(1, restano)), T.OK if giri_b >= restano else T.BAD, 10)
            T.text(surf, f"{e.fuel:.0f} kg", (r.x + 376, y), 12,
                   T.DIM if giri_b >= restano else T.BAD, mono=True)
            if r.w >= 520:
                marg = benzina.margine_giri(sim, e)
                col = T.OK if marg > 0.4 else (T.WARN if marg > -0.2 else T.BAD)
                T.text(surf, f"{marg:+.1f} giri", (r.right - 14, y), 12, col,
                       mono=True, align="right")
                if e.push_mode < 0.995:
                    GG.pastiglia(surf, r.right - 150, y - 1, "RISPARMIO", T.WARN)
                elif e.push_mode > 1.005:
                    GG.pastiglia(surf, r.right - 150, y - 1, "SPINGE", T.OK)
        # ---- riga tre: il giro, i parziali, il migliore
        y = r.y + 60
        giro = sum(e.sectors) if e.sectors[2] > 0 else 0.0
        T.text(surf, "GIRO", (r.x + 16, y + 2), 10, (150, 160, 178), bold=True)
        T.text(surf, T.fmt_time(giro) if giro else "--:--.---", (r.x + 50, y), 13,
               T.WHITE, mono=True, bold=True)
        sx = r.x + 136
        for k, (val, vivo) in enumerate(sim.sector_view(e)):
            col = sim.sector_colour(e, k, val) if val > 0 else None
            c = _SETT.get(col, (58, 64, 80))
            if not vivo and col:
                c = T.mix(c, (30, 34, 44), 0.5)
            pygame.draw.rect(surf, c, (sx + k * 62, y, 58, 17), border_radius=4)
            T.text(surf, f"{val:.3f}" if val > 0 else "--.---", (sx + k * 62 + 29, y + 2), 11,
                   (12, 14, 20) if col else (190, 196, 208), mono=True, bold=True,
                   align="center")
        T.text(surf, "MIGLIORE", (r.x + 330, y + 2), 10, (150, 160, 178), bold=True)
        T.text(surf, T.fmt_time(e.best_lap) if e.best_lap < 900 else "--:--.---",
               (r.x + 392, y), 13,
               VIOLA if e.best_lap and abs(e.best_lap - sim.best_lap) < 0.002 else T.WHITE,
               mono=True, bold=True)
        # ---- riga quattro: la batteria e il motore
        y = r.y + 82
        piena = getattr(sim, "batteria_max", 4.0)
        quota = e.carica / max(0.1, piena)
        col = T.OK if quota > 0.55 else (T.WARN if quota > 0.25 else T.BAD)
        T.text(surf, "BATTERIA", (r.x + 16, y + 1), 10, (150, 160, 178), bold=True)
        GG.segmenti(surf, pygame.Rect(r.x + 76, y + 1, 96, 11), quota, col, 12)
        T.text(surf, f"{e.carica:.1f} MJ", (r.x + 180, y - 1), 12, col, mono=True, bold=True)
        if e.scarica:
            GG.pastiglia(surf, r.x + 240, y - 2, "BATTERIA A TERRA", T.BAD)
        elif e.clipping:
            GG.pastiglia(surf, r.x + 240, y - 2, "CLIPPING", T.BAD)
        elif e.override_t > 0:
            GG.pastiglia(surf, r.x + 240, y - 2, "OVERRIDE", VIOLA)
        elif e.superclip:
            GG.pastiglia(surf, r.x + 240, y - 2, "SUPERCLIPPING", T.ACCENT)
        elif e.lift_coast:
            GG.pastiglia(surf, r.x + 240, y - 2, "LIFT & COAST", T.ACCENT)
        usura = min(1.0, e.motore_usura)
        cu = T.OK if usura < 0.35 else (T.WARN if usura < 0.65 else T.BAD)
        T.text(surf, "MOTORE", (r.right - 152, y + 1), 10, (150, 160, 178), bold=True)
        GG.segmenti(surf, pygame.Rect(r.right - 100, y + 1, 48, 11), usura, cu, 6)
        T.text(surf, f"{usura * 100:.0f}%", (r.right - 14, y - 1), 12, cu, mono=True,
               align="right")
        # ---- riga cinque: cosa gli e' stato chiesto, e se c'e' uno scambio
        # in aria. I pulsanti li mette build(), qui va quello che raccontano
        due = self.due_righe()
        # su una riga sola li' ci sono i pulsanti del box, e lo dice quello in fondo
        if e.delegato and due:
            T.text(surf, "TEAM PRINCIPAL", (r.right - 16, r.y + 134), 11, T.ACCENT,
                   bold=True, align="right")
        if due:
            ox = r.x + 16 + 5 * ((46 if not stretto else 40) + 3) + 6
            T.text(surf, "PASSO", (r.x + 16, r.y + 158), 11, T.DIM_2, bold=True)
            T.text(surf, "SOSTA", (ox, r.y + 158), 11, T.DIM_2, bold=True)
            if e.scambio_a and e.scambio_rifiuto:
                T.text(surf, "NON CEDE", (ox, r.y + 134), 11, T.BAD, bold=True)
            elif e.scambio_a:
                T.text(surf, "CEDE", (ox, r.y + 134), 11, T.ACCENT, bold=True)
            elif e.tieni_posizioni:
                T.text(surf, "FERMI", (ox, r.y + 134), 11, T.WARN, bold=True)

        # ---- riga sette: la radio, e quando c'e' una domanda aperta e' lei
        if e.domanda:
            resta = e.domanda["scadenza"] - e.lap
            T.text(surf, e.code, (r.x + 16, r.bottom - 22), 11, T.GOLD, bold=True)
            larghe = (104 if r.w >= 430 else 88) * 2 + 6
            T.text(surf, e.domanda["testo"], (r.x + 56, r.bottom - 23), 13, T.TEXT,
                   maxw=r.w - 92 - larghe)
            T.text(surf, f"{max(0, resta)}", (r.right - 16 - larghe - 20, r.bottom - 23),
                   12, T.WARN, mono=True, bold=True)
            return
        m = sim.radio_of(e.driver_id)
        if m:
            chi = "MURETTO" if m["chi"] == "muretto" else e.code
            col = T.ACCENT if m["chi"] == "muretto" else T.GOLD
            T.text(surf, chi, (r.x + 16, r.bottom - 22), 11, col, bold=True)
            T.text(surf, m["text"], (r.x + 88, r.bottom - 23), 13, T.DIM,
                   maxw=r.w - 108)

    # ------------------------------------------------------------ turno vivo
    def _build_turno(self, w: int, h: int) -> None:
        """I comandi mentre un turno e' in corso: la velocita' e la scorciatoia."""
        bx, by = 40, h - 74
        for i, lab in enumerate(SPEED_LABELS):
            b = Button((bx + i * 62, by, 56, 34), lab, style="tab")
            b.on_click = (lambda i=i: self.set_speed(i))
            b.active = (i == self.speed_idx)
            self.widgets.append(b)
        self.widgets.append(Button((bx + 5 * 62 + 16, by, 210, 34),
                                   "Vai alla fine del turno", self.skip_turno, "ghost"))
        self._comandi_vista(self._turno_rect(w, h))

    def skip_turno(self) -> None:
        if self.turno:
            self.turno.corri_tutto()
            self._on_turno_end()

    def _on_turno_end(self) -> None:
        turno = self.turno
        if turno is None:
            return
        turno.applica()
        self.turno = None
        if turno.kind == "prove":
            pass                                  # si resta nelle libere
        elif turno.kind == "sprint":
            self.stage = "sprint"
        else:
            self.stage = "gara"
        self.build()

    def _draw_turno(self, surf) -> None:
        w, h = surf.get_size()
        tower_w = max(336, min(460, int(w * 0.30)))
        self._turno_header(surf, w)
        barra_y = h - 84 - self.BARRA_H
        cronaca_y = barra_y - self.CRONACA_H - 8
        vista = self._turno_rect(w, h)
        self._turno_map(surf, vista)
        self._turno_events(surf, pygame.Rect(20, cronaca_y, vista.w, self.CRONACA_H))
        self._turno_tower(surf, pygame.Rect(w - tower_w - 20, 68, tower_w, barra_y - 76))
        self._turno_bar(surf, pygame.Rect(20, barra_y, w - 40, self.BARRA_H))

    def _turno_header(self, surf, w: int) -> None:
        t = self.turno
        pygame.draw.rect(surf, T.PANEL_2, (0, 0, w, 58))
        titolo = self._titolo_turno()
        larga = bandiere.disegna(surf, self.track.flag, (24, 14), 13)
        x0 = 24 + (larga + 10 if larga else 0)
        T.text(surf, f"{self.track.name.upper()}  -  {titolo}", (x0, 10), 20, T.TEXT,
               bold=True)
        resta = t.resta()
        col = T.BAD if resta < 120 else (T.WARN if resta < 300 else T.TEXT)
        T.text(surf, _orologio(resta), (24, 34), 20, col, bold=True, mono=True)
        T.text(surf, f"{t.weather.label} - {t.weather.air_temp:.0f}C aria, "
                     f"{t.weather.track_temp:.0f}C asfalto, vento {t.weather.wind:.0f} km/h",
               (128, 38), 13, T.DIM, maxw=w * 0.34)
        if t.taglio_ora:
            T.text(surf, f"PASSANO IN {t.fasi[t.phase + 1][0]}: I PRIMI {t.taglio_ora}",
                   (w * 0.5, 14), 12, T.WARN, bold=True)
        if t.best_lap > 0:
            T.text(surf, "IL PIU' VELOCE", (w * 0.5, 36), 11, T.DIM_2, bold=True)
            T.text(surf, f"{t.best_by}  {T.fmt_time(t.best_lap)}", (w * 0.5 + 96, 34), 14,
                   VIOLA, mono=True, bold=True)
        gomma = max(0.0, (self.ws.rubber - PACE.PISTA_VERDE)
                    / (PACE.PISTA_GOMMATA - PACE.PISTA_VERDE))
        T.text(surf, f"PISTA GOMMATA AL {gomma * 100:.0f}%", (w - 24, 20), 11,
               T.stat_colour(gomma * 100, 25, 70), bold=True, align="right")

    def _titolo_turno(self) -> str:
        if self.turno.kind == "prove":
            return f"PROVE LIBERE {self.ws.practice_done + 1}/{S.practice_sessions(self.track)}"
        return self.turno.nome_fase

    def _turno_rect(self, w: int, h: int):
        tower_w = max(336, min(460, int(w * 0.30)))
        cronaca_y = h - 84 - self.BARRA_H - self.CRONACA_H - 8
        return pygame.Rect(20, 68, w - tower_w - 48, cronaca_y - 76)

    def _turno_map(self, surf, vista) -> None:
        t, gs = self.turno, self.gs
        if self._in_3d():
            fuori = [p for p in t.piste.values() if p.stato in ("uscita", "giro", "rientro")]
            fuori.sort(key=lambda p: p.stato == "giro")
            auto = []
            for p in fuori:
                mio = (p.e.team_id == gs.player_team)
                auto.append((p.e.driver_id, self.track.pos_at(p.quota), p.e.colour, mio,
                             p.e.code, False, mio or p.stato == "giro"))
            if self._mappa_3d(surf, vista, auto):
                if not fuori:
                    T.text(surf, "NESSUNO IN PISTA", (vista.centerx, vista.bottom - 26), 12,
                           T.TEXT, bold=True, align="center")
                return
        T.panel(surf, vista, (13, 17, 24), radius=10, border=T.LINE)
        if self.pts is None or self.pts_rect != tuple(vista):
            self.pts = trackdraw.fit_points(self.track, vista.inflate(-30, -30))
            self.pts_rect = tuple(vista)
        trackdraw.draw_track(surf, self.track, vista, width=14, pts=self.pts)
        self._etichette = []
        self._marca_settori(surf)
        fuori = [p for p in t.piste.values() if p.stato in ("uscita", "giro", "rientro")]
        # chi e' lanciato si disegna per ultimo: e' quello che si guarda
        fuori.sort(key=lambda p: p.stato == "giro")
        lat = trackdraw.laterali(self.track, [(id(p), self.track.pos_at(p.quota)) for p in fuori])
        mezzo = max(0.0, trackdraw.nastro_px(self.track, vista, 14) / 2 - 1.0)
        for p in fuori:
            x, y = trackdraw.car_pos(self.pts, self.track.pos_at(p.quota), lat[id(p)] * mezzo)
            mio = (p.e.team_id == gs.player_team)
            lanciato = (p.stato == "giro")
            r = 7 if (mio or lanciato) else 5
            if lanciato:
                pygame.draw.circle(surf, (255, 255, 255), (int(x), int(y)), r + 3, 1)
            pygame.draw.circle(surf, p.e.colour, (int(x), int(y)), r)
            pygame.draw.circle(surf, (10, 14, 20), (int(x), int(y)), r, 1)
            if (mio or lanciato) and self._spazio(int(x) + 9, int(y) - 8):
                T.text(surf, p.e.code, (int(x) + 9, int(y) - 8), 12,
                       T.WHITE if mio else T.DIM, bold=mio)
        if not fuori:
            T.text(surf, "NESSUNO IN PISTA", (vista.centerx, vista.bottom - 26), 12,
                   T.DIM_2, bold=True, align="center")

    def _turno_events(self, surf, ev) -> None:
        t = self.turno
        T.panel(surf, ev, T.PANEL, radius=10, border=T.LINE)
        cols = {"pass": T.OK, "warn": T.WARN, "flag": T.WHITE}
        for i, e in enumerate(t.eventi[:3]):
            y = ev.y + 8 + i * 18
            T.text(surf, _orologio(e["t"]), (ev.x + 14, y), 12, T.DIM_2, mono=True)
            T.text(surf, e["text"], (ev.x + 62, y), 13, cols.get(e["kind"], T.TEXT),
                   maxw=ev.w - 84)

    # ------------------------------------------------------- tabellone tempi
    def _turno_tower(self, surf, tower) -> None:
        """Il tabellone del turno: il tempo, il distacco e - soprattutto - il taglio.

        Quello che si guarda in qualifica non e' il tempo: e' quanto manca a
        quello dell'ultimo che passa il turno. Sta nell'ultima colonna, in
        verde se si e' dentro e in rosso se si e' fuori.
        """
        t, gs = self.turno, self.gs
        T.panel(surf, tower, T.PANEL, radius=10, border=T.LINE)
        righe = t.righe()
        taglio = t.tempo_taglio()
        x_cut = tower.right - 14
        x_gap = tower.right - 72
        x_lap = tower.right - 134
        x_pip = tower.right - 226
        x_dot = tower.right - 252
        T.text(surf, "POS  PILOTA", (tower.x + 16, tower.y + 12), 11, T.DIM_2, bold=True)
        T.text(surf, "TEMPO", (x_lap, tower.y + 12), 11, T.DIM_2, bold=True, align="right")
        T.text(surf, "DAL 1o", (x_gap, tower.y + 12), 11, T.DIM_2, bold=True, align="right")
        if taglio:
            T.text(surf, "TAGLIO", (x_cut, tower.y + 12), 11, T.DIM_2, bold=True,
                   align="right")
        y = tower.y + 34
        # le righe di stacco fra un turno e l'altro occupano posto come le
        # altre: se non si contano, le ultime vetture finiscono fuori dal
        # pannello
        gruppi = len({p.fuori and p.fase_uscita for p in righe if p.fuori})
        rh = min(26.0, (tower.h - 46 - 16 * gruppi) / max(1, len(righe)))
        dim = 14 if rh >= 21 else (13 if rh >= 17 else 12)
        nomi = [f[0] for f in t.fasi]
        prima_fase = None
        for i, p in enumerate(righe, 1):
            e = p.e
            mio = (e.team_id == gs.player_team)
            if p.fuori and p.fase_uscita != prima_fase:
                prima_fase = p.fase_uscita
                eti = f"eliminati in {nomi[p.fase_uscita]}"
                largo = T.width(eti, 10, bold=True)
                pygame.draw.line(surf, T.LINE, (tower.x + 16, int(y) + 6),
                                 (tower.right - 26 - largo, int(y) + 6))
                T.text(surf, eti, (tower.right - 16, int(y)), 10, T.DIM_2, bold=True,
                       align="right")
                y += 16
            if mio:
                T.panel(surf, (tower.x + 8, y - 1, tower.w - 16, rh - 1), T.PANEL_3, radius=5)
            if p.stato == "giro":
                pygame.draw.rect(surf, VIOLA, (tower.x + 8, y - 1, 2, rh - 2))
            T.text(surf, str(i), (tower.x + 32, y), dim, T.DIM, align="right")
            pygame.draw.rect(surf, e.colour, (tower.x + 42, y + 2, 3, max(9, int(rh) - 6)))
            # chi e' lanciato si vede a colpo d'occhio anche quando la colonna
            # dello stato non ci sta: sigla accesa e riga segnata a sinistra
            col_cod = T.ACCENT if p.stato == "giro" else (T.TEXT if mio else T.DIM)
            T.text(surf, e.code, (tower.x + 52, y), dim, col_cod,
                   bold=(mio or p.stato == "giro"), mono=True)
            stato = "" if p.fuori else t.etichetta(p, corta=True)
            if stato and x_dot - (tower.x + 94) >= 76:
                T.text(surf, stato, (tower.x + 94, y + 1), 11,
                       T.ACCENT if p.stato == "giro" else T.DIM_2,
                       bold=(p.stato == "giro"), maxw=x_dot - (tower.x + 108))
            comp = C.COMPOUNDS.get(p.mescola, C.COMPOUNDS["soft"])
            pygame.draw.circle(surf, comp["colour"], (x_dot, int(y) + 8), 6)
            pygame.draw.circle(surf, (12, 16, 24), (x_dot, int(y) + 8), 6, 1)
            for k in range(3):
                vivo = p.stato == "giro"
                val = p.live[k] if vivo else p.settori[k]
                col = t.sector_colour(p, k, val) if val > 0 else None
                pygame.draw.rect(surf, _SETT.get(col, (46, 58, 78)),
                                 (x_pip + k * 10, int(y) + 5, 7, 7))
            pic = min(12, dim)
            if p.tempo > 0:
                col = VIOLA if abs(p.tempo - t.best_lap) < 0.002 else T.TEXT
                T.text(surf, T.fmt_time(p.tempo), (x_lap, y), pic, col, mono=True,
                       align="right")
                if t.best_lap > 0 and p.tempo > t.best_lap + 0.0005:
                    T.text(surf, f"+{p.tempo - t.best_lap:.3f}", (x_gap, y), pic, T.DIM,
                           mono=True, align="right")
            else:
                T.text(surf, "senza tempo", (x_lap, y), 11, T.DIM_2, align="right")
            if p.fuori:
                T.text(surf, "OUT", (x_cut, y), pic, T.BAD, align="right", bold=True)
            elif taglio and p.tempo > 0:
                d = p.tempo - taglio
                T.text(surf, f"{d:+.3f}" if abs(d) > 0.0005 else "limite",
                       (x_cut, y), pic, T.BAD if d > 0 else T.OK, mono=True, align="right")
            y += rh

    # ------------------------------------------------- le nostre due macchine
    def _turno_bar(self, surf, barra) -> None:
        t, gs = self.turno, self.gs
        nostre = [p for p in t.righe() if p.e.team_id == gs.player_team]
        if not nostre:
            return
        larga = (barra.w - 12 * (len(nostre) - 1)) / len(nostre)
        for i, p in enumerate(nostre):
            self._pannello_turno(surf, pygame.Rect(barra.x + i * (larga + 12), barra.y,
                                                   larga, barra.h), p, i + 1)

    def _pannello_turno(self, surf, r, p, _n) -> None:
        t = self.turno
        e = p.e
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        pygame.draw.rect(surf, e.colour, (r.x, r.y + 8, 4, r.h - 16))
        posto = next((i for i, q in enumerate(t.righe(), 1) if q is p), 0)
        T.text(surf, f"P{posto}", (r.x + 16, r.y + 8), 15, T.GOLD, bold=True)
        T.text(surf, e.name, (r.x + 54, r.y + 8), 16, T.TEXT, bold=True, maxw=150)
        lanciato = (p.stato == "giro"
                    and p.corse[min(p.indice, len(p.corse) - 1)].tipo == "qualifica")
        T.text(surf, t.etichetta(p), (r.x + 210, r.y + 10), 12,
               T.ACCENT if lanciato else T.DIM_2, bold=lanciato, maxw=180)
        quante = len(p.corse) + p.restanti
        ora = min(quante, p.indice + (0 if p.stato == "box" else 1))
        if r.w >= 470:
            T.text(surf, f"uscita {ora} di {quante}", (r.right - 90, r.y + 11), 11,
                   T.DIM_2, align="right")
        comp = C.COMPOUNDS.get(p.mescola, C.COMPOUNDS["soft"])
        pygame.draw.circle(surf, comp["colour"], (r.right - 30, r.y + 18), 8)
        pygame.draw.circle(surf, (12, 16, 24), (r.right - 30, r.y + 18), 8, 1)
        T.text(surf, comp["label"].upper(), (r.right - 46, r.y + 11), 12, T.DIM,
               align="right")
        # ---- i tre parziali, grandi: sono quelli che si guardano
        y = r.y + 36
        vivo = (p.stato == "giro")
        for k in range(3):
            val = p.live[k] if vivo else p.settori[k]
            col = t.sector_colour(p, k, val) if val > 0 else None
            T.text(surf, f"S{k + 1}", (r.x + 16 + k * 96, y + 4), 11, T.DIM_2, bold=True)
            T.text(surf, f"{val:.3f}" if val > 0 else "--.---",
                   (r.x + 40 + k * 96, y), 15, _SETT.get(col, T.DIM_2), mono=True)
        T.text(surf, "MIGLIORE", (r.x + 306, y + 4), 11, T.DIM_2, bold=True)
        T.text(surf, T.fmt_time(p.tempo) if p.tempo > 0 else "--:--.---",
               (r.x + 370, y), 15,
               VIOLA if p.tempo > 0 and abs(p.tempo - t.best_lap) < 0.002 else T.TEXT,
               mono=True)
        # ---- riga tre: dove siamo rispetto agli altri
        y = r.y + 62
        if p.tempo > 0 and t.best_lap > 0:
            d = p.tempo - t.best_lap
            T.text(surf, "DAL PIU' VELOCE", (r.x + 16, y + 2), 11, T.DIM_2, bold=True)
            T.text(surf, f"+{d:.3f}" if d > 0.0005 else "e' il piu' veloce",
                   (r.x + 122, y), 13, T.TEXT if d > 0.0005 else VIOLA, mono=(d > 0.0005))
        taglio = t.tempo_taglio()
        if taglio and p.tempo > 0:
            d = p.tempo - taglio
            T.text(surf, "DAL TAGLIO", (r.x + 230, y + 2), 11, T.DIM_2, bold=True)
            T.text(surf, f"{d:+.3f}", (r.x + 306, y), 13, T.BAD if d > 0 else T.OK,
                   mono=True)
            T.text(surf, "fuori" if d > 0 else "dentro", (r.x + 372, y + 2), 12,
                   T.BAD if d > 0 else T.OK, bold=True)
        elif p.tempo <= 0:
            T.text(surf, "non ha ancora segnato un tempo", (r.x + 16, y), 13, T.DIM_2)
        # ---- riga quattro: quante uscite restano
        m = t.radio_of(p.e.driver_id)
        if m:
            chi = "MURETTO" if m["chi"] == "muretto" else p.e.code
            T.text(surf, chi, (r.x + 16, r.bottom - 22), 11,
                   T.ACCENT if m["chi"] == "muretto" else T.GOLD, bold=True)
            T.text(surf, m["text"], (r.x + 88, r.bottom - 23), 13, T.DIM, maxw=r.w - 108)


def _orologio(secondi: float) -> str:
    """Il tempo che resta, come lo scrive il tabellone: minuti e secondi."""
    m, sec = divmod(max(0.0, secondi), 60.0)
    return f"{int(m)}:{int(sec):02d}"

