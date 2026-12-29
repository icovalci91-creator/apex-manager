"""Le invenzioni: dove si prova a fare quello che nessuno ha ancora pensato.

A sinistra la macchina, con addosso quello che ci mettiamo noi e quello che
abbiamo in mente. A destra le nostre idee, una per una, con quanto promettono e
quanto rischiano. Sotto il banco, dove si mischiano un pezzo e uno o due principi,
le idee portate dai tecnici, quelle viste sugli altri, e cosa ne pensa la
federazione. Le regole stanno in `core/invenzioni.py`.
"""
from __future__ import annotations

import pygame

from ... import config as C
from ...core import development, invenzioni as IN, ruoli
from .. import invenzioni3d as I3, officina3d
from .. import theme as T
from ..scenes.shell import Page
from ..widgets import Button, Toggle
from .riquadro3d import Riquadro3D

ALTO_3D = 440
CORTI = {"front_wing": "Ala ant.", "rear_wing": "Ala post.", "floor": "Fondo",
         "sidepods": "Fiancate", "suspension": "Sospens.", "gearbox": "Cambio",
         "brakes": "Freni", "chassis": "Telaio", "active_aero": "Aero att.",
         "cooling": "Raffredd."}
STATI = {"studio": "in studio", "pronta": "pronta", "pista": "in macchina"}
PARERI = {"": "nessun parere chiesto", "si": "la federazione dice si'",
          "no": "la federazione dice no", "muto": "la federazione non si sbilancia"}


def _rischio(g: float) -> tuple:
    return (("basso", T.OK) if g < .22 else ("medio", T.WARN) if g < .48 else ("alto", T.BAD))


class InvenzioniPage(Riquadro3D, Page):

    def __init__(self, shell):
        super().__init__(shell)
        self.scelta = None              # l'idea nostra che si sta guardando
        self.part, self.pr, self.aud = "floor", ["vortice"], "limite"
        self.banco = True               # si guarda la bozza, o l'idea scelta
        self.prepara_3d()

    # ---------------------------------------------------------------- comodita'
    def _s(self) -> dict:
        s = IN.stato(self.gs, self.team)
        if s["quando"] < 0 and self.gs.round < len(self.gs.tracks):
            IN.inventa(self.gs, self.team)
        return s

    def _x(self):
        return IN.trova(self.gs, self.team, self.scelta) if self.scelta else None

    def _bozza(self) -> dict:
        return {"pr": sorted(self.pr), "part": self.part, "aud": self.aud,
                "noto": IN._noto_inizio(self.team), "anno": self.gs.season, "parere": ""}

    def refresh(self) -> None:
        self.build()

    def _bottone(self, rect, testo, fa, stile="normal", acceso=None, attivo=True):
        b = Button(rect, testo, fa, stile)
        if acceso is not None:
            b.active = acceso
        b.enabled = attivo
        self.widgets.append(b)
        return b

    # ------------------------------------------------------------- costruzione
    def build(self) -> None:
        r, gs, team = self.rect, self.gs, self.team
        self.widgets = []
        s = self._s()
        if self._x() is None:
            self.scelta, self.banco = None, True
        self.mio = ruoli.decide(gs, "invenzioni") and not IN.fa_da_solo(gs, team)
        sx = self.riq3d = pygame.Rect(r.x, r.y, int(r.w * .58), ALTO_3D)
        dx = self.riq_dx = pygame.Rect(sx.right + 12, r.y, r.right - sx.right - 12, ALTO_3D)
        auto = Toggle((dx.x + 16, dx.bottom - 38, dx.w - 32, 28), "Ci pensa il reparto",
                      IN.fa_da_solo(gs, team), self._auto)
        auto.enabled = not team.auto_dev and not ruoli.solo_proprietario(gs)
        self.widgets.append(auto)
        # --- le nostre
        self.righe = []
        y = dx.y + 40
        for x in s["idee"]:
            q = pygame.Rect(dx.x + 10, y, dx.w - 20, 40)
            self.righe.append((x, q))
            self._bottone(q, "", lambda i=x["id"]: self._scegli(i), "invisible").libero = True
            y += 44
        self._comandi_idea(dx)
        # --- il banco
        y = sx.bottom + 12
        q = self.riq_banco = pygame.Rect(r.x, y, r.w, 300)
        n = len(C.CAR_PARTS)
        col = n if q.w >= 1100 else 5
        w = (q.w - 32 - 6 * (col - 1)) / col
        yy = q.y + 62
        for i, k in enumerate(C.CAR_PARTS):
            b = self._bottone((q.x + 16 + (i % col) * (w + 6), yy + (i // col) * 34, w, 29),
                              CORTI[k], lambda k=k: self._pezzo(k), "tab", self.part == k)
            b.enabled = not development.standard(gs, k)
        yy += 34 * -(-n // col) + 26
        self.y_principi = yy - 20
        for i, k in enumerate(IN.PRINCIPI):
            self._bottone((q.x + 16 + (i % 5) * ((q.w - 32 - 24) / 5 + 6), yy + (i // 5) * 34,
                           (q.w - 32 - 24) / 5, 29), IN.PRINCIPI[k][0],
                          lambda k=k: self._principio(k), "tab", k in self.pr)
        yy += 34 * 2 + 8
        self.y_bozza = yy
        w = 128
        for i, (k, v) in enumerate(IN.AUDACIA.items()):
            self._bottone((q.right - 16 - (3 - i) * (w + 6) + 6, yy, w, 30), v[0],
                          lambda k=k: self._osa(k), "tab", self.aud == k)
        q.h = yy + 96 - q.y
        pr = sorted(self.pr)
        costo = IN.costo(gs, team, pr, self.part) if pr else 0.0
        ok = bool(pr) and IN.puo_studiare(gs, team, pr, self.part)[0]
        self._bottone((q.right - 16 - 3 * w - 12, yy + 42, 3 * w + 12, 38),
                      f"Falla studiare ({costo:.1f} M$)",
                      self._studia, "primary", attivo=ok and self.mio)
        # --- i tecnici, gli altri
        y = q.bottom + 12
        meta = (r.w - 12) // 2
        self.visti = IN.viste(gs, team)[:6]
        alto = max(172, 50 + 62 * max(1, len(s["proposte"])), 50 + 62 * max(1, len(self.visti)))
        a = self.riq_tecnici = pygame.Rect(r.x, y, meta, alto)
        b = self.riq_altri = pygame.Rect(a.right + 12, y, r.w - meta - 12, alto)
        for i, v in enumerate(s["proposte"]):
            self._bottone((a.right - 16 - 110, a.y + 52 + i * 62, 110, 30), "Al banco",
                          lambda v=v: self._al_banco(v["pr"], v["part"]))
        for i, (t, x) in enumerate(self.visti):
            yy = b.y + 52 + i * 62
            self._bottone((b.right - 16 - 90, yy, 90, 30), "Al banco",
                          lambda x=x: self._al_banco(x["pr"], x["part"]))
            self._bottone((b.right - 16 - 90 - 6 - 90, yy, 90, 30), "Reclamo",
                          lambda t=t, x=x: self._reclamo(t, x), "danger",
                          attivo=self.mio and x["parere"] != "si")
        m = IN.mondo(gs)
        self.fatti = list(reversed(m["storia"]))[:7]
        self.riq_fia = pygame.Rect(r.x, a.bottom + 12, r.w, 130 + 20 * max(1, len(self.fatti)))
        self.content_h = self.riq_fia.bottom - r.y + 8

    def _comandi_idea(self, dx) -> None:
        x = self._x()
        self.y_det = dx.bottom - 176
        if x is None:
            return
        w = (dx.w - 32 - 12) // 3
        y = dx.bottom - 76
        if x["stato"] == "pista":
            self._bottone((dx.x + 16, y, w, 30), "Smonta", lambda: self._fai(IN.spegni),
                          attivo=self.mio)
        else:
            self._bottone((dx.x + 16, y, w, 30), "In macchina", lambda: self._fai(IN.accendi),
                          "primary", attivo=self.mio and x["stato"] == "pronta"
                          and x["parere"] != "no")
        self._bottone((dx.x + 22 + w, y, w, 30), "Parere FIA", lambda: self._fai(IN.chiedi),
                      attivo=self.mio and not x["parere"])
        self._bottone((dx.x + 28 + 2 * w, y, w, 30), "Buttala", lambda: self._fai(IN.butta),
                      "danger", attivo=self.mio)
        if x["stato"] != "pista":
            for i, (k, v) in enumerate(IN.AUDACIA.items()):
                self._bottone((dx.x + 16 + i * (w + 6), y - 34, w, 28), v[0],
                              lambda k=k: self._osa_idea(k), "tab", x["aud"] == k,
                              attivo=self.mio)

    # ------------------------------------------------------------------ azioni
    def _scegli(self, i) -> None:
        self.scelta, self.banco = i, False
        self.build()

    def _pezzo(self, k) -> None:
        self.part, self.banco = k, True
        self.build()

    def _principio(self, k) -> None:
        # due al massimo: il terzo prende il posto del piu' vecchio
        self.pr = [p for p in self.pr if p != k] if k in self.pr else (self.pr + [k])[-2:]
        self.banco = True
        self.build()

    def _osa(self, k) -> None:
        self.aud, self.banco = k, True
        self.build()

    def _al_banco(self, pr, part) -> None:
        self.pr, self.part, self.banco = list(pr), part, True
        self.set_scroll(0)
        self.build()

    def _detto(self, ok, msg) -> None:
        self.app.toast(msg)
        if ok:
            self.gs.push(msg, "tecnico")
        self.build()

    def _studia(self) -> None:
        da = next((t.id for t, x in self.visti
                   if sorted(x["pr"]) == sorted(self.pr) and x["part"] == self.part), "")
        ok, m = IN.studia(self.gs, self.team, sorted(self.pr), self.part, self.aud, da)
        if ok:
            self.scelta, self.banco = self._s()["idee"][-1]["id"], False
        self._detto(ok, m)

    def _fai(self, cosa) -> None:
        x = self._x()
        if x is not None:
            self._detto(*cosa(self.gs, self.team, x))

    def _osa_idea(self, k) -> None:
        x = self._x()
        if x is not None:
            ok, m = IN.cambia_audacia(self.gs, self.team, x, k)
            self.app.toast(m)
            self.build()

    def _reclamo(self, t, x) -> None:
        ok, m = IN.reclama(self.gs, self.team, t, x)
        self.app.toast(m)            # la notizia la scrive gia' la federazione
        self.build()

    def _auto(self, v) -> None:
        self._s()["auto"] = bool(v)
        self.build()

    # ----------------------------------------------------------------- disegno
    def draw(self, surf) -> None:
        self._draw_auto(surf)
        self._draw_nostre(surf, self.riq_dx)
        self._draw_banco(surf, self.riq_banco)
        self._draw_liste(surf)
        self._draw_fia(surf, self.riq_fia)
        super().draw(surf)

    def _draw_auto(self, surf) -> None:
        q, team = self.riq3d, self.team
        disegni = {k: p.disegno for k, p in team.car.parts.items() if p.disegno}
        voci = [(x["id"], x["pr"], x["part"]) for x in self._s()["idee"]
                if x["stato"] == "pista" or x["id"] == self.scelta]
        scelta = self.scelta
        if self.banco and self.pr:
            voci = [v for v in voci if v[2] != self.part] + [(-1, sorted(self.pr), self.part)]
            scelta = -1
        chiave = ("invenzioni", team.id, repr(voci), scelta, repr(sorted(disegni.items())))
        sguardo = dict(officina3d.SGUARDO_MONTATA, lontano=7.9 * max(1.0, min(1.2, (760.0 / max(1, q.w)) ** .5)))
        self._disegna_3d(surf, chiave, lambda: I3.scena(team.id, disegni, voci, scelta, T.ACCENT,
                                                        T.WARN), sguardo)
        x = self._x()
        if self.banco:
            titolo = IN.nome(sorted(self.pr), self.part) if self.pr else "Scegli un principio"
            nota = "Una bozza sul banco"
        else:
            titolo, nota = IN.nome(x["pr"], x["part"]), STATI[x["stato"]].capitalize()
        T.text(surf, titolo, (q.x + 16, q.y + 12), 16, T.WHITE, bold=True, maxw=q.w - 32)
        T.text(surf, nota + ". Le altre che corrono gia' sono in giallo."
               if len(voci) > 1 else nota, (q.x + 16, q.y + 36), 12, T.DIM, maxw=q.w - 32)

    def _draw_nostre(self, surf, q) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        s = self._s()
        T.text(surf, "Le nostre idee", (q.x + 16, q.y + 12), 16, T.WHITE, bold=True)
        n = sum(x["stato"] == "pista" for x in s["idee"])
        T.text(surf, f"{n} su {IN.IN_PISTA} in macchina", (q.right - 16, q.y + 15), 12, T.DIM,
               align="right")
        if not self.righe:
            T.paragraph(surf, "Nessuna, per ora. Parti da quello che portano i tecnici, o mischia "
                              "tu un pezzo e uno o due principi sul banco qui sotto.",
                        (q.x + 16, q.y + 46), 13, T.DIM, q.w - 32)
        for x, riga in self.righe:
            if riga.bottom > self.y_det - 6 and self._x() is not None:
                break
            if x["id"] == self.scelta and not self.banco:
                T.panel(surf, riga, T.PANEL_3, radius=8)
            v, m = IN.attesa(gs, team, x)
            T.text(surf, IN.nome(x["pr"], x["part"]), (riga.x + 8, riga.y + 4), 13, T.TEXT,
                   bold=True, maxw=riga.w - 76)
            stato = (f"in studio, {x['gare']} gare" if x["stato"] == "studio" else
                     f"in macchina, capita al {x['mat'] * 100:.0f}%" if x["stato"] == "pista"
                     else "pronta in magazzino")
            T.text(surf, stato, (riga.x + 8, riga.y + 22), 11, T.DIM, maxw=riga.w - 76)
            T.text(surf, f"{v:+.2f} s", (riga.right - 8, riga.y + 4), 13, T.OK if v > 0 else T.BAD,
                   bold=True, align="right")
            T.text(surf, f"+/- {m:.2f}", (riga.right - 8, riga.y + 22), 11, T.DIM_2, align="right")
        x = self._x()
        if x is not None:
            y = self.y_det
            pygame.draw.line(surf, T.LINE, (q.x + 16, y), (q.right - 16, y))
            che, col = _rischio(IN.rischio(x))
            T.text(surf, f"Rischio {che}", (q.x + 16, y + 8), 13, col, bold=True)
            T.text(surf, PARERI[x["parere"]], (q.right - 16, y + 9), 12, T.DIM, align="right",
                   maxw=q.w - 150)
            occhi = ("la conoscono tutti" if x["visto"] > .8 else "i rivali la stanno studiando"
                     if x["visto"] >= IN.COPIA_DA else "qualcuno ha cominciato a guardarla"
                     if x["visto"] > .25 else "per ora e' un segreto")
            T.text(surf, "Fuori da qui " + occhi + ".", (q.x + 16, y + 28), 12, T.DIM,
                   maxw=q.w - 32)
            if x["stato"] == "pista":
                T.text(surf, IN.AUDACIA[x["aud"]][0] + ": per cambiarla va smontata.",
                       (q.x + 16, y + 50), 12, T.DIM_2, maxw=q.w - 32)

    def _draw_banco(self, surf, q) -> None:
        gs, team = self.gs, self.team
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        T.text(surf, "Il banco delle idee", (q.x + 16, q.y + 10), 16, T.WHITE, bold=True)
        T.text(surf, "Scegli un pezzo e uno o due principi. Gli accostamenti mai visti di solito "
                     "vanno male, e quando vanno bene non ce li ha nessuno.",
               (q.x + 16, q.y + 34), 12, T.DIM, maxw=q.w - 32)
        T.text(surf, "Il principio", (q.x + 16, self.y_principi), 12, T.DIM_2, bold=True)
        x, w, y = q.x + 16, q.w - 32 - 3 * 134 - 14, self.y_bozza
        if not self.pr:
            T.text(surf, "Senza un principio non c'e' un'idea.", (x, y + 6), 13, T.DIM, maxw=w)
            return
        b = self._bozza()
        v, m = IN.attesa(gs, team, b)
        T.text(surf, f"{v:+.2f} s al giro, piu' o meno {m:.2f}", (x, y), 15,
               T.OK if v > 0 else T.BAD, bold=True, maxw=w)
        che, col = _rischio(IN.rischio(b))
        T.text(surf, f"Rischio {che}. " + ("Accostamento mai visto." if
               IN.inedita(b["pr"], self.part) else "Terreno conosciuto."), (x, y + 23), 12, col,
               maxw=w)
        ok, why = IN.puo_studiare(gs, team, b["pr"], self.part)
        testo = why if not ok else (
            f"{IN.PRINCIPI[self.pr[-1]][2]}. Precedente: {IN.PRINCIPI[self.pr[-1]][6]}.")
        righe = T.wrap(testo, 12, w)[:3]
        for i, t in enumerate(righe):
            T.text(surf, t, (x, y + 43 + i * T.line_h(12)), 12, T.DIM if ok else T.WARN, maxw=w)

    def _draw_liste(self, surf) -> None:
        gs, team = self.gs, self.team
        a, b = self.riq_tecnici, self.riq_altri
        for q, t in ((a, "Portate dai tecnici"), (b, "Viste sugli altri")):
            T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
            T.text(surf, t, (q.x + 16, q.y + 12), 16, T.WHITE, bold=True)
        prop = self._s()["proposte"]
        for i, v in enumerate(prop):
            y = a.y + 48 + i * 62
            x = {"pr": v["pr"], "part": v["part"], "aud": "limite",
                 "noto": IN._noto_inizio(team), "anno": gs.season}
            s, m = IN.attesa(gs, team, x)
            w = a.w - 32 - 122
            T.text(surf, IN.nome(v["pr"], v["part"]), (a.x + 16, y), 13, T.TEXT, bold=True, maxw=w)
            T.text(surf, IN.spiega(v["pr"]), (a.x + 16, y + 18), 11, T.DIM, maxw=w)
            T.text(surf, f"{s:+.2f} s, piu' o meno {m:.2f}", (a.x + 16, y + 34), 12,
                   T.OK if s > 0 else T.BAD, maxw=w)
        if not prop:
            T.paragraph(surf, "Per ora niente. Ogni sei o sette gare, e d'inverno, tornano con "
                              "qualcosa di nuovo.", (a.x + 16, a.y + 46), 13, T.DIM, a.w - 32)
        for i, (t, x) in enumerate(self.visti):
            y, w = b.y + 48 + i * 62, b.w - 32 - 198
            for riga in T.wrap(f"{t.short}: {IN.nome(x['pr'], x['part']).lower()}", 13, w)[:2]:
                T.text(surf, riga, (b.x + 16, y), 13, T.TEXT, bold=True, maxw=w)
                y += T.line_h(13)
            q = IN.rischio(x)
            T.text(surf, "Dichiarata regolare" if x["parere"] == "si" else
                   f"Contestabile, rischio {_rischio(q)[0]}", (b.x + 16, y), 12,
                   T.DIM, maxw=w)
        if not self.visti:
            T.paragraph(surf, "Non abbiamo ancora riconosciuto niente di strano. Piu' guardi le "
                              "macchine degli altri, nella pagina Rivali, prima te ne accorgi.",
                        (b.x + 16, b.y + 46), 13, T.DIM, b.w - 32)

    def _draw_fia(self, surf, q) -> None:
        gs = self.gs
        T.panel(surf, q, T.PANEL, radius=10, border=T.LINE)
        x, w = q.x + 16, q.w - 32
        T.text(surf, "La federazione", (x, q.y + 12), 16, T.WHITE, bold=True)
        k = IN.preoccupazione(gs)
        T.text(surf, "Quanto la preoccupa la velocita' delle macchine", (x, q.y + 38), 12, T.DIM,
               maxw=w - 60)
        T.text(surf, f"{k * 100:.0f}%", (q.right - 16, q.y + 38), 12, T.TEXT, bold=True,
               align="right")
        T.bar(surf, (x, q.y + 57, w, 7), k, 1.0, T.OK if k < .5 else T.WARN if k < .8 else T.BAD)
        taglio = IN.stato(gs, self.team)["taglio"]
        T.text(surf, f"Dall'ultimo taglio ci manca ancora il {taglio:.1f}% di carico: lo si "
                     f"ritrova correndo." if taglio else
               "Quando arriva in fondo, d'inverno toglie carico a tutti e si ricomincia.",
               (x, q.y + 72), 12, T.WARN if taglio else T.DIM, maxw=w)
        y = q.y + 100
        if not self.fatti:
            T.text(surf, "Nessun divieto in vigore.", (x, y), 12, T.DIM_2)
        for v in self.fatti:
            T.text(surf, str(v["anno"]), (x, y), 12, T.WARN, bold=True)
            T.text(surf, v["testo"], (x + 48, y), 12, T.TEXT, maxw=w - 50)
            y += 20
