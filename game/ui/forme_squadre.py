"""Le forme delle undici macchine del 2026: in che cosa una Ferrari non e' una
McLaren.

La base e' una macchina sola, misurata sulle foto di profilo (`muso`, `cofano`,
`pancia` qui sotto); ogni squadra dice solo dove se ne allontana, e di quanto.
Cosi' le undici macchine hanno tutte lo stesso numero di triangoli, e averle
diverse non costa niente a chi disegna.

Quello che c'e' scritto viene dalle foto della stagione e dalle analisi
tecniche dei test: il muso stretto o largo, la presa d'aria, il dorso del
cofano con la sua pinna, la bocca delle pance e quanto sono scavate sotto. Le
sfumature di pochi centimetri, e gli aggiornamenti portati durante l'anno, no.

Una squadra che qui non c'e' ha la forma di base.
"""
from __future__ import annotations

# x, mezza larghezza in basso e in alto, quota in basso e in alto
_MUSO = [
    (2.930, 0.060, 0.050, 0.165, 0.215), (2.905, 0.100, 0.088, 0.150, 0.250),
    (2.820, 0.130, 0.112, 0.145, 0.296), (2.600, 0.150, 0.122, 0.165, 0.365),
    (2.240, 0.168, 0.128, 0.205, 0.490), (1.900, 0.185, 0.138, 0.235, 0.590),
    (1.600, 0.200, 0.152, 0.245, 0.655), (1.200, 0.228, 0.180, 0.215, 0.685),
    (0.850, 0.268, 0.222, 0.150, 0.700), (0.500, 0.315, 0.265, 0.105, 0.712),
    (0.050, 0.335, 0.285, 0.105, 0.725), (-0.300, 0.325, 0.265, 0.105, 0.710),
    (-0.650, 0.300, 0.215, 0.110, 0.660), (-1.050, 0.245, 0.155, 0.120, 0.590),
    (-1.450, 0.180, 0.110, 0.150, 0.510), (-1.850, 0.120, 0.078, 0.190, 0.430),
    (-2.100, 0.088, 0.060, 0.240, 0.385), (-2.260, 0.068, 0.050, 0.275, 0.360)]

_COFANO = [
    (-0.085, 0.135, 0.085, 0.660, 1.022), (-0.150, 0.165, 0.095, 0.580, 1.034),
    (-0.400, 0.205, 0.082, 0.500, 1.026), (-0.800, 0.205, 0.056, 0.430, 0.985),
    (-1.200, 0.170, 0.040, 0.380, 0.900), (-1.600, 0.122, 0.032, 0.350, 0.770),
    (-1.950, 0.080, 0.028, 0.330, 0.600), (-2.120, 0.055, 0.026, 0.320, 0.500)]

# x, bordo interno ed esterno, quota sotto, scavo, labbro, cima
_PANCIA = [
    (0.760, 0.270, 0.620, 0.500, 0.500, 0.600, 0.685), (0.660, 0.270, 0.685, 0.360, 0.490, 0.580, 0.690),
    (0.400, 0.270, 0.730, 0.210, 0.475, 0.530, 0.685), (0.000, 0.270, 0.735, 0.140, 0.480, 0.460, 0.655),
    (-0.400, 0.255, 0.700, 0.115, 0.480, 0.380, 0.590), (-0.800, 0.225, 0.610, 0.105, 0.440, 0.300, 0.495),
    (-1.100, 0.190, 0.500, 0.100, 0.380, 0.240, 0.410), (-1.380, 0.150, 0.340, 0.100, 0.270, 0.190, 0.325),
    (-1.620, 0.110, 0.190, 0.110, 0.160, 0.155, 0.245)]

_BASE = dict(
    largo=1.0,          # la larghezza del muso
    punta=2.93,         # fin dove arriva
    gobba=0.0,          # quanto e' piu' alto (o piu' basso) fra le ruote davanti
    presa=(0.080, 0.088, 0.885, 1.032, 2.6),
    corna=False,
    dorso=(),           # le quote del dorso, quando non sono quelle di base
    fianchi=1.0,        # la larghezza del cofano dietro
    pinna=[(-0.80, 0.78), (-0.80, 0.96), (-1.20, 0.905), (-1.62, 0.850), (-1.66, 0.640), (-1.40, 0.70)],
    cima=(), labbro=(), sotto=(), fuori=(), scavo=(),
    morso=0.0, canale=0.0, feritoie=8,
    tirante="spinge", braccio_dietro=-0.02, coperchi=0)

FORME = {
    # muso basso e stretto, bocche generose col bordo che scende a uncino, scavo
    # lungo quanto la pancia, il dorso a gradini
    "ferrari": dict(
        largo=0.88, gobba=-0.015, presa=(0.088, 0.056, 0.880, 1.020, 2.1),
        dorso=(1.012, 1.026, 1.012, 0.960, 0.870, 0.740, 0.585, 0.490),
        pinna=[(-0.60, 0.78), (-0.60, 1.018), (-0.92, 0.990), (-0.94, 0.965), (-1.14, 0.945), (-1.16, 0.915),
               (-1.38, 0.880), (-1.48, 0.640)],
        cima=(0.700, 0.702, 0.692, 0.655, 0.590, 0.500, 0.410, 0.320, 0.240),
        labbro=(0.625, 0.590, 0.535, 0.465, 0.390, 0.315, 0.250, 0.190, 0.155),
        fuori=(0.660, 0.720, 0.745, 0.735, 0.690, 0.595, 0.475, 0.320, 0.185),
        scavo=(0.455, 0.450, 0.445, 0.450, 0.445, 0.410, 0.350, 0.250, 0.155), morso=0.05,
        feritoie=6),
    # la palpebra sopra alla bocca, larga, che poi scende ripida; il dorso ha
    # uno scalino prima della coda
    "mclaren": dict(
        gobba=0.015, presa=(0.088, 0.088, 0.878, 1.036, 2.0), fianchi=0.94,
        dorso=(1.026, 1.038, 1.030, 0.975, 0.870, 0.720, 0.570, 0.480),
        pinna=[(-0.70, 0.76), (-0.70, 1.005), (-1.02, 0.985), (-1.05, 0.915), (-1.25, 0.900), (-1.47, 0.640)],
        cima=(0.690, 0.686, 0.662, 0.610, 0.530, 0.440, 0.360, 0.290, 0.225),
        labbro=(0.645, 0.605, 0.530, 0.435, 0.345, 0.275, 0.220, 0.180, 0.150),
        fuori=(0.670, 0.725, 0.745, 0.725, 0.660, 0.560, 0.435, 0.300, 0.180),
        scavo=(0.450, 0.450, 0.460, 0.490, 0.530, 0.490, 0.400, 0.285, 0.170),
        morso=0.10, feritoie=0),
    # il muso si ferma prima, sul secondo elemento dell'ala; il labbro di sotto
    # sporge e la pancia resta sollevata dal fondo per tutta la lunghezza
    "mercedes": dict(
        punta=2.875, gobba=0.02, presa=(0.090, 0.088, 0.876, 1.036, 2.0),
        dorso=(1.026, 1.038, 1.032, 0.990, 0.905, 0.760, 0.590, 0.490),
        pinna=[(-0.80, 0.78), (-0.80, 0.990), (-1.25, 0.945), (-1.52, 0.845), (-1.60, 0.640)],
        cima=(0.690, 0.692, 0.688, 0.668, 0.620, 0.545, 0.455, 0.355, 0.260),
        labbro=(0.590, 0.560, 0.520, 0.475, 0.425, 0.360, 0.285, 0.215, 0.165),
        sotto=(0.500, 0.415, 0.320, 0.250, 0.205, 0.170, 0.140, 0.120, 0.115),
        fuori=(0.640, 0.710, 0.742, 0.738, 0.700, 0.620, 0.505, 0.345, 0.190),
        scavo=(0.450, 0.440, 0.430, 0.430, 0.420, 0.390, 0.335, 0.245, 0.155),
        morso=-0.06, feritoie=0),
    # il muso piu' largo, bocche sottili e orizzontali, la pancia che si
    # stringe prestissimo e sotto si riallarga
    "redbull": dict(
        largo=1.28, presa=(0.096, 0.088, 0.880, 1.024, 2.4), fianchi=0.92,
        dorso=(1.014, 1.028, 1.022, 0.970, 0.870, 0.725, 0.570, 0.480),
        pinna=[(-0.70, 0.76), (-0.70, 1.000), (-1.25, 0.960), (-1.60, 0.800), (-1.62, 0.620)],
        cima=(0.685, 0.678, 0.648, 0.592, 0.515, 0.435, 0.360, 0.290, 0.225),
        labbro=(0.638, 0.590, 0.480, 0.355, 0.275, 0.235, 0.205, 0.175, 0.150),
        sotto=(0.570, 0.420, 0.230, 0.130, 0.110, 0.105, 0.100, 0.100, 0.110),
        fuori=(0.660, 0.705, 0.708, 0.668, 0.590, 0.490, 0.385, 0.275, 0.175),
        scavo=(0.430, 0.430, 0.455, 0.540, 0.545, 0.460, 0.360, 0.255, 0.160),
        morso=0.08, feritoie=6),
    # muso largo, presa a triangolo con le due piccole di fianco, pance a tubo
    # col vuoto sotto, e una pinna alta e piatta fino in fondo
    "astonmartin": dict(
        largo=1.24, gobba=0.01, presa=(0.082, 0.048, 0.880, 1.024, 2.0), corna=True, fianchi=0.96,
        dorso=(1.014, 1.030, 1.028, 0.985, 0.890, 0.745, 0.585, 0.490),
        pinna=[(-0.60, 0.78), (-0.60, 1.024), (-1.10, 0.995), (-1.52, 0.950), (-1.62, 0.680)],
        cima=(0.700, 0.702, 0.692, 0.665, 0.615, 0.540, 0.445, 0.345, 0.255),
        labbro=(0.630, 0.610, 0.570, 0.520, 0.460, 0.385, 0.305, 0.225, 0.165),
        sotto=(0.555, 0.480, 0.405, 0.330, 0.270, 0.210, 0.160, 0.125, 0.115),
        fuori=(0.625, 0.675, 0.695, 0.668, 0.612, 0.525, 0.415, 0.295, 0.180),
        scavo=(0.420, 0.410, 0.400, 0.395, 0.385, 0.360, 0.310, 0.235, 0.155),
        morso=0.04, feritoie=8, braccio_dietro=0.10),
    # pance larghissime e basse, col canale scavato sul dorso; davanti la
    # sospensione a tirante, e il coperchio sulle ruote davanti
    "alpine": dict(
        largo=0.96, presa=(0.082, 0.082, 0.884, 1.024, 2.0),
        dorso=(1.014, 1.026, 1.012, 0.960, 0.868, 0.735, 0.580, 0.490),
        pinna=[(-0.70, 0.76), (-0.70, 0.985), (-1.15, 0.920), (-1.50, 0.830), (-1.62, 0.620)],
        cima=(0.690, 0.695, 0.690, 0.660, 0.610, 0.545, 0.465, 0.365, 0.265),
        labbro=(0.570, 0.530, 0.455, 0.390, 0.345, 0.305, 0.260, 0.205, 0.165),
        fuori=(0.630, 0.705, 0.745, 0.750, 0.735, 0.685, 0.585, 0.400, 0.210),
        scavo=(0.470, 0.480, 0.530, 0.590, 0.610, 0.580, 0.490, 0.330, 0.175),
        morso=0.03, canale=0.060, feritoie=0, tirante="tira", coperchi=1),
    # bocca grande col labbro di sotto appena in fuori, fianco alto e la coda
    # che cade arrotondata
    "williams": dict(
        presa=(0.090, 0.090, 0.880, 1.036, 2.0),
        dorso=(1.026, 1.038, 1.030, 0.985, 0.895, 0.750, 0.585, 0.490),
        cima=(0.702, 0.704, 0.698, 0.682, 0.645, 0.580, 0.480, 0.360, 0.255),
        labbro=(0.575, 0.545, 0.485, 0.420, 0.360, 0.305, 0.255, 0.200, 0.160),
        sotto=(0.470, 0.340, 0.200, 0.135, 0.115, 0.105, 0.100, 0.100, 0.110),
        fuori=(0.660, 0.715, 0.742, 0.742, 0.715, 0.640, 0.525, 0.355, 0.195),
        scavo=(0.490, 0.480, 0.480, 0.500, 0.520, 0.500, 0.425, 0.295, 0.165),
        morso=-0.03, feritoie=5),
    # la presa d'aria piu' grande di tutte, le bocche a goccia strette, e la
    # rampa che a meta' pancia cade di colpo
    "racingbulls": dict(
        largo=1.08, presa=(0.118, 0.112, 0.868, 1.034, 3.2), fianchi=1.04,
        dorso=(1.022, 1.036, 1.018, 0.955, 0.850, 0.705, 0.565, 0.480),
        pinna=[(-0.80, 0.76), (-0.80, 0.970), (-1.20, 0.925), (-1.55, 0.860), (-1.63, 0.620)],
        cima=(0.680, 0.686, 0.676, 0.635, 0.545, 0.440, 0.355, 0.285, 0.225),
        labbro=(0.590, 0.555, 0.480, 0.400, 0.330, 0.270, 0.220, 0.180, 0.150),
        sotto=(0.480, 0.350, 0.200, 0.130, 0.110, 0.105, 0.100, 0.100, 0.110),
        fuori=(0.565, 0.665, 0.732, 0.725, 0.660, 0.555, 0.435, 0.300, 0.180),
        scavo=(0.440, 0.440, 0.450, 0.480, 0.500, 0.460, 0.375, 0.270, 0.165),
        morso=0.06, feritoie=5, coperchi=2),
    # bocca squadrata, fianco lungo che cade a picco in coda, la pinna dritta e
    # tagliata, col canale in mezzo alle pance
    "haas": dict(
        largo=1.06, presa=(0.080, 0.078, 0.876, 1.034, 3.0),
        dorso=(1.024, 1.038, 1.032, 0.985, 0.885, 0.735, 0.580, 0.485),
        pinna=[(-0.60, 0.78), (-0.60, 1.028), (-1.05, 0.995), (-1.48, 0.965), (-1.60, 0.680)],
        cima=(0.690, 0.692, 0.688, 0.670, 0.630, 0.570, 0.480, 0.360, 0.250),
        labbro=(0.590, 0.520, 0.400, 0.315, 0.265, 0.240, 0.215, 0.185, 0.155),
        sotto=(0.460, 0.330, 0.180, 0.120, 0.110, 0.105, 0.100, 0.100, 0.110),
        fuori=(0.645, 0.705, 0.738, 0.742, 0.722, 0.665, 0.555, 0.365, 0.195),
        scavo=(0.490, 0.500, 0.560, 0.640, 0.655, 0.610, 0.500, 0.325, 0.170),
        canale=0.045, feritoie=6),
    # bocca stretta e in piedi, e sotto il fianco a becco di pellicano che
    # riempie la pancia fino al fondo
    "audi": dict(
        largo=0.95, presa=(0.068, 0.070, 0.868, 1.034, 3.2),
        dorso=(1.024, 1.038, 1.032, 0.980, 0.865, 0.715, 0.570, 0.480),
        pinna=[(-0.70, 0.76), (-0.70, 1.005), (-1.22, 0.910), (-1.50, 0.830), (-1.56, 0.600)],
        cima=(0.700, 0.696, 0.682, 0.652, 0.605, 0.545, 0.470, 0.365, 0.255),
        labbro=(0.600, 0.500, 0.330, 0.250, 0.225, 0.215, 0.205, 0.180, 0.150),
        sotto=(0.450, 0.330, 0.160, 0.110, 0.105, 0.100, 0.100, 0.100, 0.110),
        fuori=(0.500, 0.600, 0.708, 0.738, 0.725, 0.665, 0.555, 0.365, 0.195),
        scavo=(0.440, 0.490, 0.620, 0.685, 0.680, 0.620, 0.510, 0.330, 0.170), feritoie=9),
    # bocca bassa ma larga, con l'angolo tondo che diventa la spalla; anche qui
    # davanti la sospensione a tirante
    "cadillac": dict(
        largo=1.12, presa=(0.084, 0.080, 0.880, 1.030, 2.4),
        dorso=(1.020, 1.034, 1.026, 0.975, 0.880, 0.740, 0.580, 0.488),
        cima=(0.690, 0.692, 0.680, 0.645, 0.585, 0.505, 0.415, 0.325, 0.240),
        labbro=(0.630, 0.590, 0.510, 0.430, 0.365, 0.305, 0.250, 0.195, 0.155),
        sotto=(0.545, 0.390, 0.215, 0.135, 0.115, 0.105, 0.100, 0.100, 0.110),
        fuori=(0.690, 0.732, 0.748, 0.735, 0.690, 0.610, 0.495, 0.335, 0.190),
        scavo=(0.470, 0.460, 0.460, 0.480, 0.500, 0.475, 0.400, 0.280, 0.165),
        feritoie=5, tirante="tira"),
}


def forma(squadra: str) -> dict:
    return {**_BASE, **FORME.get(squadra, {})}


def muso(f: dict) -> list:
    """La scocca, con il muso della squadra: quello che cambia si spegne prima
    dell'abitacolo, che per regolamento e' uguale per tutti."""
    fuori = []
    for x, wb, wt, y0, y1 in _MUSO:
        quanto = min(1.0, max(0.0, (x - 1.2) / 0.9))
        k = 1.0 + (f["largo"] - 1.0) * quanto
        su = f["gobba"] * max(0.0, 1.0 - abs(x - 1.8) / 1.0)
        if x > 2.2:
            x += (f["punta"] - 2.93) * (x - 2.2) / 0.73
        fuori.append((x, wb * k, wt * k, y0 + su * 0.6, y1 + su))
    return fuori


def cofano(f: dict) -> list:
    dorso = f["dorso"] or [r[4] for r in _COFANO]
    return [(x, wb * (f["fianchi"] if x < -0.3 else 1.0), wt, y0, y)
            for (x, wb, wt, y0, _), y in zip(_COFANO, dorso)]


def pancia(f: dict) -> list:
    """Le nove sezioni della pancia, con le colonne che la squadra riscrive."""
    colonne = [list(c) for c in zip(*_PANCIA)]
    for j, nome in ((2, "fuori"), (3, "sotto"), (4, "scavo"), (5, "labbro"), (6, "cima")):
        if f[nome]:
            colonne[j] = list(f[nome])
    return [tuple(r) for r in zip(*colonne)]


def fianco(squadra: str, x: float) -> float:
    """A che altezza sta, a questa x, la parte della pancia che guarda di lato:
    poco sopra al labbro, prima che la superficie giri verso l'alto."""
    righe = pancia(forma(squadra))
    for a, b in zip(righe, righe[1:]):
        if a[0] >= x >= b[0]:
            t = (a[0] - x) / (a[0] - b[0])
            labbro, cima = (a[j] + (b[j] - a[j]) * t for j in (5, 6))
            return labbro + 0.40 * (cima - labbro)
    return 0.42
