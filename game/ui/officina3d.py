"""L'officina in 3D: la monoposto smontata, e i pezzi che cambiano forma.

Sono gli stessi modelli che corrono in pista (`monoposto_viva`), divisi pezzo
per pezzo, piu' quello che in pista non si vede: motore, cambio, batteria,
radiatori, dischi. Ogni pezzo si deforma secondo il disegno che ha in quel
momento (`model/concetti.py`): canali larghi vogliono dire canali larghi anche
qui. Le differenze sono accentuate, perche' quelle vere sono di millimetri e
non le vedrebbe nessuno; il segno pero' e' quello giusto.

La macchina non si ridisegna mentre la si gira. Le si gira attorno una volta
sola, un fotogramma alla volta, e si tiene l'album: poi il mouse sfoglia delle
foto, che su una scheda video da portatile non costano niente. Quando un pezzo
cambia l'album si rifa', cominciando da dove si sta guardando.

Disegna moderngl, fuori schermo, con lo stesso contesto della vista di riserva.
Se non c'e', `disponibile()` dice di no e la pagina resta coi suoi pannelli.
"""
from __future__ import annotations

import math
import time

import pygame

from .. import diario
from . import forme_squadre, monoposto_viva as V, vista3d
from .monoposto import (CARBONIO, CASCO, CERCHIO, HALO, METALLO, PASSO, RAGGIO_RUOTA,
                        _sezione)
from .vernice3d import LIVREA

try:
    import numpy as np
except Exception:
    np = None

SCATTI = 60                 # foto per un giro intero, una ogni sei gradi
LARGO_MAX = 860             # oltre non si vede e si paga in memoria


def disponibile() -> bool:
    return np is not None and vista3d._moderngl_disponibile()


# ------------------------------------------------------------------ i pezzi
def _numeri(m):
    return np.frombuffer(m.vertici(), "f4").reshape(-1, 7).copy()


def _dividi(tris: list, regola) -> dict:
    """I triangoli di un modello, un mucchio per pezzo."""
    mucchi: dict = {}
    for t in tris:
        x, y, z = (sum(p[i] for p in t[:3]) / 3.0 for i in range(3))
        mucchi.setdefault(regola(x, y, z, t[3]), []).append(t)
    fuori = {}
    for k, tr in mucchi.items():
        m = V._Fine(2)
        m.tris = tr
        fuori[k] = _numeri(m)
    return fuori


def _di_scocca(x, y, z, _parte):
    if x > 1.62:
        return "muso"
    if (x < -0.02 and y > 0.60) or x < -0.75:
        return "cofano"
    return "cellula"


def _di_comune(x, y, z, parte):
    if x > 2.0 and y < 0.42:
        return "front_wing"
    dietro = y > 0.385 or (y > 0.33 and abs(z) < 0.075 and -2.2 < x < -2.0)
    if x < -1.80 and dietro and parte != METALLO and not (
            abs(z) < 0.056 and y < 0.54 and x < -1.94):
        return "rear_wing"
    if x < -1.9 and abs(z) < 0.07 and 0.25 < y < 0.56:
        return "scarico"
    return "floor" if y < 0.43 and x < 1.2 else "cellula"


def _cilindro(m, x0, x1, y, z, r, parte, lati=28):
    giro = [(math.cos(2 * math.pi * k / lati), math.sin(2 * math.pi * k / lati))
            for k in range(lati)]
    m.loft([(x, [(y + r * c, z + r * s) for c, s in giro]) for x in (x0, x1)],
           parte, parte, parte)


def _anello(x, a, b, c, d, e=4.0, lati=24):
    return x, _sezione(a, b, c, d, e, lati)


def _meccanica() -> dict:
    """Quello che sta sotto la carrozzeria. E' modellato in fretta: serve a
    vedere dove stanno le cose e quanto posto occupano."""
    P = {}
    m = V._Fine(2)                     # il motore: basamento, bancate, scarichi, turbo
    m.loft([_anello(-0.42, .13, .10, .12, .30), _anello(-0.95, .13, .10, .12, .30)],
           METALLO, METALLO, METALLO)
    for s in (-1, 1):
        banco = [(.24, .05), (.20, .14), (.40, .285), (.47, .24), (.47, .17)]
        testa = [(.40, .29), (.48, .245), (.53, .27), (.46, .325)]
        for forma, x0, x1, parte in ((banco, -0.44, -0.93, METALLO),
                                     (testa, -0.45, -0.92, CARBONIO)):
            m.loft([(x, [(y, s * z) for y, z in forma]) for x in (x0, x1)],
                   parte, parte, parte)
        for k in range(3):
            x = -0.53 - 0.155 * k
            m.tubo([(x, .36, s * .29), (x - .02, .31, s * .37), (x - .08, .30, s * .385),
                    (-0.96, .33, s * .33), (-1.03, .42, s * .17), (-1.06, .47, s * .07)],
                   0.021, METALLO, 12)
    m.loft([_anello(-0.43, .10, .075, .47, .585, 3), _anello(-0.60, .115, .085, .47, .60, 3),
            _anello(-0.93, .10, .07, .47, .58, 3)], CARBONIO, CARBONIO, CARBONIO)
    for r, x0, x1 in ((.095, -1.00, -1.05), (.075, -1.05, -1.11), (.11, -1.11, -1.17)):
        _cilindro(m, x0, x1, .50, 0, r, METALLO)
    _cilindro(m, -1.17, -1.95, .485, 0, .045, METALLO)
    _cilindro(m, -0.52, -0.92, .175, .19, .062, CASCO)
    m.scatola(-0.36, 0.02, .10, .27, -.24, .24, CASCO)
    P["motore"] = _numeri(m)

    m = V._Fine(2)
    m.loft([_anello(-0.97, .13, .12, .12, .38), _anello(-1.12, .12, .10, .12, .40),
            _anello(-1.55, .105, .085, .14, .40), _anello(-1.90, .075, .06, .18, .38),
            _anello(-2.02, .06, .05, .22, .36)], HALO, HALO, HALO)
    for x in (-1.2, -1.36, -1.52):
        m.loft([_anello(x, .118, .10, .13, .412), _anello(x - .02, .118, .10, .13, .412)],
               METALLO, METALLO, METALLO)
    for s in (-1, 1):
        m.trave((-1.70, .30, s * .05), (-1.70, .34, s * .52), .022, METALLO, 12)
    P["gearbox"] = _numeri(m)

    m = V._Fine(2)
    for s in (-1, 1):
        for x0, x1, y0, y1 in ((.50, -.05, .34, .57), (-.12, -.50, .26, .46)):
            m.piastra([(x0, y0), (x0 - .045, y0 - .02), (x1 - .045, y1 - .02), (x1, y1)],
                      .20, CERCHIO, s * .42)
            for xx, yy in ((x0, y0), (x1, y1)):
                m.trave((xx - .02, yy - .01, s * .315), (xx - .02, yy - .01, s * .525),
                        .026, METALLO, 12)
        m.tubo([(-.14, .51, s * .36), (-.35, .50, s * .30), (-.60, .46, s * .22)],
               .020, METALLO, 12)
    P["cooling"] = _numeri(m)

    m = V._Fine(2)
    for x in (PASSO / 2, -PASSO / 2):
        for s in (-1, 1):
            zc, r = s * (.60 if x > 0 else .56), (.165 if x > 0 else .14)
            m.tornio(x, RAGGIO_RUOTA, [(.07, zc - .018), (r, zc - .018), (r, zc + .018),
                                       (.07, zc + .018)], METALLO, 56)
            m.scatola(x + .10, x + .165, RAGGIO_RUOTA - .03, RAGGIO_RUOTA + .09,
                      zc - .04, zc + .04, CERCHIO)
    P["brakes"] = _numeri(m)
    return P


_PEZZI: dict = {}


def pezzi(squadra: str) -> dict:
    """La monoposto di quella squadra, divisa: {nome: vertici}. Si fa una volta."""
    if squadra in _PEZZI:
        return _PEZZI[squadra]
    f = forme_squadre.forma(squadra)
    pance = V._Fine(2)
    V._pancia(pance, forme_squadre.pancia(f), f["morso"], f["canale"])
    scocca = V._Fine(2)
    V._carrozzeria(scocca, f)
    sue = {repr(t) for t in pance.tris}
    P = _dividi([t for t in scocca.tris if repr(t) not in sue], _di_scocca)
    P["sidepods"] = _numeri(pance)
    comune = V._Fine(2)
    V._comune(comune)
    for k, v in _dividi(comune.tris, _di_comune).items():
        P[k] = np.vstack([P[k], v]) if k in P else v
    ruote = V._Fine(2)
    V._quattro_ruote(ruote, f["coperchi"])
    P["ruote"] = _numeri(ruote)
    braccia = V._Fine(2)
    V._sospensioni(braccia, f["tirante"], f["braccio_dietro"])
    P["suspension"] = _numeri(braccia)
    P.update(_meccanica())
    _PEZZI.clear()                     # una squadra alla volta: sono venti mega
    _PEZZI[squadra] = P
    return P


# Quali modelli compongono ogni pezzo che si sviluppa. L'aerodinamica attiva
# non e' un pezzo a se': sono i flap delle due ali, e il banco mostra quelle.
MODELLI = {
    "front_wing": ("front_wing",), "rear_wing": ("rear_wing",), "floor": ("floor",),
    "sidepods": ("sidepods",), "suspension": ("suspension",), "gearbox": ("gearbox",),
    "brakes": ("brakes",), "chassis": ("cellula", "muso"),
    "active_aero": ("front_wing", "rear_wing"), "cooling": ("cooling", "cofano"),
}


# --------------------------------------------------------------- le forme
def _gonfia(v, quanto) -> None:
    """Piu' spesso o piu' sottile, lungo la normale di ogni punto."""
    v[:, :3] += v[:, 3:6] * quanto


def _ruota_flap(v, chi, x0, y0, gradi) -> None:
    """Fa girare i flap attorno al loro bordo d'attacco."""
    a = math.radians(gradi)
    c, s = math.cos(a), math.sin(a)
    dx, dy = v[chi, 0] - x0, v[chi, 1] - y0
    v[chi, 0], v[chi, 1] = x0 + dx * c - dy * s, y0 + dx * s + dy * c


def deforma(nome: str, v, disegni: dict):
    """Un modello con addosso le scelte di chi l'ha disegnato."""
    v = v.copy()
    x, y, z = v[:, 0].copy(), v[:, 1].copy(), v[:, 2].copy()
    lato = np.sign(z)

    def d(part, chiave):
        return float((disegni.get(part) or {}).get(chiave, 0.0) or 0.0)

    osa = {"prudente": -1.0, "estremo": 1.0}
    if nome == "front_wing":
        flap = (np.abs(z) > 0.14) & (y > 0.085) & (np.abs(z) < 0.82)
        k = d("front_wing", "flap")
        v[flap, 1] = 0.085 + (y[flap] - 0.085) * (1.0 + 0.55 * k)
        par = np.abs(z) >= 0.80
        apre = d("front_wing", "paratie")
        v[par, 2] += lato[par] * apre * 0.16 * (2.96 - x[par]) / 0.9
        fl = flap & (x < 2.62)
        _ruota_flap(v, fl, 2.62, 0.12, 7.0 * d("active_aero", "escursione"))
    elif nome == "rear_wing":
        ali = y > 0.62
        k = d("rear_wing", "corda")
        cx = -2.14
        v[ali, 0] = cx + (x[ali] - cx) * (1.0 + 0.30 * k)
        v[ali, 1] = 0.80 + (y[ali] - 0.80) * (1.0 + 0.18 * k)
        pil = np.abs(z) < 0.08
        v[pil, 2] = z[pil] * (1.0 + 0.9 * d("rear_wing", "piloni"))
        fl = (x < -2.105) & (y > 0.675) & (np.abs(z) < 0.4875)
        _ruota_flap(v, fl, -2.105, 0.80, -13.0 * d("active_aero", "escursione"))
    elif nome == "floor":
        k = d("floor", "canali")
        bocca = np.clip((x - 0.1) / 0.8, 0.0, 1.0) + np.clip((-1.35 - x) / 0.5, 0.0, 1.0)
        v[:, 1] = y + (y - 0.03) * 0.42 * k * bocca
        v[:, 2] = z * (1.0 + 0.07 * k * bocca)
        bordo = (np.abs(z) > 0.58) & (y < 0.10) & (x < 0.55) & (x > -1.35)
        v[bordo, 1] = (v[bordo, 1] - 0.05) * (1.0 + 1.5 * d("floor", "bordo")) + 0.05
        v[:, 1] += 0.05 * d("floor", "altezza")
    elif nome == "sidepods":
        k = d("sidepods", "ingombro") - 0.35 * osa.get(
            (disegni.get("sidepods") or {}).get("concetto"), 0.0)
        fuori = np.clip((np.abs(z) - 0.30) / 0.45, 0.0, 1.0)
        v[:, 2] = z + lato * 0.13 * k * fuori
        basso = np.clip((0.44 - y) / 0.30, 0.0, 1.0)
        v[:, 2] -= lato * 0.15 * d("sidepods", "scavo") * basso * fuori
    elif nome == "suspension":
        dentro = np.clip((0.66 - np.abs(z)) / 0.45, 0.0, 1.0)
        v[:, 1] += 0.075 * d("suspension", "rigidezza") * dentro
        _gonfia(v, 0.010 * d("suspension", "bracci"))
    elif nome == "gearbox":
        k = d("gearbox", "scatola")
        corpo = np.abs(z) < 0.16
        v[corpo, 2] = z[corpo] * (1.0 + 0.42 * k)
        v[corpo, 1] = 0.27 + (y[corpo] - 0.27) * (1.0 + 0.16 * k)
        _gonfia(v, 0.007 * d("gearbox", "innesti"))
    elif nome == "brakes":
        k = 1.0 + 0.24 * d("brakes", "dischi")
        cx = np.where(x > 0, PASSO / 2, -PASSO / 2)
        v[:, 0] = cx + (x - cx) * k
        v[:, 1] = RAGGIO_RUOTA + (y - RAGGIO_RUOTA) * k
        cz = lato * np.where(x > 0, .60, .56)
        v[:, 2] = cz + (z - cz) * (1.0 + 0.8 * d("brakes", "prese"))
    elif nome == "muso":
        k = np.clip((x - 1.62) / 0.8, 0.0, 1.0) * d("chassis", "muso")
        v[:, 2] = z * (1.0 + 0.50 * k)
        v[:, 1] = y - 0.02 * k
    elif nome == "cellula":
        _gonfia(v, 0.010 * d("chassis", "struttura"))
    elif nome == "cooling":
        k = 1.0 + 0.30 * d("cooling", "superficie")
        cx = np.where(x > -0.08, 0.20, -0.33)
        cy = np.where(x > -0.08, 0.45, 0.35)
        cz = lato * 0.42
        v[:, 0], v[:, 1] = cx + (x - cx) * k, cy + (y - cy) * k
        v[:, 2] = cz + (z - cz) * k
    elif nome == "cofano":
        coda = np.clip((-0.9 - x) / 0.9, 0.0, 1.0)
        k = d("cooling", "uscite")
        v[:, 2] = z * (1.0 + 0.75 * k * coda)
        v[:, 1] = y + (y - 0.5) * 0.14 * k * coda * (y > 0.5)
    return v


# Dove va ogni modello quando la macchina e' esplosa, e il pezzo che si sceglie
# cliccandolo ("" se non si sviluppa da qui).
ESPLOSO = {
    "muso": ((.70, 0, 0), "chassis"), "front_wing": ((1.05, 0, 0), "front_wing"),
    "cellula": ((0, 0, 0), "chassis"), "cofano": ((-.45, 1.05, 0), "cooling"),
    "floor": ((0, -.62, 0), "floor"), "rear_wing": ((-.95, .62, 0), "rear_wing"),
    "scarico": ((-.95, .20, 0), ""), "gearbox": ((-.62, 0, 0), "gearbox"),
    "motore": ((-.28, .16, 0), ""), "cooling": ((0, 0, 0), "cooling"),
    "sidepods": ((0, .05, .66), "sidepods"), "ruote": ((-.31, 0, .55), ""),
    "suspension": ((-.31, 0, 0), "suspension"), "brakes": ((-.31, 0, 0), "brakes"),
}
ALZATA = 0.78               # quanto si alza tutto, per far posto al fondo sotto


def _sposta(nome: str, v, quanto: float):
    """Il pezzo al suo posto nell'esploso; quelli doppi si aprono ai due lati."""
    (dx, dy, dz), _p = ESPLOSO[nome]
    v = v.copy()
    if nome in ("ruote", "suspension", "brakes"):
        dx = np.where(v[:, 0] > 0, 0.0, dx * 2.0)       # solo l'asse dietro arretra
    v[:, 0] += dx * quanto
    v[:, 1] += (dy + ALZATA) * quanto
    v[:, 2] += np.sign(v[:, 2]) * dz * quanto
    return v


# ---------------------------------------------------------------- lo shader
_VS = """#version 330
uniform mat4 mvp;
in vec3 in_pos; in vec3 in_nor; in float in_parte; in vec3 in_loc;
out vec3 v_pos; out vec3 v_nor; out vec3 v_loc; out vec3 v_nloc; flat out int v_parte;
flat out vec3 v_extra; flat out int v_livrea; out vec3 v_col; out vec3 v_col2; out vec3 v_gomma;
flat out int v_stile;
void main() {
    v_pos = in_pos; v_loc = in_loc; v_nor = in_nor; v_nloc = in_nor;
    v_parte = int(in_parte + 0.5); v_extra = vec3(16.0, 0.0, 0.0); v_livrea = 0;
    v_col = vec3(0.7); v_col2 = vec3(0.2); v_gomma = vec3(0.95, 0.80, 0.10); v_stile = 0;
    gl_Position = mvp * vec4(in_pos, 1.0);
}"""
_FS = """#version 330
in vec3 v_pos; in vec3 v_nor; in vec3 v_loc; in vec3 v_nloc; flat in int v_parte;
flat in int v_livrea; in vec3 v_col; in vec3 v_col2; in vec3 v_gomma; flat in int v_stile;
uniform sampler2DArray livree; uniform vec3 eye; uniform vec3 segno; uniform float scelto;
uniform float fantasma; uniform float cruda; uniform float dipinta; uniform sampler2DShadow ombra; uniform mat4 lm;
out vec4 f;
""" + LIVREA + """
// le luci di uno studio: pannelli grandi, perche' la vernice si legge dai riflessi
float pannello(vec3 r, vec3 d, vec3 u, vec2 s, float e) {
    float t = dot(r, d);
    if (t <= 0.0) return 0.0;
    vec3 v = normalize(cross(u, d));
    vec2 q = vec2(dot(r, v), dot(r, cross(d, v))) / t;
    vec2 a = vec2(1.0) - smoothstep(s - e, s + e, abs(q));
    return a.x * a.y;
}
vec3 studio(vec3 r, float ruv) {
    float e = 0.03 + ruv * 0.25, k = 1.0 / (1.0 + ruv * 2.5);
    vec3 c = mix(vec3(0.020, 0.023, 0.030), vec3(0.075, 0.085, 0.105),
                 smoothstep(-0.3, 0.9, r.y));
    c += vec3(1.0, 0.98, 0.95) * 2.6 * k * pannello(r, normalize(vec3(0.15, 1.0, 0.10)), vec3(1.0, 0.0, 0.0), vec2(0.28, 1.1), e);
    c += vec3(0.80, 0.90, 1.0) * 1.7 * k * pannello(r, normalize(vec3(0.55, 0.35, 1.0)), vec3(0.0, 1.0, 0.0), vec2(0.9, 0.30), e);
    c += vec3(1.0, 0.93, 0.85) * 1.3 * k * pannello(r, normalize(vec3(-0.8, 0.30, -0.9)), vec3(0.0, 1.0, 0.0), vec2(0.7, 0.28), e);
    return c;
}
void main() {
    vec3 N = normalize(v_nor), Vw = normalize(eye - v_pos);
    if (dot(N, Vw) < 0.0) N = -N;
    float nv = max(dot(N, Vw), 0.0);
    if (fantasma > 0.5) {
        f = vec4(segno * (0.10 + 0.95 * pow(1.0 - nv, 2.2)), 1.0);
        return;
    }
    float lucido;
    vec3 a = livrea(lucido);
    a = pow(max(a, vec3(0.0)), vec3(2.2));
    float met = 0.0;
    if (cruda > 0.5 && v_parte == 0) { a = vec3(0.17, 0.18, 0.20); lucido = 0.45; }
    // chi non ha una livrea si porta il colore nei vertici (la sede, i flussi)
    if (dipinta > 0.5) { a = v_loc; lucido = dipinta > 1.1 ? 0.80 : 0.10; }
    // un adesivo: nei vertici c'e' il punto della tela, non quello della macchina
    if (dipinta > 2.5) {
        a = pow(texture(livree, vec3(v_loc.xy, 0.0)).rgb, vec3(2.2));
        lucido = dipinta > 3.5 ? 0.10 : 0.80;
    }
    float ruv = mix(0.75, 0.12, lucido);
    if (dipinta > 1.5 && dipinta < 2.5) { f = vec4(a, 1.0); return; }
    if (v_parte == 8 && dipinta < 0.5) { a = vec3(0.48, 0.47, 0.46); met = 0.9; ruv = 0.32; }
    if (v_parte == 2 && dipinta < 0.5) {
        vec2 q = floor(vec2(v_loc.x + v_loc.y * 0.5, v_loc.z + v_loc.y * 0.5) * 90.0);
        a = vec3(0.030, 0.033, 0.038) * (1.0 + 0.5 * mod(q.x + q.y, 2.0)); ruv = 0.28;
    }
    vec3 L = normalize(vec3(0.35, 1.0, 0.35));
    vec4 lp = lm * vec4(v_pos + N * 0.012, 1.0);
    vec3 q = lp.xyz / lp.w * 0.5 + 0.5;
    vec2 tx = 1.4 / vec2(textureSize(ombra, 0));
    float s = 0.0;
    for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++)
        s += texture(ombra, vec3(q.xy + vec2(i, j) * tx, q.z - 0.002));
    s /= 9.0;
    vec3 luce = vec3(0.20, 0.22, 0.25) * (0.6 + 0.4 * N.y)
              + vec3(1.25, 1.20, 1.15) * max(dot(N, L), 0.0) * s
              + vec3(0.24, 0.27, 0.32) * max(dot(N, normalize(vec3(0.4, 0.3, 1.0))), 0.0)
              + vec3(0.22, 0.20, 0.18) * max(dot(N, normalize(vec3(-0.6, 0.2, -1.0))), 0.0);
    vec3 F0 = mix(vec3(0.04), a, met);
    vec3 F = F0 + (max(vec3(1.0 - ruv), F0) - F0) * pow(1.0 - nv, 5.0);
    vec3 c = a * (1.0 - met) * luce + studio(reflect(-Vw, N), ruv) * F * mix(0.55, 1.0, s);
    c += a * met * luce * 0.35;
    c += scelto * segno * (0.04 + 0.8 * pow(1.0 - nv, 2.5));
    c *= 1.25;
    c = (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
    f = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}"""
_VS_TERRA = """#version 330
uniform mat4 mvp; in vec3 p; out vec3 w;
void main() { w = p; gl_Position = mvp * vec4(p, 1.0); }"""
_FS_TERRA = """#version 330
in vec3 w;
uniform sampler2DShadow ombra; uniform mat4 lm; uniform vec3 fondo; uniform vec3 acc;
uniform float raggio;
out vec4 f;
void main() {
    vec4 lp = lm * vec4(w, 1.0);
    vec3 q = lp.xyz / lp.w * 0.5 + 0.5;
    vec2 tx = 3.0 / vec2(textureSize(ombra, 0));
    float s = 0.0;
    for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++)
        s += texture(ombra, vec3(q.xy + vec2(i, j) * tx, q.z - 0.001));
    s /= 25.0;
    float d = length(w.xz) / raggio;
    float v = 1.0 - smoothstep(0.15, 1.0, d);
    float an = exp(-pow((d - 0.86) / 0.008, 2.0));
    vec3 c = mix(fondo, vec3(0.105, 0.125, 0.165) * (0.35 + 0.65 * s), v) + acc * an * 0.35;
    f = vec4(c, 1.0);
}"""


def _guarda(e, c):
    e, c = np.array(e, float), np.array(c, float)
    z = (e - c) / np.linalg.norm(e - c)
    su = (0.0, 1.0, 0.0) if abs(z[1]) < 0.99 else (1.0, 0.0, 0.0)
    x = np.cross(su, z)
    x /= np.linalg.norm(x)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = x, np.cross(z, x), z
    m[:3, 3] = -m[:3, :3] @ e
    return m


def _prospettiva(gradi, a, n=0.1, f=60.0):
    t = 1.0 / math.tan(math.radians(gradi) / 2.0)
    return np.array([[t / a, 0, 0, 0], [0, t, 0, 0],
                     [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])


def _dritta(r, n, f):
    return np.array([[1 / r, 0, 0, 0], [0, 1 / r, 0, 0],
                     [0, 0, -2 / (f - n), -(f + n) / (f - n)], [0, 0, 0, 1.0]])


_PROGRAMMI: list = []


def _programmi(ctx):
    if not _PROGRAMMI:
        _PROGRAMMI.extend((ctx.program(vertex_shader=_VS, fragment_shader=_FS),
                           ctx.program(vertex_shader=_VS_TERRA, fragment_shader=_FS_TERRA)))
    return _PROGRAMMI


def _metti(prog, **valori) -> None:
    for k, v in valori.items():
        if k in prog:
            if hasattr(v, "shape"):
                prog[k].write(v.T.astype("f4").tobytes())
            else:
                prog[k].value = v


class Giostra:
    """L'album di un giro attorno a una scena ferma.

    `scena` e' una lista di dict: `v` i vertici, `loc` quelli non deformati
    (la livrea si stende su quelli), e le opzioni `scelto`, `fantasma`, `tinta`,
    `cruda`, `dipinta` (1: `loc` e' il colore; 2: colore e basta, senza luci).
    `prepara` la carica, `lavora` scatta le foto che mancano, `foto`
    da' quella piu' vicina all'angolo chiesto.
    """

    def __init__(self):
        self.chiave = None
        self.album: dict = {}
        self.pronta = False
        self.roba: list = []        # quello che sta nella scheda video
        self.costo = 0.0            # secondi dell'ultima foto
        self.guasta = False

    # ------------------------------------------------------------ la scena
    def prepara(self, chiave, fai_scena, tela, misura, sguardo: dict, fondo, acc) -> None:
        """Carica la scena se e' cambiata. `fai_scena()` la costruisce."""
        largo = min(LARGO_MAX, max(64, int(misura[0])))
        misura = (largo, max(48, int(largo * misura[1] / max(1, misura[0]))))
        if self.guasta or (self.chiave == (chiave, misura)):
            return
        self.libera()
        self.chiave = (chiave, misura)
        self.misura, self.sguardo = misura, sguardo
        self.fondo = tuple(c / 255.0 for c in fondo[:3])
        self.acc = tuple(c / 255.0 for c in acc[:3])
        try:
            with vista3d._CTX as ctx:
                self._carica(ctx, fai_scena(), tela)
            self.pronta = True
        except Exception:
            diario.guaio("officina 3D")
            self.guasta = True

    def _carica(self, ctx, scena, tela) -> None:
        prog, terra = _programmi(ctx)
        self.pezzi = []
        for q in scena:
            dati = np.hstack([q["v"], q.get("loc", q["v"])[:, :3]]).astype("f4")
            b = ctx.buffer(dati.tobytes())
            va = ctx.vertex_array(prog, [(b, "3f 3f 1f 3f", "in_pos", "in_nor",
                                          "in_parte", "in_loc")])
            self.pezzi.append((q, va))
            self.roba += [va, b]
        w, h = tela.get_size()
        self.livrea = ctx.texture_array((w, h, 1), 3, pygame.image.tobytes(tela, "RGB"))
        self.livrea.build_mipmaps()
        r = self.sguardo["raggio"]
        pav = np.array([[-r, 0, -r], [r, 0, -r], [-r, 0, r], [r, 0, r]], "f4") * 1.6
        b = ctx.buffer(pav.tobytes())
        self.pavimento = ctx.vertex_array(terra, [(b, "3f", "p")])
        # l'ombra non cambia girando attorno: si calcola qui e basta
        self.buio = ctx.depth_texture((2048, 2048))
        self.buio.compare_func = "<="
        self.buio.repeat_x = self.buio.repeat_y = False
        fb = ctx.framebuffer(depth_attachment=self.buio)
        luce = np.array([.35, 1.0, .35])
        luce /= np.linalg.norm(luce)
        self.lm = _dritta(r * 1.25, 1.0, 40.0) @ _guarda(luce * 15.0, (0, 0, 0))
        fb.use()
        fb.clear(depth=1.0)
        ctx.enable(ctx.DEPTH_TEST)
        ctx.disable(ctx.BLEND | ctx.CULL_FACE)
        _metti(prog, mvp=self.lm)
        for q, va in self.pezzi:
            if not q.get("fantasma"):
                va.render()
        lisce = [ctx.renderbuffer(self.misura, 4, samples=4),
                 ctx.depth_renderbuffer(self.misura, samples=4)]
        self.tela = ctx.framebuffer([lisce[0]], lisce[1])
        copia = ctx.renderbuffer(self.misura, 4)
        self.copia = ctx.framebuffer([copia])
        self.roba += [self.livrea, self.pavimento, b, fb, self.buio, self.tela, *lisce,
                      self.copia, copia]

    def libera(self) -> None:
        """Butta l'album e quello che sta nella scheda video."""
        self.album = {}
        self.pronta = False
        self.chiave = None
        if self.roba:
            try:
                with vista3d._CTX:
                    for r in self.roba:
                        r.release()
            except Exception:
                diario.guaio("officina 3D: memoria")
        self.roba, self.pezzi = [], []

    # ------------------------------------------------------------- le foto
    def _occhio(self, angolo: float):
        s = self.sguardo
        a, e = math.radians(angolo), math.radians(s["alto"])
        c = s["centro"]
        d = s["lontano"]
        return ((c[0] + d * math.cos(e) * math.cos(a), c[1] + d * math.sin(e),
                 c[2] + d * math.cos(e) * math.sin(a)), c)

    def _vp(self, angolo: float):
        occhio, centro = self._occhio(angolo)
        w, h = self.misura
        return _prospettiva(self.sguardo["fov"], w / h) @ _guarda(occhio, centro), occhio

    def _scatta(self, ctx, angolo: float) -> pygame.Surface:
        prog, terra = _programmi(ctx)
        vp, occhio = self._vp(angolo)
        self.tela.use()
        self.tela.clear(*self.fondo, 1.0)
        ctx.enable(ctx.DEPTH_TEST)
        ctx.disable(ctx.BLEND | ctx.CULL_FACE)
        self.buio.use(1)
        self.livrea.use(0)
        _metti(terra, mvp=vp, lm=self.lm, ombra=1, fondo=self.fondo, acc=self.acc,
               raggio=float(self.sguardo["raggio"]))
        self.pavimento.render(ctx.TRIANGLE_STRIP)
        _metti(prog, mvp=vp, lm=self.lm, ombra=1, livree=0,
               ruote=self.sguardo.get("ruote", (PASSO / 2, RAGGIO_RUOTA)), eye=tuple(map(float, occhio)))
        for giro in (False, True):
            if giro:
                ctx.enable(ctx.BLEND)
                ctx.blend_func = ctx.ONE, ctx.ONE
                self.tela.depth_mask = False
            for q, va in self.pezzi:
                if bool(q.get("fantasma")) != giro:
                    continue
                _metti(prog, scelto=float(q.get("scelto", 0.0)), fantasma=float(giro),
                       segno=tuple(c / 255.0 for c in q.get("tinta", (0, 190, 255))[:3]),
                       cruda=float(q.get("cruda", 0.0)),
                       dipinta=float(q.get("dipinta", 0.0)))
                va.render()
        self.tela.depth_mask = True
        ctx.disable(ctx.BLEND)
        ctx.copy_framebuffer(self.copia, self.tela)
        img = pygame.image.frombuffer(self.copia.read(components=3, alignment=1),
                                      self.misura, "RGB")
        return pygame.transform.flip(img, False, True)

    def manca(self) -> int:
        return SCATTI - len(self.album) if self.pronta else 0

    def lavora(self, angolo: float, tempo: float = 0.012) -> None:
        """Scatta quello che manca, partendo da dove si guarda. Almeno una foto a
        chiamata, e altre solo finche' c'e' `tempo`."""
        if not self.manca():
            return
        qui = int(round(angolo / 360.0 * SCATTI)) % SCATTI
        inizio = time.perf_counter()
        try:
            with vista3d._CTX as ctx:
                for passo in range(SCATTI):
                    k = (qui + (passo + 1) // 2 * (1 if passo % 2 else -1)) % SCATTI
                    if k in self.album:
                        continue
                    a = time.perf_counter()
                    self.album[k] = self._scatta(ctx, k * 360.0 / SCATTI)
                    ora = time.perf_counter()
                    self.costo = ora - a
                    if ora - inizio + self.costo > tempo:
                        break
        except Exception:
            diario.guaio("officina 3D")
            self.libera()
            self.guasta = True

    def foto(self, angolo: float):
        """La foto piu' vicina a quell'angolo, e l'angolo a cui e' stata fatta."""
        if not self.album:
            return None, angolo
        qui = angolo / 360.0 * SCATTI
        k = min(self.album, key=lambda i: abs((i - qui + SCATTI / 2) % SCATTI - SCATTI / 2))
        return self.album[k], k * 360.0 / SCATTI

    def proietta(self, angolo: float, punti):
        """Dove cadono dei punti della scena, in quota del riquadro (0..1)."""
        vp, _o = self._vp(angolo)
        p = np.hstack([np.asarray(punti, float), np.ones((len(punti), 1))]) @ vp.T
        return [(q[0] / q[3] * 0.5 + 0.5, 0.5 - q[1] / q[3] * 0.5) for q in p]


# ------------------------------------------------------------- le due scene
SGUARDO_AUTO = {"centro": (-0.05, 0.85, 0.0), "lontano": 11.0, "alto": 24.0, "fov": 27.0,
                "raggio": 4.4}
SGUARDO_MONTATA = {"centro": (0.1, 0.42, 0.0), "lontano": 9.0, "alto": 20.0, "fov": 25.0,
                   "raggio": 4.0}


def scena_auto(squadra: str, disegni: dict, scelto: str, esplosa: bool, tinta) -> list:
    """La macchina intera, montata o aperta nei suoi pezzi, con quello scelto acceso."""
    fuori = []
    suoi = MODELLI.get(scelto, ())
    for nome, v in pezzi(squadra).items():
        if nome not in ESPLOSO or (not esplosa and nome in ("motore", "gearbox", "cooling")):
            continue
        w = deforma(nome, v, disegni)
        if esplosa:
            w = _sposta(nome, w, 1.0)
        fuori.append({"v": w, "loc": v, "scelto": 1.0 if nome in suoi else 0.0,
                      "tinta": tinta})
    return fuori


def ancore(squadra: str, esplosa: bool) -> dict:
    """Il punto di ogni pezzo a cui attaccare l'etichetta: {pezzo: (x, y, z)}."""
    fuori = {}
    for part, nomi in MODELLI.items():
        if part == "active_aero":
            continue
        v = pezzi(squadra)[nomi[0]]
        if esplosa:
            v = _sposta(nomi[0], v, 1.0)
        elif part in ("cooling", "gearbox"):
            v = pezzi(squadra)["cofano"]
        una = v[v[:, 2] >= -0.02] if part in ("sidepods", "suspension", "brakes",
                                              "cooling") else v
        if part in ("suspension", "brakes"):
            una = una[una[:, 0] > 0]
        fuori[part] = tuple(float(a) for a in (una[:, :3].min(0) + una[:, :3].max(0)) / 2.0)
    return fuori


def scena_pezzo(squadra: str, part: str, disegni: dict, nuovo: dict, confronto: bool,
                tinta) -> tuple:
    """Un pezzo da solo, com'e' disegnato adesso sul banco; con `confronto` quello
    montato in macchina gli resta attorno in trasparenza. Torna scena e sguardo."""
    P = pezzi(squadra)
    futuri = dict(disegni, **{part: nuovo})
    nomi = MODELLI[part]
    davanti = part in ("suspension", "brakes")
    tutto, scena = [], []
    sposta = np.zeros(3)
    grezzi = {}
    for n in nomi:
        v = P[n]
        # un asse solo, e le due ali vicine: se no in mezzo c'e' una macchina vuota
        if davanti:
            v = v.reshape(-1, 21)[v.reshape(-1, 3, 7)[:, :, 0].mean(1) > 0].reshape(-1, 7)
        grezzi[n] = v
    for n, v in grezzi.items():
        accosta = 3.2 if part == "active_aero" and n == "rear_wing" else 0.0
        for quale, dis in ((False, futuri), (True, disegni)):
            if quale and not confronto:
                continue
            w = deforma(n, v, dis)
            w[:, 0] += accosta
            scena.append({"v": w, "loc": v, "fantasma": quale, "tinta": tinta})
            if not quale:
                tutto.append(w)
    t = np.vstack(tutto)[:, :3]
    # la scena si centra sul pezzo fermo, non su quello deformato: cosi' si vede
    # il pezzo cambiare e non la telecamera spostarsi
    base = np.vstack([np.column_stack([v[:, 0] + (3.2 if part == "active_aero"
                                                  and n == "rear_wing" else 0.0),
                                       v[:, 1:3]]) for n, v in grezzi.items()])
    lo, hi = base.min(0), base.max(0)
    mezzo = (lo + hi) / 2.0
    grande = float(np.linalg.norm(hi - lo))
    sposta[:] = (-mezzo[0], -float(t[:, 1].min()) + 0.10 * grande, -mezzo[2])
    for q in scena:
        q["v"][:, :3] += sposta
    sguardo = {"centro": (0.0, 0.10 * grande + (hi[1] - lo[1]) * 0.5, 0.0),
               "lontano": grande * 2.15, "alto": 26.0, "fov": 25.0, "raggio": grande * 0.85}
    return scena, sguardo


_GIOSTRA = None


def giostra() -> Giostra:
    """Una sola per tutto il gioco: tornare al menu e aprire un'altra partita
    non deve lasciare tele nella scheda video."""
    global _GIOSTRA
    if _GIOSTRA is None:
        _GIOSTRA = Giostra()
    return _GIOSTRA
