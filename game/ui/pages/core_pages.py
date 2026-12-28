"""Pagine: quartier generale, vettura e assetto, sviluppo, ingegneri."""
from __future__ import annotations

import pygame

from ... import config as C
from ...model import people as PEOPLE
from ...core import (development, driving, economy, engineering, kits, nextcar,
                      penalties, powertrain, rules, season as SEASON, testing)
from ...core import guida as GUIDA
from ...core import setup as SETUP
from ...model.car import SETUP_KEYS
from ...sim import session as S
from .. import theme as T
from .. import cardraw, trackdraw
from ..scenes.shell import Page
from ..widgets import Button, ScrollList, Slider, Toggle, card, stat_row


# =========================================================== QUARTIER GENERALE
class HQPage(Page):
    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.news = ScrollList((r.x + r.w * 0.68, r.y + 190, r.w * 0.32 - 4, r.h - 200),
                               row_h=54, draw_row=self._draw_news)
        self.widgets.append(self.news)

    def refresh(self) -> None:
        self.build()
        self.news.items = list(self.gs.inbox)

    def _draw_news(self, surf, rect, i, item) -> None:
        colours = {"tecnico": T.ACCENT, "gara": T.GOLD, "team": T.OK,
                   "mercato": (200, 140, 255), "regole": T.WARN}
        c = colours.get(item.get("kind"), T.DIM)
        pygame.draw.rect(surf, c, (rect.x + 4, rect.y + 8, 3, rect.h - 16))
        T.text(surf, item.get("kind", "info").upper(), (rect.x + 16, rect.y + 6), 11, c, bold=True)
        words = item["text"].split()
        line, lines = "", []
        f = T.font(13)
        for wd in words:
            if f.size(line + " " + wd)[0] > rect.w - 30:
                lines.append(line)
                line = wd
            else:
                line = (line + " " + wd).strip()
        lines.append(line)
        for j, ln in enumerate(lines[:2]):
            T.text(surf, ln, (rect.x + 16, rect.y + 21 + j * 15), 13, T.TEXT)

    def draw(self, surf) -> None:
        r, gs, team = self.rect, self.gs, self.team
        col = T.hex_rgb(team.colour)
        cw = (r.w - 48) / 4
        # sotto la liquidita' c'e' di chi e' la squadra: decide da dove
        # arrivano i soldi, dove vanno quelli che avanzano e quanto si e'
        # disposti a perdere prima di tirare il freno
        from ...core import proprieta as PROP
        card(surf, (r.x, r.y, cw, 86), "Liquidita'", T.fmt_money(team.cash),
             f"{PROP.etichetta(team).lower()}, budget {team.budget_base:.0f} M$",
             accent=T.OK)
        card(surf, (r.x + cw + 16, r.y, cw, 86), "Valutazione vettura",
             f"{team.car.rating:.1f}", _car_rank_text(gs, team), accent=col)
        # il livello non ha piu' un tetto: quello che conta e' dove sta rispetto
        # agli altri e al riferimento del ciclo tecnico
        spent, limit, frac = economy.cap_usage(gs, team)
        card(surf, (r.x + 2 * (cw + 16), r.y, cw, 86), "Budget cap",
             f"{frac*100:.0f}%", f"{spent:.1f} di {limit:.0f} M$",
             colour=T.BAD if frac > 1 else T.TEXT, accent=T.WARN)
        # il prossimo appuntamento e' quello del calendario intrecciato - puo'
        # essere un Gran Premio, un E-Prix o una tappa endurance - non piu'
        # solo la Formula 1: cosi' la scheda dice la stessa cosa del pulsante
        ev = SEASON.evento_display(gs)
        card(surf, (r.x + 3 * (cw + 16), r.y, cw, 86), "Prossimo appuntamento",
             ev["sede"] if ev else "-",
             ev["titolo"] if ev else "stagione conclusa", accent=T.ACCENT)

        # prossima gara con tracciato
        left = pygame.Rect(r.x, r.y + 92, r.w * 0.33, r.h - 100)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        prova = bool(ev) and ev["serie"] == "test"
        testa = f"PROSSIMA GARA - {ev['sigla']}" if ev else "PROSSIMA GARA"
        if prova:
            testa = "PRIMA DEL CAMPIONATO"
        T.text(surf, testa, (left.x + 16, left.y + 12), 12, T.DIM_2, bold=True)
        if ev and ev["pista"] is not None:
            nt = ev["pista"]
            T.text(surf, ev["titolo"], (left.x + 16, left.y + 30), 18, T.TEXT, bold=True, maxw=left.w - 32)
            trackdraw.draw_track(surf, nt, (left.x + 10, left.y + 58, left.w - 20, left.h * 0.42),
                                 width=7, colour=(58, 70, 92))
            y = left.y + 58 + left.h * 0.42 + 10
            info = [("Mese", ev["mese_nome"].capitalize()),
                    ("Lunghezza", f"{nt.length_km:.3f} km"), ("Giri", str(nt.laps)),
                    ("Curve", str(nt.corners)), ("Perdita ai box", f"{nt.pit_loss:.1f} s"),
                    ("Sprint", "si" if nt.sprint else "no")]
            if prova:
                # alle collettive non si contano i giri di gara
                info = [("Quando", ev["periodo"].capitalize()), ("Sessione", ev["conta"]),
                        ("Giornate", str(ev["giorni"])),
                        ("Lunghezza", f"{nt.length_km:.3f} km"), ("Curve", str(nt.corners)),
                        ("Chi ci va", "tutte le squadre")]
            # sulla finestra piu' bassa le dieci righe non ci stanno al passo
            # pieno: si stringono, invece di uscire dal riquadro
            stringi = min(1.0, (left.bottom - 5 - y) / (6 * 19 + 6 + 4 * 18))
            for k, v in info:
                T.text(surf, k, (left.x + 16, y), 13, T.DIM)
                T.text(surf, v, (left.right - 16, y), 13, T.TEXT, bold=True, align="right")
                y += 19 * stringi
            y += 6 * stringi
            for k, lab in (("downforce", "Carico"), ("power", "Potenza"),
                           ("tyre_wear", "Degrado"), ("overtaking", "Sorpassi")):
                T.text(surf, lab, (left.x + 16, y), 12, T.DIM)
                T.bar(surf, (left.x + 100, y + 3, left.w - 130, 7), nt.traits[k] * 100)
                y += 18 * stringi
        elif ev:
            # l'endurance non ha un tracciato da disegnare: si mostra la tappa
            tp = ev["tappa"]
            T.text(surf, ev["titolo"], (left.x + 16, left.y + 30), 18, T.TEXT, bold=True,
                   maxw=left.w - 32)
            y = left.y + 64
            info = [("Circuito", tp.get("circuito", "")),
                    ("Mese", ev["mese_nome"].capitalize()),
                    ("Durata", f"{int(tp.get('durata_h', 6))} ore"),
                    ("Tappa", ev["conta"])]
            for k, v in info:
                T.text(surf, k, (left.x + 16, y), 13, T.DIM)
                T.text(surf, v, (left.right - 16, y), 13, T.TEXT, bold=True, align="right",
                       maxw=left.w - 130)
                y += 22
            y += 8
            T.paragraph(surf, "L'endurance non si guida dal muretto: la tappa si corre "
                              "dal pulsante e conta nella stessa classifica.",
                        (left.x + 16, y), 12, T.DIM_2, left.w - 32)

        # piloti e reparti
        mid = pygame.Rect(r.x + r.w * 0.34, r.y + 92, r.w * 0.32, r.h - 100)
        T.panel(surf, mid, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "I NOSTRI PILOTI", (mid.x + 16, mid.y + 12), 12, T.DIM_2, bold=True)
        # le medie della griglia, una volta sola per fotogramma invece che una
        # per barra: sono sessanta piloti per otto attributi
        medie = PEOPLE.medie(gs.drivers.values())
        y = mid.y + 34
        for d in gs.drivers_of(team.id):
            altezza = 108
            cr = pygame.Rect(mid.x + 10, y, mid.w - 20, altezza)
            T.panel(surf, cr, T.PANEL_2, radius=8)
            # un numero in un riquadro suo si riconosce prima di leggerlo,
            # come i piloti in griglia si riconoscono dal casco prima che
            # dal nome
            badge = pygame.Rect(cr.x + 12, cr.y + 12, 44, 44)
            T.panel(surf, badge, T.PANEL_3, radius=10, border=T.LINE)
            T.text(surf, f"{d.number}", (badge.centerx, badge.centery - 11), 18, col,
                  bold=True, align="center")
            colw = cr.right - 12 - 60 - (badge.right + 12)
            testo_x = badge.right + 12
            T.text(surf, d.name, (testo_x, cr.y + 12), 16, T.TEXT, bold=True, maxw=colw)
            # riga corta: "anni" e "all'anno" si capiscono lo stesso senza
            # scriverli, e il morale sta nella colonna della valutazione
            T.text(surf, f"{d.nat} - {d.age}a - {d.salary:.1f} M$",
                   (testo_x, cr.y + 33), 12, T.DIM, maxw=colw)
            T.text(surf, f"{d.overall:.0f}", (cr.right - 12, cr.y + 12), 24, T.GOLD,
                  bold=True, align="right")
            T.text(surf, f"morale {d.morale:.0f}", (cr.right - 12, cr.y + 40), 10,
                  T.stat_colour(d.morale, 40, 75), align="right")
            # e le quattro barre si dividono la larghezza che c'e', invece di
            # essere larghe un numero fisso: su un pannello stretto sforavano
            passo = max(40.0, (cr.right - 16 - testo_x) / 4.0)
            bx = testo_x
            for lab, attr, v in (("Passo", "pace", d.pace),
                                 ("Duello", "racecraft", d.racecraft),
                                 ("Costanza", "consistency", d.consistency),
                                 ("Gomme", "tyre_mgmt", d.tyre_mgmt)):
                # accorciata se non ci sta: due scritte attaccate non si leggono
                if T.width(lab, 10) > passo - 8:
                    lab = lab[:4] + "."
                T.text(surf, lab, (bx, cr.y + 55), 10, T.DIM_2, maxw=int(passo) - 6)
                # la barra porta la tacca della media della griglia: un
                # ottantacinque non vuol dire niente finche' non si sa se gli
                # altri stanno a settanta o a novantadue
                T.bar(surf, (bx, cr.y + 71, int(passo) - 8, 8), v, 100,
                      T.stat_colour(v, 65, 90), riferimento=medie.get(attr))
                bx += passo
            # e come sta andando: le ultime gare, quelle che uno guarda per
            # capire se il pilota e' in palla o no
            piazzamenti = _ultimi_arrivi(gs, d.id)
            if piazzamenti:
                T.text(surf, "ULTIME GARE", (testo_x, cr.y + 87), 10, T.DIM_2)
                px = testo_x + 78
                for pos in piazzamenti:
                    colore = (T.GOLD if pos == 1 else T.OK if pos <= 3
                             else T.TEXT if pos <= 10 else T.DIM_2)
                    testo = f"{pos}" if pos else "RIT"
                    T.text(surf, testo, (px, cr.y + 85), 12,
                           T.BAD if not pos else colore, bold=(pos or 99) <= 3)
                    px += 26
            y += altezza + 8
        y += 6
        T.text(surf, "REPARTI", (mid.x + 16, y), 12, T.DIM_2, bold=True)
        y += 20
        passo_rep = min(24.0, (mid.bottom - 8 - y) / 6)
        squadre = list(gs.teams.values())
        for lab, campo, v in (
                ("Aerodinamica", "aero_strength", team.aero_strength),
                ("Progettazione", "mech_strength", team.mech_strength),
                ("Strategia", "strategy_strength", team.strategy_strength),
                ("Pit crew", "pit_strength", team.pit_strength),
                ("Affidabilita'", "reliability_strength", team.reliability_strength),
                ("Simulatore/assetto", "setup_strength", team.setup_strength)):
            media = (sum(float(getattr(t, campo, 0.0)) for t in squadre)
                     / max(1, len(squadre)))
            stat_row(surf, pygame.Rect(mid.x + 16, y, mid.w - 32, 22), lab, v,
                     riferimento=media)
            y += passo_rep

        right = pygame.Rect(r.x + r.w * 0.68, r.y + 92, r.w * 0.32 - 4, r.h - 100)
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "NOTIZIE DALLA SQUADRA", (right.x + 16, right.y + 12), 12, T.DIM_2, bold=True)
        super().draw(surf)


def _ultimi_arrivi(gs, driver_id: str, quante: int = 5) -> list:
    """Dove e' arrivato nelle ultime gare. Zero vuol dire ritirato."""
    fuori = []
    for r in reversed(gs.results):
        if r.kind != "gp":
            continue
        voce = next((o for o in r.order if o.get("driver") == driver_id), None)
        if voce is None:
            continue
        fuori.append(0 if voce.get("status") == "retired" else int(voce.get("pos", 0)))
        if len(fuori) >= quante:
            break
    return list(reversed(fuori))


def _posto_in_griglia(campo: dict, part: str, valore: float):
    """Quanto un pezzo sta sopra o sotto la media della griglia, da -1 a +1."""
    voce = campo.get(part)
    if not voce:
        return None
    lo, media, hi = voce
    return max(-1.0, min(1.0, (valore - media) / max(1.5, (hi - lo) / 2.0)))


def _car_rank_text(gs, team) -> str:
    rank = sorted(gs.teams.values(), key=lambda t: -t.car.rating)
    pos = [t.id for t in rank].index(team.id) + 1
    if pos == 1:
        gap = team.car.rating - rank[1].car.rating
        return f"1a vettura della griglia, +{gap:.1f} sulla seconda"
    return f"{pos}a vettura della griglia, {team.car.rating - rank[0].car.rating:+.1f} dalla prima"


# Quanto spazio si tiene in cima al pannello dell'assetto, prima dei cursori.
# Lo usano sia chi costruisce i cursori sia chi disegna l'intestazione: se lo
# sapesse uno solo, basterebbe una frase piu' lunga per farli sovrapporre.
TESTA_ASSETTO = 224
# Il pulsante che monta una parte contingentata: stretto, perche' sulla stessa
# riga ci stanno gia' il nome del pezzo, quante ne restano e quanto e' logora.
LARG_NUOVO = 66
# Quanto spazio si prende una specifica in verifica: il titolo, cosa dice la
# pista, cosa ne dicono i due piloti, quanto costa insistere e i due pulsanti.
# Lo sanno sia chi disegna sia chi piazza i pulsanti, se no si sovrappongono.
ALT_VERIFICA = 148
Y_PULSANTI_VERIFICA = 108
# Dove sta il pulsante che avvia il pacchetto, sotto costo, fiducia, bande e
# le due righe di commento: le stesse che sopra vanno a capo da sole.
Y_AVVIA = 320
# Quanto si tiene l'intestazione della pagina Ingegneri: titolo, interruttore
# e le due linguette fra la nostra vettura e tutta la griglia.
TESTA_TECNICA = 84


# ================================================================== VETTURA
class CarPage(Page):
    """Una macchina per pilota: stesso pacchetto, due assetti."""

    def __init__(self, shell):
        super().__init__(shell)
        self.sel_driver = None
        self.sel_part = "floor"
        self.car_rect = pygame.Rect(0, 0, 10, 10)

    def handle(self, ev) -> None:
        # il disegno della macchina non e' un widget: si clicca il pezzo
        if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
                and self.car_rect.collidepoint(ev.pos)):
            part = cardraw.hit(self.car_rect, ev.pos)
            if part:
                self.sel_part = part
                self.build()
                return
        super().handle(ev)

    def _kit_for(self, part: str):
        for k in (self.team.kits or []):
            if k.part == part:
                return k
        return None

    def _fit_kit(self, driver) -> None:
        k = self._kit_for(self.sel_part)
        if k is None:
            return
        ok, msg = kits.fit(self.gs, self.team, k, driver)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _unfit_kit(self, driver) -> None:
        k = self._kit_for(self.sel_part)
        if k is None:
            return
        ok, msg = kits.remove(self.gs, self.team, k, driver)
        self.app.toast(msg)
        self.build()

    def _piloti(self) -> list:
        return self.gs.lineup_of(self.team.id)

    def _driver(self):
        piloti = self._piloti()
        if self.sel_driver is None or self.sel_driver not in piloti:
            self.sel_driver = piloti[0] if piloti else None
        return self.sel_driver

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.sliders = {}
        x = r.x + r.w * 0.42 + 16
        larg = r.w * 0.58 - 32
        d = self._driver()

        # con quale delle due macchine stiamo lavorando
        self.drv_buttons = []
        piloti = self._piloti()
        bw2 = (larg - 10) / max(1, len(piloti))
        for i, p in enumerate(piloti):
            b = Button((x + i * (bw2 + 10), r.y + TESTA_ASSETTO - 42, bw2, 28), p.short)
            b.on_click = (lambda pp=p: self._pick_driver(pp))
            self.drv_buttons.append(b)
            self.widgets.append(b)
        self._mark_driver()

        mio = driving.setup_of(self.team, d) if d else {}
        y = r.y + TESTA_ASSETTO
        for k, lab in SETUP_KEYS.items():
            s = Slider((x, y, larg, 30), lab, mio.get(k, 50.0),
                       on_change=(lambda v, k=k: self._set(k, v)))
            self.sliders[k] = s
            self.widgets.append(s)
            y += 36
        y += 8
        bw = (larg - 10) / 2
        costo = SETUP.sim_cost(self.team)
        self.widgets.append(Button((x, y, bw, 38), f"Simulatore  ({costo:.2f} M$)",
                                   self.simulate, "normal"))
        self.widgets.append(Button((x + bw + 10, y, bw, 38), "Monta su questa macchina",
                                   self.delegate, "primary"))
        self.widgets.append(Button((x, y + 44, bw, 34), "Monta su tutte e due",
                                   self.delegate_all, "ghost"))
        self.widgets.append(Button((x + bw + 10, y + 44, bw, 34), "Assetto neutro",
                                   self.neutral, "ghost"))
        self.auto_toggle = Toggle((x, y + 88, larg, 30),
                                  "Se ne occupano gli ingegneri di pista",
                                  self.team.auto_setup, on_change=self._set_auto_setup)
        self.widgets.append(self.auto_toggle)

        # --- il pezzo nuovo: su quale macchina lo montiamo
        left = pygame.Rect(r.x, r.y, r.w * 0.42, r.h)
        # su una finestra stretta il disegno si rimpicciolisce: accanto ci va
        # la scheda del pezzo, e con 160 pixel non ci si scrive niente
        larga = 150 if left.w >= 430 else max(104, int(left.w * 0.30))
        self.car_rect = pygame.Rect(left.x + 16, left.y + 34, larga,
                                    int(larga * cardraw.RATIO))
        k = self._kit_for(self.sel_part)
        self.kit_bottom = 0
        if k is not None:
            bx = self.car_rect.right + 16
            bw = left.right - 16 - bx
            for i, pil in enumerate(self._piloti()):
                montato = pil.id in k.fitted
                # su un pezzo distrutto non si smonta niente: si aspetta il
                # ricambio e lo si rimette sulla macchina rimasta indietro
                if montato and k.reason == "danno":
                    continue
                b = Button((bx, self.car_rect.y + 206 + i * 32, bw, 26),
                           ("Togli da " if montato else "Monta su ") + pil.short,
                           style="danger" if montato else "primary")
                b.on_click = ((lambda pp=pil: self._unfit_kit(pp)) if montato
                              else (lambda pp=pil: self._fit_kit(pp)))
                b.enabled = montato or k.spare > 0
                self.widgets.append(b)
                self.kit_bottom = max(self.kit_bottom, b.rect.bottom)

        # le parti che il regolamento conta: si cambiano quando sono finite,
        # sapendo cosa costa farlo fuori contingente
        cy = self._contingente_y(left) + 22
        for p in self._piloti():
            for i, quale in enumerate(("pu", "cambio")):
                b = Button((left.right - 16 - LARG_NUOVO, cy + i * 24 - 2,
                            LARG_NUOVO, 22), "Nuovo")
                b.on_click = (lambda pp=p, q=quale: self._fit(pp, q))
                self.widgets.append(b)
            cy += 60
        self._update_markers()

    def _sotto_scheda(self) -> int:
        """Dove finisce la scheda del pezzo: sotto il disegno o sotto i pulsanti.

        Il disegno si stringe quando la finestra e' stretta, i pulsanti per
        montare il pezzo nuovo no: quello che viene dopo deve partire da
        qualunque dei due scende di piu'.
        """
        return int(max(self.car_rect.bottom, getattr(self, "kit_bottom", 0))) + 16

    def _contingente_y(self, left) -> int:
        """Dove comincia il blocco delle parti contingentate.

        Sotto le prestazioni derivate, che sono sempre sette righe, e mai piu'
        in alto del fondo del pannello: su una finestra bassa scende, e la
        pagina si scorre, invece di finire sopra a quello che c'e' gia'.
        """
        sotto = (self._sotto_scheda() + 22 + len(engineering.AREAS) * 20
                 + 8 + 24 + 16)
        return int(max(sotto, left.bottom - 140))

    def _fit(self, driver, quale) -> None:
        ok, msg = penalties.fit_new(self.gs, self.team, driver, quale)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _set_auto_setup(self, v) -> None:
        self.team.auto_setup = bool(v)
        self.build()

    def _pick_driver(self, p) -> None:
        self.sel_driver = p
        self.build()

    def _mark_driver(self) -> None:
        for b, p in zip(self.drv_buttons, self._piloti()):
            b.active = (p is self.sel_driver)
            b.style = "tab" if b.active else "normal"

    def _set(self, k, v) -> None:
        d = self._driver()
        if d is not None:
            driving.set_value(self.team, d, k, v)

    def _update_markers(self) -> None:
        """Il triangolo mostra quello che il reparto crede, corretto per lui."""
        nt = self.gs.next_track
        d = self._driver()
        if not nt or d is None:
            return
        SETUP.ensure_paper(self.gs, self.team, nt)
        bersaglio = SETUP.target_for(self.team, d)
        for k, s in self.sliders.items():
            s.marker = bersaglio.get(k)

    def simulate(self) -> None:
        nt = self.gs.next_track
        if not nt:
            return
        ok, msg = SETUP.run_simulator(self.gs, self.team, nt)
        self.app.toast(msg)
        if ok:
            GUIDA.segna(self.gs, "simulatore")
            self.gs.push(msg, "tecnico")
            self.build()

    def delegate(self) -> None:
        nt, d = self.gs.next_track, self._driver()
        if not nt or d is None:
            return
        S.auto_setup(self.gs, self.team, nt, driver=d)
        self.app.toast(f"Assetto del reparto montato sulla macchina di {d.short}.")
        self.build()

    def delegate_all(self) -> None:
        nt = self.gs.next_track
        if not nt:
            return
        S.auto_setup(self.gs, self.team, nt)
        self.app.toast("Assetto del reparto montato su tutte e due le macchine.")
        self.build()

    def neutral(self) -> None:
        d = self._driver()
        if d is None:
            return
        for k, s in self.sliders.items():
            driving.set_value(self.team, d, k, 50.0)
            s.value = 50.0

    def refresh(self) -> None:
        self.build()

    def draw(self, surf) -> None:
        r, team, gs = self.rect, self.team, self.gs
        car = team.car
        left = pygame.Rect(r.x, r.y, r.w * 0.42, r.h)
        # su una finestra bassa il blocco delle parti contingentate va oltre il
        # fondo e la pagina si scorre: il riquadro lo segue
        cont_y = self._contingente_y(left)
        left.h = max(left.h, cont_y + 22 + 60 * len(self._piloti()) - r.y)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "LA MACCHINA", (left.x + 16, left.y + 12), 12, T.DIM_2, bold=True)
        T.text(surf, "clicca un pezzo", (left.right - 16, left.y + 12), 11, T.DIM_2,
               align="right")
        # il colore dice come sta messo un pezzo rispetto agli altri undici,
        # non rispetto al riferimento del ciclo: quello a inizio era sempre
        # lontano e faceva sembrare rossa anche la macchina piu' veloce
        campo = engineering.part_field(gs)
        d0 = self._driver()
        colori, segni = {}, {}
        for k in C.CAR_PARTS:
            p = car.parts[k]
            valore = kits.perf_for(team, d0.id, k) if d0 is not None else p.perf
            colori[k] = cardraw.tinta(_posto_in_griglia(campo, k, valore),
                                      acceso=(k == self.sel_part))
            if d0 is not None and k in (kits.deltas(team, d0.id) or {}):
                segni[k] = T.ACCENT                  # pezzo nuovo montato qui
            elif p.condition < 55:
                segni[k] = T.BAD                     # e' da rifare
        cardraw.draw(surf, self.car_rect, colori, self.sel_part, segni,
                     livery=T.hex_rgb(team.colour))
        if "floor" in segni:
            cardraw.floor_badge(surf, self.car_rect, segni["floor"])

        # --- la scheda del pezzo scelto
        px = self.car_rect.right + 16
        pw = left.right - 16 - px
        meta = C.CAR_PARTS[self.sel_part]
        part = car.parts[self.sel_part]
        T.text(surf, meta["label"], (px, self.car_rect.y), 17, T.TEXT, bold=True, maxw=pw)
        valore = kits.perf_for(team, d0.id, self.sel_part) if d0 else part.perf
        T.text(surf, "Prestazione", (px, self.car_rect.y + 28), 13, T.DIM)
        posto = _posto_in_griglia(campo, self.sel_part, valore)
        T.text(surf, f"{valore:.1f}", (px + pw, self.car_rect.y + 28), 14,
               T.OK if (posto or 0) > 0.25 else (T.BAD if (posto or 0) < -0.25 else T.WARN),
               bold=True, align="right")
        campo_sel = campo.get(self.sel_part)
        if campo_sel:
            pos = 1 + sum(1 for t in gs.teams.values()
                          if t.car.parts[self.sel_part].perf > valore)
            T.text(surf, f"{pos}i della griglia, media {campo_sel[1]:.1f}",
                   (px, self.car_rect.y + 46), 11, T.DIM_2, maxw=pw)
        T.text(surf, "Stato del pezzo", (px, self.car_rect.y + 68), 13, T.DIM)
        cond_col = (T.OK if part.condition > 80 else
                    T.WARN if part.condition > 55 else T.BAD)
        T.text(surf, f"{part.condition:.0f}%", (px + pw, self.car_rect.y + 68), 14,
               cond_col, bold=True, align="right")
        T.bar(surf, (px, self.car_rect.y + 88, pw, 8), part.condition, 100, cond_col)

        kit = self._kit_for(self.sel_part)
        if kit is not None:
            danno = kit.reason == "danno"
            T.text(surf, "PEZZO DISTRUTTO, IN RICOSTRUZIONE" if danno
                   else "SPECIFICA NUOVA IN FABBRICA", (px, self.car_rect.y + 112), 11,
                   T.BAD if danno else T.ACCENT, bold=True, maxw=pw)
            T.text(surf, f"{kit.old_perf:.1f}  ->  {kit.perf:.1f}   ({kit.gain:+.1f})",
                   (px, self.car_rect.y + 132), 15, T.OK if kit.gain > 0 else T.BAD,
                   bold=True, maxw=pw)
            alta = T.paragraph(surf, f"esemplari integri {kit.ready} su 2, montati "
                                     f"{len(kit.fitted)}", (px, self.car_rect.y + 154), 12,
                               T.DIM, pw)
            # sotto gli esemplari, che con la scheda stretta vanno su due righe
            ys = self.car_rect.y + 154 + max(18, alta)
            gare = max(0, kits.build_time(team, kit.size) - (gs.round - kit.round_ready))
            quando = "alla prossima gara" if gare <= 1 else f"fra {gare} gare"
            if kit.gain <= 0:
                T.text(surf, "peggio della vecchia: non conviene montarla",
                       (px, ys), 12, T.BAD, maxw=pw)
            elif kit.spare <= 0 and len(kit.fitted) < 2:
                T.text(surf, (f"il pezzo rifatto arriva {quando}" if danno
                              else f"il secondo esemplare esce {quando}"),
                       (px, ys), 12, T.WARN, maxw=pw)
            elif len(kit.fitted) == 1:
                T.text(surf, "una macchina aggiornata, l'altra no",
                       (px, ys), 12, T.WARN, maxw=pw)
        else:
            T.paragraph(surf, "Nessun pezzo nuovo in arrivo per questo componente: "
                              "si migliora con un pacchetto di sviluppo.",
                        (px, self.car_rect.y + 112), 12, T.DIM_2, pw)

        y = self._sotto_scheda()
        T.text(surf, "PRESTAZIONI DERIVATE", (left.x + 16, y), 12, T.DIM_2, bold=True)
        y += 22
        prof = engineering.car_profile(team, gs)
        tutte = engineering.grid_profiles(gs)
        # la colonna delle etichette e' larga quanto la piu' lunga, cosi' le
        # barre partono tutte dallo stesso punto e nessun nome ci finisce sopra
        colonna = max(168, 12 + max(T.width(lab, 14)
                                    for lab in engineering.AREAS.values()))
        for key, lab in engineering.AREAS.items():
            media = (sum(p[key] for p in tutte.values()) / max(1, len(tutte))
                     if tutte else None)
            stat_row(surf, pygame.Rect(left.x + 16, y, left.w - 32, 20), lab,
                     prof[key], riferimento=media, colonna=colonna)
            y += 20
        y += 8
        cost = car.repair_cost()
        T.text(surf, f"Costo di ripristino stimato: {cost:.2f} M$", (left.x + 16, y), 13,
               T.WARN if cost > 0.5 else T.DIM)

        # --- power unit e cambio: quello che il regolamento conta
        reg = gs.regulations
        max_pu = int(reg["power_unit"].get("units_per_season", 4))
        max_cb = int(reg["sporting"].get("gearbox_units", 5))
        cy = cont_y
        T.text(surf, "PARTI CONTINGENTATE", (left.x + 16, cy), 12, T.DIM_2, bold=True)
        T.text(surf, f"oltre il limite: {penalties.GRIGLIA_PU} posizioni",
               (left.right - 16, cy), 11, T.DIM_2, align="right")
        cy += 22
        for d in self._piloti():
            T.text(surf, d.short, (left.x + 16, cy), 13, T.TEXT, bold=True, maxw=120)
            for i, (lab, logoro, usate, limite) in enumerate(
                    (("Power unit", d.pu_wear, d.pu_used, max_pu),
                     ("Cambio", d.gearbox_wear, d.gearbox_used, max_cb))):
                yy = cy + i * 24
                col = (T.OK if logoro > 55 else
                       T.WARN if logoro > penalties.SOGLIA_ROTTURA else T.BAD)
                col_n = T.BAD if usate >= limite else T.DIM
                # quante ne ha usate sta accanto al nome del pezzo: sulla riga
                # non c'e' posto per tre colonne e un pulsante
                T.text(surf, lab, (left.x + 116, yy), 12, T.DIM, maxw=76)
                T.text(surf, f"{usate}/{limite}", (left.x + 196, yy), 12, col_n, bold=True)
                bx = left.x + 236
                bw2 = max(40, (left.right - 24 - LARG_NUOVO) - bx)
                T.bar(surf, (bx, yy + 5, bw2, 7), logoro, 100, col)
            cy += 60

        right = pygame.Rect(r.x + r.w * 0.42 + 16, r.y, r.w * 0.58 - 16, r.h)
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "ASSETTO", (right.x + 16, right.y + 12), 12, T.DIM_2, bold=True)
        nt = gs.next_track
        d = self._driver()
        if nt and d is not None:
            q = SETUP.believed_quality(team, d)
            qc = T.OK if q > 0.85 else (T.WARN if q > 0.6 else T.BAD)
            T.text(surf, f"per {nt.name}", (right.x + 16, right.y + 30), 16, T.TEXT,
                   bold=True, maxw=right.w - 32)
            # lo stile ha una riga sua: accanto al nome della pista non ci sta,
            # e su una finestra stretta veniva tagliato a meta'
            T.text(surf, f"stile di {d.short}: {driving.label(d)}",
                   (right.x + 16, right.y + 52), 12, T.GOLD, maxw=right.w - 32)
            barra = max(90, right.w - 250)
            # quanto si fida di quello che ha sotto: non e' il morale, e' il
            # motivo per cui in curva quattro alza il piede o no
            fiducia = float(getattr(d, "confidence", driving.FIDUCIA_BASE))
            fc = T.stat_colour(fiducia, 45, 75)
            T.text(surf, "Fiducia nella macchina", (right.x + 16, right.y + 70), 13, T.DIM)
            T.bar(surf, (right.x + 176, right.y + 74, barra, 10), fiducia, 100, fc)
            T.text(surf, f"{fiducia:.0f}", (right.right - 16, right.y + 68), 15, fc,
                   bold=True, align="right")
            T.text(surf, "Vicinanza al riferimento", (right.x + 16, right.y + 90), 13, T.DIM)
            T.bar(surf, (right.x + 176, right.y + 94, barra, 10), q * 100)
            T.text(surf, f"{q*100:.0f}%", (right.right - 16, right.y + 88), 15, qc,
                   bold=True, align="right")
            T.text(surf, driving.confidence_label(d), (right.x + 16, right.y + 110), 12,
                   fc, maxw=right.w - 32)
            err = SETUP.paper_error(team, nt, team.sim_sessions)
            fid = max(0.0, min(1.0, 1.0 - (err - SETUP.ERR_MIN) / (SETUP.ERR_MAX - SETUP.ERR_MIN)))
            T.text(surf, f"riferimento +/-{err:.0f} punti, {team.sim_sessions} "
                         f"sessioni su {SETUP.SIM_MAX} al simulatore",
                   (right.x + 16, right.y + 128), 12,
                   T.stat_colour(fid * 100, 40, 75), bold=True, maxw=right.w - 210)
            und = team.car_understanding
            mem = getattr(team, "car_memoria", 0.0)
            coda = f" (+{mem*100:.0f}% da ritrovare)" if mem > 0.01 else ""
            T.text(surf, f"vettura capita al {und*100:.0f}%{coda}",
                   (right.right - 16, right.y + 128),
                   12, T.stat_colour(und * 100, 30, 65), bold=True, align="right")
            car.setup = dict(driving.setup_of(team, d))
            T.text(surf, f"Carico {car.downforce:.2f}  |  Resistenza {car.drag:.2f}  |  "
                         f"Potenza {car.power:.2f}  |  Aderenza {car.mech_grip:.2f}",
                   (right.x + 16, right.y + 148), 13, T.DIM, maxw=right.w - 32)
        else:
            T.text(surf, "Nessuna gara in programma.", (right.x + 16, right.y + 40), 15, T.DIM)
        yy = getattr(self, "auto_toggle", None)
        yy = (yy.rect.bottom + 18) if yy is not None else right.y + TESTA_ASSETTO + 360
        if nt and d is not None:
            T.text(surf, "RISCONTRO DEGLI INGEGNERI", (right.x + 16, yy), 12, T.DIM_2, bold=True)
            yy += 22
            for line in S.setup_hints(team, nt, d)[:6]:
                yy += T.paragraph(surf, line, (right.x + 16, yy), 13, T.DIM, right.w - 32) + 2
        super().draw(surf)


# ================================================================= SVILUPPO
class DevPage(Page):
    SIZES = ["piccolo", "medio", "grande"]
    # Sotto le schede c'e' la striscia con le ore di galleria e i vincoli: da
    # li' in giu' comincia tutto il resto.
    STRISCIA_H = 118

    def __init__(self, shell):
        super().__init__(shell)
        self.sel_part = "floor"
        self.sel_size = "medio"
        self.sel_focus = ""      # su che parte del giro disegnarlo
        # una cosa alla volta, a tutta pagina: i pacchetti nuovi, oppure il
        # lavoro di tutti i giorni del reparto
        self.vista = "pacchetti"

    def _alto(self) -> int:
        """Dove cominciano i pannelli: sotto la striscia e le due viste."""
        return self.rect.y + 96 + self.STRISCIA_H + 52

    def _vista(self, k) -> None:
        self.vista = k
        self.scroll = 0.0
        self.layout(self.view)

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.alloc_sliders = {}
        self.part_buttons, self.size_buttons, self.focus_buttons = [], [], []
        vy = r.y + 96 + self.STRISCIA_H
        x = r.x
        for key, lab in (("pacchetti", "Pacchetti di aggiornamento"),
                         ("reparto", "Lavoro di reparto")):
            larga = T.width(lab, 16, True) + 48
            b = Button((x, vy, larga, 40), lab, (lambda k=key: self._vista(k)))
            b.active = key == self.vista
            b.style = "tab" if b.active else "ghost"
            self.widgets.append(b)
            x += larga + 8
        alto = self._alto()
        if self.vista == "pacchetti":
            self._build_pacchetti(r, alto)
        else:
            self._build_reparto(r, alto)

    def _build_reparto(self, r, alto) -> None:
        left = pygame.Rect(r.x, alto, r.w, r.h - (alto - r.y))
        sw = min(left.w - 32, 820)
        y = left.y + 40
        for k, meta in C.CAR_PARTS.items():
            s = Slider((left.x + 16, y, sw, 28), meta["label"],
                       self.team.resource_alloc.get(k, 0.1) * 100.0, 0, 100,
                       on_change=(lambda v, k=k: self._alloc(k, v)), fmt="{:.0f}%")
            self.alloc_sliders[k] = s
            self.widgets.append(s)
            y += 32
        self.widgets.append(Button((left.x + 16, y + 8, (sw - 10) / 2, 36),
                                   "Bilancia", self.balance, "ghost"))
        self.widgets.append(Button((left.x + 26 + (sw - 10) / 2, y + 8, (sw - 10) / 2, 36),
                                   "Consiglio ingegneri", self.suggest, "primary"))

        # specifiche che non hanno convinto: si rimonta la vecchia o si insiste
        # sotto l'interruttore, non sopra: prima ci finiva a meta'
        self.trial_y = y + 96
        ty = self.trial_y + 26
        bw = (sw - 10) / 2
        for tr in self.team.spec_trials[:2]:
            peggio = development.deficit(self.team, tr) < -0.05
            if peggio:
                self.widgets.append(Button((left.x + 16, ty + Y_PULSANTI_VERIFICA, bw, 26),
                                           "Rimonta la vecchia",
                                           (lambda t=tr: self.revert(t)), "danger"))
            if tr.state == "in prova":
                x = left.x + 26 + bw if peggio else left.x + 16
                self.widgets.append(Button((x, ty + Y_PULSANTI_VERIFICA, bw, 26),
                                           "Tienila e affinala",
                                           (lambda t=tr: self.keep(t)), "primary"))
            ty += ALT_VERIFICA
        # sotto le verifiche c'e' il registro di quello che e' gia' arrivato in
        # pista: il pannello si allunga per tenerlo, e quello che sfora lo
        # recupera lo scorrimento della pagina
        self.log_y = int(ty + 10)
        ty = self.log_y + self._alt_registro()
        self.left_h = max(r.h - (alto - r.y), ty + 16 - alto)
        self.auto_toggle = Toggle((left.x + 16, y + 50, sw, 30),
                                  "Decide il reparto", self.team.auto_dev,
                                  on_change=self._set_auto)
        self.widgets.append(self.auto_toggle)

    def _build_pacchetti(self, r, alto) -> None:
        right = pygame.Rect(r.x, alto, r.w, max(r.h - (alto - r.y), 720))
        bx, by = right.x + 16, right.y + 200
        self.part_buttons = []
        for i, (k, meta) in enumerate(C.CAR_PARTS.items()):
            b = Button((bx + (i % 3) * ((right.w - 44) / 3 + 6), by + (i // 3) * 34,
                        (right.w - 44) / 3, 30), meta["label"], style="tab")
            b.on_click = (lambda k=k: self._pick_part(k))
            b.active = (k == self.sel_part)
            self.part_buttons.append(b)
            self.widgets.append(b)
        sy = by + 4 * 34 + 10
        self.size_buttons = []
        for i, sz in enumerate(self.SIZES):
            b = Button((bx + i * ((right.w - 44) / 3 + 6), sy, (right.w - 44) / 3, 30),
                       sz.capitalize(), style="tab")
            b.on_click = (lambda s=sz: self._pick_size(s))
            b.active = (sz == self.sel_size)
            self.size_buttons.append(b)
            self.widgets.append(b)
        # su cosa disegnarlo: un fondo per le veloci non e' un fondo per le
        # lente, e su un calendario intero la differenza si vede
        self.focus_buttons = []
        scelte = [("", "Nessun focus")] + [(d, engineering.NOMI_DOMINIO[d])
                                           for d in self._domini()]
        larg = (right.w - 32 - 6 * (len(scelte) - 1)) / max(1, len(scelte))
        for i, (dom, lab) in enumerate(scelte):
            b = Button((bx + i * (larg + 6), sy + 36, larg, 28), lab, style="tab")
            b.on_click = (lambda d=dom: self._pick_focus(d))
            b.active = (dom == self.sel_focus)
            self.focus_buttons.append(b)
            self.widgets.append(b)
        # sotto tutto quello che c'e' da leggere sul pacchetto: le spiegazioni
        # vanno a capo, e su una finestra stretta occupano una riga in piu'
        b = Button((bx, sy + Y_AVVIA, right.w - 32, 40), "Avvia progetto",
                   self.start_project, "primary")
        b.enabled = not self.team.auto_dev
        self.widgets.append(b)
        # la quota sull'anno prossimo si decide con i propri uomini, nella
        # pagina Ingegneri: qui si lavora sulla macchina di adesso
        self.reg_slider = None

    def _striscia_vincoli(self, surf, r) -> None:
        """Le ore di galleria e tutto quello che tiene fermo il reparto.

        Sviluppare non e' solo una questione di soldi: c'e' una scala che da'
        piu' ore a chi e' arrivato dietro, ci sono le persone che non si
        sdoppiano, i banchi occupati, il tetto di spesa e, ogni tanto, un pezzo
        che il regolamento ha reso di fornitura unica e che non si tocca piu'.
        Sono i vincoli veri, e stanno tutti qui.
        """
        gs, team = self.gs, self.team
        reg = gs.regulations
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "ORE DI GALLERIA (ATR)", (r.x + 16, r.y + 10), 12, T.DIM_2, bold=True)
        scala = reg["aero_testing_restriction"]["scale"]
        n = min(len(gs.teams), len(scala))
        larga = min(30, int((r.w * 0.52 - 40) / max(1, n)))
        mio = max(1, min(n, team.last_position))
        base = r.x + 16
        alt = 34
        for i in range(n):
            v = scala[i]
            h = int(alt * v / 120.0)
            col = T.GOLD if (i + 1) == mio else T.mix(T.ACCENT, T.PANEL, 0.62)
            pygame.draw.rect(surf, col, (base + i * larga, r.y + 34 + (alt - h),
                                         larga - 4, h))
            T.text(surf, str(i + 1), (base + i * larga, r.y + 72), 10,
                   T.GOLD if (i + 1) == mio else T.DIM_2, bold=((i + 1) == mio))
        atr = development.atr_factor(gs, team)
        sp = reg.get("sporting", {})
        run = sp.get("atr_baseline_wind_tunnel_runs")
        x2 = base + n * larga + 16
        stretto = r.w < 1060
        vx = max(r.x + int(r.w * 0.54), x2 + (150 if stretto else 300))
        spazio = vx - x2 - 12
        T.text(surf, f"noi {mio}i: {scala[mio - 1]}%", (x2, r.y + 34), 14,
               T.GOLD, bold=True)
        if run and not stretto:
            T.text(surf, f"{run * atr:.0f} run e "
                         f"{sp.get('atr_baseline_cfd_items', 2000) * atr:.0f} "
                         f"calcoli CFD ogni due mesi", (x2, r.y + 54), 12, T.DIM,
                   maxw=spazio)
            T.text(surf, "chi arriva dietro ne ha di piu'", (x2, r.y + 72), 11,
                   T.DIM_2, maxw=spazio)
        elif run:
            T.text(surf, f"{run * atr:.0f} run, "
                         f"{sp.get('atr_baseline_cfd_items', 2000) * atr:.0f} CFD",
                   (x2, r.y + 54), 11, T.DIM_2, maxw=spazio)

        # ---- i vincoli, nella meta' destra
        T.text(surf, "VINCOLI DI OGGI", (vx, r.y + 10), 12, T.DIM_2, bold=True)
        liberi = development.free_people(team, self.sel_part)
        totali = development.dept_people(team, self.sel_part)
        aperti = len(team.dev_projects) + sum(1 for t in team.spec_trials
                                              if t.state == "affinamento")
        resta = economy.room_left(gs, team)
        voci = [
            (f"{aperti} banchi occupati su 3", aperti >= 3),
            (f"{liberi} persone libere su {totali} nel reparto", liberi <= 0),
            (f"{resta:.0f} M$ nel tetto di spesa", resta < 12),
            (f"{testing.giornate_collettive(gs)} giornate di test collettivi, "
             f"{max(0, int(sp.get('private_test_days', 8)) - int(team.test_days_used))} "
             f"private che restano", False),
        ]
        std = [C.CAR_PARTS[k]["label"].lower() for k in development.PEZZI_STANDARD
               if development.standard(gs, k)]
        if std:
            voci.append(("di fornitura unica: " + ", ".join(std), True))
        if reg.get("pu_development_locked"):
            voci.append(("sviluppo power unit congelato", True))
        if reg.get("pu_bench_limit"):
            voci.append(("ore di banco contate sui motori", True))
        y = r.y + 32
        for testo, stretta in voci[:4 if r.w < 1100 else 6]:
            T.text(surf, testo, (vx, y), 12, T.WARN if stretta else T.DIM,
                   maxw=r.w - (vx - r.x) - 16)
            y += 18

    # Quante righe di registro si mostrano: le altre restano nel salvataggio,
    # ma una pagina che scorre per sempre non la legge nessuno.
    RIGHE_REGISTRO = 12

    def _registro(self) -> list:
        """Gli aggiornamenti portati in pista, dal piu' recente."""
        return list(reversed(self.team.upgrade_log or []))[:self.RIGHE_REGISTRO]

    def _alt_registro(self) -> int:
        voci = self._registro()
        if not voci:
            return 60
        return 46 + len(voci) * 34 + (18 if len(self.team.upgrade_log or []) >
                                      self.RIGHE_REGISTRO else 0)

    def _disegna_registro(self, surf, left) -> None:
        """Cosa prometteva ogni pacchetto e cosa ha reso davvero.

        Quanti aggiornamenti si sono fatti non dice niente: quello che conta e'
        se quello che il reparto promette poi in pista si vede. Qui restano
        tutte e due le cose, gara per gara.
        """
        team = self.team
        y = getattr(self, "log_y", left.y + 400)
        T.text(surf, "AGGIORNAMENTI PORTATI IN PISTA", (left.x + 16, y), 12,
               T.DIM_2, bold=True)
        voci = self._registro()
        if not voci:
            T.paragraph(surf, "Il registro e' vuoto. Da qui in avanti ogni pacchetto "
                              "lascia una riga: quanto prometteva, quanto ha reso e "
                              "com'e' finita.", (left.x + 16, y + 20), 12, T.DIM_2,
                        left.w - 32)
            return
        tutti = team.upgrade_log or []
        reso = sum(v.get("reso", 0.0) for v in tutti)
        atteso = sum(v.get("atteso", 0.0) for v in tutti)
        resa = (reso / atteso * 100.0) if atteso > 0.01 else 0.0
        col_r = T.OK if resa > 85 else (T.WARN if resa > 55 else T.BAD)
        # su una riga sua: accanto al titolo, con il pannello stretto, ci
        # finiva sopra
        T.text(surf, f"{reso:+.1f} punti in pista sui {atteso:+.1f} promessi "
                     f"({resa:.0f}%)", (left.x + 16, y + 18), 12, col_r, bold=True,
               maxw=left.w - 32)
        y += 44
        for v in voci:
            col = _esito_colore(v)
            T.text(surf, f"{v.get('stagione', '')}  g{v.get('gara', '')}",
                   (left.x + 16, y), 12, T.DIM_2)
            T.text(surf, f"{v.get('label', '')} ({v.get('size', '')})",
                   (left.x + 82, y), 13, T.TEXT, maxw=left.w * 0.42)
            T.text(surf, f"{v.get('atteso', 0.0):+.1f}", (left.right - 74, y), 12,
                   T.DIM, align="right")
            T.text(surf, f"{v.get('reso', 0.0):+.1f}", (left.right - 16, y), 13, col,
                   bold=True, align="right")
            nota = f"{v.get('esito', '')}  -  {v.get('costo', 0.0):.2f} M$"
            if v.get("gp"):
                nota += f"  -  {v['gp']}"
            T.text(surf, nota, (left.x + 82, y + 16), 11, T.DIM_2, maxw=left.w - 108)
            y += 34
        if len(tutti) > self.RIGHE_REGISTRO:
            T.text(surf, f"e altri {len(tutti) - self.RIGHE_REGISTRO} prima di questi",
                   (left.x + 16, y), 11, T.DIM_2)

    def _set_auto(self, v) -> None:
        self.team.auto_dev = bool(v)
        self.build()

    def _alloc(self, k, v) -> None:
        self.team.resource_alloc[k] = max(0.0, v) / 100.0

    def _set_reg_share(self, v) -> None:
        """Quota del budget di sviluppo dirottata sul regolamento che verra'."""
        self.team.next_reg_share = max(0.0, min(0.90, v / 100.0))

    def _domini(self) -> list:
        from ...model.car import DOMINI_PEZZO
        return list(DOMINI_PEZZO.get(self.sel_part, {}).keys())

    def _pick_part(self, k) -> None:
        self.sel_part = k
        for b, key in zip(self.part_buttons, C.CAR_PARTS.keys()):
            b.active = (key == k)
        if self.sel_focus not in self._domini():
            self.sel_focus = ""
        self.build()

    def _pick_focus(self, dom) -> None:
        self.sel_focus = dom
        for b, (d, _l) in zip(self.focus_buttons,
                              [("", "")] + [(x, "") for x in self._domini()]):
            b.active = (d == dom)

    def _pick_size(self, s) -> None:
        self.sel_size = s
        for b, sz in zip(self.size_buttons, self.SIZES):
            b.active = (sz == s)

    def balance(self) -> None:
        n = len(C.CAR_PARTS)
        for k in C.CAR_PARTS:
            self.team.resource_alloc[k] = 1.0 / n
            if k in self.alloc_sliders:
                self.alloc_sliders[k].value = 100.0 / n

    def suggest(self) -> None:
        sug = engineering.suggested_allocation(self.gs)
        for k, v in sug.items():
            self.team.resource_alloc[k] = v
            if k in self.alloc_sliders:
                self.alloc_sliders[k].value = v * 100.0
        self.app.toast("Allocazione aggiornata secondo il parere del reparto tecnico.")

    def revert(self, tr) -> None:
        ok, msg = development.revert_spec(self.gs, self.team, tr)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
            self.build()

    def keep(self, tr) -> None:
        ok, msg = development.keep_spec(self.gs, self.team, tr)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
            self.build()

    def start_project(self) -> None:
        ok, msg = development.start_project(self.gs, self.team, self.sel_part,
                                            self.sel_size, self.sel_focus)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")

    def refresh(self) -> None:
        self.build()

    def draw(self, surf) -> None:
        r, gs, team = self.rect, self.gs, self.team
        atr = development.atr_factor(gs, team)
        cap = development.dev_capacity(gs, team)
        cw = (r.w - 48) / 4
        card(surf, (r.x, r.y, cw, 86), "Capacita' di sviluppo", f"{cap:.2f}",
             f"efficienza reparto {team.dev_rate:.2f}", accent=T.ACCENT)
        card(surf, (r.x + cw + 16, r.y, cw, 86), "Ore galleria (ATR)", f"{atr*100:.0f}%",
             f"{team.last_position}o nel costruttori precedente",
             colour=T.OK if atr >= 1.0 else T.WARN, accent=T.WARN)
        und = team.car_understanding
        # e quanta ne sta rientrando: dopo un pacchetto grosso la percentuale
        # crolla, e chi la guarda deve sapere che e' un buco che si richiude
        mem = getattr(team, "car_memoria", 0.0)
        sotto = (f"in recupero, +{mem*100:.0f}% da ritrovare" if mem > 0.01
                 else "quanto sappiamo sfruttarla")
        card(surf, (r.x + 2 * (cw + 16), r.y, cw, 86), "Conoscenza della vettura",
             f"{und*100:.0f}%", sotto,
             colour=T.WARN if mem > 0.01 else (T.OK if und > 0.45 else T.TEXT),
             accent=T.GOLD)
        card(surf, (r.x + 3 * (cw + 16), r.y, cw, 86), "Progetti attivi",
             f"{len(team.dev_projects)} / 3",
             f"{team.upgrades_done} aggiornamenti portati in pista", accent=T.OK)

        self._striscia_vincoli(surf, pygame.Rect(r.x, r.y + 96, r.w, self.STRISCIA_H - 12))
        if self.vista == "pacchetti":
            self._draw_pacchetti(surf)
        else:
            self._draw_reparto(surf)
        super().draw(surf)

    def _draw_reparto(self, surf) -> None:
        r, gs, team = self.rect, self.gs, self.team
        alto = self._alto()
        left = pygame.Rect(r.x, alto, r.w, getattr(self, "left_h", r.h - (alto - r.y)))
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "LAVORO DI REPARTO: DOVE LIMARE", (left.x + 16, left.y + 12), 12,
               T.DIM_2, bold=True)
        if left.w >= 400:
            T.text(surf, "affinamenti, non aggiornamenti", (left.right - 16, left.y + 12),
                   11, T.DIM_2, align="right")

        ty = getattr(self, "trial_y", left.y + 460)
        if team.spec_trials:
            T.text(surf, "SPECIFICHE IN VERIFICA", (left.x + 16, ty), 12, T.WARN, bold=True)
            ty += 26
            for tr in team.spec_trials[:2]:
                buco = development.deficit(team, tr)
                col = T.BAD if buco < -0.05 else (T.OK if buco > 0.05 else T.WARN)
                T.text(surf, tr.label, (left.x + 16, ty), 14, T.TEXT, bold=True, maxw=200)
                T.text(surf, f"{buco:+.1f} sulla vecchia", (left.right - 16, ty), 13, col,
                       bold=True, align="right")
                stato = ("da decidere" if tr.state == "in prova" else
                         f"in affinamento, {max(0, development.TRIAL_RACES + 1 - tr.races)} gare")
                alta = T.paragraph(surf, f"{stato}  -  {tr.news}",
                                   (left.x + 16, ty + 19), 12, T.DIM, left.w - 32)
                # cosa ne dicono quelli che la guidano: un pacchetto che fa
                # girare la macchina non sta bene a tutti e due allo stesso modo
                vy = ty + 22 + alta
                for d in gs.lineup_of(team.id):
                    idx, frase = development.driver_verdict(gs, team, tr, d)
                    segno = "+" if idx > 0.12 else ("-" if idx < -0.12 else "=")
                    col_v = (T.OK if idx > 0.12 else T.BAD if idx < -0.12 else T.DIM_2)
                    vy += T.paragraph(surf, f"{segno} {d.short}: {frase}",
                                      (left.x + 16, vy), 11, col_v, left.w - 32)
                vy += 4
                tetto = development.trial_ceiling(gs, team, tr) - tr.old_perf
                nota = (f"insistere puo' portarla a {tetto:+.1f} sulla vecchia e costa "
                        f"{tr.cost * development.TRIAL_UPKEEP:.2f} M$ a gara, con un "
                        f"banco occupato")
                if buco < -0.05:
                    nota += (f"  -  rimontare la vecchia costa "
                             f"{tr.cost * development.REVERT_SHARE:.2f} M$")
                vy += T.paragraph(surf, nota, (left.x + 16, vy), 11, T.DIM_2, left.w - 32)
                ty = max(ty + ALT_VERIFICA, vy + 12)
        elif team.dev_projects:
            T.text(surf, "Nessuna specifica in discussione: quello che e' arrivato "
                         "in pista ha funzionato.", (left.x + 16, ty), 12, T.DIM_2,
                   maxw=left.w - 32)
        self._disegna_registro(surf, left)

    def _draw_pacchetti(self, surf) -> None:
        r, gs, team = self.rect, self.gs, self.team
        alto = self._alto()
        right = pygame.Rect(r.x, alto, r.w, max(r.h - (alto - r.y), 720))
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "PROGETTI DI AGGIORNAMENTO", (right.x + 16, right.y + 12), 12,
               T.DIM_2, bold=True)
        from ...core import season as SEASON
        dev_gara, _pu = SEASON.player_budgets(gs)
        T.text(surf, f"Il reparto lavora con {dev_gara:.2f} M$ a gara: e' quello che "
                     f"avanza dopo i costi fissi.",
               (right.x + 16, right.y + 34), 13, T.DIM, maxw=right.w - 32)
        T.text(surf, f"Restano {economy.room_left(gs, team):.0f} M$ per la stagione, "
                     f"pacchetti compresi.",
               (right.x + 16, right.y + 52), 12, T.DIM_2, maxw=right.w - 32)
        y = right.y + 76
        if team.dev_projects:
            for pr in team.dev_projects:
                T.panel(surf, (right.x + 16, y, right.w - 32, 30), T.PANEL_2, radius=6)
                T.text(surf, pr.label, (right.x + 26, y + 7), 13, T.TEXT, maxw=right.w - 200)
                T.bar(surf, (right.right - 170, y + 12, 90, 8), pr.progress * 100)
                T.text(surf, f"{pr.races_left} gare", (right.right - 26, y + 7), 12, T.DIM,
                       align="right")
                y += 34
        else:
            T.text(surf, "Nessun progetto in corso.", (right.x + 16, y + 4), 13, T.DIM)
            y += 34
        T.text(surf, "NUOVO PACCHETTO", (right.x + 16, right.y + 178), 12, T.DIM_2, bold=True)
        sy = right.y + 200 + 4 * 34 + 10
        st = rules.talks(gs)
        if st:
            # il tavolo e' aperto: non si sa ancora la data, ma si sa la direzione
            dom = max(st["aree"], key=st["aree"].get)
            ry = sy + 368
            T.text(surf, f"TAVOLO TECNICO  -  RIUNIONE {st['riunioni']} DI {st['servono']}",
                   (right.x + 16, ry), 12, T.GOLD, bold=True)
            T.text(surf, f"Si sta andando verso {rules.ETICHETTA_AREA[dom]} "
                         f"({st['aree'][dom]*100:.0f}%). Finche' non si firma puo' ancora "
                         f"cambiare, e prepararsi adesso e' una scommessa.",
                   (right.x + 16, ry + 18), 12, T.DIM, maxw=right.w - 32)
        left = development.seasons_to_reset(gs)
        if left is not None and left <= 3:
            era = development.next_era(gs)
            f = era.get("focus", {})
            dom = max(f, key=f.get) if f else "aero"
            nome = {"pu": "power unit", "chassis": "telaio", "aero": "aerodinamica"}[dom]
            ry = sy + 316
            T.text(surf, f"REGOLAMENTO {era['from']}  -  fra {left} "
                         f"{'stagione' if left == 1 else 'stagioni'}",
                   (right.x + 16, ry), 12, T.GOLD, bold=True)
            T.text(surf, f"{era['label']}: a decidere sara' soprattutto {nome} "
                         f"({f.get(dom, 0)*100:.0f}%).",
                   (right.x + 16, ry + 18), 12, T.DIM, maxw=right.w - 32)
            conv = development.prep_conversion(gs, team, era)
            rank = 1 + sum(1 for t in gs.teams.values()
                           if development.prep_conversion(gs, t, era) > conv)
            T.text(surf, f"Con i nostri reparti convertiamo a {conv:.2f}: "
                         f"{rank}i della griglia su questo fronte.",
                   (right.x + 16, ry + 34), 12, T.DIM, maxw=right.w - 32)
            if left == 1:
                T.text(surf, "Ultima stagione utile: dopo il cambio la preparazione non conta piu'.",
                       (right.x + 16, ry + 50), 12, T.WARN, maxw=right.w - 32)

        conto = development.cost_breakdown(gs, team, self.sel_part, self.sel_size)
        cost = conto["totale"]
        gain = development.expected_gain(gs, team, self.sel_part, self.sel_size)
        conf = development.project_confidence(gs, team, self.sel_part, self.sel_size)
        odds = development.outcome_odds(conf, self.sel_size)
        races = development.RACES_OF[self.sel_size]
        liberi = development.free_people(team, self.sel_part)
        serve = development.people_needed(self.sel_size)
        # quello che conta non e' "+4.9 punti": e' quanti secondi al giro, dove
        # si corre adesso e sulle piste che restano
        focus = self.sel_focus or None
        sec_qui = development.gain_seconds(gs, team, self.sel_part, gain,
                                           gs.next_track, focus)
        sec_cal = development.calendar_gain(gs, team, self.sel_part, gain, focus)
        T.text(surf, f"Costo {cost:.2f} M$   |   Sulla carta +{gain:.1f}   |   "
                     f"Tempo {races} gare",
               (right.x + 16, sy + 78), 14, T.TEXT)
        T.text(surf, f"{sec_qui:+.3f} s al giro qui, {sec_cal:+.3f} di media "
                     f"sul calendario che resta",
               (right.x + 16, sy + 98), 13,
               T.OK if sec_cal > 0.03 else (T.WARN if sec_cal > 0.005 else T.BAD),
               maxw=right.w - 32)
        dove = development.gain_domains(gs, team, self.sel_part, gain, gs.next_track, focus)
        T.text(surf, development.spiega_dove(dove, 3).capitalize(),
               (right.x + 16, sy + 116), 12, T.DIM, maxw=right.w - 32)
        migliore, quanto = development.best_focus(gs, team, self.sel_part, gain)
        if migliore and (self.sel_focus != migliore) and quanto - sec_cal > 0.004:
            T.text(surf, f"Il reparto lo disegnerebbe per "
                         f"{engineering.NOMI_DOMINIO[migliore].lower()}: {quanto:+.3f} s",
                   (right.x + 16, sy + 134), 12, T.GOLD, maxw=right.w - 32)
        col_p = T.OK if liberi >= serve else T.BAD
        T.text(surf, f"{serve} persone del reparto per {races} gare "
                     f"({liberi} libere)   -   materiali {conto['materiali']:.2f} M$, "
                     f"straordinari {conto['lavoro']:.2f}",
               (right.x + 16, sy + 154), 12, col_p, maxw=right.w - 32)
        stato, parere = economy.cap_advice(gs, team, cost)
        col_cfo = {"male": T.BAD, "attento": T.WARN, "ok": T.DIM}[stato]
        T.text(surf, parere, (right.x + 16, sy + 172), 12, col_cfo, maxw=right.w - 32)

        col = T.OK if conf > 0.62 else (T.WARN if conf > 0.38 else T.BAD)
        T.text(surf, "Fiducia del reparto", (right.x + 16, sy + 196), 13, T.DIM)
        T.bar(surf, (right.x + 170, sy + 201, right.w - 260, 8), conf * 100, 100, col)
        T.text(surf, f"{conf*100:.0f}%", (right.right - 16, sy + 196), 13, col,
               bold=True, align="right")

        # come puo' finire: quattro bande, disegnate in proporzione
        bx, bw = right.x + 16, right.w - 32
        bande = (("fallito", T.BAD), ("sottotono", T.WARN),
                 ("in linea", T.ACCENT), ("oltre", T.OK))
        x = bx
        for nome, colore in bande:
            w = bw * odds[nome]
            pygame.draw.rect(surf, colore, (int(x), sy + 224, max(2, int(w)), 10),
                             border_radius=2)
            x += w
        yy = sy + 240
        yy += T.paragraph(surf, f"fallisce {odds['fallito']*100:.0f}%   "
                                f"sotto le attese {odds['sottotono']*100:.0f}%   "
                                f"come previsto {odds['in linea']*100:.0f}%   "
                                f"oltre {odds['oltre']*100:.0f}%",
                          (bx, yy), 12, T.DIM_2, bw) + 4
        yy += T.paragraph(surf, development.weakest_link(gs, team, self.sel_part).capitalize()
                          if conf < 0.62 else
                          "Reparto e strumenti sono all'altezza: quello che promettiamo, arriva.",
                          (bx, yy), 12, T.DIM if conf >= 0.62 else T.WARN, bw) + 4
        # quanto lavoro d'assetto rimette in discussione, e chi lo ritrova prima
        upset = development.setup_upset(team, self.sel_size)
        quanto = "poco" if upset < 0.15 else ("parecchio" if upset < 0.32 else "molto")
        casa = (f"il simulatore e {team.private_track_name} ce lo fanno ritrovare prima"
                if team.has_private_track else "senza pista di proprieta' si ritrova il venerdi'")
        T.paragraph(surf, f"Assetto da ritrovare: {quanto} (-{upset*100:.0f}% di quello "
                          f"che sappiamo della vettura). "
                          f"{casa[0].upper()}{casa[1:]}.", (bx, yy), 12, T.GOLD, bw)


def _colonne_griglia(f_w: int, n_aree: int) -> tuple:
    """Larghezza di nome, media e di ogni colonna d'area."""
    nome = 190 if f_w > 900 else 150
    tot = 76
    col = max(58, (f_w - nome - tot - 12) / n_aree)
    return nome, tot, col


def _esito_colore(v: dict):
    """Il colore con cui si legge com'e' finito un pacchetto."""
    return {"oltre": T.OK, "in linea": T.ACCENT, "sottotono": T.WARN,
            "fallito": T.BAD, "recuperata": T.OK, "pareggiata": T.WARN,
            "mai capita": T.BAD, "rimontata la vecchia": T.BAD}.get(v.get("esito"), T.DIM)


# ================================================================ INGEGNERI
class EngineersPage(Page):
    """La riunione con i propri uomini, la linea per la macchina che verra',
    e il confronto con tutte le altre squadre della griglia."""

    SOTTO = [("noi", "La nostra vettura"), ("griglia", "Tutta la griglia")]

    def __init__(self, shell):
        super().__init__(shell)
        self.vista = "noi"

    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.tab_buttons = []
        for i, (key, lab) in enumerate(self.SOTTO):
            tb = Button((r.x + i * 188, r.y + TESTA_TECNICA - 38, 180, 30), lab,
                        style="tab")
            tb.on_click = (lambda k=key: self._vista(k))
            tb.active = (key == self.vista)
            self.tab_buttons.append(tb)
            self.widgets.append(tb)
        b = Button((r.right - 300, r.y + 8, 300, 36),
                   "Applica il piano suggerito", self.apply_plan, "primary")
        b.enabled = not self.team.auto_dev
        self.widgets.append(b)
        # e' la loro pagina: qui si decide se lasciarli lavorare da soli
        self.widgets.append(Toggle((r.right - 620, r.y + 8, 300, 36),
                                   "Fanno da soli gli aggiornamenti",
                                   self.team.auto_dev, on_change=self._set_auto_dev))
        self._brief = None
        self._report = None
        if self.vista == "griglia":
            return

        # --- la linea per la vettura dell'anno prossimo
        left = pygame.Rect(r.x, r.y + TESTA_TECNICA, r.w * 0.46, r.h - TESTA_TECNICA)
        # due destinazioni distinte, non una: la macchina dell'anno prossimo e -
        # solo quando un ciclo nuovo e' all'orizzonte - il concetto per quelle
        # regole. Sono due lavori diversi e adesso si dosano separatamente
        self.ciclo_vicino = development.next_era(self.gs) is not None
        righe = len(nextcar.AREE) + (2 if self.ciclo_vicino else 1)
        self.nc_y = left.bottom - 40 - righe * 30
        self.share = Slider((left.x + 16, self.nc_y, left.w - 32, 26),
                            "Sulla vettura dell'anno prossimo",
                            self.team.next_reg_share * 100.0,
                            0.0, 80.0, on_change=self._set_share, fmt="{:.0f}%")
        self.widgets.append(self.share)
        if self.ciclo_vicino:
            self.nc_y += 0
            self.share_ciclo = Slider(
                (left.x + 16, self.nc_y + 30, left.w - 32, 26),
                "Sul regolamento che verra'", self.team.next_cycle_share * 100.0,
                0.0, 80.0, on_change=self._set_share_ciclo, fmt="{:.0f}%")
            self.widgets.append(self.share_ciclo)
        self.area_sliders = {}
        y = self.nc_y + (60 if self.ciclo_vicino else 30)
        brief = self.team.next_car_brief or {}
        for key, meta in nextcar.AREE.items():
            sl = Slider((left.x + 16, y, left.w - 32, 26), meta["label"],
                        float(brief.get(key, 1.0)), 0.0, 5.0,
                        on_change=(lambda v, k=key: self._set_area(k, v)), fmt="{:.1f}")
            self.area_sliders[key] = sl
            self.widgets.append(sl)
            y += 30

    def _disegna_griglia(self, surf, r) -> None:
        """Tutte le squadre, area per area: dove siamo avanti e dove indietro.

        La nostra riga e' quella vera. Le altre sono le stime dello scouting:
        una macchina avversaria non la si misura, la si guarda girare, e quanto
        bene dipende da chi ci lavora e da quante gare si sono viste.
        """
        gs, team = self.gs, self.team
        aree = list(engineering.AREAS.items())
        righe = []
        for t in gs.teams.values():
            prof = (engineering.car_profile(t, gs) if t.id == team.id
                    else engineering.estimate(gs, team, t))
            tot = sum(prof[a] for a, _l in aree) / len(aree)
            righe.append((t, prof, tot))
        righe.sort(key=lambda x: -x[2])

        x0, y = r.x, r.y + TESTA_TECNICA - 4
        T.paragraph(surf, "Ogni casella e' quanto vale quella squadra in quell'area, da "
                          "0 a 100 rispetto al resto della griglia. La nostra riga e' "
                          "quella vera; le altre sono stime dello scouting, e diventano "
                          "piu' precise con le gare disputate.",
                    (x0, y), 12, T.DIM_2, r.w - 8)
        y += 34
        nome_w, tot_w, col_w = _colonne_griglia(r.w - 8, len(aree))
        T.text(surf, "SQUADRA", (x0, y + 30), 11, T.DIM_2, bold=True)
        T.text(surf, "MEDIA", (x0 + nome_w + tot_w - 8, y + 30), 11, T.DIM_2,
               bold=True, align="right")
        for i, (_a, lab) in enumerate(aree):
            x = x0 + nome_w + tot_w + i * col_w
            for j, parola in enumerate(T.wrap(lab, 11, col_w - 14, bold=True)[:3]):
                T.text(surf, parola, (x, y + j * 13), 11, T.DIM_2, bold=True,
                       maxw=col_w - 8)
        y += 46
        migliori = {a: max(x[1][a] for x in righe) for a, _l in aree}
        for t, prof, tot in righe:
            noi = (t.id == team.id)
            riga = pygame.Rect(x0, y, r.w - 8, 30)
            if noi:
                T.panel(surf, riga, T.PANEL_3, radius=6)
            pygame.draw.rect(surf, T.hex_rgb(t.colour), (riga.x + 4, riga.y + 5, 4, 20))
            T.text(surf, t.name, (riga.x + 16, riga.y + 6), 14,
                   T.TEXT if noi else T.DIM, bold=noi, maxw=nome_w - 24)
            T.text(surf, f"{tot:.0f}", (x0 + nome_w + tot_w - 8, riga.y + 6), 15,
                   T.stat_colour(tot, 40, 80), bold=True, align="right")
            for i, (a, _lab) in enumerate(aree):
                v = prof[a]
                cella = pygame.Rect(int(x0 + nome_w + tot_w + i * col_w), riga.y + 3,
                                    int(col_w - 6), 24)
                tinta = T.mix(T.PANEL_2, T.stat_colour(v, 35, 78),
                              0.30 + 0.55 * (v / 100.0))
                pygame.draw.rect(surf, tinta, cella, border_radius=4)
                if abs(v - migliori[a]) < 0.01:
                    pygame.draw.rect(surf, T.GOLD, cella, 2, border_radius=4)
                T.text(surf, f"{v:.0f}", (cella.centerx, cella.y + 4), 13, T.TEXT,
                       bold=noi, align="center")
            y += 32

        # dove conviene mettere i soldi, viste le gare che restano
        y += 14
        T.text(surf, "DOVE CONVIENE LAVORARE", (x0, y), 12, T.DIM_2, bold=True)
        y += 22
        for lab, dx in (("AREA", 0), ("POSIZIONE", 240), ("DAL MIGLIORE", 360),
                        ("QUANTO LA CHIEDONO LE GARE CHE RESTANO", 500)):
            T.text(surf, lab, (x0 + dx, y), 11, T.DIM_2, bold=True)
        y += 20
        bias = engineering.calendar_bias(gs)
        rep = self._report or engineering.field_report(gs)
        ordinati = sorted(engineering.AREAS.items(),
                          key=lambda kv: -(max(0.0, rep[kv[0]]["best"] - rep[kv[0]]["mine"])
                                           * (0.6 + 0.8 * bias.get(kv[0], 0.5))))
        for a, lab in ordinati:
            d = rep[a]
            gap = d["delta"]
            colore = T.OK if gap >= -2 else (T.WARN if gap > -14 else T.BAD)
            T.text(surf, lab, (x0, y), 13, T.TEXT, maxw=230)
            T.text(surf, f"{d['rank']}i della griglia", (x0 + 240, y), 13, T.DIM)
            T.text(surf, f"{gap:+.0f} da {d['best_team']}", (x0 + 360, y), 13, colore,
                   bold=True)
            dom = bias.get(a, 0.5)
            T.bar(surf, (x0 + 500, y + 5, 200, 8), dom * 100, 100,
                  T.GOLD if dom > 0.6 else T.DIM)
            T.text(surf, f"{dom*100:.0f}%", (x0 + 712, y), 13,
                   T.GOLD if dom > 0.6 else T.DIM)
            y += 22
        y += 6
        T.paragraph(surf, "Recuperare dove le gare rimaste non premiano niente e' fatica "
                          "sprecata: conviene guardare insieme il distacco e la colonna "
                          "qui accanto.", (x0, y), 12, T.DIM_2, r.w - 8)

    def _vista(self, k) -> None:
        self.vista = k
        self.build()
        self.refresh()

    def _set_auto_dev(self, v) -> None:
        self.team.auto_dev = bool(v)
        self.build()

    def _set_share(self, v) -> None:
        self.team.next_reg_share = max(0.0, min(0.80, v / 100.0))

    def _set_share_ciclo(self, v) -> None:
        self.team.next_cycle_share = max(0.0, min(0.80, v / 100.0))

    def _set_area(self, key, v) -> None:
        nextcar.set_brief(self.team, key, v)

    def apply_plan(self) -> None:
        sug = engineering.suggested_allocation(self.gs)
        self.team.resource_alloc = sug
        self.app.toast("Piano di sviluppo aggiornato secondo gli ingegneri.")

    def refresh(self) -> None:
        self.build()
        self._brief = engineering.briefing(self.gs)
        self._report = engineering.field_report(self.gs)

    def _righe_progetto(self, larga: int) -> list:
        """Le righe sopra ai cursori della vettura che verra', gia' messe in fila.

        Ogni riga e' (pezzi a sinistra, pezzo a destra), e un pezzo e'
        (testo, corpo, colore, grassetto). Quando c'e' larghezza sono tre righe,
        ognuna con la sua nota a destra. A 1180 non ci stavano: la frase dei capi
        e la fedelta' alla linea si scrivevano una sopra l'altra, e cosi' le
        quote del budget e dove e' andato il lavoro. Allora la frase prende la
        riga intera, fedelta' e lavoro fatto ne dividono una, e le quote vanno
        sotto da sole - in breve, se nemmeno cosi' ci stanno.
        """
        gs, team = self.gs, self.team
        f = nextcar.fidelity(team)
        proj = nextcar.projection(gs, team)
        atteso = nextcar.expected_gain(gs, team)
        titolo = ((f"PROGETTO VETTURA {gs.season + 1}", 12, T.GOLD, True),
                  (f"gia' in cassaforte: {atteso:+.1f} di media", 11,
                   T.OK if atteso > 0.4 else T.DIM_2, False))
        tp = team.role("team_principal")
        td = team.role("technical_director")
        col_f = T.OK if f > 0.75 else (T.WARN if f > 0.5 else T.BAD)
        chi = f"{tp.last if tp else 'Il team principal'} e {td.last if td else 'il tecnico'}"
        if f > 0.8:
            frase = f"{chi}: quello che chiedi, il reparto lo fa."
        elif f > 0.55:
            frase = f"{chi}: la linea arriva, ma per strada si perde qualcosa."
        else:
            frase = f"{chi}: il reparto fa quello che gli riesce, non quello che chiedi."
        frase = (frase, 12, col_f, False)
        fedelta = (f"fedelta' alla linea {f*100:.0f}%", 11, col_f, False)
        # e in chiaro, in milioni: dove va il budget del reparto. E' la riga che
        # serve per decidere, perche' una percentuale non dice quanto si sta
        # togliendo alla macchina con cui si corre domenica
        quote = development.quote_sviluppo(gs, team)
        budget = development.budget_headroom(gs, team)
        parti = [("oggi", quote["oggi"], T.TEXT),
                 (f"vettura {gs.season + 1}", quote["anno"], T.GOLD)]
        if quote["ciclo"] > 0:
            parti.append(("ciclo nuovo", quote["ciclo"], T.ACCENT))
        pezzi = [(f"{eti} {q*100:.0f}% ({budget * q:.1f} M$/gara)", 11, col, True)
                 for eti, q, col in parti]
        # dove e' andato finora il lavoro: sulla stessa riga della ripartizione,
        # a destra. Impilarlo sotto lo faceva finire sopra al primo cursore
        forte = max(proj, key=proj.get) if proj else None
        dove = ((f"finora su {nextcar.AREE[forte]['label'].lower()}"
                 if forte and proj[forte] > 0.2 else "niente dirottato finora"),
                11, T.DIM_2, False)

        def largo(*roba) -> int:
            return (sum(T.width(t, c, g) for t, c, _col, g in roba)
                    + 14 * (len(roba) - 1))

        if largo(*pezzi) > larga:
            # i milioni restano, la percentuale si toglie: e' il numero che
            # dice quanto si toglie alla macchina di domenica
            pezzi = [(f"{eti} {budget * q:.1f} M$/gara", 11, col, True)
                     for eti, q, col in parti]
        righe = [([titolo[0]], titolo[1])]
        if largo(frase) + 16 + largo(fedelta) <= larga:
            righe.append(([frase], fedelta))
            fedelta = None
        else:
            righe.append(([frase], None))
        if fedelta is None and largo(*pezzi) + 16 + largo(dove) <= larga:
            righe.append((pezzi, dove))
        else:
            righe.append(([fedelta] if fedelta else [], dove))
            righe.append((pezzi, None))
        return righe

    def draw(self, surf) -> None:
        r = self.rect
        if self._brief is None:
            self.refresh()
        T.text(surf, "CONFRONTO TECNICO", (r.x, r.y + 4), 22, T.TEXT, bold=True)
        if self.vista == "griglia":
            self._disegna_griglia(surf, r)
            super().draw(surf)
            return
        left = pygame.Rect(r.x, r.y + TESTA_TECNICA, r.w * 0.46, r.h - TESTA_TECNICA)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        titolo = T.text(surf, "RIUNIONE CON I RESPONSABILI", (left.x + 16, left.y + 12),
                        12, T.DIM_2, bold=True)
        if self.team.auto_dev:
            parti = engineering.suggested_parts(self.gs, self.team, 3)
            nomi = ", ".join(C.CAR_PARTS[p]["label"].lower() for p in parti[:3])
            # nello spazio che il titolo lascia: al 60% del pannello, a 1180 ci
            # finiva sopra
            T.text(surf, f"lavorano da soli su {nomi}", (left.right - 16, left.y + 12),
                   11, T.OK, align="right", maxw=left.right - 16 - (titolo.right + 12))
        # il progetto della vettura che verra' si misura prima della riunione:
        # quante righe prende dipende dalla larghezza, e la riunione si ferma
        # dove comincia lui
        righe_p = self._righe_progetto(left.w - 32)
        ty = self.nc_y - 8 - 18 * len(righe_p)
        y = left.y + 40
        saltati = 0
        for speaker, line in self._brief:
            righe = T.wrap(line, 13, left.w - 44)
            alto = 20 + len(righe) * 18 + 12
            # si guarda prima se ci sta tutto: sotto ci va il progetto della
            # macchina nuova, e mezza frase sopra il titolo non si legge
            if y + alto > ty:
                saltati += 1
                continue
            T.text(surf, speaker, (left.x + 16, y), 14, T.ACCENT, bold=True)
            y += 20
            for riga in righe:
                T.text(surf, riga, (left.x + 24, y), 13, T.TEXT)
                y += 18
            y += 12
        if saltati and y + T.line_h(11) <= ty:
            T.text(surf, f"e altri {saltati} interventi: la riunione e' lunga",
                   (left.x + 16, y), 11, T.DIM_2, maxw=left.w - 32)

        # --- il progetto della vettura dell'anno prossimo
        for i, (sinistra, destra) in enumerate(righe_p):
            ry = ty + 18 * i
            xq = left.x + 16
            for testo, corpo, col, grasso in sinistra:
                T.text(surf, testo, (xq, ry), corpo, col, bold=grasso,
                       maxw=left.right - 16 - xq)
                xq += T.width(testo, corpo, grasso) + 14
            if destra:
                testo, corpo, col, grasso = destra
                T.text(surf, testo, (left.right - 16, ry), corpo, col, bold=grasso,
                       align="right", maxw=left.right - 16 - (xq + 2))

        right = pygame.Rect(r.x + r.w * 0.48, r.y + TESTA_TECNICA, r.w * 0.52 - 4,
                            r.h - TESTA_TECNICA)
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "DOVE SIAMO RISPETTO ALLA GRIGLIA", (right.x + 16, right.y + 12), 12,
               T.DIM_2, bold=True)
        hy = right.y + 40
        # le colonne si spartiscono il pannello: a larghezza fissa, su una
        # finestra stretta l'ultima finiva fuori e non si vedeva
        cx = {"noi": right.w * 0.44, "migliore": right.w * 0.55,
              "gap": right.w * 0.79, "pos": right.w * 0.92}
        for lab, x in (("AREA", 16), ("NOI", cx["noi"]), ("MIGLIORE", cx["migliore"]),
                       ("GAP", cx["gap"]), ("POS", cx["pos"])):
            T.text(surf, lab, (right.x + x, hy), 11, T.DIM_2, bold=True)
        y = hy + 22
        for area, lab in engineering.AREAS.items():
            d = self._report[area]
            T.text(surf, lab, (right.x + 16, y), 14, T.TEXT, maxw=cx["noi"] - 24)
            T.text(surf, f"{d['mine']:.0f}", (right.x + cx["noi"], y), 14,
                   T.stat_colour(d["mine"], 40, 80), bold=True)
            T.text(surf, f"{d['best']:.0f} {d['best_team']}", (right.x + cx["migliore"], y),
                   13, T.DIM, maxw=cx["gap"] - cx["migliore"] - 8)
            gap = d["delta"]
            T.text(surf, f"{gap:+.0f}", (right.x + cx["gap"], y), 14,
                   T.OK if gap >= -2 else (T.WARN if gap > -14 else T.BAD), bold=True)
            T.text(surf, f"{d['rank']}o", (right.x + cx["pos"], y), 14, T.TEXT)
            T.bar(surf, (right.x + 16, y + 20, right.w - 40, 5), d["mine"], 100,
                  T.stat_colour(d["mine"], 40, 80))
            y += 40
        T.text(surf, "Le stime sugli avversari migliorano con lo scouting e con le gare disputate.",
               (right.x + 16, right.bottom - 30), 12, T.DIM_2)
        super().draw(surf)


# ================================================================ POWER UNIT
# Come si chiamano i cinque assi su cui si sviluppa una power unit, adesso che
# la potenza di picco ha un tetto che nessuno scavalca.
ETICHETTE_PU = (
    ("power", "Termico, verso il tetto"),
    ("recupero", "Recupero in frenata"),
    ("software", "Centralina e passaggio"),
    ("reliability", "Affidabilita'"),
    ("efficiency", "Consumi"),
)


class PowerUnitPage(Page):
    """Il reparto motori: sviluppo, confronto coi motoristi, programma proprio."""

    # Quanto prende a destra il blocco del programma in corso, dal titolo alle
    # tre righe sul debutto: sono i passi con cui lo scrive draw()
    ALTO_PROGRAMMA = 224

    def build(self) -> None:
        self.found_note = ""
        self.b_reparto = None
        r = self.rect
        self.widgets = []
        gs, team = self.gs, self.team
        left = pygame.Rect(r.x, r.y + 96, r.w * 0.46, r.h - 96)
        self.b_omologa = None
        if self._can_homologate():
            # la y vera gliela da' il disegno, quando sa dove finisce il testo
            self.b_omologa = Button((left.x + 16, left.bottom - 58, left.w - 32, 40),
                                    "Omologa la specifica nuova",
                                    self.homologate, "primary")
            self.widgets.append(self.b_omologa)
        # dove il banco lavora: una riga per asse, con due pulsanti per
        # spostare il lavoro. La y la sa anche il disegno, che usa la stessa
        # formula: l'elenco dei motoristi ha altezza fissa
        self.assi_y = int(left.y + 42 + 52 * len(gs.engine_makers) + 26)
        self.b_focus = {}
        if team.works and not powertrain.locked(gs):
            for i, attr in enumerate(powertrain.PU_ATTRS):
                yy = self.assi_y + i * 24
                meno = Button((left.right - 58, yy - 2, 26, 20), "-", style="tab")
                meno.on_click = (lambda a=attr: self.sposta_focus(a, -1))
                piu = Button((left.right - 30, yy - 2, 26, 20), "+", style="tab")
                piu.on_click = (lambda a=attr: self.sposta_focus(a, +1))
                self.b_focus[attr] = (meno, piu)
                self.widgets += [meno, piu]
        right = pygame.Rect(r.x + r.w * 0.48, r.y + 96, r.w * 0.52 - 4, r.h - 96)
        y = right.y + 300
        # il programma sul motore che verra': si apre quando un ciclo nuovo e'
        # all'orizzonte, e da li' in poi si puo' scommettere
        self.arch_y = 0
        if self._ciclo_futuro() and not powertrain.has_program(gs) \
                and not powertrain.ready_to_debut(gs):
            self.arch_y = y
            from ...core import architetture as AR
            prog = powertrain.programma_arch(team)
            larga = (right.w - 32 - 9) / 4.0
            for i, aid in enumerate(AR.catalogo()):
                bx = right.x + 16 + (i % 4) * (larga + 3)
                by = y + 30 + (i // 4) * 34
                b = Button((int(bx), int(by), int(larga), 30), AR.etichetta(gs, aid),
                           style="tab")
                b.on_click = (lambda k=aid: self.set_arch(k))
                b.active = (prog.get("arch") == aid)
                self.widgets.append(b)
            if prog.get("arch"):
                b = Button((right.x + 16, y + 130, 40, 28), "-", style="tab")
                b.on_click = (lambda: self.set_budget(-2.0))
                self.widgets.append(b)
                b = Button((right.x + 60, y + 130, 40, 28), "+", style="tab")
                b.on_click = (lambda: self.set_budget(2.0))
                self.widgets.append(b)
                b = Button((right.right - 156, y + 130, 140, 28), "Sospendi", style="ghost")
                b.on_click = self.stop_arch
                self.widgets.append(b)
            y += 170
        # il pulsante del reparto: la y vera gliela da' il disegno, sotto il
        # testo che lo spiega
        if powertrain.ready_to_debut(gs):
            self.b_reparto = Button((right.x + 16, y, right.w - 32, 42),
                                    "Porta in pista la nostra power unit",
                                    self.debut, "primary")
            self.widgets.append(self.b_reparto)
        elif not team.works and not powertrain.has_program(gs):
            can, why = powertrain.can_found(team)
            costo, _stagioni = powertrain.piano_fondazione(team)
            b = Button(
                (right.x + 16, y, right.w - 32, 42),
                f"Fonda il reparto motori ({costo:.0f} M$)"
                if can else "Reparto motori fuori dalla nostra portata",
                self.start_program, "primary" if can else "ghost")
            b.enabled = can
            b.tip = why
            self.b_reparto = b
            self.widgets.append(b)
            self.found_note = "" if can else why

    def refresh(self) -> None:
        self.build()

    # ------------------------------------------------------------------ misure
    # I pannelli erano alti quanto la finestra e basta. A 1180x680 gli assi del
    # motore uscivano dal fondo a sinistra, e a destra il pulsante del reparto
    # non aveva dove stare. Qui si misura quanto serve a ogni colonna, con gli
    # stessi passi del disegno, e i pannelli crescono: la pagina scorre.
    def _fine_sinistra(self) -> int:
        """Dove finisce la colonna di sinistra: assi, specifica e omologazione."""
        gs, team = self.gs, self.team
        y = self.assi_y + 24 * len(ETICHETTE_PU)
        if getattr(self, "b_focus", None):
            quote = powertrain.focus_di(powertrain.maker(gs, team))
            if quote.get("power", 0.0) - powertrain.POWER_SICURO > 0:
                y += 18
        y += 12 + 22
        if powertrain.locked(gs) or not team.works:
            y += T.font(13).get_height()
        else:
            y += 22 + 24 + 20 + 24
        if getattr(self, "b_omologa", None) is not None:
            y += 8 + self.b_omologa.rect.h
        return y + 14

    def _testo_reparto(self) -> str:
        """Il testo sotto ai numeri del reparto, per chi il motore lo compra e
        per chi lo costruisce. Un programma in corso ha il suo blocco."""
        team = self.team
        if team.works:
            return ("Costruiamo la nostra power unit: il budget qui sopra e' quello "
                    "che il reparto motori spende a ogni gara. Sta fuori dal tetto di "
                    "spesa della squadra, come nella realta'.")
        eng = powertrain.maker(self.gs, team)
        return (f"Compriamo la power unit da {eng.get('name', '-')} per "
                f"{team.engine_customer_cost:.0f} M$ a stagione, e ci teniamo la "
                "specifica che decidono loro. Fondando un reparto nostro potremmo "
                "svilupparla in casa, ma servono anni e un buon responsabile "
                "powertrain.")

    def _fine_destra(self, right) -> int:
        """Dove finisce la colonna di destra: righe, programma, testo, pulsante
        del reparto e il perche' sotto di lui."""
        gs, team = self.gs, self.team
        y = right.y + 96 + 22 * (8 if team.works else 7) + 10
        if getattr(self, "arch_y", 0):
            y = max(y, self.arch_y + 170)
        if powertrain.locked(gs):
            y += 24
        if gs.regulations.get("pu_equalisation"):
            y += 22
        if powertrain.has_program(gs):
            y += self.ALTO_PROGRAMMA
        else:
            y += (len(T.wrap(self._testo_reparto(), 13, right.w - 32))
                  * (T.line_h(13) + 2))
        if getattr(self, "b_reparto", None) is not None:
            y += 8 + self.b_reparto.rect.h
        if getattr(self, "found_note", ""):
            y += 8 + len(T.wrap(self.found_note, 13, right.w - 32)) * T.line_h(13)
        return y + 14

    def _ciclo_futuro(self) -> bool:
        """C'e' un ciclo nuovo all'orizzonte su cui valga la pena scommettere?"""
        from ...core import rules
        return bool(rules.talks(self.gs)
                    or (self.gs.regulations.get("pending_cycle") or {}).get("season"))

    def sposta_focus(self, attr: str, verso: int) -> None:
        """Sposta un pezzo di banco su un asse, togliendolo agli altri."""
        eng = powertrain.maker(self.gs, self.team)
        quote = dict(powertrain.focus_di(eng))
        passo = 0.05
        nuovo = max(0.0, min(1.0, quote[attr] + verso * passo))
        resto = [a for a in powertrain.PU_ATTRS if a != attr]
        avanzo = sum(quote[a] for a in resto)
        delta = nuovo - quote[attr]
        if avanzo <= 1e-6 and delta > 0:
            return
        quote[attr] = nuovo
        for a in resto:
            quote[a] = max(0.0, quote[a] - delta * (quote[a] / avanzo if avanzo else 0.0))
        ok, msg = powertrain.imposta_focus(self.gs, self.team.engine, quote)
        if not ok:
            self.app.toast(msg)
        self.build()

    def set_arch(self, aid: str) -> None:
        prog = powertrain.programma_arch(self.team)
        budget = float(prog.get("budget", 0.0)) or 6.0
        ok, msg = powertrain.avvia_arch(self.gs, self.team, aid, budget)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def set_budget(self, delta: float) -> None:
        prog = powertrain.programma_arch(self.team)
        if not prog.get("arch"):
            return
        powertrain.avvia_arch(self.gs, self.team, prog["arch"],
                              float(prog.get("budget", 0.0)) + delta)
        self.build()

    def stop_arch(self) -> None:
        ok, msg = powertrain.chiudi_arch(self.gs, self.team)
        self.app.toast(msg)
        self.build()

    def start_program(self) -> None:
        ok, msg = powertrain.start_program(self.gs, self.team)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _can_homologate(self) -> bool:
        """La specifica la decide chi il motore lo costruisce."""
        gs, team = self.gs, self.team
        if not team.works or powertrain.locked(gs):
            return False
        sp = powertrain.spec(gs, team.engine)
        return (powertrain.spec_value(sp) > 0.05
                and powertrain.specs_left(gs, team.engine) > 0)

    def homologate(self) -> None:
        ok, msg = powertrain.homologate(self.gs, self.team.engine)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def debut(self) -> None:
        ok, msg = powertrain.debut(self.gs)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def draw(self, surf) -> None:
        r, gs, team = self.rect, self.gs, self.team
        eng = powertrain.maker(gs, team)
        T.text(surf, "POWER UNIT", (r.x, r.y + 10), 22, T.TEXT, bold=True)
        status = ("costruttore" if team.works else
                  "team ufficiale" if team.is_partner else
                  "cliente, reparto in costruzione" if powertrain.has_program(gs) else "cliente")
        T.text(surf, f"{eng.get('name', '-')} - {status}", (r.x, r.y + 42), 14, T.DIM)

        # --- confronto fra i motoristi -----------------------------------
        left = pygame.Rect(r.x, r.y + 96, r.w * 0.46, r.h - 96)
        right = pygame.Rect(r.x + r.w * 0.48, r.y + 96, r.w * 0.52 - 4, r.h - 96)
        left.h = right.h = max(left.h, self._fine_sinistra() - left.y,
                               self._fine_destra(right) - right.y)
        T.panel(surf, left, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "I MOTORISTI", (left.x + 16, left.y + 12), 12, T.DIM_2, bold=True)
        y = left.y + 42
        ranked = sorted(gs.engine_makers.items(), key=lambda kv: -powertrain.rating(kv[1]))
        for eid, m in ranked:
            mine = (eid == team.engine)
            builder = powertrain.builder_of(gs, eid)
            col = T.ACCENT if mine else T.TEXT
            T.text(surf, m.get("name", eid), (left.x + 16, y), 14, col, bold=mine,
                   maxw=left.w * 0.55)
            T.text(surf, f"{powertrain.rating(m):.1f}", (left.right - 16, y), 14, col,
                   bold=True, align="right")
            who = builder.short if builder else "nessuna squadra ufficiale"
            n = len(powertrain.customers_of(gs, eid))
            T.text(surf, f"{who} - {n} client{'e' if n == 1 else 'i'}",
                   (left.x + 16, y + 18), 11, T.DIM_2, maxw=left.w - 32)
            T.bar(surf, (left.x + 16, y + 34, left.w - 32, 6), powertrain.rating(m), 100,
                  T.ACCENT if mine else T.PANEL_3)
            y += 52

        y += 4
        sp = powertrain.spec(gs, team.engine)
        # i numeri del banco li vede solo chi il motore lo costruisce
        nostro = team.works
        T.text(surf, "LA NOSTRA UNITA'", (left.x + 16, y), 12, T.DIM_2, bold=True)
        if nostro:
            T.text(surf, "in banco", (left.right - 16, y), 11, T.DIM_2, align="right")
        y += 22
        y = self.assi_y
        quote = powertrain.focus_di(eng)
        comandi = bool(getattr(self, "b_focus", None))
        for attr, label in ETICHETTE_PU:
            T.text(surf, label, (left.x + 16, y), 13, T.DIM, maxw=left.w * 0.42)
            g = float(sp["gain"].get(attr, 0.0))
            xval = left.right - (156 if comandi else (70 if nostro else 16))
            T.text(surf, f"{float(eng.get(attr, 85)):.1f}", (xval, y), 13, T.TEXT,
                   bold=True, align="right")
            if nostro and abs(g) > 0.01:
                T.text(surf, f"{g:+.1f}", (xval + 44, y), 12,
                       T.OK if g > 0 else T.BAD, bold=True, align="right")
            if comandi:
                # la quota di banco su questo asse: e' la sola cosa che il
                # giocatore decide, e da qui si vede dove sta andando il lavoro
                T.bar(surf, (left.right - 152, y + 5, 88, 7), quote[attr] * 100, 60,
                      T.ACCENT if quote[attr] > 0.26 else T.PANEL_3)
            y += 24
        if comandi:
            eccesso = quote.get("power", 0.0) - powertrain.POWER_SICURO
            if eccesso > 0:
                T.text(surf, f"Cosi' tanto sul termico costa affidabilita': "
                             f"{-eccesso * powertrain.POWER_COSTO * 100:.1f} a gara.",
                       (left.x + 16, y), 11, T.WARN, maxw=left.w - 32)
                y += 18

        # --- la specifica che sta crescendo al banco ----------------------
        y += 12
        T.text(surf, "SPECIFICA IN LAVORAZIONE", (left.x + 16, y), 12, T.DIM_2, bold=True)
        y += 22
        if powertrain.locked(gs):
            T.text(surf, "Sviluppo congelato: si corre con quello che c'e'.",
                   (left.x + 16, y), 13, T.WARN, maxw=left.w - 32)
        elif not team.works:
            costruttore = powertrain.builder_of(gs, team.engine)
            chi = costruttore.short if costruttore else eng.get("name", "il motorista")
            T.text(surf, f"La specifica la decide {chi}: noi la montiamo e basta. "
                         f"E' il prezzo di comprare il motore invece di farlo.",
                   (left.x + 16, y), 13, T.DIM, maxw=left.w - 32)
        else:
            valore = powertrain.spec_value(sp)
            conf = powertrain.spec_confidence(gs, team.engine)
            odds = powertrain.spec_odds(gs, team.engine)
            rimaste = powertrain.specs_left(gs, team.engine)
            T.text(surf, f"Vale {valore:+.2f} dopo {sp.get('races', 0)} gare di banco",
                   (left.x + 16, y), 13, T.TEXT if valore > 0.05 else T.DIM,
                   maxw=left.w - 32)
            T.text(surf, f"{rimaste} su {powertrain.specs_allowed(gs)}",
                   (left.right - 16, y), 13, T.GOLD if rimaste else T.BAD,
                   bold=True, align="right")
            y += 22
            col = T.OK if conf > 0.62 else (T.WARN if conf > 0.38 else T.BAD)
            T.text(surf, "Fiducia del banco", (left.x + 16, y), 13, T.DIM)
            T.bar(surf, (left.x + 160, y + 5, left.w - 250, 8), conf * 100, 100, col)
            T.text(surf, f"{conf*100:.0f}%", (left.right - 16, y), 13, col,
                   bold=True, align="right")
            y += 24
            T.text(surf, f"fallisce {odds['fallito']*100:.0f}%   "
                         f"sotto le attese {odds['sottotono']*100:.0f}%   "
                         f"oltre {odds['oltre']*100:.0f}%",
                   (left.x + 16, y), 12, T.DIM_2, maxw=left.w - 32)
            y += 20
            if rimaste <= 0:
                T.text(surf, "Gettoni finiti: il resto del lavoro va all'anno prossimo.",
                       (left.x + 16, y), 12, T.WARN, maxw=left.w - 32)
            elif sp.get("races", 0) < 5:
                T.text(surf, "Piu' resta al banco, meno sorprese in pista.",
                       (left.x + 16, y), 12, T.DIM_2, maxw=left.w - 32)
            y += 24

        # il pulsante sta sotto quello che c'e' scritto, non a un'altezza fissa:
        # su una finestra bassa ci finiva in mezzo
        if getattr(self, "b_omologa", None) is not None:
            self.b_omologa.rect.y = int(max(y + 8, left.bottom - 58))

        # --- reparto e programma -----------------------------------------
        T.panel(surf, right, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "IL NOSTRO REPARTO", (right.x + 16, right.y + 12), 12, T.DIM_2, bold=True)

        hop = team.role("head_of_powertrain")
        ceil = powertrain.ceiling(gs, team)
        clients = powertrain.customers_of(gs, team.engine) if team.works else []
        y = right.y + 96
        from ...core import season as SEASON
        rows = [
            ("Budget del reparto", f"{SEASON.player_budgets(gs)[1]:.2f} M$ a gara"),
            ("Responsabile powertrain", hop.name if hop else "nessuno"),
            ("Qualita' del reparto", f"{team.pu_strength:.0f} / 100"),
            ("Resa dell'investimento", f"x{powertrain.dev_rate(gs, team):.2f}"),
            ("Tetto raggiungibile", f"{ceil:.1f}"),
            ("Integrazione nella vettura", f"{powertrain.integration(gs, team) * 100:.0f}%"),
        ]
        if team.works:
            rows.append(("Gestione del reparto", f"-{powertrain.PU_OPERATING_COST:.0f} M$ all'anno"))
            income = sum(c.engine_customer_cost for c in clients)
            rows.append(("Forniture ai clienti",
                         f"+{income:.0f} M$ da {len(clients)}" if clients else "nessun cliente"))
        else:
            rows.append(("Fornitura che paghiamo", f"-{team.engine_customer_cost:.0f} M$ all'anno"))
        for k, v in rows:
            T.text(surf, k, (right.x + 16, y), 13, T.DIM)
            T.text(surf, v, (right.right - 16, y), 13, T.TEXT, bold=True, align="right",
                   maxw=right.w * 0.5)
            y += 22

        y += 10
        if getattr(self, "arch_y", 0):
            y = max(y, self.arch_y + 170)
        if powertrain.locked(gs):
            T.text(surf, "Sviluppo power unit congelato dal regolamento.",
                   (right.x + 16, y), 13, T.WARN, bold=True, maxw=right.w - 32)
            y += 24
        if gs.regulations.get("pu_equalisation"):
            T.text(surf, "Equalizzazione in vigore: chi e' indietro sviluppa di piu'.",
                   (right.x + 16, y), 12, T.DIM, maxw=right.w - 32)
            y += 22

        # --- il motore del regolamento che verra' ------------------------
        if getattr(self, "arch_y", 0):
            from ...core import architetture as AR
            from ...core import rules
            ay = self.arch_y
            prog = powertrain.programma_arch(team)
            st = rules.talks(gs)
            ciclo = gs.regulations.get("pending_cycle") or {}
            T.text(surf, "IL MOTORE CHE VERRA'", (right.x + 16, ay), 12, T.DIM_2, bold=True)
            if ciclo.get("arch"):
                T.text(surf, f"deciso: {AR.etichetta(gs, ciclo['arch'])} dal {ciclo['season']}",
                       (right.right - 16, ay), 12, T.GOLD, bold=True, align="right")
            elif st and st.get("motori"):
                testa = max(st["motori"], key=st["motori"].get)
                T.text(surf, f"bozza: {AR.etichetta(gs, testa)} "
                             f"{st['motori'][testa]*100:.0f}%",
                       (right.right - 16, ay), 12, T.WARN, bold=True, align="right")
            if prog.get("arch"):
                inv = float(prog.get("investito", 0.0))
                da = int(prog.get("da", gs.season))
                att = AR.attrezzatura(gs, team, prog["arch"])
                T.text(surf, f"{AR.descrizione(gs, prog['arch'])}",
                       (right.x + 16, ay + 100), 12, T.DIM, maxw=right.w - 32)
                col = T.OK if att >= 1.05 else (T.WARN if att >= 0.85 else T.BAD)
                T.text(surf, f"Chiede {AR.mestiere_forte(gs, prog['arch'])}: "
                             f"noi valiamo x{att:.2f}",
                       (right.x + 16, ay + 118), 12, col, maxw=268)
                T.text(surf, f"{inv:.0f} M$ dal {da}",
                       (right.x + 292, ay + 118), 12, T.DIM, maxw=right.w - 308)
                T.text(surf, f"{float(prog.get('budget', 0.0)):.0f} M$ a stagione",
                       (right.x + 108, ay + 134), 13, T.TEXT, bold=True)
            else:
                T.text(surf, "Si puo' cominciare a lavorare sull'architettura che si "
                             "pensa arrivera', anche prima che il tavolo decida. Se e' "
                             "quella giusta si arriva pronti, se no resta il mestiere - "
                             "e quanto rende lo dicono gli ingegneri e la fabbrica.",
                       (right.x + 16, ay + 100), 12, T.DIM, maxw=right.w - 32)

        p = powertrain.program(gs)
        if powertrain.has_program(gs):
            T.text(surf, "PROGRAMMA IN CORSO", (right.x + 16, y), 12, T.DIM_2, bold=True)
            y += 22
            T.text(surf, f"Livello raggiunto {p['level']:.1f} su un tetto di {ceil:.1f}",
                   (right.x + 16, y), 13, T.TEXT, maxw=right.w - 32)
            T.bar(surf, (right.x + 16, y + 22, right.w - 32, 8), p["level"], 100, T.OK)
            y += 40
            T.text(surf, f"Investiti {p['invested']:.0f} M$ - in pista dal {p['ready_season']}",
                   (right.x + 16, y), 12, T.DIM, maxw=right.w - 32)
            y += 26
            from ...core import season as SEASON
            o = powertrain.debut_outlook(gs, SEASON.player_budgets(gs)[1])
            T.text(surf, "QUANDO PORTARLA IN PISTA", (right.x + 16, y), 12, T.DIM_2, bold=True)
            y += 22
            gap = o["gap_now"]
            T.text(surf, "Oggi il nostro motore vale", (right.x + 16, y), 13, T.DIM)
            T.text(surf, f"{o['now']:.1f}", (right.x + 240, y), 13, T.TEXT, bold=True)
            T.text(surf, f"contro il {o['supplied']:.1f} che compriamo ({gap:+.1f})",
                   (right.x + 280, y), 13, T.OK if gap >= 0 else T.BAD)
            y += 22
            T.text(surf, f"Fra {o['horizon']} gare, se debutta subito",
                   (right.x + 16, y), 13, T.DIM)
            T.text(surf, f"{o['if_debut_now']:.1f}", (right.x + 240, y), 13, T.OK, bold=True)
            y += 20
            T.text(surf, f"Fra {o['horizon']} gare, se resta al banco",
                   (right.x + 16, y), 13, T.DIM)
            T.text(surf, f"{o['if_wait']:.1f}", (right.x + 240, y), 13, T.WARN, bold=True)
            y += 24
            for line in (f"Al banco si sviluppa al {o['bench_penalty']*100:.0f}% del ritmo: "
                         f"mancano i dati veri.",
                         "Correre con un motore acerbo costa punti adesso, ma lo fa",
                         "crescere piu' in fretta."):
                T.text(surf, line, (right.x + 16, y), 12, T.DIM_2, maxw=right.w - 32)
                y += 16
        else:
            # mandato a capo sulla larghezza vera: spezzato a mano, a 1180 la
            # prima riga finiva tagliata a "a stagio..."
            y += T.paragraph(surf, self._testo_reparto(), (right.x + 16, y), 13, T.DIM,
                             right.w - 32, leading=2)
        # il pulsante del reparto sta sotto quello che c'e' scritto, come quello
        # dell'omologazione: a 300 pixel fissi copriva le ultime due righe del
        # testo da cliente, che da quando le righe del reparto sono sette
        # comincia piu' in basso
        if getattr(self, "b_reparto", None) is not None:
            self.b_reparto.rect.y = int(y + 8)
            y += 8 + self.b_reparto.rect.h
        # e il perche' non si puo' fondare sta sotto di lui, nel suo pannello:
        # scritto in fondo alla pagina attraversava tutti e due i pannelli
        if getattr(self, "found_note", ""):
            T.paragraph(surf, self.found_note, (right.x + 16, y + 8), 13, T.WARN,
                        right.w - 32)
        super().draw(surf)
