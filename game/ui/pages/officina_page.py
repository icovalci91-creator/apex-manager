"""Officina: la macchina aperta nei suoi pezzi, il banco dove si disegnano, e il
simulatore che dice cosa succede prima di farli.

Tre viste sulla stessa cosa. Nella prima si gira attorno alla monoposto, si
sceglie un pezzo e si seguono i cantieri aperti, tappa per tappa. Al banco si
decide come nasce il pezzo nuovo: il concetto, le scelte, la taglia. E il
simulatore mette insieme piu' cambi e rifa' il giro su tutto il calendario.

I numeri vengono tutti da `core/officina.py` e `core/development.py`: qui non
si calcola niente. Il 3D sta in `officina3d.py`, e se manca restano i pannelli.
"""
from __future__ import annotations

import pygame

from ... import config as C
from ...core import development, economy, engineering
from ...core import officina as OFF
from ...model import concetti as DIS
from .. import hd, livree, officina3d
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Slider, Tabs, Toggle

VISTE = ("Macchina", "Banco", "Simulatore")
TAGLIE = ("piccolo", "medio", "grande")
AUTO_3D = 46.0              # da dove si guarda all'inizio: di tre quarti davanti


def _segno(v: float, unita: str = "", cifre: int = 1) -> str:
    return f"{v:+.{cifre}f}{unita}"


class OfficinaPage(Page):

    def __init__(self, shell):
        super().__init__(shell)
        self.vista = 0
        self.part = "floor"
        self.taglia = "medio"
        self.focus = ""
        self.bozze: dict = {}           # quello che si sta disegnando, pezzo per pezzo
        self.esplosa = True
        self.confronto = True
        self.angolo = AUTO_3D
        self.gira_da = None             # (x del mouse, angolo) mentre si trascina
        self.giostra = officina3d.giostra()
        self.riq3d = pygame.Rect(0, 0, 0, 0)
        self._tela = (None, None)
        self._stirata = (None, None)
        self.sim: dict = {}             # {pezzo: punti} messi nel simulatore
        self.sim_bozze = True
        self.esito = None               # ultimo giro del simulatore
        self._conti: dict = {}          # quello che si legge al banco
        self.in_lavorazione = False

    # ------------------------------------------------------------- comodita'
    def _bozza(self, part=None) -> dict:
        """Il disegno sul banco: si parte da quello che c'e' in macchina."""
        part = part or self.part
        if part not in self.bozze:
            self.bozze[part] = dict(self.team.car.parts[part].disegno
                                    or {"concetto": "equilibrato"})
            self.bozze[part].setdefault("concetto", "equilibrato")
        return self.bozze[part]

    def _disegni(self) -> dict:
        return {k: p.disegno for k, p in self.team.car.parts.items()}

    def _livrea(self):
        chiave = (id(self.gs), self.team.id, self.gs.season,
                  tuple(getattr(d, "sponsor", "") for d in self.team.deals))
        if self._tela[0] != chiave:
            self._tela = (chiave, livree.disegna(self.gs, self.team))
        return self._tela[1]

    def _posto(self, part: str) -> int:
        mio = self.team.car.parts[part].perf
        return 1 + sum(1 for t in self.gs.teams.values()
                       if t is not self.team and t.car.parts[part].perf > mio)

    # ------------------------------------------------------------ costruzione
    def build(self) -> None:
        r = self.rect
        self.widgets = []
        if self.part not in self.team.car.parts:
            self.part = "floor"
        larga = min(150, (r.w - 16) // 3)
        tabs = Tabs((r.x, r.y, larga * 3 + 16, 36), list(VISTE), None, larga)
        tabs.index = self.vista
        for i, b in enumerate(tabs.buttons):
            b.active = i == self.vista
        tabs.on_change = self._cambia_vista
        self.widgets.append(tabs)
        self.riq3d = pygame.Rect(0, 0, 0, 0)
        (self._build_macchina, self._build_banco, self._build_sim)[self.vista](r, r.y + 48)

    def _cambia_vista(self, i: int) -> None:
        self.vista = i
        self.scroll = 0.0
        self.layout(self.view)

    def _bottone(self, rect, testo, fa, stile="normal", acceso=None, attivo=True):
        b = Button(rect, testo, fa, stile)
        if acceso is not None:
            b.active = acceso
        b.enabled = attivo
        self.widgets.append(b)
        return b

    def _build_macchina(self, r, y) -> None:
        n = len(self.team.dev_projects)
        self.alt_cantieri = 80 if not n else (44 + 152 * n if r.w < 1100 else 196)
        alto = max(360, min(560, self.view.h - 60))
        sx = pygame.Rect(r.x, y, int(r.w * 0.64), alto)
        dx = pygame.Rect(sx.right + 12, y, r.right - sx.right - 12, alto)
        self.riq3d = sx
        self.riq_dx = dx
        bw = 96
        for i, (lab, v) in enumerate((("Montata", False), ("Aperta", True))):
            self._bottone((sx.x + 12 + i * (bw + 6), sx.bottom - 42, bw, 30), lab,
                          lambda v=v: self._apri(v), "tab", self.esplosa == v)
        # i pezzi stanno in due file sotto alla scheda di quello scelto: chi non
        # ha il 3D sceglie da qui, e chi ce l'ha ci arriva lo stesso
        self._griglia_pezzi(dx, dx.bottom - 5 * 30 - 12)
        cy = dx.bottom - 5 * 30 - 60
        meta = (dx.w - 40) / 2
        self._bottone((dx.x + 16, cy, meta, 34), "Portalo al banco",
                      lambda: self._cambia_vista(1), "primary")
        prima = self.team.dati_priorita == self.part
        self._bottone((dx.x + 24 + meta, cy, meta, 34),
                      "Dati: per primo" if prima else "Prima i suoi dati",
                      self._priorita, "tab", prima)
        # i cantieri, con quello che si puo' fare a ognuno
        self.riq_cantieri = pygame.Rect(r.x, sx.bottom + 12, r.w, self.alt_cantieri)
        self._schede_cantiere = []
        auto = Toggle((r.right - 290, self.riq_cantieri.y + 6, 274, 28), "Ci pensa il reparto",
                      self.team.officina_auto or self.team.auto_dev, self._auto)
        auto.enabled = not self.team.auto_dev
        self.widgets.append(auto)
        larghi = r.w >= 1100
        for i, pr in enumerate(self.team.dev_projects):
            w = (r.w - 32 - 24) / 3 if larghi else r.w - 32
            q = pygame.Rect(int(r.x + 16 + (i * (w + 12) if larghi else 0)),
                            self.riq_cantieri.y + 40 + (0 if larghi else i * 152), int(w), 144)
            self._schede_cantiere.append((pr, q))
            bw = (q.w - 28 - 12) / 3
            for j, quale in enumerate(OFF.INTERVENTI):
                corte = {"prova": "Altra prova", "anticipa": "Anticipa",
                         "rifinisci": "Rifinisci"}
                ok, _w = OFF.puo_intervenire(self.gs, self.team, pr, quale)
                self._bottone((q.x + 14 + j * (bw + 6), q.bottom - 36, bw, 28), corte[quale],
                              lambda p=pr, k=quale: self._intervieni(p, k), "ghost",
                              attivo=ok and not self.team.auto_dev)
        self.content_h = self.riq_cantieri.bottom - r.y + 8

    def _griglia_pezzi(self, q, y) -> None:
        w = (q.w - 32 - 6) / 2
        for i, (k, meta) in enumerate(C.CAR_PARTS.items()):
            self._bottone((q.x + 16 + (i % 2) * (w + 6), y + (i // 2) * 30, w, 26),
                          meta["label"], lambda k=k: self._scegli(k), "tab", k == self.part)

    def _build_banco(self, r, y) -> None:
        # in cima i dieci pezzi, cinque per fila
        w = (r.w - 24) / 5
        for i, (k, meta) in enumerate(C.CAR_PARTS.items()):
            self._bottone((r.x + (i % 5) * (w + 6), y + (i // 5) * 32, w, 28), meta["label"],
                          lambda k=k: self._scegli(k), "tab", k == self.part)
        y += 74
        scelte = DIS.SCELTE[self.part]
        largo = int(r.w * 0.50)
        alto3d = min(332, int(largo * 0.70))
        alto = max((430 if r.w > 1100 else 480) + 50 * len(scelte), alto3d + 200)
        sx = pygame.Rect(r.x, y, largo, alto)
        dx = pygame.Rect(sx.right + 12, y, r.right - sx.right - 12, alto)
        self.riq3d = pygame.Rect(sx.x, sx.y, sx.w, alto3d)
        self.riq_sx = pygame.Rect(sx.x, self.riq3d.bottom + 10, sx.w,
                                  sx.bottom - self.riq3d.bottom - 10)
        self.riq_dx = dx
        self._bottone((self.riq3d.right - 172, self.riq3d.bottom - 40, 160, 28),
                      "Confronta col vecchio", self._confronta, "tab", self.confronto)
        bozza = self._bozza()
        fermo = self.team.auto_dev
        cw = (dx.w - 32 - 12) / 3
        for i, (k, meta) in enumerate(DIS.CONCETTI.items()):
            self._bottone((dx.x + 16 + i * (cw + 6), dx.y + 34, cw, 32), meta["label"],
                          lambda k=k: self._concetto(k), "tab", bozza["concetto"] == k)
        yy = dx.y + 100
        self.righe_scelte = []
        for k, meta in scelte.items():
            s = Slider((dx.x + 16, yy, dx.w - 32, 26), meta["label"],
                       float(bozza.get(k, 0.0)) * 100.0, -100, 100,
                       on_change=lambda v, k=k: self._muovi(k, v), fmt="{:+.0f}", step=10)
            self.widgets.append(s)
            self.righe_scelte.append((yy + 26, meta, s))
            yy += 50
        yy += 18
        domini = [("", "Ovunque")] + [
            (d, engineering.NOMI_DOMINIO[d].replace("Curve ", "").split()[0].capitalize())
            for d in _domini(self.part)]
        dw = (dx.w - 32 - 6 * (len(domini) - 1)) / len(domini)
        self.y_dove = yy - 18
        for i, (d, lab) in enumerate(domini):
            self._bottone((dx.x + 16 + i * (dw + 6), yy, dw, 28), lab,
                          lambda d=d: self._dove(d), "tab", self.focus == d)
        yy += 54
        self.y_taglia = yy - 18
        for i, t in enumerate(TAGLIE):
            self._bottone((dx.x + 16 + i * (cw + 6), yy, cw, 28), t.capitalize(),
                          lambda t=t: self._misura(t), "tab", self.taglia == t)
        self.y_conto = yy + 38
        meta = (dx.w - 40) / 2
        self._bottone((dx.x + 16, dx.bottom - 50, meta, 38), "Lascia fare al reparto",
                      self._consiglia, "normal", attivo=not fermo)
        self._bottone((dx.x + 24 + meta, dx.bottom - 50, meta, 38), "Avvia il progetto",
                      self._avvia, "primary", attivo=not fermo)
        self.content_h = sx.bottom - r.y + 8

    def _build_sim(self, r, y) -> None:
        sx = pygame.Rect(r.x, y, int(r.w * 0.46), 512)
        dx = pygame.Rect(sx.right + 12, y, r.right - sx.right - 12, 512)
        self.riq_sx, self.riq_dx = sx, dx
        yy = sx.y + 58
        for k, meta in C.CAR_PARTS.items():
            self.widgets.append(Slider((sx.x + 16, yy, sx.w - 32, 28), meta["label"],
                                       self.sim.get(k, 0.0), -5, 10,
                                       on_change=lambda v, k=k: self._punti(k, v),
                                       fmt="{:+.1f}", step=0.5))
            yy += 34
        self.widgets.append(Toggle((sx.x + 16, yy + 6, sx.w - 32, 30),
                                   "Usa i disegni che sono sul banco", self.sim_bozze,
                                   self._con_bozze))
        meta = (sx.w - 40) / 2
        self._bottone((sx.x + 16, sx.bottom - 50, meta, 36), "Azzera", self._azzera, "ghost")
        self._bottone((sx.x + 24 + meta, sx.bottom - 50, meta, 36), "Simula",
                      self._simula, "primary")
        self.content_h = sx.bottom - r.y + 8

    # ------------------------------------------------------------------ azioni
    def _apri(self, v: bool) -> None:
        self.esplosa = v
        self.build()

    def _scegli(self, k: str) -> None:
        self.part = k
        if self.focus not in _domini(k):
            self.focus = ""
        self.build()

    def _priorita(self) -> None:
        t = self.team
        t.dati_priorita = "" if t.dati_priorita == self.part else self.part
        self.build()

    def _auto(self, v) -> None:
        self.team.officina_auto = bool(v)

    def _intervieni(self, pr, quale) -> None:
        ok, msg = OFF.intervieni(self.gs, self.team, pr, quale)
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _confronta(self) -> None:
        self.confronto = not self.confronto
        self.build()

    def _concetto(self, k) -> None:
        self._bozza()["concetto"] = k
        self.build()

    def _muovi(self, k, v) -> None:
        self._bozza()[k] = round(v / 100.0, 2)

    def _dove(self, d) -> None:
        self.focus = d
        self.build()

    def _misura(self, t) -> None:
        self.taglia = t
        self.build()

    def _consiglia(self) -> None:
        self.bozze[self.part] = OFF.consiglia(self.gs, self.team, self.part, self.taglia)
        guad = OFF.attese(self.gs, self.team, self.part, self.taglia, self._bozza())
        self.focus = development.best_focus(self.gs, self.team, self.part,
                                            guad["guadagno"])[0]
        self.app.toast(f"{OFF.capo_di(self.team, self.part)}: noi lo faremmo cosi'.")
        self.build()

    def _avvia(self) -> None:
        ok, msg = development.start_project(self.gs, self.team, self.part, self.taglia,
                                            self.focus, self._bozza())
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
            self.vista = 0
            self.scroll = 0.0
            self.layout(self.view)

    def _punti(self, k, v) -> None:
        self.sim[k] = float(v)

    def _con_bozze(self, v) -> None:
        self.sim_bozze = bool(v)

    def _azzera(self) -> None:
        self.sim, self.esito = {}, None
        self.build()

    def _simula(self) -> None:
        cambi = {}
        for k, p in self.team.car.parts.items():
            delta = self.sim.get(k, 0.0)
            dis = (DIS.pulito(k, self.bozze[k]) if self.sim_bozze and k in self.bozze
                   else None)
            if dis is not None and dis == (p.disegno or {"concetto": "equilibrato"}):
                dis = None
            if delta or dis is not None:
                cambi[k] = {"delta": delta, "disegno": dis}
        if not cambi:
            self.esito = None
            self.app.toast("Non c'e' niente di cambiato: muovi un pezzo, o disegnane uno.")
            return
        self.esito = dict(OFF.simula(self.gs, self.team, cambi), cambi=cambi)

    def refresh(self) -> None:
        # si torna qui dopo una gara, o in un'altra partita: quello che stava sul
        # banco puo' restare, quello che si e' calcolato no
        self._conti = {}
        self.esito = None
        self.build()

    def lascia(self) -> None:
        """Si cambia pagina: le foto pesano decine di MB, e si rifanno in fretta."""
        self.giostra.libera()
        self._stirata = (None, None)
        self.gira_da = None
        self.in_lavorazione = False

    # --------------------------------------------------------------------- 3D
    def handle(self, ev) -> None:
        q = self.riq3d
        if q.w and hasattr(ev, "pos"):
            if ev.type == pygame.MOUSEMOTION and self.gira_da is not None:
                x, a = self.gira_da
                self.angolo = (a + (ev.pos[0] - x) * 0.45) % 360.0
                return
            if ev.type == pygame.MOUSEBUTTONUP and self.gira_da is not None:
                fermo = abs(ev.pos[0] - self.gira_da[0]) < 4
                self.gira_da = None
                if fermo and self.vista == 0:
                    self._tocca(ev.pos)
                return
            if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and q.collidepoint(ev.pos)
                    and self.view.collidepoint(ev.pos)
                    and not any(isinstance(w, Button) and w.rect.collidepoint(ev.pos)
                                for w in self.widgets)):
                self.gira_da = (ev.pos[0], self.angolo)
                return
        super().handle(ev)

    def _tocca(self, pos) -> None:
        """Un clic sulla macchina sceglie il pezzo piu' vicino."""
        vicini = [((x - pos[0]) ** 2 + (y - pos[1]) ** 2, k)
                  for k, (x, y) in getattr(self, "_ancore", {}).items()]
        if vicini and min(vicini)[0] < 90 ** 2:
            self._scegli(min(vicini)[1])

    def _disegna_3d(self, surf, chiave, scena, sguardo) -> bool:
        """Mette la foto giusta nel riquadro, e ne scatta qualcuna che manca."""
        q = self.riq3d
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        if not officina3d.disponibile() or self.giostra.guasta:
            T.paragraph(surf, "Su questo computer l'officina in 3D non parte: i pezzi si "
                              "scelgono dai pulsanti, e il resto funziona uguale.",
                        (q.x + 20, q.centery - 16), 13, T.DIM, q.w - 40)
            self.in_lavorazione = False
            return False
        scala = float(getattr(surf, "S", 1.0))
        dentro = q.inflate(-4, -4)
        misura = (int(dentro.w * scala), int(dentro.h * scala))
        tela = self._livrea()
        self.giostra.prepara((self._tela[0], chiave), scena, tela, misura, sguardo, T.PANEL,
                             T.squadra())
        self.giostra.lavora(self.angolo)
        self.in_lavorazione = self.giostra.manca() > 0 or self.gira_da is not None
        foto, angolo = self.giostra.foto(self.angolo)
        if foto is None:
            return False
        # la foto si stira una volta per angolo, non a ogni ridisegno
        segno = (self.giostra.chiave, angolo, misura)
        if self._stirata[0] != segno:
            im = foto if foto.get_size() == misura else pygame.transform.smoothscale(
                foto, misura)
            self._stirata = (segno, hd.avvolgi(im, scala) if scala != 1.0 else im)
        surf.blit(self._stirata[1], dentro.topleft)
        self._angolo_foto = angolo
        return True

    # ---------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        (self._draw_macchina, self._draw_banco, self._draw_sim)[self.vista](surf)
        if self.vista == 2:
            self.in_lavorazione = False
        super().draw(surf)
        t = f"Dati da leggere: {self.team.dati_grezzi:.1f} weekend"
        T.text(surf, t, (self.rect.right, self.rect.y + 10), 12, T.DIM, align="right")

    def _draw_macchina(self, surf) -> None:
        q, team = self.riq3d, self.team
        disegni = self._disegni()
        chiave = ("auto", team.id, self.part, self.esplosa, repr(sorted(disegni.items())))
        sguardo = dict(officina3d.SGUARDO_AUTO if self.esplosa
                       else officina3d.SGUARDO_MONTATA)
        # i nomi non si rimpiccioliscono: in un riquadro stretto si fa un passo
        # indietro, se no finiscono sopra alle ruote
        sguardo["lontano"] *= max(1.0, min(1.25, (820.0 / max(1, q.w)) ** 0.5))
        fatto = self._disegna_3d(surf, chiave, lambda: officina3d.scena_auto(
            team.id, disegni, self.part, self.esplosa, T.ACCENT), sguardo)
        T.text(surf, "Trascina per girarle attorno, clicca un pezzo per sceglierlo",
               (q.x + 16, q.y + 10), 12, T.DIM_2, maxw=q.w - 32)
        self._ancore = {}
        if fatto:
            self._etichette(surf, q)
        self._scheda_pezzo(surf, self.riq_dx)
        self._cantieri(surf, self.riq_cantieri)

    def _etichette(self, surf, q) -> None:
        """Il nome dei pezzi attaccato al modello, a sinistra e a destra."""
        punti = officina3d.ancore(self.team.id, self.esplosa)
        posti = self.giostra.proietta(self._angolo_foto, list(punti.values()))
        self._ancore = {k: (q.x + 2 + x * (q.w - 4), q.y + 2 + y * (q.h - 4))
                        for k, (x, y) in zip(punti, posti)}
        lati = {-1: [], 1: []}
        ordine = sorted(self._ancore.items(), key=lambda kv: kv[1][0])
        for i, (k, p) in enumerate(ordine):
            lati[-1 if i < len(ordine) / 2 else 1].append((p[1], k, p))
        for lato, voci in lati.items():
            voci.sort()
            passo = min(56, (q.h - 100) / max(1, len(voci)))
            for i, (_y, k, p) in enumerate(voci):
                acceso = k == self.part
                col = T.ACCENT if acceso else T.DIM
                nome = C.CAR_PARTS[k]["label"]
                val = f"{self.team.car.parts[k].perf:.0f}, {self._posto(k)}a in griglia"
                w = max(T.width(nome, 13, True), T.width(val, 11)) + 4
                x = q.x + 14 if lato < 0 else q.right - 14 - w
                y = q.y + 34 + i * passo
                filo = (x + w + 4 if lato < 0 else x - 4, y + 9)
                pygame.draw.aaline(surf, T.mix(T.PANEL, col, 0.75), filo, p)
                pygame.draw.circle(surf, col, p, 4 if acceso else 3)
                T.text(surf, nome, (x, y), 13, T.WHITE if acceso else T.TEXT, bold=True)
                T.text(surf, val, (x, y + 16), 11, T.DIM)

    def _scheda_pezzo(self, surf, q) -> None:
        team, part = self.team, self.part
        p = team.car.parts[part]
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        x, w = q.x + 16, q.w - 32
        T.text(surf, C.CAR_PARTS[part]["label"], (x, q.y + 12), 20, T.WHITE, bold=True)
        T.text(surf, f"{p.perf:.1f}", (q.right - 16, q.y + 12), 20, T.stat_colour(p.perf),
               bold=True, align="right")
        y = q.y + 44
        con = DIS.CONCETTI.get((p.disegno or {}).get("concetto", ""))
        dati = OFF.dati(team, part)
        for a, b, c in (
                ("In griglia", f"{self._posto(part)}o su {len(self.gs.teams)}", T.TEXT),
                ("Stato", f"{p.condition:.0f}%", T.OK if p.condition > 80 else T.WARN),
                ("Concetto", con["label"] if con else "di partenza", T.TEXT),
                ("Quanto lo conosciamo", f"{dati * 100:.0f}%",
                 T.OK if dati > 0.5 else (T.WARN if dati > 0.2 else T.BAD))):
            T.text(surf, a, (x, y), 13, T.DIM)
            T.text(surf, b, (q.right - 16, y), 13, c, bold=True, align="right")
            y += 21
        fondo = q.bottom - 5 * 30 - 70
        for riga in self._parole(part):
            alto = len(T.wrap(riga, 12, w)) * T.line_h(12)
            if y + alto > fondo:
                break
            y += T.paragraph(surf, riga, (x, y), 12, T.DIM_2, w) + 3

    def _parole(self, part) -> list:
        """Come e' fatto il pezzo, e cosa ne pensa chi lo firma."""
        dis = self.team.car.parts[part].disegno or {}
        fuori = []
        scelte = [f"{m['label'].lower()} {m['piu'] if dis[k] > 0 else m['meno']}"
                  for k, m in DIS.SCELTE[part].items() if abs(dis.get(k, 0.0)) >= 0.25]
        if scelte:
            fuori.append("Disegnato cosi': " + ", ".join(scelte) + ".")
        capo = OFF.capo_di(self.team, part)
        for _q, frase, a, b in DIS.disaccordi(self._disegni()):
            if part in (a, b) and _q > 0.05:
                fuori.append(f"{capo}: \"Cosi' {frase}.\"")
        if OFF.dati(self.team, part) < 0.25:
            fuori.append(f"{capo}: \"Di questo pezzo sappiamo poco: prima di osare "
                         f"leggerei i dati.\"")
        elif not fuori:
            fuori.append(f"{capo}: \"I dati ci sono. Se vogliamo osare, e' il momento.\"")
        return fuori

    def _cantieri(self, surf, q) -> None:
        team = self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        liberi = development.free_people(team, self.part)
        T.text(surf, "PACCHETTI IN CANTIERE", (q.x + 16, q.y + 12), 12, T.DIM_2, bold=True)
        T.text(surf, f"{len(team.dev_projects)} su 3, {liberi} persone libere",
               (q.x + 190, q.y + 12), 12, T.DIM, maxw=max(60, q.w - 500))
        if not team.dev_projects:
            T.text(surf, "Nessun pacchetto aperto. Si comincia dal banco.",
                   (q.x + 16, q.y + 48), 13, T.DIM)
        for pr, r in self._schede_cantiere:
            T.panel(surf, r, T.PANEL_2, radius=8)
            gare = "gara" if pr.races_left == 1 else "gare"
            T.text(surf, f"{C.CAR_PARTS[pr.part]['label']}, {pr.size}", (r.x + 14, r.y + 8), 15,
                   T.WHITE, bold=True, maxw=r.w - 150)
            T.text(surf, f"fra {pr.races_left} {gare}", (r.right - 14, r.y + 10), 12, T.ACCENT,
                   bold=True, align="right")
            chiave = (id(pr), pr.races_left, len(pr.interventi or []), self.gs.round)
            if chiave not in self._conti:
                self._conti[chiave] = OFF.previsione(self.gs, team, pr)
            centro, largo = self._conti[chiave]
            T.text(surf, f"Previsti {-centro:+.3f} s al giro, piu' o meno {largo:.3f}. "
                         f"Fiducia {pr.confidence * 100:.0f}%.",
                   (r.x + 14, r.y + 31), 12, T.DIM, maxw=r.w - 28)
            ora = OFF.tappa(pr)
            pw = (r.w - 28) / len(OFF.TAPPE)
            for j, nome in enumerate(OFF.TAPPE):
                col = T.OK if j < ora else (T.ACCENT if j == ora else T.PANEL_3)
                pygame.draw.rect(surf, col, (r.x + 14 + j * pw, r.y + 58, pw - 5, 6),
                                 border_radius=3)
                T.text(surf, nome, (r.x + 14 + j * pw, r.y + 68), 11,
                       T.WHITE if j == ora else T.DIM_2, bold=j == ora, maxw=pw - 4)
            costo = OFF.costo_intervento(pr, "prova")
            T.text(surf, f"Interventi da {costo:.2f} M$ in su", (r.x + 14, r.y + 88), 11,
                   T.DIM_2, maxw=r.w - 28)

    # ------------------------------------------------------------------ banco
    def _conto(self) -> dict:
        """I numeri del pacchetto sul banco. Si rifanno solo se cambia qualcosa."""
        gs, team, part = self.gs, self.team, self.part
        bozza = DIS.pulito(part, self._bozza())
        chiave = ("banco", part, self.taglia, self.focus, repr(sorted(bozza.items())),
                  gs.round, len(team.dev_projects))
        if chiave not in self._conti:
            if len(self._conti) > 60:
                self._conti = {}
            a = OFF.attese(gs, team, part, self.taglia, bozza)
            pezzo = development.calendar_gain(gs, team, part, a["guadagno"], self.focus or None)
            forma = OFF.valore_disegno(gs, team, part, bozza)
            ora = {k: p.disegno for k, p in team.car.parts.items()}
            dopo = dict(ora, **{part: bozza})
            creduta = OFF.strada_stimata(gs, team, part)
            s0, s1 = DIS.somma(ora, creduta), DIS.somma(dopo, creduta)
            quota = OFF.margine(gs, team, part)
            meglio, quanto = development.best_focus(gs, team, part, a["guadagno"])
            note = []
            if meglio and meglio != self.focus and quanto - pezzo > 0.004:
                note.append((f"Il reparto lo farebbe rendere soprattutto qui: "
                             f"{engineering.NOMI_DOMINIO[meglio].lower()}.", T.GOLD))
            if a["fiducia"] < 0.62:
                f = development.weakest_link(gs, team, part)
                note.append((f[0].upper() + f[1:], T.WARN))
            perso = development.setup_upset(team, self.taglia)
            note.append((f"Quando arriva, l'assetto va ritrovato: si perde il "
                         f"{perso * 100:.0f}% di quello che sappiamo della macchina.",
                         T.DIM_2))
            self._conti[chiave] = {
                "note": note,
                "attese": a, "pezzo": pezzo, "forma": forma,
                "margine": max(0.004, abs(pezzo + forma) * quota * 1.5
                               + abs(pezzo) * 0.25 * (1.0 - a["fiducia"])),
                "tratti": {k: s1.get(k, 0.0) - s0.get(k, 0.0)
                           for k in ("carico", "resistenza", "peso")},
                "delicato": (DIS.tratti_di(part, bozza)["delicato"]
                             - DIS.tratti_di(part, ora[part])["delicato"]),
                "costo": development.cost_breakdown(gs, team, part, self.taglia),
                "esiti": development.outcome_odds(a["fiducia"], self.taglia),
                "stona": [f for v, f, x, y in DIS.disaccordi(dopo)
                          if v > 0.05 and part in (x, y)],
            }
        return self._conti[chiave]

    def _draw_banco(self, surf) -> None:
        gs, team, part = self.gs, self.team, self.part
        bozza = self._bozza()
        disegni = self._disegni()
        vista = DIS.pulito(part, bozza)
        chiave = ("pezzo", team.id, part, self.confronto, repr(sorted(vista.items())),
                  repr(sorted(disegni.items())))
        pronta = {}

        def scena():
            pronta["s"], sg = officina3d.scena_pezzo(team.id, part, disegni, vista,
                                                     self.confronto, T.ACCENT)
            self.giostra.sguardo = sg
            return pronta["s"]

        self._disegna_3d(surf, chiave, scena, {})
        q = self.riq3d
        T.text(surf, C.CAR_PARTS[part]["label"].upper(), (q.x + 16, q.y + 12), 12, T.DIM_2,
               bold=True)
        T.text(surf, "forme accentuate, per vederle", (q.right - 16, q.y + 12), 11, T.DIM_2,
               align="right")
        if self.confronto:
            T.text(surf, "In azzurro quello montato", (q.x + 16, q.bottom - 32), 12, T.ACCENT)

        c = self._conto()
        r = self.riq_dx
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        x, w = r.x + 16, r.w - 32
        T.text(surf, "IL CONCETTO", (x, r.y + 12), 12, T.DIM_2, bold=True)
        frase = DIS.FRASI[part][list(DIS.CONCETTI).index(bozza["concetto"])]
        T.text(surf, frase, (x, r.y + 73), 12, T.DIM, maxw=w)
        for yy, meta, s in self.righe_scelte:
            meta_w = (s.plus_rect.right - s.minus_rect.x) / 2 - 4
            T.text(surf, meta["meno"], (s.minus_rect.x, yy), 11, T.DIM_2, maxw=meta_w)
            T.text(surf, meta["piu"], (s.plus_rect.right, yy), 11, T.DIM_2, align="right",
                   maxw=meta_w)
        T.text(surf, "DOVE DEVE RENDERE", (x, self.y_dove), 12, T.DIM_2, bold=True)
        T.text(surf, "QUANTO GRANDE", (x, self.y_taglia), 12, T.DIM_2, bold=True)
        y = self.y_conto
        costo = c["costo"]
        liberi = development.free_people(team, part)
        gare = f"{costo['gare']} {'gara' if costo['gare'] == 1 else 'gare'}"
        T.text(surf, f"{costo['totale']:.2f} M$ in {gare}, {costo['persone']} persone su "
                     f"{liberi} libere", (x, y), 13,
               T.TEXT if costo["persone"] <= liberi else T.BAD, maxw=w)
        stato, parere = economy.cap_advice(gs, team, costo["totale"])
        y += 19 + T.paragraph(surf, parere, (x, y + 19), 12,
                              {"male": T.BAD, "attento": T.WARN}.get(stato, T.DIM_2), w) + 4
        for riga, col in c["note"]:
            alta = len(T.wrap(riga, 12, w)) * T.line_h(12)
            if y + alta > r.bottom - 56:
                break
            y += T.paragraph(surf, riga, (x, y), 12, col, w) + 4

        # cosa ci si aspetta, sotto al modello
        r = self.riq_sx
        T.panel(surf, r, T.PANEL, radius=10, border=T.LINE)
        x, w = r.x + 16, r.w - 32
        tot = c["pezzo"] + c["forma"]
        T.text(surf, "COSA CI ASPETTIAMO", (x, r.y + 10), 12, T.DIM_2, bold=True)
        T.text(surf, f"{-tot:+.3f} s al giro", (x, r.y + 28), 19,
               T.OK if tot > 0.004 else T.BAD, bold=True)
        T.text(surf, f"piu' o meno {c['margine']:.3f}", (r.right - 16, r.y + 33), 12, T.DIM,
               align="right")
        y = r.y + 58
        t = c["tratti"]
        voci = (("Carico", _segno(t["carico"], "%"), t["carico"] >= 0),
                ("Resistenza", _segno(t["resistenza"], "%"), t["resistenza"] <= 0),
                ("Peso", _segno(t["peso"], " kg"), t["peso"] <= 0),
                ("Delicato", "di piu'" if c["delicato"] > 0.1 else
                 ("di meno" if c["delicato"] < -0.1 else "uguale"), c["delicato"] <= 0.1))
        cw = w / 4
        for i, (a, b, bene) in enumerate(voci):
            T.text(surf, a, (x + i * cw, y), 11, T.DIM_2, maxw=cw - 6)
            T.text(surf, b, (x + i * cw, y + 14), 14, T.TEXT if bene else T.WARN, bold=True,
                   maxw=cw - 6)
        y += 42
        conf = c["attese"]["fiducia"]
        T.text(surf, f"Fiducia del reparto {conf * 100:.0f}%", (x, y), 12, T.DIM)
        ex, eq = x, c["esiti"]
        for nome, col in (("fallito", T.BAD), ("sottotono", T.WARN), ("in linea", T.ACCENT),
                          ("oltre", T.OK)):
            larga = w * eq[nome]
            pygame.draw.rect(surf, col, (int(ex), y + 19, max(2, int(larga) - 2), 8),
                             border_radius=3)
            ex += larga
        y += 33
        righe = [(f"Fallisce {eq['fallito'] * 100:.0f}%, sotto le attese "
                  f"{eq['sottotono'] * 100:.0f}%, come previsto {eq['in linea'] * 100:.0f}%, "
                  f"meglio {eq['oltre'] * 100:.0f}%.", T.DIM_2)]
        righe += [(f[0].upper() + f[1:] + ": insieme rendono meno.", T.WARN)
                  for f in c["stona"]]
        dati = OFF.dati(team, part)
        righe.append((f"Conosciamo questo pezzo al {dati * 100:.0f}%: "
                      + ("possiamo fidarci della previsione." if dati > 0.5 else
                         "la previsione e' ancora larga."), T.DIM))
        for riga, col in righe:
            alto = len(T.wrap(riga, 12, w)) * T.line_h(12)
            if y + alto > r.bottom - 6:
                break
            y += T.paragraph(surf, riga, (x, y), 12, col, w) + 3

    # ------------------------------------------------------------- simulatore
    def _draw_sim(self, surf) -> None:
        sx, dx = self.riq_sx, self.riq_dx
        for q in (sx, dx):
            T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "SE CAMBIASSIMO QUESTI PEZZI", (sx.x + 16, sx.y + 12), 12, T.DIM_2,
               bold=True)
        T.text(surf, "Punti in piu' o in meno rispetto a oggi", (sx.x + 16, sx.y + 30), 12,
               T.DIM, maxw=sx.w - 32)
        x, w = dx.x + 16, dx.w - 32
        T.text(surf, "COSA DICE IL SIMULATORE", (x, dx.y + 12), 12, T.DIM_2, bold=True)
        e = self.esito
        if e is None:
            T.paragraph(surf, "Muovi uno o piu' pezzi, oppure disegnali al banco, e premi "
                              "Simula: rifa' il giro su tutte le piste del calendario con lo "
                              "stesso modello che decide le gare. Non dice la verita', la "
                              "stima: piu' dati abbiamo su un pezzo, meno sbaglia.",
                        (x, dx.y + 38), 13, T.DIM, w)
            return
        bene = e["media"] < 0
        T.text(surf, f"{e['media']:+.3f} s al giro", (x, dx.y + 30), 24,
               T.OK if bene else T.BAD, bold=True)
        T.text(surf, f"piu' o meno {e['margine']:.3f}", (dx.right - 16, dx.y + 38), 13, T.DIM,
               align="right")
        voci = (("Carico", _segno(e["carico"], "%")), ("Resistenza", _segno(e["resistenza"], "%")),
                ("Frenata", _segno(e["frenata"], "%")), ("Peso", _segno(e["peso"], " kg")),
                ("Punta", _segno(e["punta"], " km/h")))
        cw = w / len(voci)
        for i, (a, b) in enumerate(voci):
            T.text(surf, a, (x + i * cw, dx.y + 66), 11, T.DIM_2, maxw=cw - 4)
            T.text(surf, b, (x + i * cw, dx.y + 80), 13, T.TEXT, bold=True, maxw=cw - 4)
        # le piste in due colonne, dalla meglio alla peggio
        piste = sorted(e["piste"], key=lambda v: v["delta"])
        y0 = dx.y + 110
        spazio = 22 if e["disaccordi"] else 0
        per = (len(piste) + 1) // 2
        rh = min(30.0, (dx.bottom - 14 - spazio - y0) / max(1, per))
        cima = max(0.001, max(abs(v["delta"]) for v in piste))
        cw = (w - 20) / 2
        for i, v in enumerate(piste):
            cx = x + (i // per) * (cw + 20)
            y = y0 + (i % per) * rh
            col = T.OK if v["delta"] < -0.0005 else (T.BAD if v["delta"] > 0.0005 else T.DIM)
            T.text(surf, _corto(v["track"]), (cx, y), 12, T.DIM, maxw=cw - 66)
            T.text(surf, f"{v['delta']:+.3f}", (cx + cw, y), 12, col, bold=True, align="right")
            lunga = (cw - 2) * abs(v["delta"]) / cima
            pygame.draw.rect(surf, T.mix(T.PANEL, col, 0.55),
                             (int(cx), int(y + rh - 8), max(1, int(lunga)), 3),
                             border_radius=1)
        if e["disaccordi"]:
            f = e["disaccordi"][0]
            T.text(surf, f[0].upper() + f[1:], (x, dx.bottom - 26), 12, T.WARN, maxw=w)


def _domini(part: str) -> list:
    from ...model.car import DOMINI_PEZZO
    return list(DOMINI_PEZZO.get(part, {}))


def _corto(track) -> str:
    """Il nome di un gran premio senza la parola che hanno tutti."""
    gp = getattr(track, "gp", "") or track.name
    for via in ("Gran Premio d'", "Gran Premio dell'", "Gran Premio degli ",
                "Gran Premio della ", "Gran Premio del ", "Gran Premio dei ",
                "Gran Premio di ", "Gran Premio "):
        if gp.startswith(via):
            return gp[len(via):]
    return gp
