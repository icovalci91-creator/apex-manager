"""La tappa di endurance dal muretto: soste, piloti, ritmo."""
from __future__ import annotations

import pygame

from ...core import wec as WEC
from ...sim import endurance as EN
from .. import fx
from .. import muretto_base as M
from .. import muretto_wec as MW
from .. import theme as T
from ..app import Scene
from ..widgets import Button

# quanti secondi di gara passano in uno dei nostri
SPEEDS = [0, 60, 240, 900, 3600]
SPEED_LABELS = ["II", "1 min/s", "4 min/s", "15 min/s", "1 h/s"]
SALTO = 7200.0
VERSO_LA_SOSTA = 1800.0
# le tappe che corrono su un circuito che il gioco ha gia' disegnato. Le Mans e
# il Fuji non ci sono, e al loro posto il giro si stende in una riga: serve a
# vedere chi e' vicino a chi, non dove sono le curve
SEDI = {"qatar": "lusail", "imola": "imola", "spa": "spa", "saopaulo": "interlagos",
        "cota": "cota", "bahrain": "bahrain"}
AVVISO_S = 420.0            # quanto prima della sosta il muretto chiede cosa fare
COLORI = ((230, 60, 60), (240, 200, 60), (90, 170, 250), (120, 220, 130), (200, 120, 240),
          (250, 150, 70), (120, 220, 220), (220, 220, 230), (180, 140, 100), (150, 160, 180))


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
        # il tempo che corre fino alla prossima sosta: quando ci si arriva si ferma
        self.alla_sosta = False
        self._da_fare = False
        self._com_era = None
        self._chiave = None
        # quello che e' gia' successo, per il nastro in alto
        self.storia = {"stint": [], "neutre": [], "pioggia": []}
        self.vetrina = M.Vetrina()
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
            MW.costruisci_gara(self, w, h)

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
        self.speed_idx, self.salto, self.alla_sosta = i, False, False
        self.build()

    def vai_alla_sosta(self) -> None:
        """Avanti veloce fino a poco prima di fermarsi, poi il tempo si ferma.

        Se la sosta e' gia' li' la si fa con quello che si e' scelto e si va alla
        prossima. Ci si ferma anche prima, se succede qualcosa che cambia i conti.
        """
        self.alla_sosta, self.salto = not self.alla_sosta, False
        self._da_fare = self.sim.autonomia_s(self.noi) < AVVISO_S or self.noi.box_ora
        self._com_era = self._imprevisti()
        self.build()

    def _imprevisti(self) -> tuple:
        v = self.noi
        return (self.sim.neutra == "sc", self.sim.pioggia > 0, v.bandiera == "arancio", v.stato)

    def _arrivati(self) -> bool:
        """Il muretto e' da chiamare adesso?"""
        ora = self._imprevisti()
        # quello che finisce non chiama nessuno: la safety car che rientra, per dire
        nuovo = any(a and not b for a, b in zip(ora[:1] + ora[2:3],
                                                self._com_era[:1] + self._com_era[2:3]))
        if nuovo or ora[1] != self._com_era[1] or ora[3] != self._com_era[3]:
            return True
        self._com_era = ora
        poca = self.sim.autonomia_s(self.noi) < AVVISO_S
        if self._da_fare:
            self._da_fare = poca or self.noi.box_ora
            return False
        return poca and self.sim.resta > AVVISO_S

    def fino_in_fondo(self) -> None:
        self.noi.delegata = True         # chi salta avanti lascia fare al muretto
        self.salto, self.alla_sosta = True, False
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

    def ripara(self, x: bool) -> None:
        self.noi.ripara = x
        self.build()

    def gomme_possibili(self) -> list:
        """Cosa si puo' montare alla prossima sosta: (mescola, scritta, aiuto)."""
        v, sim = self.noi, self.sim
        if sim.pioggia > 0:
            return [("pioggia", "Da pioggia", "Le sole che tengono sul bagnato")]
        if v.treni <= 0:
            return [("usata", "Meno usate", "I treni nuovi sono finiti: si riprende il migliore")]
        return [(m, EN.SLICK[m]["nome"],
                 f"Un treno nuovo: ne restano {v.treni}") for m in sim.mescole]

    def gomma(self, m: str) -> None:
        """La mescola della prossima sosta. Vuota: restano quelle montate."""
        v = self.noi
        v.gomme_nuove = bool(m)
        if m in EN.SLICK:
            v.prossima = m
        self.build()

    def box(self) -> None:
        self.noi.box_ora = not self.noi.box_ora
        self.build()

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.sim is None or self.sim.finita:
            return
        if self.salto:
            passa = SALTO
        else:
            passa = VERSO_LA_SOSTA if self.alla_sosta else SPEEDS[self.speed_idx]
        self.sim.update(passa * dt)
        self._ricorda()
        if self.alla_sosta and self._arrivati():
            self.alla_sosta, self.speed_idx = False, 0
            self._chiave = None
        # i comandi si rifanno quando cambia quello che mostrano, non sempre
        v, sim = self.noi, self.sim
        chiave = (v.stato, v.delegata, v.volante, v.box_ora, v.soste, v.ritmo, v.sale,
                  v.gomme_nuove, v.prossima, v.ripara, v.treni, v.in_box > 0,
                  sim.pioggia > 0, sim.box_aperti)
        if chiave != self._chiave:
            self._chiave = chiave
            self.build()
        if self.sim.finita:
            self._arrivo()

    def _ricorda(self) -> None:
        """Allunga gli stint, le neutralizzazioni e la pioggia fino a adesso."""
        sim, v, st = self.sim, self.noi, self.storia
        if v.stato == "gira":
            if not st["stint"] or st["stint"][-1][2:] != [v.volante, v.soste]:
                st["stint"].append([st["stint"][-1][1] if st["stint"] else 0.0, sim.tempo, v.volante,
                                    v.soste])
            st["stint"][-1][1] = sim.tempo
        for nome, cosa in (("neutre", sim.neutra), ("pioggia", "si" if sim.pioggia > 0 else "")):
            aperta = getattr(self, "_aperta_" + nome, "")
            if cosa and cosa != aperta:
                st[nome].append([sim.tempo, sim.tempo] + ([cosa] if nome == "neutre" else []))
            if cosa:
                st[nome][-1][1] = sim.tempo
            setattr(self, "_aperta_" + nome, cosa)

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
        if self.sim is not None and not self.sim.finita:
            MW.disegna_gara(surf, self, w, h)
        else:
            MW.sfondo(surf, self.sim)
            MW.testata(surf, self, w)
            (self._prima if self.sim is None else self._fine)(surf, w, h)
        super().draw(surf)

    def _gomme_della_tappa(self) -> str:
        ore = float(self.tappa.get("durata_h", 6))
        treni = EN.treni_gara(ore)
        nomi = [EN.SLICK[m]["nome"].lower() for m in EN.porta(self.tappa, self.cl)]
        quali = nomi[0] if len(nomi) == 1 else ", ".join(nomi[:-1]) + " e " + nomi[-1]
        return (f"Slick: {quali}, {treni} treni nuovi in tutto. Escono fredde dai box: il primo "
                "giro si va piano, e di piu' con la dura.")

    def _prima(self, surf, w: int, h: int) -> None:
        sx = pygame.Rect(28, 62, int((w - 72) * 0.5), h - 62 - 84)
        dx = pygame.Rect(sx.right + 16, 62, w - 28 - sx.right - 16, sx.h)
        for r, titolo in ((sx, "LA NOSTRA MACCHINA"), (dx, "GLI AVVERSARI")):
            M.pannello(surf, r, MW.TEMA, titolo)
        eq = WEC.piloti(self.gs, self.team)
        y = sx.y + 42
        T.text(surf, self.team.wec_nome or self.team.short, (sx.x + 18, y), 20, T.TEXT, bold=True)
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

    def _fine(self, surf, w: int, h: int) -> None:
        n = pygame.Rect(28, 56, w - 56, 98)
        self.vetrina.mostra(surf, "nastro", n, lambda s, r: MW.nastro(s, self, r), 1.0)
        r = pygame.Rect(28, 164, int((w - 72) * 0.58), h - 164 - 76)
        MW.classifica(surf, self, r)
        dx = pygame.Rect(r.right + 16, r.y, w - 28 - r.right - 16, r.h)
        M.lastra(surf, dx, MW.TEMA)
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
            T.text(surf, MW.ore(p.guidate_h * 3600), (dx.right - 20, y), 14, T.TEXT, align="right")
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
