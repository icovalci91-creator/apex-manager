"""Chi si siede al muretto: il passaggio di consegne del team principal.

Il proprietario puo' prendersi quel posto quando vuole, e da li' in poi non ha
piu' un parafulmine: i risultati pesano su di lui. Tornare indietro e' la parte
difficile, perche' serve qualcuno all'altezza e quel qualcuno deve anche dire di
si'. Si guarda chi e' libero e chi lavora da altri, ci si parla, e solo parlando
si capisce quanto vale davvero, che carattere ha e che cosa vuole in cambio.

Nessun passaggio e' indolore: per qualche gara la fabbrica aspetta di capire chi
comanda. Vale per tutti, anche quando a cambiare e' una squadra del computer.
"""
from __future__ import annotations

from ..model.people import Staff
from . import intesa, ruoli

IO = "io_principal"      # chi gioca, quando al muretto ci si siede lui
GARE_NUOVO = 4           # quanto ci mette la fabbrica a fidarsi di uno nuovo
GARE_VICE = 2            # e se chi c'era resta ad aiutare
COLLOQUI = 3             # quanti se ne fanno fra una gara e l'altra
OFFESO = 4               # gare prima di poter richiamare chi ha detto di no
BRAVO = 84.0             # fin dove si impara il mestiere facendolo

RICHIESTE = {
    "mani": ("Mani libere", "Per sei gare le decisioni sul tavolo tecnico non si toccano"),
    "obiettivo": ("Un obiettivo onesto", "Quest'anno non gli si puo' chiedere di piu' "
                                          "di quello che vale la macchina"),
    "soldi": ("Un ingaggio da grande firma", "Il venticinque per cento in piu' del suo valore"),
}
_VUOLE = {"testardo": "mani", "diretto": "mani", "metodico": "obiettivo",
          "riservato": "obiettivo", "creativo": "soldi", "diplomatico": "soldi"}


def _adesso(gs) -> int:
    return gs.season * 100 + gs.round


def ricerca(gs) -> dict:
    r = gs.ricerca
    for k, v in (("visti", []), ("no", {}), ("quando", -1), ("fatti", 0)):
        r.setdefault(k, v)
    return r


def sono_io(team) -> bool:
    s = team.role("team_principal")
    return bool(s and s.id == IO)


def valore(gs, persona) -> float:
    from . import market
    return market.role_score(gs, persona, "team_principal")


def soglia(team) -> float:
    """Sotto questo voto la squadra non lo seguirebbe: piu' e' grande, piu' pretende."""
    return round(66.0 + 0.15 * team.reputation, 1)


def all_altezza(gs, persona) -> bool:
    return valore(gs, persona) >= soglia(gs.player)


def forbice(gs, persona) -> tuple:
    """Quello che si sa di lui prima di averci parlato: una forbice larga."""
    v = valore(gs, persona)
    if persona.id in ricerca(gs)["visti"] or persona.team == gs.player_team:
        return v, v
    storta = (intesa._caso(f"voce|{persona.id}") - 0.5) * 8.0
    return max(40.0, v + storta - 6.0), min(99.0, v + storta + 6.0)


def richiesta(persona) -> str:
    return _VUOLE.get(intesa.carattere(persona), "soldi")


def ingaggio(persona) -> float:
    base = max(persona.market_value, 0.9 * persona.salary, 0.8)
    return round(base * (1.25 if richiesta(persona) == "soldi" else 1.0), 2)


def costo(gs, persona) -> float:
    """Quello che si paga il giorno della firma a chi ce l'ha adesso."""
    from . import market
    return market.indennizzo_staff(gs, persona, gs.player)


def voglia(gs, persona) -> float:
    """Quanto e' probabile che accetti, da zero a uno."""
    from . import market
    v = market.staff_interest(gs, gs.player, persona, ingaggio(persona)) + 0.12
    # chi vale molto piu' di quello che la squadra puo' offrire guarda piu' in alto
    v -= 0.025 * max(0.0, valore(gs, persona) - soglia(gs.player) - 5.0)
    altra = gs.teams.get(persona.team or "")
    if altra is not None and altra is not gs.player:
        v -= 0.42 + 0.012 * max(0.0, altra.reputation - gs.player.reputation)
    return max(0.03, min(0.92, v))


def parole_voglia(v: float) -> str:
    return ("non aspetta altro" if v > 0.75 else "ci sta pensando sul serio" if v > 0.55 else
            "e' incerto" if v > 0.35 else "difficile che venga" if v > 0.15 else
            "quasi impossibile")


def candidati(gs) -> list:
    """Chi potrebbe guidare la squadra, dal piu' quotato."""
    fuori = [s for s in gs.free_staff if s.role == "team_principal"]
    fuori += [s for t in gs.teams.values() if t is not gs.player
              for s in t.staff if s.role == "team_principal" and s.id != IO]
    return sorted(fuori, key=lambda s: (-sum(forbice(gs, s)), s.id))


def colloqui_rimasti(gs) -> int:
    r = ricerca(gs)
    return COLLOQUI - (r["fatti"] if r["quando"] == _adesso(gs) else 0)


def colloquio(gs, persona) -> tuple:
    r = ricerca(gs)
    if persona.id in r["visti"]:
        return False, "Vi siete gia' parlati."
    if colloqui_rimasti(gs) <= 0:
        return False, "Per questa settimana basta: dopo la prossima gara se ne fanno altri."
    if r["quando"] != _adesso(gs):
        r["quando"], r["fatti"] = _adesso(gs), 0
    r["fatti"] += 1
    r["visti"].append(persona.id)
    return True, (f"{persona.name}: " + ("e' all'altezza della squadra."
                  if all_altezza(gs, persona) else "bravo, ma non basta per questa squadra."))


def _bloccato(gs) -> str:
    if ruoli.solo_principal(gs):
        return "Il team principal lo sceglie il proprietario."
    if gs.weekend is not None:
        return "Non a meta' di un fine settimana di gara."
    if gs.player.consegne > 0:
        return (f"La squadra si sta ancora abituando all'ultimo cambio: "
                f"{gs.player.consegne} gare.")
    return ""


def ha_detto_no(gs, persona) -> bool:
    return ricerca(gs)["no"].get(persona.id, -99) > _adesso(gs) - OFFESO


def puo_proporre(gs, persona) -> tuple:
    from . import economy
    why = _bloccato(gs)
    if why:
        return False, why
    if persona.id not in ricerca(gs)["visti"]:
        return False, "Prima ci si parla."
    if not all_altezza(gs, persona):
        return False, "Non e' all'altezza: i tecnici non lo seguirebbero."
    if ha_detto_no(gs, persona):
        return False, "Ti ha appena detto di no: serve tempo."
    spesa = ingaggio(persona) + costo(gs, persona) + buonuscita(gs)
    return economy.can_afford(gs.player, spesa, gs, check_cap=False)


def buonuscita(gs) -> float:
    """Quello che spetta a chi c'e' adesso, se se ne va prima della scadenza."""
    s = gs.player.role("team_principal")
    if s is None or s.id == IO:
        return 0.0
    return round(s.salary * max(0.5, s.contract_until - gs.season), 2)


def _congeda(gs, paga: bool) -> str:
    """Chi c'e' adesso lascia l'ufficio. Torna il suo nome."""
    t, s = gs.player, gs.player.role("team_principal")
    if s is None:
        return ""
    if paga and s.id != IO:
        t.add_expense(f"Buonuscita {s.last}", buonuscita(gs), in_cap=False,
                      category="personale")
    t.staff.remove(s)
    if s.id == IO:
        # quello che si e' imparato resta, per la prossima volta
        ricerca(gs)["io"] = s.to_dict()
        return ""
    s.team = None
    gs.free_staff.append(s)
    return s.name


def _io(gs) -> Staff:
    vecchio = ricerca(gs).get("io")
    s = Staff.from_dict(vecchio) if vecchio else Staff(
        id=IO, first="Tu", last="", nat="", age=45, team=None, role="team_principal",
        aero=58, mechanical=58, powertrain=56, development=62, reliability=60, strategy=64,
        analysis=62, communication=68, management=68, scouting=62)
    s.team, s.salary, s.contract_until = gs.player_team, 0.0, 9999
    return s


def prendi_il_posto(gs, vice: bool) -> tuple:
    """Il proprietario diventa anche team principal."""
    from . import economy
    if not ruoli.solo_proprietario(gs):
        return False, "Quel posto e' gia' tuo."
    why = _bloccato(gs)
    if why:
        return False, why
    t, c = gs.player, gs.player.role("team_principal")
    if vice and c is not None:
        # resta, ma sa di essere stato messo da parte
        c.morale = max(5.0, c.morale - 15.0)
        ricerca(gs)["vice"] = c.id
        chi = f"{c.name} resta al tuo fianco come vice."
    else:
        ok, why = economy.can_afford(t, buonuscita(gs), gs, check_cap=False)
        if not ok:
            return False, why
        nome = _congeda(gs, True)
        t.staff.append(_io(gs))
        chi = f"{nome} lascia la squadra." if nome else ""
    t.consegne = GARE_VICE if vice and c is not None else GARE_NUOVO
    _cambia(gs, "entrambi")
    return True, f"Da oggi al muretto ci sei tu, e del risultato rispondi tu. {chi}".strip()


def _cambia(gs, ruolo: str) -> None:
    vecchio = ruoli.accordo(gs)["obiettivo"]
    prima, gs.ruolo = gs.ruolo, ruolo
    gs.accordo = {}
    a = ruoli.accordo(gs)
    # l'obiettivo di chi ha messo i soldi non cambia perche' cambia la persona
    a["obiettivo"] = vecchio
    gs.player.autorita = 74.0
    ruoli.applica(gs, prima)


def vice(gs):
    """Chi guidava prima e adesso aiuta: e' il candidato piu' vicino."""
    s = gs.player.role("team_principal")
    return s if s is not None and s.id != IO and gs.ruolo == "entrambi" else None


def lascia_al_vice(gs) -> tuple:
    """Si torna solo proprietari ridando il posto a chi e' gia' in casa."""
    s = vice(gs)
    if s is None:
        return False, "In casa non c'e' nessuno pronto: va cercato fuori."
    why = _bloccato(gs)
    if why:
        return False, why
    if not all_altezza(gs, s):
        return False, f"{s.name} non e' all'altezza: serve qualcun altro."
    s.morale = min(100.0, s.morale + 12.0)
    ricerca(gs).pop("vice", None)
    _cambia(gs, "proprietario")
    gs.player.consegne = 1
    return True, f"La squadra torna a {s.name}. Tu resti il proprietario."


def proponi(gs, persona) -> tuple:
    """L'offerta vera. Se accetta, il posto e' suo e tu sei solo proprietario."""
    ok, why = puo_proporre(gs, persona)
    if not ok:
        return False, why
    r, t = ricerca(gs), gs.player
    if gs.rng.random() > voglia(gs, persona):
        r["no"][persona.id] = _adesso(gs)
        return False, f"{persona.name} ringrazia, ma per adesso dice di no."
    altra = gs.teams.get(persona.team or "")
    paga, multa = ingaggio(persona), costo(gs, persona)
    via = _congeda(gs, True)
    if multa:
        t.add_expense(f"Indennizzo {persona.last}", multa, in_cap=False, category="personale")
    if altra is not None:
        altra.staff.remove(persona)
    elif persona in gs.free_staff:
        gs.free_staff.remove(persona)
    persona.team, persona.salary = t.id, paga
    persona.contract_until = gs.season + 3
    persona.morale = 80.0
    t.staff.append(persona)
    if altra is not None:
        _sostituisci(gs, altra)
    r.pop("vice", None)
    _cambia(gs, "proprietario")
    a = ruoli.accordo(gs)
    vuole = richiesta(persona)
    if vuole == "mani":
        a["mani"] = 6
    elif vuole == "obiettivo":
        a["tetto"] = ruoli.obiettivo_giusto(gs, t)
        a["obiettivo"] = max(a["obiettivo"], a["tetto"])
    t.consegne = GARE_NUOVO
    msg = f"{persona.name} e' il nuovo team principal. Tu torni a fare solo il proprietario."
    return True, msg + (f" {via} lascia la squadra." if via else "")


def _sostituisci(gs, team) -> None:
    """A chi si e' visto portare via il capo serve qualcuno prima di domenica."""
    liberi = [s for s in gs.free_staff if s.role == "team_principal"]
    if not liberi:
        return
    meta = soglia(team)
    # si prende chi sta meglio in quella squadra, non per forza il piu' bravo:
    # un nome troppo grande in fondo alla griglia non ci va
    s = min(liberi, key=lambda p: (abs(valore(gs, p) - meta - 2.0), p.id))
    gs.free_staff.remove(s)
    s.team, s.salary = team.id, round(s.market_value * 1.1, 2)
    s.contract_until = gs.season + 2
    team.staff.append(s)
    team.consegne = GARE_NUOVO
    gs.push(f"{team.short}: {s.name} e' il nuovo team principal.", "mercato")


# --------------------------------------------------------------- il calendario
def dopo_gara(gs) -> list:
    for t in gs.teams.values():
        t.consegne = max(0, t.consegne - 1)
    a, t = ruoli.accordo(gs), gs.player
    if a.get("mani"):
        a["mani"] -= 1
    if sono_io(t):
        # il mestiere si impara la domenica, e di piu' quando le cose vanno
        s = t.role("team_principal")
        passo = 0.40 if gs.position_of(t.id) <= a["obiettivo"] else 0.22
        for k in ("management", "communication", "strategy", "analysis"):
            v = getattr(s, k)
            setattr(s, k, round(v + passo * max(0.0, (BRAVO - v) / 16.0), 2))
    return []


def fine_stagione(gs, centrato: bool) -> list:
    """Chi guida la squadra ci mette la faccia, e chi e' stato messo da parte
    d'inverno si guarda intorno."""
    t, msgs = gs.player, []
    ricerca(gs)["no"].clear()
    if gs.ruolo == "entrambi":
        t.reputation = round(max(20.0, min(99.0, t.reputation + (0.8 if centrato else -0.8))), 2)
        msgs.append("Obiettivo centrato, e il merito e' tuo: la squadra ha piu' credito."
                    if centrato else
                    "Obiettivo mancato. Al muretto c'eri tu, e il conto lo paga il nome "
                    "della squadra.")
    s = vice(gs)
    if s is not None and ricerca(gs).get("vice") == s.id and gs.rng.random() < 0.45:
        t.staff.remove(s)
        s.team = None
        gs.free_staff.append(s)
        t.staff.append(_io(gs))
        ricerca(gs).pop("vice", None)
        msgs.append(f"{s.name} non vuole fare il vice un altro anno: se ne va, e al muretto "
                    f"resti da solo.")
    return msgs
