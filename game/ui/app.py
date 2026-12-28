"""Loop principale e gestione delle schermate."""
from __future__ import annotations

import asyncio
import sys

import pygame

from .. import config as C
from .. import storage
from . import audio, fx, hd
from . import theme as T

IS_WEB = sys.platform == "emscripten"


class Scene:
    def __init__(self, app):
        self.app = app
        self.widgets: list = []

    def enter(self) -> None:
        pass

    def leave(self) -> None:
        pass

    def handle(self, ev) -> None:
        for w in self.widgets:
            if w.handle(ev):
                return

    def update(self, dt: float) -> None:
        for w in self.widgets:
            w.update(dt)

    def draw(self, surf) -> None:
        for w in self.widgets:
            w.draw(surf)

    def riposa(self) -> bool:
        """La schermata sta ferma finche' non la si tocca? Le pagine si', una
        gara no. Chi risponde si' si ridisegna piu' di rado quando nessuno
        muove il mouse: e' quello che scalda un portatile per niente."""
        return False


# Dopo quanto tempo senza mouse ne' tastiera una pagina rallenta, e a che ritmo
RIPOSO_DOPO = 1.5
RIPOSO_ATTESA = 50               # millisecondi fra un fotogramma e l'altro


def _web_viewport_size() -> tuple | None:
    """Quanto spazio c'e' davvero nella pagina che ospita il canvas.

    La build si fa con una misura di riferimento (1600x900 di norma), ma
    quella e' solo il punto di partenza del pacchetto: un iPad in orizzontale
    e' largo circa 1180 punti, non 1600, e un canvas piu' grande viene scalato
    dal browser - sfocato, e disallineato rispetto a dove il dito tocca
    davvero lo schermo. Si chiede al browser quanto spazio c'e' per aprire il
    canvas a quella misura, non a quella scritta nel pacchetto. None se non si
    riesce a chiederlo (fuori dal browser, o il pygame di questa build non
    espone il ponte verso il JavaScript della pagina).
    """
    try:
        import platform          # iniettato da pygbag, non la stdlib
        w = int(platform.window.innerWidth)
        h = int(platform.window.innerHeight)
    except Exception:
        return None
    if w <= 0 or h <= 0:
        return None
    return w, h


def _window_size() -> tuple:
    """La finestra piu' grande che ci sta davvero sullo schermo.

    La misura di riferimento e' 1600x900, ma un portatile a 1920x1080 con lo
    scaling di Windows al 125% ha un desktop da 1536x864: aprire piu' grandi
    del desktop taglia fuori il bordo destro e il fondo, e il gioco sembra
    disallineato quando invece e' solo fuori dallo schermo. Si lascia anche il
    posto per la barra del titolo e per quella delle applicazioni.
    """
    if IS_WEB:
        vp = _web_viewport_size()
        if vp is None:
            return C.SCREEN_W, C.SCREEN_H
        return (max(C.MIN_SCREEN_W, min(C.SCREEN_W, vp[0])),
                max(C.MIN_SCREEN_H, min(C.SCREEN_H, vp[1])))
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except Exception:
        return C.SCREEN_W, C.SCREEN_H
    return (max(C.MIN_SCREEN_W, min(C.SCREEN_W, dw - 16)),
            max(C.MIN_SCREEN_H, min(C.SCREEN_H, dh - 72)))


class App:
    def __init__(self):
        audio.prepara()
        hd.carica()
        hd.dpi_windows()
        pygame.init()
        hd.installa()
        pygame.display.set_caption(f"{C.GAME_TITLE} {C.GAME_VERSION}")
        # anche nel browser il canvas puo' cambiare misura - un iPad che gira
        # da orizzontale a verticale, o la pagina che ridimensiona la finestra
        # - e RESIZABLE e' quello che permette al ciclo qui sotto di
        # accorgersene e riaprire il canvas alla misura giusta invece di
        # restare fermo a quella con cui si e' avviato
        self.display = None
        if IS_WEB:
            self.screen = pygame.display.set_mode(_window_size(), pygame.RESIZABLE)
        else:
            self.apri_finestra()
        self._splash()
        self.clock = pygame.time.Clock()
        self.running = True
        self.scenes: list = []
        self.gs = None
        self.weekend = None         # weekend di gara aperto, se ce n'e' uno
        self.editor = False         # editor di gioco: si accende dal menu
        self.toast_text = ""
        self.toast_t = 0.0
        self.passaggio = None
        # il suono si prepara mentre si guarda il menu
        audio.avvia()

    # ---------------------------------------------------- l'alta definizione
    def _desktop(self) -> tuple:
        try:
            return pygame.display.get_desktop_sizes()[0]
        except Exception:
            return (C.SCREEN_W, C.SCREEN_H)

    def apri_finestra(self, fisica: tuple | None = None) -> None:
        """Apre (o riapre) la finestra alla risoluzione vera dello schermo, e
        sopra la tela ad alta definizione con la sua scala.

        Senza una misura chiesta, la finestra prende quasi tutto lo schermo -
        lascia il posto per la barra del titolo e per quella delle
        applicazioni - o tutto, a schermo intero."""
        dw, dh = self._desktop()
        intero = bool(hd.IMPOSTAZIONI.get("schermo_intero"))
        if intero:
            self.display = pygame.display.set_mode((dw, dh), pygame.FULLSCREEN)
        else:
            if fisica is None:
                sis = hd.scala_sistema()
                fisica = (dw - int(16 * sis), dh - int(72 * sis))
            self.display = pygame.display.set_mode(fisica, pygame.RESIZABLE)
        self._nuova_tela()

    def _nuova_tela(self) -> None:
        fw, fh = self.display.get_size()
        scala = hd.scala_per((fw, fh))
        logica = (max(C.MIN_SCREEN_W, int(fw / scala)), max(C.MIN_SCREEN_H, int(fh / scala)))
        self.screen = hd.Tela(logica, scala)
        hd._TELA_ATTUALE[0] = self.screen

    def cambia_video(self, **valori) -> None:
        """Scala dell'interfaccia o schermo intero, dalle impostazioni."""
        intero_prima = bool(hd.IMPOSTAZIONI.get("schermo_intero"))
        hd.IMPOSTAZIONI.update(valori)
        hd.salva()
        if IS_WEB:
            return
        if bool(hd.IMPOSTAZIONI.get("schermo_intero")) != intero_prima:
            self.apri_finestra()
        else:
            self._nuova_tela()
        for sc in self.scenes:
            if hasattr(sc, "on_resize"):
                sc.on_resize()
            elif hasattr(sc, "build"):
                sc.build()

    def _presenta(self) -> None:
        """La tela sullo schermo vero."""
        if getattr(self, "display", None) is not None:
            pygame.Surface.blit(self.display, self.screen, (0, 0))
        pygame.display.flip()

    def _splash(self) -> None:
        """Dipinge subito qualcosa, appena lo schermo esiste.

        Serve da segnale: se questa scritta compare, Python sta girando e la
        canvas riceve i disegni: qualunque problema successivo e' nel gioco,
        non nell'avvio della pagina.
        """
        try:
            T.sfondo(self.screen)
            T.text(self.screen, f"{C.GAME_TITLE} - caricamento...",
                   (self.screen.get_width() // 2, self.screen.get_height() // 2 - 20),
                   32, T.TEXT, bold=True, align="center")
            pygame.display.flip()
        except Exception:
            pass

    # ------------------------------------------------------------- schermate
    @property
    def scene(self) -> Scene | None:
        return self.scenes[-1] if self.scenes else None

    def _passaggio(self) -> None:
        """Si fotografa quello che c'e' adesso: la nuova schermata ci passera'
        sopra con la lama del colore della squadra."""
        fx.entra()
        if getattr(self, "screen", None) is None or not self.scenes:
            return
        audio.suona("passa", 0.35)
        try:
            self.passaggio = fx.Passaggio(self.screen.copy(), T.squadra_viva())
        except pygame.error:
            self.passaggio = None

    def push(self, scene: Scene) -> None:
        self._passaggio()
        if self.scene:
            self.scene.leave()
        self.scenes.append(scene)
        scene.enter()

    def pop(self) -> None:
        self._passaggio()
        if self.scenes:
            self.scenes.pop().leave()
        if self.scene:
            self.scene.enter()

    def replace(self, scene: Scene) -> None:
        self._passaggio()
        while self.scenes:
            self.scenes.pop().leave()
        self.scenes.append(scene)
        scene.enter()

    def toast(self, msg: str, seconds: float = 3.0) -> None:
        self.toast_text = msg
        self.toast_t = seconds
        audio.suona("avviso", 0.5)
        self._toast_durata = seconds

    def autosalva(self, silenzioso: bool = False) -> None:
        """La carriera si salva da sola. Se non riesce lo si dice, e basta."""
        if self.gs is None:
            return
        fatto = storage.autosalva(self.gs)
        if not fatto:
            self.toast("Il salvataggio automatico non e' riuscito: salva a mano dal menu.")
        elif not silenzioso:
            self.toast("Partita salvata automaticamente.")

    def chiedi_uscita(self) -> None:
        """La croce della finestra. Al menu iniziale si esce e basta; a partita
        aperta si chiede, e chi insiste sulla croce esce lo stesso."""
        from .scenes.menu import MenuScene
        from .scenes.uscita import UscitaScene
        if (self.gs is None or IS_WEB or isinstance(self.scene, UscitaScene)
                or any(isinstance(s, MenuScene) for s in self.scenes)):
            self.running = False
            return
        self.push(UscitaScene(self))

    # ------------------------------------------------------------------ loop
    async def run(self) -> None:
        """Loop di gioco.

        E' asincrono perche' la build web gira dentro il browser: senza cedere
        il controllo a ogni frame la pagina resterebbe congelata.
        """
        ferma = 0.0
        while self.running:
            eventi = []
            if (ferma > RIPOSO_DOPO and not IS_WEB and self.scene is not None
                    and self.scene.riposa() and self.passaggio is None
                    and self.toast_t <= 0):
                # si aspetta un evento invece dell'orologio: al primo movimento
                # del mouse si riparte subito, senza ritardo
                primo = pygame.event.wait(RIPOSO_ATTESA)
                if primo.type != pygame.NOEVENT:
                    eventi.append(primo)
                dt = self.clock.tick() / 1000.0
            else:
                dt = self.clock.tick(C.FPS) / 1000.0
            fx.tick(dt)
            eventi += pygame.event.get()
            ferma = 0.0 if eventi else ferma + dt
            for ev in eventi:
                ev = hd.evento(ev, self.screen if getattr(self, "display", None) is not None
                               else None)
                if ev.type == pygame.QUIT:
                    self.chiedi_uscita()
                elif ev.type == pygame.VIDEORESIZE:
                    if self.display is not None:
                        # la finestra vera cambia, la tela la segue con la
                        # sua scala; sotto la misura minima la tela resta
                        # quella minima e si vede un pezzo meno
                        if not hd.IMPOSTAZIONI.get("schermo_intero"):
                            self.display = pygame.display.set_mode((ev.w, ev.h),
                                                                   pygame.RESIZABLE)
                        self._nuova_tela()
                    else:
                        # sotto una certa misura le schermate non ci stanno
                        # piu': meglio una finestra piu' grande della
                        # richiesta che una in cui i pannelli finiscono uno
                        # sopra l'altro
                        self.screen = pygame.display.set_mode(
                            (max(C.MIN_SCREEN_W, ev.w), max(C.MIN_SCREEN_H, ev.h)),
                            pygame.RESIZABLE)
                    if self.scene and hasattr(self.scene, "on_resize"):
                        self.scene.on_resize()
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11 and not IS_WEB:
                    # F11: schermo intero, o di nuovo in finestra
                    self.cambia_video(
                        schermo_intero=not hd.IMPOSTAZIONI.get("schermo_intero"))
                elif (ev.type == pygame.KEYDOWN and ev.key == pygame.K_m
                      and ev.mod & pygame.KMOD_CTRL):
                    # Ctrl+M: via l'audio, o di nuovo dentro
                    audio.imposta(muto=not audio.IMPOSTAZIONI["muto"])
                    self.toast("Audio spento (Ctrl+M per riaccenderlo)"
                               if audio.IMPOSTAZIONI["muto"] else "Audio acceso")
                elif self.scene:
                    self.scene.handle(ev)
            if self.scene:
                self.scene.update(dt)
                T.sfondo(self.screen)
                self.scene.draw(self.screen)
            passaggio = getattr(self, "passaggio", None)
            if passaggio is not None:
                passaggio.update(dt)
                passaggio.draw(self.screen)
                if passaggio.finito:
                    self.passaggio = None
            if self.toast_t > 0:
                self.toast_t -= dt
                self._draw_toast()
            # la musica e' del menu e delle pagine: in pista si sente la pista
            in_pista = getattr(self.scene, "in_pista", None)
            audio.musica(not (callable(in_pista) and in_pista()))
            audio.aggiorna(dt)
            self._presenta()
            await asyncio.sleep(0)
        pygame.quit()

    def _draw_toast(self) -> None:
        """Il messaggio in basso: sale, resta, e scende via."""
        img = T.render(self.toast_text, 16, T.TEXT, True, per=self.screen)
        w, h = img.get_size()
        sw, sh = self.screen.get_size()
        # entra nei primi due decimi, esce negli ultimi tre
        passato = getattr(self, "_toast_durata", self.toast_t) - self.toast_t
        dentro = fx.esce(min(1.0, passato / 0.22)) * fx.dolce(min(1.0, self.toast_t / 0.3))
        r = pygame.Rect(sw // 2 - w // 2 - 26, sh - 60 - int(22 * dentro), w + 52, h + 22)
        s = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (20, 27, 40, int(236 * dentro)), s.get_rect(), border_radius=r.h // 2)
        pygame.draw.rect(s, (*T.squadra_viva(), int(255 * dentro)), s.get_rect(), 1,
                         border_radius=r.h // 2)
        fx.proietta(self.screen, r, r.h // 2, 16, 6, int(150 * dentro))
        self.screen.blit(s, r.topleft)
        pygame.draw.circle(self.screen, T.squadra_viva(), (r.x + 16, r.centery), 4)
        img.set_alpha(int(255 * dentro))
        self.screen.blit(img, (r.x + 30, r.y + 11))
