"""Il simulatore dell'endurance: si cambia la forma della hypercar e si guarda
cosa succede, in 3D e su tutte e otto le piste del mondiale.

La macchina che gira nel riquadro e' quella della bozza: muso, fianchi, coda e le
quattro misure si vedono subito. A destra c'e' quello che ne pensa il simulatore,
sotto quanto costa farla davvero. Le regole stanno in `core/prototipo.py`.
"""
from __future__ import annotations

import pygame

from ...core import omologa as OM
from ...core import prototipo as PT
from ...core import wec as WEC
from .. import programmi3d as P3
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Slider, Toggle
from .riquadro3d import Riquadro3D

NOMI_PISTE = {"qatar": "Qatar", "imola": "Imola", "spa": "Spa", "lemans": "Le Mans",
              "saopaulo": "San Paolo", "cota": "Texas", "fuji": "Fuji", "bahrain": "Bahrain"}
ALTO_3D = 376


class PrototipoPage(Riquadro3D, Page):

    def __init__(self, shell):
        super().__init__(shell)
        self.bozza = None               # la forma sul tavolo; None = quella montata
        self.confronto = False
        self._conto = (None, None)
        self.prepara_3d()

    # ---------------------------------------------------------------- comodita'
    def _pronta(self) -> bool:
        return WEC.ha(self.team) and WEC.classe(self.team) == "hypercar"

    def _montata(self) -> dict:
        s = OM.wec(self.gs, self.team)
        return PT.pulita(s.get("forma"), s["tipo"])

    def _forma(self) -> dict:
        s = OM.wec(self.gs, self.team)
        return PT.pulita(self.bozza, s["tipo"]) if self.bozza is not None else self._montata()

    def _esito(self) -> dict:
        f = self._forma()
        s = OM.wec(self.gs, self.team)
        chiave = (self.team.id, repr(f), repr(self._montata()), s.get("sapere"), self.gs.season,
                  self.gs.round)
        if self._conto[0] != chiave:
            self._conto = (chiave, PT.simula(self.gs, self.team, f))
        return self._conto[1]

    def refresh(self) -> None:
        self._conto = (None, None)
        self.build()

    # ------------------------------------------------------------- costruzione
    def build(self) -> None:
        r = self.rect
        self.widgets = []
        self.riq3d = pygame.Rect(0, 0, 0, 0)
        if not self._pronta():
            q = self.riq_invito = pygame.Rect(r.x, r.y, min(r.w, 760), 230)
            b = Button((q.x + 16, q.bottom - 54, 240, 38), "Vai all'endurance",
                       lambda: self.shell.go("wec"), "primary")
            self.widgets.append(b)
            self.content_h = q.h + 8
            return
        gs, team = self.gs, self.team
        s, f = OM.wec(gs, team), self._forma()
        sx = self.riq3d = pygame.Rect(r.x, r.y, int(r.w * .58), ALTO_3D)
        self.riq_dx = pygame.Rect(sx.right + 12, r.y, r.right - sx.right - 12, ALTO_3D)
        self.widgets.append(Toggle((sx.x + 14, sx.bottom - 38, 310, 28),
                                   "Confronta con quella di adesso", self.confronto,
                                   self._confronta))
        # --- le scelte
        y = sx.bottom + 12
        q = self.riq_scelte = pygame.Rect(r.x, y, sx.w, 366)
        self.righe = []
        yy = q.y + 38
        for k, (_n, voci) in PT.FORME.items():
            self.righe.append((k, yy))
            w = (q.w - 32 - 110 - 12) // 3
            for i, (v, meta) in enumerate(voci.items()):
                b = Button((q.x + 16 + 110 + i * (w + 6), yy, w, 30), meta[0],
                           lambda k=k, v=v: self._metti(k, v), "tab")
                b.active = f[k] == v
                b.enabled = PT.permessa(s["tipo"], k, v)[0]
                self.widgets.append(b)
            yy += 56
        self.misure = []
        w = (q.w - 32 - 20) // 2
        for i, (k, meta) in enumerate(PT.MISURE.items()):
            sl = Slider((q.x + 16 + (i % 2) * (w + 20), yy + 6 + (i // 2) * 66, w, 30), meta[0],
                        f[k] * 100, -100, 100, on_change=lambda v, k=k: self._metti(k, v / 100.0),
                        fmt="{:+.0f}", step=10)
            sl.enabled = PT.permessa(s["tipo"], k)[0]
            self.misure.append((meta, sl))
            self.widgets.append(sl)
        # --- farla davvero
        d = self.riq_fare = pygame.Rect(self.riq_dx.x, y, self.riq_dx.w, 366)
        c = PT.conto(gs, team, f)
        testo = "Costruiscila" if not c["cambi"] else f"Costruiscila ({c['costo']:.1f} M$)"
        fare = Button((d.x + 16, d.bottom - 130, d.w - 32, 38), testo, self._costruisci, "primary")
        fare.enabled = PT.puo(gs, team, f)[0] and not s["auto"]
        gal = Button((d.x + 16, d.bottom - 86, d.w - 32, 32),
                     f"Tre giorni di galleria ({PT.GALLERIA:.1f} M$)", self._galleria)
        gal.enabled = (s.get("sapere", 0.0) < .60
                       and s.get("galleria") != [gs.season, OM._tappa(gs)])
        mezzo = (d.w - 32 - 8) // 2
        self.widgets += [fare, gal,
                         Button((d.x + 16, d.bottom - 46, mezzo, 32), "Cosa farebbero loro",
                                self._proposta),
                         Button((d.x + 24 + mezzo, d.bottom - 46, mezzo, 32), "Ricomincia",
                                self._ricomincia, "ghost")]
        # --- gli spunti e la griglia
        y = q.bottom + 12
        self.riq_spunti = pygame.Rect(r.x, y, r.w, 126)
        col = 3 if r.w < 1100 else 5
        w = (r.w - 32 - 8 * (col - 1)) // col
        for i, nome in enumerate(PT.SPUNTI):
            self.widgets.append(Button((r.x + 16 + (i % col) * (w + 8), y + 56 + (i // col) * 36, w,
                                        30), nome, lambda n=nome: self._spunto(n), "tab"))
        self.riq_spunti.h = 56 + 36 * -(-len(PT.SPUNTI) // col) + 10
        self.campo = sorted(WEC.stato(gs)["classi"]["hypercar"]["campo"],
                            key=lambda v: -v["forza"])
        self.riq_griglia = pygame.Rect(r.x, self.riq_spunti.bottom + 12, r.w,
                                       50 + 24 * len(self.campo))
        self.content_h = self.riq_griglia.bottom - r.y + 8

    # ------------------------------------------------------------------ azioni
    def _confronta(self, v) -> None:
        self.confronto = bool(v)

    def _metti(self, k, v) -> None:
        f = dict(self._forma())
        f[k] = v
        self.bozza = f
        if k in PT.FORME:
            self.build()
        else:
            # il cursore resta in mano: si rifanno solo i conti, non i comandi
            self._ricorda_costo()

    def _ricorda_costo(self) -> None:
        f = self._forma()
        c = PT.conto(self.gs, self.team, f)
        for w in self.widgets:
            if isinstance(w, Button) and w.label.startswith("Costruiscila"):
                w.label = "Costruiscila" if not c["cambi"] else f"Costruiscila ({c['costo']:.1f} M$)"
                w.enabled = (PT.puo(self.gs, self.team, f)[0]
                             and not OM.wec(self.gs, self.team)["auto"])

    def _ricomincia(self) -> None:
        self.bozza = None
        self.build()

    def _proposta(self) -> None:
        self.bozza = PT.proposta(self.gs, self.team)
        self.build()

    def _spunto(self, nome) -> None:
        s = OM.wec(self.gs, self.team)
        voluta = PT.pulita(PT.SPUNTI[nome])
        self.bozza = PT.pulita(voluta, s["tipo"])
        if self.bozza != voluta:
            self.app.toast("Quello che in una LMDh non si puo' toccare e' rimasto com'era.")
        self.build()

    def _detto(self, ok, msg) -> None:
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.refresh()

    def _costruisci(self) -> None:
        ok, msg = PT.costruisci(self.gs, self.team, self._forma())
        if ok:
            self.bozza = None
        self._detto(ok, msg)

    def _galleria(self) -> None:
        self._detto(*PT.galleria(self.gs, self.team))

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        if not self._pronta():
            self.in_lavorazione = False
            self._draw_invito(surf)
            super().draw(surf)
            return
        self._draw_auto(surf)
        self._draw_esito(surf, self.riq_dx)
        self._draw_scelte(surf, self.riq_scelte)
        self._draw_fare(surf, self.riq_fare)
        self._draw_sotto(surf)
        super().draw(surf)

    def _draw_invito(self, surf) -> None:
        q = self.riq_invito
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Qui si disegna una hypercar", (q.x + 16, q.y + 14), 18, T.WHITE, bold=True)
        gt = WEC.ha(self.team)
        T.paragraph(surf, ("La nostra e' una LMGT3: la fa una casa e la vende uguale a tutti, "
                           "quindi la forma non si tocca. " if gt else "") +
                    "Con una Hypercar il regolamento dice quanto carico e quanta resistenza puo' "
                    "fare la macchina in tutto, e come arrivarci lo decide chi la disegna: muso, "
                    "fianchi, coda con l'ala o senza. Serve un programma Hypercar.",
                    (q.x + 16, q.y + 48), 14, T.DIM, q.w - 32)

    def _draw_auto(self, surf) -> None:
        t, q, f = self.team, self.riq3d, self._forma()
        ora = self._montata()
        contro = ora if self.confronto and f != ora else None
        colori = (T.hex_rgb(t.colour), T.hex_rgb(getattr(t, "accent", "") or "#202020"))
        self._disegna_3d(surf, ("forma", t.id, repr(f), repr(contro)),
                         lambda: P3.scena_wec(False, colori, forma=f, contro=contro, marchi=True),
                         P3.SGUARDO_WEC, tela=self._adesivi())
        T.text(surf, PT.descrivi(f)[0].upper() + PT.descrivi(f)[1:], (q.x + 16, q.y + 12), 15,
               T.WHITE, bold=True, maxw=q.w - 32)
        T.text(surf, "La macchina di oggi" if f == ora else "Una bozza: in pista c'e' ancora "
               "quella di prima", (q.x + 16, q.y + 34), 12, T.DIM if f == ora else T.WARN,
               maxw=q.w - 32)

    def _draw_esito(self, surf, q) -> None:
        e = self._esito()
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        x, w = q.x + 16, q.w - 32
        T.text(surf, "Cosa dice il simulatore", (x, q.y + 12), 16, T.WHITE, bold=True, maxw=w)
        fermo = not e["cambi"]
        T.text(surf, "Punti del programma contro la macchina di oggi" if not fermo else
               "Questa e' la macchina di oggi: ecco le sue piste", (x, q.y + 36), 12, T.DIM, maxw=w)
        capita = PT.maturo(self.gs, self.team)
        piste = ([(p, PT.su_pista(self._forma(), p, capita)) for p in PT.PISTE] if fermo else e["piste"])
        cima = max(1.0, max(abs(v) for _p, v in piste))
        y, passo = q.y + 60, 25
        cx = x + 92 + (w - 92 - 46) // 2
        mezza = (w - 92 - 46) // 2 - 4
        for p, v in piste:
            col = T.OK if v > .05 else (T.BAD if v < -.05 else T.DIM)
            T.text(surf, NOMI_PISTE[p], (x, y), 13, T.WHITE if p == "lemans" else T.TEXT,
                   bold=p == "lemans", maxw=88)
            lunga = max(1, int(mezza * abs(v) / cima))
            pygame.draw.rect(surf, T.PANEL_3, (cx - mezza, y + 5, mezza * 2, 8), border_radius=3)
            pygame.draw.rect(surf, col, (cx if v >= 0 else cx - lunga, y + 5, lunga, 8),
                             border_radius=3)
            T.text(surf, f"{v:+.1f}", (q.right - 16, y), 13, col, bold=True, align="right")
            y += passo
        y += 4
        pygame.draw.line(surf, T.LINE, (x, y), (q.right - 16, y))
        y += 8
        if not fermo:
            T.text(surf, "Quanto calza sulla nostra macchina", (x, y), 12, T.DIM, maxw=w - 110)
            T.text(surf, f"{e['resa']:+.1f}, piu' o meno {e['margine']:.1f}", (q.right - 16, y), 12,
                   T.OK if e["resa"] > 0 else T.BAD, bold=True, align="right")
            y += 20
        T.text(surf, "Quanto la conosciamo", (x, y), 12, T.DIM, maxw=w - 60)
        T.text(surf, f"{e['sapere'] * 100:.0f}%", (q.right - 16, y), 12, T.TEXT, bold=True,
               align="right")
        T.bar(surf, (x, y + 19, w, 6), e["sapere"], 1.0, T.ACCENT)
        y += 32
        q = PT.estrema(self._forma())
        T.paragraph(surf, "Sulla media dell'anno le piste si pareggiano: la forma sposta dove "
                          "vai forte." if not q else
                    f"Forma fuori dagli schemi: correndoci le si tolgono i difetti. Finora "
                    f"l'abbiamo capita al {PT.maturo(self.gs, self.team, self._forma()) / q * 100:.0f}%.",
                    (x, y), 11, T.DIM_2, w)

    def _draw_scelte(self, surf, q) -> None:
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        f = self._forma()
        T.text(surf, "La forma", (q.x + 16, q.y + 10), 16, T.WHITE, bold=True)
        for k, y in self.righe:
            nome, voci = PT.FORME[k]
            T.text(surf, nome, (q.x + 16, y + 6), 13, T.TEXT, bold=True, maxw=104)
            T.text(surf, voci[f[k]][1] + ".", (q.x + 126, y + 34), 12, T.DIM, maxw=q.w - 142)
        for meta, sl in self.misure:
            r = sl.rect
            T.text(surf, meta[1], (r.x, r.bottom + 8), 11, T.DIM_2)
            T.text(surf, meta[2], (r.right, r.bottom + 8), 11, T.DIM_2, align="right")

    def _draw_fare(self, surf, q) -> None:
        gs, team, f = self.gs, self.team, self._forma()
        s, c, e = OM.wec(gs, team), PT.conto(gs, team, f), self._esito()
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        x, w, y = q.x + 16, q.w - 32, q.y + 10
        T.text(surf, "Portarla in pista", (x, y), 16, T.WHITE, bold=True, maxw=w)
        y += 28
        fine, tot = OM.finestra_wec(gs.season)[1:]
        T.text(surf, f"Jolly fino al {fine}", (x, y), 13, T.DIM, maxw=w - 70)
        T.text(surf, f"{OM.rimasti(gs, team, 'wec')} su {tot}", (q.right - 16, y), 13, T.WARN,
               bold=True, align="right")
        y += 24
        righe, k = [], s.get("cantiere")
        if k:
            righe.append((f"In lavorazione: {PT.descrivi(k['forma'])}. "
                          f"Mancano {k['gare']} gare.", T.TEXT))
        if c["cambi"]:
            if c["prima"]:
                righe.append(("Non e' ancora omologata: la prima forma non costa jolly ed e' "
                              "pronta subito. Dopo la prossima gara si paga.", T.OK))
            else:
                righe.append((f"Costa {c['jolly']} jolly e {c['gare']} gare di lavoro.", T.TEXT))
            ok, why = PT.puo(gs, team, f)
            if not ok:
                righe.append((why, T.WARN))
        elif c["prima"] and not k:
            righe.append(("La macchina non e' ancora omologata: la prima forma si sceglie "
                          "senza jolly.", T.OK))
        righe += [(p[0].upper() + p[1:] + f" ({-v:+.1f}).", T.WARN) for v, p in e["disaccordi"]]
        if s["tipo"] == "lmdh":
            righe.append(("Cellula e fondo sono del fornitore: canali, cabina e coda senza ala "
                          "restano chiusi.", T.DIM_2))
        if s["auto"]:
            righe.append(("Ci pensa il reparto: per decidere tu, togli la delega in Le tre "
                          "officine.", T.DIM))
        for testo, col in righe:
            alto = len(T.wrap(testo, 12, w)) * T.line_h(12)
            if y + alto > q.bottom - 138:
                break
            y += T.paragraph(surf, testo, (x, y), 12, col, w) + 5

    def _draw_sotto(self, surf) -> None:
        q = self.riq_spunti
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Prendi spunto", (q.x + 16, q.y + 10), 16, T.WHITE, bold=True)
        T.text(surf, "Idee di macchine vere tradotte nelle nostre scelte, non le loro misure",
               (q.x + 16, q.y + 33), 12, T.DIM, maxw=q.w - 32)
        q = self.riq_griglia
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Chi corre con cosa", (q.x + 16, q.y + 10), 16, T.WHITE, bold=True)
        y = q.y + 40
        c1, c2 = q.x + int(q.w * .24), q.x + int(q.w * .70)
        for v in self.campo:
            f = PT.forma_di(self.gs, v) or PT.CLASSICA
            piste = sorted(PT.PISTE, key=lambda p: -PT.su_pista(f, p))
            su = PT.su_pista(f, piste[0])
            nostra = v.get("team_id") == self.team.id
            T.text(surf, v["nome"], (q.x + 16, y), 13, T.squadra_viva() if nostra else T.TEXT,
                   bold=True, maxw=c1 - q.x - 24)
            T.text(surf, PT.descrivi(f), (c1, y), 12, T.DIM, maxw=c2 - c1 - 12)
            T.text(surf, f"forte a {NOMI_PISTE[piste[0]]}, soffre a {NOMI_PISTE[piste[-1]]}"
                   if su > .3 else "va uguale dappertutto", (c2, y), 12, T.TEXT,
                   maxw=q.right - 16 - c2)
            y += 24
