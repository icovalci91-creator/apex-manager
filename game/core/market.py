"""Mercato piloti e staff: trattative, contratti, finestra di mercato."""
from __future__ import annotations

from dataclasses import dataclass

from ..model.people import Driver, Staff, generate_staff
from . import economy
from . import rivalita


# --------------------------------------------------------------- valutazioni
def seat_quality(gs, team) -> float:
    """Quanto e' appetibile un sedile: risultati, struttura, reputazione."""
    pos = gs.position_of(team.id)
    n = len(gs.teams)
    standing = 1.0 - (pos - 1) / max(1, n - 1)
    return 100.0 * (0.45 * standing + 0.30 * (team.reputation / 100.0)
                    + 0.25 * (team.car.rating / 100.0))


# Quanto vale, agli occhi di un pilota, il sedile che ha adesso in Formula E.
# E' un sedile vero - si corre, si vince, si viene pagati - ma la Formula 1 e'
# un'altra cosa, e chi corre in Formula E lo sa meglio di chiunque.
QUALITA_SEDILE_FE = 0.34
# E quanto pesa la telefonata in se'. Non e' il contratto: e' il fatto che a
# chiamare sia una scuderia di Formula 1. Meta' del si' e' gia' li'.
LUSINGATO = 0.50


def in_formula_e(driver: Driver) -> bool:
    """Se il suo volante e' in Formula E, con noi o con una squadra della serie."""
    return getattr(driver, "seat", "") == "formulae"


def driver_interest(gs, driver: Driver, team, salary: float, years: int) -> float:
    """0..1: quanto il pilota gradisce l'offerta."""
    q = seat_quality(gs, team) / 100.0
    cur = gs.teams.get(driver.team)
    elettrico = in_formula_e(driver)
    if cur is not None and not elettrico:
        cur_q = seat_quality(gs, cur) / 100.0
    elif elettrico:
        cur_q = QUALITA_SEDILE_FE
    else:
        cur_q = 0.18
    money = salary / max(0.4, driver.market_value)
    ambition = 0.5 + 0.5 * max(0.0, (driver.potential - driver.overall)) / 20.0
    score = 0.0
    score += 1.45 * (q - cur_q) * ambition
    score += 0.85 * (money - 1.0)
    score += 0.30 * (team.reputation - 70) / 30.0
    score += 0.12 * (3 - abs(years - 3))
    if driver.age > 34:
        score += 0.30 * (money - 1.0)          # i veterani guardano piu' al portafoglio
    if cur is None and not elettrico:
        score += 0.55                          # uno svincolato accetta piu' facilmente
    if elettrico:
        score += LUSINGATO
    score -= 0.20 * max(0, driver.contract_until - gs.season)
    # e chi sta perdendo il duello con il compagno di squadra, in casa: se
    # l'offerta arriva da un'altra squadra la ascolta volentieri, se e' il
    # rinnovo con chi lo sta battendo tutti i weekend gli piace molto meno
    tensione = rivalita.penalita_rinnovo(driver)
    if tensione > 0.0:
        score += tensione if (cur is None or team.id != cur.id) else -tensione
    return max(0.0, min(1.0, 0.5 + score * 0.42))


def buyout_cost(gs, driver: Driver) -> float:
    """Quanto costa portarlo via.

    Se nel contratto c'e' una clausola rescissoria, e' lei a fare il prezzo:
    e' esattamente il senso di averla scritta.
    """
    if getattr(driver, "release_clause", 0.0) > 0.0:
        return round(float(driver.release_clause), 2)
    years = max(0, driver.contract_until - gs.season)
    return round(driver.salary * (0.55 + 0.45 * years), 2)


# Quante volte, riempiendo un sedile, una scuderia del computer si mette a
# guardare in Formula E. Poche: e' un mercato a parte, costa l'indennizzo e a
# quel telefono si arriva solo per un nome che vale la pena.
SGUARDO_ELETTRICO = 0.09
# E quanto conta, per chi guarda, aver vinto quel campionato invece di
# arrivare ultimo. Vale piu' di quanto la scheda del pilota dica da sola.
PESO_TITOLO_FE = 9.0
# E di quanto deve essere meglio del miglior svincolato, per giustificare
# l'indennizzo: uno uguale a uno gratis non lo compra nessuno.
MARGINE_ELETTRICO = 2.5
# Per gli uomini si guarda piu' spesso, ma passa molto meno gente: un tecnico
# di Formula E deve essere migliore di quello che si ha gia' in casa, e quasi
# sempre non lo e'. Il filtro lo fa la bravura, non il caso.
SGUARDO_ELETTRICO_STAFF = 0.40


def indennizzo(gs, driver: Driver, team) -> float:
    """Quanto costa portarlo via a chi ce l'ha adesso, zero se e' gia' nostro.

    Un contratto e' un contratto anche quando e' firmato con una squadra di
    Formula E: quella squadra il pilota lo ha pagato, lo ha fatto crescere e
    non lo regala. E' lo stesso conto che si fa fra due scuderie di Formula 1.
    """
    if driver.team and driver.team != team.id:
        return buyout_cost(gs, driver)
    if getattr(driver, "fe_squadra", ""):
        return buyout_cost(gs, driver)
    return 0.0


def tetto_ingaggi(gs) -> float:
    """Il massimale che il regolamento mette al monte ingaggi dei titolari."""
    return float(gs.regulations.get("driver_salary_cap_musd", 0.0) or 0.0)


def monte_ingaggi(gs, team, escluso: str = "") -> float:
    """Quanto costano gia' i titolari, senza contare chi si sta trattando."""
    tot = 0.0
    for did in team.drivers:
        if did == escluso:
            continue
        d = gs.drivers.get(did)
        if d is not None:
            tot += float(d.salary)
    return round(tot, 2)


def spazio_ingaggi(gs, team, escluso: str = "") -> float:
    """Quanto resta da spendere in stipendi, se c'e' un massimale."""
    tetto = tetto_ingaggi(gs)
    if tetto <= 0:
        return float("inf")
    return round(max(0.0, tetto - monte_ingaggi(gs, team, escluso)), 2)


def offer_contract(gs, team, driver: Driver, salary: float, years: int) -> tuple:
    """Ritorna (esito, messaggio). Esito: accepted | rejected | counter."""
    if len(team.drivers) >= 2 and driver.id not in team.drivers:
        return "rejected", "Hai gia' due piloti sotto contratto: liberane uno prima."
    # il massimale sugli ingaggi, quando c'e', non e' trattabile: la
    # federazione non registra il contratto e il pilota non puo' firmare
    spazio = spazio_ingaggi(gs, team, escluso=driver.id)
    if salary > spazio:
        return "rejected", (f"Fuori dal massimale ingaggi: restano {spazio:.1f} M$ "
                            f"su {tetto_ingaggi(gs):.0f} per il monte piloti.")
    # solo l'indennizzo va pagato subito: lo stipendio e' un impegno annuale
    # che il bilancio spalma sulle gare
    fee = indennizzo(gs, driver, team)
    if fee > 0:
        ok, why = economy.can_afford(team, fee, gs, check_cap=False)
        if not ok:
            return "rejected", why
    interest = driver_interest(gs, driver, team, salary, years)
    roll = gs.rng.random()
    if roll < interest:
        _sign(gs, team, driver, salary, years)
        return "accepted", f"{driver.name} firma per {years} stagioni a {salary:.1f} M$/anno."
    if roll < interest + 0.28:
        want = round(driver.market_value * gs.rng.uniform(1.08, 1.35), 1)
        return "counter", f"{driver.name} ci pensa: chiede {want:.1f} M$/anno."
    return "rejected", f"{driver.name} rifiuta: non ritiene il progetto all'altezza."


# Quanto vale un contratto da riserva rispetto a uno da titolare. Un terzo
# pilota non corre: fa le libere, il simulatore e i test, e aspetta. Si paga
# una frazione, ma proprio per questo chi un volante ce l'ha non firma.
RESERVE_SHARE = 0.30
SEATS = {"titolare": "Titolare", "riserva": "Riserva e collaudatore"}


def seats_of(team, seat: str) -> list:
    return team.drivers if seat == "titolare" else team.reserves


def can_offer_seat(gs, team, driver, seat: str) -> tuple:
    """Se ha senso proporgli quel posto. Ritorna (si puo', perche' no)."""
    if seat not in SEATS:
        return False, "Posto sconosciuto."
    posti = seats_of(team, seat)
    if driver.id in posti:
        return True, ""                   # e' gia' suo: si tratta il rinnovo
    if len(posti) >= 2:
        return False, ("Hai gia' due piloti titolari: liberane uno prima."
                       if seat == "titolare" else
                       "Hai gia' due piloti di riserva.")
    if seat == "riserva":
        altra = gs.teams.get(driver.team)
        if altra is not None and driver.id in altra.drivers:
            return False, (f"{driver.short} ha un volante da titolare in "
                           f"{altra.short}: non lo lascia per fare la riserva.")
        fe_nome = getattr(driver, "fe_squadra", "")
        if fe_nome:
            return False, (f"{driver.short} corre in Formula E con la {fe_nome}: "
                           f"un volante ce l'ha, e non lo lascia per la panchina.")
        if driver.id in team.drivers:
            return False, ("E' un nostro titolare: per mandarlo in panchina basta "
                           "cambiargli posto dalla scheda.")
    return True, ""


def _sign(gs, team, driver: Driver, salary: float, years: int,
          seat: str = "titolare") -> None:
    old = gs.teams.get(driver.team)
    pagato = False
    posti = seats_of(team, seat)
    # un rinnovo non cambia di macchina nessuno, e non si paga l'indennizzo a
    # se stessi: il posto resta dov'era
    rinnovo = old is team and driver.id in posti
    if old is not None and not rinnovo:
        for lista in (old.drivers, old.reserves, old.academy):
            if driver.id in lista:
                lista.remove(driver.id)
                if lista is old.drivers:
                    fee = buyout_cost(gs, driver)
                    team.add_expense(f"Buyout {driver.last}", fee, in_cap=False,
                                     category="cessioni")
                    old.add_income(f"Buyout {driver.last}", fee, category="cessioni")
                    pagato = True
    # Il volante di Formula E. Quello di una squadra della serie e' un
    # contratto vero e si paga; il posto in un programma nostro si libera e
    # basta, che i soldi resterebbero in tasca a noi. In tutti e due i casi
    # quel sedile lo si lascia: la stessa domenica non si corre in due
    # campionati.
    fe_nome = getattr(driver, "fe_squadra", "")
    if fe_nome:
        from . import formulae
        formulae.togli_da_rosa(gs, driver)
        if not pagato:
            fee = buyout_cost(gs, driver)
            team.add_expense(f"Indennizzo {driver.last} ({fe_nome})", fee,
                             in_cap=False, category="cessioni")
            pagato = True
    for t in gs.teams.values():
        if driver.id in (getattr(t, "fe_piloti", None) or []):
            t.fe_piloti = [x if x != driver.id else "" for x in t.fe_piloti]
            if t.id != team.id and not pagato:
                fee = buyout_cost(gs, driver)
                team.add_expense(f"Indennizzo {driver.last}", fee, in_cap=False,
                                 category="cessioni")
                t.add_income(f"Indennizzo {driver.last}", fee, category="cessioni")
                pagato = True
    if driver in gs.free_agents:
        gs.free_agents.remove(driver)
    gs.drivers[driver.id] = driver
    driver.stagioni_fermo = 0
    driver.team = team.id
    driver.salary = salary
    driver.contract_until = gs.season + years
    driver.seat = seat
    driver.contratto_titolare = False
    if driver.id not in posti:
        posti.append(driver.id)


def release_driver(gs, team, driver: Driver) -> tuple:
    fee = buyout_cost(gs, driver)
    ok, why = economy.can_afford(team, fee, gs, check_cap=False)
    if not ok:
        return False, why
    team.add_expense(f"Rescissione {driver.last}", fee, in_cap=False,
                     category="cessioni")
    for lista in (team.drivers, team.reserves):
        if driver.id in lista:
            lista.remove(driver.id)
    driver.team = None
    driver.seat = "titolare"
    driver.contratto_titolare = False
    gs.free_agents.append(driver)
    return True, f"{driver.name} liberato per {fee:.1f} M$."


# ------------------------------------------------- titolari e terzi piloti
# Chi va in panchina non la prende bene, e piu' e' forte peggio la prende:
# un ragazzo lo accetta, uno che si gioca il mondiale no. Chi sale ne guadagna
# un po', ma meno di quanto perde l'altro: la fiducia si toglie in fretta.
PANCHINA_MORALE = 6.0
PANCHINA_PER_PUNTO = 0.6
PANCHINA_MAX = 22.0
PROMOZIONE_MORALE = 6.0


def costo_panchina(driver: Driver) -> float:
    """Quanto morale perde un titolare mandato a fare il terzo pilota."""
    return round(min(PANCHINA_MAX, PANCHINA_MORALE
                     + PANCHINA_PER_PUNTO * max(0.0, driver.overall - 70.0)), 1)


def stipendio_da_titolare(driver: Driver) -> float:
    """Quanto chiede un terzo pilota per salire: il suo, o quanto vale da
    titolare se e' di piu'. Altrimenti basterebbe firmare tutti da riserva,
    al trenta per cento, e poi promuoverli. Chi era titolare e ha il
    contratto da titolare torna su con quello."""
    if getattr(driver, "contratto_titolare", False):
        return round(driver.salary, 2)
    return round(max(driver.salary, driver.market_value), 2)


def _in_formula_e(gs, driver) -> str:
    for t in gs.teams.values():
        if driver.id in (getattr(t, "fe_piloti", None) or []):
            return getattr(t, "fe_nome", "") or "Formula E"
    return getattr(driver, "fe_squadra", "") or ""


def cambia_posto(gs, team, driver: Driver, con: Driver | None = None) -> tuple:
    """Sposta un nostro pilota fra titolari e terzi piloti.

    Con `con` e' uno scambio: i due si danno il cambio e chi sale prende il
    volante - e il numero di macchina - di chi scende. Senza, il pilota passa
    dall'altra parte se li' c'e' un posto libero. Il contratto resta quello:
    stessa scadenza, e chi scende tiene lo stipendio; chi sale lo porta a
    quello da titolare. Ritorna (fatto, messaggio).
    """
    if driver.id in team.drivers:
        giu, su = driver, con
    elif driver.id in team.reserves:
        giu, su = con, driver
    else:
        return False, f"{driver.short} non e' uno dei nostri piloti."
    if con is not None:
        if giu is None or su is None or giu.id not in team.drivers \
                or su.id not in team.reserves:
            return False, "Lo scambio si fa fra un titolare e un terzo pilota."
    elif driver is giu and len(team.reserves) >= 2:
        return False, "Hai gia' due terzi piloti: scegli chi sale al suo posto."
    elif driver is su and len(team.drivers) >= 2:
        return False, "I due volanti sono occupati: scegli chi scende."
    if su is not None:
        fe = _in_formula_e(gs, su)
        if fe:
            return False, (f"{su.short} corre in Formula E con la {fe}: prima "
                           f"liberagli quel sedile.")

    if giu is not None and su is not None:
        i = team.drivers.index(giu.id)
        j = team.reserves.index(su.id)
        team.drivers[i], team.reserves[j] = su.id, giu.id
    elif giu is not None:
        team.drivers.remove(giu.id)
        team.reserves.append(giu.id)
    else:
        team.reserves.remove(su.id)
        team.drivers.append(su.id)

    parti = []
    if giu is not None:
        giu.seat = "riserva"
        giu.contratto_titolare = True
        perso = costo_panchina(giu)
        giu.morale = max(5.0, giu.morale - perso)
        parti.append(f"{giu.name} passa terzo pilota (morale -{perso:.0f})")
    if su is not None:
        su.seat = "titolare"
        su.salary = stipendio_da_titolare(su)
        su.contratto_titolare = False
        su.morale = min(100.0, su.morale + PROMOZIONE_MORALE)
        parti.append(f"{su.name} sale titolare a {su.salary:.1f} M$ l'anno")
    msg = "; ".join(parti) + "."
    if len(team.drivers) < 2:
        msg += " Resta un volante libero: serve un titolare prima della gara."
    return True, msg


# ------------------------------------------------------------------- staff
def staff_interest(gs, team, person: Staff, salary: float) -> float:
    """Da 0 a 1: quante probabilita' ci sono che dica di si'.

    Contano quanto si offre rispetto a quello che vale e il nome della
    squadra: a parita' di stipendio nessuno lascia un posto in cima per
    andare in fondo alla griglia. E vale anche al contrario: chi lavora in
    Formula E, quando lo chiama una scuderia di Formula 1, e' lusingato
    esattamente come lo sarebbe un pilota.
    """
    v = (0.42 + 0.30 * (team.reputation / 100.0)
         + 0.42 * (salary / max(0.2, person.market_value) - 1.0))
    if getattr(person, "fe_squadra", ""):
        v += LUSINGATO * 0.6
    return max(0.05, min(0.95, v))


def valore_staff(gs, person: Staff, role: str) -> float:
    """Quanto vale agli occhi di chi lo sta guardando, non sulla carta.

    E' lo stesso metro che si usa per i piloti: chi ha appena vinto vale piu'
    della sua scheda. Un pilota lo si giudica dalla sua classifica, un capo
    strategia da quella della squadra per cui lavora - e la squadra campione
    di Formula E quel titolo non lo ha vinto da sola. Sulla scheda non cambia
    niente: chi lo prende si porta a casa esattamente gli attributi che ha.
    """
    v = role_score(gs, person, role)
    nome = getattr(person, "fe_squadra", "")
    if nome:
        from . import formulae
        v += PESO_TITOLO_FE * formulae.merito_squadre(gs).get(nome, 0.0)
    return v


def indennizzo_staff(gs, person: Staff, team) -> float:
    """Quanto costa portarlo via a chi ce l'ha adesso, di Formula 1 o di Formula E."""
    if person.team and person.team != team.id:
        return round(person.salary * 0.8, 2)
    if getattr(person, "fe_squadra", ""):
        return round(person.salary * 0.8, 2)
    return 0.0


def hire_staff(gs, team, person: Staff, salary: float, years: int) -> tuple:
    if person.role == "team_principal" and team.is_player:
        return False, "Il team principal si sceglie da Riunioni, nella vista Alla guida."
    ok, why = economy.can_afford(team, salary + indennizzo_staff(gs, person, team), gs)
    if not ok:
        return False, why
    if gs.rng.random() > staff_interest(gs, team, person, salary):
        return False, f"{person.name} declina l'offerta."
    old = gs.teams.get(person.team)
    if old:
        for s in list(old.staff):
            if s.id == person.id:
                old.staff.remove(s)
        fee = round(person.salary * 0.8, 2)
        team.add_expense(f"Indennizzo {person.last}", fee, in_cap=True,
                         category="personale")
    # e chi arrivava dal nucleo tecnico di una squadra di Formula E: quel
    # contratto e' un contratto, e portarlo via costa. Da quella parte si
    # sente: la squadra che lo perde scende di livello finche' non trova
    # qualcuno che valga altrettanto, e qualcuno che valga altrettanto non
    # e' detto che ci sia
    fe_nome = getattr(person, "fe_squadra", "")
    if fe_nome:
        from . import formulae
        formulae.togli_da_nucleo(gs, person)
        fee = round(person.salary * 0.8, 2)
        team.add_expense(f"Indennizzo {person.last} ({fe_nome})", fee, in_cap=True,
                         category="personale")
    if person in gs.free_staff:
        gs.free_staff.remove(person)
    # una sola persona per ruolo (tranne ingegneri e performance)
    if person.role not in ("race_engineer", "performance_engineer"):
        for s in list(team.staff):
            if s.role == person.role:
                team.staff.remove(s)
                s.team = None
                gs.free_staff.append(s)
    if person.role == "team_principal":
        team.consegne = 4                # chi comanda e' cambiato, e ci si mette a capirlo
    person.team = team.id
    person.salary = salary
    person.contract_until = gs.season + years
    team.staff.append(person)
    return True, f"{person.name} entra in squadra come {gs.staff_roles[person.role]['label']}."


def fire_staff(gs, team, person: Staff) -> tuple:
    if person.role == "team_principal" and team.is_player:
        return False, "Il team principal si cambia da Riunioni, nella vista Alla guida."
    fee = round(person.salary * max(0.5, person.contract_until - gs.season), 2)
    ok, why = economy.can_afford(team, fee, gs, check_cap=False)
    if not ok:
        return False, why
    team.add_expense(f"Buonuscita {person.last}", fee, in_cap=False,
                     category="personale")
    team.staff.remove(person)
    person.team = None
    gs.free_staff.append(person)
    return True, f"{person.name} lascia la squadra ({fee:.1f} M$)."


# ------------------------------------------------------- finestra di mercato
def valore_mercato(d) -> float:
    """Quanto vale un pilota per chi deve riempire un sedile: quello che fa
    adesso, quello che puo' diventare, e l'eta'. Un direttore sportivo guarda
    avanti: fra un veterano di trentaquattro anni e un ragazzo di ventidue
    appena sotto di lui sceglie il ragazzo. Prima contava quasi solo la scheda
    di oggi, e la griglia invecchiava di un anno a stagione."""
    return (d.overall + 0.35 * d.potential
            + 1.1 * max(0, 25 - d.age) - 1.5 * max(0, d.age - 31))


def in_scadenza(gs, team) -> list:
    """I piloti di quella squadra che a fine anno sono liberi."""
    return [gs.drivers[x] for x in list(team.drivers) + list(team.reserves)
            if x in gs.drivers and gs.drivers[x].contract_until <= gs.season]


def _scadenza_nostra(gs, team, d, lista) -> str:
    """Un contratto nostro arrivato in fondo.

    Prima non succedeva niente: il pilota restava allo stesso stipendio per
    sempre, e dopo nove stagioni c'era chi correva a cinquant'anni con un
    contratto finito da otto. Se i rinnovi li fa il direttore sportivo, firma
    lui al prezzo di mercato; se li fa il giocatore e non li ha fatti, il
    pilota se ne va.
    """
    if team.contratti_auto:
        quota = RESERVE_SHARE if lista is team.reserves else 1.0
        anni = 1 if d.age >= 33 else gs.rng.randint(1, 3)
        paga = round(max(0.4, d.market_value * quota * gs.rng.uniform(0.95, 1.15)), 1)
        if lista is team.drivers:
            paga = round(min(paga, spazio_ingaggi(gs, team, escluso=d.id)), 1)
        d.salary, d.contract_until = paga, gs.season + anni
        d.contratto_titolare = False
        return (f"Il direttore sportivo rinnova {d.name}: {paga:.1f} M$ l'anno "
                f"fino al {d.contract_until}.")
    lista.remove(d.id)
    d.team = None
    d.seat = "titolare"
    gs.free_agents.append(d)
    return f"{d.name} lascia {team.short}: il contratto e' scaduto e non e' stato rinnovato."


def run_transfer_window(gs) -> list:
    """Movimenti delle scuderie IA fra una stagione e l'altra."""
    news = []
    # contratti scaduti: chi non e' stato rinnovato torna sul mercato
    for team in gs.teams.values():
        for lista in (team.drivers, team.reserves):
            for did in list(lista):
                d = gs.drivers.get(did)
                if not d or d.contract_until > gs.season:
                    continue
                if _smette(gs, d):
                    # a contratto finito c'e' chi non ne firma un altro
                    lista.remove(did)
                    news.append(_appende_il_casco(gs, d))
                    continue
                if team.is_player:
                    news.append(_scadenza_nostra(gs, team, d, lista))
                    continue
                keep = 0.55 + 0.4 * ((d.overall - 78) / 16.0) - 0.25 * max(0, d.age - 35) * 0.1
                # e passati i trentuno si rinnova con meno entusiasmo: c'e'
                # sempre un ragazzo che costa meno e che domani andra' piu' forte
                keep -= 0.07 * max(0, d.age - 31)
                if lista is team.reserves:
                    keep += 0.15          # una riserva costa poco, si tiene volentieri
                # chi sta perdendo il confronto in casa, da tempo, non aspetta
                # che il team lo liberi: se il contratto scade se ne va da solo
                tensione = rivalita.penalita_rinnovo(d)
                keep -= tensione
                if gs.rng.random() < max(0.1, min(0.92, keep)):
                    d.contract_until = gs.season + gs.rng.randint(1, 3)
                    quota = RESERVE_SHARE if lista is team.reserves else 1.0
                    d.salary = round(d.market_value * quota * gs.rng.uniform(0.9, 1.15), 1)
                else:
                    lista.remove(did)
                    d.team = None
                    d.seat = "titolare"
                    gs.free_agents.append(d)
                    if tensione > 0.0:
                        # il team non c'e' piu' su di lui, ma rivale_id resta:
                        # e' con quello che si misura l'attrito, non con la squadra
                        rivale = gs.drivers.get(getattr(d, "rivale_id", ""))
                        chi = rivale.short if rivale else "il compagno di squadra"
                        news.append(f"{d.name} lascia {team.short}: con {chi} non si "
                                   f"correva piu' nella stessa squadra.")
                    else:
                        news.append(f"{d.name} lascia {team.short}.")

    # una squadra maggiore guarda prima nel proprio vivaio: e' a questo che
    # serve avere una seconda squadra nel gruppo
    for team in gs.teams.values():
        sat = [t for t in gs.teams.values() if t.parent_team == team.id]
        if team.is_player or not sat or len(team.drivers) >= 2:
            continue
        pesca = []
        for s2 in sat:
            pesca += [gs.drivers[x] for x in s2.drivers if x in gs.drivers]
        if not pesca:
            continue
        promosso = max(pesca, key=lambda x: x.overall + x.potential * 0.4)
        casa = gs.teams.get(promosso.team)
        if casa and promosso.id in casa.drivers:
            casa.drivers.remove(promosso.id)
        promosso.team = team.id
        promosso.salary = round(promosso.market_value * gs.rng.uniform(1.0, 1.3), 1)
        promosso.contract_until = gs.season + gs.rng.randint(1, 3)
        team.drivers.append(promosso.id)
        news.append(f"{promosso.name} promosso da {casa.short if casa else '-'} "
                    f"a {team.short}.")

    # le scuderie con sedili liberi pescano dal mercato
    order = sorted(gs.teams.values(), key=lambda t: -seat_quality(gs, t))
    for team in order:
        if team.is_player and not team.contratti_auto:
            continue
        while len(team.drivers) < 2 and gs.free_agents:
            pool = sorted(gs.free_agents, key=lambda d: -valore_mercato(d))
            # e ogni tanto si guarda anche in Formula E. Non spesso: costa
            # l'indennizzo, e un direttore sportivo di Formula 1 il telefono
            # lo alza per quel campionato solo quando li' c'e' qualcuno che
            # vale davvero piu' di chi e' rimasto libero
            if gs.rng.random() < SGUARDO_ELETTRICO:
                from . import formulae
                merito = formulae.merito(gs)

                def valore(d):
                    # chi ha vinto in Formula E vale piu' della sua scheda: e'
                    # il campionato che ha appena fatto a parlare per lui
                    return valore_mercato(d) + PESO_TITOLO_FE * merito.get(d.id, 0.0)

                # e deve valerne la pena: pagare l'indennizzo per uno che
                # vale come chi e' gia' libero non lo fa nessuno
                misura = (valore(pool[0]) if pool else 0.0) + MARGINE_ELETTRICO
                fuori = [d for d in gs.drivers.values()
                         if in_formula_e(d) and d.age <= 33 and valore(d) > misura
                         and economy.can_afford(team, buyout_cost(gs, d), gs,
                                                check_cap=False)[0]]
                if fuori:
                    pool = sorted(pool + fuori, key=lambda d: -valore(d))
            pick = None
            fame = economy.spending_appetite(gs, team)
            for cand in pool[:6]:
                # una squadra con la cassa piena si compra il pilota che vuole:
                # e' cosi' che si spiegano gli ingaggi che fanno notizia
                salary = round(cand.market_value * gs.rng.uniform(0.95, 1.2)
                               * (1.0 + 0.40 * fame), 1)
                if driver_interest(gs, cand, team, salary, 2) > gs.rng.random():
                    pick = (cand, salary)
                    break
            if not pick:
                pick = (pool[0], round(pool[0].market_value * 1.25, 1))
            # e anche le altre devono stare nel massimale: chi non ci sta
            # ripiega su un ingaggio piu' basso, ed e' il senso della norma
            spazio = spazio_ingaggi(gs, team)
            pick = (pick[0], round(min(pick[1], spazio), 1)) if spazio < float("inf") else pick
            _sign(gs, team, pick[0], pick[1], gs.rng.randint(1, 3))
            news.append(f"{pick[0].name} firma per {team.short}.")

    from . import ruoli
    # un terzo pilota lo vuole chiunque: costa poco e serve il giorno che
    # serve. Le IA se lo prendono dai giovani rimasti sul mercato
    for team in gs.teams.values():
        if not ruoli.da_solo(gs, team) or team.reserves or not gs.free_agents:
            continue
        pool = sorted((d for d in gs.free_agents if d.age <= 26),
                      key=lambda d: -(d.potential + d.overall * 0.4))
        if not pool or gs.rng.random() > 0.65:
            continue
        scelto = pool[0]
        _sign(gs, team, scelto, round(max(0.4, scelto.market_value * RESERVE_SHARE), 1),
              gs.rng.randint(1, 3), "riserva")
        news.append(f"{scelto.name} terzo pilota di {team.short}.")

    # chi lavora per noi e arriva in fondo al contratto resta, alle condizioni
    # che aveva: trattare ogni due anni con venti persone non e' una decisione
    for s in next((t.staff for t in gs.teams.values() if t.is_player), []):
        if s.contract_until <= gs.season:
            s.contract_until = gs.season + 2

    # ricambio dello staff libero
    from .state import _load
    pool = _load("staff.json")["name_pool"]
    for _ in range(14):
        role = gs.rng.choice(list(gs.staff_roles.keys()))
        lvl = gs.rng.gauss(64.0, 9.0)
        if gs.rng.random() < 0.12:
            lvl = gs.rng.uniform(78.0, 88.0)
        gs.free_staff.append(generate_staff(role, max(46.0, min(90.0, lvl)), gs.rng,
                                            pool, gs.season, None))
    # il mercato resta profondo, ma chi non trova squadra per anni smette:
    # si tengono i migliori e si lascia andare la coda
    gs.free_staff.sort(key=lambda x: -x.market_value)
    del gs.free_staff[150:]
    news += ai_staff_market(gs)
    news += ritiri(gs)
    return news


# ------------------------------------------------------------------ i ritiri
# Prima non smetteva nessuno. Chi perdeva il volante restava svincolato per
# sempre, invecchiando sul mercato: dopo sei stagioni fra i liberi c'era gente
# di quaranta, quarantacinque e cinquant'anni, e l'elenco cresceva di una
# quindicina di nomi l'anno senza che ne uscisse mai uno.
RITIRO_DA = 34            # da qui in poi si comincia a smettere
RITIRO_CERTO = 42         # e a quest'eta' ha smesso chiunque
ANNI_FERMO = 3            # e chi non trova un volante per tre anni cambia mestiere


def _smette(gs, d) -> bool:
    """Se questa e' l'estate in cui appende il casco al chiodo."""
    if d.age >= RITIRO_CERTO:
        return True
    fermo = getattr(d, "stagioni_fermo", 0)
    if fermo >= ANNI_FERMO and d.age >= 27:
        # a ventisette anni, senza volante da tre stagioni, non si e' piu' una
        # promessa: si e' uno che quel treno l'ha perso
        return gs.rng.random() < 0.55
    if fermo >= ANNI_FERMO and d.age >= 24 and d.overall < 80.0:
        # e anche fra i ragazzi: di quelli che salgono dalle categorie minori
        # ne arriva una decina l'anno e i volanti sono venti. Chi a
        # ventiquattro anni non ne ha ancora trovato uno, e non ha il livello,
        # va a correre altrove; chi il livello ce l'ha aspetta il suo turno
        return gs.rng.random() < 0.35
    if d.age < RITIRO_DA:
        return False
    q = (d.age - RITIRO_DA) / float(RITIRO_CERTO - RITIRO_DA)
    # chi e' ancora forte tira avanti piu' a lungo, ed e' giusto cosi': i
    # campioni smettono quando lo decidono loro
    q *= 1.30 - 0.60 * max(0.0, min(1.0, (d.overall - 74.0) / 12.0))
    return gs.rng.random() < max(0.0, min(1.0, q))


def ritiri(gs) -> list:
    """Chi smette di correre, a mercato chiuso.

    La scheda non si butta via: i risultati vecchi cercano ancora quel nome, e
    un campione che ha smesso deve restare nell'albo d'oro. Esce dal mercato
    e basta.
    """
    news = []
    for d in list(gs.free_agents):
        d.stagioni_fermo = getattr(d, "stagioni_fermo", 0) + 1
        if not _smette(gs, d):
            continue
        gs.free_agents.remove(d)
        detto = _appende_il_casco(gs, d)
        if d.age >= RITIRO_DA or d.career_points > 0:
            news.append(detto)
    return news


def _appende_il_casco(gs, d) -> str:
    d.ritirato = True
    d.team = None
    d.seat = "ritirato"
    gs.drivers[d.id] = d
    return f"{d.name} smette di correre a {d.age} anni."


# ------------------------------------------------------- il mercato degli uomini
# I ruoli che spostano davvero qualcosa: da questi escono la forza dei reparti,
# la fiducia nei pacchetti e il modo in cui si legge una gara.
KEY_ROLES = ("technical_director", "head_of_aero", "chief_designer",
             "head_of_powertrain", "head_of_strategy", "chief_mechanic",
             "team_principal")


def role_score(gs, person, role: str) -> float:
    """Quanto vale una persona in quel ruolo, con i pesi del ruolo stesso."""
    if person is None:
        return 0.0
    w = gs.staff_roles.get(role, {}).get("weights", {})
    tot = sum(w.values()) or 1.0
    return round(sum(getattr(person, a, 60.0) * k for a, k in w.items()) / tot, 2)


def ai_staff_market(gs) -> list:
    """Le scuderie del computer si rinforzano anche fuori dalla pista.

    Senza questo l'organigramma delle IA restava quello del primo giorno per
    sempre: potevano accumulare denaro senza nessun modo di trasformarlo in
    ingegneri, che e' poi la leva piu' diretta che ha una squadra per andare
    piu' forte. Chi ha capitale in cassa sceglie per primo e paga di piu', ed
    e' cosi' che nella realta' un reparto si svuota e un altro si riempie.
    """
    news = []
    ruoli = [r for r in KEY_ROLES if r in gs.staff_roles]
    ordine = sorted((t for t in gs.teams.values() if not t.is_player),
                    key=lambda t: -economy.spending_appetite(gs, t))
    for team in ordine:
        fame = economy.spending_appetite(gs, team)
        if fame < 0.20 or gs.rng.random() > 0.25 + 0.55 * fame:
            continue
        # si interviene dove si e' messi peggio, non dove si e' gia' forti
        voti = {r: role_score(gs, team.role(r), r) for r in ruoli}
        if not voti:
            continue
        role = min(voti, key=voti.get)
        candidati = [p for p in gs.free_staff if p.role == role]
        # e ogni tanto si guarda nel nucleo tecnico delle squadre di Formula E,
        # dove per la testa giusta vale la pena pagare l'indennizzo
        if gs.rng.random() < SGUARDO_ELETTRICO_STAFF:
            candidati += [p for p in (getattr(gs, "fe_staff", None) or [])
                          if p.role == role
                          and economy.can_afford(team, indennizzo_staff(gs, p, team),
                                                 gs, check_cap=False)[0]]
        if not candidati:
            continue
        best = max(candidati, key=lambda p: valore_staff(gs, p, role))
        if valore_staff(gs, best, role) < voti[role] + 3.0:
            continue                     # cambiare per cambiare non serve
        salario = round(best.market_value * (1.05 + 0.35 * fame), 2)
        ok, _msg = hire_staff(gs, team, best, salario, gs.rng.randint(2, 4))
        if ok:
            news.append(f"{team.short}: {best.name} arriva come "
                        f"{gs.staff_roles[role]['label']} ({salario:.1f} M$).")
    return news


# quanti fra i ragazzi che salgono ogni anno sono fuori scala
FENOMENI = 0.08


def new_talents(gs) -> list:
    """Giovani promesse che salgono dalle categorie minori."""
    from .state import _load
    pool = _load("staff.json")["name_pool"]
    out = []
    for _ in range(gs.rng.randint(5, 9)):
        first = gs.rng.choice(pool["first"])
        last = gs.rng.choice(pool["last"])
        # escono dalla Formula 2: non sono ancora da titolare, ma i migliori
        # ci arrivano in un paio di stagioni
        base = gs.rng.uniform(72, 81)
        fenomeno = gs.rng.random() < FENOMENI
        if fenomeno:
            # e ogni tanto ne arriva uno fuori scala, gia' pronto a diciannove
            # anni e destinato a vincere: senza, i campioni di oggi restavano i
            # piu' forti per dieci anni perche' nessuno arrivava a raggiungerli
            base = gs.rng.uniform(79, 83)
        d = Driver(
            id=f"{last.lower()}{gs.rng.randrange(100, 999)}", first=first, last=last,
            nat=gs.rng.choice(["IT", "GB", "FR", "DE", "ES", "BR", "JP", "US", "NL", "AR"]),
            age=gs.rng.randint(18, 21), number=gs.rng.randint(20, 99), team=None,
            pace=base + gs.rng.uniform(-3, 4), racecraft=base - gs.rng.uniform(2, 7),
            consistency=base - gs.rng.uniform(4, 10), tyre_mgmt=base - gs.rng.uniform(2, 8),
            wet=base - gs.rng.uniform(0, 6), feedback=base - gs.rng.uniform(2, 8),
            aggression=gs.rng.uniform(60, 85), stamina=gs.rng.uniform(80, 92),
            estro=gs.rng.uniform(45, 92),
            potential=(gs.rng.uniform(94, 98) if fenomeno
                       else min(97.0, base + gs.rng.uniform(6, 18))),
            marketability=gs.rng.uniform(35, 65), salary=gs.rng.uniform(0.8, 1.8),
            contract_until=gs.season,
        )
        gs.free_agents.append(d)
        out.append(d)
    return out


# =========================================================== trattative vere
@dataclass
class Offer:
    """Un contratto sul tavolo: non solo quanto, ma come."""
    salary: float = 5.0
    years: int = 2
    bonus_win: float = 0.0
    bonus_podium: float = 0.0
    bonus_points: float = 0.0
    release_clause: float = 0.0

    def copy(self) -> "Offer":
        return Offer(self.salary, self.years, self.bonus_win, self.bonus_podium,
                     self.bonus_points, self.release_clause)


@dataclass
class Negotiation:
    driver_id: str
    team_id: str
    offer: Offer
    demand: Offer
    rounds: int = 0
    patience: int = 4
    state: str = "aperta"          # aperta | accordo | rotta
    seat: str = "titolare"         # per quale posto si sta trattando
    last: str = ""

    @property
    def open(self) -> bool:
        return self.state == "aperta"


def season_outlook(gs, team) -> tuple:
    """Quante vittorie, podi e punti ci si aspetta da quel sedile in un anno.

    Serve a dare un prezzo ai bonus: promettere un milione a vittoria vale
    molto in una squadra che ne vince dieci e quasi niente in fondo alla
    griglia. E' il motivo per cui i bonus non sono soldi gratis.
    """
    rank = sorted(gs.teams.values(), key=lambda t: -t.car.rating)
    idx = [t.id for t in rank].index(team.id)
    n = max(1, len(gs.tracks))
    share = max(0.0, 1.0 - idx / max(1.0, len(rank) - 1))     # 1 il migliore, 0 l'ultimo
    # esponenti alti di proposito: in Formula 1 vittorie e podi si concentrano
    # in cima, e un sedile di meta' gruppo non ne vede quasi
    wins = n * 0.62 * share ** 5.0
    podiums = n * 1.40 * share ** 4.0
    points = 30.0 * n * share ** 3.5 + 6.0
    return wins, podiums, points


def offer_value(gs, team, driver, offer: Offer) -> float:
    """Quanto vale l'offerta per il pilota, in milioni all'anno.

    Ai bonus si dà il valore atteso, non quello nominale, e la clausola pesa
    in negativo quando è alta: essere incatenati costa, poter andarsene vale.
    """
    wins, podiums, points = season_outlook(gs, team)
    val = offer.salary
    val += offer.bonus_win * wins
    val += offer.bonus_podium * podiums
    val += offer.bonus_points * points
    fair = max(1.0, offer.salary * 2.5)
    if offer.release_clause <= 0.0:
        val -= 0.10 * offer.salary            # nessuna via d'uscita: piccolo sconto
    else:
        val += 0.14 * offer.salary * (1.0 - min(2.0, offer.release_clause / fair))
    return val


def opening_demand(gs, team, driver, seat: str = "titolare") -> Offer:
    """Da dove parte il pilota: chiede piu' del suo valore, come sempre."""
    q = seat_quality(gs, team) / 100.0
    ambition = 1.0 + 0.35 * max(0.0, driver.potential - driver.overall) / 20.0
    greed = 1.30 - 0.35 * q                    # in una squadra forte si accontenta
    base = driver.market_value * greed * ambition
    if seat == "riserva":
        # non corre, quindi costa poco: ma chi vale tanto vuole comunque essere
        # pagato per stare fermo, e piu' vale piu' storce il naso
        base *= RESERVE_SHARE * (1.0 + 0.9 * max(0.0, driver.overall - 74.0) / 20.0)
    wins, podiums, points = season_outlook(gs, team)
    return Offer(
        salary=round(base * 0.80, 1),
        years=2 if driver.age < 33 else 1,
        bonus_win=round(base * 0.10 / max(1.0, wins), 2),
        bonus_podium=round(base * 0.06 / max(1.0, podiums), 2),
        bonus_points=round(base * 0.04 / max(1.0, points), 3),
        release_clause=round(base * 2.2, 1),
    )


def open_negotiation(gs, team, driver, seat: str = "titolare") -> Negotiation:
    demand = opening_demand(gs, team, driver, seat)
    neg = Negotiation(driver_id=driver.id, team_id=team.id,
                      offer=demand.copy(), demand=demand, seat=seat,
                      patience=3 + int(driver.consistency > 85)
                               + int(driver.team is None
                                     and not getattr(driver, "fe_squadra", "")))
    tot = offer_value(gs, team, driver, demand)
    posto = "da titolare" if seat == "titolare" else "da riserva"
    neg.last = (f"{driver.name} apre a {demand.salary:.1f} M$ di fisso per "
                f"{demand.years} stagioni {posto}: col resto del pacchetto vale "
                f"{tot:.1f} M$ l'anno.")
    return neg


def demand_value(gs, team, driver, neg: "Negotiation") -> float:
    """Quanto vale, tutto compreso, quello che il pilota chiede adesso."""
    return offer_value(gs, team, driver, neg.demand)


def propose(gs, team, driver, neg: Negotiation, offer: Offer) -> Negotiation:
    """Presenta un'offerta e raccoglie la risposta del pilota."""
    if not neg.open:
        return neg
    neg.offer = offer.copy()
    neg.rounds += 1
    want = offer_value(gs, team, driver, neg.demand)
    give = offer_value(gs, team, driver, offer)
    ratio = give / max(0.1, want)

    if offer.years > neg.demand.years + 2:
        ratio *= 0.94                          # troppo lungo: si sente legato
    if driver.team and driver.team != team.id:
        cur = gs.teams.get(driver.team)
        if cur and seat_quality(gs, cur) > seat_quality(gs, team) + 12:
            ratio *= 0.90                      # lascerebbe un sedile migliore

    if ratio >= 0.98:
        _sign_offer(gs, team, driver, offer, neg.seat)
        neg.state = "accordo"
        posto = "da titolare" if neg.seat == "titolare" else "come riserva"
        neg.last = (f"{driver.name} firma {posto}: {offer.salary:.1f} M$ per "
                    f"{offer.years} stagioni.")
        return neg

    if neg.rounds >= neg.patience:
        neg.state = "rotta"
        neg.last = f"{driver.name} chiude la trattativa: troppa distanza."
        return neg

    # concede qualcosa, ma meno se l'offerta e' lontana
    give_up = 0.10 if ratio > 0.88 else (0.05 if ratio > 0.72 else 0.02)
    neg.demand.salary = round(max(0.5, neg.demand.salary * (1.0 - give_up)), 1)
    neg.demand.release_clause = round(neg.demand.release_clause * (1.0 - give_up * 0.5), 1)
    gap = (1.0 - ratio) * 100.0
    now = offer_value(gs, team, driver, neg.demand)
    if ratio > 0.88:
        neg.last = (f"{driver.name}: ci siamo quasi, manca il {gap:.0f}%. "
                    f"Scenderebbe a {now:.1f} M$ complessivi.")
    elif ratio > 0.72:
        neg.last = (f"{driver.name}: non ci siamo, manca il {gap:.0f}%. "
                    f"Chiede {now:.1f} M$ complessivi.")
    else:
        neg.last = (f"{driver.name} giudica l'offerta fuori mercato ({gap:.0f}% "
                    f"sotto). Chiede {now:.1f} M$ complessivi.")
    return neg


def _sign_offer(gs, team, driver, offer: Offer, seat: str = "titolare") -> None:
    _sign(gs, team, driver, offer.salary, offer.years, seat)
    driver.bonus_win = offer.bonus_win
    driver.bonus_podium = offer.bonus_podium
    driver.bonus_points = offer.bonus_points
    driver.release_clause = offer.release_clause
