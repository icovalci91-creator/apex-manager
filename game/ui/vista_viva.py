"""La vista 3D realistica: luce, boschi, erba, pubblico, riflessi.

Disegna il circuito di `circuito3d` con gli shader di `shader3d`, sempre con
Panda3D fuori schermo. Da fuori si usa come le altre viste (`vista3d.Vista3D`,
`vista_panda.VistaPanda`): stessi attributi, stesso `disegna`. Il plastico
resta quello di prima: quando la mappa lo chiede, si passa la mano a una
VistaPanda tenuta da parte.

La catena, dal primo all'ultimo buffer:

  * tre mappe d'ombra, una dentro l'altra: quella vicina segue la ripresa e si
    rifa' a ogni fotogramma (ci sono le macchine), quella media solo quando ci
    si sposta, quella di tutto il circuito una volta sola;
  * la scena, piu' grande del vero nei livelli alti: i colori sono luce vera,
    senza tetto, e nell'alfa c'e' la distanza dall'occhio (col segno meno
    dove l'asfalto bagnato specchia). Per questo niente multicampione: una
    media fra due distanze non e' una distanza;
  * il buio negli angoli, gli aloni, la copia sfocata per il fuori fuoco;
  * la passata finale, con riflessi, pioggia e resa fotografica, e se la scena
    era alla misura vera un'ultima che ammorbidisce i bordi.

Alberi, erba e pubblico sono istanze. Durante la gara non nasce nessun nodo:
gli elenchi delle istanze si riscrivono solo quando la ripresa si e' spostata
o girata abbastanza da cambiare che cosa si vede.
"""
from __future__ import annotations

import math
import time
import zlib
from array import array

import numpy as np
import pygame

from .. import config as C
from . import (cielo3d, monoposto, monoposto_viva, motore_panda as MP, piante3d, qualita, risorse3d,
               shader3d as S, theme as T, vista3d)
from .circuito3d import BORDO, CARTELLI, Circuito
from .pista3d import CITTADINI
from .vista3d import (ISTANZA, ISTANZE_MAX, _VS_AUTO, _VS_OMBRA_AUTO, _VS_PIENO, _guarda,
                      _inversa, _ortografica, _per)
from .vista_panda import (VistaPanda, _P, _camera, _formato, _m4, _nodo, _quad, _shader,
                          _tela_array, _tela_semplice, _v)

ALZATA_SOLE = math.radians(30.0)
# le piste dove si arriva in fondo col sole basso e dorato, e quella dove si
# parte col sole che tramonta e i fari gia' accesi
DORATE = ("imola", "cota", "interlagos", "portimao", "kyalami", "jarama")
ALZATA_DORATA = math.radians(14.0)
CREPUSCOLO = ("yasmarina",)
GIRO_SOLE = math.radians(62.0)          # rispetto al rettilineo del via
SENZA_ERBA = CITTADINI + ("deserto",)
PIASTRELLA = 10.0                       # metri di lato delle zolle d'erba
# sopra il primo si disegna piu' in piccolo, sotto il secondo piu' in grande: fra
# una scala e l'altra i punti crescono di una volta e mezzo, e i due tempi stanno
# piu' lontani di cosi', se no si andrebbe avanti e indietro
PASSO_LENTO, PASSO_VELOCE = 0.031, 0.017
_SCALE = {}                             # la scala trovata, per livello: vale per ogni pista
SPRUZZI = 26                            # nuvolette d'acqua dietro a ogni macchina
# quanto sono alte le montagne all'orizzonte
COLLINE = {"monza": 0.9, "redbullring": 1.8, "deserto": 0.5, "dune": 0.2, "citta": 0.25,
           "aeroporto": 0.25}

_GEO: dict = {}


def geometria(track, piante_max: int) -> Circuito:
    """Il circuito, costruito una volta per partita e per livello."""
    chiave = (track.id, piante_max)
    g = _GEO.get(chiave)
    if g is None or g.track is not track:
        _GEO.clear()
        g = _GEO[chiave] = Circuito(track, piante_max)
    return g


# ------------------------------------------------------------------- tele
def _virgola(img, componenti: int = 3, mip: bool = False, gira: bool = True):
    """Una tela a virgola mobile da un array numpy."""
    P = _P()
    h, w = img.shape[:2]
    t = P.Texture()
    t.setup_2d_texture(w, h, P.Texture.T_float,
                       P.Texture.F_rgb32 if componenti == 3 else P.Texture.F_r32)
    dati = np.ascontiguousarray(img.astype(np.float32)).tobytes()
    if componenti == 3:
        t.set_ram_image_as(dati, "RGB")
    else:
        t.set_ram_image(dati)
    t.set_minfilter(P.SamplerState.FT_linear_mipmap_linear if mip else P.SamplerState.FT_linear)
    t.set_magfilter(P.SamplerState.FT_linear)
    t.set_wrap_u(P.SamplerState.WM_repeat if gira else P.SamplerState.WM_clamp)
    t.set_wrap_v(P.SamplerState.WM_clamp)
    return t


def _tela_erba():
    """Il prato visto da vicino: migliaia di fili dipinti uno sull'altro, che
    si ripetono senza giunte."""
    P = _P()
    lato = 1024
    caso = np.random.default_rng(3)
    tela = pygame.Surface((lato, lato), 0, 24)
    tela.fill((44, 50, 26))
    n = 26000
    x, y = caso.uniform(0, lato, n), caso.uniform(0, lato, n)
    a, lungo = caso.uniform(0, 6.283, n), caso.uniform(14, 44, n)
    luce = np.linspace(0.45, 1.25, n) * caso.uniform(0.75, 1.25, n)
    giallo = caso.random(n)
    for k in range(n):
        g = giallo[k]
        col = [min(255, int(v * luce[k])) for v in (62 + 45 * g, 78 + 22 * g, 30 + 14 * g)]
        dx, dy = math.cos(a[k]) * lungo[k], math.sin(a[k]) * lungo[k]
        for ox in ((0, -lato) if x[k] + dx > lato else (0, lato) if x[k] + dx < 0 else (0,)):
            for oy in ((0, -lato) if y[k] + dy > lato else (0, lato) if y[k] + dy < 0 else (0,)):
                pygame.draw.line(tela, col, (x[k] + ox, y[k] + oy),
                                 (x[k] + dx + ox, y[k] + dy + oy), 2)
    # lo shader si aspetta un prato che in media valga 0.045
    img = (pygame.surfarray.array3d(tela) / 255.0) ** 2.2
    img = np.clip(img * 0.045 / img.mean(), 0, 1) ** (1 / 2.2) * 255
    t = P.Texture()
    t.setup_2d_texture(lato, lato, P.Texture.T_unsigned_byte, P.Texture.F_rgb)
    t.set_ram_image_as(img.astype(np.uint8).tobytes(), "RGB")
    t.set_minfilter(P.SamplerState.FT_linear_mipmap_linear)
    t.set_anisotropic_degree(8)
    return t


def _tela_foglie():
    P = _P()
    t = P.Texture()
    lato = piante3d.LATO
    t.setup_2d_texture_array(lato, lato, 5, P.Texture.T_unsigned_byte, P.Texture.F_rgba)
    t.set_ram_image_as(piante3d.foto(), "RGBA")
    t.set_minfilter(P.SamplerState.FT_linear_mipmap_linear)
    t.set_anisotropic_degree(4)
    return t


def _tela_rumori(dati: bytes, lato: int):
    """Una tela sola che si ripete, con le sue riduzioni."""
    P = _P()
    t = P.Texture()
    t.setup_2d_texture(lato, lato, P.Texture.T_unsigned_byte, P.Texture.F_rgb)
    t.set_ram_image_as(dati, "RGB")
    t.set_minfilter(P.SamplerState.FT_linear_mipmap_linear)
    t.set_magfilter(P.SamplerState.FT_linear)
    return t


def _marchi(track) -> list:
    """Otto sponsor del gioco per i pannelli di questo circuito: i piu' noti,
    in un ordine che dipende dalla pista."""
    import json
    try:
        with open(C.DATA / "sponsors.json", encoding="utf-8") as f:
            voci = json.load(f)["sponsors"]
    except Exception:
        voci = []
    voci = [v for v in voci if v.get("colori")]
    voci.sort(key=lambda v: -v.get("prestige", 0))
    caso = np.random.default_rng(zlib.crc32(track.id.encode()))
    voci = [voci[i] for i in caso.permutation(min(32, len(voci)))[:CARTELLI]]
    fuori = [(v.get("scritta") or v["name"], v["colori"][0], v["colori"][1]) for v in voci]
    while len(fuori) < CARTELLI:
        fuori.append(("APEX", "#C8102E", "#FFFFFF"))
    return fuori


def _tela_cartelli(track):
    w, h = 2048, 224
    pezzi = []
    for testo, fondo, scritta in _marchi(track):
        s = pygame.Surface((w, h), 0, 24)
        s.fill(T.hex_rgb(fondo))
        r = T.render(testo, 150, T.hex_rgb(scritta), bold=True)
        k = min(150 / r.get_height(), 1800 / r.get_width())
        r = pygame.transform.smoothscale(r, (int(r.get_width() * k), int(r.get_height() * k)))
        s.blit(r, r.get_rect(center=(w // 2, h // 2)))
        pezzi.append(pygame.image.tobytes(s, "RGB"))
    return _tela_array(b"".join(pezzi), w, h, len(pezzi), 3)


# ---------------------------------------------------------------- istanze
def _istanziato(nome: str, colonne: list, dati: bytes, per_istanza: list):
    """Un modello da ripetere: il nodo, e l'array delle istanze da riempire."""
    P = _P()
    base, ist = _formato(colonne), _formato(per_istanza, divisore=1)
    tutto = P.GeomVertexFormat()
    tutto.add_array(base)
    tutto.add_array(ist)
    tutto = P.GeomVertexFormat.register_format(tutto)
    elenco = P.GeomVertexArrayData(tutto.get_array(1), P.Geom.UH_dynamic)
    elenco.unclean_set_num_rows(1)
    passo = sum(n for _, n in colonne) * 4
    nodo = _nodo(nome, [base, ist], [dati, elenco], len(dati) // passo)
    nodo.set_two_sided(True)
    nodo.hide()
    return nodo, elenco


class Mondo:
    """Il mondo fermo, tagliato a riquadri: a ogni inquadratura si mandano alla
    scheda solo quelli che si vedono, dal piu' vicino al piu' lontano, cosi' quello
    che resta dietro si scarta prima di dipingerlo. Gli stessi riquadri servono la
    scena e le ombre, ognuna con i suoi accesi."""

    LATO = 220.0

    def __init__(self, vert, formato):
        t = np.asarray(vert, np.float32).reshape(-1, 3, 13)
        m = t[:, :, :3].mean(axis=1)
        i = np.floor(m[:, [0, 2]] / self.LATO).astype(np.int64)
        _, quale = np.unique(i[:, 0] * 100003 + i[:, 1], return_inverse=True)
        t = t[np.argsort(quale, kind="stable")]
        tagli = np.concatenate([[0], np.cumsum(np.bincount(quale))])
        self.geometrie, scatole = [], []
        for a, b in zip(tagli[:-1], tagli[1:]):
            nodo = _nodo("mondo", [formato], [t[a:b].tobytes()], int(b - a) * 3)
            self.geometrie.append(nodo.node().get_geom(0).make_copy())
            p = t[a:b, :, :3].reshape(-1, 3)
            scatole.append((p.min(axis=0), p.max(axis=0)))
        self.scatole = np.array(scatole, np.float32)
        s = self.scatole
        # gli otto spigoli di ogni riquadro
        self.spigoli = np.stack([np.stack([s[:, (k >> asse) & 1, asse] for asse in range(3)]
                                          + [np.ones(len(s), np.float32)], axis=1)
                                 for k in range(8)], axis=1)

    def nodi(self, radice) -> list:
        P = _P()
        fuori = []
        for g in self.geometrie:
            n = P.GeomNode("mondo")
            n.add_geom(g)
            n.set_bounds(P.OmniBoundingVolume())
            n.set_final(True)
            fuori.append([radice.attach_new_node(n), True, None])
        return fuori

    def scegli(self, nodi: list, mvp, occhio=None) -> None:
        """Accende i riquadri dentro all'inquadratura `mvp` (per colonne)."""
        q = self.spigoli @ np.array(mvp, np.float32).reshape(4, 4)
        w = q[..., 3:4]
        fuori = ((q[..., :3] > w).all(axis=1) | (q[..., :3] < -w).all(axis=1)).any(axis=1)
        fascia = None
        if occhio is not None:
            o = np.array(occhio, np.float32)
            d = np.maximum(np.maximum(self.scatole[:, 0] - o, o - self.scatole[:, 1]), 0.0)
            fascia = np.minimum(np.sqrt((d * d).sum(axis=1)) / 60.0, 39.0).astype(int) - 60
        for k, voce in enumerate(nodi):
            n, acceso, ordine = voce
            if fuori[k] == acceso:
                n.hide() if acceso else n.show()
                voce[1] = not acceso
            if fascia is not None and not fuori[k] and ordine != fascia[k]:
                voce[2] = int(fascia[k])
                n.set_bin("fixed", voce[2])


def _riempi(nodo, elenco, dati) -> None:
    n = len(dati)
    if not n:
        nodo.hide()
        return
    elenco.unclean_set_num_rows(n)
    elenco.modify_handle().copy_data_from(np.ascontiguousarray(dati, np.float32).tobytes())
    nodo.set_instance_count(n)
    nodo.show()


PIANTA = [("in_pos", 3), ("in_nor", 3), ("in_uv", 2), ("in_strato", 1), ("in_ao", 1)]
DUE = [("i_a", 4), ("i_b", 4)]
QUADRO = array("f", [-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]).tobytes()


class Bosco:
    """Gli alberi di un circuito dentro a una scena (quella vera o un'ombra):
    un nodo per specie e per livello di dettaglio, scelti per distanza."""

    def __init__(self, radice, piante, shader, leggeri: bool = False):
        self.specie = []
        for k, livelli in enumerate(piante3d.modelli(leggeri)):
            q = piante[piante[:, 7] == k]
            if not len(q):
                continue
            ist = np.column_stack([q[:, :7], np.zeros(len(q), np.float32)])
            nodi = []
            for m in livelli:
                nodo, elenco = _istanziato("piante", PIANTA, m.tobytes(), DUE)
                nodo.reparent_to(radice)
                nodo.set_shader(shader)
                nodo.set_bin("fixed", 15 + len(nodi))       # prima i vicini
                nodi.append((nodo, elenco))
            self.specie.append((ist, nodi))
        self.caso = [np.random.default_rng(k).random(len(ist)) for k, (ist, _) in
                     enumerate(self.specie)]

    def scegli(self, centro, limiti, massimo: float = 1e9, avanti=None,
               rada: float = 0.0) -> None:
        """`limiti`: a che distanza si passa al livello dopo; `avanti`: la
        direzione in cui si guarda e il coseno dell'angolo, per saltare gli
        alberi alle spalle; `rada`: oltre questa distanza se ne tiene uno su
        due, un poco piu' largo (0: tutti)."""
        for (ist, nodi), caso in zip(self.specie, self.caso):
            dx, dz = ist[:, 0] - centro[0], ist[:, 2] - centro[2]
            d = np.sqrt(dx * dx + dz * dz)
            buoni = d < massimo
            if avanti is not None:
                (fx, fz), cosm = avanti
                buoni &= (dx * fx + dz * fz > d * cosm) | (d < 45.0)
            if rada:
                lontani = d > rada
                buoni &= ~lontani | (caso < 0.5)
                if lontani.any():
                    ist = ist.copy()
                    ist[lontani, 3] *= 1.3
            livello = np.digitize(d, limiti)
            for k, (nodo, elenco) in enumerate(nodi):
                _riempi(nodo, elenco, ist[buoni & (livello == k)])


class _Ferma:
    """Una ripresa gia' decisa, da dare a chi ne chiede una."""

    def __init__(self, ripresa):
        self.ripresa = ripresa

    def inquadra(self, geo, aspetto):
        return self.ripresa


# ------------------------------------------------------------------ vista
class VistaViva(VistaPanda):
    """Una pista realistica, pronta da disegnare."""

    def __init__(self, track, tipo: str = "f1"):
        if not MP.disponibile():
            raise RuntimeError(f"Panda3D non disponibile: {MP.errore()}")
        self.livello = qualita.livello()
        self.q = dict(qualita.attuale())
        self.v = dict(self.q["viva"])
        self.versione_qualita = qualita.VERSIONE[0]
        self.track, self.tipo = track, tipo
        # finche' si guarda il plastico basta la pista di prima: boschi, erba e
        # pubblico si costruiscono la prima volta che servono (`prepara`)
        self.geo = vista3d.geometria(track, self.q.get("dettaglio"))
        self.pronta = False
        self.plastico = False
        self.tavola = None
        self.auto = []
        self.scala_auto = 1.0
        self.spostamento = 0.0
        self.tex_livree = None
        self.elicottero = vista3d.Elicottero()
        self.camera = None
        self.replay = 0.0
        self.misura = self.misura_logica = self.mvp = None
        self.nuvole = self.bagnato = self.tempo = 0.0
        self.uscite = {}
        self._modello = None            # la VistaPanda del plastico
        self._tele_livree = []
        self._cieli = {}
        self._cielo_nome = None
        self._prima = {}                # dov'erano le macchine: per gli spruzzi
        self._zolle = {}
        self._visto = None              # da dove si sono scelti alberi ed erba
        self._tempi = []
        self.scala = _SCALE.get(self.livello, self.v["scale"][0])
        self.scena, self.cascate, self.quadri = None, [], {}

    def prepara(self) -> None:
        """Costruisce il circuito realistico e lo porta sulla scheda video."""
        if self.pronta:
            return
        P, track = _P(), self.track
        self.geo = g = geometria(track, self.v["piante"])
        # il sole sta sempre di fianco al rettilineo, che cosi' ha le ombre
        # delle tribune di traverso
        az = math.atan2(g.F[0][0], -g.F[0][2]) + GIRO_SOLE
        self.azimut = az
        self.dorata = track.id in DORATE
        alzata = ALZATA_DORATA if self.dorata else ALZATA_SOLE
        c = math.cos(alzata)
        self.sole = (c * math.sin(az), math.sin(alzata), -c * math.cos(az))

        dist, self.riquadro = g.distanze()
        self.t_dist = _virgola(dist, 1, gira=False)
        self.t_foglie = _tela_foglie()
        self.t_cartelli = _tela_cartelli(track)
        self.t_erba = _tela_erba()
        self.tex_vuota = _tela_array(b"\xff\xff\xff", 1, 1, 1, 3, mip=False)

        self.scena = P.NodePath("scena")
        self._nodi_scena()
        self._nodi_ombre()
        self.pronta = True

    # ------------------------------------------------------------ i nodi
    def _sh(self, vs: str, fs: str):
        if self.v.get("leggera"):
            vs, fs = S.leggera(vs), S.leggera(fs)
        s = _shader(vs, fs)
        self._shader_usati = getattr(self, "_shader_usati", [])
        self._shader_usati.append(s)
        return s

    def _controlla_shader(self) -> None:
        """Una scheda che rifiuta uno shader non ferma Panda3D: disegna nero.
        Meglio saperlo al primo fotogramma, e tornare alla vista di prima."""
        rotti = sum(1 for s in self._shader_usati if s.get_error_flag())
        self._shader_usati = []
        if rotti:
            raise RuntimeError(f"la scheda video ha rifiutato {rotti} shader")

    def _trasparente(self, n, ordine: int) -> None:
        """Si mescola a quello che c'e' dietro, senza toccare la distanza che
        sta nell'alfa."""
        P = _P()
        n.set_transparency(P.TransparencyAttrib.M_alpha)
        n.set_depth_write(False)
        n.set_bin("fixed", ordine)
        n.set_two_sided(True)
        n.set_attrib(P.ColorWriteAttrib.make(7))

    def _nodi_scena(self) -> None:
        P, g = _P(), self.geo
        self.n_cielo = n = _quad("cielo")
        n.reparent_to(self.scena)
        n.set_shader(self._sh(_VS_PIENO, S.FS_CIELO))
        n.set_bin("background", 0)
        n.set_depth_test(False)
        n.set_depth_write(False)
        senza_boschi = g.bioma in SENZA_ERBA or g.bioma == "dune"
        n.set_shader_inputs(colline=COLLINE.get(g.track.id, COLLINE.get(g.bioma, 0.45)),
                            bosco=0.0 if senza_boschi else 1.0)

        fmt = _formato([("in_pos", 3), ("in_nor", 3), ("in_col", 3), ("in_glow", 1),
                        ("in_mat", 1), ("in_par", 1), ("in_aux", 1)])
        self.mondo = Mondo(np.frombuffer(g.vert.tobytes(), np.float32), fmt)
        self.n_mondo = n = self.scena.attach_new_node("mondo")
        n.set_shader(self._sh(S.VS_MONDO, S.FS_MONDO))
        n.set_two_sided(True)
        n.set_bin("fixed", 10)
        self.riquadri = self.mondo.nodi(n)
        self._materiali(n)
        if self.v.get("leggera"):
            self.scena.set_shader_input("rumori_tex", _tela_rumori(S.rumori(), 1024))

        self.n_rete = None
        if len(g.rete):
            self.n_rete = n = _nodo("rete", [fmt], [g.rete.tobytes()], len(g.rete) // 13)
            n.reparent_to(self.scena)
            n.set_shader(self._sh(S.VS_MONDO, S.FS_RETE))
            self._trasparente(n, 40)

        # le macchine: l'elenco intero per le ombre e le macchie, e due per la
        # scena - le piu' vicine col modello bello, le altre con quello leggero
        self.forma = monoposto_viva.mesh(self.tipo, 0)
        vernice = self._sh(_VS_AUTO, S.FS_AUTO)
        self.n_auto = self._nodo_auto(self.scena, vernice, suo=0)
        self.n_vicine = self._nodo_auto(
            self.scena, vernice, monoposto_viva.mesh(self.tipo, 1 if self.v.get("leggera") else 2), 1)
        self.e_auto, self.e_vicine = self.elenchi_auto
        self.n_macchie = _nodo("macchie", [_formato([("in_q", 2)]), self._fmt_auto()],
                               [QUADRO, self.istanze], 6)
        self.n_macchie.reparent_to(self.scena)
        self.n_macchie.set_shader(self._sh(_VS_OMBRA_AUTO, S.FS_MACCHIA))
        self.n_macchie.set_shader_inputs(sole_xz=_v((0, 0, 0)), scala=1.0)
        self._trasparente(self.n_macchie, 11)

        piante = np.array(g.piante, np.float32).reshape(-1, 8)
        self.bosco = Bosco(self.scena, piante, self._sh(S.VS_PIANTA, S.FS_PIANTA),
                           bool(self.v.get("leggera")))
        self.scena.set_shader_input("foglie", self.t_foglie)
        self.piante = piante

        if g.gente:
            gente = np.array(g.gente, np.float32)
            n, elenco = _istanziato("gente", [("in_q", 2)], QUADRO,
                                    [("i_pos", 3), ("i_dir", 2), ("i_caso", 2), ("i_g", 1),
                                     ("i_col", 3)])
            n.reparent_to(self.scena)
            n.set_shader(self._sh(S.VS_GENTE, S.FS_GENTE))
            n.set_bin("fixed", 20)
            _riempi(n, elenco, gente)

        self.n_erba = None
        if self.v["erba"] and g.bioma not in SENZA_ERBA:
            filo = piante3d.filo_d_erba()
            self.n_erba, self.e_erba = _istanziato(
                "erba", [("in_pos", 3), ("in_nor", 3)], filo.tobytes(), DUE)
            self.n_erba.reparent_to(self.scena)
            self.n_erba.set_shader(self._sh(S.VS_ERBA, S.FS_ERBA))
            self.n_erba.set_bin("fixed", 13)

        self.n_fumo, self.e_fumo = _istanziato("fumo", [("in_q", 2)], QUADRO, DUE)
        self.n_fumo.reparent_to(self.scena)
        self.n_fumo.set_shader(self._sh(S.VS_FUMO, S.FS_FUMO))
        self._trasparente(self.n_fumo, 45)

    def _fmt_auto(self):
        return _formato([("i_pos", 3), ("i_fwd", 3), ("i_col", 3), ("i_col2", 3), ("i_stile", 1),
                         ("i_gomma", 3), ("i_livrea", 1), ("i_extra", 3)], divisore=1)

    def _nodo_auto(self, radice, shader, forma=None, suo: int = -1):
        """Un gruppo di macchine: nella scena ognuno ha il suo elenco (`suo`),
        nelle ombre - tutte, col modello leggero - ce n'e' uno solo in comune."""
        P = _P()
        forma = forma if forma is not None else self.forma
        base, ist = _formato([("in_pos", 3), ("in_nor", 3), ("in_parte", 1)]), self._fmt_auto()
        if not hasattr(self, "istanze"):
            tutto = P.GeomVertexFormat()
            tutto.add_array(base)
            tutto.add_array(ist)
            tutto = P.GeomVertexFormat.register_format(tutto)

            def elenco():
                e = P.GeomVertexArrayData(tutto.get_array(1), P.Geom.UH_dynamic)
                e.unclean_set_num_rows(ISTANZE_MAX)
                return e
            self.istanze, self.elenchi_auto = elenco(), [elenco(), elenco()]
            self.nodi_auto = []
        quale = self.istanze if suo < 0 else self.elenchi_auto[suo]
        n = _nodo("auto", [base, ist], [forma.tobytes(), quale], len(forma) // 7)
        n.reparent_to(radice)
        n.set_shader(shader)
        n.set_two_sided(True)
        n.set_bin("fixed", 12)
        n.set_shader_inputs(scala=1.0, ruote=_v(monoposto.ruote(self.tipo)))
        n.hide()
        if suo < 0:
            self.nodi_auto.append(n)
        return n

    def _dividi_auto(self, dati, occhio, verso) -> None:
        """Le macchine piu' vicine alla ripresa, fra quelle che ha davanti, si
        disegnano col modello bello; le altre con quello leggero."""
        via = dati[:, :3] - np.array(occhio, np.float32)
        lontane = np.linalg.norm(via, axis=1)
        lontane[via @ np.array(verso, np.float32) < -6.0] = 1e9
        ordine = np.argsort(lontane)
        n = int(self.v.get("vicine", 6))
        for nodo, elenco, quali in ((self.n_vicine, self.e_vicine, ordine[:n]),
                                    (self.n_auto, self.e_auto, ordine[n:])):
            if not len(quali):
                nodo.hide()
                continue
            pieno = np.zeros((ISTANZE_MAX, ISTANZA), np.float32)
            pieno[:len(quali)] = dati[quali]
            elenco.modify_handle().copy_data_from(pieno.tobytes())
            nodo.show()
            nodo.set_instance_count(len(quali))

    def _materiali(self, n) -> None:
        """Le foto di asfalto, prato, ghiaia sul nodo del mondo."""
        P, g = _P(), self.geo
        d = None
        try:
            d = risorse3d.dati_materiali(int(self.q["texture"]))
        except Exception:
            pass
        medie, metri, ci_sono = P.PTA_LVecBase3f(), P.PTA_float(), P.PTA_float()
        for i in range(6):
            medie.push_back(P.LVecBase3f(*d["medie"][i]) if d else P.LVecBase3f(0.5, 0.5, 0.5))
            metri.push_back(float(d["metri"][i]) if d else 3.0)
            ci_sono.push_back(1.0 if d and d["presenti"][i] else 0.0)
        if d:
            lato, k = d["lato"], d["strati"]
            tele = [_tela_array(d["colore"], lato, lato, k, 3),
                    _tela_array(d["normale"], lato, lato, k, 3),
                    _tela_array(d["ruvidita"], lato, lato, k, 1)]
        else:
            grigia = _tela_array(b"\x80\x80\x80" * 6, 1, 1, 6, 3, mip=False)
            tele = [grigia, grigia, _tela_array(b"\xc8" * 6, 1, 1, 6, 1, mip=False)]
        n.set_shader_inputs(mat_col=tele[0], mat_nor=tele[1], mat_rug=tele[2], mat_media=medie,
                            mat_metri=metri, mat_c=ci_sono, con_foto=1.0 if d else 0.0,
                            cart_tex=self.t_cartelli, erba_tex=self.t_erba,
                            stile=P.PTA_int([2 if g.bioma == "dune" else 0]),
                            riva=1.0 if g.acqua else 0.0)

    # ------------------------------------------------------------- ombre
    def _nodi_ombre(self) -> None:
        P = _P()
        self.cascate = []
        vuoto = self._sh(S.VS_OMBRA, S.FS_VUOTO)
        auto = self._sh(_VS_AUTO, S.FS_VUOTO)
        pianta = self._sh(S.VS_PIANTA, S.FS_PIANTA_OMBRA)
        for k in range(3):
            # la prima si ridisegna a ogni fotogramma e copre pochi metri: alle
            # schede integrate la si da' grande la meta'
            lato = int(self.v["ombre"]) // (2 if k == 0 and self.v.get("leggera") else 1)
            radice = P.NodePath(f"ombre{k}")
            radice.set_shader_inputs(foglie=self.t_foglie, tempo=0.0)
            mondo = radice.attach_new_node("mondo")
            mondo.set_shader(vuoto)
            mondo.set_two_sided(True)
            riquadri = self.mondo.nodi(mondo)
            if k < 2:
                self._nodo_auto(radice, auto)
            bosco = None if self.geo.notte else Bosco(radice, self.piante, pianta,
                                                             bool(self.v.get("leggera")))
            b, t = MP.buffer(f"ombre{k}", (lato, lato), -10 + k, solo_profondita=True)
            if b is None:
                raise RuntimeError("Panda3D: niente buffer per le ombre")
            t.set_minfilter(P.SamplerState.FT_shadow)
            t.set_magfilter(P.SamplerState.FT_shadow)
            t.set_wrap_u(P.SamplerState.WM_clamp)
            t.set_wrap_v(P.SamplerState.WM_clamp)
            b.set_clear_depth_active(True)
            b.set_clear_depth(1.0)
            b.make_display_region().set_camera(_camera(radice))
            self.cascate.append(dict(radice=radice, bosco=bosco, buffer=b, tex=t, centro=None,
                                     riquadri=riquadri, lato=lato,
                                     raggio=0.0, alberi=None, m=None))

    def _ombre_di(self, k: int, centro, raggio: float) -> None:
        """Punta l'ombra `k` su `centro`: il riquadro si muove a scatti di un
        punto, se no i bordi delle ombre friggono mentre la ripresa cammina."""
        c = self.cascate[k]
        sole = np.array(self.sole)
        s = np.cross(-sole, (0.0, 1.0, 0.0))
        s /= np.linalg.norm(s)
        u = np.cross(s, -sole)
        q = raggio * 2 / c["lato"]
        centro = np.array(centro, float)
        for asse in (s, u):
            t = float(centro @ asse)
            centro += asse * (round(t / q) * q - t)
        prof = max(raggio * 2.0, 250.0)
        c["m"] = m = _per(_ortografica(raggio, 1.0, prof * 2.0),
                          _guarda(tuple(centro + sole * prof), tuple(centro)))
        c["radice"].set_shader_input("mvp", _m4(m))
        self.mondo.scegli(c["riquadri"], m)
        if c["bosco"] is not None:
            a = c["alberi"]
            if a is None or a[1] != raggio or math.dist(a[0], centro) > 10.0:
                c["alberi"] = (tuple(centro), raggio)
                # chi sta fuori dal riquadro ci puo' buttare dentro l'ombra
                limiti = ((50.0, 160.0, 500.0), (0.0, 200.0, 600.0), (0.0, 0.0, 700.0))[k]
                if self.v.get("leggera"):
                    limiti = ((40.0, 120.0, 300.0), (20.0, 90.0, 300.0), (0.0, 0.0, 400.0))[k]
                c["bosco"].scegli(centro, limiti, 1e9 if k == 2 else raggio * 1.5 + 45.0)
        c["centro"], c["raggio"] = tuple(centro), raggio

    def _ombre_del_fotogramma(self, occhio, avanti, aspetto: float) -> None:
        g = self.geo
        lontano = math.dist(occhio, self.mira)
        mezza = lontano * math.tan(math.radians(self.fov) / 2)
        r0 = max(26.0, min(200.0, mezza * aspetto * 1.3))
        r1 = max(170.0, min(900.0, r0 * 6.5))
        for k, r in enumerate((r0, r1)):
            if lontano > 40.0:
                ce = np.array(self.mira, float)
            else:
                ce = np.array(occhio, float) + np.array((avanti[0], 0.0, avanti[1])) * r * 0.72
            ce[1] = g.terra(ce[0], ce[2])
            c = self.cascate[k]
            if k == 0:
                # il raggio va a scalini: se cambiasse a ogni fotogramma con lo
                # zoom, i bordi non starebbero mai fermi
                r = 26.0 * 1.25 ** math.ceil(math.log(r / 26.0) / math.log(1.25) - 1e-6)
                self._ombre_di(0, ce, r)
                c["buffer"].set_active(True)
                continue
            fermo = (c["centro"] is not None and abs(c["raggio"] / r - 1) < 0.15
                     and math.dist(c["centro"], ce) < r * 0.12)
            if not fermo:
                self._ombre_di(1, ce, r)
            c["buffer"].set_active(not fermo)
        c = self.cascate[2]
        nuova = c["m"] is None
        if nuova:
            self._ombre_di(2, (g.cx, g.cy, g.cz), min(g.ext * 1.05, 3500.0))
        c["buffer"].set_active(nuova)

    # -------------------------------------------------------------- cielo
    def _aria(self) -> dict:
        """Che luce c'e' adesso, dalle nuvole e dal bagnato."""
        n = max(0.0, min(1.0, float(self.nuvole)))
        w = max(0.0, min(1.0, float(self.bagnato)))
        if self.track.id in CREPUSCOLO and w < 0.3:
            return dict(nome="crepuscolo", sole=(0.05, 0.028, 0.018), foschia=1 / 5000.0,
                        espo=1.0, tono=(1.02, 1.0, 1.0))
        if self.geo.notte:
            return dict(nome="notte", sole=(0.015, 0.018, 0.03),
                        foschia=(1 + w * 3.3) / 6000.0, espo=1.0, tono=(1.0, 1.0, 1.02))
        if n < 0.6:
            k = 1.0 - 0.55 * n / 0.6
            if self.dorata:
                return dict(nome="dorato", sole=(4.1 * k, 2.6 * k, 1.35 * k),
                            foschia=(1 + 0.5 * n / 0.6) / 2800.0, espo=1.22,
                            tono=(1.05, 1.0, 0.93))
            return dict(nome="nuvoloso", sole=(3.4 * k, 2.95 * k, 2.35 * k),
                        foschia=(1 + 0.5 * n / 0.6) / 5200.0, espo=0.98,
                        tono=(1.02, 1.0, 0.97))
        t = (n - 0.6) / 0.4
        s = 0.25 - 0.13 * t
        return dict(nome="coperto", sole=(s, s, s * 1.08), foschia=(1 + 1.8 * w) / 2500.0,
                    espo=0.84, tono=(0.97, 1.0, 1.04))

    def _prendi_cielo(self, nome: str) -> dict:
        if nome not in self._cieli:
            img = None
            if nome == "notte":
                img = cielo3d.notte(1.0 if self.geo.bioma in CITTADINI else 0.5)
            elif nome == "crepuscolo":
                img = cielo3d.crepuscolo(self.azimut)
            elif nome == "dorato":
                img = cielo3d.giorno("nuvoloso", self.azimut, (0.16, 0.14, 0.08), 0.36)
            else:
                suolo = {"nuvoloso": (0.16, 0.17, 0.10), "coperto": (0.10, 0.11, 0.10)}[nome]
                scala = {"nuvoloso": 0.42, "coperto": 0.62}[nome]
                img = cielo3d.giorno(nome, self.azimut, suolo, scala)
            if img is None:
                raise RuntimeError(f"manca la foto del cielo '{nome}'")
            self._cieli[nome] = dict(cielo_tex=_virgola(img, mip=True),
                                     irr_tex=_virgola(cielo3d.diffusa(img)))
        return self._cieli[nome]

    # -------------------------------------------------------------- erba
    def _zolla(self, i: int, j: int):
        """I ciuffi di un quadrato di prato di dieci metri, in ordine sparso:
        da lontano se ne prendono solo i primi."""
        z = self._zolle.get((i, j))
        if z is None:
            caso = np.random.default_rng((i & 0xFFFF) << 16 | (j & 0xFFFF))
            n = int(self.v["densita"] * PIASTRELLA * PIASTRELLA)
            x = (i + caso.random(n)) * PIASTRELLA
            y = (j + caso.random(n)) * PIASTRELLA
            c = self.geo.ciuffi(x, y, caso)
            z = np.column_stack([c, caso.uniform(0, 6.283, len(c)), caso.random(len(c)),
                                 np.zeros((len(c), 2))]).astype(np.float32)
            if len(self._zolle) > 900:
                self._zolle.clear()
            self._zolle[(i, j)] = z
        return z

    def _erba(self, centro, avanti, cosm: float) -> None:
        raggio = float(self.v["erba"])
        r = int(raggio / PIASTRELLA) + 1
        ci, cj = int(math.floor(centro[0] / PIASTRELLA)), int(math.floor(centro[2] / PIASTRELLA))
        scelte = []
        for i in range(ci - r, ci + r + 1):
            for j in range(cj - r, cj + r + 1):
                dx = (i + 0.5) * PIASTRELLA - centro[0]
                dz = (j + 0.5) * PIASTRELLA - centro[2]
                d = math.hypot(dx, dz)
                if d > raggio + 7.0:
                    continue
                if avanti is not None and d > 16.0 and dx * avanti[0] + dz * avanti[1] < d * cosm - 8:
                    continue
                z = self._zolla(i, j)
                quanti = int(len(z) * max(0.22, min(1.0, 1.25 - d / raggio)))
                if quanti:
                    scelte.append(z[:quanti])
        _riempi(self.n_erba, self.e_erba,
                np.concatenate(scelte) if scelte else np.zeros((0, 8), np.float32))

    # ------------------------------------------------- che cosa si vede
    def _scegli_istanze(self, occhio, avanti, aspetto: float) -> None:
        """Alberi ed erba per questa inquadratura; niente, se e' quasi la
        stessa di prima."""
        v = self._visto
        if (v is not None and math.dist(v[0], occhio) < 3.0 and abs(v[2] / self.fov - 1) < 0.1
                and v[1][0] * avanti[0] + v[1][1] * avanti[1] > 0.9986
                and math.dist(v[3], self.mira) < 6.0):
            return
        self._visto = (tuple(occhio), avanti, self.fov, tuple(self.mira))
        mezzo = math.radians(self.fov) / 2
        # il teleobiettivo avvicina: il dettaglio segue lo zoom
        zoom = math.tan(math.radians(22.0)) / math.tan(mezzo)
        largo = math.degrees(math.atan(math.tan(mezzo) * aspetto)) + 9.0
        # guardando in giu' anche quello che sta di lato entra nel quadro
        giu = (occhio[1] - self.mira[1]) / max(1.0, math.dist(occhio, self.mira))
        largo = min(180.0, largo + max(0.0, giu - 0.25) * 160.0)
        cosm = math.cos(math.radians(largo)) if largo < 90.0 else -1.0
        limiti = [x * max(0.6, min(6.0, zoom)) for x in self.v["lod"]]
        self.bosco.scegli(occhio, limiti, avanti=(avanti, cosm),
                          rada=float(self.v.get("rada", 0)) * max(1.0, zoom))
        if self.n_erba is None:
            return
        lontano = math.dist(occhio, self.mira)
        if lontano > 45.0 and self.fov < 26.0 and lontano * math.tan(mezzo) < 40.0:
            centro, verso = self.mira, None         # il tele: l'erba dove si guarda
        elif occhio[1] - self.geo.terra(occhio[0], occhio[2]) < 25.0:
            centro, verso = occhio, avanti
        else:
            self.n_erba.hide()
            return
        self.n_erba.set_shader_inputs(centro=_v(centro), raggio=float(self.v["erba"]))
        self._erba(centro, verso, cosm)

    # ------------------------------------------------------------ spruzzi
    def _spruzzi(self, auto, occhio, dt: float) -> None:
        """L'acqua alzata dalle gomme: una scia di nuvolette che nasce dietro
        alle ruote, sale e si allarga, tanta quanto si va forte."""
        if self.bagnato < 0.3 or not len(auto):
            self.n_fumo.hide()
            self._prima = {}
            return
        occhio = np.array(occhio)
        caso = np.random.default_rng(5)
        c = caso.random((len(auto), SPRUZZI, 5))
        t = (np.arange(SPRUZZI)[None, :] / SPRUZZI + self.tempo * 1.9 + c[..., 0] / SPRUZZI) % 1.0
        forza = np.zeros(len(auto))
        ora = {}
        for k, a in enumerate(auto):
            ora[k] = a[:3].copy()
            p, vecchia = self._prima.get(k), 0.0
            if p is not None:
                p, vecchia = p
            if p is not None and dt > 1e-4:
                v = float(np.linalg.norm(a[:3] - p)) / dt
                v = min(1.0, v / 55.0) if v < 150.0 else vecchia
                forza[k] = vecchia + (v - vecchia) * min(1.0, dt * 4)
            else:
                forza[k] = vecchia
        self._prima = {k: (p, forza[k]) for k, p in ora.items()}
        f = auto[:, None, 3:6]
        lato = np.stack([-auto[:, 5], auto[:, 5] * 0, auto[:, 3]], axis=1)[:, None, :]
        largo = (c[..., 1:2] + c[..., 2:3] - 1.0) * 1.9 * (0.55 + 0.9 * t[..., None])
        q = auto[:, None, :3] - f * (1.9 + t[..., None] * 17.0) + lato * largo
        q[..., 1] += 0.25 + t * 1.7 * c[..., 3] + 0.35 * t
        lontano = np.linalg.norm(auto[:, :3] - occhio, axis=1)
        pieno = np.where(lontano > 20.0, 0.13 if self.geo.notte else 0.30,
                         0.05 if self.geo.notte else 0.11)
        # si nasce trasparenti: se no ogni nuvoletta nuova si accende di colpo
        opaco = (pieno * forza * min(1.0, self.bagnato * 1.25))[:, None] \
            * (1 - t) ** 0.8 * np.minimum(1.0, t * 12.0)
        dati = np.concatenate([q, (0.45 + 1.9 * t)[..., None], c[..., 3:5], opaco[..., None],
                               np.broadcast_to(auto[:, None, 1:2], t.shape + (1,))],
                              axis=2).reshape(-1, 8)
        d = np.linalg.norm(dati[:, :3] - occhio, axis=1)
        dati, d = dati[(d > 3.2) & (dati[:, 6] > 0.004)], d[(d > 3.2) & (dati[:, 6] > 0.004)]
        _riempi(self.n_fumo, self.e_fumo, dati[np.argsort(-d)])

    # ------------------------------------------------------------- buffer
    def _catena(self) -> list:
        return [b for b, _ in self.uscite.values()]

    def _passata(self, nome: str, grande, ordine: int, fs: str, ram: bool = False,
                 virgola: bool = True, **ingressi):
        q = _quad(nome)
        q.set_shader(self._sh(_VS_PIENO, fs))
        q.set_shader_inputs(**ingressi)
        q.set_depth_test(False)
        q.set_depth_write(False)
        b, t = MP.buffer(nome, grande, ordine, virgola=virgola and not ram, profondita=False,
                         ram=ram, elastico=nome in ("fine", "bordi"))
        if b is None:
            raise RuntimeError(f"Panda3D: niente buffer per '{nome}'")
        _tela_semplice(t)
        b.make_display_region().set_camera(_camera(q))
        self.uscite[nome] = (b, t)
        self.quadri[nome] = q
        return t

    def _buffer(self, misura) -> None:
        if self.misura == misura and self.uscite:
            return
        for b in self._catena():
            MP.togli(b)
        self.uscite, self.quadri = {}, {}
        w, h = misura
        interna, uscita = self._misure(misura)
        b, ts = MP.buffer("scena", interna, 0, elastico=True)
        if b is None:
            raise RuntimeError("Panda3D: niente buffer per la scena")
        leggera = bool(self.v.get("leggera"))
        _tela_semplice(ts, leggera)
        b.set_clear_color_active(True)
        b.set_clear_color(_v((0, 0, 0, 1)))
        b.set_clear_depth_active(True)
        b.set_clear_depth(1.0)
        b.make_display_region().set_camera(_camera(self.scena))
        self.uscite["scena"] = (b, ts)
        mezza, piccola = (max(8, w // 2), max(8, h // 2)), (max(4, w // 8), max(4, h // 8))
        passo = (1 / mezza[0], 1 / mezza[1])
        if leggera:
            # gli aloni sono macchie larghe: a un quarto di lato si vedono uguali
            mezza = (max(8, w // 4), max(8, h // 4))
        con_ao = bool(self.v["ao"])
        tao = self._passata("ao", mezza if self.v["ao"] == 1 else misura, 10, S.FS_AO,
                            scena=ts) if con_ao else ts
        t = self._passata("luci", mezza, 11, S.FS_ALONE, scena=ts)
        t = self._passata("alone1x", mezza, 12, S.FS_SFOCA, tex=t, passo=_v((passo[0], 0)))
        t1 = self._passata("alone1y", mezza, 13, S.FS_SFOCA, tex=t, passo=_v((0, passo[1])))
        t = self._passata("alone2x", piccola, 14, S.FS_SFOCA, tex=t1,
                          passo=_v((1.2 / piccola[0], 0)))
        t2 = self._passata("alone2y", piccola, 15, S.FS_SFOCA, tex=t,
                           passo=_v((0, 1.2 / piccola[1])))
        t = self._passata("morbida_x", mezza, 16, S.FS_SFOCA, tex=ts,
                          passo=_v((1.1 * passo[0], 0)))
        tm = self._passata("morbida_y", mezza, 17, S.FS_SFOCA, tex=t,
                           passo=_v((0, 1.1 * passo[1])))
        bordi = self.v["scale"][0] <= 1.5
        t = self._passata("fine", uscita, 30, S.FS_FINE, ram=not bordi, virgola=False, scena=ts,
                          ao=tao, b1=t1, b2=t2, morbida=tm, misura=_v(misura),
                          con_ao=1.0 if con_ao else 0.0)
        if bordi:
            t = self._passata("bordi", uscita, 31, S.FS_BORDI, ram=True, tex=t)
        self.t_fine = t
        self.interna, self.misura = interna, misura

    def _misure(self, misura) -> tuple:
        """Quanto e' grande la scena, e quanto l'immagine finita, per questa
        finestra e con la scala di adesso."""
        w, h = misura
        scale, uscite = self.v["scale"], self.v.get("uscite")
        taglia = min(1.0, math.sqrt(self.v.get("massimo", 1e9) / (w * h)))
        u = taglia * (uscite[scale.index(self.scala)] if uscite else 1.0)
        k = taglia * self.scala
        return ((max(16, int(w * k)), max(16, int(h * k))),
                (max(16, int(w * u)), max(16, int(h * u))) if u < 1.0 else misura)

    def _riscala(self, scala: float) -> None:
        """Disegna la scena piu' in piccolo, o piu' in grande: la passata finale
        la ingrandisce, e scritte e pulsanti non cambiano."""
        self.scala = _SCALE[self.livello] = scala
        if self.uscite and self.misura:
            self.interna, uscita = self._misure(self.misura)
            self.uscite["scena"][0].set_size(*self.interna)
            for nome in ("fine", "bordi"):
                if nome in self.uscite:
                    self.uscite[nome][0].set_size(*uscita)

    def _accendi(self, acceso: bool) -> None:
        for b in self._catena():
            b.set_active(acceso)
        if not acceso:
            for c in self.cascate:
                c["buffer"].set_active(False)

    # ----------------------------------------------------------- plastico
    def carica_livree(self, tele: list) -> None:
        super().carica_livree(tele)
        self._tele_livree = tele
        if self._modello is not None:
            self._modello.tex_livree = self.tex_livree

    def _disegna_plastico(self, misura) -> pygame.Surface:
        """Il plastico lo disegna la vista di prima, con le nostre macchine."""
        self._accendi(False)
        m = self._modello
        if m is None:
            m = self._modello = VistaPanda(self.track, self.tipo)
            m.elicottero = self.elicottero
        for b in m._catena():
            b.set_active(True)
        m.tex_livree = self.tex_livree
        m.plastico, m.camera = True, None
        for k in ("auto", "nuvole", "bagnato", "tempo", "spostamento", "replay"):
            setattr(m, k, getattr(self, k))
        img = m.disegna(misura)
        for b in m._catena():
            b.set_active(False)
        self.mvp, self.scala_auto = m.mvp, m.scala_auto
        if self.misura != misura:
            # la mappa legge `misura` per sapere dove cadono le cose sullo
            # schermo; i buffer della vista vera si rifaranno quando servono
            for b in self._catena():
                MP.togli(b)
            self.uscite, self.quadri = {}, {}
            self.misura = misura
        return img

    # ------------------------------------------------------------ disegno
    def disegna(self, misura) -> pygame.Surface:
        misura = (max(16, int(misura[0])), max(16, int(misura[1])))
        aspetto = misura[0] / misura[1]
        inizio = time.perf_counter()
        ripresa = self.camera.inquadra(self.geo, aspetto) if self.camera is not None else None
        if self.plastico and ripresa is None:
            return self._disegna_plastico(misura)
        self.prepara()
        self._buffer(misura)
        self._accendi(True)
        vera, plastico = self.camera, self.plastico
        self.camera = _Ferma(ripresa) if ripresa is not None else None
        self.plastico = False
        try:
            occhio, mvp, _, fuoco, regia, _ = self._inquadra(misura)
        finally:
            self.camera, self.plastico = vera, plastico
        fx, fz = self.mira[0] - occhio[0], self.mira[2] - occhio[2]
        d = math.hypot(fx, fz) or 1.0
        avanti = (fx / d, fz / d)
        lontano = math.dist(occhio, self.mira)
        dt = self.tempo - getattr(self, "_tempo_prima", self.tempo)
        self._tempo_prima = self.tempo

        # le macchine
        dati = np.array(self._dati_istanze() if self.auto else [], np.float32).reshape(-1, ISTANZA)
        quante = len(dati)
        if quante:
            dati[:, 1] -= 0.015         # le gomme per terra: l'asfalto qui e' piu' basso
            pieno = np.zeros((ISTANZE_MAX, ISTANZA), np.float32)
            pieno[:quante] = dati
            self.istanze.modify_handle().copy_data_from(pieno.tobytes())
            self._dividi_auto(dati, occhio, np.array(self.mira) - np.array(occhio))
        else:
            self.n_auto.hide()
            self.n_vicine.hide()
        for n in self.nodi_auto + [self.n_macchie]:
            n.show() if quante else n.hide()
            n.set_instance_count(max(1, quante))
        for n in (self.n_auto, self.n_vicine):
            n.set_shader_input("livree", self.tex_livree or self.tex_vuota)
        self._spruzzi(dati, occhio, dt)

        self._scegli_istanze(occhio, avanti, aspetto)
        self.mondo.scegli(self.riquadri, mvp, occhio)
        if self.geo.notte and self.cascate[0]["m"] is not None:
            for c in self.cascate:      # sotto i fari niente ombre nette
                c["buffer"].set_active(False)
        else:
            self._ombre_del_fotogramma(occhio, avanti, aspetto)

        a = self._aria()
        # dall'alto si guarda attraverso molta piu' aria: se la foschia
        # restasse quella del bordo pista, il circuito sparirebbe
        foschia = min(a["foschia"], 1.0 / (6.0 * max(1.0, lontano)))
        w = max(0.0, min(1.0, float(self.bagnato)))
        m_mvp, m_inv = _m4(mvp), _m4(_inversa(mvp))
        c = self.cascate
        comuni = dict(sun=_v(self.sole), sun_col=_v(a["sole"]), eye=_v(occhio), bagnato=w,
                      notte=1.0 if self.geo.notte else 0.0, foschia=float(foschia),
                      o0=c[0]["tex"], o1=c[1]["tex"], o2=c[2]["tex"], c0=_m4(c[0]["m"]),
                      c1=_m4(c[1]["m"]), c2=_m4(c[2]["m"]), dist_tex=self.t_dist,
                      dist_box=_v(self.riquadro), inv_vp=m_inv, tempo=float(self.tempo),
                      **self._prendi_cielo(a["nome"]))
        v = np.array(self.mira) - np.array(occhio)
        v = v / max(1e-6, float(np.linalg.norm(v)))
        destra = np.cross(v, (0.0, 1.0, 0.0))
        destra /= max(1e-6, float(np.linalg.norm(destra)))
        self.scena.set_shader_inputs(mvp=m_mvp, secco=1.0 - 0.8 * w, destra=_v(destra),
                                     su=_v(np.cross(destra, v)),
                                     lontano=(400.0 if self.v.get("leggera") else 700.0) * max(1.0, 22.0 / max(4.0, self.fov / 2)),
                                     **comuni)
        self.cascate[0]["radice"].set_shader_input("tempo", float(self.tempo))
        if "ao" in self.quadri:
            self.quadri["ao"].set_shader_inputs(inv_vp=m_inv, vp=m_mvp, eye=_v(occhio))
        # l'effetto plastico della ripresa dall'alto, solo da lontano
        tilt = 0.0 if regia else 0.7 * max(0.0, min(1.0, (lontano - 250.0) / 600.0))
        # e la macchina fotografica apre un poco: da la' in cima si vedono
        # quasi solo campi e tetti, piu' scuri del cielo
        apre = 1.0 + (0.45 if a["nome"] in ("nuvoloso", "dorato") else 0.8) * max(0.0, min(1.0, (lontano - 250.0) / 900.0)) * (not regia)
        # lo stesso, meno, per l'elicottero della TV che guarda in giu'
        giu = (occhio[1] - self.mira[1]) / max(1.0, lontano)
        apre = max(apre, 1.0 + 0.4 * max(0.0, min(1.0, (giu - 0.2) / 0.3)))
        # la sfocatura del fuori fuoco si calcola solo se qualcosa e' sfocato
        sfocato = float(fuoco[0]) > 0.02 or tilt > 0.01
        for nome in ("morbida_x", "morbida_y"):
            self.uscite[nome][0].set_active(sfocato)
        if not sfocato:
            fuoco, tilt = (0.0, 0.0), 0.0
        self.quadri["fine"].set_shader_inputs(
            vp=m_mvp, espo=float(a["espo"] * apre), tono=_v(a["tono"]),
            pioggia=max(0.0, min(1.0, (w - 0.3) * 4.0)),
            fuoco=_v((float(fuoco[0]), float(fuoco[1]))), fuoco_d=float(lontano),
            tilt=float(tilt), replay=max(0.0, min(1.0, float(self.replay))),
            con_riflessi=float(self.v["riflessi"]), **comuni)
        self._mosso(mvp, occhio, v, dati)
        MP.motore().render_frame()
        self._controlla_shader()
        img = MP.fotogramma(self.t_fine, misura)
        self._governa(time.perf_counter() - inizio)
        return img

    def _mosso(self, mvp, occhio, verso, auto) -> None:
        """La posa della macchina da presa: quello che scorre fra un fotogramma
        e l'altro viene strisciato. Le macchine no, che la ripresa le segue:
        allo shader si dicono le otto piu' vicine. Dopo uno stacco si riparte."""
        prima, self._ripresa_prima = getattr(self, "_ripresa_prima", None), (mvp, occhio, verso)
        forza = float(self.v.get("mosso", 0))
        if (prima is None or math.dist(prima[1], occhio) > 14.0
                or float(np.dot(prima[2], verso)) < 0.97):
            forza = 0.0
        P = _P()
        vicine = P.PTA_LVecBase4f()
        quali = np.argsort(np.linalg.norm(auto[:, :3] - np.array(occhio), axis=1))[:8]
        for k in range(8):
            if k < len(quali):
                a = auto[quali[k]]
                vicine.push_back(P.LVecBase4f(float(a[0]), float(a[1]), float(a[2]),
                                              math.atan2(float(a[5]), float(a[3]))))
            else:
                vicine.push_back(P.LVecBase4f(0, -1e6, 0, 0))
        self.quadri["fine"].set_shader_inputs(vp_prima=_m4(prima[0] if prima else mvp),
                                              mosso=forza, vicine=vicine)

    def _governa(self, durata: float) -> None:
        """Tiene il passo: se i fotogrammi arrivano lenti la scena si disegna
        piu' in piccolo, se avanza tempo torna piu' grande. Quando e' gia' al
        minimo e non basta, e la grafica e' automatica, si scende di livello.
        Si guarda il tempo di mezzo di sedici fotogrammi, dopo i primi otto in
        cui la scheda carica le tele."""
        self._tempi.append(durata)
        if len(self._tempi) < 24:
            return
        media = float(np.median(self._tempi[8:]))
        self._tempi = self._tempi[:8]
        scale = self.v["scale"]
        k = scale.index(self.scala) if self.scala in scale else 0
        if media > PASSO_LENTO and k + 1 < len(scale):
            self._riscala(scale[k + 1])
        elif media < PASSO_VELOCE and k > 0:
            self._riscala(scale[k - 1])
        elif k + 1 == len(scale):
            qualita.troppo_lenta(self.livello, media)

    # ----------------------------------------------------------- chiusura
    def rilascia(self) -> None:
        if self._modello is not None:
            self._modello.rilascia()
            self._modello = None
        for b in self._catena() + [c["buffer"] for c in self.cascate]:
            MP.togli(b)
        for n in [self.scena] + [c["radice"] for c in self.cascate]:
            if n is not None:
                n.remove_node()
        self.uscite, self.quadri, self.cascate = {}, {}, []
        self._cieli, self._zolle = {}, {}
        self.tex_livree = None
        MP.ripulisci()
