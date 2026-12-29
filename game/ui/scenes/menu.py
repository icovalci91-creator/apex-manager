"""Menu principale e scelta della scuderia."""
from __future__ import annotations

import math
import pygame

from ... import config as C
from ... import storage
from ...core import difficolta as DIFF, guida as GUIDA, ruoli
from ...core.state import GameState
from .. import fx, pannello_audio
from .. import theme as T
from ..app import Scene
from ..widgets import Button, TextInput, Toggle


class MenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.t = 0.0
        self.build()

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        cx = w // 2
        self.widgets = []
        y = h // 2 - 10
        self.widgets.append(Button((cx - 170, y, 340, 58), "Nuova carriera", self.new_game, "primary"))
        saves = storage.list_saves()
        self.widgets.append(Button((cx - 170, y + 72, 340, 50), "Continua",
                                   self.load_game, "normal" if saves else "ghost"))
        self.widgets[-1].enabled = bool(saves)
        if not storage.IS_WEB:
            self.widgets.append(Button((cx - 170, y + 134, 340, 50), "Esci", self.quit, "ghost"))
        # il suono, in basso a destra
        pannello_audio.aggiungi(self.widgets, w - 420, h - 58, 396, self.build)
        # e la grafica, subito sopra: si mette in fila dal basso, e quante
        # righe sono lo si sa solo dopo averle messe
        prima = len(self.widgets)
        righe = pannello_audio.aggiungi_video(self.widgets, w - 420, 0, 396, self.app,
                                              self.build, velocita=True)
        for wd in self.widgets[prima:]:
            wd.rect.y += h - 58 - 44 * righe

    def on_resize(self) -> None:
        self.build()

    def new_game(self) -> None:
        self.app.push(TeamSelectScene(self.app))

    def load_game(self) -> None:
        saves = storage.list_saves()
        if not saves:
            return
        try:
            gs = GameState.from_dict(storage.read_save(saves[0]))
        except Exception as exc:                      # salvataggio incompatibile
            self.app.toast(f"Salvataggio non leggibile: {exc}")
            return
        gs.nome_partita = storage.nome_carriera(saves[0])
        self.app.gs = gs
        self.app.weekend = None
        from .shell import GameShell
        self.app.replace(GameShell(self.app))

    def quit(self) -> None:
        self.app.running = False

    def update(self, dt: float) -> None:
        self.t += dt

    # il circuito che gira dietro al titolo: uno vero, disegnato grande e
    # appena accennato, con una luce che ci corre sopra come una macchina
    _PISTA = None

    @classmethod
    def _pista(cls) -> list:
        if cls._PISTA is None:
            try:
                import json
                from ...model.track import Track
                dati = json.loads((C.ROOT / "data" / "tracks.json").read_text(encoding="utf-8"))
                voce = next(t for t in dati["tracks"] if t["id"] == "suzuka")
                cls._PISTA = list(Track.from_dict(voce).points)
            except Exception:
                cls._PISTA = []
        return cls._PISTA

    def draw(self, surf) -> None:
        w, h = surf.get_size()
        t = self.t
        # la pista, a destra, grande e scura
        punti = self._pista()
        if punti:
            lato = min(w, h) * 0.95
            ox, oy = w * 0.5 - lato * 0.5, h * 0.5 - lato * 0.52
            pts = [(ox + x * lato, oy + y * lato) for x, y in punti[::2]]
            pygame.draw.lines(surf, (24, 32, 46), True, pts, 9)
            pygame.draw.lines(surf, (32, 42, 60), True, pts, 3)
            n = len(pts)
            testa = (t * 0.07 % 1.0) * n
            # la scia: una fila di luci che si spengono dietro alla testa
            if not fx.LEGGERO:
                for k in range(40, 0, -1):
                    i = int(testa - k * 1.6) % n
                    q = 1.0 - k / 40.0
                    fx.splendi(surf, pts[i], int(8 + 22 * q), T.ACCENT, 0.10 + 0.35 * q * q)
            p = pts[int(testa) % n]
            fx.splendi(surf, p, 70, T.ACCENT, 0.9)
            pygame.draw.circle(surf, (230, 250, 255), (int(p[0]), int(p[1])), 5)
        # il titolo, con la sua luce e il riflesso che ci passa sopra
        cy = h // 2 - 170
        fx.splendi(surf, (w // 2, cy + 40), 360, T.ACCENT, 0.10 + 0.03 * math.sin(t * 1.3))
        titolo = T.render(C.GAME_TITLE.upper(), 96, (240, 246, 255), bold=True)
        tr = titolo.get_rect(center=(w // 2, cy + 36))
        ombra = T.render(C.GAME_TITLE.upper(), 96, (0, 0, 0), bold=True, per=surf)
        ombra.set_alpha(140)
        surf.blit(ombra, tr.move(0, 6))
        surf.blit(T.render(C.GAME_TITLE.upper(), 96, (240, 246, 255), bold=True, per=surf), tr)
        if not fx.LEGGERO:
            q = (t % 5.0) / 5.0
            if q < 0.5:
                lama = pygame.Surface(titolo.get_size(), pygame.SRCALPHA)
                larga = tr.h
                x0 = int(-larga + (tr.w + 2 * larga) * fx.dolce(q / 0.5))
                for i in range(larga):
                    a = int(230 * (1.0 - abs(i / (larga - 1) * 2 - 1)) ** 2)
                    pygame.draw.line(lama, (120, 230, 255, a), (x0 + i, 0), (x0 + i - tr.h // 3, tr.h))
                lama.blit(titolo, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                surf.blit(lama, tr)
        # sotto, il sottotitolo spaziato fra due fili
        sotto = "M A N A G E R   D I   F O R M U L A   1"
        img = T.render(sotto, 18, T.ACCENT, bold=True, per=surf)
        sr = img.get_rect(center=(w // 2, tr.bottom + 16))
        surf.blit(img, sr)
        for verso in (-1, 1):
            x0 = sr.left - 24 if verso < 0 else sr.right + 24
            x1 = x0 + verso * 120
            surf.blit(fx.striscia_luce(120, 3, T.ACCENT, 0.9),
                      (min(x0, x1), sr.centery - 1), special_flags=pygame.BLEND_RGB_ADD)
        from ... import version
        T.text(surf, version.etichetta(), (w // 2, h - 40), 13, T.DIM_2, align="center")
        super().draw(surf)


class TeamSelectScene(Scene):
    def riposa(self) -> bool:
        return True

    def __init__(self, app):
        super().__init__(app)
        self.gs_preview = GameState.new_game("ferrari", True, seed=1)
        self.teams = sorted(self.gs_preview.teams.values(), key=lambda t: -t.reputation)
        self.sel = 0
        self.constructor = True
        self.build()

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.widgets = []
        self.cards = []
        # le carte si dividono lo spazio che c'e' fra il titolo e i comandi in
        # fondo: a misura fissa, sulla finestra piu' piccola le ultime tre
        # squadre finivano sotto ai pulsanti e le colonne fuori dallo schermo
        cols, gap = 4, 12
        cw = min(300, (w - 48 - (cols - 1) * gap) // cols)
        x0 = (w - (cols * cw + (cols - 1) * gap)) // 2
        righe = -(-len(self.teams) // cols)
        y0, fondo = 102, h - 172
        ch = min(132, (fondo - y0 - (righe - 1) * gap) // righe)
        y0 += max(0, (fondo - y0 - righe * ch - (righe - 1) * gap) // 2)
        for i, t in enumerate(self.teams):
            r = pygame.Rect(x0 + (i % cols) * (cw + gap), y0 + (i // cols) * (ch + gap), cw, ch)
            self.cards.append((r, t))
        self.toggle = Toggle((w // 2 - 300, h - 104, 380, 34),
                             "Costruttore completo (telaio + power unit)", self.constructor,
                             self.set_mode)
        self.widgets.append(self.toggle)
        self._sync_toggle()
        self.widgets.append(Button((w // 2 + 110, h - 110, 220, 46), "Inizia la carriera",
                                   self.start, "primary"))
        self.widgets.append(Button((w // 2 + 344, h - 110, 210, 46), "Fonda una scuderia",
                                   self.found, "normal"))
        self.widgets.append(Button((40, h - 110, 150, 46), "Indietro", self.app.pop, "ghost"))
        self.diff_btn = _bottone_difficolta((w // 2 - 300, h - 54, 260, 36), self)
        self.widgets.append(self.diff_btn)
        self.ruolo_btn = _bottone_ruolo((w // 2 + 110, h - 54, 260, 36))
        self.widgets.append(self.ruolo_btn)

    def on_resize(self) -> None:
        self.build()

    def set_mode(self, v: bool) -> None:
        self.constructor = v

    def _sync_toggle(self) -> None:
        """La scelta ha senso solo per un cliente che potrebbe farsi il motore."""
        t = self.teams[self.sel]
        self.toggle.enabled = (not t.works) and t.pu_capable
        if t.works:
            self.toggle.label = "Gia' motorista: telaio e power unit in casa"
            self.toggle.value = True
        elif not t.pu_capable:
            self.toggle.label = "Solo telaio: reparto motori fuori portata"
            self.toggle.value = False
        else:
            self.toggle.label = "Fonda il reparto power unit"
            self.toggle.value = self.constructor

    def effective_constructor(self, t) -> bool:
        return t.works or (t.pu_capable and self.constructor)

    def found(self) -> None:
        self.app.push(FoundTeamScene(self.app, self.gs_preview))

    def start(self) -> None:
        team = self.teams[self.sel]
        _comincia(self.app, GameState.new_game(team.id, self.effective_constructor(team)))

    def handle(self, ev) -> None:
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, (r, _t) in enumerate(self.cards):
                if r.collidepoint(ev.pos):
                    self.sel = i
                    self._sync_toggle()
                    return
        super().handle(ev)

    def draw(self, surf) -> None:
        w, h = surf.get_size()
        T.text(surf, "SCEGLI LA TUA SCUDERIA", (w // 2, 24), 34, T.TEXT, bold=True, align="center")
        T.text(surf, "La reputazione determina budget, strutture e qualita' dello staff di partenza.",
               (w // 2, 66), 15, T.DIM, align="center")
        mouse = pygame.mouse.get_pos()
        for i, (r0, t) in enumerate(self.cards):
            col = T.hex_rgb(t.colour)
            sel = (i == self.sel)
            hov = r0.collidepoint(mouse)
            # la carta sotto al mouse si alza, quella scelta si accende
            su = fx.verso(("carta", t.id), 1.0 if (hov or sel) else 0.0, 12.0)
            r = r0.move(0, -int(round(4 * su)))
            if sel:
                fx.splendi(surf, r.center, int(r.w * 0.75), col, 0.30)
            T.panel(surf, r, T.mix(T.PANEL, T.PANEL_2, su), radius=10,
                    border=col if sel else T.mix(T.LINE, col, 0.5 * su), width=2 if sel else 1)
            # la livrea: una banda obliqua del colore della squadra sul lato
            banda = [(r.right - 70, r.y + 1), (r.right - 40, r.y + 1),
                     (r.right - 90, r.bottom - 1), (r.right - 120, r.bottom - 1)]
            livrea = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.polygon(livrea, (*col, int(40 + 50 * su)),
                                [(x - r.x, y - r.y) for x, y in banda])
            surf.blit(livrea, r.topleft)
            pygame.draw.rect(surf, col, (r.x, r.y, r.w, 5), border_top_left_radius=10,
                             border_top_right_radius=10)
            T.text(surf, t.short, (r.x + 14, r.y + 16), 20, T.TEXT, bold=True, maxw=r.w - 28)
            eng = self.gs_preview.engine_makers[t.engine]["name"]
            stato = ("Motorista" if t.works else
                     "Team ufficiale" if t.is_partner else "Cliente")
            T.text(surf, f"{stato} - {eng}",
                   (r.x + 14, r.y + 42), 13, T.DIM, maxw=r.w - 28)
            drs = self.gs_preview.drivers_of(t.id)
            T.text(surf, " / ".join(d.last for d in drs), (r.x + 14, r.y + 62), 13, T.DIM_2,
                   maxw=r.w - 28)
            T.text(surf, "Reputazione", (r.x + 14, r.y + 88), 12, T.DIM_2)
            T.bar(surf, (r.x + 100, r.y + 90, r.w - 160, 8), t.reputation, 100, col)
            T.text(surf, f"{t.reputation:.0f}", (r.right - 14, r.y + 86), 14, T.TEXT,
                   bold=True, align="right")
            diff = _difficulty(t)
            T.text(surf, diff[0], (r.x + 14, r.y + 106), 12, diff[1], bold=True)
            T.text(surf, f"budget {t.budget_base:.0f} M$", (r.right - 14, r.y + 106), 12,
                   T.DIM, align="right")
        t = self.teams[self.sel]
        T.text(surf, t.name, (w // 2, h - 164), 22, T.hex_rgb(t.colour), bold=True, align="center")
        colour = T.DIM
        if t.works:
            note = ("Sei gia' motorista: costruisci in casa telaio e power unit, "
                    "con i costi e il controllo che ne derivano.")
        elif t.is_partner:
            note = (f"Team ufficiale {eng_name(self.gs_preview, t)}: non costruisci la power "
                    f"unit ma te la disegnano attorno alla vettura, a condizioni da partner. "
                    f"{t.pu_reason}.")
        elif not t.pu_capable:
            note = f"Solo telaio: {t.pu_reason}."
            colour = T.WARN
        elif self.constructor:
            note = ("Fonderai il reparto motori: la prima unita' nostra scendera' in pista "
                    "fra due stagioni, nel frattempo resti cliente.")
        else:
            note = "Comprerai la power unit da un motorista: meno costi fissi, prestazione non tua."
        T.text(surf, note, (w // 2, h - 135), 14, colour, align="center", maxw=w - 160)
        _spiega_scelte(surf, self.diff_btn.rect, self.ruolo_btn.rect)
        super().draw(surf)


class FoundTeamScene(Scene):
    """Mettere in piedi una squadra e iscriverla al campionato.

    Non e' una schermata di personalizzazione: e' una domanda sola, quanto si
    mette sul tavolo, e da quella dipende tutto il resto. La quota di ingresso
    la si paga comunque, e quello che avanza e' la squadra che si potra'
    costruire.
    """

    # I colori che si possono dare alla macchina. Nessuno di questi e' di
    # qualcun altro: si sceglie il proprio.
    LIVREE = [("#7C5CFF", "#F5C542"), ("#00B894", "#0F1E1A"),
              ("#E8563F", "#F2E4C9"), ("#2D6BE8", "#EAF1FF"),
              ("#D6D3CB", "#1B1D22"), ("#C6117F", "#111318")]

    def __init__(self, app, preview):
        super().__init__(app)
        from ...core import newteam
        self.NT = newteam
        self.gs_preview = preview
        self.profili = list(newteam.PROFILI.items())
        self.sel = 1                       # il progetto privato, la via di mezzo
        self.livrea = 0
        self.motore = 0
        self.fornitori = newteam.suppliers(preview)
        self.build()

    def build(self) -> None:
        w, h = self.app.screen.get_size()
        self.widgets = []
        self.cards = []
        # su una finestra bassa si stringe tutto: a misura piena i pulsanti in
        # fondo coprivano le spiegazioni
        self.basso = h < 780
        cw, ch, gap = 320, (218 if self.basso else 234), 20
        self.alto_carte = 154 if self.basso else 190
        x0 = (w - (3 * cw + 2 * gap)) // 2
        for i, (_k, _p) in enumerate(self.profili):
            self.cards.append((pygame.Rect(x0 + i * (cw + gap), self.alto_carte, cw, ch), i))
        prima = getattr(self, "nome", None), getattr(self, "sede", None)
        self.nome = TextInput((w // 2 - 330, self.alto_carte - 50, 300, 38),
                              prima[0].value if prima[0] else "Apex Racing",
                              placeholder="nome della scuderia")
        self.sede = TextInput((w // 2 + 30, self.alto_carte - 50, 300, 38),
                              prima[1].value if prima[1] else "Modena, Italia",
                              placeholder="dove ha sede")
        self.widgets += [self.nome, self.sede]
        yb = self.alto_carte + ch + (14 if self.basso else 26)
        giu = h - (58 if self.basso else 106)
        self.widgets.append(Button((w // 2 - 330, yb, 170, 34), "Cambia livrea",
                                   self.next_livrea, "ghost"))
        self.widgets.append(Button((w // 2 - 40, yb, 370, 34),
                                   f"Power unit: {self._fornitore()[1]}",
                                   self.next_motore, "ghost"))
        self.widgets.append(Button((w // 2 + 110, giu, 240, 46),
                                   "Iscrivi la scuderia", self.start, "primary"))
        self.widgets.append(Button((40, giu, 150, 46), "Indietro", self.app.pop, "ghost"))
        self.widgets.append(_bottone_difficolta((w // 2 - 330, giu + 5, 260, 36), self))

    def on_resize(self) -> None:
        self.build()

    def _fornitore(self) -> tuple:
        return self.fornitori[self.motore % len(self.fornitori)]

    def next_livrea(self) -> None:
        self.livrea = (self.livrea + 1) % len(self.LIVREE)

    def next_motore(self) -> None:
        self.motore = (self.motore + 1) % len(self.fornitori)
        self.build()

    def _short(self, nome: str) -> str:
        parole = [x for x in nome.split() if x]
        return (parole[0][:12] if parole else "Nuova")

    def start(self) -> None:
        chiave, prof = self.profili[self.sel]
        col, acc = self.LIVREE[self.livrea]
        nome = self.nome.value.strip() or "Nuova Scuderia"
        founding = {
            "name": nome, "short": self._short(nome),
            "base": self.sede.value.strip() or "Europa",
            "colour": col, "accent": acc, "profilo": chiave,
            "engine": self._fornitore()[0],
        }
        tid = "".join(c for c in nome.lower() if c.isalnum())[:14] or "nuova"
        if tid in self.gs_preview.teams:
            tid += "fc"
        _comincia(self.app, GameState.new_game(tid, False, founding=founding))

    def handle(self, ev) -> None:
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for r, i in self.cards:
                if r.collidepoint(ev.pos):
                    self.sel = i
                    return
        super().handle(ev)

    def draw(self, surf) -> None:
        w, h = surf.get_size()
        quota = self.NT.entry_fee(self.gs_preview)
        col, acc = self.LIVREE[self.livrea]
        T.text(surf, "FONDA UNA SCUDERIA", (w // 2, 14 if self.basso else 40), 34, T.TEXT, bold=True, align="center")
        T.text(surf, f"Entrare in Formula 1 costa {quota:.0f} M$, divisi fra le squadre gia' "
                     f"iscritte. Quello che avanza e' la squadra che potrai costruire.",
               (w // 2, self.alto_carte - (98 if self.basso else 112)), 15, T.DIM,
               align="center", maxw=w - 80)
        for x, lab in ((w // 2 - 330, "NOME"), (w // 2 + 30, "SEDE")):
            T.text(surf, lab, (x, self.alto_carte - 68), 11, T.DIM_2, bold=True)

        mouse = pygame.mouse.get_pos()
        for r, i in self.cards:
            _k, p = self.profili[i]
            sel = (i == self.sel)
            hov = r.collidepoint(mouse)
            bordo = T.hex_rgb(col) if sel else T.LINE
            T.panel(surf, r, T.PANEL_2 if (sel or hov) else T.PANEL, radius=10,
                    border=bordo, width=2 if sel else 1)
            pygame.draw.rect(surf, T.hex_rgb(col) if sel else T.LINE,
                             (r.x, r.y, r.w, 5), border_top_left_radius=10,
                             border_top_right_radius=10)
            T.text(surf, p["label"], (r.x + 16, r.y + 18), 19, T.TEXT, bold=True)
            resta = p["capitale"] - quota
            T.text(surf, f"{p['capitale']:.0f} M$ sul tavolo", (r.x + 16, r.y + 46), 13,
                   T.DIM)
            T.text(surf, f"restano {resta:.0f} M$", (r.right - 16, r.y + 46), 14,
                   T.OK if resta > 250 else (T.WARN if resta > 120 else T.BAD),
                   bold=True, align="right")
            for j, riga in enumerate(_wrap(p["desc"], 40)[:6]):
                T.text(surf, riga, (r.x + 16, r.y + 72 + j * 18), 13, T.DIM_2)
            T.text(surf, "Reputazione di partenza", (r.x + 16, r.bottom - 46), 12, T.DIM_2)
            T.bar(surf, (r.x + 16, r.bottom - 26, r.w - 90, 8), p["reputation"], 100,
                  T.hex_rgb(col))
            T.text(surf, f"{p['reputation']:.0f}", (r.right - 16, r.bottom - 30), 14,
                   T.TEXT, bold=True, align="right")

        # la livrea, che e' la sola cosa che si vede prima di cominciare
        yb = self.cards[0][0].bottom + (14 if self.basso else 26)
        pygame.draw.rect(surf, T.hex_rgb(col), (w // 2 - 148, yb + 3, 44, 28),
                         border_radius=5)
        pygame.draw.rect(surf, T.hex_rgb(acc), (w // 2 - 98, yb + 3, 44, 28),
                         border_radius=5)

        _k, p = self.profili[self.sel]
        _eid, ename, clienti = self._fornitore()
        y = yb + (42 if self.basso else 54)
        T.text(surf, "COSA VUOL DIRE COMINCIARE DA ZERO", (w // 2, y), 12, T.DIM_2,
               bold=True, align="center")
        motori = (f"Power unit da {ename}, che ha gia' {clienti} clienti. "
                  + ("Il reparto motori proprio si potra' fondare piu' avanti."
                     if p["pu_capable"] else
                     "Il reparto motori proprio non e' alla portata."))
        righe = [
            ("Niente montepremi", T.BAD,
             "Il primo anno dal promoter non arriva niente: il piatto si divide "
             "fra chi si e' classificato nei campionati scorsi."),
            ("Niente sponsor, niente strutture", T.WARN,
             "Nessun accordo firmato. Galleria del vento in affitto, nessun "
             "simulatore, una fabbrica da tirare su."),
            ("Cliente e basta", T.DIM, motori),
            ("Ultimi, e per una volta conviene", T.OK,
             "Si parte in fondo, quindi con tutte le ore di galleria che il "
             "regolamento concede a chi sta li'. E' l'unico vantaggio."),
        ]
        colw = (w - 300) // 2
        for i, (titolo, c, corpo) in enumerate(righe):
            cx = 150 + (i % 2) * (colw + 20)
            cy = y + (22 if self.basso else 30) + (i // 2) * 62
            T.text(surf, titolo, (cx, cy), 14, c, bold=True)
            for j, pezzo in enumerate(_wrap(corpo, max(30, colw // 7))[:2]):
                T.text(surf, pezzo, (cx, cy + 20 + j * 17), 13, T.DIM_2)
        super().draw(surf)


# Il livello scelto vale per tutte e due le schermate da cui si comincia
_SCELTA = [DIFF.PREDEFINITO]


def _bottone_difficolta(rect, scena) -> Button:
    b = Button(rect, f"Difficolta': {DIFF.nome(_SCELTA[0])}", style="normal")

    def cambia():
        _SCELTA[0] = DIFF.prossimo(_SCELTA[0])
        b.label = f"Difficolta': {DIFF.nome(_SCELTA[0])}"
    b.on_click = cambia
    return b


def _spiega_scelte(surf, diff, ruolo) -> None:
    larga = ruolo.x - diff.right - 28
    T.paragraph(surf, DIFF.spiega(_SCELTA[0]) + ".", (diff.right + 14, diff.y + 2), 12, T.DIM,
                larga)
    T.paragraph(surf, ruoli.RUOLI[_RUOLO[0]][1] + ".", (ruolo.right + 14, ruolo.y + 2), 12,
                T.DIM, max(80, surf.get_width() - ruolo.right - 28))


# e chi si e' dentro la squadra: il proprietario, il team principal o tutti e due
_RUOLO = [ruoli.PREDEFINITO]


def _bottone_ruolo(rect) -> Button:
    b = Button(rect, f"Ruolo: {ruoli.nome(_RUOLO[0]).lower()}", style="normal")

    def cambia():
        _RUOLO[0] = ruoli.prossimo(_RUOLO[0])
        b.label = f"Ruolo: {ruoli.nome(_RUOLO[0]).lower()}"
    b.on_click = cambia
    return b


def _comincia(app, gs) -> None:
    """La carriera nuova: il livello scelto e la guida. A chi non ha ancora
    nessun salvataggio la guida si apre da sola."""
    gs.difficolta = _SCELTA[0]
    # chi fonda una scuderia la possiede: li' il ruolo da dipendente non c'e'
    if not ruoli.imposta(gs, _RUOLO[0])[0]:
        ruoli.imposta(gs, ruoli.PREDEFINITO)
    GUIDA.comincia(gs)
    app.gs = gs
    from .shell import GameShell
    shell = GameShell(app)
    app.replace(shell)
    if not storage.list_saves():
        shell.apri_guida()


def _wrap(testo: str, n: int) -> list:
    fuori, riga = [], ""
    for parola in testo.split():
        if len(riga) + len(parola) + 1 > n:
            fuori.append(riga)
            riga = parola
        else:
            riga = f"{riga} {parola}".strip()
    if riga:
        fuori.append(riga)
    return fuori


def eng_name(gs, t) -> str:
    return gs.engine_makers.get(t.engine, {}).get("name", "?")


def _difficulty(t) -> tuple:
    # e' la squadra a essere piu' o meno facile: il livello di difficolta'
    # della carriera e' un'altra cosa, e si sceglie sotto
    if t.reputation >= 90:
        return "Squadra da titolo", T.OK
    if t.reputation >= 74:
        return "Squadra da podio", (150, 200, 90)
    if t.reputation >= 62:
        return "Squadra da punti", T.WARN
    return "Squadra di coda", T.BAD
