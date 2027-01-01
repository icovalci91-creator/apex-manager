# Apex Manager

Manager di Formula 1 in 2D scritto in Python + Pygame. Stagione 2026, 11 scuderie,
24 gran premi, sviluppo vettura, mercato piloti e staff, infrastrutture e votazioni
in Commissione F1.

## Avvio

```bash
python main.py
```

Prima installazione delle dipendenze:

```bash
python -m pip install -r requirements.txt
```

Ogni cifra che si sceglie ha i due pulsantini ai lati del cursore: un clic vale un passo,
tenendoli premuti si accelera, e la rotellina sopra la barra fa la stessa cosa. Il passo si
ricava dal formato del numero - se si legge con due decimali, il passo non e' mai piu'
grosso di quello che si vede - e i valori restano sempre multipli tondi, cosi' l'ingaggio
si ferma a 26.5 M$ e non a 26.4837.

**Alta definizione.** Il gioco si disegna alla risoluzione vera dello schermo. Prima su un
monitor con lo scaling di Windows al 125 o 150% era Windows a ingrandire la finestra,
stirandola e sfocando tutto; adesso il gioco dice a Windows che l'ingrandimento lo fa da
se' (`game/ui/hd.py`) e disegna su una tela grande quanto lo schermo vero: le pagine
continuano a ragionare in pixel "logici", ma scritte, linee, cerchi, pannelli, barre e la
vista 3D escono al corpo e alla risoluzione veri, netti. Solo le luci e le ombre, che sono
morbide comunque, si ingrandiscono. La finestra si apre grande quasi quanto lo schermo;
**F11** passa allo schermo intero.

La scala la sceglie il gioco - quella di Windows, oppure quella che porta l'altezza attorno
ai 1080 pixel logici, cosi' su un monitor 1440p o 4K le scritte non diventano minuscole -
o chi gioca, dal menu iniziale e da quello della partita: **Scala** (automatica, 100%,
125%, 150%, 175%, 200%...) e **Schermo intero**, che restano salvati. Sotto una finestra
logica di 1180x680 la scala scende da sola, perche' i pannelli non starebbero piu' in piedi.
Nel browser non c'e' niente di tutto questo: li' ci pensa il browser.

## La grafica

Le schermate sono lastre di vetro sotto le luci di uno studio televisivo: lo sfondo si muove
piano - una luce del colore della scuderia che respira, le scie che passano, la trama della
fibra di carbonio - e i pannelli grandi lo lasciano intravedere, con un'ombra morbida che li
stacca l'uno dall'altro. I pulsanti si accendono sotto al mouse, fanno l'onda dove si clicca
e quelli principali hanno un riflesso che ci passa sopra ogni tanto; le barre dei valori
crescono quando si apre una pagina e hanno la punta accesa, e i numeri grandi contano fino al
loro valore - quelli della barra in alto scorrono quando cambiano, cosi' i punti di una gara
si vedono salire. Ogni pagina ha la sua intestazione, come un sottopancia televisivo: il
distintivo acceso, la famiglia, il nome grande che entra da sinistra e a cosa serve la
pagina. Da una schermata all'altra passa una lama del colore della squadra.

E poi ci sono i momenti: il menu con un circuito vero che ci gira dietro e una luce che lo
percorre, **il semaforo della partenza** - cinque rosse, un'attesa che nessuno conosce, e via
(un clic sulla mappa lo salta) - e **la bandiera a scacchi** con il nome del vincitore, con i
coriandoli se una delle nostre e' sul podio. Vale per il gran premio, la sprint e l'E-Prix.

**Si legge.** Il testo e' in **Nunito**, un carattere tondo e moderno con le lettere aperte,
e nessuna scritta scende sotto gli 11 pixel: quelle che prima erano da 9 o 10 crescono, e i
pulsanti sono pillole con gli angoli tondi. Le sezioni della barra a sinistra sono sette, con
il nome intero e grande: dentro ognuna, le schede in cima alla pagina (vedi sotto). Le pagine
con molte cose - piloti, staff - non si dividono piu' in tre colonne strette: la prima
schermata e' una lista larga quanto la pagina, e un clic su un nome apre la sua scheda a tutto
schermo, con **Torna** per tornare indietro. Su una finestra stretta i pannelli di una scheda
si mettono uno sopra l'altro e la pagina scorre.

Tutto quello che si puo' preparare una volta si prepara una volta: a 1600x900 una schermata
del quartier generale costa 8-9 millesimi a fotogramma. Nel browser lo sfondo resta fermo.

## Vista 3D delle sessioni

Su PC le prove, le qualifiche e la gara - e l'E-Prix - si guardano anche in 3D: il circuito
dall'elicottero, disegnato come una foto da satellite ridisegnata a mano, con le
macchine che restano i pallini di sempre. I pulsanti **2D** e **3D** stanno in alto a
sinistra sulla mappa. Si trascina col tasto sinistro per girare la ripresa, col destro
per spostarla, e la rotellina avvicina.

Il tracciato, i dislivelli e la corsia box vengono dagli stessi dati della mappa 2D.
Attorno c'e' un ambiente per circuito - campagna a campi con le siepi, bosco, citta' a
isolati, deserto, dune - con l'acqua dove c'e' davvero (il lago di Albert Park, il mare
di Monaco), paddock, parcheggi, tribune con la folla. Le ombre sono vere, le nuvole
passano e lasciano la loro ombra, di notte si accendono i fari e con la pioggia il
cielo si chiude e l'asfalto luccica.

Anche i circuiti senza traccia GPS - quelli di Formula E, i candidati disegnati a mano, le
piste private - hanno la loro pianta in metri: il layout scritto a mano si chiude con le
correzioni piu' piccole possibili (un po' di lunghezza ai rettilinei, un po' di angolo alle
curve, mai il raggio), cosi' i rettilinei restano dritti e le curve restano curve. Le
cittadine corrono fra i muri, con i palazzi fino alle reti e il mare dove c'e'; Tempelhof
sta sul piazzale dell'aeroporto, con il terminal e le piste di volo.

Da vicino le macchine smettono di essere pallini: quando la ripresa si avvicina compare la
monoposto, costruita dal codice sulle quote del regolamento 2026 (`game/ui/monoposto_viva.py`) -
muso, halo e casco, pance scavate, i deviatori davanti alle pance, fondo con il diffusore,
ala davanti con due flap, ala dietro a tre elementi con le luci nelle paratie e senza piu'
l'ala bassa, gomme con le scritte del colore della mescola montata. Le proporzioni sono misurate
su foto di profilo delle macchine vere, e **ogni squadra ha la sua forma**
(`game/ui/forme_squadre.py`): il muso stretto della Ferrari e quello largo di Red Bull e Aston
Martin, la presa d'aria enorme della Racing Bulls, il dorso a gradini, le pance larghe e basse
dell'Alpine, quelle a tubo dell'Aston, il fianco pieno dell'Audi, le ruote chiuse dove le hanno
davvero. Una squadra nuova parte dalla forma di base. Ogni
macchina porta il suo numero, sul muso e sul cofano; la telecamera sopra la presa d'aria e'
nera sulla prima macchina della squadra e gialla sulla seconda, ogni pilota ha il suo casco,
e le ruote girano davvero: forte, le scritte diventano un anello. Ogni squadra ha la sua livrea
(`game/ui/livree.py`), ripresa dalla macchina vera - anche in Formula E, dove le undici
squadre hanno i loro colori e i loro marchi (TAG Heuer sulla Porsche, TCS sulla Jaguar,
Mahindra, Lola Yamaha ABT, Envision, Andretti...) e i pallini sulla mappa prendono il
colore della livrea, e con la forma della GEN4,
misurata sulle foto ufficiali della presentazione: il muso a cuneo sopra all'ala a freccia, i
parafanghi che salgono davanti alle gomme, le pance larghe quanto la macchina con le branchie
sulla spalla, le vele davanti alle ruote dietro, l'ala posteriore coi fianchi piegati e i fili
di luce, verde acqua davanti e rossi dietro (cinque metri e mezzo, passo 3,08) - con sopra i loghi degli sponsor che
ha sotto contratto in quel momento: il title sul cofano e sull'ala posteriore, i partner
sulle pance e sul muso, i secondari sull'ala anteriore. Se si firma con un marchio nuovo, dal
weekend dopo la macchina lo porta. I loghi stanno a colori dove il fondo li fa leggere, se no
passano alla versione bianca o nera, come sulle macchine vere; gli stessi marchi sono sui cartelloni
a bordo pista e nella scheda degli sponsor. Stanno in `assets/loghi` (da dove vengono e quali sono
ridisegnati lo dice `FONTI.txt`): per cambiarne uno si mette un altro PNG allo stesso nome. La ripresa si avvicina fino a otto metri.

### Il plastico

La vista da cui si parte in gara e' il **PLASTICO**: il circuito come un modellino su un
tavolo. Il mondo 3D si taglia a un blocco rettangolare attorno alla pista - la citta', i
campi, il mare fino al bordo - con le pareti di terra che scuriscono scendendo (o l'acqua,
dove il bordo passa in mare), e il blocco galleggia su un tavolo chiaro con la griglia e la
sua ombra morbida. Lo si guarda dall'alto di sbieco, lo si gira trascinando e ci si
avvicina con la rotellina, come nella vista 3D.

Le monoposto, viste da lontano, sono ingrandite (fino a due volte e mezza) perche' si
vedano, e tornano della loro misura quando ci si avvicina. Sopra ognuna c'e' una puntina
del colore della squadra; sopra le nostre, appesa a un filo, la scheda: posizione, nome,
la gomma con la vita che le resta (in Formula E la batteria, e ATTACK quando l'Attack Mode
e' acceso) e il distacco dal primo, o BOX.

I pulsanti in alto a sinistra sulla mappa sono quattro: **2D**, **PLASTICO**, **3D** e **TV**.

### La schermata di gara

La mappa prende tutto lo schermo fra la testata e i pannelli delle nostre macchine, e sopra
ci stanno le grafiche della televisione (`game/ui/grafica_gara.py`, uguali in Formula 1 e in
Formula E):

- **il tabellone** a sinistra, stretto come quello della F1 in TV: la testata con la striscia
  rossa e il giro (in Formula E il tempo che manca), i primi tre nel riquadro bianco, il colore
  della squadra, la sigla, le pastiglie per chi ha qualcosa in corso (OVR, CLIP, penalita',
  ATTACK), il quadratino viola del giro veloce e, a destra, la gomma montata (in Formula E la
  batteria). Il numero e' l'**intervallo** da chi sta davanti; un clic sulla testata lo passa
  al **distacco** dal primo e alle **gomme** (in Formula E all'**energia**). Le nostre righe
  sono accese nel colore della squadra, e un clic su una riga fa seguire quella macchina;
- **la cronaca** in una riga sola in fondo alla mappa: l'ultimo fatto, che entra da sinistra
  con l'etichetta del suo colore (SORPASSO, BOX, SAFETY CAR, PENALITA'...);
- **i pannelli** delle nostre due macchine: il blocco inclinato della posizione nel colore della
  squadra, il cognome in grande, il tachimetro ad arco, la gomma con la sua vita e la benzina a
  tacche, i parziali in pastiglie colorate (viola, verde, giallo), la batteria a tacche con lo
  stato (CLIPPING, OVERRIDE...), e sotto i comandi di sempre.

### La regia televisiva

Il terzo pulsante, **TV**, passa la mappa al regista (`game/ui/regia.py`): la gara come la
si guarda in televisione. Il regista sceglie chi inquadrare - una battaglia prima di tutto,
poi chi e' in testa, poi le proprie macchine, poi chi ha appena passato qualcuno - e stacca
fra quattro telecamere:

- **bordo pista**: il cameraman dietro al muro, all'esterno della curva che arriva, aspetta la
  macchina e la segue col teleobiettivo, stringendo man mano che si avvicina. Lo sfondo
  resta morbido e la macchina a fuoco. Se sono in due a battersi, le tiene tutte e due nel
  quadro;
- **inseguimento**: la camera car, dietro e un po' sopra, sulla stessa traiettoria;
- **onboard**: la telecamera sopra l'airbox, con l'halo e il muso davanti;
- **elicottero**: sopra la macchina, girandole piano attorno.

La grafica e' quella della televisione: il tabellone in nero carbone con la testata rossa
del giro, e in basso a sinistra il **sottopancia** - il riquadro bianco con la posizione, il
filo del colore della squadra, il nome, il **COGNOME** grande e la squadra - con i due piloti
uno sopra l'altro e la linguetta rossa "battaglia per P5" quando si battono; in alto a
destra la camera in onda. Durante la gara tutto il testo passa a **Titillium Web**, il
carattere che la Formula 1 ha usato in televisione dal 2011 al 2017 (quello di oggi non si
puo' distribuire), con i distacchi nelle sue cifre tutte larghe uguali. Un clic su una
macchina, o su una riga del tabellone, dice al regista di guardare solo quella (**REGIA
LIBERA** lo lascia di nuovo scegliere).

Quando qualcuno passa, fra i primi dieci o con una delle proprie macchine, un paio di
secondi dopo parte il **replay**: la staccata rivista al rallentatore dal bordo pista, subito
dopo il punto del sorpasso, e poi dall'abitacolo di chi ha attaccato. Per rivederla la
regia tiene a mente l'ultimo minuto e mezzo di gara, macchina per macchina. Il pulsante
**REPLAY** rivede l'ultimo sorpasso quando si vuole, e durante un replay torna in diretta.
Un replay ogni venticinque secondi al massimo, e solo fino a x4: piu' veloce, la gara
scapperebbe mentre si guarda indietro. Sopra x6 restano le riprese larghe.

I sorpassi in gara sono manovre che durano qualche secondo (vedi *Come si muovono le
macchine*), e la vista 3D smussa quello che resta di brusco in sette decimi.

Serve una scheda video con OpenGL 3.3. Dove non c'e' - la versione web, un PC senza
driver - i pulsanti non compaiono e resta la mappa 2D.

### Il motore: Panda3D

La vista 3D la disegna **Panda3D**, un motore 3D vero che si guida da Python
(`game/ui/vista_panda.py`, acceso da `game/ui/motore_panda.py`). La finestra resta di
pygame, con tutto il resto del gioco: Panda3D disegna la scena fuori schermo, in una
catena di buffer della scheda video - le ombre viste dal sole, la scena con l'antialiasing,
due sfocature a mezza risoluzione, la passata finale - e l'ultimo fotogramma si legge come
un'immagine da incollare nella mappa. La scena e' un grafo di nodi: il cielo o il tavolo del
plastico, il mondo, le pareti del blocco, le ombre sotto alle macchine e le macchine: la
forma di ogni squadra una volta sola, disegnata tante volte quante sono le sue macchine (le
istanze) con posizione e colori di ognuna.

Gli shader sono gli stessi di prima, scritti per il gioco: cambia chi li chiama. Il motore
di prima, in `moderngl` (`game/ui/vista3d.py`), resta come riserva: se Panda3D non si
accende o si rompe a meta' gara si passa da soli a moderngl, e dal menu (*Motore*) si puo'
scegliere a mano. Nell'eseguibile entrano solo i pezzi di Panda3D che servono - nucleo,
OpenGL, finestra - e `ApexManager.exe --prova-3d` dice se il motore si accende (la build di
GitHub lo controlla a ogni versione).

Sui test di questo progetto, a parita' di immagine, Panda3D disegna Monza dall'elicottero in
81 ms invece di 96 e la regia televisiva in 152 invece di 240 (con il disegno software: su
una scheda vera sono una frazione). Il motore apre la strada a quello che viene dopo:
modelli fatti da artisti (glTF), livelli di dettaglio, migliaia di alberi istanziati,
occlusione ambientale.

## Il suono

Anche il suono e' fatto dal codice: nessun file audio, tutto si sintetizza con numpy
all'avvio (`game/ui/sintesi.py`) mentre si guarda il menu, e ci mette un paio di secondi.

- **Il motore** si genera mentre si guarda, settanta millesimi alla volta: il V6 turbo
  ibrido del 2026 con la nota degli scoppi (sei per ciclo), la raspa dei mezzi ordini,
  il fischio del turbo, il sibilo dell'MGU-K. Dalla velocita' vera della macchina
  inquadrata escono la marcia e i giri - otto marce, le cambiate che salgono in
  accelerazione e le scalate in frenata, gli scoppiettii in rilascio. Sulla griglia, col
  rosso acceso, si sgasa. In Formula E suona il motore elettrico, con il sibilo che
  sale con la velocita' e il rumore di gomme e vento.
- **Dove sta la telecamera** cambia tutto: dall'onboard il motore e' a tutto volume e c'e'
  il vento; dietro con la camera car un po' meno; dal bordo pista la macchina arriva da
  lontano, passa e si allontana con l'effetto Doppler, e il suono viene dalla parte dello
  schermo dove sta; dall'elicottero e' lontano. In una battaglia si sentono tutte e due.
- **I fondi**: la folla sulle tribune, il rombo del gruppo che gira lontano (quando si
  guarda il circuito intero), la pioggia quando piove. In 2D restano solo quelli.
- **I momenti**: le cinque luci del semaforo e, allo spegnimento, venti motori che
  partono insieme; la fanfara e gli applausi alla bandiera a scacchi (piu' forti se c'e'
  una delle nostre sul podio); il clic dei pulsanti, il fruscio del passaggio di pagina,
  il tono degli avvisi.
- **La musica** del menu e delle pagine: otto battute in la minore - pad, basso, arpeggio
  con l'eco, batteria - che girano senza cucitura. In pista tace.

Volume, musica ed effetti si regolano dal menu iniziale e dal menu della partita, e il
gioco se li ricorda. **Ctrl+M** toglie e rimette l'audio in qualunque momento. Senza
scheda audio, o nella versione web, il gioco resta muto.

### I dintorni veri, da OpenStreetMap

Di base quello che sta attorno alla pista e' inventato. Per avere i dintorni veri -
palazzi con la loro altezza, strade, ferrovie, parcheggi, laghi, porti, fiumi, la costa,
boschi, parchi e campi - si lancia una volta, da un PC collegato a internet:

```bash
python tools/fetch_dintorni.py                  # tutti i circuiti che non ce l'hanno
python tools/fetch_dintorni.py --only monaco    # uno solo, per provare
```

Scrive un file per circuito in `dintorni/` (da qualche centinaio di kB a un paio di mega)
e ci mette qualche minuto in tutto, perche' fra un circuito e l'altro aspetta: il servizio
di OpenStreetMap e' condiviso. Non serve installare niente oltre a Python. Poi basta fare
il commit della cartella `dintorni/`: il gioco la usa da solo e l'eseguibile per Windows se
la porta dentro; dove un file manca, resta l'ambiente inventato.

I dati sono (c) OpenStreetMap contributors, sotto licenza ODbL: la vista 3D lo scrive in un
angolo quando li usa. Da questo ambiente di sviluppo OpenStreetMap non si raggiunge: li
scarica il workflow `.github/workflows/dintorni.yml` sulle macchine di GitHub e li salva nel
progetto.

Ci sono i dintorni veri dei 24 circuiti del mondiale e dei 12 della Formula E; le piste
candidate e quelle private restano con l'ambiente inventato.

**La Formula E** non ha le coordinate del tracciato: i suoi circuiti sono disegnati a tratti
sulla forma nota. Nei dati c'e' il punto del posto vero (`luogo`: il piazzale di Tempelhof,
l'ExCeL, il Big Sight...), e lo strumento cerca da li' la *posa* - di quanto spostare e
girare il disegno - in cui il tracciato passa di piu' sulle strade, sui piazzali e sulle
piste vere e il meno possibile dentro ai palazzi o nell'acqua: tutte le rotazioni, ogni
venti metri fino a settecento di distanza, poi di fino attorno alle migliori. Provato sui
circuiti cittadini veri (Monaco, Baku, Singapore, Las Vegas girati e spostati a caso) ritrova
l'angolo giusto e il centro a qualche decina di metri. La posa si salva nel file dei
dintorni, e il gioco la usa per riportare la mappa sotto il disegno.

### La vista realistica

Da **Media** in su la vista 3D e la TV disegnano il circuito come lo si vede da bordo pista
(`game/ui/vista_viva.py`, `circuito3d.py`, `piante3d.py`, `cielo3d.py`, `shader3d.py`):

- **la luce**: un cielo fotografico vero girato in modo che il sole stia di fianco al
  rettilineo, basso, con le ombre lunghe; tre mappe d'ombra una dentro l'altra, fini vicino
  alla ripresa e larghe quanto il circuito in lontananza; la luce diffusa presa dal cielo in
  ogni direzione, il buio negli angoli, gli aloni, la foschia e la resa dei colori di una
  macchina fotografica;
- **i boschi**: fino a quarantamila alberi con i rami e i ciuffi di foglie fotografate -
  querce, frassini, abeti, palme dove ci sono - che si muovono al vento e si semplificano in
  lontananza, e l'erba vera, filo per filo, attorno alla ripresa;
- **la pista**: asfalto con la gommatura in traiettoria e i rappezzi, cordoli bombati,
  prato fino al bordo sui rettilinei, asfalto e ghiaia in fondo alle curve, guard rail a tre
  onde o muri di cemento in citta', pile di gomme, reti con i pali, pannelli con i marchi
  degli sponsor del gioco, tribune con uno spettatore per posto e palazzi con le finestre;
- **il tempo che fa**: col bagnato l'asfalto specchia le macchine e le luci, le gomme alzano
  l'acqua e la pioggia si vede cadere; di notte ci sono le torri faro e le finestre accese.
  Ad Abu Dhabi si corre al tramonto con i fari gia' accesi, e a Imola, Austin, Interlagos,
  Portimao, Kyalami e Jarama il sole e' basso e dorato;
- **il mosso**: da Alta in su quello che scorre davanti alla ripresa si striscia come in
  televisione, mentre le macchine inquadrate restano nitide;
- **le monoposto** (`monoposto_viva.py`): le pance con lo scavo e la bocca dei radiatori
  aperta, le ali a profili separati, i deviatori e il bordo del fondo, le gomme con la spalla
  tonda, le razze e il disco del freno, i bracci a lama, il volante e i guanti. Il modello
  piu' ricco lo hanno solo le macchine piu' vicine alla ripresa (2 in Media, 8 in Alta, 14 in
  Ultra); le altre, e le ombre, ne usano uno leggero con la stessa sagoma. I colori e le
  scritte li mette `vernice3d.py`, uguale per tutte le viste;
- **i luoghi simbolo** (`luoghi.py`, da Media in su): a Monza la vecchia sopraelevata che
  scavalca la pista, a Monaco la galleria illuminata, il porto pieno di yacht e il Casino',
  a Spa i colori del Belgio al Raidillon, a Imola la torre e la gente sulle colline. Le
  tribune stanno dove stanno davvero, dove la mappa le conosce (posizioni da OpenStreetMap,
  prese con `tools/fetch_luoghi.py`).

Il **PLASTICO** e il livello **Bassa** restano quelli descritti qui sotto, e se la scheda
video rifiuta la vista realistica ci si torna da soli.

**Quanto va veloce?** Nel menu iniziale, *Test di velocita' della grafica* (oppure
`ApexManager.exe --misura-3d`) prova i quattro livelli a tre risoluzioni e scrive i
fotogrammi al secondo in `misura3d.txt`, con quanto pesa ogni pezzo della Media e il livello
consigliato per quella scheda. Con la grafica automatica, se in gara i fotogrammi arrivano
troppo lenti si scende da soli di un livello; scegliere di nuovo *auto* ricomincia da capo.

**Media e' fatta per le schede integrate** dei portatili. Usa shader ridotti (rumori letti
da una tela gia' calcolata, ombre a quattro campioni), alberi piu' semplici e piu' radi in
lontananza, e tiene il passo da sola: se i fotogrammi arrivano lenti la scena si disegna
all'80, al 65 o al 50% e poi si ingrandisce, se avanza tempo torna su. Le scritte e i
pannelli restano nitidi. Il terreno e' diviso a riquadri, e si disegnano solo quelli
inquadrati, dal piu' vicino.

| Livello | Scala della scena | Ombre | Alberi | Erba | Riflessi sul bagnato |
|---|---|---|---|---|---|
| Media | dall'80 al 50%, da sola | 2048 | 16.000 | no | no |
| Alta | 130% | 3072 | 30.000 | 45 m | si' |
| Ultra | 200% | 4096 | 42.000 | 60 m | si', piu' fini |

### Materiali e cieli fotografici, e la qualita' grafica

La vista 3D di base dipinge tutto con il calcolo. Con le risorse fotografiche di **Poly
Haven** (licenza CC0, scaricate da `tools/fetch_grafica.py` e dal workflow
`.github/workflows/grafica.yml` in `grafica/`, elenco con autori e fonti in
`grafica/elenco.json`) arrivano:

- **i materiali**: asfalto, prato, ghiaia, sabbia, cemento e terra, ognuno con il colore, il
  rilievo e la ruvidita'. La foto porta il dettaglio - i sassolini dell'asfalto, i fili
  d'erba - e il pittore della vista 3D la tinta e le variazioni grandi, cosi' ogni circuito
  tiene i suoi colori; due scale mescolate a macchie nascondono la ripetizione. Il rilievo
  prende la luce del sole e si spegne in lontananza, dove tremolerebbe;
- **i cieli**: foto a 360 gradi ad alta gamma dinamica (nuvoloso, coperto,
  tramonto), scelte col tempo che fa. Il cielo vero fa da sfondo, da' la direzione e il
  colore del sole (e con quello le ombre) e la luce diffusa, e si riflette sulla vernice
  delle monoposto e sull'acqua. Di notte resta il cielo calcolato.

La **qualita' grafica** si sceglie dal menu (un clic passa alla successiva): automatica,
Bassa, Media, Alta, Ultra.

Nel plastico, e dove la vista realistica non c'e':

| Livello | Risoluzione della scena | Antialiasing | Ombre | Materiali | Cielo | Modelli |
|---|---|---|---|---|---|---|
| Bassa | 60%, al piu' 0,6 milioni di punti | no | 1024 | calcolati | calcolato | semplici |
| Media | 80% | 2x | 2048 | foto a 1K | foto a 1K | semplici |
| Alta | 100% | 4x | 2048 | foto a 2K | foto a 2K | dettagliate |
| Ultra | 100% | 8x | 4096 | foto a 2K | foto a 2K | dettagliate |

Le **monoposto dettagliate** hanno quattro volte i triangoli: le ali con il profilo vero, le
razze a forcella con il canale del cerchio e il disco del freno, la spalla delle gomme tonda,
i tamburi e le prese dei freni, le feritoie sulle pance, le telecamere e le antenne sul muso,
la visiera del casco, gli specchietti tondi, e curve lisce su scocca, pance e halo. Nascono
dalle stesse tabelle della macchina semplice: la sagoma e la livrea sono le stesse.

Anche **attorno alla pista** i modelli si fanno veri: alberi con il tronco e la chioma tonda
e mossa (abeti nei circuiti di montagna, palme nel deserto), tribune a gradoni con le scale
fra i settori, i piloni e il bordo del tetto colorato, l'edificio dei box con i garage
aperti sulla corsia (accesi di notte), la fascia di ogni squadra, il piano delle vetrate e
il tetto che sporge, il muretto con le pensiline, i cartelloni pubblicitari lungo i
rettilinei, le casette dei commissari e i cinque semafori sotto il portale del via. Tutto
costruito dal codice, come le monoposto: non pesa niente nell'installatore.

Automatica guarda la scheda video: Bassa senza accelerazione, Media per le integrate
(Intel, Radeon Graphics, le Vega dei processori), Alta per le altre. Le scritte, il tabellone e la grafica
televisiva restano sempre a risoluzione piena.

## Eseguibile per Windows

Chi deve solo giocare non installa Python: scarica **ApexManager.exe**, lo mette dove vuole
e ci clicca sopra. E' un file solo - Python, pygame e tutti i dati del gioco stanno dentro -
e pesa una ventina di megabyte.

**Oppure lo si installa.** **ApexManager-Setup.exe** e' l'installatore (Inno Setup,
ricetta in `installer/apex.iss`): mette il gioco su disco gia' scompattato, in
`%LOCALAPPDATA%\Programs\Apex Manager`, senza chiedere i permessi di amministratore, con il
collegamento nel menu Start (e sul desktop, se si vuole) e la disinstallazione da "App
installate". Rispetto al file singolo parte subito - quello a ogni avvio si scompatta in
una cartella temporanea - e gli antivirus lo guardano meno storto. Per aggiornare si lancia
l'installatore nuovo sopra al vecchio; i salvataggi stanno altrove (vedi sotto) e non li
tocca ne' l'aggiornamento ne' la disinstallazione.

Si trovano in due posti: in fondo alla pagina **Actions** sotto "Artifacts" dopo ogni push
(`ApexManager-windows` e `ApexManager-installatore`), e allegati a una **release** ogni
volta che si mette un tag che comincia per `v`.

```bash
git tag v0.2 && git push origin v0.2     # e la release si fa da sola
```

Lo costruisce `.github/workflows/windows.yml` su una macchina Windows, e deve essere una
macchina Windows: PyInstaller non compila per un sistema diverso da quello su cui gira,
quindi da Linux o da Mac un `.exe` non esce. La ricetta sta in `apex.spec` e funziona
uguale sugli altri sistemi (`pyinstaller apex.spec` da' `dist/ApexManager` su Linux e
`dist/ApexManager.app` su Mac), solo che il file che ne esce gira li' e non su Windows.

**Costruirlo sul proprio PC.** `AggiornaECostruisci.bat` fa la stessa cosa della build su
GitHub, ma in locale, con un doppio clic: e' per il PC che scarica le novita' e fa l'exe,
mentre le modifiche si fanno altrove e arrivano su GitHub. Si lancia da dentro la cartella
del progetto, oppure da fuori (il desktop va bene): allora lavora sulla cartella
`racing-manager` accanto a se'. Poi:

1. controlla che ci siano Git e Python, e se mancano propone di installarli con `winget`;
2. aggiorna la copia del progetto (se non c'e' la scarica) all'ultimo commit del ramo di lavoro; i file del gioco cambiati a mano li mette
   da parte e li rimette sopra dopo l'aggiornamento (se si scontrano si ferma senza buttare
   niente), e i salvataggi non li tocca;
3. installa le librerie di `requirements-build.txt` (le stesse della build su GitHub, va
   bene anche Python 3.14) in un ambiente virtuale `.venv` dentro quella cartella;
4. costruisce `dist\ApexManager.exe`;
5. se sul PC c'e' Inno Setup 6 fa anche `dist\ApexManager-Setup.exe`, se no lo salta.

Alla fine apre la cartella `dist` e chiede se avviare il gioco. Il primo giro dura parecchi
minuti (scarica Panda3D e il resto), i successivi meno. Ramo, cartella e versione di
PyInstaller stanno in cima al file.

L'icona non e' un file misterioso trascinato dietro: la disegna
`python tools/icona.py`, che scrive `assets/apex.ico` con sei misure dentro.

## App per Mac

Dallo stesso codice e dalla stessa ricetta (`apex.spec`) esce anche **ApexManager.dmg**,
per i Mac con chip Apple (M1 e successivi; i Mac con processore Intel restano fuori). Lo
costruisce `.github/workflows/mac.yml` su una macchina Mac di GitHub a ogni push, e si
trova sotto "Artifacts" come `ApexManager-mac`, oltre che allegato alle release con il
tag `v`. Si apre il dmg e si trascina **Apex Manager** in Applicazioni. I salvataggi
vanno in `~/Library/Application Support/ApexManager/saves` (vedi sotto), quindi
aggiornare l'app non li tocca.

**Finche' non e' firmata.** Senza la firma di Apple il Mac, la prima volta, dice che non
puo' verificare lo sviluppatore e non la apre. Si va in **Impostazioni di Sistema >
Privacy e sicurezza**, in fondo c'e' "Apex Manager e' stata bloccata" con **Apri
comunque**: si conferma una volta e da li' in poi parte con un doppio clic.

**Firmata e notarizzata.** La build e' gia' pronta a firmare l'app con il certificato
*Developer ID Application* dell'account sviluppatore Apple, a mandarla ad Apple per la
notarizzazione e ad attaccarci il timbro: parte da sola appena nei segreti del
repository (Settings > Secrets and variables > Actions) ci sono `MAC_CERT_P12`
(il certificato .p12 in base64), `MAC_CERT_PASSWORD`, `APPLE_API_KEY_P8` (la chiave
.p8 di App Store Connect in base64), `APPLE_API_KEY_ID` e `APPLE_API_ISSUER_ID`. I
permessi che l'app firmata chiede al Mac stanno in `installer/mac-permessi.plist`.
Allora il dmg si apre con un doppio clic come qualunque programma scaricato.

**Dove finiscono i salvataggi.** Non accanto all'eseguibile: dentro a un eseguibile
monofile quella cartella e' temporanea e sparisce alla chiusura, e sotto `Programmi` non
sarebbe nemmeno scrivibile. Vanno dove ogni sistema mette i dati di un'applicazione:

| sistema | cartella |
|---|---|
| Windows | `%APPDATA%\ApexManager\saves` |
| macOS | `~/Library/Application Support/ApexManager/saves` |
| Linux | `~/.local/share/ApexManager/saves` |

Lanciando `python main.py` dai sorgenti invece resta tutto com'era, con i salvataggi in
`saves/` dentro al progetto: chi sviluppa vuole vederseli li' accanto.

## Versione web (iPad e tablet)

**Non si pubblica piu' da sola.** Il gioco si usa con l'eseguibile per Windows: la build per
il browser e la pubblicazione su GitHub Pages non partono piu' a ogni push. Il codice e
l'automazione restano: per riaccenderla basta avviare "Build web e pubblica su Pages" a mano
dalla pagina Actions, oppure rimettere il blocco `push` in `.github/workflows/web.yml`.

Lo stesso codice gira nel browser via WebAssembly. Per costruirla in locale:

```bash
python -m pip install pygbag
mkdir -p stage/apex-manager && cp -r main.py game data stage/apex-manager/
python -m pygbag --build --width 1600 --height 900 --title "Apex Manager" stage/apex-manager/main.py
```

Il risultato sta in `stage/apex-manager/build/web/`: va servito via HTTP (non
aperto come file), per esempio con `python -m http.server` dentro quella
cartella. Su iPad si apre l'indirizzo in Safari e si usa "Aggiungi a Home" per
averlo a tutto schermo.

Il workflow `.github/workflows/web.yml` fa la stessa cosa a ogni push e
pubblica su GitHub Pages.

Il pacchetto pubblicato pesa circa 200 KB perche' contiene solo i sorgenti e i
dati: il runtime Python-WASM lo carica la pagina da `pygame-web.github.io`
all'apertura. Serve quindi internet sia per costruire sia per giocare, e il
gioco dipende da quel CDN. Per renderlo autonomo bisogna ospitare anche il
runtime insieme alla build.

Differenze rispetto al desktop: i salvataggi vivono in `localStorage` invece
che in `saves/`, non c'e' il pulsante "Esci", e i font di sistema non esistono
nel browser quindi si usa quello incluso in pygame.

## Come si gioca

1. **Nuova carriera** → scegli la scuderia e decidi se essere **costruttore completo**
   (telaio + power unit) o **solo telaio** con motore cliente. Chi parte cliente puo'
   fondare il reparto motori quando vuole, dalla sezione Power unit: da li' servono almeno
   due stagioni di investimenti prima di poter scendere in pista con roba propria.

   Non tutte le squadre possono farlo, ed e' voluto. Un reparto motori e' un'azienda dentro
   l'azienda: costa una fondazione piu' decine di milioni l'anno di sola gestione, e in
   Formula 1 lo regge soprattutto chi ha una casa automobilistica o un gruppo industriale
   alle spalle. Alpine e Cadillac possono aprirlo, perche' dietro hanno Renault e General
   Motors. McLaren, Williams, Racing Bulls e Haas restano squadre da telaio per sempre:
   comprano la power unit e mettono tutto sulla macchina, ed e' una scelta di identita'
   scritta nella loro storia, non di soldi. Il vincolo e' il campo `pu_capable` in
   `data/teams.json`, con accanto la motivazione: se non sei d'accordo, cambialo.

   Per sempre, pero', vale solo per le undici squadre vere. Una squadra **fondata dal
   giocatore** - progetto privato o sfida da garage, non ha ancora una storia da cliente
   scritta da nessuno, ed e' cosi' che sono nate la Cosworth e la Ilmor: non da una casa
   automobilistica, da un gruppo di motoristi con abbastanza soldi in tasca. Con un team
   miliardario si puo' provarci anche partendo da un garage - costa il doppio (36-40 M$
   invece di 18) e ci vuole il doppio del tempo (quattro stagioni invece di due), ma non e'
   bloccato. Lo dice la pagina *Power unit*, sul pulsante e nel testo se ci si passa sopra.

   Oppure la squadra non la scegli: la **fondi**. Il pulsante *Fonda una scuderia*
   apre l'iscrizione al campionato come dodicesima squadra, e da li' si comincia da
   niente - senza montepremi, senza sponsor, senza fabbrica. Sotto c'e' come funziona.

   Oppure la squadra non la scegli: la **fondi**. Il pulsante *Fonda una scuderia*
   apre l'iscrizione al campionato come dodicesima squadra, e da li' si comincia da
   niente - senza montepremi, senza sponsor, senza fabbrica. Sotto c'e' come funziona.

2. Dal **Quartier Generale** gestisci la squadra fra una gara e l'altra.
3. **WEEKEND DI GARA** apre prove libere → qualifica → (sprint) → gara.
4. A fine stagione arrivano premi, mercato e **votazioni sul regolamento**.

### Motorista, team ufficiale, cliente

Il rapporto con la power unit ha tre forme, nel campo `pu_status`:

| Stato | Chi | Costo fornitura | Integrazione | Sviluppo PU |
|---|---|---|---|---|
| `works` | Ferrari, Mercedes, Red Bull, Audi | zero, ma paghi il reparto (45 M$/anno) | fino a 1.00 subito | lo decidi tu |
| `partner` | Aston Martin con Honda | frazione del listino (8.75 invece di 25 M$) | da 0.42 a 0.85, con gli anni | lo fa la casa, un po' piu' piano |
| `customer` | tutti gli altri | listino pieno | 0.25 | non ti riguarda |

C'e' poi il caso della **squadra satellite**: non un rapporto con un motorista esterno ma
con un'altra squadra in griglia. Racing Bulls sta dentro il gruppo Red Bull, e il campo
`parent_team` le da' quattro vantaggi concreti:

- **fornitura interna** al 45% del listino (10.80 invece di 24 M$)
- **integrazione 0.50**, il doppio di un cliente: la power unit e' gia' allineata al telaio
  della sorella maggiore
- **componenti trasferibili** - cambio, sospensione posteriore e freni arrivano dalla
  squadra maggiore a fine stagione, un passo indietro rispetto all'originale ma molto
  avanti rispetto a quello che progetterebbe da sola
- **vivaio**: quando la squadra maggiore ha un sedile libero pesca prima di tutto dalla
  satellite

Il prezzo lo paga in Commissione: una satellite vota per il 60% secondo l'interesse del
gruppo invece del proprio, che e' la critica classica a chi si ritrova due voti al tavolo.
E i suoi piloti migliori se li vede portare via.

Il caso `partner` e' la via di mezzo, e lo e' in tre modi diversi.

**Costi**: piu' bassi di chiunque, perche' non c'e' infrastruttura da mantenere e la casa
mette marchio e ingegneria. I termini veri dell'accordo Aston Martin-Honda non sono
pubblici: la quota di listino e' un'assunzione, non un dato.

**Integrazione**: non nasce alta, ci arriva. Fra Silverstone e Sakura ci sono un oceano e
un fuso orario, e ogni giro di messa a punto costa piu' tempo che a chi ha il motore nel
capannone accanto. Si parte a 0.42, poco sopra un cliente, e si arriva a 0.85 dopo una
cinquantina di gare insieme. Cambiando fornitore si ricomincia da capo.

**Sviluppo**: la casa investe come e piu' di una squadra works, ma il tramite fra i due
reparti la rallenta. Su due stagioni Honda guadagna circa +3.6 contro il +4.9 di Mercedes.

Un motorista senza squadra propria in griglia continua comunque a sviluppare per conto suo:
altrimenti la sua power unit resterebbe ferma mentre le altre crescono.


### Test privati

Il regolamento vieta di provare in stagione con la vettura dell'anno, ma lascia due porte
aperte che le squadre usano davvero: i TPC, con monoposto di almeno due stagioni fa, e i
filming day. Da qui nascono otto giornate all'anno (`sporting.private_test_days`) da
spendere in quattro programmi diversi:

| Programma | Cosa lascia |
|---|---|
| Chilometri ai giovani | Crescita degli attributi, ma solo per chi ha ancora margine sul potenziale |
| Correlazione galleria-pista | Fino al 45% di rischio in meno sui progetti di sviluppo |
| Lavoro di assetto | Conoscenza del circuito: quando ci si torna in gara si parte gia' in finestra |
| Prova di affidabilita' | Componenti rimessi a punto, meno rotture in gara |

Una giornata di prove costa tre cose diverse, tenute separate perche' si comportano in modo
diverso. I **materiali** - benzina, gomme, ricambi, pezzi di prova - sono uguali dovunque si
vada, perche' la macchina consuma quello che consuma. Il **noleggio** della pista e la
**trasferta** dipendono da dove si va. Tre giornate di correlazione, per la Ferrari:

| Dove | materiali | noleggio | trasferta | totale |
|---|---|---|---|---|
| Fiorano, casa propria | 0,90 | - | - | **0,90** |
| Silverstone | 0,90 | 0,90 | 0,90 | **2,70** |
| Losail | 0,90 | 0,90 | 3,90 | **5,70** |

In casa propria l'uso della pista non si paga: si accende la luce e si gira. Quello che si
paga comunque e' il mantenimento dell'impianto, tutto l'anno che ci si giri o no, e le
migliorie, che passano dal budget delle costruzioni come ogni altra struttura.

I materiali sono pochi perche' non e' un weekend di gara: si gira con una monoposto di due
anni fa e mezza squadra. A pesare e' andare a casa d'altri - noleggio della pista,
marshall, cronometraggio, camion - e su otto giornate la differenza fra girare in casa e
andare a Silverstone e' di 4,8 M$ l'anno.

### Le prove collettive

Prima che cominci il campionato la Formula 1 organizza le prove collettive: tutte le squadre
insieme sulla stessa pista, con la macchina dell'anno. **Non si saltano**: stanno in
calendario davanti alla prima gara, il pulsante del prossimo evento porta li', e finche' non
si sono fatte il campionato non parte. Non tolgono giornate di test privati, e chi e' a corto
di soldi ci va lo stesso e taglia altrove.

Quante sono dipende dall'anno, come nella realta':

| Anno | Sessioni |
|---|---|
| Il primo di un ciclo tecnico (il 2026) | Barcellona a fine gennaio, Bahrain a meta' e a fine febbraio, tre giorni l'una |
| Tutti gli altri | Bahrain a fine febbraio, quattro giorni |

La Commissione puo' votare delle giornate in piu', che finiscono sull'ultima sessione.

Sono organizzate come un fine settimana di gara, con la stessa vista in pista e lo stesso
tabellone. Ogni giorno ha una **mattina** e un **pomeriggio** di quattro ore, ogni squadra ha
**una macchina sola** e i due piloti se la passano. Per ogni mezza giornata si sceglie chi
sale e cosa si fa:

| Programma | Cosa lascia |
|---|---|
| Sensori | Tanta correlazione fra galleria e pista, pochi giri |
| Chilometri | Conoscenza della vettura e pezzi rimessi a punto |
| Assetto | Conoscenza della vettura e del circuito |
| Giro secco | Fiducia ai piloti e un bel titolo, meno lavoro sulla macchina |

La mezza giornata si guarda dal vivo, si simula, oppure si lascia fare tutto alla squadra. Una
macchina nuova puo' rompersi e restare in garage per ore: chi gira meno impara meno. E i tempi
non dicono chi e' il piu' forte, perche' ognuno mette dentro la benzina che vuole.

Tutto questo sta dentro il tetto di spesa, quindi ogni prova e' sviluppo in meno. Si puo' girare anche fuori dal calendario:
Tsukuba, Mugello, Paul Ricard, Portimao e gli altri candidati sono li' apposta.

Chi ha una pista di proprieta' gioca un altro campionato: due giornate in piu' all'anno,
perche' un filming day in casa si organizza senza chiedere niente a nessuno, e il 30% in
meno di costo, perche' buona parte del lavoro si fa senza muovere i camion.

A fine stagione le giornate si azzerano, la correlazione si dimezza e la conoscenza dei
circuiti invecchia: cambia la macchina, e il lavoro va rifatto.

### Le sezioni

La barra a sinistra ha sette voci; ognuna apre le sue schede, in cima alla pagina:

| Voce | Schede |
|---|---|
| Home | Quartier generale, La settimana |
| Vettura | Assetto e pezzi, Officina, Sviluppo, Power unit, Test privati |
| Piloti | Piloti e mercato, Vivaio |
| Staff | Staff tecnico, Ingegneri, Organico reparti |
| Societa' | Finanze e sponsor, Sede e tecnologie |
| Programmi | Formula E, Endurance |
| Campionato | Classifiche, Calendario, Storico, Regolamento |

Tornando su una voce si ritrova l'ultima scheda aperta.

| Scheda | Cosa fai |
|---|---|
| Quartier Generale | Cruscotto: cassa, budget cap, piloti, reparti, notizie |
| Vettura e assetto | La monoposto vista dall'alto: si clicca un pezzo e si vede com'e' messo, cosa c'e' di nuovo in fabbrica e su quale macchina montarlo. Sotto, power unit e cambio da sostituire prima che cedano e un assetto per pilota con il riferimento corretto per il suo stile |
| Officina | La monoposto in 3D, montata o aperta, da girare col mouse: si sceglie un pezzo e si seguono i pacchetti in cantiere tappa per tappa. Al **banco** si disegna il pezzo nuovo e si vede come cambia; il **simulatore** rifà il giro su tutto il calendario prima di spendere. Vedi [L'officina](#lofficina) |
| Tavolo tecnico | La questione aperta fra due reparti, chi la pensa come e perche', cosa dicono i dati, e quanto si capiscono le persone. Vedi [La squadra](#la-squadra-chi-decide-chi-litiga-chi-risponde) |
| Rivali | Quanto conosciamo le altre macchine, come sono disegnate e gli spunti da portare in officina |
| Riunioni | La riunione tecnica in cinque punti, l'accordo fra proprietario e team principal, e chi siede al muretto |
| Sviluppo | La scala delle ore di galleria con la nostra posizione e quanti run e calcoli CFD ci restano, i vincoli che tengono fermo il reparto (banchi occupati, persone libere, tetto di spesa, giornate di test, pezzi di fornitura unica, sviluppo power unit congelato) e la conoscenza della vettura. Sotto, due viste a tutta pagina: **Lavoro di reparto** (gli affinamenti per area, le specifiche in verifica da tenere o rimontare, il registro di quello che e' arrivato in pista) e **Regole che arrivano** (il tavolo tecnico, il prossimo regolamento e quanto siamo pronti). I pacchetti nuovi si aprono in Officina |
| Power unit | Confronto fra i motoristi, specifica in lavorazione al banco e quando omologarla con i cinque assi su cui si sviluppa (potenza, recupero, software, affidabilità, efficienza) e quanto banco puntare su ognuno, programma per costruirsi la propria unità, e il programma sull'architettura del ciclo che verrà |
| Ingegneri | Riunione con i tuoi uomini: dove sei rispetto alla griglia, su cosa lavorare, e la linea per la vettura dell'anno prossimo |
| Vivaio | I ragazzi che crescono in casa, in una tabella con categoria, valore, potenziale e superlicenza; un clic apre la scheda a tutto schermo: a sinistra il ragazzo, a destra **in che categoria corre** — con il costo del posto, cosa insegna e perché una categoria è preclusa — oppure per lasciare la scelta al responsabile del vivaio. Come è finito il loro campionato e a che punto sono con la superlicenza. Quando promuoverlo a terzo pilota o a titolare. Chi il vivaio non ce l'ha può aprirlo, se se lo può permettere |
| Piloti e mercato | In cima i nostri - due titolari e due terzi piloti, una scheda grande per ognuno - e sotto il mercato largo quanto la pagina (svincolati, griglia, giovani) con eta', squadra, valutazione, potenziale, valore e scadenza. Un clic apre la scheda del pilota a tutto schermo: attributi col numero accanto alla barra, potenziale residuo, indennizzo, licenza e carriera; a destra il posto in squadra per i nostri, o il tavolo della trattativa per gli altri (ingaggio, durata, bonus vittoria/podio/punto, clausola) |
| Staff tecnico | Due viste, l'organigramma e il mercato, ognuna a tutta pagina. Un clic apre la scheda: attributi con il numero accanto alla barra, valore nel ruolo, confronto con chi quel posto ce l'ha adesso, probabilita' che accetti e l'offerta |
| Organico reparti | Quante persone lavorano in aerodinamica, progettazione, powertrain, simulazione e affidabilita': si assume, si taglia, e si paga |
| Sede e tecnologie | La sede in 3D con le tecnologie di ogni edificio e i cantieri; dieci strutture da potenziare o costruire, budget capitale a parte dal cap, obsolescenza, confronto con gli avversari |
| Test privati | Otto giornate l'anno (dieci con una pista di proprieta') (le prove collettive stanno in calendario): dove girare, con chi, per quale programma |
| Finanze e sponsor | Bilancio per mese e per anno, trattative con gli sponsor, title sponsor delle tre categorie |
| Regolamento | Quattro schede: **In vigore** (il libro delle regole con i numeri veri: motore, energia, componenti, telaio, aero, gomme, punti, soldi, scala ATR e le norme straordinarie che una Commissione ha votato), **Il ciclo che verrà** (a che punto è il tavolo, la bozza sul motore, la spinta verso l'elettrico, il nostro programma e le architetture a confronto con quanto siamo attrezzati per ognuna), **Gomme** (la gamma di quest'anno e il cantiere di quella dopo), **Commissione** (chi vota, cosa è già passato, cosa si vota adesso) |
| Classifiche / Calendario / Storico | Mondiali, i tracciati con la scheda di ogni gran premio, cicli tecnici e albo d'oro |

### La scheda di un gran premio

Dal calendario si clicca su un circuito e si apre la sua scheda, che tiene insieme tutto
quello che riguarda quel gran premio:

- **Il tracciato** disegnato in grande, con lunghezza, curve, giri (quelli veri di questa
  carriera, se si corre a distanza ridotta) e perdita ai box. Non è un filo grigio su fondo
  nero: c'è il prato dentro l'anello, la via di fuga attorno al nastro, i cordoli rossi e
  bianchi dove si gira davvero, le caselle della griglia prima del traguardo e **la corsia
  dei box** con il muretto e la fila dei garage.
- **Com'e' fatto**: carico, potenza, frenata, consumo gomme, possibilita' di sorpasso e
  sconnessioni.
- **Che macchina ci vuole**: le caratteristiche del circuito tradotte nelle aree su cui si
  sviluppa, ognuna col nostro livello a fianco. Se su quelle che contano qui siamo sotto, lo
  dice: *"Qui ci mancano: potenza, frenata."*
- **Il gran premio di quest'anno** se e' gia' stato corso: ordine d'arrivo, ritiri con la
  causa, punti, pole e giro veloce. Se non e' ancora stato corso, quante gare mancano e
  quanto conosciamo il circuito dai test privati.
- **L'albo d'oro**: stagione per stagione vincitore, squadra, pole con il tempo, giro veloce
  e meteo. Si riempie gara dopo gara e resta anche per i circuiti che escono dal calendario,
  perche' i risultati veri si conservano solo tre stagioni mentre l'albo no. Chi vince piu'
  volte sulla stessa pista viene chiamato per nome: *"Il re di questa pista e' Charles
  Leclerc, con 3 vittorie."*

Sulla griglia del calendario, in alto a destra, c'e' la stessa lettura fatta sull'insieme:
**cosa chiedono le gare che restano** e su quali di quelle aree siamo indietro. E' la
risposta alla domanda "dove mando i soldi adesso", che dipende da quali gran premi mancano
e non da quello di domenica.

### Menu ed editor

Il tasto **Menu** in fondo alla barra laterale apre un menu sopra la partita, senza
abbandonarla: nuova partita, salva partita (con il nome che si vuole, o sovrascrivendo un
salvataggio esistente), carica partita, la difficoltà, la guida e l'interruttore
dell'**editor di gioco**.

**I salvataggi si difendono da soli.** Ogni carriera ha il suo nome, quindi due partite con la
stessa squadra non si scrivono più addosso. Il file nuovo si scrive accanto al vecchio e lo
sostituisce solo quando è intero, il salvataggio automatico tiene le ultime tre copie, e
chiudendo la finestra il gioco chiede se salvare. Un errore che la partita riesce a saltare
senza fermarsi finisce in `diario.txt`, accanto ai salvataggi: se qualcosa non torna, è il
file da mandare.

**La difficoltà.** Facile, normale, difficile, scelta alla nuova carriera e cambiabile dal
menu. Tocca una cosa sola: **quanto in fretta crescono gli avversari**. A facile le squadre del
computer ricavano dal loro sviluppo il 18% in meno, a difficile il 15% in più; il nostro lavoro
e i nostri soldi rendono sempre uguale. In pista non cambia niente, perché chi va forte lo
decide la macchina: la prima gara è la stessa a ogni livello, e la differenza cresce con le
stagioni. Misurato con una Williams lasciata al reparto, dopo tre anni la distanza dalla media
degli altri va da 3,1 punti a 2,3 a facile, 3,9 a normale e 6,0 a difficile.

**La guida alla prima stagione.** Nove cose da fare nell'ordine in cui servono, con il perché
e il pulsante che porta alla pagina giusta. Un passo si spunta da solo quando la cosa è stata
fatta davvero. Si apre da sola a chi non ha ancora una partita salvata; gli altri la trovano
nel menu.

L'editor non ha un elenco di cose modificabili scelto da qualcuno: ha un percorso. Si parte
dalle radici - squadre, piloti, staff, circuiti in calendario e candidati, regolamento,
Commissione, proposte, motoristi, sponsor, cicli tecnici, risultati e le costanti di
taratura di quattordici moduli - si scende dentro finche' non si arriva a un valore, e quel
valore si riscrive. Sono **91.824 valori raggiungibili e scrivibili**, contati percorrendo
tutto l'albero della partita: dalla prestazione di un fondo al bonus vittoria di un
contratto, dalla singola coordinata di un tracciato a `TECH_DECAY`.

Le voci calcolate dal gioco a partire da altre (la valutazione di una vettura, il valore di
mercato di un pilota) si vedono ma non si scrivono, e il pannello lo dice: si cambiano
quelle da cui dipendono. I tipi vengono rispettati - un numero resta un numero, un si/no
resta un si/no - perche' cambiare il tipo di un campo sotto ai piedi del gioco lo farebbe
esplodere in un punto lontanissimo da li'. Una partita toccata con l'editor se lo porta
scritto nel salvataggio.

### La scala che porta alla Formula 1

Il vivaio non è più un numero che sale: i ragazzi corrono davvero, in un campionato con un
campo partenti, una classifica e un costo. Le categorie stanno in `data/series.json` con i
numeri veri:

| categoria | gare | vetture | un posto costa | ci si entra a | superlicenza al primo |
|---|---|---|---|---|---|
| Formula 4 | 21 | 30 | 0,35 M$ | 15 anni | 12 punti |
| Formula Regional | 21 | 34 | 0,70 M$ | 16 anni | 25 punti |
| Formula 3 | 20 | 30 | 1,10 M$ | 16 anni | 30 punti |
| Formula 2 | 28 | 22 | 2,60 M$ | 17 anni | 40 punti |

Si sale **un gradino alla volta** — nessuno passa dalla Formula 4 alla Formula 2, nemmeno se
è bravo — e per guidare in Formula 1 servono **40 punti superlicenza in tre stagioni**, che
in pratica vuol dire finire sul podio in Formula 2 o vincere una Formula 3.

Quanto cresce un ragazzo dipende da **come è andata**: una stagione davanti vale il doppio di
una in mezzo al gruppo, e una storta abbassa anche il potenziale, perché il potenziale vero
si scopre correndo. Vincere alza la notorietà, e quindi quello che chiede sul mercato.

Il conto lo si sente: tre ragazzi in Formula 2 costano 7,8 M$ di soli posti in pista, sette
volte quanto ne costerebbero in Formula 4. È il motivo per cui un vivaio serio si tiene
largo in basso e stretto in alto.

**La categoria la scegli tu**, ragazzo per ragazzo, nella scheda *Dove corre* della pagina
Vivaio: ogni categoria mostra quanto costa il posto, se è possibile e perché no — età fuori
finestra, un gradino di troppo, un campionato già vinto che non si rifà. Chi non vuole
occuparsene lascia la mano al **responsabile del vivaio**, che sceglie come sceglierebbe uno
bravo quanto lui: un responsabile forte azzecca la categoria quasi sempre, uno mediocre
sbaglia una volta su cinque e ogni tanto brucia un ragazzo in Formula 2 o lo lascia un anno
di troppo in Formula 4.

La scelta pesa perché **una categoria insegna solo se è della misura giusta**. Chi vale più
del livello di promozione di quella serie si porta a casa una frazione della crescita — fino
a un quarto — e chi non arriva nemmeno al valore d'ingresso impara di meno di quanto
imparerebbe un gradino più in basso: dominare una Formula 4 a vent'anni è un anno buttato,
non una scorciatoia. Anche la notorietà segue la vetrina: vincere in Formula 2 vale sul
mercato molto più che vincere in Formula 4.

Da qui in avanti i ragazzi del vivaio **crescono solo correndo**: non ricevono più la
progressione generica di fine stagione, e l'anno in più se lo prendono dopo aver corso, così
che la categoria decisa a ottobre sia ancora quella giusta quando si va in pista.

### La Formula E

Non è un gradino della scala verso la Formula 1 — quella porta da un'altra parte. È un
**secondo programma della casa**: due macchine, un campionato, un bilancio suo. E soprattutto
**non toglie niente alla Formula 1**: non sono gli stessi ingegneri, non è lo stesso tetto di
spesa, non è la stessa fabbrica. Se vuoi andare più forte lì, assumi lì.

I regolamenti stanno per esteso in `data/formulae.json` e la pagina li mostra, perché una
gara di Formula E non si capisce senza. Sono quelli veri della **GEN4**, la generazione che
debutta nella stagione 2026/27, cioè quella che corre accanto al 2026 della Formula 1:

| | |
|---|---|
| potenza in gara | 450 kW |
| Attack Mode | 600 kW, 8 minuti in tutto, 2-3 attivazioni decise dalla FIA un'ora prima |
| recupero in frenata | 700 kW — più della potenza di gara: metà dell'energia di una gara si riprende frenando |
| batteria | 55 kWh |
| peso minimo | 950 kg con pilota |
| trazione | integrale permanente |
| gomme | Bridgestone scolpite, una mescola sola, Typhoon per l'acqua |
| formati | **E-Prix** 45 minuti + 1 giro con Pit Boost, **E-Prix Unleashed** 30 minuti + 1 giro senza |
| Pit Boost | 5,5 kWh a 600 kW in 30 secondi fermi, solo con la batteria fra il 40% e il 60% |
| neutralizzazioni | **−1 kWh al minuto a tutti**: il contrario della Formula 1, dove la safety car regala tempo |
| qualifica | due gruppi, i primi quattro di ognuno ai duelli a eliminazione diretta |
| punti | 25-18-15-12-10-8-6-4-2-1, 3 alla pole, 1 al giro veloce fra i primi dieci |
| tetto di spesa | 15 M€ a stagione, **stipendi dei piloti compresi** — un decimo della Formula 1 |

**La manopola è una sola: quanti ingegneri ci lavorano.** Da 12 a 62, e sessantadue non è
un numero timido: è quanta gente ha la squadra più grossa della griglia. Per confronto una
scuderia di Formula 1 ne mette in campo **più di trecento** solo fra i cinque reparti
tecnici, e la sola aerodinamica ne vale novanta. La differenza è voluta e non è pigrizia di
taratura: in Formula E il telaio è uguale per tutti, l'aerodinamica è congelata dal
regolamento e **la galleria del vento non si usa**. Restano il propulsore, il software e
l'energia, e per quelli sessanta persone bastano — le strutture non sono al livello della
Formula 1 perché non devono esserlo. Più ne assumi più performance porta il programma e più
costa, con rendimento calante — i primi valgono tantissimo, gli ultimi quasi niente — e il
tetto della serie dice fin dove ci si può spingere. La macchina non
arriva l'anno dopo: ci si avvicina al proprio tetto un pezzo per volta, e ci vogliono due o
tre stagioni. Chi si costruisce il propulsore invece di comprarlo spende molto di più e va
molto più forte, ed è il motivo per cui in Formula E vincono i costruttori.

**E non è una scelta che si fa una volta sola, all'ingresso.** Un cliente può decidere di
fondare il proprio reparto propulsori anche a programma avviato — è il giro che ha fatto la
Nissan lasciando Renault, ed è quello che sta provando la Maserati adesso. Costa di più che
farlo dal primo giorno, perché si costruisce un reparto mentre la squadra corre già con
quello vecchio, e non è un interruttore: si fonda il reparto, si paga, e **due stagioni dopo**
è pronto per la pista — lo stesso schema in due tempi del reparto motori di Formula 1
(si fonda, si aspetta, si fa debuttare quando è pronto). Fino a quel giorno si corre ancora
con il motore a listino.

**Il conto si sente.** Gli sponsor li porta il nome — un marchio noto firma contratti che una
squadra sconosciuta non vede nemmeno — e li rinnovano i risultati. Un programma da campione
lascia qualche milione l'anno, uno a metà classifica va in pari, uno in fondo brucia cinque o
sei milioni a stagione. È per questo che non lo apre chi vuole: lo apre chi può permettersi
di tenerlo aperto anche negli anni in cui non vince. Un costruttore paga l'ingresso scontato,
perché la casa madre ci mette la sua parte: un programma elettrico è quello che il consiglio
vuole vedere.

**Chi guida, e cosa costa.** Nella scheda *I piloti* c'è il mercato della serie:
professionisti veri, gente che dalla Formula 1 ci è passata o ci è arrivata vicino, dai 0,35
ai 2,6 M$ a stagione. E qui sta il punto: **nel tetto della Formula E gli ingaggi ci stanno
dentro** — lo dice il regolamento finanziario — quindi ogni milione speso su un pilota è un
milione tolto agli ingegneri. Un campione da due milioni sono ventitré ingegneri che non
assumi, cioè più di un terzo dell'organico massimo.

Se non scegli, il programma ingaggia due professionisti qualunque: fanno il loro e non
crescono. Se ci metti un ragazzo del vivaio **non pesa sul tetto** e paghi in risultati —
contro gente che viene dalla Formula 1 un diciannovenne finisce a metà gruppo — ma quello
**cresce**, si fa un nome, e i **punti superlicenza della Formula E valgono quanto quelli
della Formula 2**: chi vince il mondiale elettrico ha il permesso di guidare in Formula 1.

**E le altre squadre hanno il loro organico.** Fra le due punte della griglia ci sono meno
di cinquanta persone di differenza — dai 10 dell'ERT ai 55 della Porsche — perché è il
campionato a essere piccolo, non le squadre a essere trascurate. Quel numero pèsa: dal
minimo al massimo sono circa sei punti di livello, con lo stesso rendimento calante del
programma nostro. E si muove da solo, ogni inverno: **chi ha vinto assume, chi è arrivato in
fondo taglia**, nessuno raddoppia in una stagione e nessuno scende sotto il minimo per far
girare la baracca. Nella classifica costruttori, accanto ai punti, c'è scritto quanti
ingegneri ha ognuna: è il numero che spiega quella classifica.

**Le altre squadre della serie sono squadre vere.** Non sono comparse con un nome
inventato a gennaio e buttato via a dicembre: la Porsche, la Jaguar, la Nissan e le altre
otto hanno **due piloti ciascuna, con un'età, un contratto di uno-tre anni e uno
stipendio**, li rinnovano o li lasciano andare, e quando un sedile si libera scelgono in
ordine di forza — la squadra più forte per prima, come succede dappertutto. È il motivo per
cui in fondo alla griglia ci si ritrova con chi è avanzato, e per cui un pilota che cresce
cambia squadra.

**E stanno nella lista di tutti gli altri piloti.** Nella scheda *Piloti e mercato*, filtro
*tutti*, ci sono anche loro, con accanto il nome della squadra elettrica invece di
"svincolato". Trattarli funziona esattamente come trattare il pilota di un'altra scuderia di
Formula 1: si apre la trattativa, si discute l'ingaggio, e **se è sotto contratto si paga
l'indennizzo** — la stessa formula che vale fra due team di Formula 1, cioè lo stipendio per
0,55 più 0,45 per ogni anno che manca, o la clausola rescissoria se c'è. Quello che cambia è
la risposta: **la Formula 1 ha un altro appeal, e chi corre in Formula E lo sa**. A parità
di offerta un pilota elettrico dice di sì molto più facilmente di uno che un volante di
Formula 1 ce l'ha già — la telefonata è metà del sì.

**E hanno anche i loro uomini.** Ogni squadra della serie ha un nucleo tecnico di tre
teste — **direttore tecnico, responsabile powertrain, capo strategia**, che in Formula E
sono i tre mestieri che decidono qualcosa — con un contratto e uno stipendio come chiunque
altro. Compaiono nel mercato dello staff sotto la voce *sotto contratto*, con accanto il
nome della squadra elettrica, e si portano via pagando l'indennizzo esattamente come si fa
con un ingegnere di un'altra scuderia di Formula 1. Anche loro sono lusingati dalla
telefonata.

E soprattutto **quel nucleo conta**: il livello di una squadra della serie è la sua
struttura più quello che valgono le sue tre teste. Portare via il direttore tecnico della
Porsche non è un dispetto, è un punto e mezzo di livello che quella squadra perde per la
stagione dopo — e lo riprende solo se trova qualcuno che valga altrettanto, che non è detto.

**E vale lo stesso metro dei piloti: chi ha appena vinto vale più della sua scheda.** Un
pilota lo si giudica dalla sua classifica, un capo strategia da quella della squadra per cui
lavora, perché quel titolo non lo ha vinto lei da sola. Il direttore tecnico della campione
di Formula E, che sulla carta vale 90 nel ruolo, agli occhi di chi lo sta guardando ne vale
99 — e nella scheda c'è scritto in che posizione ha chiuso la sua squadra, così si vede
perché. Sugli attributi non cambia niente: chi lo prende si porta a casa esattamente quello
che c'è scritto.

**Nelle due direzioni.** Chi in Formula E il contratto non ce l'ha più può scegliere di
presentarsi svincolato al mercato della monoposto; chi in Formula 1 un sedile non ce l'ha
più fa la strada opposta e va a correre lì, che è il giro di Ricciardo, Vandoorne, Buemi, di
Grassi. E le scuderie del computer guardano in Formula E anche loro: non spesso — costa
l'indennizzo — e solo per uno che valga chiaramente più di chi è già libero, con **il
campionato appena vinto che pesa nove punti di valutazione**. Il mondiale elettrico si
chiude *prima* che si apra il mercato della monoposto, se no chi era appena passato
resterebbe un anno fermo a guardare.

Misurato su ottanta stagioni: **circa un pilota di Formula E ogni tre anni finisce con un
volante di Formula 1** (poco più di metà comprati pagando l'indennizzo, il resto arrivati da
svincolati), e più della metà di quelli comprati erano in testa al campionato elettrico. Sul
lungo periodo si ritrovano **due o tre ex piloti di Formula E** su una griglia di ventidue.
Nell'altro senso passa mezzo pilota a stagione. Ed è la strada con cui un pilota che avevi
lasciato andare può tornare a bussare.

Lo sviluppo del propulsore di chi se lo costruisce invece **sta fuori dal tetto della
squadra**: ha un budget suo, venticinque milioni su due stagioni, ed è un conto della casa e
non della squadra. È il motivo per cui un costruttore può permettersi sia gli ingegneri sia i
piloti.

#### Cosa torna in Formula 1

È il motivo per cui una casa ci va davvero, e viene da una differenza di regolamento: in
Formula 1 la parte elettrica si sviluppa **dentro al tetto di spesa e dentro alle restrizioni
di prova** — ore di banco contate, niente collaudi veri, e un gran premio che dura un'ora e
mezza. In Formula E la stessa roba si sviluppa **in pista, ventuno volte l'anno**, con un
budget che non tocca quello della monoposto e con una gara che non è altro che gestione
dell'energia. È il solo posto dove quel sapere si compra invece di aspettarlo.

Tre cose, e non vanno tutte alla stessa gente:

| | cosa è | a chi va |
|---|---|---|
| **centralina** | come si passano la palla il termico e l'elettrico, e quanto di quello che hai in cassa metti davvero a terra. È l'asse più difficile della power unit e quello che oggi separa i motoristi | solo a chi **il motore se lo costruisce**: in uno che compri non ci metti le mani |
| **recupero** | quanta energia si riprende frenando. È hardware, quindi si muove meno | solo ai costruttori |
| **gestione** | come la squadra la spende in gara: quando ricaricare, quando scaricare, dove chiedere l'override | **a chiunque**, anche a chi il motore lo compra — non è la power unit, è il muretto |

**Quanto vale.** Una stagione di banco vale 2-4,5 punti di centralina; un programma di Formula
E che vince il mondiale ne vale **1,1**, cioè un quarto di una stagione di banco — e ti costa
15 M$ l'anno. Se il programma va male non vale quasi niente: si impara **essendo bravi**, non
esserci e basta. Misurato: un costruttore che apre il programma da zero ci mette tre stagioni
prima di portare a casa qualcosa di serio, e in sei stagioni porta la sua power unit da 87 a
90 di parte ibrida.

E c'è una cosa che il banco non fa: **la Formula E fa scavalcare il tetto della fabbrica**, di
due punti e mezzo. Il banco arriva dove arrivano le persone e le strutture che hai, e lì si
ferma; correndo si scopre roba che al banco non si scopre. Se non fosse così il programma non
lo aprirebbe nessuno — basterebbe comprare un banco più grosso. È anche il motivo per cui a un
motorista di seconda fascia conviene più che a uno di vertice: Audi con un tetto di banco a
91,8 sale da 85 a 89,6 in cinque stagioni, Ferrari che è già al massimo non guadagna niente
sulla power unit e porta a casa solo la gestione.

**E il verso opposto.** Una squadra che in Formula 1 ha una centralina buona non riparte da
zero in Formula E: sono le stesse persone, lo stesso software, la stessa fabbrica. Il livello
ibrido della tua power unit alza il tetto del programma elettrico, ed è per questo che i
costruttori che ci vanno ci vanno forte dal primo anno.

**I piloti.** Una stagione elettrica insegna una cosa precisa: **la mano sull'energia**. È la
stessa che in Formula 1 serve a risparmiare benzina e a far durare la gomma, e infatti chi
corre in Formula E migliora la gestione gomme e il riscontro tecnico oltre alla crescita
normale.

**Il vantaggio si consuma.** Quello che hai imparato non lo dimentichi, ma smetti di essere
l'unico a saperlo: chi chiude il programma se lo vede sciogliere del 20% all'anno. Chi lo
tiene aperto lo rinnova.

Nella griglia ci sono i costruttori veri della GEN4 — Porsche, Jaguar, Nissan, Stellantis,
Lola, Citroën, Mahindra, Opel — e ognuno ha un livello che si muove di anno in anno: chi
investe sale, chi taglia scende. In tre stagioni la griglia non è più quella.

**I circuiti** stanno in `data/tracks.json`, nella lista `formulae`. Otto sono veri e sono
**disegnati a mano dalle misure ufficiali** — lunghezza e numero di curve sono quelli
pubblicati, la sequenza segue la forma nota del tracciato — perché i tracciati GPS di questi
posti non si riescono a scaricare:

| | km | curve | com'è |
|---|---|---|---|
| Berlino Tempelhof | 2,374 | 15 | le piste dell'aeroporto: cemento abrasivo e il degrado peggiore del campionato |
| Londra ExCeL | 2,250 | 22 | metà dentro al padiglione: sul cemento non c'è aderenza e non si passa |
| Tokyo | 2,582 | 18 | un rettilineo lungo e poi una fila di novanta gradi fra i muri |
| Giacarta Ancol | 2,370 | 18 | caldo e umido: la gomma lavora sempre sopra la sua finestra |
| Portland | 3,190 | 12 | un autodromo vero: scia enorme, gruppo unico, più sorpassi di tutti |
| San Paolo Anhembi | 2,933 | 11 | due rettilinei lunghissimi e l'asfalto sconnesso della città |
| Madrid Jarama | 3,934 | 14 | un permanente all'antica, stretto e tutto curve collegate |
| Diriyah | 2,495 | 21 | di notte fra i muri di pietra: ventuno curve e nessuno spazio |

Altri quattro sono **inventati** e si vede dal nome — Genova Porto Antico, Osaka Nanko,
Città del Messico Reforma, Helsinki Kalasatama — ed entrano in calendario dalla stagione
scritta nei dati (2028, 2029, 2030, 2031). Servono perché un campionato che corre sempre
negli stessi posti per vent'anni non somiglia a niente, e la Formula E in particolare cambia
mezzo calendario ogni due anni.

**Dove si corre conta.** Il circuito decide quanto è lotteria una gara: una stagione corsa
tutta a Londra finisce a **1,23 posti** dall'ordine di merito, una corsa tutta a Portland a
**1,89**. È la ragione per cui certe gare di Formula E finiscono nell'ordine di partenza e
altre le vince il quindicesimo.

#### Il mondiale, gara per gara

La stagione di Formula E **è un calendario, non un conto fatto a dicembre**: ventuno gare, un
campo partenti scritto una volta e uguale per tutto l'anno, una classifica sola. Le gare che
corri dal muretto valgono quelle; quelle che non corri le simula il computer, con lo stesso
punteggio e nella stessa tabella. Nella scheda *Il mondiale* c'è la classifica piloti e
costruttori; nel calendario, accanto a ogni gara già corsa, c'è chi ha vinto, e un asterisco
segna quelle che hai corso tu.

Prima non era così, ed era un difetto: potevi vincere un E-Prix e a fine anno il campionato
veniva risimulato da zero come se non avessi mai guidato.

#### La qualifica a duelli

Si guarda. Prima i due gruppi con i tempi, poi il tabellone a eliminazione diretta che si
riempie da solo — quarti, semifinali, finale — un duello ogni secondo e mezzo, con i due
tempi che compaiono quando il duello è finito. È il formato che il pubblico della Formula E
preferisce, e dal 2026/27 arrivare ai duelli dà punti iridati. Si può saltare.

#### L'E-Prix dal muretto

Da `CORRI L'E-PRIX` la gara si guarda come un gran premio, ma quello che si guarda è un'altra
cosa. Non ci sono mescole da scegliere né benzina da caricare: c'è **una batteria che si
svuota**, e tre numeri che decidono la corsa.

- **L'energia.** In alto non c'è il numero del giro, c'è **quanto tempo manca**: la gara dura
  45 minuti più un giro, e quanti giri vengono fuori dipende da quanto forte si va. Nel
  pannello di ogni macchina, accanto ai chilowattora, c'è **di quanti giri si è avanti o
  indietro sul bisogno** — verde sopra lo zero, rosso sotto. È l'unico numero che conta, e
  dentro ci sta anche il Pit Boost che si deve ancora fare.
- **L'Attack Mode.** Non è un pulsante: si chiede, e si prende **al passaggio successivo
  andando fuori traiettoria**, il che costa un secondo e mezzo subito per averne due al giro
  dopo. Ce ne sono 8 minuti in tutto, in due o tre attivazioni decise prima della gara, e
  vanno usati: quello che avanza è buttato. Chi ce l'ha acceso si vede sulla mappa, con
  l'alone viola, e sul dritto non lo tiene dietro nessuno.
- **Il Pit Boost.** Obbligatorio, e con una finestra: si può fare **solo con la batteria fra
  il 40% e il 60%**. Il pannello dice se siamo in finestra, se manca, o se la finestra è
  passata — e se è passata la gara è finita lì, perché chi non lo fa non è classificato.

**Le gomme** contano, ma poco: la mescola da asciutto è una, non si cambia, e fra un treno nuovo e
uno finito c'è mezzo secondo al giro. I treni però sono due per evento e uno se ne va nelle
prove. Prima del via si decide dove va quello nuovo: **in qualifica**, e si guadagna in griglia,
o **in gara**, e si ha più gomma negli ultimi giri. Dove si passa facilmente conviene spesso la
seconda, dove non si passa la prima. L'Attack Mode e il passo alto la consumano prima, e la mano
del pilota sulla gomma ora conta davvero: per un errore, prima valeva uguale per tutti. Le tappe
doppie, che nella realtà danno un treno in più, nel calendario del gioco non ci sono.

E poi c'è il **piano energia**, che è la cosa che decide le gare vere: chi risparmia
all'inizio va piano mentre gli altri spingono e si ritrova dietro, e negli ultimi giri ha in
cassa quello che gli altri hanno già speso. È il motivo per cui in Formula E l'ordine cambia
dieci volte in una gara.

Il muretto è lo stesso della Formula 1 — gli stessi cinque ordini al pilota, lo stesso passo,
`SCAMBIO` e `TIENI LE POSIZIONI` fra le nostre due, e lo stesso `TEAM PRINCIPAL` per
lasciargli tutto — perché è lo stesso mestiere: si guarda cosa resta in cassa e si decide chi
spende e quando.

**La scia qui vale doppio.** Come in Formula 1 si conta istante per istante: attaccati sul
dritto si va fino a quasi il 4% più forte, in curva l'aria sporca toglie meno che in
Formula 1 perché queste macchine hanno poco carico. Ma in Formula E la scia dà anche
**energia**: in scia piena sul dritto si consuma fino al 30% in meno, ed è per questo che
nessuno vuole stare davanti e le gare si corrono in gruppo. In difesa si chiude l'interno
della staccata, chi attacca va dove trova la porta aperta, e i posti per passare li misura
il modello di giro con il metro di qui: in fondo a un dritto di duecento metri con una
staccata vera si passa, anche se non è una zona di Formula 1.

**Misurato su tutti e dodici i circuiti, tre gare ognuno:** 145 sorpassi a gara, da una
sessantina a ExCeL, dove non si passa, a più di trecento a Portland (nel Monaco 2023 ne
sono stati contati 116, sullo stesso tracciato dove un gran premio ne produce cinque); 1,3
neutralizzazioni, 1,4 ritiri, e tutti al traguardo con **il 2,4% di batteria**, che è
esattamente come finiscono le gare vere. Il Pit Boost lo fanno 21 macchine su 22, e
l'Attack Mode si spende quasi tutto.

**L'officina della Formula E** (Programmi, "Le tre officine"). Telaio, batteria, motore davanti
e gomme sono uguali per tutti. Chi si costruisce il propulsore lo cambia a **gettoni**, nove in
quattro anni come nel regolamento GEN4: uno per motore, inverter e cambio, due per meccanica,
impianto elettrico e idraulica. Ogni gettone è una scommessa con un concetto - prudente,
equilibrato, estremo - e se va storto non torna indietro. Il **software** non si omologa e si
lavora tutto l'anno, ma chi scrive codice non è al banco: un cursore divide la gente fra le due
cose. Il software invecchia d'inverno, i pezzi molto meno. Chi compra il propulsore ha solo il
software. "Ci pensa il reparto" lascia fare a loro, e le squadre del computer giocano con le
stesse regole. Le ali sono due, da carico per le Unleashed e scarica per gli E-Prix, uguali per
tutti: per questo non si scelgono.

La hypercar che si gira nell'officina è disegnata guardando le foto di due macchine vere, la
Ferrari 499P e la Peugeot 9X8: parafanghi alti col dorso che scende in mezzo, cabina a goccia,
presa sul tetto che diventa pinna, ala fra due paratie grandi, la riga di luce rossa dietro. Non
è la copia di nessuna delle due: ogni squadra la veste coi suoi colori. In 3D si vede solo qui,
perché le gare di durata si guardano dal muretto.

**Il simulatore dell'endurance** (Programmi, "Simulatore"). Il regolamento delle Hypercar dice
quanto carico e quanta resistenza può fare la macchina in tutto, non come arrivarci. Qui si
scelgono il muso (pieno, a canali, a cuneo), i fianchi (pieni, scavati, passanti), la coda (ala
alta, ala bassa, senza ala) e quattro misure: fondo, cabina, coda, prese d'aria. La macchina in 3D
cambia mentre si sceglie, con quella di adesso attorno in trasparenza, e il simulatore dice quanto
si guadagna o si perde su ognuna delle otto piste. Sulla media dell'anno la forma fa zero: sposta
dove si va forte. Senza ala, come la prima Peugeot 9X8, si vola a Losail e si soffre sulle buche.
Quello che non fa zero è quanto la forma **calza** sulla macchina che c'è sotto, e lo si scopre
girando e in galleria: la stima ha sempre il suo margine. La prima forma si sceglie senza
jolly; dopo, ogni carrozzeria nuova costa uno o due jolly, soldi e gare di lavoro. Le forme
fuori dagli schemi (senza ala, fianchi passanti, muso a cuneo) calzano o benissimo o malissimo, e in
due stagioni chi ci crede impara a toglierne i difetti, tenendosi i pregi. Le LMDh non
toccano fondo e cabina e non possono togliere l'ala, perché il telaio è del fornitore. "Prendi
spunto" mette sul tavolo le idee di nove macchine vere. Anche le altre case hanno la loro
forma, e la pagina dice dove vanno forte.

**Le squadre dedicate** (Programmi, "Squadre"). Formula 1, Formula E ed endurance hanno ognuna i
suoi responsabili e il suo mestiere in quattro campi: motori elettrici, gestione dell'energia, far
durare le cose, aerodinamica. Ogni squadra impara correndo, e quello che una sa passa piano alle
altre su un **ponte** che cresce a ogni stagione insieme, o più in fretta scambiandosi ingegneri
per sei gare. L'elettrico della Formula E alza il tetto della power unit fatta in casa e fa
correre di più il banco; le ventiquattro ore insegnano l'affidabilità; l'aerodinamica della
Formula 1 fa sbagliare meno il simulatore dell'endurance. Chi chiude un programma perde la squadra,
e il ponte si consuma.

### Il mondiale endurance

Il terzo campionato della casa, e il più caro. Stessa struttura della Formula E — un programma
che si apre accanto alla Formula 1, con la sua gente e il suo bilancio — ma quello che ci si
gioca è un'altra cosa, e viene tutto da una riga: **qui le gare durano da sei a ventiquattro
ore**. I regolamenti stanno in `data/wec.json`.

- **Non si vince col giro secco, si vince arrivando.** Il *Balance of Performance* livella le
  vetture gara per gara, quindi la velocità pura conta poco: quello che resta è quanto la
  macchina dura, quanto consuma, e quanto sono bravi quelli che la rimettono insieme alle tre
  di notte. Le ventiquattro ore mettono l'affidabilità alla prova **tre volte**: una macchina
  fragile non le finisce.
- **Non c'è un tetto di spesa.** C'è un mercato, e i numeri sono grossi in tutte e due le
  direzioni — è il contrario esatto della Formula E, dove il tetto protegge anche chi va piano.
- **Due modi di esserci.** Una **Hypercar** costa 28 M$ di struttura più gli ingegneri (i
  trenta-quaranta milioni a stagione della categoria vera) ed è il posto dove si vince Le
  Mans; una **LMGT3** ne costa un quinto, insegna la metà, ma ti mette in griglia lo stesso.
- **Una gara vale più del campionato.** Le Mans paga una volta e mezza in punti, e chi la
  vince firma contratti che ripagano la stagione — nel modello vale il 45% di sponsor in più
  per un anno, e tre punti e mezzo di reputazione.

- **LMH o LMDh.** Chi iscrive una Hypercar sceglie se farla tutta in casa (**LMH**: tetto più
  alto, si paga per intero) o partire dal telaio di uno dei quattro fornitori - Dallara,
  Multimatic, Oreca, Ligier - con l'ibrido uguale per tutti (**LMDh**: gestione al 28% in meno,
  un po' più robusta, tetto più basso).
- **I jolly.** La macchina si omologa e poi ci si convive: cinque modifiche di prestazione fino
  al 2027, due nel biennio 2028-29. Dal 2030 le regole vere non ci sono ancora, e i cinque jolly
  ogni cinque anni sono una stima. Quelle per la **tenuta** non si contano: le prove di durata si
  pagano, e tolgono fino al 40% del rischio di fermarsi.
- **La GT è di un cliente.** Non si sviluppa: si fanno prove di assetto e di durata.

Misurato su sette stagioni con la stessa squadra: chi spende i jolly con criterio arriva sei o
sette punti di programma più su di chi non li usa; bruciarli tutti il primo anno porta su prima
e lascia fermi fino alla finestra dopo.

**Cosa torna in Formula 1.** È il motivo vero per farlo, e non è velocità: un gran premio dura
un'ora e mezza, e in un'ora e mezza non scopri cosa si rompe. L'endurance insegna
**affidabilità** (nel motore di chi se lo costruisce, nella meccanica di chi lo compra),
**efficienza** (nel motore) e **la squadra ai box** — chi cambia quattro gomme e mezza fiancata
di notte lo fa anche di domenica pomeriggio. Quanto ne arriva dipende dalla classe, da quanto
è grosso il programma e da come è andato.

**La tappa si corre dal muretto.** Si può sempre simulare e basta, come prima; oppure si entra e
si gestisce la propria macchina contro quelle della sua classe. La gara la decidono soprattutto
le soste, e su quelle si mette le mani.

- **L'energia** di un pieno dura circa cinquantacinque minuti, meno se si spinge.
- **Le gomme** fanno due turni, il secondo a fatica: tenerle fa risparmiare quattordici secondi
  di sosta e il giro di uscita, e ne costa di più in pista, quindi dipende da quanto manca. Le
  slick delle Hypercar sono tre, per tre temperature d'asfalto: a ogni tappa ne arrivano **due, e
  tutte e tre a Le Mans**, dove di notte fa fresco e la morbida torna buona. Le LMGT3 ne hanno una.
  I **treni nuovi sono contati**, uno ogni due turni più uno di scorta: finiti quelli si rimonta il
  meno usato. E siccome le termocoperte sono vietate si esce **a gomme fredde**: il primo giro
  costa da cinque a dodici secondi, di più con la dura, e ci si gira più facilmente.
- **I piloti** sono tre. Uno rende il suo per un paio d'ore, poi cala e sbaglia di più, e a
  quattro ore deve scendere. Con meno di tre in squadra i posti vuoti li prende un
  professionista ingaggiato per la gara.
- **Il ritmo** è conserva, normale o spingi: spingere vale tre decimi e mezzo ogni cento
  secondi di giro, e costa energia, gomme e il 60% di rischio in più.
- **La safety car** quasi dimezza il prezzo di una sosta; con la **Full Course Yellow** invece i
  box sono chiusi (vedi *Le bandiere*). A Le Mans c'è anche la notte.
- **L'acqua sale e scende.** Può essere qualche goccia o un diluvio: la pista si bagna in pochi
  minuti e, quando smette, si asciuga in venti minuti o in un'ora, prima se l'asfalto è caldo. In
  alto c'è scritto quanta ce n'è: sotto il 25% conviene la slick, sopra la gomma da bagnato, e la
  prossima gomma la scegli tu. Ogni muretto ha il suo momento, chi anticipa e chi aspetta.
- **Raggiungere non è passare.** Chi arriva addosso a uno della sua classe ci prova una volta a
  giro: a pari passo riesce di rado, con due secondi al giro in più quasi subito, e chi non passa
  resta attaccato dietro. In una 6 Ore ne riescono una quindicina.
- **Il traffico fra le classi.** Una Hypercar trova circa una LMGT3 a giro, e ogni incontro le costa
  fino a sei decimi: meno a chi ha la mano o spinge, di più di notte e sul bagnato. Chi si fa
  doppiare ci lascia qualcosa anche lui. Prima pagava solo la LMGT3.
- **Il capo del muretto** prende tutto in mano quando si vuole, e lo rende quando si vuole.

Il conto è tarato perché lasciar fare a lui valga in media quanto simulare la tappa. Misurato
su centoventi 6 Ore di Imola con la quarta macchina del gruppo: il capo del muretto arriva in media
4,4, chi spinge dall'inizio alla fine 5,9, chi non tocca niente 6,0. Chi fa le soste del capo e
spinge solo nella seconda metà arriva in media 4,2.
Le Mans e il Fuji non hanno un tracciato disegnato: la mappa lì è
un anello, che dice chi è vicino a chi e non dove sono le curve.

Misurato su otto stagioni: si parte ultimi e si risale in cinque o sei anni. Una Hypercar
brucia **21 M$ l'anno** finché è in fondo, va vicino al pareggio quando arriva sul podio, e
guadagna solo vincendo Le Mans — che è esattamente il conto che fanno le case vere. Una LMGT3
perde 4 M$ all'inizio e ne guadagna 4 quando vince.

### Le gomme del weekend

Il weekend comincia prima di scendere in pista. Il fornitore nomina tre mescole della sua
gamma - da C1, la più dura, a C5 - scelte in base a quanta energia il tracciato mette
nelle gomme: **C1-C2-C3 a Losail e Silverstone**, **C2-C3-C4 a Bahrain e Madrid**, **C3-C4-C5 a
Monaco**. Nel 2026 le mescole sono tornate cinque: la C6 provata nel 2025 non c'è più. E non è
solo un'etichetta: ognuna ha il suo passo, la sua durata e la sua temperatura. La "morbida" di
Monaco e quella di Silverstone sono due gomme diverse, e fra C4 e C5 c'è più differenza che
fra C2 e C3. Quanto vale ogni mescola in gara, al giro contro la media, è scritto accanto al
nome nella pagina delle gomme.

**I treni sono uguali per tutti**, come nel 2026 vero: **due dure, tre medie e otto morbide** per
pilota su ogni pista, e **due, quattro e sei** nei weekend con la sprint. La squadra non sceglie
quanti averne, sceglie come spenderli. Le libere ne bruciano due a sessione, quattro morbide
servono il sabato, e prima di scendere in pista si decide **quanti treni nuovi tenere per la
gara**: una dura e una media, oppure un terzo treno, dura o media, che si paga con un venerdì
meno completo. Su quasi tutte le piste il terzo treno sulla carta non cambia niente; dove si va
su due soste, come a Budapest, vale da qualche secondo a mezzo minuto, e il muretto lo dice. Nella Sprint
Qualifying è concesso un solo treno per turno.

Le sprint sono quelle del 2026: Shanghai, Miami, Montréal, Silverstone, Zandvoort e Singapore.

**I lunghi del venerdì misurano quanto dura la gomma.** Ogni fine settimana le mescole durano
un po' più o un po' meno del previsto, fino a un quinto, e nessuno lo sa prima di girare. Nella
pagina delle prove si sceglie su che mescola fa il lungo ognuna delle due macchine (o si lascia
decidere al muretto, che le divide), e dopo ogni sessione si legge quanti giri ci si aspetta da
ogni gomma e di quanto ci si può sbagliare. Un lungo sulla media dice qualcosa anche della dura,
perché l'asfalto è lo stesso. Su quella stima il muretto scrive il piano della domenica, e il
confronto delle strategie la usa per dire quanto rischia ogni piano. Anche la sprint è un lungo,
il più onesto di tutti, e in gara il primo treno tolto toglie quasi ogni dubbio sul resto.

**Il fornitore.** A Losail impone un massimo di **27 giri per treno**, come nel 2026 vero:
contano anche quelli delle prove, e in gara fanno due soste per tutti. Altrove lo impone solo se
il venerdì le gomme tornano rovinate. E a fine stagione guarda com'è andata: dove si sono fermati
tutti una volta sola può portare gomme più morbide o saltare un gradino, dove le soste sono state
troppe torna sul duro.

**Le gomme dell'anno dopo.** Cambiano ogni inverno, e il calendario è quello vero. Fra maggio e
ottobre il fornitore prova i prototipi quattro volte, con tre squadre per volta: quando tocca a
noi l'invito arriva nell'agenda della settimana. Due giorni in pista costano poco meno di mezzo
milione e meccanici stanchi per le soste di domenica, e in cambio la macchina nuova nasce sapendo
per che gomma è disegnata. Il **1 settembre** si congela la costruzione, il **15 dicembre** le
mescole. Da quel momento conta quanto si è pronti: i giorni coi prototipi, quanto si è chiesta al
reparto una macchina gentile con le gomme, la mano di chi la regola. Chi arriva impreparato
consuma di più e recupera correndo, in mezza stagione. Nel 2027 torna la C6, le gomme soffrono di
più il calore e le intermedie diventano due (quale montare lo decide il muretto); dal 2028 il
fornitore decide guardando quante soste si sono fatte. Tutto sta in **Regolamento > Gomme**.

Quanto sposta questa scelta va detto com'è: rimisurata su ventiquattro gare ad Albert Park,
con la stessa macchina e gli stessi piloti, fra otto morbide e tre morbide cambiano tre decimi
di posizione. Il venerdì consuma gli stessi set qualunque cosa si porti, e il sabato bastano
le quattro morbide che tutti tengono da parte.

E i set si consumano davvero: due per ogni sessione di libere - il lungo di passo gara e
la simulazione di qualifica - **uno per ogni uscita di qualifica** e uno per ogni stint di
gara. Un treno tolto non torna nuovo: quelli della qualifica restano nel camion con la vita che
gli è rimasta, e la domenica sono le morbide con cui parte mezza griglia. Se arrivi al sabato
senza morbide nuove il giro buono lo fai con la media, e paghi la differenza fra le due
mescole; se arrivi alla domenica senza dure, il piano soste te lo detta il
camion e non il muretto. Le squadre del computer scelgono in base a dove sono in
classifica: chi sta davanti difende la gara e carica dure, chi insegue si gioca la
qualifica.

### Il programma di un turno

Un'ora di libere non e' fatta di quattro giri secchi. Si comincia con tre giri di
controllo sulle gomme che si hanno gia' addosso - si guarda che la macchina sia a posto -
poi si monta un treno da gara e si fa un **lungo di quattordici giri** per capire il passo.
Nell'ultima parte si monta la morbida per la **simulazione di qualifica**, e con quelle
stesse gomme si resta fuori a fare un altro pezzo di passo gara. Il sabato mattina il
programma si inverte: prima il lungo, e il giro secco alla fine, che e' la prova generale
della qualifica. Il tabellone dice cosa sta facendo ognuno - *passo gara, giro 9 di 14* -
e il tempo che avanza sono i minuti ai box, spalmati diversamente da ogni squadra.

Ma quel programma e' una traccia, non un binario: **due macchine non fanno la stessa
ora**. Dove la gomma si sfoglia il lungo e' l'unica cosa che conta e si allunga; dove ci
sono i muri si esce meno e per meno giri, perche' un errore costa il fine settimana intero.
Un pilota che non si fida della macchina il lungo da quattordici giri non lo fa: lo spezza
in due pezzi corti e in mezzo si cambia qualcosa. E la simulazione di qualifica del venerdi'
mattina non la fa nessuno per obbligo — chi ha altro da capire se la tiene per il
pomeriggio. Su venti macchine escono cosi' quindici o venti programmi diversi, e nessuno
di loro e' quello scritto sul foglio.

**E la pista non e' vuota.** Il vero avversario di un'ora di libere non e' il cronometro,
e' il traffico: davanti c'e' sempre qualcuno che rientra piano, o che sta cominciando il
suo lungo, e trovarselo in mezzo a una curva veloce vuol dire buttare il giro. Adesso il
modello lo sa, e chi e' in pista fa le tre cose che si fanno in pista. **Si aspetta il
buco**: la macchina resta ferma in fondo alla corsia box con il meccanico che tiene il
cartello, e sul tabellone si legge *aspetta il buco* invece di *ai box*. **Si fa un altro
giro di lancio**: se all'inizio del giro buono davanti non e' libero, ci si rallenta, si
lascia andare chi si ha davanti e ci si lancia il giro dopo — al massimo due volte, perche'
poi il turno finisce. E quando non si riesce **si paga**: ogni macchina che ci si trova in
mezzo costa una staccata rovinata e l'uscita di curva sbagliata dietro alla sua scia, e
quel tempo finisce nel settore in cui e' successo, che a schermo diventa giallo.

Il conto e' a incontro, non al secondo, ed e' per questo che non esplode: circa tre decimi
per macchina trovata in mezzo, di piu' dove la pista e' stretta — la finestra in cui uno
da' fastidio si allarga con i muri — e di meno per chi guida pulito, che il giro se lo
riorganizza attorno. Misurato su un'ora di libere fa **0,18 s a giro a Silverstone e 0,40 a
Monte Carlo**; su una qualifica intera un pilota lascia nel traffico fra un secondo e due,
e il peggiore della giornata anche tre e mezzo. Il primo giro di ogni lungo, poi, vale mezzo
secondo in piu' degli altri: la gomma non e' ancora dentro alla finestra, e chi guarda il
tabellone quel giro non lo guarda.

In qualifica la seconda uscita non e' scontata. Si esce una prima volta con gomme nuove;
quando la macchina rientra, il muretto guarda dove ci si vede arrivare e di quanto si e'
davanti a chi resterebbe fuori, e decide. Se il tempo tiene si resta ai box e **si salva
un treno per la domenica**: succede a un quinto della griglia in Q1 e in Q2, e sono quasi
sempre le macchine di testa. Nell'ultimo turno esce sempre due volte, perche' li' non c'e'
niente da risparmiare.

La previsione puo' sbagliare, e sbaglia piu' spesso dove il muretto vale meno: chi legge
male la pista resta ai box con un tempo che non basta e si ritrova eliminato. Anche
l'orario e' una scelta: chi rischia il taglio esce presto per mettere un tempo in
cassaforte, chi e' tranquillo aspetta - la pista si gomma mentre il turno va avanti, e
l'ultimo giro buono lo si comincia con la bandiera che sta gia' cadendo.

### Durante la gara

- Velocità di simulazione: `II` pausa, `x1`, `x4`, `x12`, `x40`, oppure "Simula fino alla fine".
- **`BOX`, e con che gomma**: `BOX` chiama ai box al passaggio successivo con la mescola che
  sceglie il muretto; i pulsanti accanto (`S` `M` `H`, e `I` `W` quando piove) la scelgono
  loro. È un ordine e non una proposta: non viene rimandato perché al muretto sembrava che
  convenisse l'overcut. Se si sbaglia il momento è un proprio errore, e si deve poterlo fare.
- `-` `=` `+`: il passo. `-` conserva, `+` attacca — più passo ma più consumo di gomme e di
  benzina, e più rischio di errore. **`=` non vuol dire "normale": vuol dire "decidi tu"**,
  e da lì in poi lo gestisce il muretto, che guarda di quanti giri si è avanti o indietro
  sulla benzina e chi si ha intorno, e stringe o allunga da solo. Quando si prende in mano
  il passo comanda il giocatore, anche se vuol dire non arrivare in fondo: il muretto lo
  dice alla radio e poi fa quello che gli è stato chiesto.
- **In alto, sotto al giro veloce della gara, c'è l'ultimo giro chiuso dalla propria
  macchina** — viola se è il primato della gara, verde se è il proprio, bianco altrimenti.
  Sono i due numeri che si guardano insieme: uno dice dov'è il riferimento, l'altro a che
  distanza ci si sta girando adesso.
- **Benzina** (nel pannello di ogni vettura): oltre ai chili a bordo c'è **di quanti giri si
  è avanti o indietro** rispetto a quello che serve per arrivare in fondo — verde sopra lo
  zero, rosso sotto — e la scritta `RISPARMIO` o `SPINGE` quando il passo non è quello
  normale.
- **Batteria** (`RIC` `NOR` `ATT`, nel pannello di ogni vettura): quanta energia si spende
  al giro rispetto a quella che si recupera. `RIC` mette via, `ATT` scarica. Sotto 0,9 MJ
  arriva il **clipping** - in fondo ai rettilinei la spinta finisce - e sotto 0,3 MJ la
  batteria è **a terra**: costa il triplo e non se ne esce in un giro, per tornare a
  spingere bisogna risalire oltre 1,25 MJ. Chi insegue entro un secondo può chiedere
  l'**override**: 0,5 MJ per avere tutta la potenza fino quasi a fondo dritto.
- **I due modi di ricaricare** (`L&C` e `SUP`): il *lift and coast* alza il piede prima di
  staccare - riprende energia, risparmia benzina e costa qualche decimo in ingresso curva.
  Il **superclipping** fa il contrario: gas spalancato e una parte di quello che fa il
  termico va in batteria invece che a terra (il regolamento lo tappa a 250 kW). Rimette
  dentro molta più energia e non tocca la curva, ma sul rettilineo sei corto - quindi non
  lo si fa mentre si difende o si attacca, e chi ti segue lo sfrutta.
- **Temperatura dei freni**: il carbonio freddo non frena e caldo si consuma — la finestra
  va da 380 a 950 °C. Quanto calore entra lo decide la frenata del circuito, quanto ne esce
  lo decide l'aria che entra nelle prese, e l'aria entra se si va forte: per questo
  **Singapore e Monte Carlo** sono incubi per i freni pur non avendo staccate violente (si
  frena in continuazione e non passa niente nei condotti) mentre **Montreal** lo è per la
  ragione opposta. A Singapore, a passo di gara con una macchina ben raffreddata si sta a
  800 °C; attaccando si va a 926, restando dieci giri dietro a un altro a 885, e attaccando
  dietro a un altro a 1026 — cioè fuori finestra, con i dischi che si consumano e il rischio
  di rottura che sale. Il pezzo **raffreddamento**, che prima spostava solo qualche kilowatt,
  vale da solo 350 °C fra la macchina meglio raffreddata della griglia e la peggiore.
- **La linea che si asciuga**: quanta acqua c'è *sulla traiettoria* non è quanta ne sta
  cadendo. Le monoposto passano sempre nello stesso posto e quel posto si asciuga per primo,
  tanto più in fretta quanto più l'asfalto è caldo e quante più macchine ci passano sopra.
  La gomma giusta è quella per la linea, non per il cielo — ed è esattamente la scommessa di
  chi monta le slick per primo. In una Spa che parte bagnata e spiana a un terzo di gara, la
  linea passa da bagnata ad asciutta in una decina di giri e tutti passano alle slick fra il
  16° e il 24°.
- **Acquaplaning e spruzzi**: oltre una certa quantità d'acqua non è più questione di
  aderenza — sotto le gomme c'è acqua e non asfalto — e si va piano e basta, per tutti. E
  dalla macchina davanti esce un muro di spruzzi: seguire costa molto di più e la staccata
  non si vede. A Spa i sorpassi passano da **40 sull'asciutto a 28 con la pioggerella, 11
  con l'acqua vera e 4 sotto il diluvio**, con il giro medio che va da 103 a 134 secondi.
- **Temperatura delle gomme**: una gomma ha una finestra larga una ventina di gradi, e
  dentro quella tiene. Sotto non si accende — è il giro dopo la sosta — e sopra si sfoglia,
  perde aderenza e si consuma il 55% più in fretta. A portarla dentro o fuori è tutto quello
  che succede in gara: le curve la scaldano e i rettilinei la raffreddano (a Budapest è
  sempre al limite, a Monza non si scalda mai), chi spinge la cuoce, chi sta attaccato a un
  altro pure — nell'aria sporca si scivola e all'anteriore arriva meno aria fresca — e
  dietro alla safety car si gela. Con l'asfalto a 50 °C a Budapest si finisce a 125 °C e si
  fanno 1,7 soste; con l'asfalto a 22 °C a Monza si resta a 84 °C e si perdono tre decimi al
  giro senza mai riuscire ad accenderle.
- **L'asfalto cambia durante la gara.** Le nuvole vanno e vengono, il pomeriggio finisce, e la
  pista le segue con una decina di minuti di ritardo: di giorno fra il via e la bandiera ballano
  di solito dai tre ai dieci gradi, di notte due o tre. Sei gradi in più tolgono a una media
  quattro o cinque giri di vita. La temperatura si legge in alto accanto al meteo, con scritto
  se sale o scende, e quando si sposta di quattro gradi i muretti rifanno il conto delle soste:
  chi se ne accorge ne toglie una o ne aggiunge una. Sulle tue macchine il piano non lo tocca
  nessuno: te lo dicono alla radio, a meno che tu non abbia lasciato la gara al Team Principal.
  Se dopo la pioggia fa freddo, anche la linea ci mette di più ad asciugarsi.
- **Consumo e calore sono due cose diverse.** Il consumo è battistrada che resta sull'asfalto e
  non torna. Il calore si accumula nella carcassa giro dopo giro, sulle piste che scottano costa
  qualche decimo, e se si alza il piede in parte torna indietro. Il consumo si conta davanti e
  dietro: a Suzuka finisce prima l'anteriore, a Monaco il posteriore, e la macchina ci mette del
  suo con sospensioni, telaio e assetto, fino al 12% di durata in più o in meno. Sul pannello
  della gara la vita è una sola, quella dell'assale messo peggio, con scritto `ANT` o `POST`; il
  foglio strategia lo dice a parole, insieme al calore e ai treni usati che restano.
- **Come si muovono le macchine** (`game/sim/manovre.py`): nessuna macchina salta piu'
  da un punto all'altro. Un sorpasso e' una manovra: chi attacca esce dalla scia, si
  affianca lungo il dritto con al massimo una trentina di km/h in piu' - quanto valgono
  scia, override e staccata ritardata - e lo chiude **in staccata**, dove finisce la zona
  (a Monza le zone finiscono a 0,152 del giro e i sorpassi si chiudono a 0,148); chi lo
  subisce perde il suo uscendo dalla curva. Un attacco che non riesce arriva col muso a
  meta' macchina e in frenata si rimette in fila, con i metri persi per aver frenato tardi;
  a volte e' solo un'occhiata: esce, vede che non c'e', rientra. Chi difende si sposta
  all'interno prima della staccata. In cronaca il sorpasso compare quando e' fatto, non
  quando e' deciso. Anche il resto si muove come in pista: un errore e' un lungo o un
  testacoda in cui si va piano fuori traiettoria mentre gli altri passano di fianco; lo
  scambio fra compagni e' uno che si sposta e alza il piede; il passaggio per l'Attack Mode
  e' una traiettoria larga. Misurato a passo fine: nessuna macchina si sposta mai piu' di
  due metri oltre il suo passo in un trentesimo di secondo.
- **I posti dove si passa, al posto giusto**: la tabella delle zone di sorpasso e' fatta
  sul tracciato in metri, ma la gara la leggeva col cronometro - e sul dritto, dove si va
  forte, le due cose non coincidono. I tentativi cadevano prima della staccata vera, e i
  sorpassi erano troppi: contati tutti (il vecchio conto si fermava agli ultimi sessanta
  fatti della cronaca), Monza ne faceva 73 e il Red Bull Ring 89. Adesso: **Monaco 8,
  Budapest 13, Silverstone 38, Monza 42, Red Bull Ring 49, Interlagos 43, Baku 53**, contro
  i sei, quindici, quaranta, cinquanta e quarantacinque veri.
- **La partenza da fermi**: ognuno ha i suoi riflessi al semaforo e il suo stacco di
  frizione (chi e' costante parte bene piu' spesso); nei primi otto secondi non c'e' coda e
  si va affiancati alla prima curva, ed e' li' che le posizioni cambiano.
- **La safety car** si vede, davanti al primo, e il gruppo le si mette in fila dietro: chi
  e' staccato la raggiunge, e alla ripartenza i distacchi non ci sono piu'. La virtuale
  invece rallenta tutti uguale, come quella vera.
- **I box**: chi si ferma scorre nella corsia box accanto alla pista, si ferma al garage e
  riparte, invece di restare immobile sulla linea del traguardo. Il tempo perso e' lo
  stesso di prima.
- **Il controsorpasso**: passare costa energia — si arriva in fondo al dritto in attacco e
  si spende l'override — e chi ti sei appena lasciato dietro quell'energia ce l'ha ancora.
  Misurato: chi ha appena passato resta con **0,54 MJ** contro gli **1,50** di chi si è
  fatto passare, e per una cinquantina di secondi quello ci riprova con più voglia, in
  proporzione a quanto gliene è rimasta in più. Il 6% dei sorpassi sono risposte così (15%
  a Spa, 8% a Baku). Spendere tutto per passare uno che ne ha di più vuol dire regalargli
  il posto due curve dopo.
- **L'attacco preparato**: se resti tre giri entro 1,6 s dallo stesso avversario senza
  passarlo, il muretto smette di spingere e prepara. Due giri di ricarica - a gas
  spalancato, che seguendo costa sul dritto ma non costa in curva, quindi resti comunque
  attaccato - e poi due giri di attacco, arrivando in fondo al rettilineo con un megajoule
  più di lui. Il vantaggio di carica conta davvero nel tentativo: mezza batteria in più
  vale un terzo abbondante di possibilità, e altrettanto in meno a chi ce l'ha di meno.
  È la stessa energia spesa in un ordine diverso, ed è quello che scioglie i trenini.
- **Gli ordini al pilota** (`LIB` `ATT` `GES` `DIF` `CASA`, nel pannello di ogni vettura):
  è la cosa che alla radio si sente di più, ed è quella che mancava. Non "vai più forte", ma
  come deve correre questo pezzo di gara. **Ognuno ha un prezzo**, e nessuno è un pulsante
  che regala tempo:

  | ordine | cosa chiede | cosa costa |
  |---|---|---|
  | `ATT` **Attacca** | passo 1,08, un tentativo di sorpasso in più al giro | gomma, benzina, il 20% di rischio di contatto in più e un motore tirato |
  | `GES` **Gestisci** | passo 0,94, si allunga lo stint | si regala il posto a chi arriva |
  | `DIF` **Difendi** | chiude la porta: passarlo costa il 18% in più | non ne prende un'altra, di posizione |
  | `CASA` **Porta a casa** | passo 0,90, non si infila più | si perde terreno, ma la macchina arriva |
  | `LIB` **Libero** | corre la sua gara, decide lui | — |

  Il passo che l'ordine chiede **non scavalca la benzina**: chiedere di attaccare a chi non
  ha di che arrivare in fondo non fa apparire i chili nel serbatoio, e il muretto lo dice.
  Chiedere di gestire invece si può sempre. Lo stesso sistema lo usano gli avversari: il
  loro muretto sceglie con le stesse regole e le stesse conseguenze, filtrate da quanto è
  bravo. Non c'è niente che il giocatore possa fare e il computer no.
- **`SCAMBIO` e `TIENI LE POSIZIONI`**: gli ordini che riguardano tutte e due le macchine.
  "Lascialo passare" **si chiede, non si impone**: chi si fida della squadra lo fa subito,
  chi è aggressivo di suo ci mette due o tre giri, e chi sta lottando per qualcosa può
  rispondere alla radio che sta andando più forte lui — e tenersi il posto. Con le posizioni
  ferme le due macchine non si attaccano più fra loro: è l'ordine che si dà quando i punti
  sono già in cassa e l'unico modo di perderli è toccarsi.
- **`PIANO`, il foglio strategia**: le soste scritte — a che giro e con che gomma — e da lì
  si riscrivono, una per una, anche a gara in corso. C'è anche quello che resta nel camion,
  senza il quale il foglio è un desiderio. **`PIANO BLOCCATO`** dice al muretto di non
  spostarle più per undercut o overcut: la safety car e la pioggia restano sue, perché
  rinunciarci sarebbe una trappola e non una scelta.
- **Due mescole diverse, sull'asciutto, sono obbligatorie**: chi finisce la gara con una sola
  prende **trenta secondi**. Se la pista è stata bagnata la regola non vale. I muretti lo
  sanno e programmano le soste di conseguenza.
- **Le bandiere** ci sono tutte, e cambiano la gara: vedi *Le bandiere*, qui sotto.
- **`TEAM PRINCIPAL`**: la gara la gestisce lui — ordini, soste, passo, energia, mappature —
  e i comandi si spengono, perché o la gara è tua o è sua: mezzo delegare vuol dire non
  capire più di chi è la colpa. Quanto la gestisce bene **dipende da chi hai messo lì**: il
  muretto delegato usa la forza di strategia della squadra, cioè il capo strategia e il team
  principal che hai assunto. Si riprende in mano quando si vuole, anche a metà gara.
- **La radio fa domande**: il pilota chiama — *"le gomme sono andate, entro?"*, *"sono più
  veloce di lui e sono bloccato qui dietro"*, *"sta arrivando l'acqua, che gomma monto?"* —
  e si hanno **due risposte e tre giri** per darne una. Passati quelli decide il muretto come
  ha sempre fatto: è un'occasione, non un obbligo, e chi guarda la gara e basta non si trova
  la corsa in mano senza averlo chiesto. Ne esce circa una e mezza a macchina per gara, e
  ognuna nasce da un numero che sta succedendo davvero.
- **Mappature del motore** (`CONS` `BASE` `SPIN`): l'altra manopola della power unit.
  `SPIN` vale fino a tre decimi al giro sui circuiti di potenza, beve il 6% di benzina in
  più e stressa il motore; `CONS` fa il contrario. Quanto lo si è tirato si legge nella
  barra `MOTORE`: un motore tenuto sempre in spinta arriva a fine gara con quasi il doppio
  delle probabilità di rompersi, uno tenuto lungo con meno del normale.

## Come funziona sotto il cofano

**Tracciati.** Ogni circuito è descritto in `data/tracks.json` da una sequenza di
rettilinei e curve (`S900 R90:3 L60:4 ...`) con il numero di curve e la lunghezza reali.
Da quella sequenza si generano sia il disegno 2D sia il profilo di curvatura.

In alternativa un circuito può portare il campo `geo`, cioè il tracciato vero in coordinate
geografiche: in quel caso forma e curvatura vengono da lì, e la sequenza testuale non serve
più. Le coordinate si scaricano da OpenStreetMap con:

```bash
python tools/fetch_layouts.py                    # quelli che ancora non ce l'hanno
python tools/fetch_layouts.py --pool candidati   # solo i circuiti fuori calendario
python tools/fetch_layouts.py --only monza spa
python tools/fetch_layouts.py --dry-run          # controlla senza scrivere
```

E il rilievo, che è un passo a parte perché viene da un'altra fonte:

```bash
python tools/fetch_quote.py                      # quelli che non ce l'hanno
python tools/fetch_quote.py --only spa cota
python tools/fetch_quote.py --dry-run            # guarda e verifica senza scrivere
```

Serve `pip install numpy tifffile imagecodecs`, che leggono i GeoTIFF del Copernicus e non
servono al gioco. Lo strumento prova prima i LIDAR nazionali — un metro di risoluzione,
precisione verticale sotto i dieci centimetri, e con quelli si leggono anche le compressioni
— e ripiega sul Copernicus. Dei LIDAR è implementato **USGS 3DEP** (Stati Uniti); AHN
(Zandvoort), LIDAR della Vallonia (Spa) ed Environment Agency (Silverstone) sono documentati
nello strumento ma non scritti, perché dalla rete su cui è nato non si raggiungono e
consegnare codice che dichiara di funzionare senza averlo mai visto funzionare è peggio che
non consegnarlo.

Guarda sia le gare in calendario sia i circuiti candidati a entrarci, e salta quelli che
hanno gia' il tracciato: rilanciarlo costa poche richieste. Con `--force` li rifa'.

Lo strumento cerca ogni circuito per nome, ricuce le vie spezzate in un anello unico e
confronta la lunghezza ottenuta con quella ufficiale: se lo scarto supera il 12% scarta il
risultato, perché un tracciato sbagliato è peggio di nessun tracciato. Serve rete verso
`nominatim.openstreetmap.org` e `overpass-api.de`.

Google Maps non è utilizzabile: i suoi dati sono proprietari e le condizioni d'uso vietano
di estrarli per usarli altrove. OpenStreetMap è aperto e chiede solo la citazione qui sotto.

**Dove sta il traguardo.** Una strada di OpenStreetMap comincia dove ha cominciato a
disegnarla chi l'ha disegnata, e va nel verso in cui l'ha disegnata: nessuna delle due cose
ha a che vedere con la gara. Il gioco però conta tutto da quella linea — i giri, i settori,
i distacchi, la posizione delle vetture sul disegno — quindi ogni circuito porta anche
`start` (le coordinate della linea del traguardo) e `senso` (`orario` o `antiorario`), e il
tracciato viene ruotato e girato al momento di costruirlo.

**E il nord sta in alto.** La proiezione da gradi a metri mette il nord in y positiva, come
una carta geografica; lo schermo la y la fa crescere verso il basso. I punti che finiscono
a video vengono quindi ribaltati: senza, ogni circuito uscirebbe specchiato — non ruotato,
proprio a specchio — con le curve dalla parte sbagliata e le vetture che girano al
contrario del verso di gara. Il modello di giro, la curvatura e il verso di marcia restano
nel piano della carta, dove il nord sta in alto: il ribaltamento riguarda solo il disegno.
Il controllo è meccanico — si calcola l'area con segno del tracciato disegnato e si
confronta con il `senso` dichiarato — e oggi torna su tutti e 23 i circuiti con la traccia:

```bash
python tools/verso_tracciati.py    # esce con 1 se qualcuno si vede a specchio
```

```bash
python tools/anchor_tracks.py            # trova la linea e la scrive
python tools/anchor_tracks.py --dry-run  # stampa il referto senza scrivere
```

Per una ventina di circuiti la linea si trova da sola: si confronta il profilo di curvatura
del nostro tracciato con quello delle linee mediane del
[racetrack-database](https://github.com/TUMFTM/racetrack-database) del Politecnico di
Monaco di Baviera, che cominciano dal traguardo, provando tutte le rotazioni e tutti e due
i versi. Di quei dati non resta niente nel gioco: il risultato è un punto sul nostro
tracciato. Gli altri — le cittadine soprattutto — hanno la coordinata scritta a mano nello
strumento, che la aggancia al tracciato e dice di quanto l'ha dovuta spostare.

**E poi si controlla.** Un traguardo spostato non si vede: i tempi restano quelli, il
disegno resta quello, e intanto i settori cadono nel posto sbagliato e le vetture sul
tracciato sono avanti o indietro di qualche centinaio di metri.

```bash
python tools/verifica_traguardi.py    # esce con 1 se qualche linea è da rifare
```

Due prove indipendenti. Per i circuiti che la banca dati ha, si guarda **la prima curva
dopo il traguardo** — a che metro comincia e da che parte gira — e la si confronta con la
stessa curva nella mediana del TUM, che parte dalla linea per costruzione: oggi le 18 linee
trovate così stanno tutte entro 76 m dal riferimento, con una media di 28 m. Per gli altri
vale la regola che non sbaglia mai: **una linea del traguardo sta su un rettilineo**, e si
misura quanto dritto c'è prima e quanto dopo. Non tanto quanto si crederebbe — a Budapest
sono 37 m dall'uscita dell'ultima curva e a Silverstone 49, e sono giuste tutte e due — ma
sotto i 25 m la linea è dentro la curva, e un circuito così non esiste.

Il controllo ha trovato quattro linee sbagliate, tutte fra le coordinate scritte a mano:
Portimão e Kyalami erano **dentro una curva**, Ímola e Losail sul **rettilineo sbagliato**
(a Ímola la Variante Tamburello risultava a destra invece che a sinistra). Rimesse sul
rettilineo principale, a quattrocento metri circa dal suo inizio, che è dove la linea sta
quasi sempre. Restano fuori dal controllo Miami e Tsukuba, che non hanno un traguardo
perché la traccia scaricata non è quel circuito.

**Quanto ci si puo' fidare di un circuito.** Ogni pista porta un fattore di taratura che
allunga o accorcia il giro fino a farlo combaciare con la pole vera: comodo, e pericoloso,
perché fa tornare i tempi e nasconde tutto il resto. `tools/track_report.py` lo spegne e
guarda cosa esce dal modello da solo — errore sul giro, punta di velocità contro quella
vera, curve trovate contro quelle in scheda, com'è stato trovato il traguardo:

```bash
python tools/track_report.py            # il calendario
python tools/track_report.py --tutti    # anche i candidati
```

Sotto il 3% di errore il circuito è in ordine (una vettura di metà schieramento sta lì
dietro alla pole). Sopra il 10% il tracciato o la scheda non descrivono quel circuito, e la
riga viene segnata.

**I settori.** La federazione mette le due linee degli intertempi in modo che i tre settori
durino più o meno uguale: non un terzo di strada per uno — un terzo di Spa fatto di curvoni
si percorre in molto meno tempo di un terzo fatto di tornanti — ma un terzo di cronometro.
È quello che fa il gioco dove del circuito non si sa altro. Dove invece i settori veri sono
molto diversi fra loro il circuito porta il campo `settori`, e quello comanda: a Spa e a
Monaco le due linee stanno dove i tempi dei settori dicono che stanno.

**Infrastrutture.** Una struttura appena rifatta resta di riferimento per tre stagioni e in
quel periodo non perde nulla: e' il premio di chi investe. Dopo comincia a restare indietro,
e piu' passa il tempo piu' in fretta lo fa, perche' nel frattempo gli altri sono andati
avanti. Un potenziamento azzera il contatore. Tenere una galleria del vento di livello 90
costa circa 4 M$ l'anno spalmati, non ventitre come nella prima versione del modello.

**Piste di proprieta'.** Ferrari ha Fiorano e Red Bull il Red Bull Ring: chi ce l'ha gia'
non paga niente per averla, se la ritrova nel bilancio come qualsiasi altra struttura. Chi
non ce l'ha puo' costruirla, e costa: 140 M$ di cassa vera per aprirla al livello 55, poi la si potenzia come le altre (circa 19 M$ il primo gradino, oltre 36 a
livello 80) e la si mantiene per sempre. In cambio si prova quando si vuole: due giornate
di test in piu', prove che costano il 30% in meno, assetto piu' vicino alla finestra
gia' al venerdi', aggiornamenti che si digeriscono prima e giovani che crescono di piu'.
Anche le scuderie del computer se la costruiscono, quando la cassa lo permette.

**Il calendario non e' fisso.** Ogni circuito ha un contratto con una scadenza, un canone
annuo e un grado di tradizione. Alla scadenza si rinnova o si esce, e a decidere sono tre
cose che tirano in direzioni diverse: quanto paga il promotore, quanto pubblico porta, e
quanto la pista e' intoccabile. Monaco paga poco e non si tocca; una pista nuova paga molto
ma non ha storia da spendere quando i conti cambiano. Chi esce finisce nel serbatoio dei
candidati e puo' rientrare piu' avanti, ma non la stagione dopo.

Il serbatoio parte con dieci circuiti che premono per entrare - Imola, Portimao, Mugello,
Istanbul, Sepang, Hockenheim, Kyalami, Paul Ricard, Nurburgring, Buenos Aires - e si
riempie con chi perde il posto. Su otto stagioni di prova il calendario resta fra le 23 e
le 24 gare, Monaco, Monza, Silverstone e Spa non se ne vanno mai, e i mesi si
ridistribuiscono da marzo a dicembre a ogni cambio.

Canoni e scadenze in `data/tracks.json` seguono l'ordine di grandezza di quelli riportati
dalla stampa: i circuiti mediorientali pagano 50-58 M$, i classici europei 16-27 e in
cambio non si discutono.

**Tempo sul giro.** Modello quasi-statico: per ogni punto si calcola la velocità massima
consentita dall'aderenza laterale (che dipende da carico aerodinamico e velocità), poi una
passata in avanti limitata da potenza e trazione e una all'indietro limitata dalla frenata.
Il risultato viene calibrato sul tempo di riferimento reale di ogni pista (`ref_lap`), così
i tempi sono realistici ma restano sensibili alle scelte tecniche: più ala significa più
carico e più resistenza, esattamente come in pista.

Quattro cose che il modello prende sul serio e che si sentono sul cronometro:

- **La linea non passa dal centro della pista.** Una monoposto entra larga, tocca la corda
  ed esce larga: percorre una curva di raggio più grande di quella disegnata. Il guadagno è
  geometrico e non è uguale ovunque — su un tornante da trenta metri vale l'11% di velocità
  in più, su un curvone da trecento poco più dell'1% — e ogni circuito porta la sua
  larghezza (`larghezza_m`: Monaco 9 m, Sepang 16). È il pezzo che pesava di più fra quelli
  che mancavano: senza, il modello sbagliava il giro del 5%.
- **Il tetto di potenza è quello del regolamento.** 400 kW dal termico più 350 dall'elettrico,
  letti da `data/regulations.json`: nessuna power unit lo supera, per quanto sia fatta bene.
  Fra la migliore e la peggiore della griglia ballano **27 kW** (722-750), che a Monza valgono
  0,32 s e a Spa 0,55 — la forbice vera. Il resto della differenza fra due motori sta dove sta
  davvero: recupero (7,8-8,4 MJ a giro), consumi, affidabilità.

- **La trazione la fanno due ruote, e sotto spinta la macchina si siede.** A terra la
  spinta la mette il carico che sente l'assale posteriore — il suo peso più la sua fetta di
  carico aerodinamico — e quel carico cresce con l'accelerazione: baricentro diviso passo fa
  poco più di otto punti di ripartizione per ogni g. Il conto si morde la coda e si scioglie
  girandolo due volte. E la gomma non tiene uguale in tutte le direzioni: di traverso è al
  massimo, mentre trasmette coppia tiene meno. Da fermo si tira 1,3 g: **0-100 in 2,1 s**
  (il vero è 2,6, ma quei cinque decimi sono la frizione e i primi metri, che un modello di
  giro non ha). In frenata lavorano tutte e quattro, e si stacca a 5-6 g.
- **Due assali, non un punto.** Ognuno dei due ha il suo peso da portare in curva e la sua
  aderenza per portarlo, e a decidere quanto forte ci si passa è il più in difficoltà dei
  due — che è la definizione di sottosterzo e di sovrasterzo. Il peso da fermo sta più
  dietro; il carico aerodinamico lo ripartisce il bilanciamento della vettura, e siccome
  cresce col quadrato della velocità si sente nelle curve veloci e sparisce nei tornanti.
  Da qui esce, senza che sia scritto da nessuna parte, che a **Spa** la macchina la si vuole
  neutra (uscirne costa 0,66 s da tutte e due le parti) e a **Monte Carlo** piantata dietro
  (0,24 s guadagnati), perché lì il tempo lo fa la trazione fuori dai tornanti.
- **Otto rapporti, e sono una scelta.** Corti, il motore sta sempre vicino al regime di
  potenza massima e in uscita di curva si spinge, ma si arriva al limitatore prima della
  fine del rettilineo; lunghi, in fondo al dritto ce n'è ancora ma a ogni cambiata il
  termico viene buttato più in basso e riprende peggio — l'elettrico no, quello la coppia
  ce l'ha tutta da subito. Quali siano i rapporti giusti lo trova il modello provandoli,
  come fa con l'ala: a Monza 66 su 100 (limitatore a 348, punta 342), a Barcellona e a
  Budapest i più corti che ci sono. E i 750 kW del regolamento sono all'albero: ingranaggi,
  cuscinetti e lo strappo di ogni cambiata se ne prendono il 6%.
- **Sul dritto le ali si appiattiscono.** Il 2026 non ha più il DRS: ha due assetti nello
  stesso giro, Z-mode in curva e X-mode sul rettilineo, e X-mode toglie un quinto della
  resistenza. Tenere una CdA sola sbagliava sia le curve sia i dritti; con i due assetti le
  punte sui 24 circuiti stanno a **-3 km/h** di media dal vero (erano -10).
- **La punta dichiarata è quella che si tocca.** Non l'asintoto su un rettilineo infinito:
  quella che segnerebbe una rilevazione in fondo al dritto. A Monza sono due numeri diversi
  di 35 km/h, e prima veniva stampato quello sbagliato.

Le g di punta che ne escono: 6,0-6,6 laterali, 5,2-6,5 in frenata, 1,8 in uscita di curva,
e fra i 150 e i 250 km/h il laterale sta entro l'1% da quello vero. Con tutto questo il giro
**senza taratura** sbaglia in media dell'**1,5%** con uno scarto tipo del **2,9%**, e 21
circuiti su 24 stanno entro l'8%. La media è salita da 0,0% a 1,5% quando sono entrati il
rendimento della trasmissione e il trasferimento di carico, che tolgono prestazione vera:
quello che conta è lo scarto tipo, cioè quanto il modello è d'accordo con la realtà circuito
per circuito, e quello non si è mosso. La media se la mangia la taratura per pista.

**L'altimetria.** Un circuito non è piatto, e nel modello lo era. Le quote arrivano da
`python tools/fetch_quote.py`, che le campiona lungo il tracciato — un valore ogni 25 m,
dal traguardo in avanti — e le scrive nei dati come profilo a passo fisso. Da lì il modello
ricava la pendenza: in salita la gravità ruba accelerazione, in discesa allunga le frenate.
Vengono fuori il 14,1% di Raidillon, il 13,8% della salita di curva 1 ad Austin, il 12,3%
del Red Bull Ring.

La fonte è il **Copernicus DEM GLO-30**, aperto e gratuito (Google Maps Elevation no: le
sue condizioni d'uso limitano la memorizzazione dei dati e la creazione di insiemi
derivati, e un profilo scritto dentro `tracks.json` e pubblicato è esattamente quello). Ma
il Copernicus è un modello di *superficie*: dentro ci sono i tetti e le chiome. Su un
circuito fra le colline non cambia niente — Spa esce a 102,3 m contro i 100 veri, Interlagos
a 43,9 contro 43 — mentre su un cittadino la traiettoria passa fra i palazzi e si
campionano quelli: Las Vegas verrebbe 24 m invece di 5, Monza 23 invece di 12 perché è
dentro a un parco.

Per questo lo strumento **verifica prima di scrivere**, confrontando il dislivello scaricato
con quello pubblicato del circuito (`dislivello_noto`, scritto a mano nei dati e
controllabile). Il controllo è asimmetrico apposta: un rilievo *spianato* dalla risoluzione
ha la forma giusta e l'ampiezza piccola, quindi resta utilizzabile; un rilievo *sporcato dai
tetti* ha la forma sbagliata, e nessun ridimensionamento toglie una salita dove c'è un
albergo. Sotto il 55% del vero o sopra il 120% il circuito viene scartato e resta piatto:
**15 circuiti su 24** in calendario hanno il rilievo, gli altri aspettano un dato migliore.

**Compressioni e dossi.** La pendenza, misurata, sposta il giro fra 0,01 e 0,14 s: su un
anello chiuso quello che si perde salendo lo si riprende scendendo. Quello che sposta
davvero il cronometro è la *curvatura verticale* — in fondo a una discesa che risale la
macchina viene schiacciata a terra — ed è esattamente ciò che nessuna mappa a 30 m sa dare:
misurato sul Copernicus a Spa, il rumore residuo ha punte di 6,7 m, quanto la compressione
da leggere. A finestra stretta si leggono 142 compressioni inventate, a finestra larga
sparisce anche quella vera.

Quei tratti stanno quindi scritti a mano nei dati (`rilievo`), come frazione di giro e
raggio verticale: sono pochi, sono famosi, e i loro numeri si controllano. A Raidillon, a
300 km/h su un raggio di 300 m, sono **2,25 g di carico in più** — e la velocità minima nel
tratto passa da **267 a 293 km/h**, che è quella vera. Sul giro sono 0,17 s.

**La corsia dei box.** Quanto si perde a passarci è scritto a mano nei dati di ogni
circuito, e resta lì: sono numeri che vengono dalle gare vere e il modello non li batte.
Quello che a mano non c'è — e che serve, perché il limite in corsia è una delle cose su cui
la Commissione vota — è come quella perdita cambia se il limite cambia. La lunghezza della
corsia si misura sul rettilineo del traguardo (è lì che corre, dall'ultima curva alla prima)
e da lì esce il conto: la corsia percorsa al limite invece che a velocità di gara, più il
tempo di rallentare per entrarci e quello di riprendere velocità per uscirne. Portare il
limite da 80 a 60 km/h non è mezzo secondo come diceva la proposta: sono **sette secondi** a
Melbourne e **otto e mezzo** a Monte Carlo.

**Le quattro sensibilità.** La gara, giro dopo giro, somma al passo i chili di benzina
ancora a bordo, la mescola e quanto è consumata, l'aria sporca di chi sta davanti e quanto è
bravo chi guida. Erano quattro costanti uguali per le ventiquattro piste — l'unico pezzo di
simulazione che non guardava dove si stava correndo. Adesso il livello resta tarato sul
mondo vero ma la forma la misura il modello di giro quando la pista si tara, cambiando una
cosa sola e guardando il cronometro: `python tools/sensibilita_piste.py` fa vedere i numeri.
Le forbici sono grosse — la benzina va da 0,65 a Monza a 1,44 a Losail, la scia da 0,42 a
Monza a 1,65 a Losail, il pilota da 0,74 a Spa a 1,55 a Monte Carlo.

La spinta elettrica cala da **290 a 355 km/h**, che è il numero del regolamento 2026 e non
un compromesso: le punte scendono di una quindicina di km/h rispetto alla generazione
precedente, ed è quello che succederà in pista.

**Nei duelli conta la velocità sul dritto.** Prima per passare contava solo chi andava più forte
sul giro intero, e un'ala scarica serviva soltanto al cronometro. Adesso si guarda anche a quanto
si va in media sui rettilinei, con il motore e l'ala di quella macchina: ogni km/h in più vale un
decimo di passo, per chi attacca e per chi si difende, e sul bagnato molto meno. Si guarda la
media e non la punta perché quella la ferma il limitatore. Non è un trucco che vale dappertutto:
partendo ottavi a Monza, sei punti d'ala in meno valgono in media un posto abbondante all'arrivo;
a Spa ne costano più di uno, perché quello che si perde in curva è di più. In **Vettura**, accanto
all'assetto, c'è scritto quanto si va sui dritti con quell'ala e di quanto si è sopra o sotto gli altri.

**La gomma si consuma, e adesso si sente.** La curva del degrado era una parabola, e una
parabola regala mezzo stint: a dieci giri da una media si perdevano due decimi, quando in
pista se ne perdono otto. Siccome l'undercut vive proprio li' — nella prima meta' dello
stint, dove la gomma nuova rende e quella vecchia no — nessuno lo provava mai, e le soste si
facevano tutte al giro scritto sul foglio del venerdi'. Adesso la curva e' quasi una retta
(esponente 1,25): a meta' vita la gomma ha gia' restituito quasi meta' di quello che ha da
dare, e oltre la vita nominale resta il gradino di prima — la gomma non cala, cade.
Misurato a Barcellona, benzina tolta di mezzo: **+0,86 s a dieci giri, +1,96 a venti**;
prima erano +0,23 e +1,90.

**E la sosta e' tornata a essere una mossa.** Il muretto non guarda piu' soltanto il
calendario: guarda chi ha intorno e fa il conto vero. La gomma nuova rende tot secondi al
giro, il giro di rientro con la gomma fredda ne restituisce un pezzo, e quello che resta si
accumula per tutti i giri in cui l'altro resta fuori — se quel totale copre il distacco, ai
box si prende una posizione che in pista non si prenderebbe mai. Da li' escono tre mosse.
**L'undercut**: si e' incollati da due giri a uno che non si passa, la propria gomma ha gia'
mollato quattro decimi al giro, e allora ci si ferma un giro prima. **La copertura**: chi
inseguiva si e' fermato addosso a noi, e se non si risponde subito al rientro se lo ritrova
davanti — ma solo se era davvero addosso, perche' chi si ferma da tre secondi dietro non sta
facendo una mossa, sta facendo la sua sosta. **L'overcut**: il giro della sosta e' arrivato,
ma la gomma tiene ancora e chi era davanti si e' gia' fermato, e allora si allunga di due o
cinque giri per girare da soli sull'asfalto libero mentre lui scalda le sue. In una stagione
si contano circa **ottanta undercut, sessanta coperture e sessanta overcut** — tre mosse a
gara, non una a stagione. Un muretto distratto la sosta la fa quando c'era scritto: la
mossa la vede chi ha lo *strategy* per vederla.

**Quante soste si fanno, e perché.** Non lo decide una tabella per circuito. Il muretto
guarda quanti giri regge un treno di gomme *qui dentro* — l'abrasività dell'asfalto, la
mescola che il fornitore ha portato, la temperatura, la mano del pilota — e lo confronta con
due cose: quanto è lunga la gara e quanto costa perdere la posizione. È per questo che Spa e
l'Ungheria, che consumano uguale, non fanno lo stesso numero di soste — a Spa la gara
finisce ventisei giri prima — ed è per questo che Monaco viene fuori a una sosta sola senza
che nessuno gliel'abbia scritto: lì la gomma non è mai il problema, passare lo è. Ai box non
si va con la gomma finita: si va quando il treno nuovo comincia a rendere più di quello
vecchio, che arriva a poco più di due terzi della vita utile. E la mescola di partenza si
sceglie **per il tratto che deve coprire**: partire con la morbida a Monaco, dove dura
quindici giri, con la sosta scritta al trentasettesimo, è il modo più rapido di ritrovarsi a
farne due dove se ne fa una.

Misurato su tutto il calendario, due gare per pista: in media **1,30 soste**, contro la stagione
vera in cui due gare su tre si sono vinte con una. Budapest ne chiede 2,2, Monaco e Las Vegas
una.

**La benzina, che prima non esisteva.** Il serbatoio partiva sempre con il dieci per cento
di margine e quel margine bastava dappertutto: nessuno risparmiava, nessuno restava a piedi,
e il muretto non aveva niente da decidere. Adesso il conto e' quello vero, e ha due meta'.
Quanto beve un giro **lo dice il circuito**: l'energia che serve per portarci intorno la
macchina — quella che il vento porta via piu' quella che finisce nella velocita', meno
quella che ci mette l'elettrico — la calcola il modello di giro quando la pista si tara, ed
e' lo stesso conto del recupero letto al contrario. Il numero assoluto che ne esce sta sopra
a quello vero, perche' le costanti aerodinamiche sono tarate sul tempo sul giro e non sul
consumo: quello che il conto sa dire bene e' il confronto, e si tiene quello, riportato al
chilometro e compresso — fra un circuito e l'altro in pista il consumo balla il dieci per
cento, non il cinquanta. Il livello assoluto resta quello del regolamento. Ne esce **0,72
kg a giro a Monte Carlo e 1,59 a Spa**, e su **otto piste su ventiquattro** i settanta chili
non bastano per fare tutta la gara col piede giu'.

Quanto caricarne **lo decide il muretto**, e non e' un pieno: e' una previsione. Si carica
il necessario piu' un margine, e il margine e' mestiere — chi lo sa fare lo tiene stretto e
parte piu' leggero, chi non lo sa fare porta in giro chili inutili per tutta la gara. In
gara il conto si muove giro per giro, e il numero che il muretto guarda non e' quanta ne
resta ma **di quanti giri si e' avanti o indietro sul bisogno**: sta nel pannello di ogni
vettura, verde sopra lo zero e rosso sotto. Sotto zero si stringe, e si stringe **quel tanto
che basta** — risparmiare piu' del necessario e' regalare tempo, ed e' l'errore dei muretti
spaventati. Sopra zero, se c'e' qualcosa da prendere o da difendere, si spende; se non c'e'
nessuno intorno si tiene il passo normale e i chili restano in cassa. Negli ultimi due giri
quello che avanza non serve piu' a niente e si butta dentro. Il pilota c'entra: risparmiare
non e' andare piano, e' alzare il piede nel punto giusto e riprenderlo senza scomporre la
macchina — **chi ha la mano ricava piu' benzina dallo stesso decimo**, e l'esponente con cui
il passo si trasforma in consumo sale con lui. Misurato in gara: si risparmia sul **3-22%
dei giri** a seconda della pista, nessuno resta a piedi, e si arriva al traguardo con poco
piu' di un chilo dentro invece che con sette.

**Gara.** Continua, non a giri discreti: ogni vettura avanza in metri, i duelli si
risolvono quando due monoposto sono davvero a contatto, e il confronto di passo usa il
ritmo in aria libera (altrimenti chi insegue non passerebbe mai). Gomme, carburante,
scia sporca, safety car, rotture e contatti sono simulati.

**Assetto.** Trovarlo non costa niente: e' il lavoro del weekend. Quello che costa viene
prima. Nei giorni precedenti si va al simulatore - una sessione costa fra 0,1 e 0,25 M$
dentro il tetto di spesa, e se ne possono fare due, perche' alla terza il modello ha gia'
detto quello che sapeva - e da li' esce un **assetto sulla carta**, che e' una previsione,
non una verita'. Quanto ci prende dipende da che simulatore si ha, da quanto quel
simulatore assomiglia alla realta' (la correlazione dai test), da quanto si conosce il
circuito, da quanto si e' capita la macchina e dall'avere o no una pista di proprieta':

| | senza simulatore | una sessione | due sessioni |
|---|---|---|---|
| Ferrari (simulatore 90, Fiorano) | +/-17 punti | +/-9 | +/-5 |
| Williams (simulatore 84) | +/-20 | +/-11 | +/-6 |

Poi si va in pista e la pista risponde. A ogni sessione di prove i piloti dicono cosa fa la
macchina e gli ingegneri leggono i dati: il riferimento si sposta verso quello che serve
davvero, ma di poco per volta e con un residuo di rumore, perche' gomme, benzina, vento e
asfalto raccontano ogni volta una storia leggermente diversa. Quanto si impara dipende
dalle persone - il feedback dei piloti, i performance engineer, il direttore tecnico, il
race engineer - e non dagli strumenti: quelli hanno gia' detto la loro al simulatore.

Il giocatore non vede mai l'assetto giusto. Vede il riferimento del reparto (il triangolo
dorato sui cursori), quanto quel riferimento e' affidabile, e quanto la macchina gli e'
vicina: si puo' essere convinti di avere tutto a posto e prendere mezzo secondo. La verita'
si legge solo sul cronometro.

Quanto pesa dipende da quante prove libere ci sono. In un weekend normale sono tre, e tre
sessioni rimediano gran parte di un riferimento sbagliato: si perde il venerdi', non la
domenica. In un weekend sprint ce n'e' una sola, e li' quello che non si e' preparato prima
non si recupera piu':

| Perdita al giro dopo tutte le prove | senza simulatore | una sessione | due sessioni |
|---|---|---|---|
| Weekend normale (3 prove libere) | +0,20 s | +0,07 s | +0,06 s |
| Weekend sprint (1 prova libera) | +0,78 s | +0,38 s | +0,11 s |

Su una stagione intera si vede in griglia: la Ferrari passa da 6,8 di media senza mai
toccare il simulatore a 6,1 preparando ogni weekend, la Williams da 12,5 a 10,9. Costa
dai 5 ai 12 M$ a stagione dentro il tetto di spesa, cioe' meno di un pacchetto grande di
aggiornamenti.

**Sviluppo.** Due cose distinte, come nella realta'.

Il *lavoro di reparto* - il budget continuo, ripartito fra le aree - non e' un
aggiornamento: sono affinamenti. In prestazione pura rende poco (il 22% di quello che
renderebbe se fosse sviluppo vero); quello che lascia davvero e' la **conoscenza della
vettura**, che si vede il venerdi', quando si trova subito la finestra di assetto invece
di passarci tre sessioni. Quanto se ne capisce dipende anche da chi ci puo' pensare: le
stesse persone o disegnano il fondo nuovo o studiano quello vecchio, e non fanno le due
cose insieme. **Con nessun cantiere aperto la macchina si capisce quasi il doppio piu' in
fretta** (1,75 volte) di quando sono tutti pieni (0,70). E' il conto che si fa chi decide
di non portare aggiornamenti: sulla scheda tecnica non si guadagna niente, ma si arriva al
venerdi' sapendo dove mettere le mani - e vale piu' che portare un aggiornamento
sbagliato, che quella conoscenza la spende senza restituire prestazione. A fine stagione ne resta un terzo: la macchina nuova e' un'altra
macchina, ed e' il motivo per cui a marzo brancolano tutti. Dopo un cambio di regolamento
ne resta il 15%.

Il salto vero lo fanno i **pacchetti di aggiornamento**: si scelgono componente e taglia,
si pagano, arrivano dopo una, tre o sei gare. E possono non funzionare. Quanto spesso
dipende dalla *fiducia del reparto*, che mette insieme:

| Cosa | Peso |
|---|---|
| Reparti (aero, meccanica, powertrain, pesati per il tipo di componente) | 42% |
| Strumenti con cui si valida: galleria, CFD, ufficio tecnico, fabbrica, simulatore - e quanto sono vecchi | 28% |
| Il direttore tecnico | 16% |
| Ore di galleria concesse dalla scala ATR | 14% |
| in aggiunta: correlazione dai test privati (+22%) e conoscenza della vettura (+10%) | |
| in sottrazione: la taglia del pacchetto (medio -6%, grande -14%) | |

**E quanto rende, che e' la regola contro le dinastie.** Un pacchetto non e' una fattura:
e' un pezzo disegnato e provato in galleria del vento, e **quante ore di galleria si hanno
lo decide dove si e' finiti l'anno prima** — dal 70% del primo al 115% dell'ultimo. E' la
scala ATR, che la Formula 1 ha scritto apposta perche' chi vince non vinca per sempre, e
adesso pesa dove deve pesare: sul guadagno del pacchetto.

Prima non c'era, e si vedeva. Il reparto della prima della classe vale 88 contro i 59
dell'ultima — una volta e mezza — e il recupero regolamentare non bastava a compensarlo: un
pacchetto grande rendeva **4,95 alla McLaren e 4,52 alla Cadillac**. Chi era davanti si
sviluppava *meglio* di chi inseguiva, e la classifica non poteva che congelarsi. Con l'ATR
al suo posto lo stesso pacchetto rende 4,29 alla prima e 4,82 all'ultima, e i piu' avvantaggiati
sono il secondo e il terzo, che hanno il reparto forte e hanno ancora margine da recuperare:
esattamente chi, nella realta', il campione se lo va a riprendere.

**Quanto costa, e chi ci lavora.** Un aggiornamento non e' una fattura: e' un gruppo di
persone che per settimane disegna, prova in galleria, fa i pezzi e li monta. Il conto si
legge in chiaro prima di firmare - materiali piu' straordinari - ma il vincolo vero e'
un altro: **quelle persone non si sdoppiano**.

| Taglia | Persone | Gare | Costo tipico (fondo) | Resa | Punti per M$ |
|---|---|---|---|---|---|
| Piccolo | 10 | 1 | 1,6 M$ | 1,0 | 0,63 |
| Medio | 26 | 3 | 3,8 M$ | 2,6 | 0,70 |
| Grande | 52 | 6 | 7,0 M$ | 5,6 | 0,83 |

**La resa non e' proporzionale al costo, ed e' apposta.** Sei fondi limati uno alla volta
non fanno un fondo nuovo: un pacchetto grande e' l'unico modo di fare un gradino invece di
una deriva, perche' si riparte dal concetto e non dal pezzo. Quello che si paga in cambio
non e' in fattura - e' il rischio che non funzioni, sono le cinquantadue persone bloccate
per sei gare, ed e' la macchina da ricapire. Finche' il rendimento per milione era piatto
(0,63 - 0,63 - 0,69) la scelta razionale era sempre la stessa, il piccolo, che rischia
meno: in due stagioni intere le squadre aprivano **217 pacchetti piccoli, 16 medi e 9
grandi**, mezzo pacchetto vero a squadra all'anno, e la griglia non faceva mai un salto.
Ribaltare il conto pero' non e' bastato: misurando perche' le squadre continuavano a non
farlo, nel **47% delle occasioni** il pacchetto grande era ammissibile ma perdeva comunque
il confronto sul rendimento per milione contro un piccolo o un medio. E non poteva che
finire cosi': un reparto che ottimizza il margine a ogni gara non fara' mai un gradino, per
costruzione. Non e' un numero da ritoccare - **e' una decisione diversa**.

Percio' il pacchetto grosso e' una voce a se'. Lo si mette in programma dalla seconda gara,
i soldi si mettono da parte invece di guardare quello che avanza settimana per settimana, e
non lo si mette in concorrenza con un pacchetto piccolo: uno si fa per limare, l'altro per
cambiare marcia. Il tetto e' **due all'anno**, e il secondo non prima di meta' stagione,
quando il primo ha girato e ha detto se la strada era quella. Ci arriva chi si fida dei
propri strumenti - la probabilita' di metterlo in programma e' la fiducia del reparto -
quindi chi sa di non correlare continua a portare pacchetti piccoli e sicuri, e fa bene.

| Pacchetti aperti per squadra per stagione | prima | adesso |
|---|---|---|
| Piccoli | 10,8 | 5,8 |
| Medi | 0,8 | 2,3 |
| Grandi | 0,5 | 1,1 |

Il massimo osservato e' due all'anno, e ci arrivano le squadre di vertice; le tre piu'
deboli della griglia non ne portano mai uno, perche' sette milioni e cinquantadue persone
sono un impegno che non hanno. **Il salto se lo permette chi ha gli strumenti per non
sbagliarlo.**

Un pacchetto grande sull'aerodinamica impegna 52 persone del reparto per sei gare. Se il
reparto ne ha 88, il secondo pacchetto grande non parte: *"servono 52 persone e il reparto
ne ha 36 libere: o si assume, o si chiude un cantiere"*. E' qui che l'organico smette di
essere un numero e diventa la ragione per cui una squadra sviluppa piu' in fretta di
un'altra.

Da li' escono quattro esiti: *fallito* (da -30% a +15% del previsto), *sottotono*, *in
linea*, *oltre le attese*. Con un pacchetto grande una squadra di vertice fallisce circa
una volta su sei, una di coda una volta su tre. Il banco dell'Officina mostra la forbice prima
di spendere, e gli ingegneri dicono cosa ci sta tradendo.

Un pacchetto sbagliato pero' non si scopre in fabbrica: si scopre in pista. La specifica
nuova va in macchina e il verdetto arriva dopo che ha girato un weekend, quando i
cronometri dicono un'altra cosa rispetto alla galleria. A quel punto tocca decidere, e
nessuna delle due strade e' gratis:

| | Cosa costa | Cosa lascia |
|---|---|---|
| Rimontare la vecchia | il 20% del prezzo del pacchetto - i disegni ci sono, i pezzi no | la macchina di prima, e il pacchetto pagato e' buttato |
| Tenerla e affinarla | il 6% a gara per quattro gare, e un banco del reparto occupato | una possibilita' di venirne a capo, che dipende da quanto il reparto sa capire perche' non funziona |

Quanto convenga insistere dipende dagli strumenti. Su duecento pacchetti falliti uguali,
la Ferrari che insiste finisce a +0,37 sulla specifica vecchia e resta sotto nel 12% dei
casi; la Williams a +0,23 con il 18%; la Haas a +0,15 con il 26%, e per lei quel banco
occupato per quattro gare pesa il doppio. Chi rimonta la vecchia torna sempre esattamente
da dove era partito. Spesso un pacchetto fallito non peggiora la macchina, semplicemente
non porta niente: in quel caso non c'e' niente da rimontare e l'unica strada e' provare a
capirlo. Le scuderie del computer decidono con lo stesso criterio, e a fine stagione ogni
verifica aperta si chiude da sola: la macchina nuova e' un'altra macchina.

C'e' un terzo costo, oltre ai soldi e al tempo: **l'assetto va ritrovato**. Un fondo nuovo
non e' un pezzo in piu' sulla stessa macchina, e quello che si sapeva su come farla
funzionare vale meno di prima. Un pacchetto grande mette in discussione fino al 45% della
conoscenza della vettura e buona parte del lavoro fatto sui singoli circuiti; uno piccolo
quasi niente. Anche un pacchetto fallito costa la meta' di quel disturbo, perche' in pista
ci e' comunque andato. Simulatore e pista di proprieta' riducono il conto: e' li' che si
fa il lavoro che altrimenti tocca fare il venerdi'.

**Ma quella conoscenza non si butta: si mette da parte.** Il reparto sa ancora quali
domande farsi - come si comporta in appoggio, dove va la finestra della gomma, cosa
risponde a un millimetro di ala - e deve solo tornare a rispondersele su una macchina che
adesso e' un'altra. Reimparare e' molto piu' veloce che imparare la prima volta: il 38%
di quello che si e' messo via rientra a ogni gara, e da un pacchetto grande si torna
dov'eravamo in due o tre appuntamenti.

| | subito dopo | dopo 1 gara | dopo 2 | dopo 3 |
|---|---|---|---|---|
| Piccolo | 93% | 100% | | |
| Medio | 83% | 95% | 102% | |
| Grande | 70% | 88% | 99% | 107% |

**E adesso quella conoscenza costa qualcosa.** Prima valeva un centesimo al giro, cioe'
niente: le prove del venerdi' lavavano via tutto e si poteva rifare la macchina ogni tre
gare senza pagarla mai. Adesso pesa anche su **quanto bene si legge la pista** - i dati
arrivano uguali, ma nessuno sa ancora quale manopola risponde a cosa - e quel pezzo le
prove non lo lavano via, perche' non e' un punto di partenza sbagliato: e' un errore
residuo che resta li' anche a fine turno. Fra una macchina capita del tutto e una da
scoprire ballano **0,24 s al giro** a Barcellona, 0,21 a Monza.

Da qui esce il conto vero di un pacchetto grande, ed e' il conto che si fa in pista: porta
**+0,14 s**, ma nel weekend d'esordio se ne tiene indietro **0,05** perche' la macchina e'
da ricapire. Un terzo di quello che vale arriva alla seconda gara, non alla prima. E' il
motivo per cui una squadra porta un fondo nuovo, va male un venerdi', e poi sparisce
davanti.

### L'officina

Un pezzo nuovo non e' solo "+3 punti": qualcuno ha deciso com'e' fatto. Dalla pagina
**Officina** quelle decisioni si prendono, si vedono e si pagano, e le regole sono le stesse
per tutte le squadre in griglia.

**La macchina.** La monoposto con la nostra livrea si gira a 360 gradi, montata o aperta nei
suoi pezzi. Per non pesare sulla scheda video non c'e' un'animazione: il gioco scatta un
giro di sessanta foto quando la scena cambia, e poi sfoglia quelle. Dove il 3D non parte
restano i pannelli, e il resto funziona uguale.

**Il banco.** Ogni pezzo ha un *concetto* e due o tre scelte sue:

| Concetto | Resa | Fiducia | Com'e' |
|---|---|---|---|
| Prudente | 88% | +8% | si rompe e si usura meno |
| Equilibrato | 100% | pari | la via di mezzo |
| Estremo | 118% | -12% | piu' delicato |

Le scelte (la corda dell'ala, i canali e l'altezza del fondo, l'ingombro delle fiancate, la
rigidezza delle sospensioni...) spostano carico, resistenza, peso e delicatezza, e
cambiano la forma del modello: il pezzo montato resta in azzurro accanto a quello nuovo. Le
forme sono accentuate apposta, perche' quelle vere sono differenze di millimetri. I pezzi
devono anche andare d'accordo fra loro: un'ala davanti carica con una dietro scarica
rende meno della somma. La strada giusta non e' scritta da nessuna parte: cambia da
macchina a macchina, e la si scopre coi dati. Chi non vuole decidere preme **Lascia fare al
reparto**, e i tecnici disegnano con quello che sanno.

**Le tappe.** Un pacchetto passa da idea, CFD, galleria, disegno, officina e pista. Per
strada si puo' intervenire pagando: un'altra prova alza la fiducia, anticipare accorcia i
tempi e la abbassa, rifinire alza la resa ma costa una gara in più. Con **Ci pensa il reparto** lo fanno loro.

**I dati.** Ogni weekend e ogni test riempiono l'archivio, ma finche' nessuno li legge non
servono: quanti se ne smaltiscono dipende da simulazione, strumenti e gente. Si puo' dire
quale pezzo leggere per primo. Conoscere un pezzo stringe la forbice delle previsioni,
alza la fiducia e fa capire da che parte va disegnato. Le conoscenze invecchiano, e un
regolamento nuovo ne cancella buona parte.

**Il simulatore.** Si cambiano piu' pezzi insieme e si rifa' il giro su tutte le piste del
calendario, con lo stesso modello che decide le gare. Dice i secondi pista per pista, il
carico, la resistenza, il peso e la punta, sempre con un margine: e' una stima, e con pochi
dati sbaglia di piu'.

**La Galleria.** L'aria attorno alla macchina mentre la si disegna: filetti colorati con la
velocita', pressioni sulla carrozzeria (blu dove aspira, rosso dove spinge), e una vista
*Cosa cambia* che accende solo le zone diverse da prima. Si guarda tutta intera o un pezzo
solo. Sotto ci sono i chili di carico e di resistenza pezzo per pezzo a 250 all'ora: sono
gli stessi numeri che decidono il giro, solo smontati. I flussi invece sono un modello
semplice e non una vera simulazione dell'aria: seguono la forma del pezzo e il carico che
fa, con le differenze accentuate perche' si vedano. Con strumenti modesti si leggono meno
filetti e zone piu' grossolane.

### La sede e le tecnologie

**La sede** e' un plastico in 3D da girare: ogni struttura e' un edificio che cresce col suo
livello, e quando c'e' un cantiere si vede la gru. Cliccandone uno si entra nel suo albero di
tecnologie, 43 in tutto: nastro mobile e laser nella scia per la galleria, schede grafiche e
vortici risolti per il CFD, autoclavi e stampa in metallo per la fabbrica, e cosi' via.

Ogni tecnologia chiede un livello minimo della struttura, a volte un'altra prima di lei, e fa
una cosa precisa: pacchetti piu' affidabili o meno cari, piu' dati letti, soste piu' svelte,
una Galleria che vede meglio. Resta all'avanguardia tre stagioni e poi rende un po' meno ogni
anno, finche' non la si rinnova a prezzo ridotto.

**I cantieri.** D'inverno un lavoro si chiude durante la pausa. A stagione in corso dura
qualche gara, e intanto quella struttura rende il 10% in meno. Se ne tengono aperti due per
volta. I soldi sono quelli del budget costruzioni, e le squadre del computer seguono le
stesse regole.

### La squadra: chi decide, chi litiga, chi risponde

**Il tuo ruolo.** Una carriera si gioca in tre modi, e si sceglie insieme alla squadra:

| Ruolo | Decidi | Non decidi |
|---|---|---|
| Proprietario | chi guida la squadra e l'obiettivo della stagione; soldi, sponsor, strutture e programmi solo se vuoi | la macchina, il muretto, il tavolo tecnico |
| Team principal | macchina, sviluppo, gare, tavolo tecnico, col parere dei responsabili | soldi e strutture: si chiedono al proprietario |
| Tutti e due | tutto | niente, ma rispondi di tutto |

**Se fai solo il proprietario va tutto da sé**: riunioni, imprevisti della settimana, pacchetti,
omologazioni, prove private, contratti, voto in Commissione, sponsor, sede, organico e programmi
li decidono il team principal e i responsabili. Puoi sempre metterci mano, e in Riunioni (vista
*Squadra e accordo*) riprenderti soldi e sede. **Se ti siedi tu al muretto** le deleghe tornano
indietro: decidi tu, e i responsabili ti dicono cosa farebbero.

Le pagine che non sono tue restano aperte da guardare. Il proprietario assiste alle riunioni,
viene a sapere le decisioni col loro perche', puo' chiedere spiegazioni, mettere soldi o imporsi:
imporsi pero' toglie autorita' al team principal, e la fabbrica lavora peggio. Il team principal
ha un obiettivo e la fiducia di un proprietario: se finisce viene esonerato, e riparte da chi lo vuole.

**Cambiare chi guida** (Riunioni, vista *Alla guida*). Il proprietario puo' prendersi il posto del
team principal quando vuole, tenendo quello di prima come vice o pagandogli la buonuscita. Da li'
in poi il risultato pesa su di lui: a fine anno la reputazione della squadra sale o scende con
l'obiettivo. Il voto di chi si improvvisa parte basso e cresce gara dopo gara. Per tornare solo
proprietario serve qualcuno all'altezza: si vede una forbice, si fanno fino a tre colloqui fra una
gara e l'altra, e parlando escono il voto vero, il carattere e quello che vuole (mani libere, un
obiettivo onesto, un ingaggio piu' alto). Puo' anche dire di no. Ogni cambio costa qualche gara
di assestamento, anche alle squadre del computer.

**Il title sponsor dà il nome alla squadra** (Società, *Finanze e sponsor*, *Title sponsor*). Quando
firma, il suo nome entra in quello ufficiale — Oracle Red Bull Racing, McLaren Mastercard F1 Team — e
quando se ne va sparisce. Formula E ed endurance hanno ognuna il suo: può essere un marchio che sta già
sulla monoposto, che lì paga il 15% in meno, o uno nuovo, che in Formula 1 non si siederebbe al tavolo.
Tecnologia, pagamenti e logistica pagano di più per l'elettrico; benzina, lubrificanti e orologi per
Le Mans. Sulla Red Bull il marchio di casa c'è sempre, sul
cofano e sul muso: il title gli si affianca sulle pance e sull'ala, e nessun'altra bibita ci sale (tranne
Rauch, che le riempie le lattine). Senza title un programma perde un quarto delle entrate dagli sponsor. Nel 2027
l'Alpine del computer passa da BWT a Gucci, come nella realtà. Chi lascia soldi e sponsor ad altri si trova il
nome già firmato.

**Il mercato degli sponsor** (Società, *Finanze e sponsor*, *Sponsor*) ha 419 marchi veri col loro logo.
Ogni settore tratta a modo suo: le banche e le assicurazioni firmano a lungo, con molto fisso e pochi
premi; le cripto pagano sopra il mercato ma firmano per uno o due anni e non sono fedeli; bevande e birre
pagano il podio; moda e orologi comprano il blasone e non si siedono con chi non ha storia; i fornitori
tecnici pagano poco, chiedono poco e lavorano con mezza griglia. Non comprano tutti insieme: ogni stagione
poco più della metà cerca una squadra, e l'anno dopo il giro cambia. L'elenco si filtra per fascia e per
settore, si ordina per offerta, durata o nome, e con *Tutti i marchi* si vede anche chi dice di no, e
perché.

**Le invenzioni** (Vettura, *Invenzioni*). Un pacchetto fa meglio una cosa nota; un'invenzione ne fa
una che nessuno aveva pensato. Si prende un pezzo e uno o due principi fra dieci (aria soffiata,
stallo comandato, carbonio che cede, massa in controfase, assi collegati, doppio piano, vortici,
forma che cambia a caldo, comando nascosto, ventola): sono più di cinquecento strade, e la modifica
si vede addosso alla macchina in 3D. Ogni anno, e di nuovo durante la stagione, i tecnici portano
idee loro.

- **La stessa idea non rende uguale su due macchine.** Dipende da come è nata la monoposto: quello
  che non ha funzionato da altri può funzionare da noi, e il contrario. Studiandola si stringe il
  margine, correndoci matura.
- **Più si osa più si rischia.** *Dentro le righe*, *al limite* o *oltre*. Si può chiedere un parere
  alla federazione: un sì copre per l'anno, ma da lì in poi gli altri cominciano a guardare. Un
  reclamo accolto vieta l'idea a tutti da subito, e se si era andati oltre costa 15 punti nei
  costruttori e una multa.
- **Niente dura.** I rivali riconoscono le idee, le copiano o protestano. D'inverno la federazione ne
  vieta fino a tre. Quando la griglia corre troppo toglie dal 4 al 7% di carico a tutti: chi ha
  un'aerodinamica forte lo ritrova prima, e in un anno e mezzo si è tornati veloci. Dopo cinque anni
  un divieto decade, e con un regolamento nuovo si riparte da un foglio bianco.

Le squadre del computer inventano, copiano e protestano con le stesse regole.

**Il tavolo tecnico.** Ogni due o tre gare due reparti vogliono due macchine diverse: chi fa il
motore chiede radiatori grandi, chi fa l'aria fiancate strette. Si da' ragione a uno, si mettono a
lavorare insieme, o si lascia scegliere al direttore tecnico. Chi avesse ragione lo dice la pista
tre gare dopo. Chi si sente dare torto troppe volte smette di collaborare, e quanto si capiscono le
persone sposta la velocita' dello sviluppo. Per chi si fa motore e telaio in casa conta anche di
piu': l'integrazione fra i due e' un vantaggio solo se i reparti si parlano.

**La riunione tecnica.** Dopo ogni gara, cinque punti: situazione, sviluppi, problemi, soluzioni,
futuro. A ognuno parla chi ne risponde, con i numeri della squadra. Le soluzioni si approvano al
tavolo, al massimo due per volta.

**Gli occhi sui rivali.** Nei weekend i tecnici guardano le altre macchine. Si sceglie chi seguire;
quando la si conosce abbastanza si vede come l'hanno disegnata e ne esce uno spunto da portare in
officina. Rende se la nostra macchina lavora in modo simile, poco se va dalla parte opposta.

**Le persone.** Lo staff parte da nomi veri del paddock a inizio 2026: team principal, direttori
tecnici, progettisti, aerodinamici, motoristi, strateghi, ingegneri di pista, piu' una cinquantina
di liberi. Fra i piloti ci sono i ragazzi di Formula 2 e Formula 3. Valori, ingaggi ed eta' sono
stime di gioco. Le carriere gia' cominciate ricevono i nomi nuovi fra i liberi.

### La settimana fra una gara e l'altra

Nella Home, scheda **La settimana**: sette giorni in fila, dalla riunione del lunedi' alla gara.
Si va avanti un giorno per volta, o si preme il prossimo evento e si parte subito.

**Le mezze giornate.** Tre, e in ognuna si fa una cosa sola: la galleria (il pacchetto in arrivo,
i dati di gara, la taratura), il simulatore (i titolari, la riserva, il pezzo nuovo), i meccanici
(prove di sosta, riposo, una mano in fabbrica). Se non scegli vale la proposta del reparto.

**Quello che capita.** Da una a tre questioni per settimana, prese da sedici tipi e legate a come
sta la squadra: lo sponsor che vuole un pilota a cena, i cassoni fermi in aeroporto, una partita di
carbonio venuta male, un tecnico che ha ricevuto una telefonata, la FIA che vuole i conti, due
compagni che non si parlano. Ogni strada dice quanto costa e cosa ci si aspetta; dove c'e' un
rischio lo dice, senza dire come va a finire. Certe risposte tornano indietro dopo tre gare.

**Le scadenze e la delega.** Una questione non decisa in tempo la decide chi ne risponde, e se e'
uno bravo di solito sceglie bene. Con **Ci pensano i responsabili** fanno tutto loro. Il
proprietario decide su soldi e sponsor, il team principal sul resto. Alle squadre del computer
capitano le stesse cose, con le stesse conseguenze.

### Le bandiere

Sono quelle dell'Appendice H del Codice sportivo FIA, e valgono in tutte e tre le categorie.
Quella che riguarda la pista sta in alto al centro, il pezzo di pista interessato si accende
sulla mappa 2D, e quella che riguarda una macchina sola compare nel tabellone accanto al nome.

| Bandiera | Quando esce | Cosa cambia |
|---|---|---|
| Gialla | un'uscita, una macchina ferma di lato | in quel punto si rallenta e non si sorpassa |
| Doppia gialla | c'è una macchina in mezzo, o i commissari | si rallenta molto; chi non alza il piede rischia dieci secondi |
| Gialla a strisce rosse | olio, pezzi, le prime gocce | si perde aderenza e si sbaglia di più; resta almeno quattro giri |
| Bianca | una macchina danneggiata gira piano | avviso |
| Blu | si sta per essere doppiati | chi si sposta ci lascia fra i sei decimi e il secondo e due, chi passa qualcosa anche lui |
| Bianconera | terzo avviso per i limiti della pista, o una manovra al limite | dalla volta dopo si paga |
| Nera col disco arancione | la macchina è troppo rovinata | si rientra a fine giro a riparare, volenti o no |
| Nera | tre contatti gravi puniti nella stessa gara | squalifica |
| Rossa | barriere da rifare, pista bloccata, troppa acqua | tutti fermi, distacchi azzerati, si riparte |
| Verde, scacchi | pista libera, fine | |

Le neutralizzazioni non sono uguali dappertutto:

- **Formula 1**: safety car o virtual safety car, box sempre aperti. Con la rossa si cambiano le
  gomme gratis e si riparte da fermi. Capita circa una gara ogni dieci.
- **Formula E**: safety car o **Full Course Yellow**, tutti a cinquanta all'ora. Con la rossa
  l'orologio della gara si ferma. Chi deve riparare perde quasi tutto: qui ai box non ci si va
  mai.
- **Endurance**: la **Full Course Yellow** è per i guai che si tolgono in fretta, tutti a ottanta
  all'ora e **corsia dei box chiusa**: chi è a secco entra solo per il servizio d'emergenza,
  dieci secondi di energia, e poi deve rifermarsi. La **safety car** è per quelli lunghi:
  ricompatta il gruppo, i box restano aperti finché non sta per rientrare, ed è lì che una sosta
  costa quasi la metà. A Le Mans ci sono anche le **slow zone**. Con la rossa l'orologio non si
  ferma.

### Prima del via: le strategie a confronto

Dalla schermata del weekend, **Confronta le strategie** mette in fila sette piani. Ognuno lo
corre davvero la nostra macchina, da sola in pista, con le gomme e la benzina della gara; poi
sullo stesso piano passano **trecento domeniche possibili**, con la safety car al giro giusto o
sbagliato, le gomme che durano meno del previsto e il traffico all'uscita dai box. La cosa da
guardare non è quale piano è più veloce sulla carta, ma **quanto spesso lo resta**. Il piano
scelto diventa quello del muretto. Il meteo che verrà non lo sa: il conto vale per la pista di
adesso.

Il muretto fa gli stessi conti col degrado che il regolamento chiede quell'anno, e sceglie fra i
piani che stanno in pochi secondi. Misurato su 48 gare asciutte, due per pista: il **70% a una
sosta**, il 28% a due, il resto a tre. Due soste vincono all'Hungaroring, a Interlagos, a Città
del Messico e ad Austin. La morbida fa il 22% dei giri, media e dura il 39% ciascuna.

### Il giorno dopo: l'analisi della gara

Finita la gara, **Analisi** la rilegge giro per giro in tre grafici: le posizioni, i distacchi
dal primo e il passo con ogni treno di gomme. Serve a rispondere alla domanda che la classifica
lascia aperta, cioè dove si è persa. Resta consultabile fino alla gara dopo.

### L'inverno

D'inverno non si sviluppa: si riprogetta. E' un lavoro diverso da quello che si fa fra una
gara e l'altra, e la differenza e' il tempo. In stagione un pacchetto grande blocca
cinquantadue persone per sei gare e quando arriva la macchina e' gia' un'altra; d'inverno
ci sono **sedici settimane** in cui nessuno deve correre e **cinque gruppi lavorano in
parallelo**, e quello che esce non e' un pezzo nuovo su una macchina vecchia: e' una
macchina nuova che dovrebbe risolvere i problemi di quella vecchia.

**La riunione di fine anno.** I responsabili si siedono e dicono cosa non ha funzionato, e
non sono opinioni: ogni frase esce dal distacco misurato dal migliore della griglia in
quell'area, e a dirla e' chi quel pezzo lo ha in mano davvero.

> **Bruno Petrov** — *Gestione gomme, 53 punti dal migliore*
> "Mangiamo le gomme: in gara siamo un'altra macchina rispetto al sabato, e sulle piste che
> consumano non ci siamo."

Su ogni problema il reparto mette tre proposte, e sotto ognuna ci sono le settimane, i
soldi, quanto porta e quanto rischia di non funzionare:

| | Settimane | Costo | Cosa vuol dire |
|---|---|---|---|
| Ritocco | 3 | 1,4 M$ | Si tocca quello che c'e' senza rimetterlo in discussione. |
| Revisione | 7 | 4,2 M$ | Si rifa' il gruppo, tenendo il concetto. |
| Concetto nuovo | 13 | 9,5 M$ | Si riparte dal foglio bianco. O si azzecca, o si perde l'anno. |

Il vincolo e' doppio - le settimane dell'inverno e la cassa - e si legge mentre si sceglie:
*"Settimane di reparto: 26 su 80. Costo: 19,0 M$ (in cassa 115,9)."* Quello che non ci sta
non ci sta, e lo si scopre adesso, non a marzo.

**E conta chi lo fa**, con lo stesso criterio di tutto il resto: **uomini per il 42%,
strumenti per il 33%, soldi per il 25%**. Con le stesse sedici settimane la Ferrari apre un
concetto nuovo con l'80% di fiducia e il 21% di rischio; la Cadillac lo stesso concetto lo
vede al 37%, e il suo direttore tecnico glielo dice in faccia: *"con la galleria che
abbiamo non sapremmo dire se funziona finche' non lo vediamo in pista."* Misurato su piu'
stagioni, la meta' alta della griglia porta a casa **+4,2 punti a inverno** e la meta'
bassa **+1,1**, con i tassi di riuscita che seguono i reparti - Red Bull chiude il 60% dei
cantieri e ne sbaglia il 20%, la Haas non ne chiude nessuno e ne sbaglia meta'.

**E poi c'e' quello che l'inverno da' comunque.** Non tutto passa da un cantiere: per
quattro mesi non c'e' una gara, e quindi niente trasferte, niente pezzi da avere pronti per
domenica, nessuno che stacca gente dal progetto per risolvere il problema del weekend. Le
stesse persone, senza quel rumore attorno, rendono di piu': ogni componente guadagna
qualcosa per il solo fatto che e' inverno. E' il motivo per cui una macchina di gennaio non
e' quella di novembre con qualche pezzo nuovo. Il livello e' tarato contro l'invecchiamento
- che si porta via mezzo punto a componente ogni stagione - quindi **un reparto medio sta in
pari, uno forte guadagna, uno debole arretra anche stando fermo**: Ferrari +0,30 netti a
componente, Haas -0,25.

**Il riferimento si sposta con la griglia.** Se d'inverno tutti fanno un salto, il metro con
cui si giudica una macchina si sposta anche lui: e' il mondo che va avanti, la stessa cosa
che l'invecchiamento racconta dal lato della singola vettura. Senza questo le macchine
scappavano via dal riferimento stagione dopo stagione e i rendimenti calanti finivano per
schiacciare tutti - misurato, la resa dello sviluppo scendeva da 0,98 a 0,80 e continuava a
calare. Adesso il riferimento insegue un terzo del divario ogni anno e il conto si chiude:
in otto stagioni la griglia va da 83,9 a 88,2, il riferimento da 82,1 a 85,7, **il divario
si stabilizza attorno a 2,5** e la resa dello sviluppo si assesta a 0,84 invece di
continuare a scendere. La forbice fra la prima e l'ultima intanto cresce da 13,4 a 16,2:
il livello non scappa, la differenza fra chi lavora bene e chi lavora male si'.

**Anche l'inverno rende sempre meno.** Il tetto a 99,5 che era rimasto ai cantieri invernali e
al progetto della macchina dell'anno dopo non c'è più: al suo posto c'è lo stesso rendimento
calante dello sviluppo in stagione.

**I contratti scadono anche per noi.** Un pilota in scadenza che non si rinnova se ne va a fine
stagione: il gioco avvisa in tempo, e si può trattare a mano o lasciare i rinnovi al direttore
sportivo. Lo staff invece resta: alla scadenza si rinnova da solo per due anni, allo stesso
stipendio.

**Contratti.** Rinnovi e acquisti passano da una trattativa vera, non da un si' o un no.
Il pilota apre con una richiesta e si risponde con un'offerta su cinque voci: ingaggio
fisso, durata, bonus vittoria, bonus podio, bonus per punto iridato e clausola
rescissoria. Lui giudica il pacchetto intero, non il fisso, e ai bonus da' il valore
atteso: quante vittorie, quanti podi e quanti punti si aspetta da quel sedile in un anno.
In una squadra da mondiale spostare meta' dell'ingaggio sui premi non gli cambia quasi
niente; in fondo alla griglia un bonus vittoria vale zero e lo sa. La clausola abbassa il
valore percepito - e' un vincolo a suo carico - ma e' l'unica cosa che protegge davvero da
chi lo vuole: se c'e', si paga quella cifra invece dell'indennizzo. Le trattative hanno un
numero limitato di giri: sparare basso per vedere l'effetto le brucia.

**Il livello delle monoposto non ha un tetto.** Averlo a 100 significava che prima o poi
tutti ci arrivavano: su sedici stagioni misurate, i componenti sopra 97 passavano dallo 0%
al 36% e le prime squadre diventavano indistinguibili, appoggiate allo stesso muro. Adesso
il numero e' libero di crescere, e a rallentarlo non e' un limite ma la difficolta'.

Ogni ciclo tecnico ha un **riferimento** - il livello a cui sta la griglia quando un
regolamento e' nuovo - e da li' si misura quanto e' faticoso guadagnare ancora:

| Livello del componente | Quanto rende ancora lo sviluppo |
|---|---|
| 12 punti sotto il riferimento | x1,30 - i problemi grossi sono ancora tutti li' |
| al riferimento | x1,05 |
| 8 sopra | x0,77 |
| 13 sopra | x0,54 |
| 18 sopra | x0,36 |
| 28 sopra | x0,17 |

Non si arriva mai a zero: si arriva a rendimenti cosi' bassi che conviene spendere altrove.
Chi spinge al massimo dentro un ciclo lungo arriva intorno a 105 e li' si ferma, perche' il
guadagno di un pacchetto grande scende da +5,1 a +1,5 e l'invecchiamento se lo mangia. Chi
e' sotto il riferimento recupera piu' in fretta di quanto la testa scappi.

**A ogni cambio di regolamento il livello si ricalcola al ribasso.** Non e' un reset: e'
che la macchina nuova nasce peggiore di quella perfezionata per anni, e piu' ci si era
raffinati piu' se ne perde. Il riferimento del ciclo sale di un paio di punti - la
tecnologia avanza - ma quello che si era accumulato sopra si conserva solo in parte, dal
25% se il regolamento e' una rivoluzione al 90% se e' un ritocco, e chi ha preparato il
nuovo ciclo ne conserva molto di piu' degli altri.

Su sedici stagioni con un ciclo ogni cinque anni viene fuori un dente di sega: dentro il
ciclo la griglia si allunga (divario da 12,7 a 17,3 punti), al cambio si accorcia di colpo
(a 10,2) e tutti scendono, i primi molto piu' degli ultimi - la migliore da 95,7 a 86,5,
l'ultima da 78,4 a 76,3. Nessun componente si accumula piu' contro un tetto.

**Costruire non passa dal tetto di spesa.** Come nella realta': il regolamento finanziario
tiene la spesa in conto capitale - una galleria del vento, un simulatore, un capannone
nuovo - fuori dal budget tecnico, e le da' un limite suo, contato su piu' stagioni invece
che anno per anno. Nel gioco sono **45 M$ su quattro stagioni**, con una scala che arriva a
**70 M$ per l'ultima in classifica**: serve proprio a lasciare a chi e' indietro il modo di
rimettersi in pari. Dentro il tetto tecnico resta la gestione di quello che si e'
costruito - energia, manutenzione, chi ci lavora - che per una squadra attrezzata sono
37-39 M$ l'anno.

Prima era tutto dentro il cap, e si vedeva: le strutture si mangiavano fra il 27% e il 43%
del budget tecnico ogni stagione, cioe' un quarto abbondante dei soldi dello sviluppo
finiva in mattoni. E il conto non tornava comunque: una squadra perdeva **10,3 punti di
strutture l'anno** per obsolescenza e con tutto il budget delle costruzioni ne comprava
**1,2**. Un divario di nove volte, che nessuna gestione poteva colmare.

Rimessi in scala tutti e due i lati - i potenziamenti costano meno della meta' di prima, e
l'invecchiamento un terzo - adesso si perdono 3,1 punti l'anno e con il budget pieno se ne
comprano 2,8. Su otto stagioni misurate: chi costruisce quanto puo' resta a **80,5**, chi
non costruisce mai scende a **77,7**, e il limite si sente davvero - due stagioni di
investimenti pieni e poi due di attesa, perche' la finestra dei quattro anni e' esaurita.

L'unica cosa che sta fuori da entrambi i tetti e' costruirsi un autodromo: Fiorano e' della
Ferrari e il Red Bull Ring della Red Bull, cioe' proprieta' del gruppo e non del reparto
corse. Si paga con la cassa e basta - 140 M$ - ma da li' in poi mantenerlo e potenziarlo
segue le regole di tutte le altre strutture.

E una pista di proprieta' e' un posto vero: compare fra i circuiti dove andare a provare.
Fiorano sta nei dati come tracciato (2,976 km, 14 curve) insieme a un modello generico per
chi se ne costruisce una, che prende il nome della squadra; il Red Bull Ring c'era gia',
perche' e' anche una gara del mondiale. Girarci non costa niente oltre ai materiali: e' li'
che una pista di proprieta' comincia a ripagarsi.

**Fondare una squadra, e cosa vuol dire davvero.** Si sceglie un nome, una sede, una
livrea e il motorista a cui chiedere la power unit; poi si decide quanto si mette sul
tavolo, ed e' l'unica scelta che conti perche' da li' dipende tutto il resto.

| | sul tavolo | dopo la quota | reputazione |
|---|---|---|---|
| Casa costruttrice | 900 M$ | 450 M$ | 42 |
| Progetto privato | 650 M$ | 200 M$ | 30 |
| Sfida da garage | 600 M$ | 150 M$ | 22 |

La differenza sono i **450 M$ di quota di ingresso**, che non restano in cassa: vanno
alle undici squadre gia' iscritte, quaranta milioni a testa, a compensarle del piatto che
da adesso si divide in dodici. Si chiama anti-diluizione ed e' cosi' che si entra
davvero.

Quello che si trova il giorno dopo:

- **Dal promoter, il primo anno, non arriva niente.** Il montepremi si divide fra chi si
  e' classificato nei campionati scorsi, e uno che e' appena arrivato nei campionati
  scorsi non c'era. Il secondo anno arriva la sola colonna di merito, meno della meta';
  dal terzo si conta come tutti. E' la cosa che piu' di ogni altra rende dura la prima
  stagione, ed e' successa alla Haas.
- **Una macchina un secondo e mezzo dietro l'ultima**, e piu' di tre dietro la prima.
  Cambio e freni si comprano gia' fatti da chi li fa per mezza griglia, tutto il resto
  e' disegnato da zero da gente che quella macchina non l'ha mai vista girare.
- **Galleria del vento in affitto, nessun simulatore, una fabbrica da tirare su.**
  Portare tutte le strutture al livello di una squadra di meta' gruppo costa circa
  **400 M$**: con il limite ordinario in conto capitale non ci si arriva nemmeno avendoli,
  quindi il regolamento concede a chi entra fino a **190 M$ in piu' all'anno**, che si
  spengono nell'arco di sei stagioni. E' quello che rende il capitale iniziale una scelta
  e non un numero.
- **Il proprietario paga il buco, e non e' poco.** Una squadra nuova perde circa **60 M$
  l'anno** solo per esistere: gli incassi sono 15-25, i costi fissi 76-80. Il capitale e'
  l'autonomia, e quello che avanza dopo aver coperto il buco e' il budget di sviluppo -
  66 M$ l'anno per una casa costruttrice, 20 per un progetto privato, 11 per un garage.
- **Uno sponsor, forse due.** Gli accordi grossi chiedono un nome che non si ha. Restano
  l'officina di provincia e il distributore regionale, che pagano poco e ci credono.
- **Due piloti che hanno detto di si'**: un veterano che sa dire se la macchina va, e un
  ragazzo che si prende l'occasione dove gliela danno. Contratti di un anno, pagati sopra
  il loro valore, perche' quello e' il prezzo per convincere qualcuno a salire su una
  macchina che non esiste.
- **Si parte ultimi, e per una volta conviene**: la scala ATR da' a chi sta in fondo tutte
  le ore di galleria. E' l'unico vantaggio che c'e', e va speso.

**E si sale piano.** Con una casa costruttrice dietro, giocando bene, il distacco
dall'ultima delle altre passa da un secondo a nove decimi in sei stagioni: prima si
peggiora - mentre si costruisce la fabbrica gli altri sviluppano - e solo dopo si comincia
a recuperare. Con un progetto privato si galleggia intorno al secondo e mezzo finche' non
arrivano montepremi e sponsor. Con un garage si sopravvive, e basta. Non e' una difficolta'
tarata a tavolino: e' quello che esce dai conti, ed e' anche quello che succede davvero a
chi entra in Formula 1.

**Il nome se lo si fa, e ci vogliono anni.** La reputazione non era mai cambiata in tutta
la carriera: adesso a fine stagione ogni squadra si muove di un quarto verso quello che i
risultati dicono che vale, e chi e' entrato da poco ha comunque un tetto che si alza da
solo, una stagione per volta. Serve a rendere vero quello che si sente giocando una
squadra nuova: all'inizio dicono di no tutti - ingegneri, piloti, sponsor - e non c'e'
niente da fare se non arrivare davanti a qualcuno. Una scuderia che sale di un posto
l'anno passa da 30 a 57 in sette stagioni, e a quel punto le porte cominciano ad aprirsi.

**Fondare una squadra, e cosa vuol dire davvero.** Si sceglie un nome, una sede, una
livrea e il motorista a cui chiedere la power unit; poi si decide quanto si mette sul
tavolo, ed e' l'unica scelta che conti perche' da li' dipende tutto il resto.

| | sul tavolo | dopo la quota | reputazione |
|---|---|---|---|
| Casa costruttrice | 900 M$ | 450 M$ | 42 |
| Progetto privato | 650 M$ | 200 M$ | 30 |
| Sfida da garage | 520 M$ | 70 M$ | 22 |

La differenza sono i **450 M$ di quota di ingresso**, che non restano in cassa: vanno
alle undici squadre gia' iscritte, quaranta milioni a testa, a compensarle del piatto che
da adesso si divide in dodici. Si chiama anti-diluizione ed e' cosi' che si entra
davvero.

Quello che si trova il giorno dopo:

- **Dal promoter, il primo anno, non arriva niente.** Il montepremi si divide fra chi si
  e' classificato nei campionati scorsi, e uno che e' appena arrivato nei campionati
  scorsi non c'era. Il secondo anno arriva la sola colonna di merito, meno della meta';
  dal terzo si conta come tutti. E' la cosa che piu' di ogni altra rende dura la prima
  stagione, ed e' successa alla Haas.
- **Una macchina un secondo e mezzo dietro l'ultima**, e piu' di tre dietro la prima.
  Cambio e freni si comprano gia' fatti da chi li fa per mezza griglia, tutto il resto
  e' disegnato da zero da gente che quella macchina non l'ha mai vista girare.
- **Galleria del vento in affitto, nessun simulatore, una fabbrica da tirare su.** Con
  il limite normale in conto capitale non ci si arriva, quindi il regolamento concede a
  chi entra **190 M$ in piu'** per mettersi in pari: e' quello che rende il capitale
  iniziale una scelta e non un numero.
- **Uno sponsor, forse due.** Gli accordi grossi chiedono un nome che non si ha. Restano
  l'officina di provincia e il distributore regionale, che pagano poco e ci credono.
- **Due piloti che hanno detto di si'**: un veterano che sa dire se la macchina va, e un
  ragazzo che si prende l'occasione dove gliela danno. Contratti di un anno, pagati sopra
  il loro valore, perche' quello e' il prezzo per convincere qualcuno a salire su una
  macchina che non esiste.
- **Si parte ultimi, e per una volta conviene**: la scala ATR da' a chi sta in fondo tutte
  le ore di galleria. E' l'unico vantaggio che c'e', e va speso.

**Il nome se lo si fa, e ci vogliono anni.** La reputazione non era mai cambiata in tutta
la carriera: adesso a fine stagione ogni squadra si muove di un quarto verso quello che i
risultati dicono che vale, e chi e' entrato da poco ha comunque un tetto che si alza da
solo, una stagione per volta. Serve a rendere vero quello che si sente giocando una
squadra nuova: all'inizio dicono di no tutti - ingegneri, piloti, sponsor - e non c'e'
niente da fare se non arrivare davanti a qualcuno. Una scuderia che sale di un posto
l'anno passa da 30 a 57 in sette stagioni, e a quel punto le porte cominciano ad aprirsi.

**Il montepremi ha due colonne.** Come nella realta': una parte del piatto e' uguale per
tutti - 47 M$ a testa, il 45% dei 1150 distribuiti dal promoter - e il resto va a scalare
sul piazzamento nel costruttori. Meta' di quello che incassa una squadra non dipende da
dove e' arrivata, ed e' il motivo per cui una di coda sta in piedi. C'e' anche il premio di
anzianita', il 5% del piatto, che nella realta' prende chi c'e' da sempre e porta pubblico
e sponsor a tutto il campionato: nel gioco e' un flag in `data/teams.json`, oggi acceso
sulla Ferrari.

Prima c'era una sola scala, tutta legata al piazzamento: il primo prendeva 172 M$ e
l'ultimo 53, un rapporto di **3,26**. Adesso sono 137 e 75, cioe' **1,84**, e la Ferrari da
prima arriva a 195 con l'anzianita'.

**Le scuderie del computer fanno il budget come si fa un budget.** Prima spendevano in
proporzione a quanto avevano in banca, e si vedeva: dare piu' soldi a una squadra di coda
non la salvava, ne spendeva di piu' e chiudeva in perdita lo stesso. Adesso partono da
quello che incassano, tolgono i costi che non si possono evitare - stipendi, strutture,
piloti, motore, trasferte, e una riserva per i danni, che arrivano sempre - e mettono sul
tavolo quello che resta. E' un portafoglio di stagione, non un limite sul singolo impegno:
un vincolo per pacchetto non bastava, perche' chiuso uno se ne apriva un altro e a fine
anno il conto era triplo. Chi resta senza margine smette di provare al simulatore, salta le
giornate di test e non apre cantieri.

Il risultato e' un bilancio che si legge: McLaren chiude a +68 con quasi 400 M$ di sponsor,
la meta' della griglia sta fra -10 e +20, e i due costruttori nuovi - Audi e Cadillac -
perdono 20-30 M$ costruendosi il reparto motori, che e' esattamente quello che sembra un
ingresso in Formula 1.

### Il proprietario, e i soldi che fanno crescere una squadra

Il montepremi e gli sponsor **pagano la stagione**: le trasferte, gli stipendi, la fabbrica
che gira. Non la fanno crescere. A far diventare piu' forte una squadra sono i soldi che ci
mette chi ce l'ha, e quel passaggio prima non esisteva: i soldi venivano solo dai risultati,
quindi chi vinceva incassava di piu', investiva di piu' e vinceva ancora. Misurato su
ventiquattro stagioni: **la McLaren ne vinceva venti**, e cinque squadre su undici
cominciavano ogni anno senza un dollaro da investire — non compravano un ingegnere, non
rifacevano una struttura, non aprivano un pacchetto.

Adesso ogni squadra ha il suo proprietario, con **quattro numeri da 1 a 10** che si leggono
nella pagina delle finanze:

| | cosa vuol dire | cosa fa |
|---|---|---|
| **Ricchezza** | quanto ha | il tetto di quello che puo' mettere in una stagione, da 10 a 300 M$ — non lineare: fra il nono e il decimo c'e' piu' differenza che fra il primo e il quinto |
| **Ambizione** | quanto vuole vincere | quanta parte di quel tetto tira fuori davvero. Un ambizioso paga anche quando le cose vanno bene; uno tranquillo aspetta di essere in difficolta' |
| **Pazienza** | quanto regge le stagioni storte | quanto stringe la cinghia dopo un anno in perdita, e per quanto |
| **Visione** | dove guarda | se i soldi vanno sul pacchetto della prossima gara o sulla fabbrica dei prossimi cinque anni |

Il **tipo di proprieta'** non sparisce: decide da che intervalli si pescano quei numeri. Una
casa costruttrice e' ricca e paziente ma non e' li' per vincere a ogni costo; un fondo ha i
soldi e nessuna pazienza; un padrone ha le tasche che ha ma non deve rendere conto a
nessuno. E la reputazione della squadra sposta la ricchezza, che non e' un caso: dietro a un
nome grosso c'e' quasi sempre qualcuno che i soldi ce li ha davvero, ed e' il motivo per cui
quel nome e' diventato grosso.

Quanto mette lo decidono ambizione **e dove sta la squadra**: chi si ritrova ultimo o paga o
vende, ed e' esattamente il momento in cui nella realta' arrivano i soldi veri. Con il tetto
di spesa in mezzo questo non ribalta la griglia — la mette in condizione di competere, e la
differenza torna a farla **come** si spendono quei soldi: strutture, uomini, pacchetti,
scelte. Che e' il gioco.

**E perche' l'utile resta dentro.** A fine stagione chi ha chiuso in
perdita se la fa coprire dalla proprieta', ma non gratis: l'anno dopo il budget e' stretto,
e sviluppo, costruzioni e giornate di test scendono in proporzione. La stretta si allenta
da sola quando i conti tornano, e **non puo' comunque scendere sotto il sessanta per cento
del ritmo normale**: prima non aveva un tetto, e una squadra di coda coperta due anni di
fila finiva a spendere il quaranta per cento: siccome spendere meno vuol dire arrivare piu'
indietro, e arrivare indietro vuol dire perdere ancora, non ne usciva piu'. Adesso fatica ma
non muore, che e' quello che succede davvero in fondo alla griglia. Quanto stringe non e'
piu' un numero per tipo di proprieta': lo dice la **pazienza** di quel proprietario li'.

L'utile invece **non viene prelevato**: resta in cassa. Il proprietario di una scuderia non
e' un azionista che stacca il dividendo, e soprattutto quei soldi servono, perche' non
tutto passa dal tetto di spesa. Basta guardare quanto incassa ogni squadra e quanto
potrebbe spendere al massimo - il tetto di spesa piu' gli ingaggi dei piloti, la power
unit e la quota annua per le costruzioni:

| | Entrate | Spesa massima | Saldo |
|---|---|---|---|
| McLaren | 405 | 291 | **+114** |
| Mercedes | 348 | 294 | +54 |
| Red Bull | 322 | 331 | -9 |
| Ferrari | 335 | 365 | -30 |
| Williams | 220 | 277 | -57 |
| Aston Martin | 199 | 271 | -72 |
| Haas | 147 | 264 | -117 |
| Alpine | 139 | 269 | -130 |
| Cadillac | 119 | 278 | **-159** |

Nove squadre su undici non arrivano nemmeno a riempire il budget che il regolamento gli
concederebbe: per loro il vincolo non e' il tetto di spesa, e' la liquidita'. Togliergli
l'utile a dicembre significherebbe togliergli l'unico modo di uscire da li'. Solo le prime
due generano piu' di quanto possano spendere, e quel margine si vede in cassa invece di
sparire.

**E i soldi si spendono.** Perche' la liquidita' conti davvero, chi ha capitale oltre la
riserva di lavoro (75 M$) spinge su tutto quello che il denaro puo' comprare: mette sul
tavolo fino al 95% di quello che avanza invece del 55%, apre pacchetti piu' grossi, usa
tutta la quota per le costruzioni ogni anno invece di alternarla, e paga fino al 40% sopra
il valore di mercato per prendersi il pilota che vuole.

Ed e' arrivato anche il mercato degli uomini per le scuderie del computer, che prima non
esisteva: il loro organigramma restava quello del primo giorno per sempre. Adesso chi ha
capitale interviene sul ruolo messo peggio - direttore tecnico, responsabile aerodinamica,
capo progettista, powertrain, strategia - e se lo compra dal mercato dei liberi. E' la leva
piu' diretta che ha una squadra per andare piu' forte, e adesso ce l'hanno tutti.

**L'organico dei reparti.** Un capo aerodinamico da solo non disegna una macchina.
Dietro ogni nome dell'organigramma ci sono decine di persone, e quante sono conta quanto
sono bravi quelli che le dirigono. Cinque reparti, ognuno con una dimensione di
riferimento - quella di una squadra di vertice in salute:

| Reparto | Riferimento | Costo a persona | Cosa muove |
|---|---|---|---|
| Aerodinamica | 90 | 0,094 M$ | carico e efficienza |
| Progettazione | 70 | 0,102 M$ | telaio, sospensioni, trasmissione |
| Powertrain | 50 | 0,107 M$ | la power unit, per chi se la costruisce |
| Simulazione e dati | 45 | 0,098 M$ | quanto si azzecca l'assetto |
| Qualita' e affidabilita' | 35 | 0,086 M$ | le rotture che non capitano |

L'organico moltiplica i responsabili da **x0,62** (reparto vuoto) a **x1,2** (molto sopra
il riferimento), con rendimenti decrescenti: oltre un certo punto le persone si
intralciano invece di aiutarsi. Chi compra il motore tiene solo il gruppo che lo integra,
un terzo del riferimento, e il metro torna quello di tutti dal giorno in cui fonda il
reparto motori.

Gli stipendi stanno **dentro il tetto di spesa**: ogni persona in piu' e' un pezzo di
aggiornamento in meno, ed e' letteralmente la scelta che il cost cap ha imposto a mezza
griglia. Assumere costa una ricerca una tantum e non e' istantaneo - non si cresce di piu'
del 28% del riferimento in una stagione - e mandare a casa costa una buonuscita fuori dal
cap. Le scuderie del computer fanno lo stesso conto: chi incassa assume, chi non ce la fa
taglia fino al 40% del riferimento e poi si ferma, perche' sotto quella soglia un reparto
non esiste piu'.

Il monte stipendi dei responsabili e' stato dimezzato: quello che si legge adesso e'
l'ingaggio di una persona sola, mentre il costo del reparto lo paga l'organico. I conti
totali restano dove erano - Ferrari 67 M$ di personale, Cadillac 20 - solo che adesso si
vede da cosa sono fatti.

**Un mercato vero.** Prima c'erano 12 piloti svincolati e una manciata di ingegneri
liberi. Adesso sono **42 piloti** - da Ricciardo e Magnussen senza sedile fino ai ragazzi
delle formule minori, Slater a 18 anni con 89 di potenziale - e **56 ingegneri** al via,
almeno due per ogni ruolo, con qualche pezzo pregiato da 78-88 in mezzo a tanta gente
onesta. Ogni inverno ne arrivano altri quattordici e cinque-nove giovani salgono dalle
minori; il mercato tiene i migliori centocinquanta e lascia andare la coda.

**E qualcuno smette.** Prima no: chi perdeva il volante restava svincolato per sempre,
invecchiando sul mercato. Dopo sei stagioni fra i liberi c'era gente di quaranta,
quarantacinque e cinquant'anni, e l'elenco cresceva di una quindicina di nomi l'anno senza
che ne uscisse mai uno: 154 svincolati alla decima stagione, con i quarantenni ancora li'
ad aspettare una chiamata. Adesso si appende il casco al chiodo. **Da 34 anni in su** la
probabilita' cresce ogni stagione ed e' certa a 42, ma chi e' ancora forte tira avanti piu'
a lungo - i campioni smettono quando lo decidono loro. E **chi non trova un volante per tre
stagioni** cambia mestiere: a ventisette anni piu' facilmente, a ventiquattro un po' meno,
perche' di ragazzi dalle minori ne salgono una decina l'anno e i volanti sono venti. La
scheda non si butta - i risultati vecchi cercano ancora quel nome, e un campione che ha
smesso deve restare nell'albo d'oro - esce dal mercato e basta, e non fa piu' media quando
si guarda dove sta il livello della griglia.

Misurato su otto stagioni: gli svincolati si assestano fra i **30 e i 68** invece di
crescere all'infinito, l'eta' massima resta sotto i 35, e a fine corsa quarantacinque
piloti hanno smesso.

**Il terzo pilota.** Ogni contratto ha un posto: titolare o riserva. Una riserva costa il
30% di un titolare, ma chi un volante ce l'ha non firma per stare fermo, e piu' uno vale
piu' vuole essere pagato per aspettare. Serve davvero: quando un titolare sconta una
squalifica prende il suo posto invece di far correre una macchina sola, e nei test privati
e' lui che sale in macchina.

I posti si cambiano dalla scheda del pilota, in **Piloti e mercato**: un titolare si manda
in panchina, da solo o scambiandolo con uno dei terzi piloti, e una riserva si promuove al
posto di uno dei titolari. Chi scende tiene contratto e stipendio, ma perde morale, tanto
piu' quanto piu' e' forte. Chi sale ne guadagna, e se era stato firmato da riserva chiede
lo stipendio da titolare. Un titolare messo in panchina, invece, torna su con il suo
contratto. A weekend iniziato i posti non si toccano piu': si cambiano a weekend finito.

**Il vivaio.** Otto squadre su undici ne hanno uno, con i ragazzi che ci stanno davvero -
Camara, Taponen e Wharton in Ferrari, Ugochukwu e Dunne in McLaren, Goethe e Tramnitz in
Red Bull, Browning e Voisin in Williams. Racing Bulls, Haas e Cadillac no.

Aprirlo costa **15 M$** una volta sola e poi **4-6 M$ l'anno** di gestione, fuori dal tetto
di spesa: e' un programma della casa, non un costo della monoposto. Ed e' li' il punto -
non e' una spesa che si fa e finisce, e' un conto che torna solo se lo si regge per anni,
perche' un ragazzo entra a sedici anni e ne servono tre prima che valga qualcosa. Chi non
ha margine nel bilancio non lo apre: Cadillac, con quello che le avanza, non lo tiene
aperto un anno.

Che gente arriva dipende da osservatori, struttura e nome della squadra: un top team pesca
ragazzi da 72-75 con 85-92 di potenziale, una squadra di meta' gruppo da 58-62. Crescono
ogni stagione, e le giornate di test private li fanno crescere il doppio. A 24 anni il
percorso finisce: o salgono in prima squadra o lasciano il programma. E chi il vivaio non
ce l'ha compra i ragazzi degli altri, pagandoli.

**Invecchiamento.** A fine stagione vettura e strutture perdono terreno: non si consumano,
e' il resto del mondo che va avanti. Una monoposto lasciata ferma arretra di circa mezzo
punto l'anno, una struttura di poco piu' di uno, e in cima si perde di piu' che a meta'
gruppo. Per stare fermi bisogna investire, per migliorare bisogna investire parecchio: con
il tetto di spesa nessuno riesce a tenere al passo tutte le strutture, quindi
bisogna scegliere quali. Anche le scuderie del computer reinvestono, e siccome le grandi
sono gia' contro il tetto mentre le piccole hanno margine, il gruppo tende a stringersi.

**Delegare, e a chi.** Il reparto puo' lavorare da solo: si accende **"fanno da soli gli
aggiornamenti"** nella pagina Ingegneri - la loro - e da li' in poi ripartizione, pacchetti
e taglie li sceglie lui. E li sceglie **dove ha appena detto di volerli fare**: se in
riunione dicono "gestione gomme ci costa quattordici punti, lavorerei su sospensioni e
telaio", il pacchetto lo aprono li'. In cima alla riunione si legge su cosa stanno
lavorando, e su una stagione intera escono otto pacchetti sui componenti che avevano
indicato. Non
e' gratis ne' uguale per tutti - quanto viene bene lo dice la **lucidita'**, che nasce dal
direttore tecnico e dal team principal. Un reparto lucido apre il pacchetto giusto sulla
parte giusta; uno meno lucido ogni tanto insegue quella sbagliata e sceglie la taglia
sbagliata. Su dodici gare simulate, delegando a un reparto forte la macchina cresce di
+0,27 contro +0,06 lasciando fare al minimo sindacale, spendendo pure un po' meno.

Lo stesso vale per l'assetto: **"se ne occupano gli ingegneri di pista"** e' acceso per
difetto. Il reparto prepara il riferimento al simulatore da solo prima di ogni weekend, e
chi ha buoni ingegneri ne fa due sessioni invece di una. Dimenticarsene porta il
riferimento da +/-6 punti a +/-19, che e' la differenza fra arrivare in pista sapendo dove
si va e arrivarci a tentoni.

**La vettura dell'anno prossimo.** Una monoposto non nasce a gennaio: nasce durante la
stagione precedente, mentre si corre con quella di adesso. Nella pagina Ingegneri si decide
**quanta parte del lavoro va sull'anno prossimo** invece che su questo - una quota ci va
sempre, e cresce da sola man mano che la stagione finisce e migliorare la macchina di adesso
ha sempre meno senso.

E li' si da' la **linea**. Non si disegna la macchina: si dice cosa si vuole, con cinque
direzioni - piu' carico, piu' efficienza sui rettilinei, piu' trazione, piu' gentile con le
gomme, piu' affidabilita' - e si guarda cosa arriva.

Fra quello che si chiede e quello che arriva ci sono due persone. Il **team principal**, che
deve far remare tutti nella stessa direzione, e il **direttore tecnico**, che deve tradurre
una frase in un progetto. Da loro esce la *fedelta' alla linea*: al 97% il reparto fa quello
che si e' chiesto, sotto il 55% fa quello che gli riesce e il lavoro finisce sparso dove
capita - che e' esattamente come nasce una macchina che non e' quella che ci si era
immaginati.

A dicembre il progetto diventa la vettura con cui si corre. Una stagione al 40% con la linea
su carico e gomme porta **+1,9 di media**, e si vede dove: carico +9,7 e gestione gomme
+13,9, mentre le aree lasciate a mezzo punto si muovono appena. Le squadre del computer
fanno lo stesso conto e chiedono quello che gli manca, che e' il motivo per cui una squadra
che soffre in trazione l'anno dopo arriva con un'altra sospensione.

**Il direttore finanziario.** Una figura nuova nell'organigramma, e serve a una cosa sola:
sapere in anticipo dove si andra' a finire col tetto di spesa. Somma quello che e' gia'
uscito, quello a cui ci si e' impegnati con i pacchetti aperti e quello che le gare che
restano si porteranno via comunque, e ne esce una previsione con una forbice.

La forbice la decide lui: da **+/-18 M$** con un direttore scarso a **+/-2,5 M$** con uno
bravo. Non fa risparmiare un milione - fa sapere quanto si puo' impegnare senza rischiare,
che nel tetto di spesa e' la stessa cosa. Nella pagina Finanze c'e' il conto intero con la
barra di quanto e' gia' impegnato e dove cade la stima; e prima di aprire un pacchetto e'
lui a dire se ci sta: *"siamo al limite, il margine e' 4 M$ con un'incertezza di 6. Non ci
metterei altro."*

**Il verdetto arriva dalla pista.** Quando un pacchetto e' pronto va in macchina, ma quanto
ha portato non lo dice la galleria: lo dicono i cronometri dopo un weekend. Alla gara dopo
arriva il verdetto - *"porta +2.9 sulla vecchia, meno dei +5.4 promessi"* - e con lui
**cosa ne pensano i due piloti**, che non e' la stessa cosa.

**Il rilievo della macchina, e i pezzi da montare.** La vettura non e' piu' una lista di
righe: e' disegnata dall'alto, e ogni componente si clicca. Il colore dice quanto vale
rispetto al riferimento del ciclo, un pallino segnala il pezzo nuovo appena montato o
quello che sta per finire, e a lato si apre la scheda con prestazione, stato e cosa c'e'
in fabbrica.

**Quanti esemplari escono lo dice la fabbrica.** Una squadra grande non ha mai fatto
distinzioni fra i due box: il pezzo nuovo arriva doppio e le macchine restano uguali.
Una squadra piccola, su un pacchetto importante, ne porta uno solo - e li' comincia una
scelta. La soglia la decidono il capannone e la gente che ci lavora dentro:

| Fabbrica | pacchetto piccolo | medio | grande |
|---|---|---|---|
| Ferrari, Mercedes, Red Bull, McLaren, Aston | 2 subito | 2 subito | 2 subito |
| Williams, Audi, Alpine, Racing Bulls | 2 subito | 2 subito | 1, il secondo fra 3 gare |
| Haas, Cadillac | 2 subito | 1, il secondo fra 2 gare | 1, il secondo fra 3-4 gare |

Finche' c'e' un esemplare solo, montarlo su un pilota vuol dire non montarlo sull'altro -
e l'altro lo sa. Da quel momento le due monoposto sono diverse davvero, in tutto:
simulatore, prove, qualifica, gara. Quando il secondo arriva e va in macchina, la
specifica nuova diventa quella di squadra e le vetture tornano uguali. Le scuderie del
computer non tirano a sorte: il pezzo lo mettono a chi sta piu' avanti in classifica.

**E poi c'e' il muro.** Per una squadra grande e' l'unico modo in cui le due macchine
finiscono diverse. Nelle libere si va a sbattere - piu' spesso chi guida sul filo, chi
sbaglia di piu' e quando piove - e ogni tanto quello che si porta via e' il pezzo nuovo.
Succede anche in gara, dopo una botta vera. Se il ricambio non c'e', quella monoposto
rimonta la specifica precedente e ci corre finche' la fabbrica non ne rifa' un altro:
sulla pagina della vettura il componente diventa **"pezzo distrutto, in ricostruzione"**,
e non c'e' niente da decidere se non aspettare. Su una stagione intera capita a mezza
squadra: raro abbastanza da essere una notizia, frequente abbastanza da farsi sentire.

Ogni pacchetto ha un suo carattere: rifare l'ala anteriore fa girare la macchina, lavorare
dietro la pianta. Chi stacca tardi e vuole l'anteriore che morde si trova subito con una
specifica nervosa; chi ha bisogno di sentirla piantata dice che gli scappa via. Lo stesso
pacchetto, due giudizi opposti - e il carattere sposta anche la finestra d'assetto, quindi
dopo un aggiornamento i riferimenti vanno ritrovati davvero.

Se ha portato qualcosa il reparto passa ad altro e il banco torna libero. Se non ha
portato niente resta in verifica, e li' si decide: rimontare la specifica vecchia, o
tenerla e metterci il reparto sopra.

**Power unit.** Le power unit sono omologate: non migliorano gara per gara, si cambia
specifica. Quello che si fa al banco si accumula, e quando la si porta in pista arriva
tutta insieme - o non arriva. Il regolamento concede due omologazioni a stagione
(`sporting.pu_specs_per_season`), piu' quella invernale, che e' gratis e trasforma il
lavoro rimasto in cantina nella power unit dell'anno nuovo.

Anche qui l'esito non e' scontato: la fiducia del banco dipende dal responsabile
powertrain (46%), dalla fabbrica (26%) e da quanto a lungo la specifica e' stata validata
(28%). Una specifica sbagliata non toglie potenza - si torna a girare con la mappatura
vecchia - ma brucia il gettone e peggiora l'affidabilita', che e' esattamente come va
nella realta'.

Il tetto raggiungibile lo decidono chi dirige il reparto e quanto vale la fabbrica:
assumere un buon responsabile powertrain lo alza. Chi compra il motore da altri puo'
fondare un reparto proprio, investirci per almeno
due stagioni e poi decidere quando portarlo in pista: si parte dietro all'ultimo dei
motoristi, e quanto si recupera dipende dai soldi messi e dagli ingegneri ingaggiati.

Avere il motore in casa costa: il reparto va tenuto in piedi tutto l'anno anche senza
svilupparlo, e chi non ha clienti a cui venderlo se lo paga da solo. In cambio si sviluppa
quello che si vuole e si integra la power unit nella vettura invece di riceverla come una
scatola con le sue quote: fra cliente e costruttore pieno ballano circa due decimi al giro.
Lo sviluppo motori sta fuori dal tetto di spesa della squadra.

**Cambi di regolamento.** Non tutti i reset premiano le stesse cose, e i dati lo dicono ciclo
per ciclo in `data/regulations.json`. Nel 2014 contava la power unit e Mercedes, partita col
progetto anni prima, ne visse di rendita fino al 2021. Nel 2022 i motori erano congelati e
l'unica leva era l'aerodinamica. Il 2026 e' di nuovo un reset motoristico.

Da qui il dilemma vero: nella pagina Sviluppo decidi che quota del budget dirottare sul
regolamento che verra'. Ogni milione speso li' e' un milione che non finisce sulla macchina
con cui corri adesso. La Brawn 2009 nacque da una stagione buttata via; la McLaren 2013 dal
non averlo fatto. Al reset conta quanto hai preparato rispetto agli altri e se i tuoi
reparti sono forti proprio nell'area che il nuovo regolamento premia.

Le squadre gestite dal computer fanno lo stesso calcolo: a un anno dal cambio chi non ha
piu' niente da giocarsi dirotta fino all'85%, chi si gioca il titolo si ferma al 33%.

**Regolamento: due discussioni diverse.** Una volta per stagione si riunisce la
Commissione, **in primavera**: piu' avanti non ci sarebbe piu' il tempo di progettarci
sopra. Quattro proposte sul tavolo, una riunione sola, e chi c'era c'era. Li' si trattano
i **ritocchi** al regolamento
in vigore - la FIA porta al tavolo alcune proposte dal catalogo di `data/regulations.json` e
le squadre votano. Non e' un sorteggio cieco - se una scuderia sta scappando si discute di
riequilibrio, se i conti sono tesi si parla di costi - e ogni squadra vota secondo il
proprio interesse sportivo ed economico, con FIA e FOM che guardano a costi e spettacolo.

**Da quando vale quello che passa.** Non da subito. Una norma approvata a maggio entra in
vigore **dalla stagione successiva**, e nella pagina Regolamento si legge dall'anno prima
sotto "gia' approvate, in vigore piu' avanti": e' con quella che si progetta la macchina.
A campionato in corso non si cambiano le carte, perche' una squadra la monoposto la
disegna d'inverno e spostare i paletti a meta' anno manderebbe all'aria dodici mesi di
lavoro.

Le eccezioni sono due, e sono quelle vere:

- **La sicurezza non aspetta il primo gennaio.** Raffreddamento obbligatorio del pilota
  oltre i 31 gradi, strutture anti-intrusione rinforzate, limite in corsia box a 60 km/h,
  metrica contro il saltellamento: se passano, valgono dal gran premio dopo.
- **La direttiva tecnica dopo una violazione accertata.** Non sta nemmeno sul tavolo
  finche' nessuno ha sforato: compare fra le proposte solo dopo che una squadra e' stata
  sanzionata, e allora si stringono i test - per esempio quelli di flessibilita' delle ali
  - con effetto immediato.

Nella pagina si riconoscono dalla targhetta: SICUREZZA in arancione, DIRETTIVA in rosso,
tutte e due con scritto "in vigore da subito".

Il **cambiamento profondo** non passa di li'. Ogni quattro o cinque anni la FIA apre un
**tavolo tecnico**, e quello ha bisogno di quattro o cinque riunioni prima di arrivare a un
accordo - cinque se le posizioni sono lontane fra loro. Al tavolo non si vota: si tratta.
Ogni squadra chiede quello che le conviene (si spinge su cio' in cui si e' forti, ed e'
sempre andata cosi'), e chi sta andando male chiede una rivoluzione mentre chi vince chiede
continuita'. La FIA vuole cambiamenti contenuti, la FOM vuole che la griglia si rimescoli, e
una squadra storica ha piu' voce di una piccola.

Il compromesso che ne esce non e' la media aritmetica delle richieste - un regolamento non
e' mai un terzo per uno: vince la coalizione piu' larga e agli altri si concede qualcosa.
Tu porti la tua linea a ogni riunione, scegliendo su cosa spingere e quanto vuoi che cambi,
e sposta il risultato di otto-dieci punti: abbastanza per contare, non abbastanza per
dettare il regolamento da soli.

Firmato l'accordo servono ancora **due stagioni** prima che le macchine nuove scendano in
pista, ed e' in quelle due stagioni che si decide tutto: la pagina Sviluppo mostra su cosa
punteranno le nuove norme e quanto bene la squadra converte, e il cursore "Risorse sul
regolamento nuovo" dirotta budget dalla macchina di adesso a quella di domani. Finche' il
tavolo e' aperto la direzione puo' ancora cambiare, quindi prepararsi troppo presto e' una
scommessa.

Un esempio reale di come si svolge: tavolo aperto nel 2028, tre riunioni quell'anno (gare 3,
5 e 8), le ultime due nel 2029, accordo alla quinta - power unit al 50% - e regolamento
nuovo nel 2031.

Il catalogo copre gli aspetti realmente discussi nella storia della categoria: fondo piatto,
sospensioni attive, controllo di trazione, gomme scanalate, guerra fra fornitori,
rifornimento, ali mobili, ritorno ai V10, quota elettrica, termocoperte, griglia invertita,
vetture cliente, tetto di spesa.

**I cicli tecnici non sono un calendario.** Ogni norma tecnica approvata porta con se' un
peso e un'area (power unit, aerodinamica, telaio). Quando la somma dei pesi supera la
soglia, i cambiamenti sono cosi' tanti da fare un'era nuova: viene fissata due stagioni piu'
avanti, e la sua natura e' la somma delle aree toccate. Se sono passate soprattutto norme
sul telaio, sara' il telaio a decidere; se e' passato il ritorno ai V10, sara' il motore.
Nessuno sa in anticipo che forma avra' il prossimo regolamento: dipende da come si e'
votato.

### I circuiti inventati, disegnati per passare

I circuiti che non esistono - le quattro cittadine di Formula E che debuttano dal 2028, la
pista privata, e Buenos Aires, che una traccia GPS non ce l'ha - li disegna
`game/model/disegno.py` con le regole con cui si disegnano le piste vere:

- un sorpasso si fa **in staccata**: un dritto lungo abbastanza da prendere la scia e in
  fondo una curva lenta, un tornante o un angolo retto;
- la curva **prima** di quel dritto è lenta anche lei, perché da una curva lenta si esce
  attaccati e da un curvone si esce staccati;
- le staccate buone sono **almeno due, e non in fila**: chi ha chiuso la porta nella prima
  si deve difendere di nuovo nella seconda;
- il rettilineo del traguardo finisce in una staccata, e nel misto non ci sono curvoni
  veloci subito prima di una staccata.

Il tracciato si compone a blocchi; se ne provano più di mille, si scartano quelli che
si incrociano, si toccano o vengono lunghi e stretti, e fra i migliori si tiene quello in
cui il modello di giro trova i posti migliori per passare. Da lì esce anche il carattere
"sorpasso" del circuito, sulla stessa scala delle piste vere.

```bash
python tools/disegna_piste.py                 # mostra e basta
python tools/disegna_piste.py --scrivi        # e scrive in data/tracks.json
python tools/disegna_piste.py --only genova   # uno solo
```

Con i tracciati nuovi, a parità di tutto il resto, un E-Prix a Genova passa da 65 a 137
sorpassi, a Reforma da 107 a 138, a Kalasatama da 103 a 294; Osaka, che due rettilinei
lunghi li aveva già, resta dov'era.

## Dati modificabili

Tutto il contenuto sta in `data/` ed è JSON leggibile:

- `tracks.json` — 24 circuiti: lunghezza, giri, curve, caratteristiche, layout, tempo di riferimento
- `teams.json` — 11 scuderie, motoristi, strutture, componenti di partenza e posizione nel costruttori 2025 (da cui escono ore di galleria, premi e valore per gli sponsor)
- `drivers.json` — 22 titolari + svincolati, con attributi e contratti
- `staff.json` — figure chiave nominate, staff libero, template dei ruoli
- `sponsors.json` — 419 marchi veri: i 55 che corrono con una squadra a inizio 2026 (HP e
  Shell sulla Ferrari, Oracle e Bybit sulla Red Bull, Mastercard sulla McLaren...) con il
  valore stimato dell'accordo e gli anni che restano, e quelli liberi sul mercato, dai title
  sponsor da decine di milioni ai piccoli fornitori che trattano anche con una squadra appena
  fondata. Ognuno ha la sua **fascia di budget** (top, alta, media, base), la reputazione
  sotto cui non tratta, la posizione che si aspetta e la **prospettiva**: quanto conta per
  lui il futuro della squadra - un costruttore alle spalle, risultati in salita, la fabbrica,
  i giovani forti - rispetto a quello che fa oggi. Revolut con l'Audi e Aramco con l'Aston
  Martin comprano un progetto; Rolex e Oracle vogliono il vertice. Chi veste la squadra e'
  esclusivo, i fornitori tecnici no. Ci sono anche i colori e la scritta di ogni marchio,
  per le livree. Le cifre sono stime della stampa di settore
- `regulations.json` — regolamento 2026 con i numeri ufficiali, cicli storici, catalogo delle proposte votabili

### Il regolamento 2026, e cosa ne fa il gioco

`regulations.json` non è un elenco di etichette: dentro `current` ci sono i numeri del
regolamento tecnico, sportivo e finanziario FIA 2026, con la nota che dice da dove vengono.
I principali:

| | |
|---|---|
| Vettura | 768 kg minimo (pilota 82), passo 3400 mm, larghezza 1900, fondo −150 mm, 8 marce |
| Aero | carico −30% e resistenza −55% rispetto al 2022, ala anteriore a 2 elementi, posteriore a 3, niente beam wing |
| Straight mode | zone segnate, ognuna di almeno **3 secondi**, aperte a tutti; niente DRS |
| Overtake mode | entro **1 s** al punto di rilevamento: 350 kW fino a 337 km/h, 0,5 MJ a botta |
| Termico | 1600 cc V6 turbo, 15.000 giri, 400 kW, energia del carburante ≤ **3000 MJ/h** (sotto i 10.500 giri: 0,27·N + 165), ~70 kg di benzina a gara |
| Elettrico | 350 kW, recupero ≤ **8,5 MJ** al giro (il tetto scritto è 9), batteria **4 MJ** utili, niente MGU-H |
| Superclipping | ricarica a gas spalancato, tappata a **250 kW** |
| Componenti | 4 termici, 4 turbo, 3 MGU-K, 3 batterie, 3 centraline, 4 scarichi: poi 10 posizioni, poi 5 |
| Gomme | Pirelli C1-C5, 25 mm più strette davanti e 30 dietro, 13 set (12 nei weekend sprint) |
| Soldi | cost cap 215 M$ fino a 24 gare (+1,8 per gara in più), tetto motoristi 190 M$ |
| Galleria | scala dal 70% del primo al 115% del decimo, riferimento 320 run e 2000 CFD ogni due mesi |

Dove il modello si discosta dal regolamento c'è scritto perché. Il caso principale è la
discesa della spinta elettrica: il regolamento la fa calare fra 290 e 355 km/h, il modello
di giro fra 320 e 380, perché lì la batteria non esiste e quei numeri rappresentano
l'erogazione media di un giro. Quei valori stanno in `power_unit.modello` e sono gli stessi
che una modifica votata in Commissione va a spostare.

### Il motore del ciclo che verrà, e come arrivarci pronti

Un ciclo tecnico non è una percentuale: è una decisione su **come sarà fatto il motore**.
`data/regulations.json` porta un catalogo di sette architetture con i numeri veri (o
plausibili, dove il regolamento non esiste ancora), e quando il tavolo tecnico si apre la
bozza dice a ogni riunione quale sta vincendo.

| architettura | cosa è | giro | punta | peso | benzina | energia |
|---|---|---|---|---|---|---|
| V6 turbo 1.6 ibrido | il regolamento 2026: 15.000 giri, 400 kW + 350 elettrici | — | — | 768 kg | 70 kg | 5,7 MJ |
| V8 turbo 2.4, ibrido minimo | la strada che la FIA guarda per il 2031 | +0,99 s | −17 km/h | 733 kg | 90 kg | 1,6 MJ |
| V6 turbo a ibrido spinto | l'altra direzione: 300 kW termici e 450 elettrici | +0,51 s | +2 km/h | 783 kg | 55 kg | **7,0 MJ** |
| 4 cilindri turbo 1.5 | il motore che somiglia a quello delle auto di serie | +0,66 s | −8 km/h | 748 kg | 60 kg | 5,4 MJ |
| V10 aspirato 3.0 | quello di cui si è parlato nel 2025: 19.000 giri, niente ibrido | −1,03 s | −7 km/h | 678 kg | 110 kg | 0 |
| V8 aspirato 2.4 + KERS | quello che ha corso dal 2009 al 2013 | +0,81 s | −22 km/h | 678 kg | 100 kg | 0,4 MJ |
| V12 aspirato 3.0 | quello che nessuno propone e tutti vorrebbero sentire | **−1,34 s** | −3 km/h | 688 kg | 115 kg | 0 |

I secondi sono misurati con `tools/sensibilita.py` sul calendario vero. E non cambia solo il
cronometro: con un V10 l'energia recuperata a giro è **zero**, quindi batteria, clipping,
override e superclipping spariscono; con un ibrido spinto la gara diventa quasi solo
gestione dell'energia. Le soglie del gioco dell'energia si scalano da sole sulla
batteria e su quanta energia gira in un giro, così un modo che oggi vale mezzo secondo lo
vale anche in un regolamento con una cassa da trenta megajoule.

**Dove ha la testa la federazione.** Ogni ciclo firmato sposta di un po' la direzione
(`trend_elettrico`), e il tavolo si sposta con lei verso le architetture in cui l'elettrico
conta di più: a zero cicli un ibrido spinto non prende voti, dopo tre o quattro diventa la
strada che tutti chiedono.

**La scommessa.** Dalla pagina Power unit si apre un *programma sull'architettura che verrà*
— quella che si pensa arriverà, anche prima che il tavolo decida, anche una che nella bozza
sta ultima. Costa un budget annuale dentro il cost cap, cioè soldi tolti alla macchina di
adesso. Quando il ciclo entra in vigore:

- se l'architettura è quella su cui si è lavorato, il programma diventa vantaggio, e vale di
  più quanto prima si è cominciato (fino a +70% partendo cinque stagioni prima);
- se il tavolo ha deciso diversamente resta il 10%: materiali, combustione, banchi.

**Ma i soldi non bastano: contano gli ingegneri e la fabbrica.** Ogni architettura chiede un
mestiere diverso — termico (reparto motori e fabbrica), elettrico (elettronica, batterie,
simulatore), integrazione (telaio) — e il programma rende in proporzione a quanto si è
attrezzati per *quel* mestiere. Il numero si legge nella pagina Power unit (`noi valiamo
x1,28`): una squadra di testa sta sopra 1,2, una di coda sotto 0,6, e chi il motore lo
compra invece di costruirlo parte con meno della metà, perché può preparare la vettura
attorno alla power unit nuova ma non la power unit. Il mestiere si accumula anche: ogni
milione speso in un programma insegna qualcosa in quella famiglia, e chi ha passato un ciclo
sull'ibrido comincia il successivo avanti sull'elettrico e indietro sul termico.

In una prova su un ciclo intero — scommessa sul V10 dal 2028, accordo nel 2033, motore nuovo
nel 2034 — chi aveva speso 60 M$ sull'architettura giusta è uscito dal reset con **+12,5** di
media sulla vettura, chi ne aveva spesi 47 sull'architettura sbagliata con +2,8, cioè meno di
chi ne aveva spesi 22 azzeccandola.

### Quanto vale cambiare una regola

```
python tools/sensibilita.py
```

Muove una leva alla volta e misura sul calendario vero cosa cambia. Serve a scrivere
proposte nuove con effetti della grandezza giusta invece di tirare a indovinare:

| leva | giro medio | punta | energia |
|---|---|---|---|
| peso −10 kg | −0,20 s | — | — |
| carico +0,05 | −0,69 s | — | — |
| elettrico +5% | +0,01 s | +1,5 km/h | +0,44 MJ, +1,6 s di valore |
| effetto suolo abolito | +1,79 s | — | — |
| gomme scanalate | +2,16 s | — | — |

Due cose che si leggono solo così. Spostare la ripartizione fra termico ed elettrico **non**
cambia il tempo sul giro (la potenza totale resta quella): cambia la punta e cambia tutto il
gioco dell'energia, e va votata sapendolo. E il tetto al recupero di 8,5 MJ oggi non morde
mai: il circuito più generoso del calendario ne rimette dentro 8,2, quindi abbassarlo si
sente e alzarlo no.

Lo stesso strumento stampa anche le voci che una proposta può cambiare e che non legge
nessuno. Oggi non ce n'è nessuna: ogni voce di `rules.DESTINAZIONE` dice chi la legge, e
una modifica votata in Commissione arriva sempre da qualche parte.

### Cosa fa ognuna delle norme votabili

Le dodici che fino a poco fa erano solo etichette:

| norma | cosa succede davvero |
|---|---|
| Rifornimento in gara | si parte con la benzina di un solo stint - a Sakhir 20 kg invece di 70 - e alla sosta se ne rimette dentro dell'altra, 0,12 s al chilo. Macchine più leggere, soste più lunghe |
| Terza vettura | le prime tre del costruttori schierano una macchina in più con un giovane di riserva o del vivaio: 25 al via, e la terza non prende punti né li toglie a chi la segue |
| Vetture cliente | le ultime quattro che non costruiscono la power unit prendono il telaio dal proprio motorista al 94%: Cadillac guadagna 7 punti di media sulla vettura, Haas 3,4 |
| Componenti standard | freni, sospensioni e trasmissione diventano uguali per tutti il giorno stesso, e non si possono più sviluppare - né dal giocatore né dalle IA |
| Ibrido standard | l'ERS di tutti i motoristi va sulla media e esce dallo sviluppo: al banco restano termico e affidabilità |
| Ore di banco contate | lo sviluppo della power unit rallenta come la galleria del vento, e toglie di più a chi sta davanti: il primo lavora al 60%, l'ultimo all'82% |
| Obbligo di fornitura | un motorista regge al massimo tre clienti; con l'obbligo chi cerca un motore lo trova sempre e il prezzo è calmierato, senza paga il 25% in più (McLaren 32,5 M$ contro 26) |
| Massimale ingaggi | il monte stipendi dei titolari non può superare il tetto: chi è già sopra non può firmare nessuno finché non scadono i contratti |
| Riporto del budget | quello che non si è speso resta in cassa per l'anno dopo, fino al massimale, e alza il tetto solo di quella squadra |
| FP1 ai debuttanti | ogni squadra cede un tot di prime libere a un giovane, sfalsate fra squadre: quel venerdì si impara meno sull'assetto e il ragazzo cresce (+2,8 di overall in una stagione, +3,6 se le sessioni raddoppiano) |
| Qualifica aggregata | conta la media dei due piloti: le squadre si schierano in coppia e una seconda guida lenta ti rovina la griglia |
| Griglia invertita | nelle sprint si parte al contrario della classifica, e a inizio stagione al contrario della qualifica |

I valori di vetture e motori sono quelli dell'inizio della stagione 2026, il primo anno del
nuovo regolamento: Mercedes davanti con la macchina e con la power unit, Ferrari e McLaren a
seguire, Red Bull con il primo motore Ford un passo indietro, e in fondo Aston Martin e
Cadillac. Honda parte ultima fra i motoristi - vibrazioni, batteria, affidabilita' - ma ha il
banco che rende di piu' (il campo `sviluppo` del motorista, 1.8 contro l'1.0 degli altri) ed
e' quella che recupera piu' in fretta. I piloti partono dalla forza espressa nel 2025, con i
ritocchi di chi e' cresciuto da allora (Antonelli, Hadjar, Bortoleto, Bearman).

La taratura e' verificata simulando stagioni intere con le prove, la qualifica e la gara di
ogni weekend: su tre stagioni Mercedes e' sempre campione costruttori, con dieci-venti
vittorie, e Ferrari e McLaren se le prendono lo stesso quando la pista le aiuta. Honda sale
da 79 a 82-84 entro meta' stagione, e Aston Martin dall'ultimo posto al nono-decimo.

La forma di una squadra da un weekend all'altro balla di 7 centesimi al giro: prima erano
13, cioe' quanto il distacco vero fra le prime quattro, e le vittorie giravano fra tutte a
ogni gara senza che la macchina migliore si vedesse. Quello che cambia da una pista
all'altra lo fa l'affinita' della vettura col circuito, che non e' un caso.

Se qualcosa non ti torna, correggilo nel JSON e il gioco lo usa al riavvio. Per cambiare
molti piloti insieme c'e' uno strumento:

```bash
python tools/import_ratings.py mie_valutazioni.json --dry-run
```

Accetta due formati: le quattro categorie usate dai giochi ufficiali (pace, racecraft,
awareness, experience), tradotte con formule scritte in chiaro dentro lo strumento, oppure
gli otto attributi del gioco uno per uno. Scrive solo i piloti e i campi presenti nel file.

Le valutazioni di un gioco commerciale sono un giudizio di terzi, non un dato pubblico:
usarle come riferimento per una partita e' una cosa, ridistribuirle un'altra. Lo strumento
legge un file che tieni tu e non porta con se' nessun dato altrui.

## Struttura del codice

```
main.py              avvio
game/config.py       costanti fisiche, gomme, componenti, strutture
game/model/          track (geometria + modello di giro), car, people, team,
                     concetti (come nasce un pezzo: concetto, scelte, forme),
                     disegno (il progettista dei circuiti inventati)
game/core/           state (mondo e salvataggi), economy, development,
                     officina (tappe dei pacchetti, dati, simulatore), tecnologie
                     (gli alberi e i cantieri), settimana (l'agenda), galleria (carico pezzo per pezzo),
                     powertrain, engineering, market, rules, season,
                     serie (le categorie minori), formulae (il mondiale
                     elettrico), wec (il mondiale endurance), prototipo (la
                     forma della hypercar), titoli (i title sponsor e il nome
                     delle squadre), esperienza (le squadre dedicate e
                     quello che si passano), invenzioni (le idee al
                     limite, i divieti, i tagli di carico)
game/storage.py      salvataggi: file su desktop, localStorage nel browser
game/sim/            weekend (motore gara), session (prove, qualifica, griglia),
                     manovre (sorpassi, difese, partenza, box, safety car),
                     muretto (ordini al pilota e ordini di squadra),
                     eprix (la gara di Formula E: energia, Attack Mode, Pit Boost)
game/ui/             app, theme, widgets, trackdraw, scenes/, pages/,
                     pista3d e vista3d (il circuito in 3D), vista_viva con
                     circuito3d, piante3d, cielo3d e shader3d (la vista
                     realistica), misura3d (il test di velocita'), officina3d (la
                     macchina aperta nei suoi pezzi), flussi3d (l'aria), sede3d,
                     mappa3d (la mappa
                     3D delle scene di gara), regia (le telecamere della TV e
                     i replay), monoposto e livree (le macchine in 3D: la
                     Formula 1 2026 e la GEN4 della Formula E),
                     programmi3d (la GEN4 e la hypercar aperte, per l'officina),
                     invenzioni3d (le idee addosso alla macchina),
                     loghi (i marchi degli sponsor),
                     sintesi e audio (il suono: i motori, i fondi, la musica),
                     grafica_gara (tabellone, cronaca e pannelli in stile TV),
                     dintorni (i dintorni da OSM),
                     fx (luci, ombre, semaforo, bandiera, coriandoli, passaggi)
data/                database JSON (regulations.json, formulae.json e wec.json
                     sono i tre regolamenti: Formula 1, Formula E, endurance)
saves/               salvataggi
```

## Crediti

Le texture e i cieli fotografici della vista 3D vengono da [Poly Haven](https://polyhaven.com),
licenza CC0: l'elenco con gli autori di ognuno sta in `grafica/elenco.json`.

I rametti fotografati e la corteccia degli alberi vengono da
[ez-tree](https://github.com/dgreenheck/ez-tree) di Daniel Greenheck, licenza MIT
(`assets/natura/LICENZA-ez-tree.txt`), composti da `tools/fetch_natura.py`.

I layout scaricati con `tools/fetch_layouts.py` provengono da OpenStreetMap:
© OpenStreetMap contributors, licenza [ODbL](https://www.openstreetmap.org/copyright).

La posizione della linea del traguardo è stata trovata confrontando i tracciati con le
linee mediane del [racetrack-database](https://github.com/TUMFTM/racetrack-database) del
Politecnico di Monaco di Baviera (licenza LGPL): nel gioco non ne è finito alcun dato, solo
il risultato del confronto.

## Limiti noti

- Tre circuiti su 24 sbagliano il giro di più del 10% anche senza taratura: **Melbourne**
  (+10%), **Jeddah** (+15%) e **Madrid** (+13%). Le tracce sono giuste — quella di Melbourne
  combacia entro 4 m con una seconda fonte indipendente — quindi il problema è nel modello,
  non nel disegno.
- Il tracciato di Tsukuba, fra i candidati, non è quello vero: è un anello della lunghezza
  giusta ma quattordici chilometri a ovest del circuito. Va riscaricato
  (`tools/fetch_layouts.py --force --only tsukuba`), e finché non lo si fa non ha una linea
  del traguardo. Miami aveva lo stesso problema ed è stato rifatto.
- La corsia dei box è ricostruita, non rilevata: OpenStreetMap la strada dei box non la
  disegna quasi mai. Si sa però dove passa — parallela al rettilineo del traguardo, dalla
  parte interna, con l'ingresso prima della linea e l'uscita dopo — e la lunghezza segue il
  `pit_loss` di quel circuito. È giusta come disegno e come posizione, non come rilievo.
- Melbourne e Jeddah sbagliano il giro del 9% e del 16%: il tracciato scaricato non è quello
  di adesso (Albert Park è stato rifatto nel 2021) o è troppo approssimativo. Vanno
  riscaricati anche loro.
- Madrid non ha riferimenti con cui allineare il traguardo — è un circuito nuovo: la linea
  è messa in fondo al rettilineo più lungo, che è dove sta quasi sempre, ma è una stima.
- Le coordinate di OpenStreetMap sono rade: a Monza il tracciato ha un punto ogni
  quarantacinque metri, e le chicane più strette escono smussate. Il tempo sul giro non ne
  risente (è tarato sul reale) ma qualche curva secca il modello non la conta.
- Il traguardo dei circuiti che il confronto automatico non copre — le cittadine — è messo
  a mano: la coordinata è agganciata al tracciato, quindi cade sull'asfalto, ma può essere
  qualche decina di metri più avanti o più indietro di quella vera.
