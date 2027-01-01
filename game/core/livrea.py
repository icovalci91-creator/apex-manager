"""Le livree di anno in anno: che disegno porta ogni squadra, e perche' cambia.

Una livrea vera non si rifa' da zero ogni inverno. Di solito la si ritocca: le
stesse forme un po' spostate, un'ala di un altro colore, un filo in piu'. Ogni
tre o quattro anni qualcuno in squadra dice che e' vecchia e si butta via tutto;
e quando cambia il title sponsor la spinta e' piu' forte, perche' chi paga vuole
vedersi. Quello che non cambia e' il colore: una Ferrari resta rossa.

Qui sta solo la decisione, che e' un dizionario piccolo e si salva con la
squadra: il tema, un seme, da quanti inverni lo si ritocca. Come si dipinge lo
sa `ui/livree_temi.py`. I conti escono da partita, squadra e anno, senza
toccare il generatore della partita: guardare le proposte non cambia niente.
"""
from __future__ import annotations

import zlib

PRIMO = 2026                    # l'anno delle livree vere
TEMI = ("lama", "onda", "blocchi", "freccia", "diviso", "scie", "coda", "punta")
NOMI = {"casa": "quella del 2026", "lama": "Lama", "onda": "Onda", "blocchi": "Blocchi",
        "freccia": "Freccia", "diviso": "Due piani", "scie": "Scie", "coda": "Coda",
        "punta": "Muso e cofano", "storica": "Omaggio"}
SCELTE = (("uguale", "Com'era", "Quella dell'anno prima, senza toccare niente."),
          ("evoluzione", "Evoluzione", "Le stesse forme, ritoccate: ali, cerchi, qualche linea."),
          ("rottura", "Rottura", "Un disegno nuovo, coi colori di sempre."),
          ("omaggio", "Omaggio", "Pulita, come si faceva una volta: fondo pieno e una banda."))


def _dado(*chi) -> int:
    return zlib.crc32("|".join(str(x) for x in chi).encode())


def nuova() -> dict:
    return {"tema": "casa", "seme": 0, "passo": 0, "anno": PRIMO, "title": "", "scelta": ""}


def di(team) -> dict:
    return getattr(team, "livrea", None) or nuova()


def proposta(base: dict, scelta: str, chi: str, anno: int, giro: int = 0) -> dict:
    """Il disegno che esce da `base` con quella scelta. `giro` ne chiede un altro."""
    b = {k: base.get(k, v) for k, v in nuova().items()}
    b.update(anno=anno, scelta=scelta)
    if scelta == "evoluzione":
        b["passo"] = int(b["passo"]) + 1
        b["seme"] = int(b["seme"]) if not giro else _dado(b["seme"], "ritocco", giro) % 99991
    elif scelta == "rottura":
        altri = [t for t in TEMI if t != b["tema"]]
        d = _dado(chi, anno, b["seme"], "rottura")
        b.update(tema=altri[(d + giro) % len(altri)], seme=_dado(d, giro) % 99991, passo=0)
    elif scelta == "omaggio":
        b.update(tema="storica", seme=_dado(chi, anno, "omaggio", giro) % 99991, passo=0)
    return b


def _decide(base: dict, chi: str, anno: int, title_nuovo: bool) -> str:
    """Cosa fa una squadra d'inverno, quando non sceglie nessuno."""
    d = _dado(chi, anno, "inverno") % 100
    passo = int(base.get("passo", 0))
    # il primo ritocco quasi sempre, poi la voglia di cambiare cresce
    voglia = (14, 30, 60, 90)[min(3, passo)] + (30 if title_nuovo else 0)
    if d < voglia:
        return "omaggio" if d % 7 == 0 and base.get("tema") != "storica" else "rottura"
    return "evoluzione"


def corso(seme, chi: str, anno: int) -> dict:
    """Dove arriva da sola una livrea partita nel 2026: per chi non ha uno stato
    salvato (le squadre di Formula E, le partite cominciate prima)."""
    b = nuova()
    for a in range(PRIMO + 1, int(anno) + 1):
        k = f"{seme}|{chi}"
        b = proposta(b, _decide(b, k, a, False), k, a)
    return b


def _title(team) -> str:
    return next((d.sponsor for d in team.deals if d.tier == "title"), "")


def inverno(gs) -> list:
    """Anno nuovo, livree nuove. Ritorna le notizie."""
    rotture, msgs = [], []
    for t in gs.teams.values():
        prima = di(t)
        chi, title = f"{gs.seed}|{t.id}", _title(t)
        cambiato = bool(prima.get("title")) and prima["title"] != title
        # a chi gioca non si butta via la macchina: di suo arriva un ritocco, e
        # il resto lo sceglie lui
        scelta = "evoluzione" if t.is_player else _decide(prima, chi, gs.season, cambiato)
        t.livrea = proposta(prima, scelta, chi, gs.season)
        t.livrea["title"] = title
        t.livrea_prima = {k: v for k, v in prima.items()}
        if t.is_player:
            msgs.append(f"La livrea {gs.season} e' pronta: un ritocco a quella di prima. Fino alla "
                        f"prima gara si puo' cambiare in Vettura, Livrea.")
        elif scelta != "evoluzione":
            rotture.append(t.short)
    if rotture:
        msgs.append(f"Livree {gs.season}: si presentano con un disegno nuovo "
                    + ", ".join(rotture) + ". Le altre ritoccano quello di prima.")
    return msgs


def si_cambia(gs) -> tuple:
    """La livrea si presenta prima della prima gara, e poi resta quella."""
    if gs.round > 0:
        return False, "La stagione e' cominciata: la livrea si cambia d'inverno."
    return True, ""


def scegli(gs, team, scelta: str, giro: int = 0) -> tuple:
    ok, why = si_cambia(gs)
    if not ok:
        return False, why
    base = team.livrea_prima or nuova()
    team.livrea_prima = base
    team.livrea = proposta(base, scelta, f"{gs.seed}|{team.id}", gs.season, giro)
    team.livrea["title"] = _title(team)
    return True, f"Livrea {gs.season}: {descrivi(team)}."


def descrivi(team) -> str:
    b = di(team)
    nome = NOMI.get(b["tema"], b["tema"])
    n = int(b["passo"])
    nome = nome[:1].upper() + nome[1:]
    return nome + ("" if not n else ", un ritocco" if n == 1 else f", {n} ritocchi")
