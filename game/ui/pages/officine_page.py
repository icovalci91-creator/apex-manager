"""Le tre officine: cosa si puo' toccare in Formula 1, in Formula E e nell'endurance.

Tre campionati, tre modi diversi di lavorare. Nella prima vista stanno uno
accanto all'altro, con la macchina di vetro e dentro, a colori, quello che e'
nostro, quello che e' contato e quello che arriva gia' fatto. Nelle altre due si
lavora davvero: i gettoni della Formula E, i jolly e la tenuta dell'endurance.

I conti li fa `core/omologa.py`; le macchine stanno in `programmi3d.py`.
"""
from __future__ import annotations

import pygame

from ...core import formulae as FE
from ...core import omologa as OM
from ...core import prototipo as PT
from ...core import titoli
from ...core import wec as WEC
from .. import hd, officina3d
from .. import programmi3d as P3
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Slider, Tabs, Toggle
from .riquadro3d import Riquadro3D

VISTE = ("A confronto", "Officina FE", "Officina endurance")
VERDE, GIALLO, GRIGIO = T.OK, T.WARN, T.DIM_2
SERIE = {1: "fe", 2: "wec"}
ALTA_SCHEDA = 152


class OfficinePage(Riquadro3D, Page):

    def __init__(self, shell):
        super().__init__(shell)
        self.vista = 0
        self.concetto = "equilibrato"
        self.scelta = {"fe": "motore", "wec": "aero"}
        self.dentro = True
        self._foto: dict = {}            # le tre macchine delle schede, ferme
        self.prepara_3d()

    # ---------------------------------------------------------------- comodita'
    @property
    def serie(self) -> str:
        return SERIE.get(self.vista, "")

    def _ha(self) -> bool:
        return FE.ha(self.team) if self.serie == "fe" else WEC.ha(self.team)

    def _hyper(self) -> bool:
        return WEC.ha(self.team) and WEC.classe(self.team) == "hypercar"

    def _tipo(self) -> str:
        return OM.wec(self.gs, self.team)["tipo"] if self._hyper() else "lmh"

    def _sagoma(self) -> dict:
        return PT.pulita(OM.wec(self.gs, self.team).get("forma") if self._hyper() else None)

    def _colori(self) -> tuple:
        t = self.team
        return T.hex_rgb(t.colour), T.hex_rgb(getattr(t, "accent", "") or "#202020")

    def refresh(self) -> None:
        self._foto = {}
        self.build()

    def lascia(self) -> None:
        super().lascia()
        self._foto = {}

    # ------------------------------------------------------------- costruzione
    def build(self) -> None:
        r = self.rect
        self.widgets = []
        larga = min(170, (r.w - 16) // 3)
        tabs = Tabs((r.x, r.y, larga * 3 + 16, 36), list(VISTE), None, larga)
        tabs.index = self.vista
        for i, b in enumerate(tabs.buttons):
            b.active = i == self.vista
        tabs.on_change = self._cambia_vista
        self.widgets.append(tabs)
        self.riq3d = pygame.Rect(0, 0, 0, 0)
        y = r.y + 48
        if self.vista == 0:
            self._build_tre(r, y)
        elif not self._ha():
            self._build_invito(r, y)
        else:
            self._build_serie(r, y)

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

    def _build_tre(self, r, y) -> None:
        w = (r.w - 24) // 3
        alto = max(560, min(720, self.view.h - 56))
        self.riquadri = [pygame.Rect(r.x + i * (w + 12), y, w, alto) for i in range(3)]
        fatti = (("Apri l'officina F1", lambda: self.shell.go("officina")),
                 ("Apri l'officina FE", lambda: self._cambia_vista(1)),
                 ("Apri l'officina endurance", lambda: self._cambia_vista(2)))
        for i, (q, (lab, fa)) in enumerate(zip(self.riquadri, fatti)):
            self._bottone((q.x + 16, q.bottom - 52, q.w - 32, 38), lab, fa,
                          "primary" if i == 0 else "normal").libero = True
        self.content_h = self.riquadri[0].bottom - r.y + 8

    def _build_invito(self, r, y) -> None:
        self.riq_dx = pygame.Rect(r.x, y, min(r.w, 720), 210)
        q = self.riq_dx
        dove = "formulae" if self.serie == "fe" else "wec"
        nome = "Vai alla Formula E" if dove == "formulae" else "Vai all'endurance"
        self._bottone((q.x + 16, q.bottom - 54, 240, 38), nome,
                      lambda: self.shell.go(dove), "primary").libero = True
        self.content_h = q.bottom - r.y + 8

    def _build_serie(self, r, y) -> None:
        gs, team, serie = self.gs, self.team, self.serie
        s = OM.stato(gs, team, serie)
        sx = pygame.Rect(r.x, y, int(r.w * 0.60), 368)
        dx = pygame.Rect(sx.right + 12, y, r.right - sx.right - 12, 368)
        self.riq_dx = dx
        gt = serie == "wec" and not self._hyper()
        self.riq_gt = sx if gt else None
        if not gt:
            self.riq3d = sx
            for i, (lab, v) in enumerate((("Montata", False), ("Dentro", True))):
                self._bottone((sx.x + 12 + i * 102, sx.bottom - 42, 96, 30), lab,
                              lambda v=v: self._apri(v), "tab", self.dentro == v)
        self.widgets.append(Toggle((dx.x + 16, dx.bottom - 42, dx.w - 32, 28),
                                   "Ci pensa il reparto", s["auto"], self._auto))
        if serie == "fe":
            self.widgets.append(Slider((dx.x + 16, dx.y + 150, dx.w - 32, 30),
                                       "Sul software", s["quota"] * 100, 0, 100,
                                       on_change=self._quota, fmt="{:.0f}%", step=5))
        else:
            meta = f"Prova di durata ({OM.costo_durata(gs, team):.1f} M$)"
            self._bottone((dx.x + 16, dx.y + 214, dx.w - 32, 34), meta, self._durata,
                          "normal", attivo=s["tenuta"] < OM.TENUTA_MAX - 0.005)
            if gt:
                self._bottone((dx.x + 16, dx.y + 256, dx.w - 32, 34),
                              f"Prova di assetto ({OM.ASSETTO:.2f} M$)", self._assetto,
                              "primary")
        y = sx.bottom + 12
        self.schede = []
        self.y_aree = y
        if not gt and (serie == "wec" or OM.costruttore(team)):
            cw = min(130, (r.w * 0.5 - 12) / 3)
            for i, (k, v) in enumerate(OM.CONCETTI.items()):
                self._bottone((r.right - 3 * (cw + 6) + 6 + i * (cw + 6), y, cw, 30), v[0],
                              lambda k=k: self._concetto(k), "tab", self.concetto == k)
            y += 62
            w = (r.w - 24) // 3
            for i, k in enumerate(OM.aree(serie)):
                q = pygame.Rect(r.x + (i % 3) * (w + 12), y + (i // 3) * (ALTA_SCHEDA + 10),
                                w, ALTA_SCHEDA)
                self.schede.append((k, q))
                if not any(x["area"] == k for x in s["lavori"]):
                    self._bottone((q.x + 14, q.bottom - 40, q.w - 28, 30),
                                  f"Lavoraci ({OM.aree(serie)[k][2]:.1f} M$)",
                                  lambda k=k: self._comincia(k), "normal",
                                  attivo=OM.puo(gs, team, serie, k)[0] and not s["auto"])
            y += 2 * (ALTA_SCHEDA + 10)
        self.riq_storia = pygame.Rect(r.x, y, r.w, 60 + 20 * max(1, min(5, len(s["storia"]))))
        self.content_h = self.riq_storia.bottom - r.y + 8

    # ------------------------------------------------------------------ azioni
    def _apri(self, v) -> None:
        self.dentro = v
        self.build()

    def _concetto(self, k) -> None:
        self.concetto = k
        self.build()

    def _auto(self, v) -> None:
        OM.stato(self.gs, self.team, self.serie)["auto"] = bool(v)
        self.build()

    def _quota(self, v) -> None:
        OM.fe(self.gs, self.team)["quota"] = round(float(v) / 100.0, 2)

    def _esito(self, ok, msg) -> None:
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _comincia(self, k) -> None:
        self.scelta[self.serie] = k
        self._esito(*OM.comincia(self.gs, self.team, self.serie, k, self.concetto))

    def _durata(self) -> None:
        self._esito(*OM.prova_durata(self.gs, self.team))

    def _assetto(self) -> None:
        self._esito(*OM.prova_assetto(self.gs, self.team))

    def handle(self, ev) -> None:
        # un clic su una scheda accende il suo pezzo sulla macchina
        if (self.serie and self._ha() and ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
                and self.view.collidepoint(ev.pos)
                and not any(isinstance(w, Button) and w.rect.collidepoint(ev.pos)
                            for w in self.widgets)):
            for k, q in self.schede:
                if q.collidepoint(ev.pos):
                    self.scelta[self.serie] = k
                    return
        super().handle(ev)

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        if self.vista == 0:
            self._draw_tre(surf)
        elif not self._ha():
            self.in_lavorazione = False
            self._draw_invito(surf)
        else:
            self._draw_serie(surf)
        super().draw(surf)

    # -- la prima vista: le tre schede
    def _voci(self) -> list:
        """Per ogni officina: titolo, sottotitolo, le tre righe, e come si vince."""
        gs, team = self.gs, self.team
        n = len(team.dev_projects)
        f1 = ("Formula 1", "Tutto in casa, con il tetto di spesa",
              [(VERDE, "Telaio, ali, fondo, sospensioni", "liberi, quando vuoi"),
               (GIALLO, "Power unit", "nostra, a specifiche contate") if team.works else
               (GRIGIO, "Power unit", "del fornitore"),
               (GRIGIO, "Gomme", "fornite")],
              "porti spesso il pezzo giusto", "ore di galleria",
              f"{n} cantieri aperti" if n != 1 else "Un cantiere aperto")
        fine = OM.ciclo_fe(gs.season)[1]
        if FE.ha(team) and not OM.costruttore(team):
            mio, conto = (GRIGIO, "Propulsore dietro", "comprato: non si tocca"), "Siamo clienti"
        else:
            g = OM.rimasti(gs, team, "fe") if FE.ha(team) else sum(
                v[1] for v in OM.AREE_FE.values())
            mio = (GIALLO, "Propulsore dietro", ("nostro" if FE.ha(team) else "di chi lo costruisce")
                   + f", {g} gettoni fino al {fine}")
            conto = f"Programma a {FE.livello(team):.0f}" if FE.ha(team) else "Non siamo iscritti"
        fe = ("Formula E", "Il telaio e' uguale per tutti: si vince dietro",
              [mio, (VERDE, "Software", "libero, tutto l'anno"),
               (GRIGIO, "Telaio, batteria, motore davanti", "forniti, uguali per tutti")],
              "il software spreca meno energia", "gettoni e ingegneri", conto)
        _p, fine, tot = OM.finestra_wec(gs.season)
        if WEC.ha(team) and not self._hyper():
            righe = [(GRIGIO, "Tutta la macchina", "di un cliente, uguale alle altre"),
                     (VERDE, "Assetto", "si prova quanto si vuole"),
                     (VERDE, "Tenuta", "prove di durata, senza limite")]
            wec = ("Endurance, LMGT3", "La compri, e la metti a punto", righe,
                   "sbagli meno degli altri", "prove e piloti",
                   f"Programma a {WEC.livello(team):.0f}")
        else:
            g = OM.rimasti(gs, team, "wec") if self._hyper() else tot
            s = OM.wec(gs, team) if self._hyper() else None
            tel = ("nostro, o comprato da un fornitore" if s is None else
                   "nostro" if s["tipo"] == "lmh" else f"di {s['telaio']}, con l'ibrido unico")
            righe = [(GRIGIO if s and s["tipo"] == "lmdh" else VERDE, "Telaio", tel),
                     (GIALLO, "Carrozzeria e motore", f"omologati: {g} jolly fino al {fine}"),
                     (VERDE, "Tenuta", "prove di durata, senza limite")]
            wec = ("Endurance, Hypercar", "La omologhi una volta, e poi ci convivi", righe,
                   "non si rompe per 24 ore", "affidabilita' e jolly",
                   f"Programma a {WEC.livello(team):.0f}" if s else "Non siamo iscritti")
        return [f1, fe, wec]

    def _macchina(self, i: int, misura):
        """La foto della macchina di una scheda; ne scatta al massimo una a disegno."""
        chiave = (i, misura)
        if chiave in self._foto:
            return self._foto[chiave]
        if self._scattata or not officina3d.disponibile():
            return None
        self._scattata = True
        t = self.team
        if i == 0:
            scena, sguardo = P3.scena_f1(t.id, {k: p.disegno for k, p in t.car.parts.items()}), \
                dict(officina3d.SGUARDO_MONTATA)
        elif i == 1:
            mio = OM.costruttore(t) or not FE.ha(t)
            scena, sguardo = P3.scena_fe(True, "", mio), dict(P3.SGUARDO_FE)
        else:
            scena, sguardo = P3.scena_wec(True, None, "", self._tipo(), self._sagoma()), dict(P3.SGUARDO_WEC)
        sguardo["lontano"] *= 1.04
        self._foto[chiave] = P3.fotografa(scena, None, misura, sguardo, T.PANEL, T.squadra())
        return self._foto[chiave]

    def _draw_tre(self, surf) -> None:
        scala = float(getattr(surf, "S", 1.0))
        self._scattata = False
        for i, (q, v) in enumerate(zip(self.riquadri, self._voci())):
            nome, sotto, righe, vinci, collo, conto = v
            T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
            x, w = q.x + 16, q.w - 32
            T.text(surf, nome, (x, q.y + 12), 18, T.WHITE, bold=True, maxw=w)
            T.text(surf, sotto, (x, q.y + 38), 12, T.DIM, maxw=w)
            foto = pygame.Rect(q.x + 2, q.y + 60, q.w - 4, q.h - 60 - 304)
            misura = (int(foto.w * scala), int(foto.h * scala))
            im = self._macchina(i, misura)
            if im is not None:
                if im.get_size() != misura:
                    im = pygame.transform.smoothscale(im, misura)
                surf.blit(hd.avvolgi(im, scala) if scala != 1.0 else im, foto.topleft)
            y = foto.bottom + 12
            for col, cosa, come in righe:
                pygame.draw.circle(surf, col, (x + 6, y + 9), 6)
                T.text(surf, cosa, (x + 22, y), 13, T.TEXT, bold=True, maxw=w - 22)
                T.text(surf, come, (x + 22, y + 18), 12, col if col != GRIGIO else T.DIM,
                       maxw=w - 22)
                y += 44
            pygame.draw.line(surf, T.LINE, (x, y), (q.right - 16, y))
            T.text(surf, f"Vinci se {vinci}", (x, y + 12), 13, T.TEXT, bold=True, maxw=w)
            T.text(surf, f"Collo di bottiglia: {collo}", (x, y + 34), 12, T.DIM, maxw=w)
            T.text(surf, conto, (x, y + 56), 12, T.TEXT, maxw=w)
        self.in_lavorazione = (officina3d.disponibile() and self._scattata)

    def _draw_invito(self, surf) -> None:
        q = self.riq_dx
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Qui non corriamo", (q.x + 16, q.y + 14), 18, T.WHITE, bold=True)
        t = ("Per aprire questa officina serve un programma di Formula E. Chi si costruisce il "
             "propulsore ha nove gettoni in quattro anni; chi lo compra lavora solo sul software."
             if self.serie == "fe" else
             "Per aprire questa officina serve un programma endurance. Con una Hypercar si "
             "sceglie se farla tutta in casa o partire dal telaio di un fornitore; con una GT "
             "si lavora solo sull'assetto.")
        T.paragraph(surf, t, (q.x + 16, q.y + 48), 14, T.DIM, q.w - 32)

    # -- Formula E ed endurance
    def _draw_serie(self, surf) -> None:
        gs, team, serie = self.gs, self.team, self.serie
        s = OM.stato(gs, team, serie)
        if self.riq_gt:
            self.in_lavorazione = False
            self._draw_gt(surf, self.riq_gt)
        else:
            self._draw_auto(surf, s)
        (self._pannello_fe if serie == "fe" else self._pannello_wec)(surf, self.riq_dx, s)
        if self.schede:
            self._draw_aree(surf, s)
        q = self.riq_storia
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Cosa abbiamo montato", (q.x + 16, q.y + 12), 14, T.TEXT, bold=True)
        y = q.y + 40
        if not s["storia"]:
            T.text(surf, "Ancora niente: la macchina e' quella dell'omologazione.",
                   (q.x + 16, y), 12, T.DIM_2, maxw=q.w - 32)
        for x in reversed(s["storia"][-5:]):
            cosa = (f"Carrozzeria nuova: {x.get('cosa', '')}" if x["area"] == "forma" else
                    f"{OM.aree(serie)[x['area']][0]}, concetto "
                    f"{OM.CONCETTI[x['concetto']][0].lower()}")
            T.text(surf, f"{x['anno']}  {cosa}", (q.x + 16, y), 12, T.DIM,
                   maxw=q.w - 120)
            T.text(surf, f"{x['punti']:+.1f}", (q.right - 16, y), 12,
                   T.OK if x["punti"] > 0.3 else T.BAD, align="right", mono=True)
            y += 20

    def _draw_auto(self, surf, s) -> None:
        team, serie, q = self.team, self.serie, self.riq3d
        scelto = self.scelta[serie]
        if serie == "fe":
            mio = OM.costruttore(team)
            chiave = ("fe", team.id, self.dentro, scelto if self.dentro else "", mio)
            scena = lambda: P3.scena_fe(self.dentro, scelto if mio else "", mio)
            sguardo = P3.SGUARDO_FE
        else:
            forma = PT.pulita(s.get("forma"), s["tipo"])
            chiave = ("wec", team.id, self.dentro, scelto if self.dentro else "", s["tipo"],
                      repr(forma))
            scena = lambda: P3.scena_wec(self.dentro, self._colori(), scelto, s["tipo"], forma,
                                         marchi=True)
            sguardo = P3.SGUARDO_WEC
        self._disegna_3d(surf, chiave, scena, sguardo, serie == "fe",
                         None if serie == "fe" else self._adesivi())
        T.text(surf, "Trascina per girarle attorno, clicca una scheda per accendere il pezzo",
               (q.x + 16, q.y + 10), 12, T.DIM_2, maxw=q.w - 32)
        if self.dentro:
            x = q.x + 230
            for col, t in ((P3.NOSTRO, "nostro"), (P3.CONTATO, "contato"),
                           (P3.FORNITO, "fornito")):
                if serie == "fe" and col == P3.CONTATO:
                    continue
                pygame.draw.circle(surf, col, (x, q.bottom - 27), 5)
                T.text(surf, t, (x + 10, q.bottom - 35), 12, T.DIM)
                x += 84

    def _draw_gt(self, surf, q) -> None:
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        x, w = q.x + 16, q.w - 32
        T.text(surf, "Una GT da cliente", (x, q.y + 14), 18, T.WHITE, bold=True)
        y = T.paragraph(surf, "La macchina la fa una casa e la vende uguale a tutti. Non si "
                              "spendono jolly e non si porta niente di nuovo: quello che cambia "
                              "e' quanto la conosci e quanto spesso arrivi in fondo.",
                        (x, q.y + 48), 14, T.DIM, w)
        y = q.y + 150
        for col, a, b in ((GRIGIO, "Telaio, motore, carrozzeria", "uguali per tutti i clienti"),
                          (VERDE, "Assetto", "due giorni di prove prima di ogni gara"),
                          (VERDE, "Tenuta", "trenta ore di fila, e quello che si rompe si "
                                            "cambia prima")):
            pygame.draw.circle(surf, col, (x + 6, y + 9), 6)
            T.text(surf, a, (x + 22, y), 14, T.TEXT, bold=True, maxw=w - 22)
            T.text(surf, b, (x + 22, y + 20), 12, T.DIM, maxw=w - 22)
            y += 52

    def _riga(self, surf, q, y, eti, val, col=None) -> int:
        T.text(surf, eti, (q.x + 16, y), 13, T.DIM, maxw=q.w - 130)
        T.text(surf, val, (q.right - 16, y), 13, col or T.TEXT, bold=True, align="right")
        return y + 22

    def _pannello_fe(self, surf, q, s) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, titoli.nome(gs, team, "fe"), (q.x + 16, q.y + 12), 17, T.WHITE, bold=True, maxw=q.w - 32)
        y = self._riga(surf, q, q.y + 44, "Programma", f"{FE.livello(team):.0f} su "
                                                      f"{FE.muro(gs, team):.0f}")
        if OM.costruttore(team):
            y = self._riga(surf, q, y, f"Gettoni fino al {OM.ciclo_fe(gs.season)[1]}",
                           f"{OM.rimasti(gs, team, 'fe')} su "
                           f"{sum(v[1] for v in OM.AREE_FE.values())}", T.WARN)
        else:
            y = self._riga(surf, q, y, "Propulsore", "comprato")
        y = self._riga(surf, q, y, "Software di quest'anno", f"+{s['software']:.2f}", T.OK)
        y = q.y + 188
        if OM.costruttore(team):
            t = (f"L'officina lavora al {OM.ritmo_fe(gs, team) * 100:.0f}%: chi scrive il "
                 "software non e' al banco del propulsore. Il software cresce a ogni gara ma "
                 "invecchia d'inverno, i pezzi restano.")
        else:
            t = ("Il propulsore lo compriamo, quindi resta il software. Per lavorare sul resto "
                 "bisogna diventare costruttori: si fa dalla pagina Formula E.")
        T.paragraph(surf, t, (q.x + 16, y), 12, T.DIM, q.w - 32)
        T.paragraph(surf, "Le ali sono due, uguali per tutti: quella da carico nelle gare "
                          "Unleashed, quella scarica negli E-Prix.",
                    (q.x + 16, q.bottom - 92), 12, T.DIM_2, q.w - 32)

    def _pannello_wec(self, surf, q, s) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, titoli.nome(gs, team, "wec"), (q.x + 16, q.y + 12), 17, T.WHITE, bold=True, maxw=q.w - 32)
        y = self._riga(surf, q, q.y + 44, "Programma", f"{WEC.livello(team):.0f} su "
                                                      f"{WEC.muro(gs, team):.0f}")
        if self._hyper():
            nome, come = OM.TIPI[s["tipo"]]
            y = self._riga(surf, q, y, "Macchina",
                           nome + (f", telaio {s['telaio']}" if s["telaio"] else ""))
            _p, fine, tot = OM.finestra_wec(gs.season)
            y = self._riga(surf, q, y, f"Jolly fino al {fine}",
                           f"{OM.rimasti(gs, team, 'wec')} su {tot}", T.WARN)
        else:
            y = self._riga(surf, q, y, "Macchina", "LMGT3 da cliente")
        y = self._riga(surf, q, y, "Rischio di fermarsi tolto", f"{s['tenuta'] * 100:.0f}%", T.OK)
        T.bar(surf, (q.x + 16, y + 4, q.w - 32, 8), s["tenuta"], OM.TENUTA_MAX, T.OK)
        T.paragraph(surf, "Le prove di durata non rendono piu' veloci: fanno arrivare in "
                          "fondo. Se ne fa una fra una gara e l'altra.",
                    (q.x + 16, y + 22), 12, T.DIM, q.w - 32)
        if self._hyper():
            T.paragraph(surf, OM.TIPI[s["tipo"]][1].capitalize() + ".",
                        (q.x + 16, q.y + 262), 12, T.DIM_2, q.w - 32)

    def _draw_aree(self, surf, s) -> None:
        gs, team, serie = self.gs, self.team, self.serie
        r = self.rect
        che = "gettoni" if serie == "fe" else "jolly"
        T.text(surf, f"Dove spendere i {che}", (r.x + 4, self.y_aree + 4), 16, T.WHITE,
               bold=True)
        _n, resa, rischio = OM.CONCETTI[self.concetto]
        T.text(surf, f"Concetto {_n.lower()}: rende il {resa * 100:.0f}% di quello che promette, "
                     f"e {rischio * 100:.0f} volte su cento va storto. Il gettone non torna."
               .replace("Il gettone", "Il gettone" if serie == "fe" else "Il jolly"),
               (r.x + 4, self.y_aree + 36), 12, T.DIM, maxw=r.w - 8)
        for k, q in self.schede:
            nome, n, _costo, gare, punti, serve = OM.aree(serie)[k]
            acceso = k == self.scelta[serie]
            T.panel(surf, q, T.PANEL_2 if acceso else T.PANEL, radius=10,
                    border=T.squadra_viva() if acceso else T.LINE)
            x, w = q.x + 14, q.w - 28
            T.text(surf, nome, (x, q.y + 10), 15, T.WHITE, bold=True, maxw=w - 50)
            usati = int(s["usati"].get(k, 0))
            if serie == "fe":
                for i in range(n):       # un pallino pieno per ogni gettone rimasto
                    c = (q.right - 20 - i * 16, q.y + 20)
                    pygame.draw.circle(surf, T.WARN if i < n - usati else T.LINE, c, 5,
                                       0 if i < n - usati else 2)
            elif usati:
                T.text(surf, f"{usati} spesi" if usati > 1 else "1 speso",
                       (q.right - 14, q.y + 12), 12, T.WARN, align="right")
            T.paragraph(surf, serve[0].upper() + serve[1:] + ".", (x, q.y + 34), 12, T.DIM, w)
            lav = next((z for z in s["lavori"] if z["area"] == k), None)
            if lav:
                fatto = 1.0 - lav["gare"] / max(1.0, lav["tot"])
                T.text(surf, f"In lavorazione, {OM.CONCETTI[lav['concetto']][0].lower()}",
                       (x, q.bottom - 58), 12, T.TEXT, maxw=w)
                T.bar(surf, (x, q.bottom - 34, w, 8), fatto, 1.0, T.WARN)
                T.text(surf, f"mancano {max(0.1, lav['gare']):.1f} gare", (x, q.bottom - 22), 11,
                       T.DIM, maxw=w)
                continue
            ok, why = OM.puo(gs, team, serie, k)
            T.text(surf, f"fino a {punti * resa:+.1f}, {gare} gare di lavoro" if ok else why,
                   (x, q.bottom - 62), 12, T.OK if ok else T.WARN, maxw=w)
