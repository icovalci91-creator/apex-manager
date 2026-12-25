"""Il gioco che si gioca da solo, con le dita, per provare la build dell'iPad.

`python main.py --prova-ipad` apre il gioco vero e ci manda i tocchi che farebbe
una persona: carriera nuova, tutte le pagine, uno scorrimento, un nome scritto,
un salvataggio riletto, un weekend fino alla gara. La build di GitHub lo lancia
sull'iPad simulato; con `APEX_COME_IPAD=1` gira anche su un computer.

Le foto e il resoconto vanno nella cartella `prova` accanto ai salvataggi.
L'ultima riga e' `PROVA IPAD: tutto bene` oppure l'errore.
"""
from __future__ import annotations

import asyncio
import os
import time
import traceback

# va deciso prima di importare il resto dell'interfaccia
os.environ["APEX_COME_IPAD"] = "1"

import pygame  # noqa: E402

from .. import config as C  # noqa: E402
from .. import storage  # noqa: E402
from . import dita, hd  # noqa: E402
from .widgets import ScrollList, TextInput  # noqa: E402


class Prova:
    def __init__(self, app):
        self.app = app
        self.dove = C.UTENTE / "prova"
        self.dove.mkdir(parents=True, exist_ok=True)
        self.n = 0
        self.t0 = time.perf_counter()
        self.registro = open(self.dove / "resoconto.txt", "w", encoding="utf-8")

    def scrivi(self, testo: str) -> None:
        riga = f"[{time.perf_counter() - self.t0:6.1f}] {testo}"
        print(riga, flush=True)
        self.registro.write(riga + "\n")
        self.registro.flush()

    async def aspetta(self, secondi: float) -> float:
        """Lascia girare il gioco e dice quanti fotogrammi al secondo ha fatto."""
        t, n = time.perf_counter(), 0
        while time.perf_counter() - t < secondi or n < 3:
            await asyncio.sleep(0)
            n += 1
        return n / (time.perf_counter() - t)

    def _manda(self, tipo, pos, **altro) -> None:
        # le schermate parlano in pixel logici, i tocchi veri arrivano in punti
        k = self.app.screen.S / hd._DENSITA[0]
        pygame.event.post(pygame.event.Event(
            tipo, {"pos": (pos[0] * k, pos[1] * k), "touch": True, **altro}))

    async def tocca(self, pos) -> None:
        self._manda(pygame.MOUSEBUTTONDOWN, pos, button=1)
        await self.aspetta(0.05)
        self._manda(pygame.MOUSEBUTTONUP, pos, button=1)
        await self.aspetta(0.35)

    async def striscia(self, da, a) -> None:
        self._manda(pygame.MOUSEBUTTONDOWN, da, button=1)
        prima = da
        for i in range(1, 11):
            ora = (da[0] + (a[0] - da[0]) * i / 10, da[1] + (a[1] - da[1]) * i / 10)
            k = self.app.screen.S / hd._DENSITA[0]
            self._manda(pygame.MOUSEMOTION, ora, buttons=(1, 0, 0),
                        rel=((ora[0] - prima[0]) * k, (ora[1] - prima[1]) * k))
            prima = ora
            await self.aspetta(0.02)
        self._manda(pygame.MOUSEBUTTONUP, a, button=1)
        await self.aspetta(0.6)

    def cerca(self, *inizi):
        for w, _vista in dita.premibili(self.app.scene):
            nome = str(getattr(w, "label", ""))
            if any(nome.startswith(i) for i in inizi):
                return w
        return None

    async def premi(self, *inizi) -> None:
        w = self.cerca(*inizi)
        if w is None:
            nomi = [str(getattr(w, "label", "?")) for w, _ in dita.premibili(self.app.scene)]
            raise RuntimeError(f"non c'e' nessun pulsante {inizi}: vedo {nomi}")
        await self.tocca(w.rect.center)

    async def foto(self, nome: str) -> None:
        fps = await self.aspetta(0.5)
        self.n += 1
        # in PNG alla misura vera: servono a vedere se le scritte sono nitide
        pygame.image.save(self.app.display, str(self.dove / f"{self.n:02d}-{nome}.png"))
        self.scrivi(f"{nome}: {fps:.0f} fotogrammi al secondo")

    # ------------------------------------------------------------- la partita
    async def gioca(self) -> None:
        app = self.app
        self.scrivi(f"schermo {pygame.Surface.get_size(app.display)}, logico "
                    f"{app.screen.get_size()}, scala {app.screen.S}, densita' {hd._DENSITA[0]}")
        await self.aspetta(1.5)
        await self.foto("menu")
        await self.premi("Nuova carriera")
        await self.foto("scuderie")
        await self.premi("Inizia la carriera")
        await self.aspetta(1.0)
        shell = app.scene
        for i, sezione in enumerate(shell.rail.items):
            r = shell.rail
            r.offset = max(0.0, min(r.max_offset, i * r.row_h - r.body.h / 2))
            await self.tocca((r.body.centerx, r.body.y + i * r.row_h - r.offset + r.row_h / 2))
            if shell.page_id not in [s[0] for s in sezione[3]]:
                raise RuntimeError(f"toccata {sezione[1]}, aperta {shell.page_id}")
            await self.foto(f"pagina-{shell.page_id}")
        await self._scorri(shell)
        await self._scrivi_nome()
        await self._salva(shell)
        await self._weekend(shell)

    async def _scorri(self, shell) -> None:
        for pid in shell.pages:
            shell.go(pid)
            await self.aspetta(0.2)
            for w in shell.pages[pid].widgets:
                if isinstance(w, ScrollList) and w.max_offset > 60:
                    prima = w.selected
                    x, y = w.body.center
                    await self.striscia((x, y + 40), (x, y - 40))
                    if w.offset <= 0 or w.selected != prima:
                        raise RuntimeError(f"la lista di {pid} non scorre col dito")
                    self.scrivi(f"la lista di {pid} scorre: {w.offset:.0f} pixel")
                    return
        raise RuntimeError("nessuna lista da scorrere")

    async def _scrivi_nome(self) -> None:
        app = self.app
        await self.premi("Menu")
        await self.premi("Salva")
        campo = next((w for w, _ in dita.premibili(app.scene) if isinstance(w, TextInput)), None)
        if campo is None:
            self.scrivi("nessun campo di testo nel menu della partita")
        else:
            await self.tocca(campo.rect.center)
            if not campo.focused:
                raise RuntimeError("il campo di testo non si apre toccandolo")
            campo.value = ""
            pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, {"text": "prova iPad"}))
            await self.aspetta(2.5)          # la tastiera ci mette un po' a salire
            if "prova iPad" not in campo.value:
                raise RuntimeError(f"il testo non arriva al campo: {campo.value!r}")
            await self.foto("tastiera")
            campo.blur()
        while app.scene is not app.scenes[0]:
            app.pop()
        await self.aspetta(0.8)

    async def _salva(self, shell) -> None:
        import json
        shell.save()
        shell.salva_di_scorta()
        nomi = storage.list_saves()
        gs = self.app.gs
        nome = f"{gs.player_team}_{gs.season}"
        if nome not in nomi or f"{nome}_automatico" not in nomi:
            raise RuntimeError(f"il salvataggio non c'e': {nomi}")
        from ..core.state import GameState
        letto = GameState.from_dict(storage.read_save(nome)).to_dict()
        if json.dumps(letto, sort_keys=True) != json.dumps(gs.to_dict(), sort_keys=True):
            raise RuntimeError("la partita riletta non e' quella salvata")
        self.scrivi(f"salvata e riletta uguale: {nome}")

    async def _weekend(self, shell) -> None:
        from .scenes.weekend import WeekendScene
        app = self.app
        scena = WeekendScene(app)
        app.push(scena)
        await self.foto("weekend-gomme")
        for _ in range(40):
            if scena.sim is not None and scena.stage == "gara":
                break
            w = self.cerca("Consegna", "Conferma", "Vai al", "Vai in griglia", "Disputa",
                           "Prosegui", "Continua", "Avanti", "Fine", "Chiudi", "Salta", "Simula")
            if w is None:
                nomi = [str(getattr(x, "label", "?")) for x, _ in dita.premibili(scena)]
                raise RuntimeError(f"fermo nel weekend ({scena.stage}): vedo {nomi}")
            self.scrivi(f"weekend {scena.stage}: tocco {w.label!r}")
            await self.tocca(w.rect.center)
            await self.aspetta(0.3)
        else:
            raise RuntimeError(f"la gara non parte: {scena.stage}")
        await self.premi("x4")
        fps = await self.aspetta(8.0)
        self.scrivi(f"gara a x4: {fps:.0f} fotogrammi al secondo")
        await self.foto("gara")


def da_riga_di_comando() -> int:
    from .app import App
    from .scenes.menu import MenuScene

    async def tutto() -> int:
        app = App()
        app.push(MenuScene(app))
        prova = Prova(app)
        giro = asyncio.ensure_future(app.run())
        partita = asyncio.ensure_future(prova.gioca())
        await asyncio.wait({giro, partita}, return_when=asyncio.FIRST_COMPLETED)
        esito = 1
        try:
            if giro.done():
                giro.result()
                raise RuntimeError("il gioco si e' chiuso a meta' prova")
            partita.result()
            prova.scrivi("PROVA IPAD: tutto bene")
            esito = 0
        except Exception:
            try:
                pygame.image.save(app.display, str(prova.dove / "errore.png"))
            except Exception:
                pass
            prova.scrivi(traceback.format_exc())
            prova.scrivi("PROVA IPAD: ROTTA")
        partita.cancel()
        app.running = False
        await asyncio.wait({giro}, timeout=5)
        return esito
    return asyncio.run(tutto())
