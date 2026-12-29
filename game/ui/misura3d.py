"""Il test di velocita' della vista 3D: `ApexManager.exe --misura-3d`.

Mette in fila i quattro livelli di grafica sulla stessa scena pesante - la
partenza di un gran premio nei boschi, con venti macchine e la ripresa che le
insegue - e scrive quanti fotogrammi al secondo fa questa scheda video. Il
risultato finisce in misura3d.txt, nella cartella dei dati del gioco e in
quella da cui lo si lancia, e si apre da solo su Windows.

La vista realistica si adatta da sola alla scheda, disegnando la scena piu' in
piccolo: prima di misurare le si lascia il tempo di farlo, e si scrive a che scala
e' arrivata. In fondo ci sono i pezzi: quanto si risparmia togliendo gli alberi, le
ombre, le macchine, e quanto costa solo riportare l'immagine in memoria.

Si misura il fotogramma intero come lo vive il gioco: scegliere che cosa si
vede, disegnare, e riportare l'immagine in memoria.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

PISTA = "spa"
MISURE = ((1280, 720), (1920, 1080), (2560, 1440))
SECONDI = 3.0               # quanto si insiste su ogni prova

FLUIDO = 28                 # fotogrammi al secondo sotto i quali non si consiglia


def _insegui(geo, frazione: float) -> tuple:
    from . import regia
    lungo = regia.lunghezza(geo)
    (x, y, z), _ = geo.sul_giro(frazione - 12.0 / lungo, 0.0)
    (a, b, c), _ = geo.sul_giro(frazione + 20.0 / lungo, 0.0)
    return (x, y + 2.8, z), (a, b + 0.5, c), 1.0, geo.span * 5 + 4000, 46.0, (0.0, 0.3)


def _prova(v, misura, secondi: float, almeno: int = 6) -> list:
    from . import regia
    from .vista_viva import _Ferma
    lungo = regia.lunghezza(v.geo)
    tempi, inizio, t = [], time.perf_counter(), 0.0
    while time.perf_counter() - inizio < secondi or len(tempi) < almeno:
        f = 0.12 + t * 70.0 / lungo
        v.auto = [((f + k * 14.0 / lungo) % 1.0, (-1.6, 1.4)[k % 2], (190, 20, 30),
                   (240, 240, 240), k % 4) for k in range(20)]
        v.camera = _Ferma(_insegui(v.geo, f))
        a = time.perf_counter()
        v.disegna(misura)
        tempi.append(time.perf_counter() - a)
        v.aggiorna(1 / 60)
        t += 1 / 60
    return sorted(tempi[3:])            # i primi caricano le tele


def _assesta(v, misura) -> None:
    """Aspetta che la vista abbia trovato la sua scala per questa misura."""
    scale = getattr(v, "v", {}).get("scale", ())
    if len(scale) > 1:
        v._riscala(scale[0])
        v._tempi = []
        for _ in scale:
            prima = v.scala
            _prova(v, misura, 0.0, 27)
            if v.scala == prima:
                break


def _pezzi(v, misura, secondi: float) -> list:
    """Quanto pesa ogni pezzo della vista realistica: si rifa' la prova senza."""
    from . import motore_panda, vista_viva
    prima = vista_viva.PASSO_LENTO, vista_viva.PASSO_VELOCE
    vista_viva.PASSO_LENTO, vista_viva.PASSO_VELOCE = 1e9, 0.0      # la scala sta ferma

    def tempo():
        t = _prova(v, misura, secondi)
        return t[len(t) // 2] * 1000
    try:
        tutto = tempo()
        righe = [f"  tutto {tutto:.1f} ms"]
        alberi = v.scena.find_all_matches("**/piante")
        gente = v.scena.find_all_matches("**/gente")
        for nome, nodi in (("alberi", alberi), ("pubblico", gente), ("terreno e palazzi",
                           [v.n_mondo]), ("macchine", [v.n_auto, v.n_vicine])):
            padri = [(n, n.get_parent()) for n in nodi]
            for n, _ in padri:
                n.detach_node()
            righe.append(f"  senza {nome} {tempo():.1f} ms")
            for n, p in padri:
                n.reparent_to(p)
        ombre = v._ombre_del_fotogramma
        v._ombre_del_fotogramma = lambda *a: [c["buffer"].set_active(False) for c in v.cascate]
        righe.append(f"  senza rifare le ombre {tempo():.1f} ms")
        v._ombre_del_fotogramma = ombre
        # solo le passate a tutto schermo, e poi solo l'ultima con la copia
        for nome, spenti in (("solo finitura e copia", ("scena",)),
                             ("solo ultima passata e copia", tuple(list(v.uscite)[:-1]))):
            for k in spenti:
                v.uscite[k][0].set_active(False)
            for c in v.cascate:
                c["buffer"].set_active(False)
            t = []
            for _ in range(12):
                a = time.perf_counter()
                motore_panda.motore().render_frame()
                motore_panda.fotogramma(v.t_fine, misura)
                t.append(time.perf_counter() - a)
            righe.append(f"  {nome} {sorted(t[2:])[5] * 1000:.1f} ms")
        return righe
    finally:
        vista_viva.PASSO_LENTO, vista_viva.PASSO_VELOCE = prima


def _officina(gs) -> list:
    """L'officina: la macchina intera, montata al volo e girata tutta."""
    from . import livree, officina3d, theme as T
    if not officina3d.disponibile():
        return ["Officina: qui il 3D non parte, restano i pannelli"]
    g, team = officina3d.Giostra(), gs.player
    a = time.perf_counter()
    g.prepara("prova", lambda: officina3d.scena_auto(team.id, {}, "floor", True, T.ACCENT),
              livree.disegna(gs, team), (860, 558), officina3d.SGUARDO_AUTO, T.PANEL, T.ACCENT)
    pronta, tempi = time.perf_counter() - a, []
    while g.manca() and not g.guasta:
        prima, a = g.manca(), time.perf_counter()
        g.lavora(0.0, 0.0)
        tempi.append((time.perf_counter() - a) / max(1, prima - g.manca()))
    guasta = g.guasta or not tempi
    g.libera()
    if guasta:
        return ["Officina: il 3D si e' fermato, il motivo sta in diario.txt"]
    tempi.sort()
    return [f"Officina: pronta in {pronta:.1f} s, {tempi[len(tempi) // 2] * 1000:.0f} ms a foto, "
            f"giro intero in {sum(tempi):.1f} s. Poi girare la macchina non costa niente."]


def misura(secondi: float = SECONDI, misure=MISURE, livelli=None, dice=print) -> str:
    """Il rapporto, una riga per livello e per risoluzione."""
    from ..core.state import GameState
    from . import hd, motore_panda, qualita, vista3d
    righe = ["Apex Manager - test di velocita' della vista 3D"]
    if vista3d.motore() != "panda":
        return "\n".join(righe + [f"Panda3D non si accende: {motore_panda.errore() or '-'}"]) + "\n"
    righe.append(f"Scheda video: {motore_panda.scheda()}")
    gs = GameState.new_game("ferrari", True, seed=1)
    track = next(t for t in gs.tracks if t.id == PISTA)
    righe += _officina(gs)
    dice(righe[-1])
    consigliata = "bassa"
    prima, salva = dict(hd.IMPOSTAZIONI), hd.salva
    hd.salva = lambda: None             # le prove non toccano le impostazioni
    try:
        for livello in livelli or qualita.LIVELLI:
            hd.IMPOSTAZIONI["qualita"] = livello
            a = time.perf_counter()
            v = vista3d.crea(track)
            getattr(v, "prepara", lambda: None)()
            nome = {"VistaViva": "realistica", "VistaPanda": "semplice"}.get(
                type(v).__name__, type(v).__name__)
            righe.append(f"{qualita.NOMI[livello]} ({nome}), caricata in "
                         f"{time.perf_counter() - a:.1f} s")
            for m in misure:
                _assesta(v, m)
                tempi = _prova(v, m, secondi)
                meta = tempi[len(tempi) // 2]
                lento = tempi[min(len(tempi) - 1, int(len(tempi) * 0.95))]
                righe.append(f"  {m[0]}x{m[1]}: {1 / meta:6.1f} fotogrammi al secondo "
                             f"({meta * 1000:.1f} ms; i piu' lenti {lento * 1000:.1f} ms"
                             + (f"; scena al {v.scala * 100:.0f}%)" if nome == "realistica"
                                else ")"))
                if m[1] == 1080 and 1 / meta >= FLUIDO:
                    consigliata = livello
                dice(righe[-1])
            if livello == "media" and nome == "realistica":
                righe.append("  I pezzi, a 1280x720:")
                righe += _pezzi(v, (1280, 720), min(1.0, secondi))
            v.rilascia()
    except Exception as ex:
        righe.append(f"ERRORE {type(ex).__name__}: {ex}")
    finally:
        hd.salva = salva
        hd.IMPOSTAZIONI.clear()
        hd.IMPOSTAZIONI.update(prima)
    righe.append(f"Consigliata per questa scheda a schermo intero 1920x1080 (almeno {FLUIDO} "
                 f"fotogrammi al secondo): {qualita.NOMI[consigliata]}")
    righe.append(f"Scelta automatica: {qualita.NOMI[qualita.automatica()]}")
    return "\n".join(righe) + "\n"


def lancia() -> bool:
    """Dal menu: il test gira in un programma a parte, cosi' la partita resta
    dov'e'. Dice se e' partito."""
    import subprocess
    comando = [sys.executable, "--misura-3d"]
    if not getattr(sys, "frozen", False):
        from .. import config as C
        comando.insert(1, str(C.ROOT / "main.py"))
    try:
        subprocess.Popen(comando)
    except OSError:
        return False
    return True


def da_riga_di_comando() -> int:
    import pygame
    from .. import config as C
    pygame.init()
    schermo = pygame.display.set_mode((560, 120))
    pygame.display.set_caption("Apex Manager - test di velocita', circa un minuto")
    schermo.fill((20, 22, 28))
    pygame.display.flip()

    def dice(riga):
        pygame.event.pump()             # se no Windows lo da' per bloccato
        pygame.display.set_caption(riga.strip())
        if sys.stdout is not None:
            print(riga, flush=True)
    testo = misura(dice=dice)
    scritti = []
    for cartella in (Path(C.UTENTE), Path.cwd()):
        try:
            cartella.mkdir(parents=True, exist_ok=True)
            (cartella / "misura3d.txt").write_text(testo, encoding="utf-8")
            scritti.append(cartella / "misura3d.txt")
        except OSError:
            pass
    if scritti and hasattr(os, "startfile"):
        os.startfile(str(scritti[0]))
    return 0 if "ERRORE" not in testo else 1
