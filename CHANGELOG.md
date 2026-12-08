# Changelog

## Unreleased

### 0.8.396 — Planner: "Export surplus smartly" instead of "Export from the battery"
- The setting is renamed and its explanation now describes the two moments: exporting before negative prices (then charging full during them), and exporting what the battery holds beyond what is needed until the sun takes over.
- The plan block reads *Export surplus*. Same in the HA options and the migration docs.

### 0.8.395 — Appliances: rename with ✎ in Settings, no pencil on Power
- Settings → Appliances shows the name with a ✎; clicking it opens the name field. A name that is still an entity id opens the field straight away.
- Power → *Consumers today* no longer has the ✎ per row; long names stay cut off with ….

### 0.8.394 — packState in rust telt niet meer als relaisschakeling
- Bij sets zonder `acStatus` (2400 AC+) telt een packState-wissel bij 0 W met dezelfde limieten niet meer als schakeling van de set. Hij staat wel apart in de tellers (`pack_state_idle`).
- De status springt in rust niet meer tussen *Leveren* en *Vol*: packState geeft alleen de richting als die richting ook gevraagd wordt.
- Diagnose: de laatste 200 packState-wissels met tijd, SOC, vermogen, AC-stand, limieten, *in rust* en *eigen opdracht vlak ervoor* (`pack_state_timeline`).

### 0.8.393 — README: ondersteunde sets bijgewerkt
- 2400 AC getest (live), 1600 AC+ in gebruik (schaduwmodus), AB3000X getest; meer sets werkt nu ook live.

### 0.8.392 — Omvormertemperatuur als sensor
- Nieuwe sensor per set: *Omvormertemperatuur* (°C), dezelfde waarde als in het paneel.
- De sensor *Temperatuur* heet nu *Hoogste accutemperatuur*: het is de warmste accu, niet de omvormer. De entity-id blijft gelijk.

### 0.8.391 — Settings: no Testing group in the panel
- The *Testing* group (live after a restart) is no longer shown in the panel. The option itself stays in the Home Assistant options of ZEPHYR.

### 0.8.390 — Appliances: rename and remove in the panel, long names cut off
- Settings → Appliances: a name field per appliance (1–40 characters, unique), a hint when the name is still an entity id, *Remove* with a confirmation, and *+ Add appliance* (opens ZEPHYR in Devices & services), with a short note on Appliances versus Large consumers.
- Power → *Consumers today*: a name that is an entity id shows as the sensor's friendly name; long names are cut off with … (full name on hover); a ✎ per row goes to Appliances or Large consumers; on a phone the name sits above the bar.

### 0.8.389 — Apparaten hernoemen en verwijderen
- De naam van een apparaat is nu te wijzigen: in het paneel (`zephyr/appliances/update` met `name`) en bij *Opnieuw configureren* in HA. Een naam is 1–40 tekens en uniek; de geleerde runs en het plan blijven bij het apparaat.
- Nieuw: `zephyr/appliances/remove` (met `appliance_id`) verwijdert een apparaat met zijn runs en geplande runs.
- Bij het toevoegen mag de naam leeg blijven: ZEPHYR neemt de naam van de stekker (apparaat of sensor), nooit de entity-id.

### 0.8.388 — Sets: a circuit per set, and why the sets together ask less
- Editing a set: **Circuit** — *By phase* (default) · A · B · C · D, with a short explanation; saved as `group` with `zephyr/sets/update`.
- *Together*: a line per circuit that limits the sets now, e.g. *Shed left + Shed right: together at most 3,680 W, 16 A circuit on L1 (default; …)*, from `now.fuse_groups`.

### 0.8.387 — Air conditioner: cooling limit and what was learned per mode
- *Outdoor temperature*: a **Cooling limit** field (°C, 18–28, default 22) below the heating limit, only for an air conditioner that can cool.
- What was learned is shown per mode: *Heating: … kWh per degree day · from 10 cold days*, *Cooling: not learned yet (2 of 10 warm days)* or *Cooling: … kWh per cooling degree day · from 14 warm days (summer 2026)*. The season shows only for an older dataset.

### 0.8.386 — Solcast: alle dagen gevonden, ook met Nederlandse entity-id's
- ZEPHYR zoekt de andere dagen van Solcast (vandaag, morgen en dag 3–7 als die aan staan) via het entity-register, niet meer via de naam. Met `…_voorspelling_morgen` of een andere taal staan nu ook de andere dagen in het plan.
- Dubbele periodes (vandaag loopt door in morgen) tellen één keer.
- Een sensor zonder register (YAML/template) blijft werken; de naamregel kent nu ook Nederlands en Duits.
- De instelwizard stelt de morgen-sensor van Solcast ook via het register voor.
- Diagnose: bij `planner.inputs` de gelezen zon-sensoren en `solar_days` (kWh per dag).
- Help-tekst: *Kies één Solcast-sensor (vandaag of morgen); ZEPHYR vindt de andere dagen zelf.*

### 0.8.385 — Plan: forecast age and alignment moved to Diagnostics
- The plan no longer shows the lines about how old the price forecast is and how much it was aligned to the last known prices.
- Diagnostics → Price forecast shows both, always, below the choice.

### 0.8.384 — ZEPHYR Control: apparaten opvragen, gekozen start en kosten, proefplan
- Nieuwe actie `zephyr.get_appliances`: de geplande apparaten met hun vaste id, soort en profiel (kWh, minuten, geleerd of standaard).
- `zephyr.plan_appliance` antwoordt nu ná het plannen met de gekozen start, het einde, de kosten, de kosten bij nu starten, de besparing en het geschatte aandeel uit eigen zon. De oude velden blijven zoals ze waren.
- Met `preview: true` rekent `plan_appliance` alleen: zelfde antwoord, maar er wordt niets gepland.
- `zephyr.get_plan` heeft een sectie `appliances` met de geplande runs; het event `zephyr_appliance_plan_changed` meldt als de start of de kosten van een run veranderen of een run verdwijnt.
- Contract: features `list_appliances`, `appliance_plan` en `appliance_preview` (`docs/API.md`).

### 0.8.383 — ZEPHYR Control: verbruiker aanmelden en zijn stand doorgeven
- Nieuwe actie `zephyr.register_load`: een apparaat dat ZEPHYR Control stuurt (laadpaal, warmtepomp, boiler) wordt een grote verbruiker in ZEPHYR, met de standaard *niet uit de accu* van zijn soort. Heb je hetzelfde apparaat al in het paneel (zelfde energieteller), dan wordt er niets toegevoegd en gebruikt Control dat id. Een aanmelding die niets verandert, herlaadt ZEPHYR niet.
- `zephyr.unregister_load` haalt alleen weg wat Control heeft aangemeld; verbruikers uit het paneel blijven.
- Het event `zephyr_control_state` (aan, gepauzeerd, uit, geblokkeerd; door Control, de gebruiker of iets anders) staat in `zephyr.get_plan` → `control`, in de diagnose en als attributen `control_state`/`control_by` op de entiteiten van een flexibele verbruiker.
- Opslaan in het paneel houdt het id en de markering van een verbruiker van Control.
- Contract: feature `register_load` (`docs/API.md`).

### 0.8.382 — Flexibel verbruik: een blok dat loopt, loopt door
SPEC-zephyr-control §4.2.4.
- Een nieuw plan verschuift een blok dat al bezig is (bijvoorbeeld de auto die laadt) alleen als dat minstens € 0,05 goedkoper is en evenveel haalt. Zo gaat een laadpaal niet aan en uit voor een paar cent.
- Een verbruiker die niet onderbroken mag worden, loopt altijd door tot het eind van zijn blok.

### 0.8.381 — Netruimte en zonoverschot als sensor
SPEC-zephyr-control Z4.
- `sensor.zephyr_grid_headroom`: hoeveel er nu nog van het net bij mag binnen de hoofdzekering (per fase), de maximale netafname en het piekdoel, na het huis en de accu's. Per fase als attribuut.
- `sensor.zephyr_solar_surplus`: de zon die het huis nu niet gebruikt (wat teruggaat plus wat de accu's ervan laden).
- `binary_sensor.zephyr_negative_price`: aan zolang de terugleverprijs van dit kwartier negatief is.
- Bedoeld voor ZEPHYR Control (laadpaal) en eigen automations; zie `docs/API.md`.

### 0.8.380 — Dutch texts: one term per concept
- Panel (`nl.json`): Dutch wording aligned with a new word list, `docs/woordenlijst-nl.md` (based on the suggestions in #434): stand-by, Snel laden, zonne-overschot, zonneverwachting, minimaal vermogen, max., Doelwaarde net, Opslaan, klimaatentiteit, Werkdagsensor, ct/kWh, procentpunt, Kosten per laadstart, programma's (not runs), prijsverschil, rendement, SOC, Afname/Teruglevering, flashgeheugen, Dynamische planning, and more.
- A test checks the Dutch panel texts against the word list so the old words do not come back.
- English texts and all keys stay the same.

### 0.8.379 — Flexibel verbruik: een event en entiteiten per verbruiker
SPEC-zephyr-control Z3.
- Event `zephyr_plan_changed` zodra de blokken van een flexibele verbruiker verschuiven, en als hij gewist of verlopen is; niet bij een nieuw plan dat ze gelijk laat.
- Per flexibele verbruiker `sensor.zephyr_<verbruiker>_target_power` (het geplande vermogen in dit kwartier, met de blokken als attribuut) en `binary_sensor.zephyr_<verbruiker>_run_now`. Een automation of ZEPHYR Control kan daar alleen al op schakelen.

### 0.8.378 — Flexibel verbruik plannen (laadpaal, boiler, warmtepompbuffer)
SPEC-zephyr-control Z2.
- Nieuwe actie `zephyr.plan_flexible`: een hoeveelheid energie vóór een tijdstip, met een minimaal en maximaal vermogen (bijvoorbeeld een auto die om 07:00 11 kWh erbij moet hebben). ZEPHYR zet het in de goedkoopste kwartieren binnen de netruimte die het huis overlaat, en plant de accu's ermee: die voeden het niet en laden niet tegelijk boven de netgrens.
- Het antwoord geeft de blokken, de kWh, de kosten en of het gehaald wordt. Het plan (`zephyr.get_plan`) heeft ze onder `flexible`; `zephyr.clear_flexible` haalt een aanvraag weg. Aanvragen blijven bewaard over een herstart.
- Bedoeld voor ZEPHYR Control en eigen automations (zie `docs/API.md`).

### 0.8.377 — Contract voor andere integraties (ZEPHYR Control)
- Nieuwe actie `zephyr.get_api`: de versie van het contract van ZEPHYR met andere integraties (eerst ZEPHYR Control) en welke onderdelen er zijn.
- Het contract staat in `docs/API.md`: welke acties, events en entiteiten andere integraties mogen gebruiken, en wanneer de versie verandert.

### 0.8.376 — Groepszekering: standaard per fase, en een groep per set
- Zonder ingevulde *Groep van de sets* geldt de standaardgroep van 16 A nu **per fase**, niet meer over alle sets samen. Sets op verschillende fasen zitten nooit op één groep: twee 2400 Pro's op L1 en L3 laden samen 4.800 W in plaats van 3.680 W. Sets met een onbekende fase tellen samen als één groep, zoals voorheen.
- Per set kun je bij Sets een groep (A–D) kiezen. Sets in dezelfde groep delen de zekering; *Groep van de sets* is dan de zekering per groep (leeg: 16 A).
- Ingevuld zonder groep per set blijft *Groep van de sets* gelden voor alle sets samen, zoals voorheen.
- De planner rekent met dezelfde groepen.

### 0.8.375 — Settings and Now card: several inverters to curtail
- Settings → Planner → Curtail: the box *Solar panels and inverters* lists the sets' own panels (fixed, *does not export*) and one card per inverter: name, role (*regulates finely* / *goes off when needed* / *blocks export*), kind (Limit % / On-off / Export limiter), entity and rated power; add, remove, save with one restart.
- *Inverters may switch off* sits below the list.
- Now card: while curtailing, a block with the sets and each inverter that is held back (at x % / off).
- The old switch / power limit / rated power fields and their texts are gone from the panel.

### 0.8.374 — Afknijpen bij een negatieve prijs met meerdere omvormers
- Instellingen → Afknijpen krijgt een lijst omvormers: met een vermogensbegrenzing (getal in %, met nominaal vermogen), met een schakelaar (aan/uit), of met een exportbegrenzer-schakelaar (aan = niet terugleveren, zoals de schakelaar van voorheen).
- De grootste omvormer met een begrenzing regelt fijn op de slimme meter, zoals voorheen. Staat die op 0 % en levert het huis nog terug, dan zet ZEPHYR na een minuut de kleinste omvormer uit, en zo verder. Gaat het huis daarna halen terwijl de begrenzing op 100 % staat, dan gaat de kleinste die uit staat weer aan. Minimaal 5 minuten tussen twee wissels per omvormer.
- Omvormers uitzetten mag alleen met de nieuwe knop *Omvormers mogen uit* (standaard uit); hoeveel omvormers er zijn maakt niet uit.
- Zodra de prijs niet meer negatief is, zet ZEPHYR alles terug wat hij zelf heeft afgeknepen.
- De schakelaar en de begrenzing van voorheen worden vanzelf de eerste omvormers in de lijst.

### 0.8.373 — Koelen naast stoken: koelgrens en een eigen dataset per stand
- Een airco die kan koelen krijgt een **koelgrens** (standaard 22 °C, 18–28 °C). Boven die buitentemperatuur rekent ZEPHYR met koelgraaddagen, zoals onder de stookgrens met graaddagen.
- ZEPHYR legt elk uur vast of de airco verwarmt of koelt (uit de klimaat-entiteit) en verdeelt het verbruik zo over de twee standen. Elke stand leert zijn eigen lijn, sluimer en uurprofiel.
- De dagen per stand blijven bewaard, ook na het seizoen: na de zomer geldt meteen weer wat in de winter geleerd is, en andersom.
- Bij de eerste start leest ZEPHYR eenmalig de statistieken van het afgelopen jaar (energieteller en buitentemperatuursensor), zodat koelen en stoken meteen een waarde hebben.
- Een warmtepomp of airco zonder koelstand krijgt geen koelgrens.

### 0.8.372 — Savings: Yesterday before Today, Today by default
- The period buttons read Yesterday, Today, This week, This month, This year; the tab opens on Today.
- The note about estimated quarters is gone: estimated quarters are filled in fine. The warning for quarters that are really missing stays.

### 0.8.371 — Choose roof or shed per inverter
- Settings, Solar power: each inverter gets a Roof / Shed toggle (stored as `solar_shed_entities`).
- The house picture and the scheme show inverters chosen as shed at the shed, together with the Zendure set's own panels.
- `now` gets `solar_external_shed_w`: the part of the external solar on the shed.

### 0.8.370 — Settings: chosen sensors under each other
- A field with more sensors (meter counters, solar counters and power, …) lists the chosen sensors under each other, each with its name, the entity id below and a × to remove it. On a desktop the field is wider so a name fits on one line; on a phone it takes the full width.

### 0.8.369 — Prijsbron: de sensor van je leverancier (Tibber …) is een geldige bron
- De all-in sensor van een leverancier (Tibber, Zonneplan, Frank …) mag weer als prijsbron. ZEPHYR weigert of vervangt hem niet meer; de melding van de vorige versie verdwijnt bij de start.
- De prijs van nu is de sensorprijs, all-in: er komt geen opslag, energiebelasting of btw meer bij.
- Prijzen vooruit: bij Tibber de eigen prijzen van Tibber (actie `tibber.get_prices`); bij andere leveranciers, of als Tibber een dag nog niet heeft, de marktprijzen van EnergyZero met de tarieventabel van die leverancier.
- Staat er bij Tarieven geen leverancier of *eigen tarieven*, dan telt de leverancier van de sensor. Een gekozen andere leverancier blijft staan.
- In de diagnose per dag de afwijking tussen de sensor en EnergyZero + tarieventabel (`prices.supplier_check`), als controle.

### 0.8.368 — Settings and Plan: a clear price source
- Settings → Sources → Prices: a supplier's all-in sensor (Tibber, Zonneplan …) stays in the list greyed out, with why it is no source. When ZEPHYR replaced such a sensor, a notice says so at the top of Prices and of Plan, with *Choose another source*.
- A price sensor without prices for today or tomorrow is shown in red: the planner cannot plan.
- A Nord Pool or ENTSO-e sensor with VAT or a margin: the notice explains how to make a bare sensor, and only then the option *This source is all-in already* shows.
- The price sensor's help says to pick the bare market price; the supplier and its margin go under Tariffs.

### 0.8.367 — Prijsbron: geen leveranciersensor, en een all-in Nord Pool-sensor zonder dubbele belasting
- De all-in sensor van een leverancier (Tibber, Zonneplan, Frank …) is niet meer te kiezen als prijsbron, niet in het paneel en niet in de opties (`supplier_all_in`). ZEPHYR heeft de kale marktprijs nodig en rekent de prijs van je leverancier zelf uit.
- Staat er al zo'n sensor ingesteld, dan kiest ZEPHYR vanzelf de beste gevonden marktbron (Nord Pool, ENTSO-e, EnergyZero), met een melding. Is er geen marktbron, dan alleen de melding: de toestand van de leveranciersensor gaat nooit als marktprijs naar de planner of de kosten.
- Nieuwe instelling *Deze bron is al all-in* (`price_all_in`) voor een Nord Pool- of ENTSO-e-sensor met btw/opslag erin: ZEPHYR rekent hem met de tarieventabel terug naar de marktprijs. De inkoopprijs is dan precies de sensorprijs (€ 0,5232 blijft € 0,5232, niet € 0,76). Teruglevering en saldering volgen de tabel.
- De status van de prijssensor meldt `no_prices` (geen prijzen in de sensor) en `supplier_all_in` als fout, en de vervanging (`replaced`), voor het paneel.

### 0.8.366 — Diagnose: 3,5 dag beslislogboek, en de nieuwe velden van firmware 2.0.5+
- **Langer terugkijken:** het beslislogboek beslaat nu 3,5 dag in plaats van 2, bij dezelfde omvang (±10 MB). Elke regel is kleiner geworden:
  - de modus staat er alleen nog bij als die verandert;
  - lege opdrachten vallen weg;
  - de leeftijd van het rapport staat er alleen bij vanaf 3 s;
  - vermogen en net staan niet meer dubbel in de reden.

  De gebeurtenissen in het paneel vullen die waarden zelf weer aan.
- **Nieuwe velden:** sets op firmware 2.0.5 en later melden velden waarvan de betekenis onbekend is: `chargeAvailPower`, `dischargeAvailPower`, `derateFlag`, `acReverse`, `offGridSurplus` en `reset`. ZEPHYR houdt die nu per set bij, samen met `gridReverse`, `smartMode` en de API-versie. De diagnose (`sets[n].new_fields`) toont per verandering wat de set op dat moment deed, en per waarde hoe lang die gold. ZEPHYR doet er verder niets mee.

### 0.8.365 — "Niet uit de accu" met een snel apparaat: geen dip of piek meer
Bij een apparaat op *niet uit de accu* trekt ZEPHYR het vermogen van de meter van dat apparaat af van de P1, zoals een Quooker met een stekkermeter of een cloudmeter. Die meter loopt niet gelijk met de P1. Bij het aangaan liep hij achter of gaf hij rare tussenwaarden, en bij het uitgaan liep hij voor. Daardoor zakte de accu even naar ±100 W als de Quooker aanging, en ging hij bij het uitgaan kort naar het maximum. Op het moment dat de Quooker echt stopte, ging er ±1,6 kW het net op.

Nu volgt de aftrek wat de P1 laat zien:
- **Bij het aangaan** trekt ZEPHYR niet meer af dan het verbruik van het huis gestegen is. Toont de P1 de sprong al wel en de meter nog niet, dan neemt ZEPHYR na 3 s de sprong van de P1, begrensd op het vermogen dat het apparaat de vorige keer had.
- **Bij het uitgaan** houdt ZEPHYR de aftrek vast tot de P1 de daling ook laat zien, hooguit 60 s.
- **Na 30 s** gaat het weer zoals voorheen.

De aftrek gaat nu vóór het filter dat korte pieken tegenhoudt, zodat dat filter en de regelaar hetzelfde zien.

In het logboek staan het aan- en uitgaan met de basis en het tijdsverschil tussen meter en P1. Bij een beslissing staat ook de ruwe meterwaarde, als die anders was.

### 0.8.364 — Savings: a tab Yesterday
- The savings card has a tab *Yesterday* between *Today* and *Week*, with the full breakdown, like the other periods. Greyed out before the first full day. A day with fewer than 92 quarters in the log says the amounts are too low.

### 0.8.363 — Wasmachine met uitgestelde start telt niet meer als "draait"
Een wasmachine, vaatwasser of droger die op een uitgestelde start wacht, trekt 5–8 W voor het display en de klok. ZEPHYR zag dat als "draait". Bovendien plakte het die uren wachtstand vast aan de echte was, zodat er één run van uren ontstond en de geleerde duur niet meer klopte.

Nu telt een apparaat van deze soorten pas als draaiend boven 25 W (of boven de eigen basis + 5 W als die hoger is). Daarnaast moet het minstens 60 s boven die drempel blijven, of één keer een verwarmingselement (≥ 1 000 W) laten zien. Een run eindigt pas na 5 minuten onder de drempel, zodat een pauze in een programma niet als einde telt.

Trekt een apparaat met een geplande run al minstens 10 minuten 2 W tot de drempel, dan geeft het paneel `waiting` door: het apparaat wacht op de start. De geplande run blijft staan.

### 0.8.362 — Firmware 2.1.0: `gridReverse` 0 en geen rendement boven 100 %
- **`gridReverse` 0:** sets op firmware 2.1.0 melden `gridReverse` 0. Dat is waarschijnlijk "niet ingesteld". Gebruik je het afknijpen bij een negatieve terugleverprijs, dan schreef ZEPHYR daar elke minuut "toegestaan" overheen. Nu geldt 0 als toegestaan, en ZEPHYR schrijft alleen nog over 0 heen als het export echt moet blokkeren. Neemt een set de waarde na drie pogingen nog niet over, dan wacht ZEPHYR een uur voor het opnieuw probeert. In de diagnose staat dat onder `grid_reverse_not_taken`.
- **Geen rendement boven 100 %:** de 2400 Pro (2.0.4) en de 2400 AC+ (2.1.0) melden bij leveren minder vermogen van de packs dan aan de AC-kant. ZEPHYR leerde daardoor een leverrendement van ±101 %, en de planner rekende met leveren zonder verlies. Een geleerd rendement boven 100 % wordt nu niet meer gebruikt. ZEPHYR rekent dan met de standaardwaarde.

### 0.8.361 — Accu card: empty in / full in
- The Accu card on Plan shows *Empty in ±1 h 9 min · around 18:46* while delivering and *Full in …* while charging, at the power of now, to the lower limit plus buffer or the upper limit. Nothing while the battery stands still.

### 0.8.360 — Een zonteller die elke dag op 0 begint is geen storing meer
Sommige omvormers hebben alleen een teller voor vandaag, die 's nachts weer op 0 begint. ZEPHYR zag die daling als een storing: het kostenlogboek bleef de hele nacht op de oude stand wachten, en de werkelijke zonopbrengst per dag bleef leeg.

Een daling van een teller wordt nu één meting vastgehouden, zoals HA's eigen statistiek dat doet:
- Komt de teller daarna terug op de oude stand of hoger, dan was het een storing en telt er niets.
- Blijft hij laag, of stijgt hij vanaf de nieuwe waarde, dan is het een reset en telt ZEPHYR vanaf die waarde verder.

Dit geldt voor het kostenlogboek, de zonopbrengst per uur en per dag, en het zonvermogen dat uit de teller wordt geschat. Een eenmalige 0 geeft daar ook geen vermogenspiek meer. Resets staan apart in de diagnose (`counter_resets`).

ZEPHYR herkent ook een dagteller aan de naam, `last_reset` of `state_class: total`. Het paneel kan dan aanraden een totaalteller te kiezen.

### 0.8.359 — Diagnostics: the relay "!" only for a real problem
- Relays per day: a day is marked red with "!" only when the set switched its relay 100 times or more and far more than ZEPHYR asked. A few switches above the expectation no longer get a mark.

### 0.8.358 — Large consumers: Quooker
- Settings → Large consumers: a fifth kind, *Quooker* (boiling-water tap), with its own heading and a short explanation. It may use the battery by default and has no outdoor-temperature forecast.
- A charge point chosen for an existing consumer now also turns *Not from the battery* on, as for a new one.

### 0.8.357 — EpexPredictor als extra prijsverwachting meten
Er is een nieuwe optie bij de prijzen: **EpexPredictor meten**. [EpexPredictor](https://github.com/b3nn0/EpexPredictor) is een open-source voorspelling van de EPEX-prijs op basis van weer, wind en zon.

Staat de optie aan, dan vraagt ZEPHYR elke 6 uur de verwachting op bij de gratis openbare dienst en bewaart het één run per dag. ZEPHYR meet die met dezelfde maten als jeroen.nl en DynTarNL: gemiddelde fout, scheefheid, volgorde binnen de dag, de goedkoopste en duurste kwartieren, het niveau en de spreiding.

Een nieuwe vergelijking (`compare_all`) zet alle bronnen naast elkaar, op de kwartieren die ze allemaal voorspelden. Na 14 dagen volgt een advies welke bron het beste werkt.

De planner gebruikt EpexPredictor niet. Standaard staat de optie uit: de dienst is gratis, geeft geen garantie en vraagt om redelijk gebruik.

### 0.8.356 — Large consumers named by their kind; charge point in Settings
- Settings → Large consumers: a fourth kind, *Charge point*, with its own heading. A new charge point is not fed from the battery, and has no outdoor-temperature forecast.
- No more "Airco" for a heat pump, charge point or other consumer. The Now card says e.g. *Charge point 4,000 W · not from the battery*, *Heat pumps …* for more of one kind, or *2 consumers …* when mixed. The heat/cool icon shows only for an air conditioner.
- A consumer without its own name is called by its kind, numbered within the kind (*Air conditioner 2*); *other* reads *Consumer*. The same names in Settings, on Stroom, in Diagnose and in the plan check.
- Diagnose events say which kind was kept off the battery; the filter is *Off the battery*. The plan tooltip and the usage-profile legend no longer say "Airco".

### 0.8.355 — Laadpaal als soort grote verbruiker
Bij de grote verbruikers is er nu naast *Warmtepomp*, *Airco* en *Anders* ook de soort **Laadpaal**. Een nieuwe laadpaal staat standaard op *Niet uit de accu*; dat kun je uitzetten. Een laadpaal wordt nooit voorspeld op de buitentemperatuur.

Het paneel krijgt nu bij elke verbruiker de soort mee. Dat geldt voor de verbruikers die buiten de accu blijven, voor de gebeurtenissen *buiten de accu aan/uit* (welke verbruiker, welke soort) en voor Stroom. Zo kan het paneel een warmtepomp of laadpaal bij zijn naam noemen in plaats van *Airco*. In Stroom geldt een laadpaal uit deze lijst als de laadpaal van het huisplaatje.

### 0.8.354 — Herstart van de set alleen bij een echte herstart, en de setgeschiedenis blijft bewaard
- **`restart_rewrite`** kwam op een gewone dag ruim 130 keer voor. De sets tellen `messageId` van 0 tot 255 en beginnen daarna opnieuw bij 0. ZEPHYR zag elke keer dat de teller rondliep (om de paar minuten) als een herstart van de set. In de 3 minuten daarna telde een afwijkende limiet niet als tweede regelaar, en ZEPHYR schreef zijn limiet een extra keer. Een herstart is nu alleen:
  - de set komt terug na een offline-periode van minstens 60 s;
  - de eigen tijd van de set springt meer dan 60 s terug;
  - `messageId` daalt met meer dan 1.000.

  Een rapport dat nog een opdracht van ZEPHYR van de laatste 30 s toont, is nooit een herstart. In het logboek staat nu de reden met de waarden ervoor en erna. In de diagnose staat per set `restart_rewrite_24h`.
- **Setgeschiedenis na een herstart van HA:** sinds 0.8.270 begon de geschiedenis per set (24 uur) na elke herstart opnieuw. Bij een drukke start las ZEPHYR het bewaarde bestand pas nadat het zijn eerste opslag al had klaargezet. HA gaf dan die nieuwe, lege opslag terug in plaats van het bestand, en de volgende opslag overschreef het. ZEPHYR slaat nu pas op nadat het bestand gelezen is. Dat geldt ook voor de tellers, tekortperiodes en kalibratieperiodes. De hoogste temperaturen per dag (14 dagen) worden nu ook bewaard. De diagnose toont onder `shadow_store` wat er bij het opstarten is teruggelezen.

### 0.8.353 — Stroom in shadow mode: one scenario, no more doubled house use
- In shadow mode the house picture, its tiles and the diagram on Stroom mixed the computed grid with the measured battery, so the house use could show the sum of both (e.g. 1,484 W instead of 736 W). Stroom now shows what really happens (measured grid and battery), with a line that says so. Plan → Now keeps showing what ZEPHYR would do.

### 0.8.352 — Settings: no P1 advice when it is followed already
- Settings → Sources → Meter: the note that the P1 sensor only reports changes, with the advice to use the separate sensors for import and export, now shows only with *One sensor*. With two sensors that advice is already followed.

### 0.8.351 — Voorkeursset in de verdeler
Bij meer dan één set kies je bij de opties een **voorkeursset**. Als één set genoeg is, doet die set het werk: hij levert als eerste en laadt als eerste. Is hij leeg, vol of op zijn maximum, dan neemt de volgende set het over. Vraagt het huis meer dan hij kan, dan schakelt de volgende binnen enkele seconden bij. De voorkeursset doet dan zoveel als hij kan, de andere set krijgt minstens zijn kleinste vermogen. ZEPHYR wisselt niet van de voorkeursset naar een andere set omdat die voller of leger is. Komt de voorkeursset terug nadat hij leeg of vol was, dan neemt hij het pas over als hij weer genoeg ruimte heeft, zodat er niet bij elk procent een start nodig is. *Gelijk vermogen* en *Alle sets tegelijk* gaan voor op de voorkeur. Zonder voorkeursset blijft alles zoals het was.

Ook opgelost: wijzigingen van *Minimaal verschil om te wisselen*, *Alle sets tegelijk* en *Gelijk vermogen* in het paneel werkten pas na een herstart van ZEPHYR. Ze gelden nu meteen.

### 0.8.350 — Settings and Accu: preferred set, clearer distributor options
- Settings → Battery and limits: a *Preferred set* choice above the options for more sets (None, or Set n · product). Only shown with more than one set, or when a value is set.
- *Equal power per set* and *Let all sets work together* warn when switched on with a preferred set: they take precedence.
- Clearer texts with an example for every distributor option. *Switch between sets at* is now *Minimum difference to swap*; *All sets active* is now *Let all sets work together*.
- Accu: with a preferred set, its card says *★ first* and the others *after*. With more sets, the top row shows the distributor's order for delivering and charging.

### 0.8.349 — Kalibratie van de set vastleggen
Als een set zelf kalibreert (socStatus 1), legt ZEPHYR die periode vast. Per periode bewaart het:

- begin, einde en duur;
- de SoC aan het begin en aan het eind;
- de grenzen van de set;
- wat de set bij het begin deed (laden, leveren of standby);
- de energie die tijdens de periode is geladen en geleverd;
- per pack de SoC, de toestand, het vermogen en de celspanningen, aan het begin en aan het eind.

Ook staat erbij hoe de periode eindigde: de set was klaar, ZEPHYR stopte na 2 uur met wachten, de set ging offline, of de periode eindigde terwijl HA uit stond. Per set blijven de laatste 20 periodes bewaard, ook na een herstart van HA. Een kalibratie die nog loopt, gaat na de herstart door met de oude begintijd. De periodes staan in de diagnose (`calibration_periods`) en in het logboek (`set_calibration_start` / `set_calibration_end`). Het paneel krijgt per set `calibration_stats`: aantal, mediaan en langste duur.

### 0.8.348 — Accu: a calibrating set is clear at a glance
- When a set calibrates by itself (Zendure `socStatus` 1), its card says *Calibrating* instead of Standby, with a block under the charge bar: since when, a bar up to the latest time delivering resumes, and what it means (no delivering, charging allowed).
- The top row gets a *Calibration* tile while any set calibrates. With more sets, the small set card shows one line.
- *Batteries in the set* keeps one grey line: a battery may rest or show another state of charge while the set calibrates.

### 0.8.347 — Geen reparatie over onleesbare prijzen bij het opstarten
Bij een herstart heeft de prijssensor van HA's eigen Nord Pool al een waarde voordat ZEPHYR de prijzen per kwartier kan opvragen. Daardoor verscheen kort de reparatie "Prijzen van … niet leesbaar". ZEPHYR maakt die reparatie nu pas aan als de prijzen 10 minuten achter elkaar onleesbaar blijven. Worden ze in de tussentijd leesbaar, dan komt er geen melding.

### 0.8.346 — No deprecation warning for the device registry
- The check for sets that also show up in another integration no longer uses the device registry as a mapping. Home Assistant warns about that since 2026.12 and stops supporting it in 2027.9.

### 0.8.345 — Night charging no longer drops when the buffer is empty
OPDRACHT-planner-buffer-bijvullen-laat.
- The set's own use (a few watts) now counts the same whether the battery is empty or not. Before, an empty battery seemed to use nothing while a refilled buffer lost its own use at the high value the planner gives the buffer. The plan then kept the buffer empty until the end of the horizon, refilled it there, and dropped a cheap night charge that still paid off.

### 0.8.344 — Settings: every sensor field the same width, wider while choosing
- Sensor fields are 280 px at rest, single sensors and lists of sensors alike, and grow to up to 520 px while you choose. The name stays in the field with the entity id below it.

### 0.8.343 — Solar forecast from Forecast.Solar no longer doubled
Issue #394, OPDRACHT-zonverwachting-forecast-solar-dubbel.
- A forecast from the Energy dashboard is aligned to whole hours per source before the sources are added up, and each period is converted with its own length. Before, the shortest step of the day (sunrise at 08:37 → 09:00) was used for every hour, which made the forecast two or more times too high with Forecast.Solar.
- Forecast.Solar's times are the end of each period: its energy now lands in the hour before the time, so the sun is no longer an hour late in the plan.
- The last period of a forecast now counts for its full length in the plan (an hourly forecast lost half of its last hour), and the stored day total uses the same lengths.
- Diagnostics: for a forecast from the Energy dashboard, tomorrow's total in kWh and the number of periods.

### 0.8.342 — Settings: a filled-in grid-guard sensor stays visible; wider sensor fields
- Settings → Sources → Meter: with one set, a current or voltage sensor per phase that is filled in (for instance from the setup) now shows, so it can be changed or cleared. Empty ones stay hidden with one set.
- Sensor fields grow with the screen (280–520 px) and show the sensor's name, with the full entity id in small print below it. On a phone they take the full width.
- The *back to …* link under a changed setting no longer centres on a phone.

### 0.8.341 — More than one solar counter, summed
OPDRACHT-zonteller-meerdere.
- The solar production counter setting takes several kWh counters (for example an inverter plus micro-inverters); ZEPHYR uses their total. An existing single counter is moved over automatically.
- When one of the counters is unavailable, ZEPHYR skips that reading instead of using a partial sum: no power estimate from it and no hourly reading for the solar forecast.
- The cost log takes the difference per counter, so a reset of one inverter does not give a negative quarter. The consumption profile and the backfill from the statistics also sum the counters.
- The diagnostics show the number of counters and per counter whether it is readable.

### 0.8.340 — A set back from a restart no longer counts as a second controller
OPDRACHT-set-hangt-tekort-en-herstart §2.4.
- For 3 minutes after a set comes back online or restarts (its `messageId` drops), a limit that differs from what ZEPHYR sent is not taken for a second controller. ZEPHYR writes its own limits once more; only a difference that comes back after that counts as before.
- The log records this as `restart_rewrite`.

### 0.8.339 — A set stuck at a low power is recognised and reported
OPDRACHT-set-hangt-tekort-en-herstart §2.1–2.3, §2.5.
- A shortfall while delivering is no longer skipped when the battery is (almost) full; the exception near full only applies to charging, near empty only to delivering.
- New cause `stuck`: the set stays flat (less than 15 W of movement over 5 minutes) at no more than 60 % of what is asked while the asked power moves. ZEPHYR then stops raising its setpoint (what the set does + 150 W).
- After 10 minutes stuck, a notification in Home Assistant with the advice to restart the set; it goes away when the set follows again.
- The log and the diagnosis keep, per period, the packs at the start (power, state, highest cell voltage), whether the set came from standby, and what was asked.
- Battery overview: a battery that rests (0 W) while the set charges or delivers is marked "Not taking part".

### 0.8.338 — No delivering while a set calibrates by itself
OPDRACHT-set-hangt-tekort-en-herstart (follow-up on the diagnosis of 6-12).
- A set that reports `socStatus` 1 (calibrating by itself) no longer delivers until it is done, at most 2 hours; charging stays allowed. Before, this only applied to a calibration that ZEPHYR itself had planned. With more sets only the calibrating set waits.
- The battery card shows "Calibrating since …" with the latest time delivering waits.
- The decision log records `soc_status` per set while one calibrates.

### 0.8.337 — Stroom → Nu without a picture: "Diagram"
- Settings → Appliances → *Picture on Stroom* has a fourth choice, *Diagram (without a picture)*.
- With it, Stroom → Nu shows sun, grid, battery and charger as cards around the house, with moving lines in the direction the power goes. The house card lists the consumers shown on Stroom and the rest of the house. The values are the same as in the house picture.
- The diagram and the regulation sit on the left, today's cards on the right, each column as high as its content. On a phone sun and grid sit above the house, battery and charger below.
- The floor per consumer is kept for when you pick a house again; with the diagram it shows as a grey line.

### 0.8.336 — Offgrid passthrough no longer counts as charging
OPDRACHT-offgrid-niet-als-laden.
- On an AC set with a load on the offgrid socket, the power that passes through to that socket is no longer counted as charging the battery. The charged and delivered totals, the battery power sensor and the status use the battery share; the control, the twin drift check and the virtual P1 keep using the full AC exchange that the P1 meter sees.
- Diagnostics show the AC exchange and the offgrid power next to the battery power.

### 0.8.335 — A pack added or removed is noticed
When a set gets more or fewer battery packs (held for 5 minutes), ZEPHYR notes it in the log and the set's events (*"Set 1: 2 → 3 packs, 3.84 → 5.76 kWh"*) and plans with the new capacity. When the capacity of that set is filled in by hand, a repair says the new pack is not counted until the field is cleared or changed.

### 0.8.334 — Settings: what ZEPHYR uses when a field is empty
Fields that are empty but still have a value in use now send it along, so the panel can show *back to automatic* and recognise a value equal to it: the country (stored choice apart from the derived one), the region of the chosen grid area, the target peak and the reserve for peaks, the fixed costs per month in Belgium (supplier fee + data management) and the off-peak rate of a fixed contract (the supply rate).
- Settings: the grid-area list and the supplier list follow the region and country you just picked, and without a stored region the one of the chosen grid area.

### 0.8.333 — Diagnostics: less empty space
- Diagnostics: cards are as high as their content, no longer stretched to the card next to them.
- *Measurement and set* in two even columns: energy counters, write actions and short peaks on the left; self-use measurement, small power and price forecast on the right.
- *Large consumers: expected and measured* is its own card under the usage profile.
- *Execution per day* shows the last 3 days, with *Show all n days*.

### 0.8.332 — Panel: indoor units on one outdoor unit
- House picture: indoor units whose current sensors report the same outdoor unit get its power once, at the unit that is on; a unit that is off shows 0 W, and with both on the second says which unit it shares with.
- *Consumers today*: these units stay separate rows with their own kWh, the power once, and a note *power measured at the outdoor unit, together with …*.
- Settings, *Large consumers*: such an air conditioner says it reports the same current as the other unit, and that ZEPHYR counts it once.
- Consumer list: a second running unit on the same outdoor unit says *with <name>*, as in the house picture.

### 0.8.331 — One outdoor unit: also for consumers that may run from the battery
Indoor units on one outdoor unit are now recognised among all large consumers, also those without a blocked mode, so the panel counts their power once as well.

### 0.8.330 — Settings: no more dots and "standard: empty"
- Settings: the orange dot and the line *standard: empty · Reset to standard* are gone. A field you changed yourself now says *Own value · back to the table (0,02)*, *back to automatic (2,400 W)* or *back to the standard (95 %)*, so you see where it goes.
- A value equal to what ZEPHYR would use itself (the table amount, the automatic value), a chosen supplier, country or grid area, and an amount you always fill in yourself (such as the monthly instalment) get no line.

### 0.8.329 — Air conditioners on one outdoor unit: power once
Indoor units with their own energy counter whose power or current sensor reports the outdoor unit are now recognised: the same sensor, the same device, or the same reading for half an hour. ZEPHYR then counts the outdoor unit's power once (also for what the battery may not feed); the kWh stay per unit. The diagnostics show `power_shared_with` and how it was found.

### 0.8.328 — Card Nu in shadow mode: every row from what ZEPHYR would do
- Stroom, card *Nu* in shadow mode: the battery power in the title and the rows (battery → house, solar → battery, grid → house) now all come from what ZEPHYR would do, like the computed P1. Before, the battery rows showed the real battery, so the rows did not add up to the house use.
- Under the P1: *Computed · measured: grid +917 W, battery 0 W*, so you see what really happens.
- Stroom: a heat pump without a name is called *Heat pump* instead of showing a text key.

### 0.8.327 — An air conditioner that is off shows 0 W
- An air conditioner whose climate entity is off now shows 0 W in the house picture and the consumers, even when its power or current sensor reports more. Indoor units on one outdoor unit can each report the outdoor unit's current, so a unit that was off showed the power of the one that was on.

### 0.8.326 — Smallest power measured for the 2400 Pro, fields hidden for measured models
- The SolarFlow 2400 Pro now has its measured smallest power: 100 W delivering and 100 W charging, never below 30 W and 50 W.
- Settings, *Battery and limits*: *Smallest delivering power* and *Smallest charging power* are hidden when every set is a measured model (2400 AC+, 2400 Pro) and you did not set them yourself.

### 0.8.325 — Price forecast: what the chart shows, and how good each source is
- Plan: an (i) on the chart explains the forecast: the bar is the price the planner uses (the low side), the dashed line the middle forecast, the area the band.
- Plan: a line when the forecast run is more than 36 hours old at its first quarter, and a line with the adjustment to the last known prices when that option is on.
- Diagnose: a *Price forecast* card per source and day ahead: order, cheapest and dearest quarters hit, level, mean error, error after adjusting and the share inside the band (raw and calibrated), with the better source in green, the choice and a note on a fixed offset.

### 0.8.324 — Block name for holding while solar goes to the grid
- Plan, *Blocks*: a block where the battery holds while solar goes to the grid is called *Holding* instead of showing a text key.

### 0.8.323 — Price forecast: kind of price, fixed offsets, order and a learned band
ZEPHYR now tells from DynTarNL's published quarters whether its price is the bare market price or holds energy tax (or VAT), and turns it back into the market price. A forecast that is off by a known part (energy tax, VAT) in almost every quarter gives a notice; ZEPHYR does not correct it itself. The diagnostics show per source and day ahead how well the forecast gets the order of the day (rank correlation, cheapest and dearest 8 quarters), its level and its spread. The band is widened after 7 days so that about 80 % of the real prices fall inside, and the comparison of the two sources weighs order and level before the mean error, with an advice only after 14 days.
New option *Align with known prices* (price forecast): shifts the forecast to the level of the last 6 hours of real prices, fading over 24 hours, so there is no step at midnight when the market turns. Off by default; the diagnostics show what it would do (`mean_error_anchored`, `anchor`, `run_age_h`).

### 0.8.322 — Clearer blueprint for starting an appliance
- The blueprint *ZEPHYR - start an appliance at the planned time* now has a short three-step explanation and its fields in numbered sections: *When*, *How to start* (with a table of start actions per brand) and *If it can't start* (collapsed). Existing automations keep working.

### 0.8.321 — Supplier field stays in place with a note
- Settings, *Tariffs*: when the tariff table has no amounts for the chosen supplier, the supplier field stays on the right with the note underneath, instead of jumping to the left.

### 0.8.320 — Net metering ends at local midnight
Net metering now ends with the local day, as the tariff core decides it: the first quarter of 1 January 2027 (23:00 UTC on 31 December) already counts without net metering. Before, that first hour still counted with it.

### 0.8.319 — Belgium: green power and CHP certificates (tariff core 0.13)
The Belgian import price now includes the supplier's contribution for green power and CHP certificates (about 1.5 c€/kWh). New field under Tariffs (Belgium): *Green power and CHP certificates*, with the table value as default. When the table has no value ZEPHYR counts 0 and asks you to fill it in; when the supplier's fixed fee is unknown it says the fixed costs only hold data management. A Belgian supplier without amounts in the table yet gives a notice instead of prices.

### 0.8.318 — Belgian prices (tariff core 0.12)
ZEPHYR now computes Belgian dynamic contracts with the Belgian rules of the tariff core 0.12: factor on Belpex plus the supplier's margin, the grid tariffs of your Fluvius area, the federal levies and 6 % VAT; export at the supplier's injection price, without net metering. Choose your grid area under Tariffs: without it ZEPHYR shows no Belgian prices and asks for it. Own tariffs in Belgium follow the Belgian rules too; a fixed or variable contract in Belgium follows later. The fixed costs per month default to the supplier's fee and data management. The price source check recommends a Belgian day-ahead price (Nord Pool BE) and no longer compares with EnergyZero in Belgium.

### 0.8.317 — Capacity tariff on the energy bill (Flanders)
With Belgian tariffs in Flanders the card *Energierekening* gets a line *Capaciteitstarief*: the average of the last 12 monthly peaks (each at least 2.5 kW; fewer months: the known ones) × the tariff of the grid area incl. 6 % VAT / 12. It counts in the expected bill and the year total; without the battery the month's peak as it would have been without shaving.

### 0.8.316 — Quarter peak: the planner, entities and the card data
The planner counts a new monthly peak in euros (capacity tariff of the grid area incl. 6 % VAT, per kW per month) and keeps a reserve for peaks: empty = 2 kWh per set, at most 30 % of the usable charge (setting *Reserve for peaks* under Tariffs). New entities in Flanders: *Shave the quarter peak* (switch), *Target peak* (0 = automatic), *Expected quarter peak* and *Month peak*. `zephyr/peak` gives the card *Kwartierpiek* the running quarter, the month, what shaving saved and the last quarter that went over, with its cost per year.

### 0.8.315 — Tariff core 0.11 and Flanders in the table
The vendored core of energieprijzen-nl-be is 0.11.0 and the bundled table has the eight Fluvius grid areas with their capacity tariff per year (2026 and 2027; the period with the last start up to today counts, shown excl. VAT) and the Belgian suppliers. Prices for Belgian suppliers follow later: ZEPHYR no longer computes them with the Dutch rules, shows a note under the supplier and a repair, and asks to choose own tariffs for now. Popular in Belgium: ENGIE, Luminus, Eneco, TotalEnergies, Mega and Frank Energie.

### 0.8.314 — Relay columns filled again
Diagnostics: *Relay (sent)* shows the switches ZEPHYR sent; *Set itself* and *Total (set)* in *Relay per day* come from what the set reports: `acStatus`, else `packState` (sets without `acStatus`, such as the 2400 AC+, showed "–"). Set card: *Switches* shows what the set did, the tooltip how many ZEPHYR asked. 0 shows as 0. The backend no longer sends `relay`/`relay_24h` as null.

### 0.8.313 — Old house picture removed
- Settings, *Devices*: the *Old house* picture is no longer offered. Who had it chosen now sees the standard house.

### 0.8.312 — Tariffs: country, region and supplier search
- Settings, *Tariffs*: country and region are buttons. Switching the country no longer gets stuck on a supplier of the other country: it moves to *Own tariffs*, and a grid area of another region is cleared.
- The supplier is a search field with only the suppliers of the chosen country: click for the whole list (well known first, then A–Z), or type to filter.
- Belgium: the grid area list shows only the areas of the chosen region, with the capacity tariff underneath.

### 0.8.311 — Country and region names in Tariffs
- Settings, *Tariffs*: the country and region lists show their names (Netherlands, Belgium, Flanders, …) instead of a text key.

### 0.8.310 — Max charging and delivering power also with one set
- Settings, *Battery and limits*: *Max charging power (total)* and *Max delivering power (total)* are shown again with one set, to limit the battery's power in and out.

### 0.8.309 — Multi-set options only with more than one set
- Settings, *Battery and limits*: *Switch between sets at*, *All sets active* and *Equal power per set* are shown only with two or more sets (or when changed).

### 0.8.308 — Quarter peak shaving (capacity tariff, Flanders)
New setting under Tariffs, only with Belgium and Flanders: *Shave the quarter peak*. ZEPHYR counts the import of the running clock quarter and keeps its average under the target peak: grid charging goes down first, then the battery delivers, also when the plan holds. Target empty = automatic (the month peak so far, at least 2.5 kW); a fixed target holds the whole month. Optional: the meter's month peak sensor (`1-0:1.6.0`). The planner charges from the grid only under the target. New reasons *Quarter peak shaved* and *Quarter peak exceeded*; target, running quarter and month peaks in the diagnostics.

### 0.8.307 — Tariffs: country, region and grid area
- In *Tariffs* the country comes first (Netherlands or Belgium); the panel then lists only the suppliers of that country. Existing installations keep their country (of the supplier, else of Home Assistant).
- In Belgium two choices come along: the region and the grid area. With a Flemish grid area the panel shows its capacity tariff (€ per kW per year) once the tariff table has it.
- A supplier of another country or a grid area of another region is refused.

### 0.8.306 — Small power: what the other control changed
- When the small-power measurement waits because something else controls the set, the panel now gets what changed (delivering or charging limit, from and to), how long ago, how long it still has to wait, and how often it changed in the last 15 minutes.

### 0.8.305 — The plan counts the measured efficiency per power band
- The planner now uses the efficiency the sets have measured per power band (low, middle, high) for charging and delivering, instead of a fixed 93 %. Bands without enough measurements keep 93 %. Until there are measurements the plan is unchanged.

### 0.8.304 — Shadow mode: the comparison in euros
- In shadow mode ZEPHYR now prices every quarter: what the current system and ZEPHYR's twin cost on the grid, with that quarter's import and export price.
- Per day ZEPHYR's cost is corrected for what it left more or less in the battery (average import price of the day × efficiency per kWh), so it cannot win by emptying the battery. The saving is in the diagnostics (`control.twin.days`) and on *Stroom* (`shadow_today`).

### 0.8.303 — Most efficient set first
- With several sets at the same charge level, the set with the better measured efficiency (from the counters) now goes first, from 2 points difference. As long as not every set has a measured efficiency, nothing changes.

### 0.8.302 — All sets active and equal power
- New settings for several sets (Settings → Battery):
  - *All sets active*: every set works as soon as each gets at least its smallest power (e.g. three 2400 AC+ from 150 W), instead of one set at low demand. A peak is caught without a cold start.
  - *Equal power per set*: every working set gets the same power instead of by capacity and charge level.
- Both off by default: nothing changes until you turn them on.

### 0.8.301 — Start a planned appliance automatically
- New per appliance: *Start now* (`binary_sensor.zephyr_<appliance>_start_now`). It turns on at the advised (or your own) start of a planned run, once, for 30 minutes or until the run is seen. ZEPHYR also fires the event `zephyr_appliance_start`. From that moment the start of the run is fixed in the plan.
- New blueprint *ZEPHYR - start an appliance at the planned time*: starts the appliance via Home Connect, Miele or a smart plug, optionally only when remote start is ready, else e.g. a notification. ZEPHYR itself switches nothing.

### 0.8.300 — Small power card also when active; own-use measurement button removed
- Diagnose: the *Small power* card is always shown. When ZEPHYR is active, the button is grey and the card explains that measuring works only in shadow mode.
- Diagnose: the button to start an own-use measurement is gone; with the current counters it measured too little in about two hours to be of use. What the planner uses and earlier results stay visible.

### 0.8.299 — Test with a real Nord Pool answer
- A real answer of the action of HA's own Nord Pool (96 quarters) is now part of the tests. No change in behaviour.

### 0.8.298 — House picture: a shared meter's power at the unit that runs
- Air conditioners on one meter: the power now shows at the unit that is on; a unit that is off shows 0 W. With all off, the standby stays at the first; with more than one on, the second says which unit it shares the meter with.
- Floor lines and *Rest of the house* in the picture count a shared meter once.

### 0.8.297 — Smaller shares with several sets
- With several sets a set may now run at a share down to the smallest power of the model (2400 AC+: 50 W delivering) instead of a fixed 100 W.

### 0.8.296 — Air conditioners on one meter without blocked modes
- Air conditioners on one meter that may run from the battery (no mode chosen) are again one row in *Consumers today*, with each unit's climate state, and *Rest of the house* counts their meter once.

### 0.8.295 — Smallest power per model and settable
- The smallest power now comes from the model: the 2400 AC+ delivers from 50 W and charges from 100 W (measured). Unknown models keep 100 W.
- New settings *Smallest delivering power* and *Smallest charging power* (empty = the model's standard), live, also as number entities (0 = automatic). Values below what the model reaches stably are refused.
- New *Restart margin* (default 50 W): after a stop a set starts again only when the demand is this much above the smallest power, against switching on and off.
- Diagnostics show the values in use and where they come from.

### 0.8.294 — Small-power measurement: fewer false stops, no misleading proposal, no pause in one direction
- The check for a jump in the house load now uses the real meter minus the battery at the moment of that reading, leaves out the first reading after each change and the first meter interval of a step, and only stops after two readings in a row beyond 200 W. A stop records the house load before and at the jump.
- An aborted measurement no longer gives a proposal; it says per direction down to which power the set did well and whether lower was tested.
- Steps in the same direction follow each other without the 0 W pause (the set opened its relay in the pause and started cold); only at the change from delivering to charging a pause. The series takes about 1½ minutes less.

### 0.8.293 — Air conditioner modes per unit in the panel
- Large consumers: each air conditioner with a climate entity has its own *Not from the battery when* row with modes. No mode chosen is allowed and says that it may always run from the battery while ZEPHYR still counts and forecasts it.
- An air conditioner without a climate entity keeps the *Not from the battery* switch, with a note that it is then always kept off the battery.
- The shared mode list below the large consumers is gone.

### 0.8.292 — Air conditioners: modes per air conditioner, none chosen = always from the battery
- Each air conditioner now has its own modes in which it may not run from the battery, instead of one list for all. No mode chosen is allowed: the air conditioner may then always run from the battery, and ZEPHYR still counts and forecasts it. With a climate entity the modes are the choice itself; without one the switch *Not from the battery* stays (always out of the battery, ZEPHYR cannot see the mode).
- Air conditioners on one shared meter: the meter runs excluded as soon as one of them runs in one of its own modes.
- Existing installations keep what they had: an air conditioner that was not fed from the battery gets the shared list, the others none.
- The shared list may now be empty; the message "Choose at least one" no longer mentions clearing the counter.

### 0.8.291 — Air conditioners: modes per air conditioner, none chosen = always from the battery
- Each air conditioner now has its own modes in which it may not run from the battery, instead of one list for all. No mode chosen is allowed: the air conditioner may then always run from the battery, and ZEPHYR still counts and forecasts it. With a climate entity the modes are the choice itself; without one the switch *Not from the battery* stays (always out of the battery, ZEPHYR cannot see the mode).
- Air conditioners on one shared meter: the meter runs excluded as soon as one of them runs in one of its own modes.
- Existing installations keep what they had: an air conditioner that was not fed from the battery gets the shared list, the others none.
- The shared list may now be empty; the message "Choose at least one" no longer mentions clearing the counter.

### 0.8.290 — Air conditioners on one meter
- Settings: when two air conditioners use the same power meter but a different energy counter, a warning explains that their use counts twice, with a button to use the same counter.
- Settings: air conditioners on one meter show which units share it.
- Stroom: air conditioners on one meter are one row in *Consumers today*, named once ("Airco living room + bedroom"), with each unit's own climate state underneath (heating, cooling, idle or off).

### 0.8.289 — Settings per set
- **Set gebruiken** (use this set): off = ZEPHYR still reads the set, but gives it no power and leaves it out of the capacity for the plan (maintenance, a fault). At least one set stays in use.
- **Own maximum** for charging and delivering per set (W), below what the device can do, e.g. for a set on a weaker circuit.
- **Own minimum SOC** per set (B24), only above the general one: the set counts as empty there and the other sets take over.
- **Capacity** per set can be overwritten from the panel (it was only in *Reconfigure*).
- All live, without a restart; `zephyr/sets` and `zephyr/sets/update` carry them for the panel.

### 0.8.288 — Several sets: swap at a difference in kWh
- With several sets at low demand one set delivers, and another takes over once it holds more. That swap now also needs a difference in energy: new setting *Swap between sets at* (default 0.4 kWh), on top of the 5 points as before. Three SF800 Plus sets (1.92 kWh) at 200 W at night now swap about 3 times instead of ~19; large sets (11 kWh) behave as before. 0 = only the 5 points.

### 0.8.287 — Several sets: start times learned per set, and a warning when sets do not start
- How long a start from 0 W may take now grows with what the set has learned: twice its own cold start time, at least 45 s. A slower model gets more room by itself instead of being blocked again and again.
- A set that is kept running because no other set can take over still has its start time learned when it comes.
- A repair issue when more than 3 starts of the sets failed in the last hour (which sets), gone again at 3 or fewer.
- Diagnostics per set: the start timeout used (from 0 W and awake) and the failed starts in the last hour.

### 0.8.286 — Shadow: the twin starts at the real power, and the avoided export of a pulsing load per day
- A fresh twin (start, restart, back to shadow) runs at what the real set does at that moment, like live does. Before, it started at 0 W and waited for a start while the house used power (14 s after a restart).
- Pulsing load in shadow: per day, the battery energy that went into the grid during the episodes, with the current control and with ZEPHYR, and the difference (`pulsing_load.days[].avoided_kwh` in the diagnostics).

### 0.8.285 — Diagnose tab no longer goes blank
- Opening Diagnose a second time showed an empty (black) page. The *Small power* card could not read the measurement data and stopped the whole tab from drawing. The card now reads the data as the integration sends it.
- *Small power* shows why the measurement cannot start right now (before you press the button, which is then off), the last measurement with its proposal, and the count during normal use added up over the sets.
- A diagnostics card that fails no longer empties the whole tab.

### 0.8.284 — Several sets: start times from 0 W kept over a restart
- The learned start times per set (from 0 W and while awake) are kept over a restart of Home Assistant. Until a set has its own, an SF800 Plus counts 17 s from 0 W (measured live) instead of 5 s.
- A set that shows power while it starts gets 15 s more from that moment (missed in the previous version).

### 0.8.283 — Prices card: period buttons in the header
- With *Buttons today/tomorrow/48 h* on, the buttons sit in the card's header, right of the price now, instead of under the chart. On a narrow card they move to the line below the price.

### 0.8.282 — Dashboard cards: only the compact layout, period buttons
- The dashboard cards now always use the compact layout; the larger layout and its options (tabs, price line, legend, total line, columns, footer, compact) are gone. Existing cards keep working; old options are ignored.
- Prices card: new option *Buttons today/tomorrow/48 h* shows the three period buttons under the chart. The chart height starts at 96 px (60–480).
- Sets card options: title and batteries per set.

### 0.8.281 — Stay awake when demand dips while the house keeps using power
- When the demand dips for a moment (a short load just ended, the battery still lagging behind), ZEPHYR no longer sets the battery to 0 W if the house used more than the minimum power + 50 W during the whole last minute. It holds the minimum power (100 W) instead. An SF800 Plus goes to standby within ~5 s at 0 W and then needs more than 15 s to start again. The house takes more than those 100 W all the time, so nothing goes into the grid. New reason `keep_awake`.

### 0.8.280 — Several sets: a slow start from 0 W is no failure, and never all sets blocked
- A set that starts from 0 W (idle or standby) gets 45 s to deliver or charge instead of 15 s; an SF800 Plus needed more than 15 s after a few seconds at 0 W.
- The first failed start within an hour blocks a set for 1 minute instead of 5.
- When no other set can take over, a slow set is kept instead of stopped. When every set is blocked, the one whose block ends first tries again: there is never no set at all.

### 0.8.279 — Dashboard cards: compact option, battery numbers
- Both dashboard cards have a *Compact* option. Prices: one header line (price now, today and tomorrow), a low chart without axes, a thin action lane and fewer times. Sets: a header with state of charge, power, cycles and temperature; per set one line with a thin power bar and the batteries as small chips.
- The sets card numbers the batteries of a set in order (Battery 1–4); a set with a built-in battery showed "Battery 1" twice.
- On a phone the prices card fits its column instead of scrolling sideways.

### 0.8.278 — Dashboard cards: texts up to date
- The dashboard cards' bundle is rebuilt from the current sources, so it has the latest texts (it was built before another merge added a text, which made the panel check fail for later pull requests).

### 0.8.277 — Beta channel for HACS
- New versions can come out as a pre-release first (beta); HACS offers them only to users who turned on *Show beta versions*. A chosen version is then made the stable one. As long as the beta channel is not switched on in the repository, every version is a normal release, as before.

### 0.8.276 — Energy counters: efficiency per power band and day balance
- Per set the counters learn the efficiency of charging (DC/AC) and delivering (AC/DC) per power band (< 500, 500–1 500, > 1 500 W), from measured time without solar, over the last 14 days. Filling a gap from the SOC uses the learned efficiency instead of the fixed 0.92/0.88.
- Per day and set: the day balance, AC charged × η_in − AC delivered ÷ η_out against the change of the energy in the packs, in kWh and %. Both in the diagnostics (`energy_counters.sets[].efficiency`, `day_balance`).

### 0.8.275 — Sets on different phases: guard per phase, and a phase suggestion
- Charging from the grid with sets on different phases: when one phase goes over the fuse limit, only the sets on that phase charge less; the others keep their power. Sets with an unknown phase count on the busiest phase. Without phases per set the total is guarded as before.
- With power per phase from the P1 meter, ZEPHYR watches which phase changes when a set jumps; after 10 clear jumps with 80 % on one phase, the sets view shows `phase_suggestion`. It is never filled in automatically.

### 0.8.274 — Consumption profile: stronger steering during the day and a warning when it is too low
- The forecast for the rest of today follows how today went so far against the profile (from 4 hours, at most 1.6×, weighted by the hours), on top of the correction from the last 3 hours (now up to 2×, fading in 2 hours).
- A warning in Home Assistant when the house used more than 30 % above the profile 3 days in a row; it goes away after a day within 30 %. Diagnostics: `planner.profile_check`.
- *Stroom* in shadow mode: `shadow_today` with import and export of ZEPHYR against the current control today, and the difference in battery content (a calculation).

### 0.8.273 — Dashboard cards: prices and plan, and the sets
- Two own cards for Home Assistant dashboards, in the card picker as *ZEPHYR prices and plan* and *ZEPHYR sets* (`custom:zephyr-prices-card`, `custom:zephyr-sets-card`). Nothing extra to install.
- Prices card: the panel's chart in a compact form (tabs today/tomorrow/48 h, one line of prices, chart with the action lane, short legend). Options: title, period, tabs, price line, lane, legend, height.
- Sets card: total power, state of charge and cycles; per set the power with a bar (charging to the left, delivering to the right), the charge per battery, cycles and temperature. A click opens the panel. Options: title, total line, batteries, cycles and temperature, columns.
- The cards load only on a dashboard that uses them; every page loads just a small loader.
- `zephyr/sets` now includes the running cycle count per set (`cycles`).

### 0.8.272 — Heat pump as an ordinary consumer on Stroom and in Plan Nu
- A large consumer the battery may feed (a heat pump, *Niet uit de accu* off) is shown on *Stroom* as an ordinary consumer: power now and kWh today from its counters (or its own power meter), with `from_battery: true`. Its use counts as known, so *Overig huis* gets smaller.
- `zephyr/plan` has `consumers`: per such consumer on outdoor temperature the forecast per day and its spread over the hours, for Plan Nu. It is already in the house load of the plan; this shows its part.

### 0.8.271 — Pulsing load: hold the base load
- An oven or induction hob that switches ~2 kW on and off every 20-60 s is recognised (at least 3 comparable steps up and down within 5 minutes, each phase 10-120 s). While the pattern runs, the battery holds the base load (the off-phase level) instead of following one pulse behind; the step filter is off meanwhile. Reason `pulsing_load` with the period, both levels and the power.
- Released after 2 periods without a pulse, or a step that does not fit the pattern.
- Diagnostics: `control.pulsing_load` with the current pattern and per day the episodes and minutes.

### 0.8.270 — Twin: learned efficiency, own use and days over a restart
- The twin learns the apparent efficiency of each real set (AC energy against the SOC change, only stretches without solar, median of the last week) and drains the set's own use. Diagnostics show per set the efficiency used, its source (`measured`/`default`) and the drift in %/h; a drift above 0.5 %/h is logged.
- The twin's closed days, resyncs and today's tally are saved with the shadow data: after a restart today continues with its content at 00:00 (`restarted: true`).
- Restoring the shadow data no longer holds up the start of the integration.

### 0.8.269 — Klein vermogen meten met één knop, en passief tellen
- Nieuwe actie **`zephyr.measure_small_power`** (en websocket `zephyr/measure_small_power/start` en `/stop`, plus `zephyr/small_power` voor de stand). Alleen in de schaduwmodus. In ongeveer 10 minuten: leveren 150, 100, 75, 50 en 30 W, laden 100 en 50 W, elk 60 s, met 20 s op 0 W (RAM) ertussen en pas aan het eind één standby. Een reeks kost zo 1 flash-schrijfactie in plaats van 7.
- ZEPHYR zet de modus tijdens de meting op Standby en daarna terug, ook na afbreken en na een herstart midden in de meting (de set gaat dan naar standby, de meting staat als afgebroken).
- Controle vooraf, met per punt een reden (`refused`): schaduwmodus, fout van de set, SoC 30–80 %, geen zon op de set, huisverbruik ≥ 150 W, P1 werkt, geen andere regelaar in de laatste 5 min, geen andere test, flash in het laatste uur ≤ 7.
- Afbreken bij een andere regelaar, P1-uitval, een sprong van meer dan 200 W in het huisverbruik binnen een stap, SoC buiten 25–85 %, een fout, of **Stop**. De stappen die klaar waren blijven bewaard.
- Uitkomst in de diagnose (`control.small_power.runs`, de laatste 5): per stap gehaald, afwijking, spreiding, DC en rendement, en een **voorstel** per richting (de kleinste stap binnen ±10 W of ±10 %, spreiding < 10 W, rendement ≥ 80 %).
- **Passief:** bij elke kleine limiet (1–150 W) die minstens 20 s staat, telt ZEPHYR of de set die haalt, wie de limiet ook schreef. Per set en per band (1–30, 30–60, 60–100, 100–150 W, laden en leveren apart): aantal, aandeel gehaald, mediaan gehaald ÷ gevraagd en een indicatief rendement. Bewaard over een herstart, de laatste 30 dagen. Diagnose `sets[n].small_power_passive`.

### 0.8.268 — Diagnose: kaart Klein vermogen
OPDRACHT-meting-klein-vermogen §C (backend volgt: OPDRACHT-klein-vermogen-paneel-data).
- In de schaduwmodus: uitleg en knop **Meting starten** (± 10 min, 1 flash-schrijfactie). Wordt de start geweigerd, dan alle redenen tegelijk, met wat je kunt doen.
- Tijdens de meting: stap x van 7, gevraagd en gehaald vermogen, een aftelling per seconde voor de stap en het totaal, voortgangsbalk en **Stop**.
- Na afloop: tabel per stap (gevraagd, gehaald, stabiel, rendement) en het voorstel ("leveren vanaf 30 W, laden vanaf 100 W"); bij afbreken de reden.
- *Tijdens normaal gebruik*: per band hoe vaak een klein vermogen gevraagd werd en hoe vaak de set het haalde. Ook in live zichtbaar.
- Zonder `zephyr/small_power` in de backend blijft de kaart weg.

### 0.8.267 — Paneel: P1 stil vast, ruimte maken per dag, keuzelijst prijsverwachting
- Diagnose: korte tekst voor de reden `p1_hold_fixed` ("P1 stil: vast").
- Waarom dit plan: de voetregel *ruimte maken* staat per dag (vandaag en morgen apart), niet meer opgeteld over de getoonde dagen.
- Instellingen → Prijzen → *Prijsvoorspelling*: sensoren van DynTarNL en jeroen.nl staan bovenaan de keuzelijst, met de bron erbij.

### 0.8.266 — Nu: P1 blijft naast de titel
- In een smalle Nu-kaart (bijv. in schaduwmodus met "Berekend · gemeten …") viel het P1-blok onder de titel. Het blijft nu rechts; de titel breekt zo nodig over twee regels, en het vermogen ("744 W") blijft bij elkaar.

### 0.8.265 — Set bewerken: cycli vóór ZEPHYR
OPDRACHT-sensoren-pack-cycli §2 (backend #317).
- Veld *Cycli vóór ZEPHYR* in *Set bewerken*, met uitleg: ZEPHYR telt vanaf de installatie; vul in wat de set al had (bijv. uit de Zendure-app) om het totaal te zien. Een andere integratie kan anders tellen. Leeg = 0, komma of punt mag, 0–100.000.
- Het veld verschijnt alleen als de backend `cycles_before` kent; met een oudere backend verandert er niets.

### 0.8.264 — Sensoren per accupack en cycli per set
- Per accupack, onder het apparaat van de set: **SOC** en **temperatuur** (hoogste celtemperatuur). Daarnaast laagste en hoogste celspanning en het celverschil, als diagnose en standaard uit. De naam heeft het nummer van de pack (*Pack 1 SOC*); het attribuut `serial_end` toont de laatste vier tekens van het serienummer.
- Een pack houdt zijn entiteiten als de volgorde in het rapport verandert. Een pack die verdwijnt, wordt *niet beschikbaar*; een nieuwe pack krijgt nieuwe entiteiten.
- **Cycli** per set: geleverd (accukant als de set dat meldt, anders AC) ÷ bruikbare capaciteit (capaciteit × (max-SOC − min-SOC)), vanaf de installatie van ZEPHYR. Plus **Cycli accu** voor de hele accu, gewogen naar de bruikbare capaciteit per set. De attributen `delivered_kwh`, `usable_kwh` en `offset` laten zien hoe de waarde berekend is.
- Per set een startwaarde *cycli vóór ZEPHYR* (bijv. uit de Zendure-app), via `zephyr/sets/update` (`cycles_before`) en zichtbaar in `zephyr/sets`. Het veld in het paneel volgt.
- Een andere integratie kan cycli anders tellen; kleine verschillen zijn normaal.

### 0.8.263 — Waarom dit plan: ruimte maken voor de zon en voor negatieve prijzen
OPDRACHT-waarom-ruimte-maken §5 (backend #312).
- Leverblokken die ruimte maken, zeggen waarom: "Ruimte maken voor de zon: vanaf 11:30 zou de accu vol zijn en past 2,4 kWh zon niet meer (die gaat dan het net op tegen € 0,03)", of voor negatieve prijzen met het venster, de laagste prijs en de ruimte die nodig is. Bij terugleveren: wat het nu oplevert tegen later, en wat het scheelt.
- Voetregel per oorzaak: "Het plan maakt vóór 11:30 3,1 kWh ruimte voor de zon."
- De hint over *Terugleveren uit de accu* (`export_would_gain`) is niet gebouwd; de backend levert dat getal niet.

### 0.8.262 — P1 stil bij een vast vermogen: niet meer naar 0 W
- Bij laden uit het net of terugleveren volgens het plan (L en X) regelt ZEPHYR niet op de P1. Een P1-sensor die alleen meldt als de waarde verandert, bleef dan stil, en na 10 s ging de set naar 0 W (en ±2 min later weer aan).
- Nu blijft het vaste vermogen staan tot de P1 60 s stil is (`p1_lost_after`), zolang het rapport van de set vers is, de set ongeveer zijn vermogen doet (50 W of 5 %) en de laatste P1 minstens 500 W onder de netgrens ligt.
- Eerst één proefstap van 30 W richting minder netbelasting (minder laden of minder terugleveren). Meldt de meter zich, dan terug naar het vaste vermogen. Zo niet, dan blijft het vermogen staan tot 60 s (reden `p1_hold_fixed`) en daarna geldt de gewone regel.
- In het logboek `p1_probe` met `fixed: true`. De proef telt mee in `p1_probe_24h` en `reports_on_change_only`. Nul op de meter en leveren aan het huis blijven zoals ze waren.

### 0.8.261 — Tekort van een set blijft bewaard over een herstart
- De tekortperiodes per set (de set levert of laadt minder dan zijn eigen limiet, bijv. door warmte) gingen bij een herstart van HA verloren, net als `shortfall_24h`. Ze worden nu elke 5 minuten en bij het stoppen bewaard, en na de start teruggezet.
- Een periode die nog liep bij het stoppen, komt terug als afgesloten op het moment van stoppen.
- Bij herladen (een instelling opslaan) gaat de lopende periode gewoon door.

### 0.8.260 — Diagnose: waarom het plan bijgesteld werd; grote verbruikers verwacht tegen gemeten
- *Uitvoering per dag*: achter "Plan bijgesteld" staat waardoor (nieuwe prijzen, instelling, zonverwachting, herstart, herberekening).
- *Plan tegen werkelijkheid*: nieuw blok *Grote verbruikers: verwacht en gemeten* voor verbruikers op buitentemperatuur, met per verbruiker de totalen, het verschil en de gemiddelde afwijking per dag, en per dag verwacht, gemeten en graaddagen.
- `plan_check` geeft de eigen namen van die verbruikers mee (`summary.consumer_names`).

### 0.8.259 — Waarom dit plan: ruimte maken voor de zon of een negatieve prijs
- Een leverblok (aan het huis of aan het net) dat er is om ruimte te maken, krijgt een eigen reden in `why`. Het plan zelf verandert niet: dit is alleen uitleg.
- Herkenning met een tegenrekening: het deel van het blok vóór de zon of de negatieve prijs wordt vervangen door vasthouden, alle latere acties blijven gelijk. Past daardoor binnen een dag minstens 0,1 kWh zon niet meer in de accu (teruggeleverd of afgeknepen), of kan er minder geladen worden bij een negatieve inkoopprijs, dan maakt het blok ruimte. Bij beide telt de grootste.
- Nieuwe codes: `deliver_room_solar` en `export_room_solar` met `room_kwh`, `full_at`, `surplus_kwh`, `sell_then`, `solar_from`, `soc_end`; `deliver_room_negative` en `export_room_negative` met `room_kwh`, `neg_from`, `neg_to`, `buy_min`, `soc_end`. De terugleverblokken hebben ook `sell_now` en `gain` (€ tegenover vasthouden, na verlies en slijtage). De velden van `deliver`/`export` blijven erbij.
- `why_notes`: per blok `make_room` met `reason` (`solar` of `negative`), `kwh`, `by` en `at`.
- Diagnose: `make_room` met per dag het aantal blokken en de kWh, plus welke zonverwachting het plan gebruikte. De momentopnamen hebben `make_room_kwh`.
- Met saldering (2026) komt dit vrijwel niet voor; het is voor het voorjaar van 2027.

### 0.8.258 — Grote verbruikers: soort, niet uit de accu, op buitentemperatuur
OPDRACHT-verbruikers-temperatuur (paneel bij stap 1 en 2, backend 0.8.242 en 0.8.246).
- Per verbruiker een **soort** (Warmtepomp, Airco, Anders); de lijst staat in die volgorde, met een kop per soort als er meer soorten zijn. Een nieuwe warmtepomp staat standaard op buitentemperatuur en mag uit de accu; een airco niet. Alleen een airco heeft een klimaat-entiteit.
- **Niet uit de accu** als schakelaar, met wat het betekent per soort. **Meer tellers** per verbruiker (*+ teller toevoegen*), bijvoorbeeld verwarming en binnenunit van een warmtepomp.
- **Op buitentemperatuur:** stookgrens (10–22 °C, standaard 16), eigen buitentemperatuursensor (leeg = de weerverwachting) en wat ZEPHYR geleerd heeft ("Leert nog: n van 10 koude dagen", of kWh per graaddag en sluimer, gisteren verwacht tegen gemeten, vandaag verwacht), en of het plan ermee rekent.
- Eén keuze **Weerverwachting** onder de lijst (alleen als er een verbruiker op buitentemperatuur staat); standaard automatisch.
- *+ Verbruiker toevoegen* in plaats van *+ Airco toevoegen*; de opmerking over de standen alleen als er een airco is.
- `settings/get` geeft `weather` (gekozen en gebruikte weer-entiteit).

### 0.8.257 — Plan tegen werkelijkheid: verwacht tegenover gemeten per verbruiker
- *Plan tegen werkelijkheid* (`plan_check`, ook in de diagnose) heeft per dag `consumers`: per verbruiker op buitentemperatuur (`id`, `kind`) de verwachting voor die dag (de laatste voorspelling vóór het einde van de dag), wat de tellers maten, het verschil en de graaddagen. Het gemeten verbruik komt 's nachts binnen, dus vanaf de dag erna.
- Het overzicht over meerdere dagen heeft `consumers`: per verbruiker het aantal dagen met beide waarden, de totalen, het verschil en de gemiddelde afwijking per dag.
- De regel *gisteren x verwacht, y gemeten* in de instellingen stond al in `settings/get` (`learned.yesterday_expected`, `learned.yesterday_measured`).

### 0.8.256 — Plan tegen werkelijkheid: waarom een kwartier veranderde
- Elk plan weet nu waarom het berekend werd: `settings` (een instelling, de stand, het maximale vermogen of de vakantie veranderde), `prices` (nieuwe prijzen), `forecast` (een nieuwe zonneverwachting), `start` (het eerste plan na een (her)start) of `replan` (de gewone herberekening elk kwartier). Komen er twee verzoeken tegelijk, dan telt de sterkste reden.
- Per kwartier onthoudt de planner de reden van het laatste plan dat de actie van dat kwartier veranderde. Het kostenlogboek krijgt die als `plan_changed_why`.
- *Plan tegen werkelijkheid* (`plan_check`): per dag bij `plan_changed` nu ook `why` (aantal kwartieren per reden; `unknown` voor kwartieren van vóór deze versie). Het overzicht over meerdere dagen heeft `plan_changed_why`.

### 0.8.255 — Bronnen: ENTSO-e als prijssensor en DynTarNL als voorspelling in de teksten
- *Prijssensor* noemt ENTSO-e naast Nord Pool (met de sensor *Average electricity price*, kaal: btw 0, geen prijssjabloon).
- *Prijsvoorspelling* heet niet meer "(jeroen.nl)": kies een sensor van jeroen.nl of DynTarNL; met DynTarNL rekent de planner met die verwachting. Ook in de HA-opties.
- De melding in Plan over morgen noemt de bron van de voorspelling (jeroen.nl of DynTarNL) in plaats van altijd jeroen.nl.

### 0.8.254 — Plan: "Laden" with a full battery shows as holding, also with the set's own use
- A full battery under L only tops up the set's own use (±10 Wh a quarter at 40 W). That was above the old threshold of 10 Wh, so the plan kept showing *Laden* for hours at 100 % (3-12, 06:15–08:00). Now L counts as H when it takes no more than 10 Wh plus 1.5 × the own use of the quarter: shown and carried out as holding, as before for a full battery without own use.

### 0.8.253 — Diagnose: uitvoering per dag weer zichtbaar; plan bijgesteld; eigenverbruik uit beide
OPDRACHT-herstart-standby-eigenverbruik-runs (§3.5, plan tegen werkelijkheid).
- **Uitvoering per dag:** de backend geeft de acties met de letters van de planner (L, H, H0, N, X); het paneel zocht op namen en toonde daardoor alleen de datums. Nu staan Laden, Vasthouden, Leveren enz. er weer, met wat niet is uitgevoerd en waarom.
- **Plan bijgesteld:** per dag "Plan bijgesteld: n kwartieren anders dan het dagplan (Vasthouden → Leveren 5, …)" (`plan_changed`).
- **Eigenverbruik `both`:** "geschat uit 3 periodes (13 W) en 3 dagen (12 W)", met beide lijsten. Dagen die niet tellen staan grijs met de reden (eerste dag, uitschieter).

### 0.8.252 — Off-grid socket: switch it from the panel
OPDRACHT-offgrid-paneel-data (with the backend parts of OPDRACHT-offgrid-stopcontact).
- The set's report gives `gridOffMode` (0 on, 1 economic, 2 off). `zephyr/sets` has per set `offgrid`: `mode` (as the set reports it, also when changed in the Zendure app), `power_w`, `pending` (written, not reported yet), `failed_at` (not taken after the one retry; cleared when the set reports another mode itself) and `shadow`. `null` for a set without a socket.
- New `zephyr/sets/offgrid` (`set_id`, `mode` `on`/`off`; admins only): writes only `gridOffMode` 0 or 2, alone; checks after 15 s, writes once more, then `failed_at`. Shadow mode: nothing written, error `shadow`. Offline or no socket: error `not_supported`. The set is passed as `set_id`: `id` is the message number of the websocket (the panel sent it as `id`; changed with this).
- ZEPHYR writes `gridOffMode` only on a user's action and never economic (1). Each write counts as a flash write (cause `offgrid`). Diagnosis `offgrid` per set: reported mode, writes, last write, failed_at.
- Standby (§7): the set does not go to standby while the socket is on (not 2) and feeds more than 5 W; with the socket off, standby as usual.
- Not built: a select entity in HA for the socket (the panel switch covers it).

### 0.8.251 — ENTSO-E as the price source (via its HACS integration)
- The ENTSO-e integration's sensor with all prices (*Average electricity price*: `prices`, `prices_today`, `prices_tomorrow` as `{time, price}` per quarter, €/kWh; seen 4-12) is now a readable price source. ZEPHYR reads only what that sensor shows, not the integration's code, and fetches nothing from ENTSO-E itself (the API key stays in that integration).
- It is read like the other sources (planner, cost log, curtailing): the prices become quarters; each price holds until the next one.
- Instellingen → Bronnen lists it as readable (one line for the integration: the sensor with the prices), checks it against EnergyZero's bare prices like Nord Pool, and ranks it after Nord Pool.
- New prices (tomorrow's, after ±13:00) start a new plan, as with Nord Pool.
- Set it up bare: VAT 0 and an empty price template; ZEPHYR adds markup, tax and VAT itself. The check against EnergyZero warns when it is not bare.

### 0.8.250 — Panel data: the set's shortfall in zephyr/sets
OPDRACHT-tekort-paneel-data.
- `zephyr/sets` has per set `shortfall`: what the diagnosis already shows (`shortfall_24h`, the running period in `active`, the last 10 in `periods`); `null` when ZEPHYR has not watched the set yet. Times are ISO with a time zone. No new calculation.

### 0.8.249 — Price forecast from DynTarNL, and which forecast was better
- **DynTarNL** (HACS integration, no key) as a second forecast source next to jeroen.nl. When it is installed, ZEPHYR asks its action `dyntarnl.get_prices` every hour (and a minute after the start). Only its `forecast` records are used, with `price_raw` (the bare market price); the spread between its forecasters (`spread_min`/`spread_max`) is the band, without a band when only one forecaster has the quarter. ZEPHYR reads only what the action returns, not its code.
- **Choosing a DynTarNL sensor** as the price forecast entity makes the planner use DynTarNL's forecast (same settings as for jeroen.nl: indicative or in the plan, days, low or expected). The chart names the source.
- **Which was better:** whichever source the planner uses, ZEPHYR keeps one forecast run a day of each (after 06:00, before the day's prices are published). Diagnosis `planner.price_forecast.compare_sources`: on the quarters both forecast, per day ahead the mean error (€/kWh bare) of each, the bias, the share of quarters DynTarNL was closer, and over all `better`. Also `dyntarnl` with its own quality per day ahead. Only error figures in the diagnosis; jeroen.nl's forecast stays private.
- Test fixture: a trimmed answer of DynTarNL (market prices only).

### 0.8.248 — Accu: set levert minder dan gevraagd, op de setkaart
OPDRACHT-set-vermogen-temperatuur (UI-deel).
- Loopt er een tekortperiode, dan toont de setkaart een oranje vak: "Levert 2,0 kW van 2,4 kW, sinds 17:19", de vermoedelijke oorzaak (te warm met omvormer- en accutemperatuur, bijna leeg, of geen reden) en dat ZEPHYR niet meer vraagt dan de set haalt.
- Zonder lopend tekort, maar wel in de afgelopen 24 uur: één regel met het aantal keren en de laatste periode (tijden, gemiddeld vermogen, oorzaak).
- Leest het veld `shortfall` per set in `zephyr/sets` (zelfde vorm als in de diagnose; backend: OPDRACHT-tekort-paneel-data). Zonder dat veld blijft het weg.

### 0.8.247 — Tarieven: bronregel onder de opslagen weer op één regel
- De regel "uit de tabel · bron · gecontroleerd · gepubliceerd" onder de tariefvelden stond sinds de prijsbronkeuze met één woord per regel in een groot kader: de prijsbronlijst gebruikte dezelfde CSS-klasse. Die lijst heeft nu een eigen klasse.

### 0.8.246 — Large consumers against the outdoor temperature: the planner uses the forecast; heat pump and other consumers (step 2)
OPDRACHT-verbruikers-temperatuur, step 2. Only for a consumer with *Op buitentemperatuur* on and an active line (from 10 cold days); otherwise nothing changes.
- The house profile and the profile of the excluded part (B41) hold the mean of the last ±2 weeks. The planner now adds per day a × (expected degree days − the mean degree days of the last 14 days): more on a cold day, less on a mild one. Bounded: never below no use at all, at most twice the consumer's mean day.
- Spread over the hours by the consumer's own hourly profile (its own control and night setback decide when it runs).
- Split between the house and the excluded part by the share of the consumer's use the excluded profile holds (the excluded part is not fed from the battery; the rest may be).
- Diagnosis `temperature_use.corrections` for today and tomorrow (`delta_kwh`, `baseline_kwh`).
- **Heat pump and other large consumers** (§1): per consumer `kind` (`airco`, `heat_pump`, `other`), `not_from_battery` and more counters (`energy_entities`, added up for learning). Defaults: an air conditioner is not fed from the battery (as before); a heat pump or other consumer may run from the battery and is only forecast on its own. Only an air conditioner has a climate entity. A boiler is `other` with `not_from_battery` on: then it is always kept out of the battery (B41, no climate entity).
- Only the consumers with `not_from_battery` are excluded by the controller, counted apart in the cost log and kept out of the house profile; the correction of one that may run from the battery goes all to the house profile.
- `zephyr/aircos/update` accepts the new fields; a field the panel does not send keeps its stored value (saving in an older panel does not switch anything off). Existing entries become `kind: airco`, `not_from_battery: true`: nothing changes.

### 0.8.245 — Accu: off-grid-stopcontact op de setkaart (M6)
- Meldt een set het off-grid-stopcontact (`gridOffMode`), dan staat op de setkaart een regel met Aan/Uit en het vermogen nu. Na een klik "Wacht op de set…"; neemt de set het niet over, dan een melding. Levert het stopcontact stroom, dan staat erbij dat de set niet in standby gaat. In schaduwmodus en zonder beheerdersrechten is het alleen te zien.
- Gebruikt het veld `offgrid` in `zephyr/sets` en het commando `zephyr/sets/offgrid` (backend: OPDRACHT-offgrid-paneel-data). Zonder dat veld blijft de regel weg.

### 0.8.244 — Versions from change notes: no more conflicts between pull requests
- A pull request no longer changes the version in `manifest.json` or the CHANGELOG. It adds `changes/<branch>.md` (first line `### <title>`, without a version; see `changes/README.md`).
- After the merge the release workflow gives each note the next patch version (`tools/apply_changes.py`), puts it at the top of the CHANGELOG, sets `manifest.json`, removes the note, pushes that as one commit to `main` and creates the release.
- A new check on pull requests fails when one edits `CHANGELOG.md` or changes the version; `tests/core/test_changes.py` checks the notes.

### 0.8.243 — A set that delivers less than asked (heat): temperatures, shortfall, cap
OPDRACHT-set-vermogen-temperatuur §2.1–§2.3. On 3-12 the set went down from 2.4 to 1.7 kW in steps during a long export block while it reported `outputLimit` 2 400; most likely heat, which the set does not report.
- **Temperatures kept:** the set history (`sets[n].history`) has two more columns, `inv_temp_c` (inverter, `hyperTmp`) and `pack_temp_max_c` (warmest pack). Per day the highest of both in `sets[n].temp_days` (7 days).
- **Shortfall:** new `core/shortfall.py`. Measured power more than max(100 W, 5 %) below the limit the set reports for 60 s starts a period. Not while starting (30 s after a limit change), within 3 % of the min or max SOC, charging above 90 %, calibrating, bypass or fault. Per period start, end, limit, lowest and mean W, SOC, temperatures and a cause (`heat`: ≥ 40 °C or ≥ 10 °C warmer than at the start of the block; `low_soc`: began below 20 %; else `unknown`). Log event `shortfall` (start and end); diagnosis `sets[n].shortfall` (`shortfall_24h`, the active period, the last 10).
- **Controller and distributor:** during a period the set counts for what it measures + 150 W (in steps of 100 W, so few writes). One set: the setpoint stops rising; more sets: the distributor gives the rest to another set. When the set cools down it reaches the cap and the cap moves up; the period ends after 30 s of doing what it is asked.
- **No second controller:** that check compares limits, not power; a test confirms a shortfall with ZEPHYR's own limit never stops live.
- Not yet: §2.4 (the planner learns the sustainable power) after three `heat` periods. UI: a shortfall on the set card ("levert 1,9 kW van 2,4 kW — set te warm?").

### 0.8.242 — Large consumers against the outdoor temperature: learn and forecast (step 1)
OPDRACHT-verbruikers-temperatuur, first step: learn and show; the planner does not use it yet (next step).
- **Per air conditioner** new fields: `temperature` (*Op buitentemperatuur*, default off: nothing changes), `heating_limit_c` (default 16 °C, 10–22) and `outdoor_entity` (optional; empty = the weather entity). One general option `weather_entity` (empty = the first `weather.*`). `zephyr/aircos/update` accepts them; `settings/get` shows them with `learned` (`kwh_per_degree_day`, `standby_w`, `days`, `needed_days`, `active`, `reason`, `yesterday_expected`, `yesterday_measured`, `today_kwh`).
- **New `core/degree_days.py`:** T_eff per hour = 0.7 × the hour + 0.3 × the mean of the 24 hours before; degree days per day = Σ max(0, heating limit − T_eff) / 24; a straight line kWh/day = a × degree days + b over the last 30 days (least squares, points > 3σ off removed, b ≥ 0); active from 10 days with more than 1 degree day and at least 2 degree days of spread.
- **New `temperature_use.py`:** at night (00:20, and 2 min after a start) the use per hour from the recorder's long-term statistics of the energy counter and the outdoor temperature per hour (an outdoor sensor, or the weather entity's `temperature` in the recorder), so it does not have to wait 10 days. Every hour a forecast for today and tomorrow from `weather.get_forecasts` (hourly; else a day curve from the daily min/max). The forecast per day is kept, for *yesterday expected against measured*. Also the consumer's own hourly profile (`shape`), for the next step.
- Diagnosis `temperature_use` (weather entity, per consumer the fit, the days, the forecast and the expected values).

### 0.8.241 — Plan against reality: what the valid plan expected
OPDRACHT-herstart-standby-eigenverbruik-runs, small point *plan against reality after a new plan*. On 3-12 a new plan emptied the battery by 20:00 on purpose and said N there; plan_check counted 7 quarters N *not executed* (`empty`).
- **Expected nothing:** N or X on an empty battery and L on a full one move no energy in the plan (the planner may pick them when they cost the same as H). The engine's other reason is then no deviation: the seconds count as `plan_idle_s`, not in `plan_other_s`, and the quarter is not *not executed*.
- **Plan changed:** each quarter keeps the action of the plan valid at its start (`plan_start_action`) and its expected SOC at the end (`plan_soc`); the day-ahead plan keeps its action (`ahead_action`). plan_check shows per day `plan_changed` (quarters a later plan changed, and how, e.g. `N→H`), the summary the total. Why it changed (settings, prices) is not known yet.
- UI: `plan_changed` next to *actions* in Plan tegen werkelijkheid.

### 0.8.240 — Own use of the set: no strange first day, anchors first, step by step
OPDRACHT-herstart-standby-eigenverbruik-runs §3.5. The estimate stood at 38.8 W because of one day: the first day with data (4.8 kWh). Without it ≈ 12 W.
- **Days that do not count:** the first day with data (`why: first_day`) and a day above 60 W (`why: outlier`). Per day `used`; such a day breaks the run of consecutive days.
- **Anchors first**, also with 1 or 2 periods between anchors: within 10 W of the days' estimate the mean of both, else the lower (`method: both`; from 3 periods `anchors` as before). The diagnosis shows `anchors_w` and `days_w`.
- **Step by step:** the first estimate starts from 0 too (halfway above 15 W), and rises at most 15 W a day. The last estimate and its day are kept over a restart.
- UI: `method` can now be `both` (show the periods and the days).
### 0.8.239 — P1 probe: no false probes after a restart
OPDRACHT-p1-stil-in-balans §2.5.
- The log wrote the last stored probe again after every restart or reload (as `p1_probe alive`, also with an empty battery). The counter `p1_probe_24h` was right; the log was not. Now only probes this engine resolved are logged, each once.
- A probe running at a reload is dropped without a result; the new setup starts without one.
- Tests: an empty battery with a silent meter gets no probe; a P1 missing at the start and then back gives no probe; restored probes count but are not new.
### 0.8.238 — Instellingen: prijsbron kiezen; HACS heet Marketplace (M6)
- Bij Prijssensor toont ZEPHYR de gevonden prijsbronnen als lijst: label (kale prijs, met btw, met opslag, in centen, wijkt af, onbekend), kwartier of uur, en "Aanbevolen". Bronnen met btw, opslag of centen zijn niet te kiezen; een gekozen bron die niet kaal is krijgt een waarschuwing met "Gebruik …". Na een keuze klapt de lijst in tot de gekozen bron met "Andere bron kiezen". "Andere sensor…" laat elke sensor toe.
- In teksten voor de gebruiker heet HACS nu Marketplace.

### 0.8.236 — Waarom dit plan: the sun (M6)
OPDRACHT-waarom-zon (backend 0.8.213).
- Grid charging that stops earlier because the sun fills the battery later: "Niet verder: overdag vult de zon de accu (± 4,1 kWh)." (`limit: "solar"`, `solar_kwh_later`).
- Per shown day with sun (`solar_day`): "Zon vr 4 dec ± 6,2 kWh — 4,1 kWh de accu in, 1,8 kWh direct naar het huis, 0,3 kWh naar het net." With little sun: "0,9 kWh direct naar het huis; niets over voor de accu."

### 0.8.235 — No personal names in the repository (M6)
- Names of the owner and testers removed from code comments, tests and the CHANGELOG (dates and references to the opdrachten stay). No change in behaviour.

### 0.8.234 — Savings: "Kosten vandaag" instead of "Betaald" (M6)
- The bar with what you actually paid is called after the period: "Kosten vandaag", "Kosten deze week", "Kosten deze maand", "Kosten dit jaar".

### 0.8.233 — Plan execution per day, quiet by small demand, curtailing in shadow (M6)
OPDRACHT-ui-verzameld-3-12 §6, §7, §10.
- **Diagnose, Plan tegen werkelijkheid:** "Uitvoering per dag" (last 7 days): per action the quarters, those not carried out and why ("Laden: 12 kwartieren, 3 niet uitgevoerd (vol 10 min, schakelen 2 min)"); days compared with the twin get "tegen de schaduw".
- **Stroom, Regeling:** "Stil door kleine vraag (24 u): 1 u 12 min, 0,09 kWh van het net, 14×" (`idle_small_24h`).
- **Plan, Nu:** in shadow mode "Zou nu afknijpen naar 45 % (schaduwmodus: schrijft niets)" (`curtail.writing`, `curtail.wanted`).
- §10: the panel does not show `sensor.zephyr_reason`; `p1_probe` has a short name in the execution reasons.

### 0.8.232 — Distributor per set, merged runs, group fuse 16 A, buffer used (M6)
OPDRACHT-ui-verzameld-3-12 §3, §4, §5, §8.
- **Sets (more than one):** per set "gevraagd −420 W" with a dot (active / resting), "Start mislukt, even overgeslagen (4 min)" after a failed start, and "Starttijd: koud 8 s, wakker 3 s" (`distributor` in `zephyr/sets`). The old blocker text "live with more than one set comes in M7c" is gone.
- **Apparaatprofielen:** a merged run gets "3 samengevoegd".
- **Instellingen, Groep van de sets:** empty shows "Automatisch: 16 A (meer dan één set)".
- **Waarom dit plan:** the note `buffer_used`: "Buffer gebruikt vanaf 18:00 — de accu levert 0,9 kWh uit de buffer (10 %): om 03:45 laadt hij goedkoper bij." (`hold_no_gain` and `hold_export` were there.)

### 0.8.231 — Airco measured use, own use of the set, P1 notice (M6)
OPDRACHT-ui-verzameld-3-12 §1, §2, §9.
- **Verbruikers vandaag:** air conditioners on a shared meter as one row ("Woonkamer + Werkkamer"), counted once; an incomplete kWh (quarters from before 0.8.219) grey with "onvolledig". The line "Airco's niet uit de accu" starts with the excluded kWh and says in which modes ("geblokkeerd bij: verwarmen").
- **Stroom, floors:** a running air conditioner in a blocked mode gets "niet uit de accu"; on a shared meter only the first shows the power, the others "gedeelde meter".
- **Diagnose, Meting eigenverbruik:** always shown when the backend gives `source`: "Gebruikt in het plan: 12 W (geschat tussen volle accu's, 3 periodes)" with the periods or days to unfold, or why there is no estimate yet; a note when the measurement gave only zeros. Measuring stays in shadow mode only.
- **Instellingen, P1-meting:** a notice when the P1 sensor only reports a change (`p1_reports_on_change_only`). Nothing is switched.
- Tests for `perMeter`, `aircoExcludedToday`, `selfUseShown`.

### 0.8.230 — Second controller: also during a fight, and by acMode
- A set held by another system while ZEPHYR keeps rewriting it was checked only after ZEPHYR's writes had settled, so in a fight the check could wait forever. A reported value ZEPHYR did not send (not the new one, not the one before, none of its recent ones) is now checked at once.
- A set blocked after a failed start counts as "not a second controller" only when it does (almost) nothing; a set that runs on another system's command does count.
- Scan #4: acMode as a second signal. In the tester's diagnostics (1–3-12) the set changed acMode only within a minute of ZEPHYR's own command. Now a set that runs in another acMode than ZEPHYR's last one (at least 20 s after it) counts as a report of another system (`foreign_report` with `ac_mode_sent`).
- `zephyr/sets`: per set `distributor` with more than one set (setpoint, active, starts in the last hour, failed starts, blocked seconds, learned start time) for the panel.

### 0.8.229 — Less load on the recorder
03-12: over 10 days ZEPHYR wrote ±1.3 M recorder rows for the installation and ±0.4 M for set 1; half of it was `sensor.zephyr_grid_power`, a copy of his own P1 sensor (OPDRACHT-recorder-belasting). The control itself still works on every reading; this only changes what is written to Home Assistant.
- **Power sensors** (total and per set: power, charge, discharge, solar, off-grid, setpoint, grid) write a new state only on a change of ≥ 10 W and ≥ 2 %, a change of sign or 0, or after 10 s with another value; never twice within 1 s.
- **Reason:** the state is now the code (`delivering`, `plan_hold` …, translated), written only when the decision changes. The text with its numbers is the attribute `text` (and `params`), not recorded. Automations on the reason text must use the code or `state_attr(…, 'text')`.
- **Off by default** (new installations; existing choices stay): `grid_power`, charge and discharge power (total and per set), and with one set the power and setpoint per set (the same as the totals). With more sets the power and setpoint per set are on.
- **24-hour counters** (writes, relay switches): at most once per 5 min, and the first change after a pause. Their details per hour are attributes that are not recorded.
- **Wi-Fi signal** (off by default): a new state at ≥ 3 dB, else the mean over 5 min.
- Going offline or online is written at once, whatever the throttle says.
- Attributes that change often are not recorded: costs and savings, energy counters (`estimated_kwh`, `last_gap`), appliances, the plan (`blocks`, `timeline`, as before).
- README: section *Recorder* with what to keep and a `recorder: exclude:` example. Test dashboard: the reason's text; a note on `grid_power`.

### 0.8.228 — P1 silent in balance: a probe first, not 0 W at once
03-12: delivering on low power, the meter read exactly 0 W (import and export both 0.000 kW) and his phase sensors reported nothing while it stayed 0. After 30 s `p1_stale` put the battery at 0 W, which woke the meter: 9 interruptions in a morning, each a stop and a start.
- When the meter is silent longer than `p1_balanced_silence`, its last value was balanced (within the dead zone of 0 W or of the target), the sets' report is fresh and they do about their setpoint: first a probe of 30 W (less delivering, or less charging), reason `p1_probe`. If the meter answers within 10 s it works: the controller goes on from there, no 0 W, no relay. Else `p1_stale` as before.
- One probe per silence; a probe is a normal RAM command.
- Diagnostics `p1_profile`: `p1_probe_24h` (`alive`, `stale`) and `reports_on_change_only` (≥ 5 answered probes in 24 h); `stale_24h` counts real outages only. The probes are kept over a restart. Log event `p1_probe` with the result.
- `settings/get` has `p1_reports_on_change_only` for a notice in Instellingen (UI).
- Settings `p1_probe_step` (30 W) and `p1_probe_timeout` (10 s).
### 0.8.227 — Own use between anchors: SOC drift and its correction at full or empty
03-12: after +0.90 and +0.73 kWh, the day of a full charge came out −0.87 kWh. Near the top the BMS sets its SOC right (86 → 100 % with ±0.5 kWh): much of the daily gap was drift of the SOC, not energy lost (OPDRACHT-herstart-standby §3.4).
- The own use is measured between anchors: from the battery becoming full (SOC ≥ max − 1) or empty (SOC ≤ min + 1) to the next anchor of the same kind, at least 24 h later: energy in − energy out − SOC change. The median over the last 5 such periods, from 3 on (`method: anchors`).
- Without enough anchors: the sum over at least 3 consecutive complete days (`method: days`), so most of the drift falls away. Else no estimate (0 W).
- Bounded to 0–60 W; a new value more than 15 W from the previous one moves halfway.
- Energy balance: a day with an anchor is `recalibrated` with the SOC jump (`soc_jump`, before and at the anchor) and is not `suspect`.
- Diagnostics `control.self_use`: `method`, `periods` (start, end, hours, W), `estimate_reason`.
- Test: another system on set 2 is seen on set 2 (the earlier test with live stopping was flaky: ZEPHYR's own rewrites of set 2 kept postponing the second check).

### 0.8.226 — Loose ends: P1 counts over a restart, learned start time, plan check in shadow mode, scan #16/#18
- The P1 quality counts (`stale_24h`, `invalid_24h`) are kept over a restart, with the write counters.
- M7c §9: live with several sets the controller waits as long as the slowest set takes to start: its learned time from standby or awake, else its model's.
- Plan against reality in shadow mode compares the plan with what ZEPHYR's twin did (grid import, export, cost at the quarter's prices, SOC), not with the system that drives the sets. Per day `against_twin`: the quarters compared that way. Cost-log quarters carry `twin`.
- Scan #16: the calibration rest blocks delivering at once; the 10 s delay is for the price block only.
- Scan #18: under export (X, H0) the meter nets the air conditioner with the export: the plan's import, export and cost count that part at the sell price, not as import at the buy price.
- The notice that an own tariff amount no longer counts with a supplier from the table comes once per supplier and field, also over restarts (the diagnostics keep showing it).
- Tests: another system on set 2 stops live; the distributor taking set 2 off is no second controller; a set that refuses to charge is skipped.

### 0.8.225 — M7c: safety with more than one set live
- A set that does not start live (a cold battery): the distributor counts a failed start, blocks the set for 5 min and another set takes over. That set is not seen as a second controller when it never applied the command.
- Start time per set, learned live: from ZEPHYR's command to half the new power, apart from standby (cold) and awake; the model's time until learned. In the distributor diagnostics (`learned_start_s`).
- Scan #12: the controller's limits with several sets leave out a set blocked after a failed start, and for charging the room its own solar takes.
- Scan #14: below the minimum SOC only the sets below it recharge, each with the recharge power.
- Scan #15: charging from the grid (L) straight after export (X) waits the restart pause too: no direct reversal of all sets.
- Diagnostics `control.distributor` also live, per set: `setpoint`, `measured_w`, `flash_24h`, starts and failed starts; `live`.

### 0.8.224 — M7c: live control over more than one set
- Live with 2–6 sets: the distributor of shadow mode shares the total over the sets, now on their measured power. The blocker "live with more than one set comes in M7c" is gone. With one set nothing changes.
- Going live (also after a restart or a reload) the sets that run are taken over as they run: no 0 W to a set that already works.
- *Groep van de sets* empty with more than one set = 16 A (`auto_value` 16 in the settings): the sets together within 16 × 230 V × margin, both ways. Also the planner. While a new set starts, the others cover only what it does not do yet, and never above the group.
- A command left running after a restart (shadow mode) is stopped only when it is ZEPHYR's own last command of that set (scan #17): the last limits per set are kept with the write counters.
- Live off: every set to 0 W (test with two sets).

### 0.8.223 — The set's own use: estimated from the energy balance, in the plan
02-12: the energy balance was 0.7–0.9 kWh off every day, in the same direction on a day of charging and a day of delivering: a constant use of ±30–37 W (the set, the packs, the BMS). The own-use measurement of 29-11 gave exactly 0 everywhere.
- The measurement: a result in which every counter and the packs stayed at 0 is no measurement (`complete: false`, `reason: no_data`) and is not used. Also for the stored one of before. Why 0: the set's power counters count what flows in and out, not what it uses itself, and an hour's use is below the packs' 1 % step.
- Estimate from the energy balance, once a day: per complete day (≥ 92 quarters, also from last month) expected minus measured change; the median over the last 7 valid days as W, bounded to 0–60 W, from 3 days on. A day outside 0–60 W does not count.
- Planner: the own use (a valid measurement, else the estimate, else 0) comes off the battery's energy in every quarter, also while holding.
- Energy balance: `expected_change_kwh` includes the own use, so `suspect` only fires on a real gap; `difference_raw_kwh` and `self_use_kwh` per day.
- Diagnostics `costs.self_use` and `control.self_use` (`estimated_w`, `estimate_days`, `used_w`, `source`); `planner.inputs.battery.self_use_w`.

### 0.8.222 — Appliances: overlapping runs become one
02-12: the dishwasher had runs that started inside an earlier run, the washer seven runs within seven minutes for one wash. Reading the history again from another start found the same run again with a later start.
- A run that overlaps a stored run of the same appliance is merged into it: earliest start, latest end, per minute the higher power, energy at least that of each. Also when a run closes live.
- At startup the stored runs are merged once by the same rule, and saved.
- Reading the recorder history: a run that was already running when the window began is not stored (only a part of it).
- Diagnostics and panel: `merged: n` on a run that took in others.

### 0.8.221 — Restart: the set's standby is taken over, no solar charging on import
02-12: ten of twelve standby flash writes came exactly 5 min after a HA restart; after a restart while charging from the grid ZEPHYR logged `charging_solar` for 30 s while the meter imported.
- Going live (also `resumed` after a restart), ZEPHYR takes each set's reported state over. In standby (smartMode 0, limits 0, no power) and a plan that holds: nothing is sent, no wake-up and no new standby. Standing still in smartMode 1: no command now, standby after the normal 5 min. Running: the controller continues from its power, as before. Without a report yet it waits for the first one instead of sending 0 W.
- Charging that was running when live began is no own solar session: with import on the meter it goes straight to 0 (no minimum on-time, no stop delay). With a surplus it continues as solar charging, counted from then.
- Diagnostics `control.live_start` (per set number `adopted`: standby, idle or active, and `first_command`); the `live` entry in the live history carries `adopted` too.

### 0.8.220 — Planner: grid charging only in the room under the grid limit (netgrens B.6)
- When it plans L, the planner now charges per quarter at most what the expected house use leaves under the grid limit: main fuse × margin per phase (one phase: the whole house; three phases: a third of the house on the sets' phase), and the maximum grid import in W when set. The excluded air conditioner's import counts too.
- So it no longer plans charging the grid guard would cut; it moves the charge to a quieter quarter. Solar charging is not limited.
- The planner's charge and deliver power also follow the fuse group (`group_fuse`), as the controller already did.
- Diagnostics `planner.inputs.battery.grid_limits`: per limit kW and the house share.

### 0.8.219 — Air conditioners: measured use apart from the part the battery may not feed
A tester, 01-12: with `auto` as the blocked mode, air conditioners on `heat` showed 0 W and 0 kWh, and their use landed in *Overig huis*.
- Per meter group ZEPHYR now keeps two quantities: the **measured** use (meter W, counter kWh, in any mode) and the **excluded** part (as before).
- Cost log per quarter: `aircos_kwh` is now the measured use per air conditioner (also with a single one), `aircos_excluded_kwh` the excluded part. Quarters from before this version only have the excluded part: today is marked `today_complete: false`, no estimate afterwards.
- `zephyr/stroom` per air conditioner: `power_w` and `today_kwh` measured, `excluded_w` and `today_excluded_kwh` excluded, `blocked_modes`; a shared meter gives its members the same values with `shared_with`.
- *Overig huis* subtracts the measured consumers, each meter once (a shared meter was counted twice before).

### 0.8.218 — Faster setup: the consumption profile fills in the background
03-12: a setup or reload took about 45 s; the planner waited for 28 days of recorder statistics and for every plug's raw history.
- The first fill of the consumption profile runs in the background. The planner starts on the stored (or standard) profile and plans again once the fill is in.
- A fill that found too little (for example no history of the battery power) is not tried again at every reload: with the same counters, battery, aircos, plugs and excluded load it waits 24 h. Diagnostics `planner.profile_fill`: when, how many hours, and why none (`no_battery_history`, `too_few_hours`, `no_counters`, `no_recorder`).
- Appliance plugs: their history is read in one recorder job without attributes, and only for a plug not read before; the base power is kept over a reload. The profile fill no longer waits for it; it fills once more when a new plug's runs are in.
- Diagnostics `setup`: seconds per setup step (sets, prices, appliances, platforms, costs, planner …) and the total.

### 0.8.217 — Settings: the supplier list shows Eigen tarieven after switching by typing
03-12: at Zonneplan, typing an own amount switched to *Eigen tarieven* (the note said so, and it was saved), but the list kept showing Zonneplan, also after saving.
- The list's value is now also set as a property (`live`), not only with the `selected` attribute: once an option was picked by hand, the browser no longer follows that attribute, so a choice the panel made itself did not show.

### 0.8.216 — Plan: calmer colour style, no stripes (M6)
- Kleurstijl (02-12), dark theme: prices in five steps (very cheap #238B57, cheap #65A982, normal #858B89, dear #D77979, very dear #C74747; two greens and two reds instead of three). Battery activity muted and solid: charge #668EB8, deliver #C18D60, hold #78838C, export #65A69A, empty #41494F; sun #C5AB59, sun to spare #A9A16B.
- No stripes or hatching: hold and empty are solid; hold with the sun to the grid is slate with a thin sea-green edge (now also in the legend when it occurs); forecast price bars are fainter instead of striped; appliance runs solid. A thin edge between the blocks.
- Applies everywhere these colours are used (Blokken, Waarom dit plan, the battery's day chart). Light theme: stripes gone, colours barely changed.

### 0.8.215 — Accu and Plan: colours for SoC and temperature (M6)
- Kleurspecificatie (02-12). SoC percentage: red below 20 %, yellow 20–49 %, green from 50 %; on the set card, every pack, the compact set cards, the SOC spread tile (lowest pack) and the Accu card on Plan.
- SoC bars: one smooth gradient over the whole track (red, red→yellow around 20 %, yellow 35 %, yellow→green around 50 %, green), cut off at the SoC.
- Temperature: blue below 5 °C, green up to 44 °C, orange 45–49 °C, red from 50 °C; for the inverter (tile and set card) and every pack. Decimals between 4 and 5 °C count as cold.
- Tests for `socBand`, `tempBand`, `socFill`.

### 0.8.214 — Write tests measure what MEET-W9 needs; time idle below the minimum power
MEET-W9 (smallest sensible power per model), §4, §6 and §7.1.7.
- Per report during a write test: time since the start, report timestamp, AC to the house and from the grid apart, DC (sum of the packs), SOC, P1, modes and limits. The same report is no longer stored twice.
- The last 10 tests are kept with a summary (`control.live.tests`): reached AC (mean of the last 40 s), deviation, standard deviation, DC, efficiency (delivering AC ÷ DC, charging DC ÷ AC), time to within ±10 W (or ±10 %), P1 before and during. One diagnostics download after the seven steps is enough.
- `idle_small_24h` (diagnostics `control`, panel snapshot): how often, how long and with how much grid import the engine stood still in the last 24 h because the demand was below `min_power`. For the UI chat: the line on the Diagnose page.

### 0.8.213 — Why this plan: the sun
OPDRACHT-waarom-zon (UI chat), addition to 0.8.207.
- `limit: "solar"` with `solar_kwh_later` on a `charge_grid` block: grid charging stops before full because the sun fills the battery later (until the next grid charge, at most a day). Without it the battery seemed to charge "too little".
- Note `solar_day` per local day with a solar forecast, also a small one: `kwh`, `to_battery_kwh`, `to_house_kwh`, `to_grid_kwh`.
- `charge_solar` unchanged.

### 0.8.212 — Own tariffs apart from the supplier
OPDRACHT-eigen-tarieven-apart (UI chat).
- With a supplier from the table only the table's margins count. An own amount counts only in a field the table has no value for (e.g. a feed-in fee not published yet). Before, an own amount entered once stayed in force after switching supplier, unseen.
- With *Eigen tarieven* the own amounts count, as before. They stay in the options either way: switching back makes them count again.
- Existing installations with a supplier and an own amount the table knows: that amount no longer counts. ZEPHYR logs it once per start, and the diagnostics show `own_not_counted`; it does not switch to own tariffs by itself.
- `settings/get`: `tariffs_own_kept: true` (the panel knows this rule applies) and `own_not_counted`.
- The repair for a missing value is unchanged (fields the table does not know that are empty).

### 0.8.211 — Settings: own tariffs apart from the supplier (panel) (M6)
- With `tariffs_own_kept` from the backend (OPDRACHT-eigen-tarieven-apart): with a supplier the fields the table knows always show the table's amount; own amounts stay kept for Eigen tarieven.
- Changing such an amount switches the supplier to Eigen tarieven in the form: fields without an own amount get the supplier's amounts, plus the change; a note says so. Final only with Bewaren en herstarten; Annuleren undoes it. Fields the table does not know (e.g. a missing feed-in fee) keep you at the supplier.
- The table source lines hide after switching away from the saved supplier; the supplier note explains the new rule.
- Without the flag (older backend) nothing changes.

### 0.8.210 — The plan may use the buffer when a cheap refill comes soon
2-12: on an expensive day (3 dec, spread 62 %) the plan stopped at min-SOC + buffer (20 %) while power still cost € 0.65–0.90, and refilled at 03:45 for € 0.38 anyway.
- New setting *Buffer gebruiken bij goedkoop bijladen binnen* (Planner → Plan, default **8 h**, 0 = never, the old behaviour). In a quarter where the grid within that many hours is cheap enough to refill the buffer with a gain (price now > cheapest refill / (η_in × η_out) + wear + € 0.05), the plan may deliver from the buffer. The buffer is still worth more than any charge at the end of the horizon, so the plan refills it before then; using it costs € 0.05 per kWh in the choice.
- Without a cheap moment within the window (several dear days in a row) the buffer stays, as before. The engine is unchanged (it never goes below min-SOC).
- *Waarom dit plan*: note `buffer_used` (`from`, `kwh`, `refill_at`, `buffer_pct`, `min_soc`) instead of `buffer` when the plan uses it. For the UI chat: a sentence for it.
- `tools/backtest_loop.py --buffer` / `--buffer-release`. The tester's week 24–30-11 with 10 % buffer: 2027 € 24.96 → € 24.92 per week, 2026 unchanged (a week with a small spread); on a day like 3 dec ≈ € 0.40.
### 0.8.209 — Accu: cell spread range includes the judged maximum (M6)
- Celspreiding vandaag showed "0–30 mV · Onbalans": the label came from a judged 120 mV earlier today (from before `low_mv`/`high_mv` were kept), while the range did not include it. The judged maximum of today now counts in the range too, so range and label agree ("0–120 mV · Onbalans"). Thresholds unchanged: ≤ 30 mV Goed, ≤ 100 mV Balanceert.

### 0.8.208 — Plan: "Waarom dit plan" per block (M6)
- With the reasons from 0.8.207 (`why` per block, `why_notes`), the card lists every shown block with its colour bar: what (action, time, price) and why in words: what a kWh costs in the battery against what it replaces later and the gain; full at …; earlier is dearer; holding for a dearer moment (with the peak); waiting for cheaper charging; delivering for more than the charge cost; empty from … because of the buffer (with the buffer and the minimum); hold codes `hold_full`, `hold_no_gain`, `hold_calibration`, `hold_export`. "Geen laden uit het net" when it does not pay. Footer: expected power cost of the day with and without the battery.
- Without `why` (older backend) the old lines stay.

### 0.8.207 — Why this plan: a reason per block, notes for the plan
OPDRACHT-waarom-dit-plan (UI chat). The panel makes the sentences; the backend gives codes and numbers. The plan itself does not change.
- New `core/plan_why.py`: follows the energy through the battery first in, first out, so a charge block knows which later quarters it feeds and a delivering block what its energy cost. Energy of before the plan has no known cost.
- Per block `why` (only when there is a reason; indicative blocks only with the price forecast counting in the plan):
  - `charge_grid`: `cost_in_battery` (price / (η_in × η_out) + wear), `value_later`, `later_from` / `later_to`, `peak`, `gain`, `limit` (`full` / `enough`), `soc_end`;
  - `charge_solar` (hold with ≥ 0.1 kWh sun into the battery): `soc_end`, `limit`;
  - `hold_for_later`: `value_later`, `later_from`, `peak`; `hold_wait_cheaper`: `wait_for`; `hold_empty`; `hold_full`; `hold_calibration`; **new** `hold_no_gain` (not full, nothing later pays more, e.g. a flat price) and `hold_export` (H0, `value_later` = export price);
  - `deliver` / `export`: `cost_in_battery`, `value_later`.
- `why_notes` next to `blocks` (plan response, plan view, diagnostics): `limit_full`, `earlier_dearer`, `buffer`, `no_grid_charge` (`best_gain` per kWh), `day_saving` per local day (known prices only).
- For the UI chat: the codes `hold_no_gain` and `hold_export` were not in the order.
### 0.8.206 — Stroom: one line per flow in the Huis box (M6)
- The Huis box lists every flow on its own line, source → destination: "Accu → huis 652 W", "Accu → net 17 W" (02-12), for all seven combinations (zon → huis/accu/net, accu → huis/net, net → huis/accu). Flows under 10 W stay hidden, as before.

### 0.8.205 — Plan: solar per day in the day cards (M6)
- The Vandaag and Morgen cards above the price chart show the solar of the day: "zon vandaag 4,5 kWh · nog 3,1 kWh" (past quarters as recorded, the rest from the forecast; "nog" while solar is still to come) and "zon verwacht 4,5 kWh" for tomorrow. Hidden without solar data. Summed in the panel from the plan quarters (`sunTotals`); no backend change.

### 0.8.204 — Order of the modes (M6)
- The mode list (select entity and panel) is now: Standby, Dynamische Forecasting, Snel opladen, Snel ontladen, Nul op de meter (02-12). Dynamische Forecasting only with a price sensor, as before.
- `core/engine.py` `mode_options` holds the order for both; tests.

### 0.8.203 — Stroom and Accu: small points; setting texts reviewed (M6)
- Stroom: floor boxes with more than two consumers list them from high to low use. The order is kept for 5 minutes (or until the consumers change), so the lines do not jump. Up to two consumers: the order from the settings.
- Stroom: the Huis box only shows energy flows; the line "waarvan overig" is gone.
- Accu: the summary tile is now **Celspreiding vandaag**: lowest–highest cell difference today over all packs (`low_mv`/`high_mv` from 0.8.202 plus the live values), with the label only from a judged moment. "In het kort" is gone.
- Accu: the set card shows phase · packs · capacity, without model and serial.
- Settings: i-texts of minimum and maximum charge level, calibration, price forecast and import counters as reviewed (02-12).
- Tests for `rankDevices` and the cell spread.

### 0.8.202 — Cell spread today (backend)
OPDRACHT-celspreiding-vandaag (UI chat, panel in 0.8.201).
- Per battery per day, next to `max_mv` (judged moments only, unchanged), `low_mv` and `high_mv`: the smallest and largest cell difference of every reading that day, judged or not. Saved when either changes (the existing save delay).
- `history` in `zephyr/sets` carries both per day; `null` on a day without a reading and on days stored before this version (no new store rule).
- Thresholds (30 / 100 mV) and the judging moment unchanged; no serial numbers to the panel (B18).

### 0.8.200 — Own sidebar icon (M6)
- The sidebar shows the ZEPHYR logo (wind with lightning) instead of `mdi:home-lightning-bolt`: `zephyr-icons.js` registers the custom icon set `zephyr` with the icon `zephyr:logo`, loaded on every page via `add_extra_js_url`.
- Monochrome like the other sidebar icons: HA colours it grey in rest and in the primary colour when the panel is open.
- Tests: icon file shipped, sidebar icon `zephyr:logo`, extra JS URL with version.

### 0.8.199 — Hotfix: setup failed on newer Home Assistant (same set elsewhere, 0.8.190)
- Newer HA versions allow device identifiers with three parts (domain, id, config entry). The check for the same set in another integration unpacked them as pairs and stopped the setup with `too many values to unpack`. Identifiers are now read part by part.
- `DeviceEntry.config_entries` is deprecated (a device belongs to one config entry): `config_entry_id` is used when there.
- The check can no longer stop the setup: an error is logged and the check is skipped.
- Test with a three-part identifier and `config_entry_id`.

### 0.8.198 — Shadow twin: start time per model
From the 24-hour shadow test of the distributor (OPDRACHT-M7b, REF-zendure-catalogus §1a).
- The twin took 2.5 s from standby to power for every set. Measured: SolarFlow 800 Plus 2.5–6 s, median ≈ 4.7 s (a tester, 30 starts); 2400 Pro 9–11 s from 0 W with the relay open. The device table now has a start time per measured model (800 Plus 5 s, 2400 Pro 10 s); other models keep the setting (2.5 s).
- In shadow mode the twin and the controller's settle time use it (the controller waits for the slowest model). Live is unchanged: there the controller waits until the set reaches the command.
- Shadow-twin scenario now with a 10 s start for its 2400 Pro, live and shadow alike.

### 0.8.197 — The plan knows the calibration rest; the engine's thresholds measured
RAPPORT-scan-kapiteins #9 and #7.
- **#9:** during the calibration rest at 100 % (at most 2 h) the engine delivers nothing, but the plan counted on N/X (full at 16:00, evening peak at 17:00). The quarters that start inside the rest now forbid N and X in the plan (`PlannerSettings.no_deliver_slots`); a new plan is made when the rest begins and ends. The plan's cost shows what the rest costs.
- **#7:** new `core/battery_model.py`: the engine's thresholds (solar start power, minimum power) in the planner's terms, as the share of a quarter's mean surplus or demand that is stored or delivered. Measured in the closed loop on the tester's week 24–30-11: neutral (2026 € 23.26 → € 23.26, 2027 € 24.91 → € 24.92 per week; SOC gap not smaller). The model gap left (≈ € 0.5 a week in 2027) is zero-meter tracking: the loop imports and exports some 2 kWh a week more than the model (≈ 13 W each way). So the live planner does not use it; `tools/backtest_loop.py --thresholds` measures it on other data (a tester's slow meter next).
- Tests: plan without N/X in the rest, rest slots from the calibration, thresholds in the planner step.

### 0.8.196 — H0: the planner chooses to export solar, the engine only carries it out
RAPPORT-scan-kapiteins #8, the tester's choice (option 1): one captain.
- New plan action **H0** (*Vasthouden, zon naar het net*): hold, and the solar surplus goes to the grid instead of into the battery. The planner weighs H and H0 per quarter over the whole horizon; only offered with a solar surplus at a positive export price. Counts as H for the switching costs.
- The engine's own value check under H is gone (`solar_value`, `_solar_not_worth`, the priced reason text). Under H solar is always stored; under H0 never. Reason `plan_hold_export`.
- Before, the engine judged under H against the plan's next delivering price only, while the plan counted on the solar being stored: SOC and cost of the plan were off whenever it exported.
- Plan sensor state `hold_export`; panel: type, swatch (hold stripes in the export colour) and texts. Plan against execution: H0 executed by `plan_hold_export`, `plan_hold`, `idle_small`.
- Closed-loop backtest, 24–30-11 (loop cost per week): 2026 with net metering € 23.95 → € 23.26 (−€ 0.69); 2027 € 24.98 → € 24.91 (−€ 0.07). In 2026 the plan flips between H and H0 on near ties, so model and loop take different paths (max SOC gap 22 %-points on one day, at a lower loop cost that day); fewer charge starts, a few more standby writes (≤ 7 a day).

### 0.8.195 — Plan against execution per quarter
RAPPORT-scan-kapiteins #10 (B38).
- Plan against reality compared energy and cost only; "L asked, but full" or "X asked, but paused" was not visible. The control now adds every step's seconds to the quarter by the plan's action and the engine's reason (new `core/plan_execution.py`).
- Cost log per quarter: `plan_action`, `plan_seconds`, `plan_reasons` (top 3, seconds) and `plan_other_s` (seconds the engine did something else than the action asks). In shadow mode: what ZEPHYR would have done.
- `zephyr/plan_check` and the diagnostics: per day and in the summary `actions`: per action the quarters, those not executed (the engine did something else half the time or more) and why (seconds per reason). Also for days without a day-ahead plan.
- Executing reasons: L `plan_charge`; X `plan_export`; N zero on the meter (`delivering`, `charging_solar`, `charging_solar_skipped`, `idle_small`, `switching`); H `plan_hold`, `charging_solar`, `charging_solar_skipped`, `idle_small`.
- For the UI chat: `actions` in Plan → Plan tegenover werkelijkheid.

### 0.8.194 — The plan goes along with a reload
RAPPORT-scan-kapiteins #11.
- A reload (a setting, a set added) handed the engine over but not the plan. Until the new planner had its first plan (5 s and the calculation, sometimes a history fill), the engine had no plan: grid charging (L) stopped after 10 s, then a relay switch and 2 minutes pause, zero on the meter meanwhile.
- The hand-over now carries the last plan; the new setup uses it until its own plan is there, at most 15 minutes. Also the value check for solar under H uses it.
- Test: reload during L with a late first plan, L goes on; not longer than 15 minutes on the old plan (fails on the old code).

### 0.8.193 — Panel slow again: live switch no longer written at every P1 reading
Regression of 0.8.189 (scan #5), found by every tab of the panel opened slower.
- The blocker said *… 42 s geleden*. The blockers are a state attribute of `switch.zephyr_control`, so while another system drove a set in shadow mode the switch state changed at every P1 reading: a recorder write and a state event to every open HA screen each second. Now the text has no seconds: *Set 1 wordt nog door een ander systeem gestuurd. Zet dat eerst uit; live kan 5 minuten nadat het stopte.*
- The device registry (scan #6) is looked at when going live, every 10 minutes and when a device changes, no longer at every state write of the switch.
- Test: the switch state is not written again while the blocker lasts.

### 0.8.192 — Same set in another integration: no repair in shadow mode, live waits
Follow-up of 0.8.190 (scan #6), after shadow mode is meant to run next to another system.
- **Shadow mode:** no repair any more, only `sets_elsewhere` in the diagnostics.
- **Live** is refused while it lasts: *Set 1 zit ook in zendure_ha. Haal de set daar weg of zet die integratie uit; daarna kan live.* Also the resume after a restart waits.
- **Repair** only when it turns up while ZEPHYR is live (checked every 10 minutes).
- A disabled device, or a device of a disabled integration, no longer counts: switching the other integration off is enough.

### 0.8.191 — Plan: calmer price colours, three steps
2-12 (palette option 4).
- The price bars use three greens (#A4B8AC, #65A982, #238B57) and three reds (#B99A9A, #D77979, #C74747) instead of a continuous, saturated gradient; the red no longer glares on a dark screen.
- Unchanged: measured per day against its mean, colour from 10 % below or above; the step goes from that limit to the day's cheapest or dearest price (thirds). Grey in between follows the theme.
- Tests: `bandColor` per step.
### 0.8.190 — Repair when a set is also in another integration
RAPPORT-scan-kapiteins #6.
- A device of another integration (the fork, the official Zendure integration, a proxy) with the serial number of one of ZEPHYR's sets is a second writer, also in shadow mode, where the checks of #3-#5 do not look. Found in HA's device registry, by serial number, identifier or device name; at setup and every 10 minutes.
- Repair *Een set van ZEPHYR zit ook in een andere integratie*, naming the set number and the other integration's domain; it goes away by itself when the device is gone. No serial number in the text or the diagnostics (B18).
- Diagnostics: `sets_elsewhere` ([{set, integration}]).
- Not seen: the same set in a second HA. While live the second-controller check catches that, in shadow mode the blocker of #5.
- Tests: repair and gone again, `serial_number` field, own devices not counted, removed at unload.

### 0.8.189 — Live waits while another system still drives a set
RAPPORT-scan-kapiteins #5 (a tester with several sets).
- In shadow mode ZEPHYR writes nothing, so limits of a set that change (more than 20 W, new report) belong to another system: Gielz, a proxy, an automation or the Zendure app. Not counted: the set calibrating, in bypass or with a fault, and the first minute after a write of ZEPHYR itself (leaving live, a write test).
- Live is refused until such a change is 5 minutes old: *Set 1 werd 42 s geleden nog door een ander systeem gestuurd. Zet dat eerst uit; live kan 5 minuten nadat het stopte.* Before, live started and only stopped after two clashes. The resume after a restart waits the same way.
- Log event `foreign_in_shadow` (set, limits before and after), once per 5 minutes per set.
- Tests: live refused and possible after 5 quiet minutes; ZEPHYR's own 0 W when leaving live does not count.

### 0.8.188 — Repair when a set keeps falling back from ZEPHYR's control
RAPPORT-scan-kapiteins #4, PLAN-M4b §2.7.
- A set that falls back to `smartMode` 0 while ZEPHYR controls it in RAM was only counted. From 4 fall-backs within an hour: repair *Set n valt steeds terug uit de sturing van ZEPHYR* (cause: restart, the Zendure app or another system). It goes away after an hour without a fall-back. Live stays on: ZEPHYR writes its command again, as before.
- Counted once per fall-back, no longer once per report until ZEPHYR wrote again. The counter is cleaned after 24 h (it grew before). Diagnostics: `smartmode_reverted_1h` next to `_24h`.
- Diagnose → Gebeurtenissen: *Set 1: 4× in een uur teruggevallen op eigen sturing*, label *Let op*.
- Not done: `acMode` as a second signal. The set may change it itself (full, empty); first look at it in diagnostics.
- Tests: repair at 4 and gone after an hour, event, panel text.

### 0.8.187 — Second controller also seen after a write without limits
RAPPORT-scan-kapiteins #3.
- The check of the reported limits used the last write. After a write without limits (`gridReverse`, SOC limits) it had nothing to compare, so another system could drive the set unseen until ZEPHYR sent power again (for instance in standby at night).
- The writer now keeps the last command **with** limits (power or standby) apart, with its time; the reports are checked against that. The `smartMode` check stays on the last write.
- `foreign_report` events carry `last_write` (which properties the last write had).
- Test: another system after a `gridReverse` write stops live.

### 0.8.186 — Plan: price bars in colour, cheap to dear
2-12, mock approved.
- Each price bar is measured against the mean of its own day: **green** from 10 % below, **red** from 10 % above, grey in between; deeper towards the day's cheapest or dearest price. A flat day stays grey; with *48 uur* each day is measured apart (over all its quarters).
- The bars of *nu* and the pointed quarter keep their own colour; past quarters stay dimmed and forecast quarters striped (in their colour).
- Legend: *Prijs: goedkoop · normaal · duur* with three swatches.
- Tests: `priceBands`, `bandColor`.

### 0.8.185 — Curtailing: one captain for the inverter
RAPPORT-scan-kapiteins #2.
- **Shadow mode writes nothing to the inverter** (number and switch). The panel view carries `writing` and `wanted` (the % ZEPHYR would set), for the UI to show *zou nu afknijpen naar 45 %*.
- New setting *Ook afknijpen in schaduwmodus* (Planner → Afknijpen, default off), for who lets another system drive the battery and ZEPHYR only the inverter.
- **Let go outside a negative price:** ZEPHYR only sets its own limit back to 100 %, then leaves the inverter alone. Before, it wrote 100 % every 10 s and overruled any other limit. Once after a start it syncs the inverter to its wish (its own limit of before the restart is unknown).
- **Switch only on a turn of the price**, no longer every quarter: turned off by hand during a negative price, it stays off. Its own switch is still turned off again when the price turns, also in shadow mode.
- Diagnostics: `in_shadow`, `may_write`, `wanted`.
- Tests: shadow writes nothing, another limit stays after letting go, switch not turned on again, own switch undone in shadow mode.

### 0.8.184 — Live only with one set (until M7c)
RAPPORT-scan-kapiteins #1.
- Live control is refused with more than one set: live gave the whole setpoint to set 1 while the planner counted the power and capacity of all sets. Blocker *Live met meer dan één set komt later (M7c)*; shadow mode keeps working with all sets.
- A set added while live: the reload already sends the old set 0 W; ZEPHYR stays in shadow mode, and the resume after a restart stays blocked with the reason (*Live niet hervat* after 10 min).
- Tests: live refused with two sets, second set while live goes back to shadow, panel text.

### 0.8.183 — Panel: a set maximum changed by another system in Gebeurtenissen
OPDRACHT-setgrens-gebeurtenis-diagnose §2, on 0.8.175.
- Diagnose → Gebeurtenissen: *Schuur links: max laden 1.000 → 800 W (niet door ZEPHYR)*, with both directions *max laden 1.000 → 800, leveren 800 → 600 W*; to 0 W *(geblokkeerd, niet door ZEPHYR)*. Label *Let op*.
- Tests: the texts and the label.
### 0.8.182 — Panel: appliance runs, base load and relay switches per day
OPDRACHT-ui-zonneladen-apparaten §1–§3 (mock approved), on 0.8.174.
- **Diagnose → Apparaatprofielen:** per appliance the last runs (5, then *alle n runs*): start, duration, kWh, peak and *telt mee* / *telt niet* with the reason (too little energy; no heating element ≥ 1 000 W); *Basis van de stekker: 8 W*; an i at dishwasher, washer and dryer explaining what counts as a run.
- **Base load:** *Dit apparaat draait altijd; het zit al in het basisverbruik.* in Apparaatprofielen and under the appliance in Instellingen → Apparaten. (Kind *other* never had a plan button.)
- **Schrijfacties:** per set *Relais per dag* for the last 7 days: Start, Stop, Richting, Standby, Set zelf and the set's own total; a day with a difference above 2 gets a red ! and an orange line.
- Tests: causes and texts in both languages.
### 0.8.181 — Panel: tariffs with a fixed or variable contract
On 0.8.179 (V18).
- With *Vast of variabel contract* the margins on the market price (*Inkoopvergoeding*, *Opslag teruglevering*, *… binnen saldering*) are hidden: they do not apply. They follow the choice at once, before saving.
- The note above Tarieven says what to fill in: the amounts per kWh from the tariff sheet incl. VAT; energy tax, VAT and net metering come from the tariff table, the market price does not count. (It said the supplier's table amounts apply.)

### 0.8.180 — Panel: grid guard only with more than one set; clearer texts
1-12, on the grid guard of 0.8.177/0.8.178.
- **One set:** *Hoofdzekering*, *Marge op de zekering* and *Stroom/Spanning per fase* hidden (unless something is filled in); the guard keeps working with the defaults (35 A or 25 A × 90 %). *Maximale netafname* stays for everyone.
- **Maximale netafname:** below it *Aanbevolen met een laadpaal of warmtepomp* (blue when a charge point is known). The explanation now says what it does: only while charging from the grid, ZEPHYR only lowers its own charging, the main fuse is always guarded and the lowest limit counts, and with a capacity tariff it keeps the battery from raising the peak but does not lower it. Same in the HA field description.
- **Hoofdzekering** and **Marge**: the explanation says it only applies while charging from the grid.
- **Fix:** under an empty *Hoofdzekering* it said *Automatisch: 35 W, zoals de set meldt*; now *Automatisch: 35 A, de gangbare zekering bij 1 fase* (or *25 A per fase* with three phases).
- Tests: which fields count as the grid guard.
### 0.8.179 — Tariff core 0.10.0 and a fixed or variable contract
VERZOEK-zephyr-kern-0.10-vast-contract (prices chat).
- **Core 0.10.0** of energieprijzen-nl-be vendored (was 0.7.0), with the current table (33 NL suppliers) and the published test vectors, including the fixed-contract vectors. New in the core: a cap on the solar bonus (`solar_bonus_max`, e.g. Budget Thuis from 2027), the fixed contract and `min_core`.
- **A table that needs a newer core** is no longer used silently: a repair says so ("calculation core x.y.z"), ZEPHYR keeps the last good table, the repair goes once a table fits again.
- **Supplier without a published import margin** (14 in the table): a repair asks for the import margin, as for a missing export margin.
- **Fixed or variable contract** next to the suppliers: supply rate, off-peak rate (optional), feed-in compensation and export costs per kWh, entered as on the tariff sheet (incl. VAT; the feed-in as received). Energy tax, VAT and net metering come from the table, so the end of net metering and the tax of 2027 apply by themselves. Off-peak: weekdays 23:00–07:00 (or 21:00–07:00) and the whole weekend. The planner plans on the all-in prices; there is no solar bonus.
- The supplier list keeps coming from the table.

### 0.8.178 — Main fuse by the connection; circuit of the sets only with several sets
- *Main fuse* empty = by the connection: 35 A on one phase, 25 A on three (the usual 1 × 35 A and 3 × 25 A in the Netherlands; was a fixed 25 A). Filled in wins. `zephyr/settings/get` gives the automatic value as `auto_value`.
- *Circuit of the sets* only shows with more than one set (or once it is filled in).

### 0.8.177 — Grid guard: stay below the main fuse while charging from the grid
OPDRACHT-max-vermogen-en-netgrens part B (a tester on 1 × 35 A already peaks at 8.5–9 kW; 2.4 kW grid charging on top could overload the main fuse).
- While charging from the grid (plan L, fast charging) ZEPHYR watches the current per phase. Above *main fuse × margin* (default 25 A × 90 %) for 5 s, charging goes down by the excess (× voltage) + 200 W; after 60 s below 85 % it goes back up by 200 W every 10 s. The reason keeps its code and gets `grid_limit` (A).
- Current per phase: a current sensor (new, optional, e.g. *Stroom fase 1* of the HomeWizard P1), else power ÷ the measured voltage (new, optional), else ÷ 230 V. One phase: the P1 total. Three phases without readings per phase: only the import limit below.
- *Maximum grid import* (W, optional, B25): the same guard on the total import.
- *Circuit of the sets* (A, optional, e.g. 16): the sets together charge and deliver at most circuit × 230 V × margin.
- Settings under Sources → Meter, the limits live (no reload); also in the options screen. Diagnostics `control.grid_guard`: limit, cap now, interventions and highest phase current per day, number of current/voltage sensors.
- Not yet: the planner taking the room under the limit into account (step 2).

### 0.8.176 — Tariffs: markup within saldering hidden once saldering has ended
Follow-up of OPDRACHT-ui-tarieven-tabel.
- `settings/get` sends `saldering_until` (as `zephyr/savings`): the end date while it is still ahead, `null` once it has ended.
- The panel hides *Opslag teruglevering binnen saldering* when it is `null` (from 1-1-2027). An older backend sends nothing: the field stays.
- Tests: the value in `settings/get`; when the panel hides the field.
### 0.8.175 — A set maximum changed by another system in Diagnose → Events
OPDRACHT-setgrens-gebeurtenis-diagnose.
- `zephyr/events` lists the `max_limit` events of every set next to the log's events, newest first, at most 100: `{"time", "kind": "max_limit", "set": n, "charge": [old, new] | null, "deliver": [old, new] | null}`. The time is the wall time of the change (UTC with offset, as the other events), also after a restart (shadow store).

### 0.8.174 — Appliance runs and relay switches per cause for the panel
OPDRACHT-apparaten-relais-naar-paneel.
- `zephyr/appliances`: per appliance the last 20 runs (`start`, `minutes`, `kwh`, `peak_w`, `counted`, `reason`; no profile) and `base_w`, as in the diagnostics.
- `zephyr/events`: per set `days`, the counters' day totals of the last 7 days (oldest first) with `relay`, `relay_commanded`, `relay_by_cause` and `relay_mismatch`.
- Reason `charging_solar_skipped` under H with the value check: the text now names the prices ("exporting pays € 0.45 now, stored it is worth € 0.45 later"). Without a later delivering block the text stays as it was.

### 0.8.173 — Panel: max power per set and in total
OPDRACHT-ui-setgrenzen (mock approved; 1-12: for now only with more than one set). Uses `power_limits` / `limit_previous` (0.8.165) and `auto_value` / `auto_parts` (0.8.169).
- **Sets:** with two or more sets a line *Samen: Laden max 2.400 W · Leveren max 2.400 W* above the set cards, and in the opened set *Laden max 800 W (model: 1.000 W)* with an i (the set reports this itself, probably the Zendure app or another system) and for 24 h *laden gewijzigd om 14:32 (was 1.000 W)*.
- **0 W:** an orange line *Laden geblokkeerd (0 W)* on the card and in the opened set, also with one set.
- **Settings → Accu en grenzen:** *Max laadvermogen / Max leververmogen (totaal)* with *automatisch* when empty and below it *Automatisch: 2.400 W (3 × 800 W, zoals de sets melden)*; a yellow line when the own value is above it. With one set hidden, unless a value is set.
- Tests: total of the online sets, the 24-hour change, the texts.
### 0.8.172 — Panel: Laden uit zon in Bronnen → Zon
OPDRACHT-zonneladen-instelbaar §2 (mock approved; 1-12: in Bronnen → Zon). Uses the fields of 0.8.170.
- The four thresholds (Startdrempel W, Startvenster s, Stopvertraging s, Minimale aan-tijd min) together in a box *Laden uit zon* under the solar fields, with the explanation from the opdracht; per field a short help and behind the i the default and what 0 does. Saved at once, no restart.
- Orange hint when the start threshold is between 0 and the minimum power (`min_power` from `settings/get`, 100 W if absent).
- Shorter field labels inside the box (NL/EN).
- Tests: the hint, the box keys, the texts.

### 0.8.171 — Appliance profiles from real runs
OPDRACHT-zonneladen-airco-relais-apparaten §4. Learned profiles were far too low: a dishwasher 0.06 kWh per run, a washing machine 0.078 kWh.
- **Run detection per plug:** a run is above the plug's base + 5 W (base = 10th percentile over the last day, with at least 6 h of history, at most 50 W). A boiling-water tap on the same plug that keeps its water hot no longer stretches a run endlessly; its 1-minute pulses stay out (shorter than 10 min).
- **Per kind:** a run of a dishwasher, washing machine or condenser dryer counts only with a heating element (≥ 1 000 W for ≥ 3 min) and a minimum energy (dishwasher 0.3, washer 0.15, condenser dryer 0.8, heat-pump dryer 0.3 kWh; a heat-pump dryer needs no element). Other runs are kept with `counted: false` and a reason (`too_small`, `no_heating`). Runs stored earlier are judged again.
- **Profile:** energy = the median kWh per run, duration = the median duration, shape from the run closest to that energy. Was the median per minute, which lost the heating peaks that fall at a different minute per programme.
- **Base load:** an appliance of kind *other* that is always on and had no run in 7 days gets `base_load: true` (panel notice: it is part of the base use).
- Diagnostics per appliance: the last 20 runs (`start`, `minutes`, `kwh`, `peak_w`, `counted`, `reason`), `base_w`, `base_load`. Panel data: `runs_seen` counts the counted runs, `runs_ignored` the others.

### 0.8.170 — Thresholds for charging from solar adjustable
OPDRACHT-zonneladen-instelbaar (backend; the panel shows the fields from the schema).
- Four settings under Sources → Solar (after the solar sources; 1-12), live without a reload, also in the options screen: start threshold (W, default 250), start window (s, 30), stop delay (s, 30), minimum on-time (min, 5). 0 switches the threshold off.
- `zephyr/settings/get` also gives `min_power` (W), for the hint below the thresholds.
- The values are in the diagnostics (`control.settings`).

### 0.8.169 — Max charging and delivering power (total) adjustable
OPDRACHT-max-vermogen-en-netgrens part A (question of a tester with 3 × SF 800 Plus on 1 × 35 A).
- Two settings under Battery: *Max charging power (total)* and *Max delivering power (total)*, in W. Empty = automatic, the sum of what the sets report. Live, without a reload; also as number entities (0 = automatic), so an automation can change them.
- One meaning: a **total**. The controller and the distributor work within it, the planner plans with it; each set keeps its own reported maximum. Before, the (never set) setting was a limit per set in the controller and a total in the planner.
- A set that reports a maximum of 0 W now counts as 0 for the planner (was: 2400 W).
- `zephyr/settings/get`: per field `auto_value` and `auto_parts` (e.g. `[800, 800, 800]`), for the panel (OPDRACHT-ui-setgrenzen).

### 0.8.168 — The planner charges at most the set's charge power, solar and grid together
From the closed-loop backtest (BACKTEST-2, 24–30-11).
- `planner.step`: the solar surplus going into the battery and the extra charging from the grid (L) together stay within the charge power. Before, in L with solar the model charged the surplus **plus** the full 2.4 kW from the grid, and a surplus above 2.4 kW went in completely; it overestimated the charging (up to 18 percentage points SOC in a day).
- Simulator: the set's efficiency is 0.93 per direction (was 0.92), as measured on the 2400 AC (24–30-11 0.933; round trip since 8-10 ≈ 86 %). The planner's 0.93 was right.
- Backtest 24–30-11 after this change: the loop costs +€0.06 (2026) and +€0.51 (2027) a week more than the model (was +€0.41 and +€0.80).

### 0.8.167 — Closed-loop backtest straight from a Home Assistant export (tools only)
- `tools/backtest_loop.py` builds the quarters from the second data itself when the export has the solar power (`--history` with `--solar-entity`): no hourly files needed. House = P1 + solar − battery.
- `--soc-entity`: model and loop start from the measured SOC. `--min-soc` / `--max-soc`.
- `tools/backtest.py` `simulate`: optional start energy.

### 0.8.166 — Closed-loop backtest (tools only)
OPDRACHT-backtest-gesloten-lus, step 1–2. No change to the integration itself.
- `tools/backtest_loop.py`: the planner's plans (same strategy as `tools/backtest.py`, replanned every quarter from the set's SOC) carried out per second by the real engine on a simulated set, next to the planner model. Per day a table (cost model/loop, Δ, maximum SOC gap, solar not stored, demand not served, seconds `plan_charge_wait` / `charging_solar_skipped`, charge starts, flash) and optionally a CSV per quarter. Second data from a Home Assistant history CSV (`--history`), or the quarter values as constant power (said in the output: then without cloud peaks).
- `sim`: `plan_action` / `solar_value` to the engine, a fast mode without a trace (`record=False`, `tally`), efficiency per power (`efficiency_curve`, off by default), the report template read once. `sim/history.py` shared with `tools/replay_opname.py`.
- `tools/backtest.py`: `tariff_rules()` and a per-quarter hook in `simulate`, shared with the loop.
- About 11 s per simulated day.

### 0.8.165 — A set's maximum power changed by another system is reported
OPDRACHT-setgrenzen-melding. The three SolarFlow 800 Plus of a tester report 800 W maximum charging (the model can do 1000 W): something else set it lower. ZEPHYR uses the reported maximum as its limit, so a change by another system changed ZEPHYR's behaviour unnoticed.
- `chargeMaxLimit` is now on the never-write list too (`inverseMaxPower` already was): a change always comes from someone else.
- A change of `chargeMaxLimit` or `inverseMaxPower` gives an event `max_limit` per set (`{"charge": [old, new]}` and/or `deliver`), a log line `max_limit` and a new plan. The first read after the start is no change; the last value is kept over a restart, so a change during the restart is seen.
- Per set in `zephyr/sets` and the diagnostics: `power_limits` (reported next to the model's maximum), `limit_changed_at` and `limit_previous` (the value before the last change). A lower maximum is information only.
- A set that reports a maximum charging power of 0 W gets a repair (it cannot charge); it disappears once the value is back above 0.

### 0.8.164 — Shadow data also saved when Home Assistant restarts
OPDRACHT-M7b-overname-historie, check of 0.8.163 (tester with 3 sets): a restart of Home Assistant (an update) does not unload the integration, so the save at unload did not happen and up to 15 minutes of per-set history were lost.
- A delayed save is always pending; Home Assistant writes it with a fresh snapshot when it stops. The save every 15 minutes and at unload stay.

### 0.8.163 — The plan's grid import and cost include the air conditioner
OPDRACHT-zonneladen-airco-relais-apparaten §2. The excluded load (B41, the air conditioner while heating) was left out of the plan's grid figures: `plan_check` import was 2–3 kWh a day too low.
- `grid_kw` per quarter, `expected_cost`, `plan_cost` and the day-ahead expectations (`ahead_import_kwh`, `ahead_cost`) now include the part of the excluded load that comes from the grid (what the solar leaves after the rest of the house). In a delivering quarter the battery still covers only the rest of the house.
- The plan's decisions do not change: that load costs the same with every action (test).

### 0.8.162 — Charging from solar starts and stops calmly; own starts count as relay switches
OPDRACHT-zonneladen-airco-relais-apparaten §1 and §3, from the diagnostics of 1-12 (cloudy day, 100–200 W surplus: 14–15 charge starts a day, 41 relay switches, ~100 Wh stored).
- **Start on a lasting surplus:** charging from solar starts only when the surplus averages ≥ 250 W over 30 s (`solar_start_power`, `solar_start_window`). Not for a set that already charges (another controller, shadow mode).
- **Stop on a lasting import:** a short dip lowers charging to the minimum (100 W) instead of 0; it stops after 30 s of import > 50 W on the meter (`solar_stop_delay`). Not for a real demand (≥ 250 W, a kettle): that stops at once as before.
- **Minimum on-time 5 min** after a start (`solar_min_on`), at least at the minimum; full, a plan change or a lost P1 still stop it.
- **Value check under H (Dynamic Forecasting):** solar is only stored when the export price now is lower than the price of the plan's next delivering quarter × η_in × η_out; without a delivering quarter it is exported. Not in *Zero on the meter*: storing solar is the point there.
- New reason `charging_solar_skipped` (surplus; under H also `sell` and `value_later`), NL + EN.
- **Relay count:** `relay_commanded` now counts every own command that takes a set from idle to charging or delivering, back to idle (0 W or standby) or to the other direction, not only `acMode` swaps. Per day `relay_by_cause` (start, stop, direction, standby, and `set`: what the set did on its own). A takeover counts nothing.
- Simulation: the meter value moves ±1 W between reports, as a real one does (a perfectly steady value looked like a meter that is too slow).

### 0.8.161 — Distributor takes over the real state; shadow data survives reloads and restarts
OPDRACHT-M7b-overname-historie, from the diagnostics of the tester with 3 × SF 800 Plus (shadow mode next to another controller).
- **Takeover (SPEC §7.2):** when the distributor starts (HA start, reload, mode change), the sets that really run (|P| ≥ 50 W) become the active ones, in their own direction, without a start-up. Sets that stand still get no command and no standby write. A swap follows the normal rules afterwards (≥ 5 SOC points, minimum on-time from the takeover). Before, it started from the SOC ranking and would have swapped sets for nothing (seen: set 1 instead of the running set 2, 4 points apart).
- **Shadow mode follows the other controller:** when it switches sets, the distributor follows (`followed`); ZEPHYR's own swaps are only counted (`would_swap`, with the SOCs), so the twins and the real sets stay comparable. When removing a set, the ones the other controller runs stay.
- Diagnostics `control.distributor.takeover` (sets, power, how long ago) and `would_swap`.
- **Shadow data kept:** per-set history, events and offline episodes, the grid rows and the distributor's numbers are saved every 15 minutes and at unload, and read back at the start (rows older than 24 h dropped). Before, an update or reload started the 24 h again.

### 0.8.160 — Air conditioners that share a meter count once (multi-split)
OPDRACHT-airco-gedeelde-meter (1-12; seen at a tester with 4 air conditioners on 2 Shelly's).
- Air conditioners with the **same counter** form one meter group: one load with the power and voltage meter (of the first air conditioner) and one stored power factor. Before, each air conditioner got its own load, so a shared meter counted twice: the battery delivered too little, and the cost log, the savings and the planner's air-conditioner profile counted the use twice.
- The group runs excluded while **at least one** of its indoor units runs in a blocked mode (default `heat`); heat on one and cool on the other counts as blocked. Start = the first that runs blocked, stop = the last.
- Planner: each counter once in `excluded_entity` (order kept). With a doubled counter the stored profiles are filled again once (they were doubled).
- Panel data: `shared_with` per air conditioner (Nu → excluded items, Stroom, Instellingen → Correcties) and `meter_warning` (`power_differs`: same counter, another power meter, the first is used; `power_shared`: same power meter, another counter, it counts twice). Per air conditioner the power and kWh of a shared meter are those of the whole meter: do not add them up. The texts follow from the UI chat.
- Diagnostics: `shares_meter_with` (numbers) and `meter_warning` per air conditioner.
- One air conditioner with its own meter works exactly as before.
### 0.8.159 — Panel: solar forecast text (today or tomorrow)
1-12: *"Weet je zeker dat Solcast (morgen) nodig is?"* No: ZEPHYR reads the sibling day itself (`solar_entities`), so *Forecast today* works as well as *tomorrow*. The help said *Solcast (morgen)*; now *Voorspelling vandaag of morgen (ZEPHYR leest beide dagen)*, and the longer text warns against *Resterend vandaag* (no half-hour detail).

### 0.8.158 — Grid target in Bronnen → Meter (panel)
OPDRACHT-ui-doel-net; 1-12: under the P1 meter, and only for meters below DSMR 5.0. Mock approved.
- **New box *Doel op het net*** in Bronnen → Meter with *Doel net bij leveren* and *Doel net bij laden* (W). Next to each number the direction as on the Now card (*5 W afname*, *30 W teruglevering*, *0 W*); one explanation behind the box's i; *Standaard terugzetten* as usual. Saved at once, no restart.
- **Only for a slow meter:** the box shows when the P1 meter reports slower than every 2.5 s (DSMR 4 or older, as the controller's slow-meter threshold), or when a target was already changed (so it can be set back). With a fast meter or no measurement yet it is hidden; the `number` entities stay for everyone.
- **Warning** (yellow, not blocking) when the charge target is above the deliver target, checked on the typed values.
- Uses the fields of 0.8.154 (group `sources`, section `meter`); the panel's texts follow OPDRACHT-ui-doel-net.
- Tests: direction label, crossed targets, when the box shows, texts NL/EN.
### 0.8.157 — Panel: settings refreshed after a reload
OPDRACHT-ui-herladen-niet-geladen, complaint 2 (a tester: *Zonnepanelen-teller* seemed not to save; the restart took longer than the panel's fixed 3 s / 8 s, so the old value came back).
- **Back from a reload = fetch again:** the first update after a reload loads the open screen again (settings, sets, savings, …). A setting with restart shows its new value once ZEPHYR is back, however long the restart takes; the 3 s / 8 s timers stay as an extra. The notes *ZEPHYR start opnieuw…* (also the aircos') go with the fresh view.
- **Settings not editable while reloading:** fields and *Bewaren* off, with the note, so nobody makes a draft on old values.
- `linkStep` in `src/reload.ts` (one place for the connection state) with tests: a reload with two *not loaded* answers, a reload of 12 s, more than 60 s.

### 0.8.155 — Panel: a reload no longer looks like "ZEPHYR is niet geladen"
OPDRACHT-ui-herladen-niet-geladen (a tester with 3 sets added aircos; the panel briefly said ZEPHYR was not loaded while control carried on).
- After a reload, or when the panel first connects, an answer *not loaded* counts as *reloading* for 60 s: the panel keeps showing *ZEPHYR wordt opnieuw geladen…* and retries every 2 s (was: *niet geladen* at once and a retry after 10 s). Only after 60 s the old message, with a retry every 10 s.
- During a reload the last data stay visible, dimmed and not clickable. Skeleton cards only on a freshly opened panel, not with *niet geladen*.
- `src/reload.ts` with tests.
### 0.8.154 — Grid targets adjustable (charging and delivering)
OPDRACHT-doel-net-instelbaar, with §A of OPDRACHT-nul-op-de-meter-eenvoudig (the targets belong to the meter).
- Two new settings under **Bronnen → Meter** and in *Configureren*: *Doel net bij leveren* (`target_grid_deliver`, default 5 W, −200…200) and *Doel net bij laden* (`target_grid_charge`, default −30 W, −500…100); + = import. Live, no restart. They apply in every mode in which the controller follows the P1, also with the planner. The defaults are unchanged: nothing changes for existing users.
- New entities `number.zephyr_target_grid_deliver` and `number.zephyr_target_grid_charge` (category config): a change is written to the options, so an automation can switch between summer and winter.
- Controller: the dead zone lies around the target (+25 W → 0…+50 W). On a slow meter a delivering target of 20 W or more keeps the lower bound at 0 W (+25 W → 0…+75 W); the default target keeps letting up to 20 W go out. At a negative export price a negative delivering target becomes 0 W.
- A charging target above 0 W takes a little from the grid while charging from solar; it does not start a charge without sun.
- Diagnostics `control.targets` {deliver, charge, default, crossed}; `settings/get` gives the P1 status `slow` and `slow_after_s` (2.5 s), so the panel can show the block only for a slow meter.

### 0.8.152 — Zero on the meter without price settings (behaviour change)
OPDRACHT-nul-op-de-meter-eenvoudig (1-12): *"Hij levert wat hij heeft, niet op basis van instellingen."*
- **Behaviour change:** in the mode *Nul op de meter* the battery now delivers what the house needs whenever it has energy, and charges only from solar surplus, **whatever the prices**. Who used zero-meter control with a price sensor will now see the battery deliver in cheap hours too, and it no longer charges from the grid up to a reserve. Weighing prices is the planner's job (*Dynamische Forecasting*).
- Removed options: *Leveren in de duurste uren* (`expensive_hours`), *Reserve* (`reserve_soc`) and *Minimumprijs om te leveren* (`min_price`); migration 1.5 takes them out of the options. The settings group *Nul op de meter* is gone from the panel.
- **Removed entity:** `binary_sensor.zephyr_expensive_hour` (*Duur uur*), with its attributes; the old registry entry is cleaned up. Automations that use it need adjusting.
- The reasons `not_expensive` and `reserve_charge` are no longer given (texts kept for old logs). `core/price_window.py` keeps only the Nord Pool price slots (planner, cost log).
- The price sensor stays: it feeds the planner and the cost log.

### 0.8.151 — M7b: distributor over several sets, in shadow mode
OPDRACHT-M7b-verdeler-schaduw, for the tester with 3 × SolarFlow 800 Plus. With more than one set, ZEPHYR now shares the setpoint over the sets **in shadow mode**: each twin follows its own setpoint, so the comparison works per set. Live control with more than one set is unchanged (the first set gets everything) until M7c.
- New `core/distributor.py` (SPEC-meerdere-sets §4.2–4.11, §4.13): ranking by SOC (own solar first when delivering), add above 85 % for 15 s or above 100 % for 3 s, remove at 60 % for 120 s, minimum on 5 min / off 60 s, start-up counted at half the setpoint with the running sets covering meanwhile, failed start after 15 s (blocked 5 min, next set), shares by capacity pulled to the average SOC (k = 2), own solar passes through first, at least 100 W per set, swap at 5 SOC points (first on, then off), planner grid charging without waiting, fast modes 3 s apart. The invariants are checked every step.
- The controller works with the summed limits of the sets in shadow mode (e.g. 3 × 800 W instead of 800 W).
- Diagnostics: `control.distributor` (active sets, adds/removes/swaps, failed starts, measured start times, grid energy during start-ups, violations; sets by number) and per set the column `zephyr_w` in `sets[].history` (ZEPHYR's setpoint next to the real power).
- Simulator: a set with a smaller maximum reports it (chargeMaxLimit/inverseMaxPower).
- Tests: `tests/core/test_distributor.py` (T2, T5, T6, T7, T9 incl. a cold set that does not start, T12, T13, T19, the tester's 300 → 2400 → 300 W, 6 sets, planned and fast), and a shadow scenario with 3 × 800 W.
### 0.8.150 — Tariffs: the table's amounts in the fields (panel)
OPDRACHT-ui-tarieven-tabel, on 0.8.146; 1-12: fill the values in.
- **An empty tariff field shows the amount ZEPHYR uses** (from the supplier's table, excl. VAT) as its value; typing an amount overrides it, *Standaard terugzetten* goes back to the table. Since 0.8.146 the fields looked empty.
- **Under each tariff field** where it comes from: *uit de tabel · bron: … · gecontroleerd …* (with *gepubliceerd … incl. btw* when the supplier publishes incl. VAT), or *eigen bedrag · tabel: …*.
- **Not published** (e.g. the export margin at some suppliers): *Niet gepubliceerd door …* and an orange line to fill in the sell fee.
- The note above the group and the menu line follow the new tariffs. `fromTable` with tests.

### 0.8.149 — Grid connection: phase sensors only with three phases
1-12; mock approved.
- **New option *Aansluiting*** (`grid_phases`: 1 or 3 phases, Bronnen → Meter; also in HA's options flow). With one phase the per-phase sensors are hidden and not used (kept in the options); with three phases they appear.
- **Panel:** the six per-phase fields in one box *Vermogen per fase*: L1–L3 in rows, import and export side by side (with one P1 sensor only *Vermogen*).
- **Migration 1.4:** who already filled in a per-phase sensor gets three phases, the rest one, so nothing disappears.
- Tests: migration, schema (`show_if` on `grid_phases`), options flow; NL/EN; panel rebuilt.

### 0.8.148 — Fix: ZEPHYR did not load after 0.8.146
After the update to 0.8.146/0.8.147 ZEPHYR did not start for anyone who had the old tariff table stored (it disappeared from the sidebar). The new table used the same storage key with a higher version, and HA cannot migrate that without code. Now the format-2 table has its own key, the old store is removed, and a broken store is ignored instead of blocking the start. Test with an old store added.

### 0.8.147 — Max SOC 100 % by default
1-12. The default upper limit goes from 95 % to 100 %: the whole battery is usable, and the set reaches 100 % regularly by itself (SOC reset, cell balancing). Whoever set a value of their own keeps it. Help text updated. The scenario tests keep 95 %, as they were written.

### 0.8.146 — Tariffs from the central table energieprijzen-nl-be (P4)
The tariff table and the all-in rules now come from `cardinal808/energieprijzen-nl-be`. Its core **0.7.0** is copied into `core/vendor/energieprijzen_core` (MIT, without `entsoe.py`, not edited here); ZEPHYR has no all-in rules of its own any more.
- **Fetching:** once a day `meta.json`; only when its sha256 changed `tariffs.json`, checked against that sha256 and on structure (`format` 2, NL, periods per supplier; the full JSON Schema runs in the CI of energieprijzen-nl-be, ZEPHYR needs no `jsonschema`). Order: fetched → last good (kept over restarts) → the copy shipped with this version.
- **Suppliers:** all nine NL suppliers of the table plus *Eigen tarieven*; no block on unverified values any more.
- **Rules from the core:** energy tax and VAT from the table; within net metering the supplier gives the import margin back (`markup_export_in_saldo`), after 1-1-2027 the export price outside net metering; Zonneplan's bonus only by daylight (`sun.sun`). Hourly suppliers (ANWB, NextEnergy, DELTA, Frank, Energiedirect) bill the hour's average market price: cost log, planner and curtailing use it (`billed_market` in the quarter when it differs).
- **Own values (all excl. VAT):** *Inkoopvergoeding*, *Opslag teruglevering* and the new *Opslag teruglevering binnen saldering*; empty = the table's value, which the panel gets with source and check date (`table` per field in `zephyr/settings/get`). The fields *Energiebelasting*, *Btw* and *Zonnebonus* are gone. Migration 1.3: with a supplier the stored margins (often 0) are removed so the table applies; own tariffs keep theirs.
- **Repair** *Tarief ontbreekt* when the supplier does not publish the export margin (now NextEnergy, Frank, Energiedirect) and it is not filled in; until then export outside net metering counts at the market price. The import price is never blocked.
- **Test vectors** of the publication (1-12-2026 and 5-1-2027) in the CI, for the core and for ZEPHYR's own path.
- Quarters already in the cost log keep their prices; only new quarters (and corrections) use the new rules.
### 0.8.145 — Instellingen: block *Sets* in Accu en grenzen (panel)
OPDRACHT-ui-sets-naam-fase §2 (rest); mock 1-12. (0.8.144 is left for the builder chat.)
- **Block *Sets*** (one set: *Set*) at the top of Accu en grenzen: per set the name, model · …1234 (with one set also batteries and kWh), the phase badge and a pencil (admin); offline sets dimmed; with more sets a line when a phase is unknown. Menu line *sets, min, max, kalibratie*.
- **One edit dialog** for Accu and Instellingen: `zephyr-set-edit` (moved out of `sets.ts`), with the live power every 3 s while open and the name field focused.

### 0.8.143 — Sets: own name, phase and recognising a set (panel)
OPDRACHT-ui-sets-naam-fase, on the backend of 0.8.142; mock 1-12.
- **Set card:** the own name (else *Set n*) with a pencil (admin), below it model · last 4 of the serial (*…1234*) · phase badge (L1/L2/L3 or grey *fase ?*). The full serial and the IP only in the edit dialog, never on a card (screenshots).
- **Edit dialog:** name (max. 30), phase *L1 · L2 · L3 · Weet ik niet*, and to recognise the set: model, full serial with *kopieer*, IP, the power now (refreshes every 3 s while open). Saved with `zephyr/sets/update`, no restart.
- **2 or more sets:** a line *Fasen* with the sets per phase (and *Fase onbekend: ZEPHYR rekent dan met het slechtste geval* when one has none), compact cards in columns; a tap shows that set with its batteries below.
- **Own name everywhere** instead of *Set n*: blockers on Plan, events, energy counters and gaps, write counters and the own-use measurement on Diagnose. With more sets the panel loads the names once at start.
- Helpers `setLabel`, `setNames`, `shortSerial`, `byPhase`, `setText` with tests; NL/EN; panel rebuilt.

### 0.8.142 — Sets: own name, phase, serial and IP; grid power and events in the diagnostics
OPDRACHT-sets-naam-fase (1-12), for the tester with 6 sets. Backend only; the panel follows from the UI chat (OPDRACHT-ui-sets-naam-fase).
- Per set an own name (max. 30 characters) and phase (L1/L2/L3/unknown), via the new websocket `zephyr/sets/update`. Only shown: no reload, HA device names and entity ids stay the same; the subentry title becomes *name · model*.
- `zephyr/sets` now also gives `name`, `phase`, `host` and `serial` of each set, so they can be told apart. The diagnostics keep leaving out serial, IP and the own name (`config.name_set` says one is set).
- Diagnostics `history_grid`: grid power per 30 s (average, lowest, highest) for 24 h, plus power per phase when the new optional settings *Vermogen fase L1–L3* (and with two P1 sensors *Teruglevering fase L1–L3*) are filled in.
- Diagnostics `sets[].events` (last 100): a changed limit or AC mode, the moment the set reaches half of it (`after_s` = start time), no start within 60 s, standby and wake.
- The phase is not used by the control yet (M7c); a phase suggestion from the per-phase power follows in M7b.

### 0.8.141 — Settings: *Correcties* is now *Grote verbruikers* (panel)
1-12, first step of OPDRACHT-verbruikers-temperatuur (names only).
- The settings group is called *Grote verbruikers* (EN *Large consumers*), with the line *warmtepomp, airco's, boiler* in the menu; the group key stays `corrections`.
- The card has no heading of its own any more (it repeated the group); the explanation now says that ZEPHYR counts large consumers apart from the house profile.
- Texts that pointed to *Correcties* point to *Grote verbruikers*.

### 0.8.140 — Up to 6 sets; per-set history and offline episodes in the diagnostics (M7a)
For a tester with 6× SF800 (likely 2 per phase). This step only reads and diagnoses; the control still drives the sets as before, a distributor per set follows in M7b (shadow) and M7c (live).
- Limit raised from 3 to 6 sets (config flow and panel).
- Per set a history row every 30 s for 24 h (time, SOC, battery power, solar, AC mode, input and output limit), in the diagnostics as `sets[].history` (columns + rows, no entity ids).
- Per set the last 20 offline episodes (`sets[].health.episodes`, as seconds ago and duration).

### 0.8.139 — Plan: *Accu leeg* instead of *Leveren* when there is nothing to deliver
The action band showed *Leveren* (orange) for quarters where the plan says deliver but the battery sits at min_SOC + buffer: the SOC line stayed flat and nothing came out (30-11, with a 10 % buffer the whole day orange).
- `plan_view`: a planned quarter with action deliver, less than 5 Wh delivered and the house asking power gets `empty: true`.
- Panel: such quarters form their own hatched band *Accu leeg*, with a legend item (only when it occurs) and the tooltip *Accu leeg: leveren zodra er weer lading is*. Past quarters keep what really happened.
- The control itself does not change: the regulator still delivers as soon as there is charge.

### 0.8.138 — Settings: inverter outside the sets in its own box (panel)
Mock approved 30-11.
- **Own box** under *Zonoverschot bij negatieve prijs* (only with *ZEPHYR knijpt af*, as before): *Omvormer buiten de sets*, with a short explanation and on the right which way is chosen.
- **One way:** with the switch filled in the power limit is out of sight, and the other way round; with neither (or both, an older setup) both are there with *OF* between them. Clearing one (×) brings the choice back.
- **Rated power** only with the power limit (it does nothing with a switch); the warning stays.
- Shorter labels *Schakelaar* and *Vermogensbegrenzing (%)* in the box. Only the view: hidden values are kept and saved as before. `curtailShown`/`curtailWay` with tests.

### 0.8.137 — Planner: the buffer is always refilled, in the cheapest hours
B37, changed by 30-11 (option C). With a buffer of 10 % and the battery at the minimum, the plan charged nothing at all, while without the buffer it charged at night: energy in the buffer was worth the mean price × efficiency, so filling it first made the whole charge a loss. Expected: with a buffer the plan charges *more*.
- Energy in the buffer is now worth more than any charge in the horizon can cost (dearest buy price ÷ η_in + €0.15), so the plan always refills it, at the cheapest moment (solar first), on top of what it charges anyway. Tested with a cheap night and a dear evening: 3.6 → 4.8 kWh for a 1.1 kWh buffer, all at night.
- With flat prices the buffer is refilled too; the melding *buffer niet aangevuld* now only comes when it does not fit in the horizon (charge power, max SOC).
- Within one step of the planner's energy grid (≈ 2 % of the capacity) a short remainder may stay.

### 0.8.136 — EnergyZero as price source
IDEE-prijsbron-automatisch. HA's own EnergyZero integration can now be the price source. Its sensors include VAT and only know now and next, so ZEPHYR takes the day from its action `energyzero.get_energy_prices` with `incl_vat: false`, `price_type: market` and `interval: quarter` (fields seen in a running HA, 30-11): the bare market price per quarter, today and tomorrow, refreshed like HA's own Nord Pool.
- Choose any EnergyZero sensor as price sensor; diagnostics `prices.action_source`.
- In `zephyr/price_sources` EnergyZero is readable now: one line (its current market price sensor), checked like the others.
- Order of the recommendation: Nord Pool (HACS), Nord Pool of HA, EnergyZero.

### 0.8.135 — Price source: found, checked against EnergyZero, one recommended (backend)
IDEE-prijsbron-automatisch (30-11). ZEPHYR needs the bare day-ahead price per kWh and adds markup, energy tax and VAT itself; a sensor with VAT or a markup made them count twice without anyone noticing.
- **Found by integration, not by name:** sensors of Nord Pool (HACS: the ones with `raw_today`; HA itself: the current price per area), and per integration one line for ENTSO-E, EnergyZero, easyEnergy (not readable yet) and suppliers' integrations (Tibber, Zonneplan, Frank Energie, Energie VanOns, Essent, Mijndomein Energie, ZonderGas: all-in, not a source).
- **Checked on content:** today's prices of each readable sensor, per hour, next to EnergyZero's bare prices: `bare`, `vat` (≈ 1.21 ×), `cents`, `markup` (fixed amount higher) or `different`; also the resolution (15 or 60 min).
- **Recommended:** the first bare one, Nord Pool (HACS) before Nord Pool of HA.
- WebSocket `zephyr/price_sources` (for the panel's choice list, UI chat) and a repair issue `price_source_not_bare` for the chosen sensor, with the reason and the suggestion; checked two minutes after the start and daily at 14:05. EnergyZero is asked once a day.

### 0.8.134 — Card *Energierekening* on Besparing (panel)
OPDRACHT-energierekening, on `bill` from 0.8.133; mock approved 30-11.
- **Month:** the expected bill (≈ whole euros) with a bar *tot nu · rest van de maand · vaste kosten*, the rows behind it (*nog n dagen × gem. € x per dag (laatste n dagen)*), imported/exported so far, and the bill without battery and without battery and solar, with what the battery saves.
- **Advance payment:** *Termijnbedrag € 160 per maand → deze maand naar verwachting € 19 lager/hoger*.
- **Not filled in = no amount, a message** (30-11): without *Vast per maand* an orange request with a button to Instellingen → Tarieven and *–* as the expectation; without the advance payment a line to fill it in. First 3 days of the month: *verwachting volgt*.
- **Year:** the real amount since the first day with data, incl. fixed costs from the log; no expectation for the year.
- Helpers `bill.ts` with tests; NL/EN; panel rebuilt.

### 0.8.133 — Savings: expected energy bill (backend)
OPDRACHT-energierekening (UI-chat). For the new card *Energierekening* on Besparing.
- **New option** *Termijnbedrag per maand* (`tariff_advance_month`, € incl. VAT, optional, group Tarieven), with texts NL/EN in HA and the panel. Empty or 0 = not filled in.
- **`zephyr/savings` → `bill`:** month (`cost_so_far`, the same without battery and without battery and solar, the mean cost per day over the last 7 full days, `rest`, `fixed_month`, `expected` and the comparisons, `advance_month`, import and export so far) and year (`since`, `cost`, `fixed` from the log, `total` and the comparisons).
- No expectation without *Vast per maand* or in the first 3 days of the month; today counts as rest, minus the part of today already in the cost so far. Fewer than 7 full days at the start of the data: the mean over what there is.
- `core/bill.py` (pure Python) with tests.

### 0.8.132 — Cost log: the battery against the meter; quarters without any price get one later
OPDRACHT-accu-naar-net §3.1 and §4. In a tester's export the battery delivered 1.83 kWh in the evening while 0.36 kWh went to the grid and 0.56 kWh came from it in the same quarters (probably cooking in cycles with a slow P1). Per quarter that cannot be told apart from an ordinary change in use; per second it can.
- **New per quarter** (from the second-by-second integration, also when the totals come from the meter counters): `export_while_discharging_kwh` (export while the batteries delivered) and `import_while_charging_kwh` (import while they charged, not during a deliberate grid charge: fast charge, plan, reserve, recharge to the minimum; in shadow mode always counted). In the day totals, the CSV export and the diagnostics (`costs.against_meter`: per hour of the last 24 h, per day of the last 7).
- **Quarters without any price** (a new log that started before the price sensor had a value: no neighbour to interpolate from) are marked with the cause `price` and get Nord Pool's (or after an hour EnergyZero's) price as soon as one is known, like interpolated prices; also in the whole-log price check. Without a chosen price sensor nothing is fetched.

### 0.8.131 — Consumption profile: plugs of kind *other* stay in the house
OPDRACHT-tweeling-soc-profiel §1.2 / §2.3. At a tester the planner expected half the real use (4.5 kWh against 6.6–8.7 kWh a day). Cause: nine smart plugs were set up as appliances, among them a router, a TV with HA, a fridge and a freezer, all kind *other*. The run meter counts a plug that stays above 5 W as one long run, so their whole use came off the house profile (B36), while the planner never adds them back: they are never planned.
- Only plugs of a dishwasher, washer or dryer are learned apart from the house (live, in the fill from the recorder, and in `appliance_plugs`). A plug of kind *other* is house use.
- Because the list of plugs changes, the profile is filled again from the recorder at the next start (existing rule for changed plugs).
- The steering during the day (the last three hours against the expectation) is kept over a restart; before, a restart undid it.
- An appliance of kind *other* that you do plan counts its planned run on top of the profile (as a dishwasher without a plug).

### 0.8.130 — Shadow mode: the twin keeps its own state of charge
OPDRACHT-tweeling-soc-profiel §2.1–2.2. Found in a tester's diagnostic: the twin used the real SOC for full and empty, so while the real set stood still the twin kept delivering (6.3 kWh in a day from 5.3 kWh usable) and the shadow comparison looked far too good.
- **Own content:** the twin starts from the real set's content and changes it with its own power (in × η_in, out ÷ η_out). Full and empty follow that content; an empty twin stops delivering, a full one stops charging. The planner keeps using the real SOC.
- **Resync** to the real set at local midnight and whenever the real set becomes full or empty; each resync is kept with how far the twin had drifted (`twin.resyncs`).
- **Day comparison** (`twin.days`, last 7 days and today so far): import, export, charged and delivered for the current system and the twin, the content at the start and end of both, and `content_diff_kwh` (a twin that ends emptier must not "win" on import).
- Diagnostics: `soc_twin`, `energy_twin_kwh`, `empty_s_24h` (twin empty while the house asked > 50 W) and `soc_twin` per decision.
- No own use in standby (V16: not measurable via the set, < ~7 W). Without a known capacity the twin keeps the real SOC as before.

### 0.8.129 — Cost log: a short gap of the set is not an estimate
A gap of at most 2 minutes in the readings of the set (a restart of the set or HA) is filled by the own energy counters as before, but the quarter now stays *measured*. Before, a single minute made the whole quarter *estimated* (3 of 9 estimated quarters in the export of 30-11).
- New fill method `short_gap` (`SHORT_GAP_S` = 120 s); like `night` it does not count as an estimate, also not in the completion from the statistics.
- Live (gap in the closing quarter) and afterwards (`reevaluate(..., short=...)`): no `estimated` flag, no cause `set`; the gap itself stays in the diagnostics.
- A quarter that also has a longer gap stays *estimated* with `counter`.
- Applies to new quarters; older ones keep their status (the length of their gap was not stored).

### 0.8.128 — Prices: note names the forecast when the plan uses it
With the jeroen.nl forecast on *Gebruiken*, tomorrow's striped quarters are the forecast, not today's pattern. The note under the price chart said *patroon van vandaag*; it now reads *rekent met de verwachting van jeroen.nl*. With *Indicatief* or without a forecast the old text stays.

### 0.8.127 — Sidebar: Zephyr
The menu item in the HA sidebar reads *Zephyr* instead of *ZEPHYR* (less loud). The integration name, the device and the documentation keep ZEPHYR.

### 0.8.126 — Air conditioner on, estimate follows (panel)
An air conditioner without a W or A meter has no power after a restart until the first counter step (up to ~15 min); it no longer shows as 0 W (mock approved 30-11).
- **Plan, card Now:** *Airco aan · niet uit de accu* with the label *schatting volgt* (tooltip: the power follows at the first counter step); with more, *Slaapkamer aan · schatting volgt* among the running ones.
- **Stroom:** in the floor box *aan · schatting volgt* instead of 0 W; in *Verbruikers vandaag* a small *aan*.
- Only for an air conditioner that runs (`active`) with `power_source` `counter` and under 10 W; with a W or A meter never. `aircoPending` in `airco.ts` with tests.

### 0.8.125 — Migration table: old entities and what replaces them
B3, OPEN-niet-gebouwd 6.4. Documentation only.
- `docs/migratie-nl.md` and `docs/migration-en.md`: per entity of the Gielz packages and the Forecasting fork the ZEPHYR entity, setting or action that replaces it (mode and control, battery, energy for the Energy dashboard, planner, savings and costs, diagnostics), with the real entity ids of ZEPHYR. Linked from both READMEs.

### 0.8.124 — Release tests; a reload keeps what the planner learned just before
SPEC-planner §10.2 (releasecontrole), OPEN-niet-gebouwd 6.5.
- **Fix found by the new upgrade test:** a reload of ZEPHYR (*Bewaren en herstarten*, or after changing a source) lost what the planner had learned in the last minute: its memory (profile hours, price reserve, calibration count, expectations) was saved on a delay of up to 60 s, and the next start loaded the file from before. The unload now writes it at once.
- **Upgrade test** (`tests/ha/test_release.py`): a cost log and options as an old version stored them (no repairs done, quarters without the fields since 0.8.31, config-entry minor version 1) start without an error; the repairs run once; no quarter, kWh or day total is lost; the profile is kept; a second start changes nothing more.
- **Night test live:** 22:00–01:00 live in Dynamic Forecasting with a price source that does not move on at midnight: every quarter in the cost log without a gap, both days present, plan and diagnostics there, no error in the log. (The night in shadow mode with the price reserve, PT12, already had a test.)
- Both run in CI with every push, so a release only goes out with them green.

### 0.8.123 — Night quarters no longer estimated; fill and causes in the CSV
OPDRACHT-nacht-geschat (UI-chat, export 30-11 00:10 on 0.8.121).
- **Stale flag:** 25-11 23:45 and 26-11 00:00 UTC stayed *estimated* after 0.8.115 because the stored `estimated: True` (set from the old status) counted as a reason in itself. It no longer does: a quarter whose only fill is `statistics` and/or `night` with a real price is measured.
- **Live quarters at night:** after a restart at night (29-11 19:30 UTC) the missing solar part was filled with 0 as `interpolated`, so the quarter became estimated (with `estimated` empty: status and flag disagreed). The live fill now uses `night` too, without the cause `solar_counter`; such a quarter stays measured.
- **Repair (once, FILL_VERSION 9):** the whole log is completed again; night quarters with an interpolated 0 for solar become `night`, and their status follows.
- **CSV export:** three columns at the end: `source` (`statistics`), `fill` (per flow its method, e.g. `charge_kwh:statistics solar_ext_kwh:night`) and `fill_causes`, so such a check needs no diagnostics.
- Tests: stale flag, live night quarter, night fill in `fill_part`, CSV columns.

### 0.8.122 — After a restart: a command left running in shadow mode is stopped
SPEC-planner §7 (*controle na herstart*), OPEN-niet-gebouwd 4.2.
- Since B50 ZEPHYR writes no 0 W when Home Assistant stops: the sets keep their last command and ZEPHYR takes over after the start. When it stays in shadow mode instead (*Live uit na herstart* in the test phase, or live control cannot resume yet, e.g. the P1 is away), nobody stopped a set that kept charging or delivering on its old command.
- Now: ZEPHYR was live before the restart and waits in shadow mode → a set still running its last command (`smartMode` 1 with a limit) after one minute gets 0 W once, as when live control is turned off, with a repair issue *Set na de herstart stilgezet* (gone when live control is on again) and a line in the diagnostics (`control.leftover_stopped`) and the log.
- Left alone: a set that is idle, calibrates itself or is in bypass, and a set whose limits change after the restart (another system writes). Watched for 10 minutes after the restart; when live control resumes in time, the engine has it and nothing extra is written.
- Tests: stopped after a minute and only once; another system's command left alone; resumed in time without an extra write.
### 0.8.121 — Solar charging in *Blokken* and *Waarom dit plan* (panel)
OPDRACHT-zon-in-blokken, on `solar_kwh` per block (0.8.114).
- **Blokken:** a block where the sun puts at least 0.1 kWh into the battery gets a small line *laadt ± 2,0 kWh met zon* (usually a *Vasthouden* block during the day).
- **Waarom dit plan:** *Zon laadt de accu tussen 09:30 en 14:45 (± 2,0 kWh).* The times are the first and last quarter with a solar surplus inside those blocks (else the block times); with *48 uur* one line per day. Nothing with an older backend.

### 0.8.120 — More air conditioners not from the battery (panel)
OPDRACHT-meerdere-aircos step 6, after the backend of 0.8.116; mock approved 29-11.
- **Instellingen → Correcties:** a card *Airco's niet uit de accu* replaces the counter and climate fields of airco 1. Per air conditioner a name, the energy counter, *Vermogen (W) of stroom (A)* (recognised from the unit; *Spanning (V)* only with a current meter, empty = 230 V; below it what ZEPHYR does with it, with the learned power factor), the climate entity and the floor (all floors), *verwijderen*, and *+ Airco toevoegen*. Suggested sensors first. Saved together through `zephyr/aircos/update` (one restart). The blocked modes stay one setting for all.
- **Huis list:** the floor of an air conditioner is chosen in its card (the select there is greyed out).
- **Plan, card Now:** with more than one *Airco's 1.580 W · niet uit de accu*, the running ones below it.
- **Stroom:** each air conditioner already shows on its own floor; the total reads *Airco's niet uit de accu*. With one it stays *Airco*.

### 0.8.119 — Melding *buffer niet aangevuld* (B37)
- When the buffer (*Planner → Buffer*) has been used and the plan refills it nowhere in the horizon (no moment where charging is cheaper than buying the shortfall later, and no solar surplus), for at least 30 minutes in Dynamic Forecasting, ZEPHYR raises a repair issue *Buffer niet aangevuld* with the buffer, what is in it now and the shortfall. It goes away by itself as soon as the buffer is full again or the plan refills it. The text points to a higher minimum SOC for whoever wants the buffer full at all times.
- Also in the diagnostics (`planner.settings.buffer_alert`) and as attribute `buffer_not_refilled` of the plan-state sensor.
- Test: not outside Dynamic Forecasting, not before 30 minutes, the issue with its figures, gone when the plan refills.

### 0.8.118 — Card *Meting eigenverbruik* on Diagnose (panel)
OPDRACHT-ui-meting-eigenverbruik; needs the backend of 0.8.117 (#173). Without it the card stays away.
- **Only in shadow mode:** a card on Diagnose under *Meting en set*. Live: no card, also not with an old result. Buttons for admins only.
- **Not startable:** one line with what must happen first (mode not *Standby*, a measurement or test running, no set reachable); for the mode a button that sets it to *Standby*.
- **Startable:** duration per phase (30/60/120 min, default 60), the total, and *Meting starten*.
- **Running:** the phase (1 of 2: *Standby*, 2 of 2: *Wakker op 0 W*), time left in the phase and in total, a progress bar, *Stoppen*. Refreshes with the screen (15 s).
- **Result** per set (without a set name with one set): standby, awake at 0 W and the extra per day, the check from the packs below it, and *meet nog eens* when the two differ more than 5 W. An aborted later attempt shows its reason; the full result stays.

### 0.8.117 — Measuring the sets' own use: standby against awake at 0 W
SPEC-meerdere-sets V16 (for the option *Nooit standby* and the backtest T18). The panel card follows in the UI-chat.
- **Measurement:** ZEPHYR keeps every set in standby for one phase (default 60 min, 15–120), then awake at 0 W in RAM for as long (the same 0 W written again every 50 s), and goes back to standby. Per phase it reads the set's own counters: (delivered by the battery + taken from the grid) − (charged into the battery + to the house), per hour in W; the drop of the energy in the packs is a second figure. The P1 is not used (the house moves far more than the few watts looked for). The first 30 s after each switch do not count.
- **Only in shadow mode with the mode Standby.** It stops at once (and counts as not done) when live control goes on, the mode changes, a set reports more than 20 W solar or is offline for 2 minutes. Afterwards: standby.
- **Websocket:** `zephyr/self_use` (can it start: `blocked` = `live` / `mode` / `busy` / `no_sets`; `running` with phase and time left; `last` result, kept over a restart), `zephyr/self_use/start` (admin, `minutes`), `zephyr/self_use/stop`. Also in the diagnostics (`control.self_use`).
- Tests: core (in minus out per hour, the extra of staying awake, only a whole run counts) and HA (blocked outside Standby, two phases with 8 W and 21 W → +13 W awake, written commands, stops when going live).

### 0.8.116 — More air conditioners not from the battery (backend)
OPDRACHT-meerdere-aircos, steps 1–5 and 7 (the panel follows in the UI-chat).
- **A list of air conditioners** (`excluded_aircos`): per air conditioner a name, the energy counter (needed), optionally *Vermogen of stroom* (one field; W/kW or A/mA recognised from the unit, again at every reading), a voltage meter (only with a current meter; else 230 V), a climate entity and a floor. The blocked HVAC modes stay one setting for all.
- **Airco 1 stays in the HA options window:** the existing counter and climate options are airco 1 (id `airco`, so floors, hidden and the cost log carry on). Nothing to migrate; an installation without the list works as before.
- **Power now:** W meter > A meter × voltage × power factor > the estimate from the counter. An A meter only reports on a change, so an old value stays valid; `unknown`/`unavailable` keeps the last value for 5 minutes. The power factor starts at 0.95, is learned from the counter (kWh ÷ ∫ U·I dt between two counter steps, while running, bounded 0.6–1.0) and kept over a restart. A meter that keeps seeing less than the counter is flagged (`meter_measures_more`). The kWh for the cost log always come from the counter.
- **One estimate per air conditioner;** the sum goes to the controller and the planner (B41). An air conditioner whose counter stops only drops out itself.
- **Cost log:** `excluded_kwh` as before (the total); with more than one also `aircos_kwh` per air conditioner. The air-conditioner profile stays the total; learning it from the recorder uses all counters and climate histories.
- **Websocket:** `now.excluded` keeps its fields (airco 1, total power) and gets `items[]` (id, name, floor, power, active, power source, quality); `zephyr/stroom` lists every air conditioner as its own consumer with its floor and kWh today; `settings/get` has `aircos` (with the recognised meter, the learned power factor and suggestions: power/current sensors on the same device, voltage sensors); new `zephyr/aircos/update` (admin, checks entities and the unit, writes airco 1 also into the loose options, one reload).
- **Diagnostics:** per air conditioner (no entity ids, B18): power source, meter kind, power factor, unknown unit.
- Tests: core (old options as airco 1, list with airco 1 from the options window, units, W meter first, A × V × cos φ without age limit, 5-minute bridge, learning cos φ 0.83, meter that sees less, the sum) and HA (two air conditioners from the panel, wrong unit refused, sum to the controller, items, Stroom floors, settings list, cost log per air conditioner, diagnostics).

### 0.8.115 — Solar at night is no estimate; the price check over the whole log checks real prices
OPDRACHT-oude-kwartieren-net, controle 29-11 avond (punten 3 en 4).
- **Solar at night:** a quarter outside daylight without a solar reading gets 0 with fill method `night`; that is no estimate, so the quarter stays measured (with the battery from the statistics: `source: statistics`). Quarters that 0.8.108–0.8.114 filled with an interpolated 0 at night are turned into `night` once (FILL_VERSION 8). By day a missing solar value is still interpolated and estimated.
- **Price check (fix):** the one-off check over the whole log (`async_check_prices(None)`) skipped the far-off test for real prices, so only interpolated prices were replaced. It now also replaces a real price that is more than €0.10 and 50 % off EnergyZero's (e.g. 25-11 23:45 NL €0.379 → €0.208). PRICE_CHECK_VERSION 2 runs it once more.
- Tests: night solar measured, an earlier night fill repaired, daytime solar still estimated; the whole-log check replaces a real far-off price.
### 0.8.114 — Solar into the battery per plan block
OPDRACHT-zon-in-blokken (UI-chat, 28-11): on *Plan · vandaag* the SOC rose under *Vasthouden* without the blocks saying why.
- Every block in the plan (`blocks[]` in `zephyr/plan` and the planner sensor) has `solar_kwh`: kWh from the sun into the battery (AC side), the sum of charged minus charged from the grid over its quarters. With every action; a *Vasthouden* block is not split on the sun.
- A *Leveren* block below 0.1 kWh still stays away, also with sun in it.
- No change to the planner's choices, reasons or costs. `PlanBlock.solar_kwh` is optional in the panel type, so the UI-chat can show *laadt ± 1,2 kWh met zon*.

### 0.8.113 — Battery of old quarters from the counter statistics; no negative house use
29-11 (export after 0.8.110: the night of 25/26-11 still interpolated, two quarters with a negative house use).
- **Earlier estimates replaced:** a quarter whose battery energy was estimated before (by 0.8.108 or the history fill) now takes the recorder statistics of the counters when they hold the whole quarter (`fill: statistics`); with a real price it then counts as measured. Before, the statistics were only used for quarters still without data, so a second *Eerdere dagen terugrekenen* changed nothing.
- **ZEPHYR's own counters first:** `sensor.zephyr_energy_charged` / `sensor.zephyr_energy_discharged` where they have statistics; before that the counters of *Eerdere dagen terugrekenen* (e.g. Gielz). No choice needed.
- **Counters removed from HA still count:** their statistics stay in the recorder; ZEPHYR no longer skips them because the entity is gone.
- **An estimate never makes the house use negative:** an estimated charge is lowered (by at most what was added), then an estimated discharge raised, so import + solar + discharge ≥ charge + export. Measured and counted energy is left alone. Diagnostics `costs.repaired.complete.capped`.
- Once after the update (FILL_VERSION 7) the whole log is completed and evaluated again.
- Tests: estimate replaced by statistics (measured, house from the counters), the house cap, measured charge never cut, own counters win and a removed counter still counts.

### 0.8.112 — Stroom: one line into the house, every consumer listed, floor boxes a bit higher
- **One line into the ground floor:** the ground floor no longer has its own branch next to *Overig*; the line into the house carries both (label *Overig*), other floors keep their own branch (29-11).
- **Every consumer on its own line in a fixed order, also at 0 W** (grey): no *Uit: …* line and no sorting by power, so the boxes no longer jump.
- **Floor boxes a bit higher:** aimed 60 picture units above their floor (`placeFloors`).

### 0.8.111 — Grid of old quarters from the P1 counters; statistics count as measured
OPDRACHT-oude-kwartieren-net.
- **Old quarters (before 0.8.31) keep their P1 counters:** with import and export counters set, 0.8.108 no longer fills import/export of those quarters; the counters counted them whole. Only the battery flows are still filled there.
- **Repair (once, FILL_VERSION 6):** the grid fill that 0.8.108 put on old quarters is taken back (import/export back to the counter difference), each month evaluated again, the days follow. Listed in the diagnostics (`costs.repaired.complete.grid_fill_undone`). Without P1 counters nothing changes.
- **Battery from the HA statistics with a real price counts as measured** (`status: measured`, `source: statistics`), not as estimated; days count these as `measured_statistics`.
- Tests: grid of old quarters untouched with P1 counters, statistics fill as measured, the 0.8.108 grid fill taken back after the update (day import = sum of the counter differences).

### 0.8.110 — Parts of the day for planned appliances
- **Parts of the day instead of a window** (29-11): per appliance *Ochtend* (6–12), *Middag* (12–18), *Avond* (18–24), *Nacht* (0–6), several at once. A run planned with the button lies **whole** within the chosen parts, within the next 24 hours; ZEPHYR picks the cheapest start there. If the run does not fit whole, it at least starts in one of them.
- In the appliance form (*Stekker en dagdelen*) and on **Instellingen → Apparaten** as four toggle buttons (at least one stays on). Replaces *Venster vanaf* / *Klaar om*.
- Appliances set up before keep working: they show the parts their old window covered (08:00–20:00 → morning, afternoon, evening) and plan as before until the parts are saved.
- Planned runs keep their parts over a restart. A start and end given to `zephyr.plan_appliance` still set the window.
- Tests: parts of the day and runs over midnight, old windows to parts, starts only where the whole run fits, the panel update.
### 0.8.109 — Provisional prices replaced at any age; far-off prices checked
OPDRACHT-voorlopige-prijzen.
- **Interpolated prices of any age** are replaced by EnergyZero's hour price, in **all kept months** (before: only the current month and the last 48 hours, so prices filled by the history repair stayed provisional for good). Each month is evaluated again from its first corrected quarter; the days follow. The 48-hour limit stays for energy corrections.
- **Far-off prices:** a real quarter price more than € 0.10/kWh **and** 50 % off EnergyZero's hour is replaced (`price_source: energyzero`) and listed in the diagnostics (`costs.prices_replaced`). Catches 25-11 23:45 (€ 0.379 against ~€ 0.21).
- **When:** once after the update over the whole log, then daily at 06:20 for the last two days.
- **Panel:** *met een voorlopige prijs* only while a new attempt follows; when EnergyZero did not answer, *met een geschatte prijs* (`prices_final`).
- Diagnostics `costs.price_check` (time, replaced, far off, failed days, still interpolated).
- Tests: an interpolated price 4 days old and one in an earlier month replaced, a real price far off replaced, EnergyZero unreachable (stays interpolated, *geschatte prijs*).

### 0.8.108 — Savings complete: solar over every period, no quarters without data
OPDRACHT-besparing-volledig.
- **Solar over every period:** one priced quarter without a solar value hid the solar of the whole week, month or year (only days showed it). The solar savings now count over the quarters with solar (`includes_solar` as soon as there are any); `solar_quarters_missing` says how many lack it and the panel shows *Zon over x van y kwartieren*. With that, *Zon teruggeleverd* (with the solar bonus) shows for every period.
- **The whole log completed once** (`FILL_VERSION` 5, `core/cost_complete.py`), from its first quarter:
  - quarters from before 0.8.31 get their missing inputs (`daylight` from the sun, `stored_kwh` from `soc` × capacity, `coverage` from the old `complete` flag), so the fill no longer skips them;
  - quarters without data get their battery energy from the **5-minute statistics of the battery counters** of *Eerdere dagen terugrekenen* (method `statistics`) when those are known, else by the fill rule (nearest quarters with data on either side, then the 7-day mean);
  - a missing price between the nearest known ones; a missing solar value 0 at night, else between its neighbours;
  - the whole series is evaluated again and every quarter gets a `status`; the days are built again. `missing` stays only where there is nothing at all to fill with.
- **Eerdere dagen terugrekenen** remembers its battery counters and completes the log again with their statistics.
- **Hours worked out again** (backfill) without a solar value get the mean of the nearest hours (0 at night).
- Diagnostics `costs.history_filled.complete` (inputs set, battery filled per method, prices, solar, still without data).
- Tests: an old log without inputs (no quarter left without data; the pools equal a run from empty pools), battery energy from the statistics (TOETS-besparing bevinding 1: 0.520 / 0.560 / 0.550 / 0.570 kWh), solar by day and at night, one quarter without solar in a period, solar direct + export = solar savings, the run at load.

### 0.8.107 — Wear cost €0.01 by default; one reason while holding
- **Default wear cost €0.01 per kWh** (was €0.03; B39 updated, backtest 29-11 in BACKTEST-1). Together with the cost per charge start (€0.02, B49) this was the cheapest over the year in both 2026 and 2027, wear included. Installations that stored a value keep it; change it under *Instellingen → Planner → Plan*.
- **Fix:** right after a charge block under H the log alternated each second between *plan_hold* and *idle_small* (29-11 07:00): a step on a report of the set, without a new P1, gave the controller's reason. Idle under H (or a price block) now always says why the plan holds.
- Test: H after L with steps on set reports in between: only *plan_hold*.

### 0.8.106 — Buttons for washer, dryer and dishwasher only; cost log as a download
- **Buttons under the plan:** only the appliances you start yourself and can shift (dishwasher, washer, both dryers). Appliances of the kind *other* (PC, fridge, TV, router, oven) no longer get a button; they stay in Stroom and the diagnostics.
- **Cost log:** *Kostenlogboek downloaden* on the Diagnose tab saves the CSV of this month in the browser (`zephyr_costs_<start>_<end>.csv`) instead of a file in config/zephyr/. New websocket command `zephyr/costs/csv` (optional `start`/`end`). The service `export_costs` still writes the file for automations.
- Tests: which kinds get a button; the CSV over the websocket and a wrong period.

### 0.8.105 — Cost per charge start as a setting
- **New setting *Planner: kost per laadstart*** (advanced, €, default **€0,02**; OPDRACHT-laadstart-kost). The planner already had this cost, fixed at €0,02: a quarter of grid charging (L) after a quarter without L pays it once in the planner's choice. Sun into the battery under H is no start; a charge block already running (`previous_action` L) pays no new start. Not in the grid costs, the cost log or `expected_cost` (like B39/B40). Same default, so the plan does not change.
- Diagnostics `planner.settings.charge_start_cost`.
- `tools/backtest.py --variants wear:start[:grid]`: planner runs per combination, with charge starts, single-quarter blocks and mean block length. Results in BACKTEST-1 (*Kost per laadstart*); the defaults are up for a decision.
- Tests: three scattered cheap quarters (three blocks without a start cost, at most one with), a running block pays no start, solar under H is no start, the setting is live.
### 0.8.104 — Stroom: branches run into the floors themselves
- In the new houses each floor branch runs from the main line into that floor in the picture (an arrow into the side wall, like *Overig*), no longer to the box; the box sits next to it (28-11).

### 0.8.103 — Stroom: floors next to their floor, consumers one per line, power in whole watts
- **Floor boxes** in the new houses sit as close to their own floor in the picture as fits between the house box and the grid box (`placeFloors`); a tall box moves up so it stays above *Net*.
- **Consumers one per line:** the ones running (≥ 10 W) largest first, the power right-aligned; more than two at 0 W become one grey line *Uit: …* (`floorLines`). No more two columns.
- **Power in whole watts everywhere** (*687 W*, *1.850 W*, *3.960 W*), also above 1 kW, in the airco line and the log (28-11).
- Tests: `placeFloors`, `floorLines`, `watts`.

### 0.8.102 — A counter that drops or jumps no longer counts as energy
- **Fix** (OPDRACHT-teller-sprong): a counter that reported 0 for a moment (or stepped back a little) and then its reading again counted the whole reading as one quarter: *zon → huis 5 559,0 kWh*, *Overig huis 5 561,7 kWh*. Now:
  - A drop is only a reset (new meter) when the new reading is small (< 1 kWh or < 5 % of the old). Any other drop, a 0 or an unknown reading: that quarter is filled like a gap and the **old reading stays the basis**, so the counter coming back adds only what it really counted.
  - More than **25 kWh in one quarter** is impossible for a home: filled, and the new reading becomes the basis.
  - Applies to the solar counter and the import/export counters, also over an HA restart.
- **Repair once:** stored quarters with such a value (all months) get the mean of their neighbours, estimated (`fill_causes` `counter_jump`), and the month is evaluated again; days and savings follow.
- Diagnostics: `costs.counter_glitches` (time, entity, old and new reading).
- Tests: reading → 0 → reading, a step back of 0.1, a real reset (0.2), an impossible quarter, the repair of a stored quarter.

### 0.8.101 — Stroom: boxes stacked, house box with the flows, tighter cards
- **New houses:** the boxes on the left (roof, shed, battery) and on the right (house, floors) stack in a column, so they never overlap, also when text wraps; pointers and floor branches follow where the box ended up (measured after drawing). *Nu* and *Huis* are one box (total, the flows, of which other). The floors sit right under it; a floor with more than four consumers shows them in two columns.
- **Main line only where power flows:** between the outermost connections that carry ≥ 10 W.
- **Wide panel:** the bar stays right under the picture (the house card no longer stretches). *Verbruikers vandaag* shows the 6 largest and *Overig huis*, the rest behind *Toon alle n verbruikers*; *Energie per route* and *Verbruikers vandaag* are tighter.
- Data error *Overig huis 5 561,7 kWh* (counter drop counted as production): `OPDRACHT-teller-sprong.md` for the planner chat.

### 0.8.100 — Inverter rated power in watts, refused changes in the bar
- **Fix:** *Nominaal vermogen omvormer* had a step of 100 W, so 3680 W (16 A, one phase) was refused with *Past niet bij de stapgrootte*. The message stood small at the field and *Bewaren en herstarten* seemed to do nothing. The step is 1 W now (panel and options flow).
- **Settings bar:** when the server refuses a change that waits for a restart, the bar says *Niet bewaard.* with the field and its message.
- Test: 3680 W is accepted.

### 0.8.99 — New default house on Stroom (isometric, 3 or 2 storeys)
- **Stroom:** a new drawn, fictional house with a transparent background (`frontend/scripts/house_gen.py`, built to `house-3.webp` and `house-2.webp` by `house_build.py`). Choice in *Instellingen → Apparaten → Plaatje op Stroom*: **Standaard huis** (3 storeys, the default), **Alternatief huis** (2 storeys), **Oud huis** (the picture until now) or **Eigen afbeelding**, as picture buttons (`picture.style`, `stroom.house_style`). In the alternative house what is on the *Zolder* shows on the *1e verdieping* (the stored floor stays); the floor choice then has no *Zolder*.
- **Lines as in the ontwerpchat mock** (OPDRACHT-ui-huisplaatje-isometrisch): battery at the top and shed panels below it (no crossing), roof panels straight to the main line, the grid from the *Net* box, branches with an arrow to the floors with measured consumers, *Overig* into the house at the meter cupboard, the charge point level and then straight up. Labels as pills on the lines; boxes with a small caption and a colour bar.
- **Dots on the main line per piece** (`busSegments`): each piece between two connections runs the way its power goes (sum of everything above it), so charging the battery or a grid import never runs the wrong way.
- **Follows the HA theme:** light card in light mode (colours of the mock), in dark mode the panel's own card colour (no blue background) with the existing line colours. Line colours are CSS variables (`--h-*` in `theme.ts`). Phone: the house without the empty right part, the list below as before.
- Own picture (0.8.58) unchanged; removing it keeps the chosen built-in house.
- Tests: `busSegments` (the mock, sun only, battery + grid, export, below 10 W), floor boxes on their branches, `shownFloor`, texts; HA: `house_style` default/alt and an unknown style refused.

### 0.8.98 — Start from idle on the P1 alone, report age in the log
- **Fix: on/off cycles at a small solar surplus** (diagnosis 28-11, 11:44–12:52): after a command to 0 W the set kept reporting 169 W for up to 37 s while P1 had already moved 165 W. From that lagging value a surplus of 50 W became a start at 170 W, an import, a stop and a new start: 15 times in an hour. Live and idle by its own command, the controller now starts from the P1 alone. A start then needs a surplus of at least the minimum power plus the charging target (≈ 130 W export); at 40–50 W the battery stays idle.
- **Log:** every decision carries what the sets report on the AC side (`ac`: grid input, home output), `report_age_s` (since the last good read) and `content_age_s` (since the report's content last changed). For 30 s after a command each new report is logged too (`report_only`), so it shows how fast the set follows.
- Tests: no start at 50 W surplus with a lagging report, a start with the surplus (not surplus + report), delivering from the P1 alone, the new log fields.

### 0.8.97 — Built-in battery named after its set
- **Accu:** the built-in battery is called after the set's model without *SolarFlow* (*2400 Pro*, *AIO 2400*) instead of *Ingebouwd*, in the pack cards and *In het kort*. Unknown model: *Ingebouwd* as before (`builtInName`).
- Tests: `packName` with the set model, `builtInName`.

### 0.8.96 — Forecast band bare like the expected price
- **Fix** (OPDRACHT-band-prijsverwachting): ha-jeroen-nl gives `market` bare but `low` and `high` **all-in** (its `_row`: `low=all_in(p.low)`). ZEPHYR added its own tariff on top once more: expected € 0.47, band € 0.66–0.82 (28-11). The reader now turns an all-in band back into bare prices on the line through the sensor's (`market`, `price`) pairs, so `low ≤ market ≤ high` and *laag* plans with the real p10 again.
- **Check in the reader:** a band that still does not hold `market` is dropped for that quarter (`market` as `low` and `high`), with a note in `planner.price_forecast.issues`; `band_all_in` counts the converted quarters.
- **Kept runs** for the backtest from before this version: their all-in band is replaced by `market` (the error per day ahead stays right, *inside band* only counts from now on).
- Tests: the real row shape (made-up values), a band that does not hold the expected price, `buy_low ≤ buy ≤ buy_high` in the view, the run repair.

### 0.8.95 — Price forecast in one small line
- **Prijzen en plan:** the three notes of the jeroen.nl forecast are one small grey line under the price cells: *Verwacht ma 30 nov · € 0,33 – € 0,47 · gem. € 0,40 · laagst 23:45 · hoogst 08:00 · plan rekent mee · bron: jeroen.nl*. No dashes, no link; the source in a smaller font. The mode is a short phrase (`forecastMode`): *plan rekent mee*, *alleen ter info* or *zou nu laden*. The 80 % band is no longer in the text (the dashed line and band stay in the chart).
- Tests: `forecastMode`, the texts in both languages.

### 0.8.94 — Twin P1 at the moment of the measurement, measured P1 in shadow mode
- **Twin without jumps on a slow meter** (OPDRACHT-p1-profiel §7.2): the virtual P1 pairs the P1 measurement with the real battery power and the twin **at the moment of that measurement** (last 60 s kept), not with the power now. On a DSMR 4 (every 10 s) a step of the current controller between two measurements no longer makes the virtual P1 jump (seen at a tester: −43 W measured, virtual −158 W). A repeat of the same value by the integration keeps the moment of the measurement it repeats. Fast meters: unchanged.
- Decisions in shadow mode also carry `battery_real_at_p1` and `p1_age_s`.
- **Card *Nu* in shadow mode** (§7.3): under the P1 value *Berekend · gemeten +42 W*, with the explanation as a tooltip (*what the meter would show if ZEPHYR were in control*). `now.grid_measured_w` in the websocket. The direction (*afname*/*teruglevering*) and exact W were already there since 0.8.92.
- Tests: virtual P1 with a step of the other controller between two DSMR 4 measurements, a repeated value, `grid_measured_w`.

### 0.8.93 — Reload without 0 W, no 0 W when HA stops, slow band without export
- **Reload hands over** (`handover.py`): a reload (a setting that needs one, a set added) no longer leaves the sets at 0 W. The unload parks the running engine (setpoint, P1, `acMode`, twin, counters, live state); the new setup takes it over and goes on live at once: no 0 W, no relay switch, no wait for the P1, no `p1_missing`. Nobody takes over within 120 s (a failed setup): 0 W then. Different sets than before: fresh start, the old sets to 0 W.
- **0 W only where it belongs:** switching *ZEPHYR stuurt de accu* off, a second controller, disabling or removing the integration. **Not** when Home Assistant stops, restart or not (nobody shuts HA down; at a power cut there is no time to send it).
- **Log:** the hand-over with the options that asked for the reload (`handover`, `changed`), in the live history and the log.
- **Slow P1 profile** (OPDRACHT-p1-profiel §7.4): the dead zone while delivering is −20…+55 W (`slow_export_band` 20 W), so a 10 s meter no longer sits on 30–45 W export for minutes. The medium profile already had −20…+30 W.
- **P1 hiccups** (§7.1): an unavailable or unknown P1 holds the last setpoint (as before) and is counted: `control.p1_profile` `invalid_1h`, `invalid_24h`, `invalid_longest_24h_s`, `invalid_now`.
- Tests: reload while live (no power command, no `acMode`, no late 0 W), unload without a new setup (0 W after 120 s), disable and remove (0 W), HA stop (nothing), the slow band (−35 W corrects, +40 W and −15 W not), P1 hiccups, the reload reason.

### 0.8.92 — Card Nu: five fixed rows
- **The card *Nu* no longer jumps:** always the same five rows in the same order, at least 0 W, right-aligned and in W: *Zon → huis*, *Accu → huis*, *Net → huis*, and below a line *… → accu* and *… → net* with their source in front (*Zon → accu*, *Net → accu*, *Zon + net → accu*; *Zon → net*, *Accu → net*, *Zon + accu → net*). With nothing flowing the usual source (the sun), grey. Replaces the flows in words (`nowRows`, from the same measurement as the P1 value).
- Tests: `nowRows` (vitest).

### 0.8.91 — Panel: solar savings, estimated quarters, price forecast, backfill SOC, one-time element registration
- **Besparing — zon en accu** (OPDRACHT-besparing-zon): with a solar counter the screen shows the saving of solar + battery, three bars (without solar and battery / without battery / paid), the split *Zon* (used directly, exported, of which solar bonus; after 2027 a note) and *Accu* (solar stored, price difference), solar kWh and the share used yourself, and stacked day bars (solar yellow under the battery) with a switch *Alleen accu*. Without a solar counter the screen stays as it was.
- **Geschatte kwartieren** (OPDRACHT-ui-geschatte-kwartieren): a neutral notice "x quarters estimated (…)", with the provisional prices; the warning "amounts too low" only for quarters without data. Days with estimated quarters are hatched.
- **Prijsvoorspelling** (OPDRACHT-ui-prijsvoorspelling): the jeroen.nl forecast as a dashed line with its band over the chart, a line per day past the chart (mean, dearest and cheapest quarter), the reason line ("with the forecast ZEPHYR would … now", or that the plan takes it into account) and the credit "Verwachting: Bron: jeroen.nl" with a link.
- **Terugrekenen:** optional battery SOC sensor (caps the pools) and the warning when the counters belong to another Zendure integration.
- **Fix:** the panel's elements are registered only once (`define.ts`). When HA loaded the panel module a second time, `zephyr-prices-plan has already been used with this registry` stopped the module.

### 0.8.90 — Settings: subtabs in Bronnen and Planner
- **Subtabs** (`Field.section`, in `settings/get` as `section`): *Bronnen* → *Meter · Prijzen · Zon · Tellers*; *Planner* → *Plan · Afknijpen*. Same look as *Vandaag · Morgen · 48 uur*; an orange dot on a subtab with a changed field; on a phone they scroll sideways. The chosen subtab is kept per group; saving stays per group (drafts on other subtabs are kept). An error on another subtab opens that subtab.
- **Moved:** *Kalibratie na dagen* to *Accu en grenzen*; the workday sensor to *Bronnen → Tellers*.
- **Menu:** a short line under each group (its subtabs, or e.g. *min, max, kalibratie*); hidden on a phone.
- The link *afknijpen staat uit* on Plan opens *Planner → Afknijpen* (`group:section`).
- Tests: `groupSections` (vitest); every field of a group with sections has one, every section has a name (HA).

### 0.8.89 — Cost log: the older months are filled once too
- The one-off fill of 0.8.80 (missing quarters made, incomplete ones filled, missing prices interpolated) only touched the current month. Now every stored month before it gets the same, once; each month is evaluated again on its own (the current month's pools stay), and its days are summed anew. Days worked out from hourly statistics are left alone. Diagnostics: `costs.history_filled.older_months`.
### 0.8.88 — Terugrekenen: pools capped by the battery's content, warning for Gielz counters
- **Pools capped** (TOETS-besparing bevinding 5): the backfill (`zephyr/savings/backfill`) takes an optional `soc_entity`; its hourly mean × the installation's capacity caps the pools, as in the cost log, so conversion losses of stored solar land in *Zon bewaard* instead of *Prijsverschil*. The total does not change. The answer says `capped_by_soc`.
- **Warning** (bevinding 11): when the charge or discharge counter belongs to another Zendure integration (Gielz), the answer holds `warnings: ["pv_in_battery_counters"]`: those counters include the set's own PV, so on summer days that PV counts as battery. The panel can show it (UI chat).
### 0.8.87 — Devices: `via_device_id` instead of the deprecated `via_device`
- HA 2026.11 warns that `via_device` stops working in 2027.8. The set and appliance devices now link to the installation device with `via_device_id` where HA supports it; older versions (down to 2026.1, `hacs.json`) keep `via_device`. Test: every set device hangs under the installation device.

### 0.8.86 — Planner: price forecast of jeroen.nl as an optional source (indicative)
- **Optional, off by default** (OPDRACHT-prijsvoorspelling-jeroen): new settings *price forecast (entity)*, *use in the plan* (off / indicative / take into account), *forecast days* (0–2, default 1) and *value from the band* (low / middle, default low). ZEPHYR reads only the sensor of the HACS integration ha-jeroen-nl (the user's own API key) and fetches nothing from jeroen.nl.
- **Reader** (`core/price_forecast.py`): only quarters with `forecast: true`; the bare `market`, `low`, `high` are priced with ZEPHYR's own tariffs (the sensor's all-in `price` is not used). Units recognised (€/kWh, €/MWh, cents); slots by UTC start, days of 92/100 quarters work. Without `low`/`high`: `market`, with a note. A value but nothing readable: repair issue `price_forecast_format`.
- **Merge:** forecast quarters only from the end of the last known Nord Pool price on, without a gap, never for the running quarter, not when older than 36 h; they replace today's pattern for tomorrow, up to local midnight after the known prices plus the chosen days. Always indicative: not in the totals.
- **Indicative:** the plan's actions stay as without the forecast; a second plan with it goes to the diagnostics (`planner.price_forecast.compare`: first action and expected cost with and without).
- **Take into account** (28-11: the level can be off, the trend is clear; mostly for the day after tomorrow): selectable now. The planner plans with the forecast days; blocks on forecast quarters stay indicative (not in the totals). In the diagnostics the prices of forecast quarters are left out of the timeline (private).
- **Backtest store:** one forecast run a day (after 06:00) in ZEPHYR's own storage, 120 days; private: diagnostics show only summaries (slots used, first/last, run time, reason) and the quality per day ahead (mean error, share inside the band, 30 days, against the real prices of the cost log).
- **Panel data:** `price_forecast` in the plan view (slots with market, low, high and all-in buy prices, source "jeroen.nl" with link, mode, comparison) for the dashed line with band; the chart itself follows in the UI chat. The planner plans again when the forecast sensor changes.
- Tests: reader, units, merge (Nord Pool wins, gap, stale, no known price), 92/100 quarters, the expensive Monday morning (charges Sunday night only with the forecast, not when low is under the break-even), HA indicative (actions unchanged, summaries only, run kept, repair issue). The test data are made up with the sensor's shape: the real forecast stays private.

### 0.8.85 — Diagnostics: energy balance per day and a price check against EnergyZero
- **Energy balance** (TOETS-besparing voorstel 6, `core/cost_checks.py`): per day of the last 7, charged × η_in − delivered ÷ η_out against the change of the battery's energy (ΔSOC × capacity); `suspect` when they differ by more than 0.3 kWh and 10 % of the throughput. Diagnostics `costs.energy_balance`.
- **Price check** (voorstel 4): the quarter prices of yesterday and today against EnergyZero's hour prices; an hour is listed when its mean differs by more than € 0.03 and 25 %, or one quarter by more than € 0.05 and 50 % (as 25-11 23:45). Interpolated prices are left out. Fetched when the diagnostics are downloaded, at most once an hour. Diagnostics `costs.price_check`.
### 0.8.84 — Battery efficiency (RTE): only from the first SoC on
- **Bug (28-11, RTE 65 % instead of ~86 %):** the efficiency counted all energy in the window but took the stored energy from the first quarter that had a SoC. The tester's cost log charged 4,96 kWh in the night of 25/26-11 before its first SoC (92 % after that charge), so that charge was counted twice as "put in". Now only the energy between the first and the last quarter with a SoC counts (a quarter's SoC is at its end). With his export: 83,5 % over 3 days (the set's own counters give 86 % over 7 weeks).
- **Days:** `week.efficiency_days` (from the first to the last quarter with a SoC). The card *Accu* on Plan shows *RTE 84 % · 3 dagen* while the cost log is shorter than 7 days; the screen Accu adds *(3 dagen)* to the efficiency.
- The per-day bars and totals still show all energy.
- Tests: charge before the first SoC and delivery after the last SoC do not count (core).

### 0.8.83 — Savings: the battery's content at the start and end of a period (day boundary)
- **Day boundary** (TOETS-besparing bevinding 2, SPEC-kosten §5): energy charged and still in the battery at the end of a period was counted as cost, its earnings fell in the next period; days and *Today* / *This week* swung with the state of charge. Now the battery's content is valued at what it cost (grid energy at its buy price, solar at the export revenue given up) and the change over the period counts in the battery saving (solar part in *Zon bewaard*, grid part in *Prijsverschil*). Over a longer period it adds up to 0.
- The pools keep `grid_value` (what the grid energy in the battery cost); before 0.8.83 that was not kept, so the grid energy in the battery at the update starts at the mean buy price of the last week. Per quarter `content` (solar and grid value after it); per day `content.start` / `content.end`, refreshed after a correction.
- Summary: `battery_content_change`, `battery_content_end`; `savings_battery`, `savings` and the sensors include the change.

### 0.8.82 — Plan: P1 value on the card Nu, RTE on the card Accu
- **Card *Nu*:** right of the action the P1 value, always in W with a sign (*+1.100 W · afname* in red, *−350 W · teruglevering* in green, within ±50 W grey). Same measurement as the flows below it.
- **Card *Accu*:** *RTE 86 % · 7 dagen* between the limits and the sets: the round-trip efficiency from `zephyr/battery_days` (same figure as on the screen Accu), *RTE –* with too little energy. Refreshed at most every 15 minutes.
- Tests: `p1Display` (vitest).

### 0.8.81 — Savings: what the solar panels saved, split (backend of OPDRACHT-besparing-zon)
- **Per quarter** (with a solar counter and a price): `solar_direct_value` (solar the house used directly × buy price), `solar_export_value` (export without battery × export price, bonus included) and `solar_bonus_value` (the solar bonus part). Direct + export = Z0 − Z1 = `savings_solar`. `Tariffs.bonus()` gives the bonus per kWh.
- **Day totals and summary:** the three sums, `savings_total` (solar + battery, only when every priced quarter has solar), `solar_direct_kwh`, `self_consumption` (share of the solar the house used, directly or later from the battery).
- **Panel data** (`savings_view`): per period `cost_no_solar`, `savings_solar`, `savings_total`, the three values, `solar_kwh`, `solar_direct_kwh`, `export_kwh`, `self_consumption`, `includes_solar` (null without solar); per day `savings_solar`. The screen follows in the UI chat.
- **Sensors** `sensor.zephyr_savings_today|month|year`: attributes `solar`, `battery`, `total`.
- **History:** once after the update the three values are worked out for all stored quarters from their stored prices and kWh, and added to the day totals. Days worked out from hourly statistics get them with the next run of *terugrekenen*.

### 0.8.80 — Cost log: quarters while HA was off, the history once, and always a price (steps 2 and 3)
- **HA was off** (eis 3): at the next close the missed quarters get a record (`last_closed` is kept). Import/export: interpolated between the quarter before and the rate after, scaled on the P1 counter difference over the whole interruption (which also sets this quarter's share, so the day equals the meter); the battery from the own counters' restart gap (T2), else interpolated; external solar only by day, scaled on the solar counter. Price from Nord Pool of that day, else filled. Status `estimated`, cause `ha_off`; diagnostics `costs.missed_quarters`. Longer than a month: not filled, logged.
- **History once** (eis 5): after the update the stored current month is filled once: missing quarters made, incomplete ones filled between their neighbours, missing prices interpolated; the month is evaluated again and its days are summed anew. Diagnostics `costs.history_filled`.
- **Always a price** (eis 2): no price at closing → between the last known price and the next one on the sensor (else the 7-day mean), `price_source: interpolated`, counted at once. Retried at every quarter and on every update of the price sensor; after an hour EnergyZero's hour price. A real price replaces the guess and the cost log is evaluated again from there (`reevaluate` now also replaces the price and corrects import/export).
- **Midnight:** test for 23:45–00:45 with a sensor that rolls `raw_today` over at midnight: 23:45 keeps the price it opened with, 00:00–00:45 the new day's. The 0.379 of 25-11 could not be reproduced without that night's sensor data; a wrong price there would now at least be replaced only by a real one, never left empty.

### 0.8.79 — Cost log: unmeasured parts of a quarter are filled (step 1 of OPDRACHT-onvolledige-kwartieren)
- **The coverage follows the source.** With the own energy counters (`battery_source: counters`) the battery part of a quarter is complete, also when the set's power readings had a gap; such quarters no longer count as incomplete (the bulk of the "7 of 57" on 28-11).
- **Fill instead of leaving out** (`core/quarter_fill.py`): a flow measured over less than 95 % of the quarter (P1 away without meter counters, set readings away without own counters, no solar counter reading) gets the missing part filled: between the neighbour quarters; at closing time the quarter's own rate stands in for the next quarter, and once that closed the fill is redone between the real neighbours (`reevaluate`). No neighbours: the own rate, else the mean of the same quarter over 7 days. Solar only in daylight.
- **Per quarter:** `status` (`measured` / `estimated` / `missing`), `fill` (method per flow: `interpolated`, `own_rate`, `history`, `counter`), `fill_kwh`, `fill_causes` (`p1`, `set`, `solar_counter`), `measured_share`, `solar_ext_kwh`. A quarter corrected after a counter gap (T3) becomes `estimated` with method `counter`. `missing` only when nothing could fill it; only then the amounts are too low.
- **Totals:** per day `estimated`, `incomplete` (= missing), counts per cause and method and the kWh added per flow. Sensors and panel data: `estimated_quarters`, `missing_quarters`, `price_interpolated_quarters`; `incomplete_quarters` now counts only missing quarters (and those without a price). Diagnostics: `costs.fill_by_day` for the last 7 days.
- Next steps: quarters while HA was off (step 2) and the price always filled (step 3).

### 0.8.78 — Planner: its memory survives a restart
- **Bug (28-11):** a save of the planner scheduled before it loaded its store at the start (a plan run asked for while Home Assistant was still starting) left a pending write, and `Store.async_load` returns a pending write instead of the file. The planner so loaded its own empty start state, and every restart lost the calibration count (the 21 days began again at each start), the consumption profile (filled again from the recorder), the price reserve and the expectations for tomorrow.
- Saves before the load are now held back and done right after it; the start of a new calibration count is saved at once.
- Test: a save before the start, then a restart across a quarter: the calibration count and the profile stay.

### 0.8.77 — Settings: amounts in the fields, no counters in the menu, better info texts
- **Menu:** no more *x gewijzigd* per group; the orange dot on a changed field stays.
- **Tariffs from the supplier's table:** the greyed-out fields show the amount in use (e.g. *Opslag inkoop* 0,01653 instead of 0); the line *in gebruik: …* is gone. With own tariffs the fields show and edit your own values as before.
- **Info texts (i) for all 38 fields** rewritten (NL and EN, `VOORSTEL-tooltips.md`): what to fill in, where to find it, a common value or example (e.g. *Btw*: statutory rate, 21 % in the Netherlands), and what higher or lower does. No internal decision codes any more. *Energiebelasting* shows the amount in use in its text.
- Tests: `controlValue`, info text with the amount in use (vitest).

### 0.8.76 — Second controller: no false alarm for a set catching up, every mismatch in the log
- **False alarm (28-11):** ZEPHYR sent A and a few seconds later B; a slow set still showed A. Only "still the limits from before B" counted as not yet applied, so A counted as foreign, and twice in 5 minutes stopped live control. A report equal (within 20 W) to a command ZEPHYR itself sent in the last 30 s now counts as a set catching up. The writer keeps its last 6 limits for this.
- **Every mismatch in the 48-hour log** as event `foreign_report`, also when it does not stop live control: set, limits sent and reported, seconds after the command, the limits before, the last commands with their age, the age of the report, smartMode sent/reported, acMode, acStatus, packState, SOC, power and the number of mismatches in the window.
- Tests: the earlier-command check; the second-controller test checks the two log events.

### 0.8.75 — Log over 48 hours, kept over restarts
- The control log (decisions on a change of setpoint or reason, and events such as live, shadow, calibration and a write test) covers the last 48 hours instead of the last 500 lines, and survives restarts and updates. Until now a restart emptied it, so the reason for something before the restart was gone (28-11).
- Once a minute the new lines are appended to one file per UTC hour under `.storage/zephyr_log/<entry>/`; files older than 48 hours are removed. Appends keep the disk writes small (a Store rewrites its whole file). On a stop of Home Assistant and at an unload the rest is written; a reload reads the files only after that.
- At most 40 000 lines (about 6 MB). Diagnostics: `control.decisions` holds the whole 48 hours (was the last 200), `control.log` gives `since`, `lines` and `from_before_start`. The panel's *Gebeurtenissen* now also shows events from before a restart.
- Tests: the log over a reload (HA), removing old files and skipping broken lines.
### 0.8.74 — Live control: resume does not give up, the reason for shadow is kept
- **Bug (28-11):** after a restart ZEPHYR tried to go live again for 10 minutes. When the P1 or a set was not there in time it gave up: the switch stayed off and that state was saved, so the next restart did not resume either. Now:
  - the switch keeps what the user wants (`wanted_live`) apart from its state, over restarts; a start that cannot go live yet keeps that wish;
  - after 10 minutes the repair issue `live_not_resumed` comes as before, but ZEPHYR keeps trying every 30 s and goes live by itself; the issue then disappears.
  - Switching off by hand or a second controller (L4) turns the wish off; those stay off.
- **Why live stopped, kept over restarts:** the last 20 switches between live and shadow with time and reason (`user`, `resumed`, `unload`, `second_controller` with the limits sent and reported, `not_resumed` with the blockers, `ha_restart`) in Store `zephyr.<entry>.live`. In diagnostics under `control.live.history` (with `wanted`), and as attributes `last_shadow_at`, `last_shadow_reason`, `wanted_live` and `resuming` of `switch.zephyr_control`.
- Tests: resume after more than 10 minutes, the wish over a restart (both ways), the history over a restart, the reason for a second controller.
### 0.8.73 — Installation device: *ZEPHYR Applicatie*
- The installation device (the one HA lists under *Apparaten die niet tot een sub-item behoren*; that heading is HA's own) is now called **ZEPHYR Applicatie** (EN *ZEPHYR Application*, a translated device name) with type **Regeling en planner** (EN *Control and planner*; was *Installation*). Display names of its entities follow (*ZEPHYR Applicatie Modus*).
- **Entity ids do not change:** existing ones stay as registered; a new installation still gets `zephyr_…` (the installation entities suggest `zephyr_<English name>` themselves, `InstallationIds`), not `zephyr_applicatie_…`.
- Tests: name, type and ids in English and Dutch (HA).

### 0.8.72 — Diagnose: tidier layout
- **Top:** one wide bar with *Diagnose downloaden* and *Kostenlogboek exporteren*.
- **Planner:** *Plan tegen werkelijkheid* and *Verbruiksprofiel* side by side and equally high; *Apparaatprofielen* below over the full width.
- **Meting en set:** *Energietellers* on the left; *Korte pieken* with *Schrijfacties* (now its own card, was inside the download card) on the right. The gaps list shows the last 5, with *Toon alle n gaten*.
- **Logboek:** *Gebeurtenissen* over the full width. Two columns from 900 px, one below.

### 0.8.71 — Accu: the inverter in the summary, what the battery did per day
- **Summary:** *Warmste accu* is replaced by *Omvormer* (the set's enclosure temperature; with more sets the warmest).
- **What the battery did per day · last 7 days** replaces *Celverschil per dag* (at full the cells always differ a lot, so the grid was red every day and said little). Per local day from the cost log's closed quarters: a bar with charged up (solar / grid) and delivered down (house / grid) on one scale, and rows *Geladen*, *Geleverd*, *Cycli* (delivered ÷ usable capacity between the limits) and the lowest–highest SoC. Below: the week with charged (solar · grid), delivered, cycles, round-trip efficiency (delivered ÷ charged, corrected for the change in SoC; shown only from 2 kWh and between 50 and 98 %) and the mean price of what went from the grid into the battery.
- New websocket command `zephyr/battery_days` (core `battery_days.py`); the cell balance per pack stays in the pack cards and the summary.
- Tests: `battery_days` (core: routes per local day, SoC range, efficiency with the change in storage, hourly backfill skipped), the command (HA), `dayBars` and the inverter in the summary (vitest).

### 0.8.70 — Stroom: *Regeling* and *Nul op de meter* swapped
- *Regeling · laatste 10 minuten* now comes before *Nul op de meter vandaag*: on a wide panel the regulation chart gets the wide column under the house picture (it was hard to read in the narrow one), *Nul op de meter* moves to the narrow column. On a phone *Regeling* comes first.

### 0.8.69 — Panel: card Nu without double figures, version in the header, spread vs. the mean
- **Card *Nu*:** below the action the flows now, from one measurement and in the same words as on *Stroom* (*Accu 440 W → huis · Net 10 W → huis*). The separate *Net* line is gone (it came from a later reading than the control's sentence, so two grid figures could differ). The control's sentence shows only when it adds something (full/empty, blocked, P1 problem, temperature, calibrating …); problems in the warning colour. Sentences that repeat the action (*Levert … aan het huis*, *Laadt … uit zonne-overschot*, *Plan: …*) are hidden.
- **Header:** *Stuurt* is now *Actief* (EN *Active*). The clock is replaced by the running version (`panel.py` passes it in the panel config). When HACS has a newer version (its update entity, found by the release URL), admins get a button *Update x*: after confirming, `update.install`; with a link to the release notes. Once installed but not yet running: *Herstart nodig* (restart HA after confirming). Others see the version and *update x* as text.
- **Snel laden / Snel ontladen** buttons removed from *Plan* (left over from the first test scenario); the modes themselves stay.
- **Spread** in the price row: the highest price above the day's mean in % (was: above the lowest). Example 28-11: mean € 0,36, highest € 0,41 → 14 % (was 26 %). Mean around zero or below: the difference in euro.
- Tests: `nowNote`, `zephyrUpdate`, `versionState` (vitest); the SOC-line test for *Morgen* no longer depends on the time it runs.

### 0.8.68 — Calibration safety net (SPEC-planner §3.5)
- ZEPHYR remembers when the battery was last full (SOC ≥ 99 %, or the set's own calibration — `socStatus` 1 → 0 — ended), kept over restarts. New setting *Planner: calibration after days* (default 21, 0 = off).
- From half that period on the planner gets a growing incentive (up to €0.30) to reach 100 % when it is cheap (solar, a cheap night hour); from the last day on it is a hard requirement (€2), so the planner picks the cheapest moment in the horizon. "Reached" counts anywhere in the horizon, not only at its end (a second layer in the planner).
- While a calibration is due, the set's upper SOC limit is 100 % (flash write, cause `calibration`); once full, ZEPHYR does not deliver from the battery until the set finished calibrating, at most 2 hours; then the user's limit returns and the count restarts.
- Diagnostics `planner.calibration` (last full, days, penalty, active, resting, set calibrating) and the decision log (`calibration_on`/`_off`).

### 0.8.67 — Buffer refilled when it pays (B37)
- The buffer is now a **reserve at the bottom of the battery** instead of a smaller battery: the planner never plans to deliver from it, but sees how full it is and refills it. Energy in the buffer is worth the mean buy price of the horizon (× discharge efficiency), so the planner charges it from the grid only in an hour that is clearly cheaper (with the grid-charge threshold and wear as before); solar fills it for free. Planned delivery stops at min_SOC + buffer as before; the regulator may still use the buffer when the load is higher than expected.
- Plan state attribute and diagnostics `buffer`: size and content (kWh), *short*, and when and how it is refilled (`refill_at`, `refill_by` grid/solar), or `reason: no_cheap_moment` when it is not refilled in the horizon ("buffer not refilled").
- With a buffer of 0 % nothing changes.

### 0.8.66 — Settings: fields only when they apply
- A field can have a condition (`show_if` in `settings_schema.py`, sent by `settings/get`): the panel shows it only when another field, as entered and before saving, has a given value; otherwise it is hidden (not greyed out) and its stored value is kept, so switching back brings it back.
- *P1-sensor* only with P1 source *one sensor*; *P1 afname* and *P1 teruglevering* only with *two sensors* (testers: one P1 sensor, two empty fields). The three inverter fields only with *ZEPHYR knijpt af* (replaces greying them out, SPEC-ui-planner §2.3). The air-conditioner climate entity and its modes only when the energy counter is filled in.
- Hidden fields are left out when saving, so a wrong entity in a hidden field never blocks saving. A climate entity without the counter is now kept instead of refused in the panel (it is hidden and not used); the options flow of HA still asks for the counter and is unchanged.
- Tests: every condition names an existing field and choice (HA); visibility while switching, `*` = filled in, hidden fields not saved (vitest).

### 0.8.65 — DSMR version found via the meter counters or by name
- Diagnostics `control.p1_profile.dsmr_version`: besides the P1 sensor's own device, ZEPHYR now looks on the device of the meter counters for the cost log (a P1 power sensor can be a template, e.g. `p1_meter_dsmr_version` of a HomeWizard), and last for the one sensor whose id ends in `dsmr_version` (DSMR integration: `sensor.dsmr_version`). Several by name: left unknown.

### 0.8.64 — P1 profile: slow meters (DSMR 4) without the step filter
- **P1 profile** from the measured meter interval (OPDRACHT-p1-profiel): fast (≤ 2 s), medium (≤ 7 s), slow (≤ 25 s), too slow. Medium until 10 intervals are known; a change only after 10 minutes in the new range and 20 % past the bound (slow → medium below 5.6 s).
- **Slow profile:** the step filter (B20) is off. With one sample per 10 s it held a real rise for a whole extra sample; on such a meter a boiling-water tap's peak is mostly not seen anyway.
- **Times follow the interval:** *P1 stale* after 3 × the interval (was 2.5 ×; a DSMR 4 gap of 20 s no longer comes close), the check for a second controller over at least 2 samples. Lost after 6 × and the hold at a balanced P1 stayed as they were; one decision per new sample and the slow control (B26) too.
- **Diagnostics** `control.p1_profile`: interval, samples, profile and since when, step filter on/off, the times in use, *P1 stale* per 24 h, timestamp source, and the DSMR version of a HomeWizard P1 meter.

### 0.8.63 — Appliance plugs: only real runs leave the house profile
- Since 0.8.54 all energy of an appliance's plug was taken out of the house profile; on a plug that also feeds a boiling-water tap (a dishwasher plug with a Quooker), the tap's pulses left the profile too, while nothing plans them. Now only **real runs** count: live, an on-period counts once it lasts 10 minutes (then from its start, ending after 5 minutes off); the first fill from the recorder uses the energy per hour of the runs found in the plug's history (the planner waits up to 30 s for them). Short pulses stay house use.
- **Appliance without a plug:** its usual runs are already in the house profile, so a planned run now counts for half on top of it (SPEC-geplande-verbruikers §3.2). The run's full kWh is still shown (`kwh`), with `counted_kwh`.

### 0.8.62 — Solar forecast from the Energy dashboard
- Without a forecast sensor, ZEPHYR now takes the solar forecast of Home Assistant's **Energy dashboard**: every forecast integration set there (Forecast.Solar, Solcast, Open-Meteo, Helios Forecast if it provides one, …), summed over the solar sources. Read at the start and every 30 minutes. Per hour (or the source's own step) and without the 10/90 % bounds; Solcast via its sensor stays the richer choice (half hours and bounds, B32).
- The planner and the day-ahead history (23:00, B31) use the same forecast; its source is in the diagnostics (`planner.inputs.solar_forecast_source`, `solar.forecast_source`, `energy:<integrations>`).
- Settings text for *Solar forecast* says what an empty field does.

### 0.8.61 — Settings suggest sources by integration
- **P1:** a power sensor of a smart-meter reader (DSMR, DSMR Reader, P1 Monitor, SlimmeLezer, the HomeWizard P1 meter — not its plugs) is suggested whatever its name; per-phase sensors are skipped. The name hints stay as fallback.
- **Solar counter:** a production counter of an inverter integration (SolarEdge, SolarEdge Modbus, Enphase, Fronius, SMA, Growatt, Huawei, GoodWe, Solax, Sungrow, Solarman, FoxESS, APsystems, Hoymiles, OpenDTU) wins over a name match; forecast sensors are skipped.
- **Meter counters for the cost log:** without per-tariff counters, the import and export total of a meter reader (e.g. HomeWizard P1).

### 0.8.60 — Prices from Home Assistant's own Nord Pool integration
- The price sensor may now also be the **current price of the Nord Pool integration that ships with Home Assistant** (until now only the HACS Nord Pool with `raw_today`). ZEPHYR fetches today and tomorrow with the action `nordpool.get_prices_for_date` (bare price per MWh, converted to €/kWh) at the start, when the sensor appears and every 15 minutes while a day is missing (tomorrow around 13:00); a new day starts a new plan. Control, planner, cost log, curtailing and the panel read them as before.
- Settings suggest that sensor when there is no HACS Nord Pool. Diagnostics: `prices` (area, days, last error).

### 0.8.58 — Stroom: flows on an own picture
- On an own picture, place the item *Huis* (the meter cupboard) with its spot: then every flow runs through that spot like the main line on the default picture: roof and shed panels, battery and grid to *Huis* (battery and grid reverse when charging or exporting), and from *Huis* to the floors and the charge point, with moving dots and the colour of the biggest source. Each box then only points at its spot with a thin line.
- The *Huis* box shows the total, the rest and the flows in words. Without a *Huis* spot the picture works as before.
- Test: the line from a spot to *Huis* (vitest).

### 0.8.57 — Stroom: all power flows on the house picture
- New default picture: the floors moved right so a **main line** runs between the house and the floors. Every source runs to it (battery and shed panels along the top, roof panels straight across, grid from the *Net* box); from it branches go to floors with a measured consumer, into the house (the rest, labelled *Overig*) and to the charge point. Moving dots show the direction: battery charging/delivering and grid import/export reverse their line (27-11: the battery's 540 W "went nowhere").
- The main line, its branches and the *Huis* box take the colour of the source that supplies the most now (sun yellow, battery green, grid red); another source takes over only when it is 50 W bigger. Grid is red now.
- Watts on the lines (*540 W → huis*, *200 W → net*), and the flows in words in the *Nu* box (*Zon 3,2 kW → huis 600 W · accu 2,4 kW · net 200 W*).
- *Overig* is no longer put on the 1st floor: a new *Huis* box shows the total and the rest; on an own picture *Huis* is an item to place.
- Tests: the dominant source with its margin and the flows per source (vitest).

### 0.8.56 — Energy counters saved from the event loop (flaky tests fixed)
- The energy counters' save every 5 minutes was given to Home Assistant as a plain lambda; HA ran it in a worker thread, which scheduled the store's timer on the event loop from there. The loop's timer heap is not thread-safe: now and then it broke with "list changed size during iteration" (the known flaky HA test, a different test each time; in a running HA possibly a rare error in the log). Now a `@callback` method on the event loop.
- HA tests: a guard fails any test in which a timer is scheduled from another thread.

### 0.8.55 — Write and relay counters over a restart; no 0 W at a restart
- **A restart of Home Assistant no longer sets the sets to 0 W** while live: they keep their last command and ZEPHYR takes over again after the start (B35, B47). 0 W opened the relay and drew from the grid for the minute of the restart. A real stop still writes 0 W.
- **Counters kept over a restart** (OPDRACHT-tellers-relais-flash): the write and relay events of the last 24 hours and the totals per day (7 days) are stored (`zephyr.<entry>.writes`, every 5 minutes, at a stop and an unload). The 1 h and 24 h windows run on after a restart.
- **Live, a write counts once the set accepted it**; a queued command that a newer one replaced counts as `superseded`. RAM + flash now match `writes.ok`. In shadow mode the counters stay what ZEPHYR would send.
- **Relay in three kinds:** `relay` (changes of `acStatus` in the reports, as before; the last one is kept over a restart), `relay_commanded` (commands that turn the direction against the reported `acMode`) and `pack_state` (changes between idle, charging and delivering). Per day `relay_mismatch` when relay and commanded differ by more than 2.
- **`flash_by_cause`** with every cause, also at 0: standby, SOC limits, `startup` (SOC limits when a set is first seen), `gridReverse`, write test. Per day in `days`.
- The decision log's `sent` is only true when commands were really sent.

### 0.8.54 — Appliance plugs left out of the house profile
- The consumption profile no longer holds what the appliances on a smart plug used (B36): planned runs are added on top, so a planned wash was counted twice. Live, every closed quarter subtracts the plug energy (integrated from the plug's power); the first fill from the recorder subtracts the plugs' hourly mean power (an hour without plug statistics counts as 0). Vacation hours keep the plugs in, as before.
- When the set of plugs changes, the profile is filled again from the recorder once (like a changed air-conditioner counter, B41). Appliances without a plug (e.g. a dishwasher) leave the profile as it is.
- Diagnostics: `planner.appliance_plugs`.

### 0.8.53 — Stroom: own picture
- *Instellingen → Apparaten → Plaatje op Stroom*: choose *Standaard huis* or *Eigen afbeelding*. An own picture (JPG, PNG or WebP) is scaled down in the panel (max 1800 px wide) and stays in this Home Assistant (`.storage`), never in the repo; it is served only to logged-in users (signed URL).
- Placing: pick an item (roof and shed panels, battery, grid, charge point, the four floors), tap where its box goes, then where its line connects; the next unplaced item follows. Items can be hidden or placed again; positions are kept as fractions, so another picture of a similar layout keeps them.
- On *Stroom* each placed item gets its box and a line with one bend to its spot (only drawn with power); the card keeps the picture's own proportions and still fits the screen.
- Tests: upload, refusing a non-image, clamped positions, serving only with a login, removing (HA); the line and the next item to place (vitest).

### 0.8.52 — Stroom: clean house picture, cards line up
- New base picture without lines or text (no more smudge on the roof), widened on the right so each floor has its box next to it. Every line runs from its box to its spot (panels, battery, meter, car, floor) and is only drawn with power.
- Wide panel: the *Nu* card is as high as *Energie per route* and *Verbruikers vandaag* together, so the bottoms line up (27-11, 90 % zoom).

### 0.8.51 — Stroom: house picture fits the screen
- The *Nu* card (picture and totals bar) is never taller than the screen; the picture shrinks with its proportions (27-11: the bar fell off the screen).
- Wide panel (≥ 1200 px): the picture on the left, *Energie per route* and *Verbruikers vandaag* next to it.
- Text in the boxes has a minimum size (11 px); a box grows instead of cutting text. Below 680 px picture width the boxes give way to the list, as on a phone.
- A line without power (< 10 W) is no longer drawn: the faint line over the picture looked blurred. Arrows go with their line.

### 0.8.50 — Stroom: the house picture as *Nu*
- *Stroom* opens with an illustrated house (a generic illustration, not a real house) instead of the flow diagram: straight power lines from the roof panels, the panels on the shed, the battery, the grid and the charge point, with a box per floor (*Zolder*, *1e verdieping*, *Begane grond*, *Schuur*) showing the consumers on it and their power now; arrows towards a floor show power going in. Lines glow and move from 10 W.
- The battery box names the set: product and packs, e.g. *SolarFlow 2400 Pro + 3 × AB3000L* (no serial numbers).
- A bar under the picture: sun, battery, consumers, charge point, grid import and export.
- On a phone the boxes on the picture give way to a list below it.
- Tests: consumers per floor in vitest, the battery label in the HA test.

### 0.8.49 — Curtailing at a negative export price in the panel; entity picker
- *Plan* (SPEC-ui-planner §2.1): a negative export price is drawn in red below the zero line (and in the legend); a quarter in which the planner curtails gets a crossed-out panel mark; the tooltip says what happens ("Terugleverprijs −€0,04: zonoverschot 0,6 kWh wordt afgeknepen" or "Teruglevering kost €0,03 (geen afknijpen ingesteld)"). With curtailing off and negative prices ahead: one notice with the hours and the expected cost, and a link to the setting.
- *Stroom*, *Nu* (§2.2): while curtailing, the solar node says *Afgeknepen tot 45 %* or *Omvormer uit*, the battery *Teruglevering geblokkeerd*.
- *Instellingen → Planner* (§2.3): the three inverter fields under *Omvormer buiten de sets (kies één)*, only usable with *ZEPHYR knijpt af*; a warning when a limit is set without the rated power.
- **Entity picker** for all entity fields: its own list (instead of the browser's `datalist`, which shows nothing in the Android app and only matches the start in Safari), filtering on any part of the name and the id, with arrow keys and Enter; an id of another domain says which domain the field expects.
- Text fixes (§5) in the panel and in HA's options.
- *Morgen* on its own (27-11): no *nu* mark and no highlighted first quarter (now is not in view), and the SOC line starts at the first quarter's value instead of the SOC now.
- Tests: negative prices ahead, search and wrong domain, the view *morgen* in vitest.

### 0.8.48 — Plan: 48 hours fast again
- 27-11: the Plan screen, and above all *48 uur*, reacted slowly. Measured in the test page: switching to 48 hours took ~3.7 s, now ~30 ms.
- Cause: finding the start of the second day looked up that day once per quarter (192 × 192 date formats), and every date format created a new `Intl.DateTimeFormat`.
- Formatters are now cached (`format.dateFormat`, `format.numberFormat`), and the second day is looked up once.

### 0.8.47 — Diagnose: short peaks and appliance profiles
- Card **Korte pieken** (B20, SPEC-ui-planner §3): energy from the grid during the short peaks ZEPHYR does not follow, today (kWh and count) and the mean per day, with bars for the last 14 days and an explanation behind (i).
- Card **Apparaatprofielen** (SPEC-ui-planner §1.3): per appliance learned or standard profile, runs seen, kWh and duration per run, plug yes/no, running now, and the learned profile as a small chart (W per minute). Empty: where to add appliances.
- Tests: short-peak figures in vitest.

### 0.8.46 — Plan: appliance buttons; Instellingen: Apparaten
- Under *Prijzen en plan* one button per appliance (B36). A tap plans a run in the appliance's window; the washing machine goes 1× → 2× → off, the others 1× → off. Nothing planned: the expected cost of one run (cheapest start in the window at the quarter prices). Planned: the advised start(s), the cost of the run(s) and how much cheaper than starting now; a dryer planned along shows *na de was*.
- Planned runs appear in the chart as bars under the solar lane (a fixed start with a lock); the tooltip shows the appliances' kWh in that quarter.
- *Instellingen*: the group *Huis in beeld* becomes **Apparaten**: per appliance *Niet vóór* / *Klaar om* (the window), floor and shown on *Stroom*; for a dryer **Altijd na de was**.
- Dryer *Altijd na de was* (`after_washer`, also in the appliance's options in HA): planning the washing machine plans one dryer run after the last wash (if none is planned yet); clearing the washing clears that dryer run too.
- A run's `cost` and `cost_now` are now the run's own cost (the plan with the run minus without it), not the whole plan's.
- New `zephyr/appliances/update` (admin): window and `after_washer` per appliance from the panel, one reload. `zephyr/appliances` gives `after_washer`.
- Tests: run cost as its own share; dryer along and cleared with the washing, settings from the panel; buttons, estimate and run bars in vitest.

### 0.8.45 — Stroom: consumers today; Instellingen: house view
- *Stroom*: the card *Airco vandaag* becomes **Verbruikers vandaag**: kWh today per appliance with a plug (B36 appliances) and the airco (B41), largest first, with the power now when it runs, then *Overig huis* (house today minus the consumers). Below: the airco's sun/grid split and cost, and the house total.
- kWh today per plug is integrated from its power (W or kW; a reading counts until the next one, split at midnight, unavailable stops counting); kept over a restart on the same day. The airco's kWh comes from the cost log.
- *Instellingen* has a group **Huis in beeld**: per consumer shown yes/no and its floor (attic, first floor, ground floor, shed, outside), for the house picture that follows. Defaults: washer and dryer on the attic, the rest on the ground floor.
- `zephyr/stroom` gives `devices` and `rest_today_kwh`; `zephyr/settings/get` gives `house`; new `zephyr/house/layout` (admin). `core/devices.py` (`DayEnergy`), `stroom_devices.py` (store `zephyr.<entry>.house`).
- Tests: energy per day (midnight, unavailable, restart); in HA a plug of 2 kW for half an hour and a floor set from the panel; rows and names in vitest.

### 0.8.44 — Notice for entities of another Zendure integration
- A repair notice lists every setting that uses an entity of another Zendure integration (by integration, device maker or a `zendure` entity name), with what to use instead: set PV is read by ZEPHYR itself (otherwise counted twice), the inverter's counter for solar energy, the smart meter for P1 and cost counters, `sensor.zephyr_energy_charged`/`_discharged` for the battery. Checked at start and after every settings change.
- Diagnostics: all options and the list `foreign_entities`.

### 0.8.43 — Panel data for appliances, curtailing and short peaks
- New websocket commands `zephyr/appliances`, `zephyr/appliances/plan` and `zephyr/appliances/clear` (one run by index, one appliance, or all) for the panel (SPEC-ui-planner §4.1). The view gives per appliance the profile (watt per minute when learned), window and plug, and per planned run the advised start and saving.
- `zephyr/plan`: per future quarter `curtail_kwh` (surplus the planner counts as curtailed at a negative export price) and `export_cost` (what exporting it costs when nothing curtails); `curtail_mode` in the head.
- `zephyr/subscribe` (`now`): `curtail` (active, percent, switch, export blocked) and `appliances_revision`; appliance changes now trigger an update.
- `zephyr/events`: `peaks`, the short peaks per day the step filter left to the grid (B20).

### 0.8.42 — Live control stays live after a restart
- **A new installation starts in shadow mode** (as before). **Once you switch live control on, it stays on**: after a restart or reload of Home Assistant ZEPHYR goes live again by itself as soon as it can (P1 reporting, sets online), trying every 5 s for up to 10 minutes. If it cannot, it stays in shadow mode and shows a repair issue *ZEPHYR did not resume live control* with the reasons. Switching it off yourself stays off.
- The test-phase setting *Live control off after a restart* now defaults to **off**, and is turned off once for existing installations (config entry 1.2). Switch it on again to keep the old behaviour.
- Tests: new installation in shadow, live after a restart, the setting on, a set that stays away, the migration.

### 0.8.41 — Planned appliances: dishwasher, washing machine, dryer (B36)
- **New subentry *Appliance*** (ZEPHYR → Add appliance): name, kind (dishwasher, washing machine, dryer heat pump / condenser, other), optional smart-plug power and energy sensor, standard window (*from* — empty = from now — and *done by*; a time before the start = the next day). Dishwasher defaults to now → 07:00, the others 08:00 → 20:00.
- **Per appliance:** `button.zephyr_<name>_plan` (one run in the standard window; press again for another), `button.zephyr_<name>_clear`, `sensor.zephyr_<name>_planned` (number of runs; windows, kWh per run, profile source), `sensor.zephyr_<name>_best_start` (timestamp; cost, cost when started at once, saving, all starts) and, with a plug, `binary_sensor.zephyr_<name>_running`. Actions `zephyr.plan_appliance` (runs, start after, done before, fixed start) and `zephyr.clear_appliance`.
- **Planner:** every planned run gets the start that makes the **whole plan** cheapest (battery, solar, prices; candidates every 15 min in the window; a later start only when it saves at least €0.02), runs of one appliance one after another, a dryer after the planned wash. The plan then counts the runs in the expected use (timeline `appliances`). Battery energy left at the end of the horizon is valued at the mean buy price, so a late run on the battery does not look free.
- **Profiles:** first estimate per kind; with a plug, learned from the **recorder history at once** (raw history of the last 10 days) and from every later run (median per minute after 3 runs, last 20 kept). A run seen on the plug in its window fulfils the planned run; planned runs disappear after their window.
- Not yet: subtracting the appliances from the learned house profile (so typical runs stay in it and an announced run counts on top), automatic start, the panel card (UI chat).
- Diagnostics `appliances`. Tests: profiles, run detection, learned profile, windows, best start, two washes in a row, dryer after washer, the planner on solar; in HA the buttons and action, a run on the plug, learning from the recorder.

### 0.8.40 — Inverter power limit at a negative export price
- With *ZEPHYR curtails*, new optional settings **Inverter power limit** (a number entity in %, e.g. `number.solaredge_modbus_active_power_limit`) and **Inverter rated power** (W).
- While the export price is negative ZEPHYR sets the limit every 10 s so the inverter produces what the house and the batteries take: wanted production = solar now (solar power sensors) + measured grid power − 50 W, plus the power the sets could still charge (not when full), as % of the rated power. Written only on a change of at least 2 % (or to 0 / 100 %); back to 100 % when the price is no longer negative. Not fully off, because the import price is often still positive then.
- The planner counts the surplus as curtailed with a switch or with this limit (both need *ZEPHYR curtails*).
- Diagnostics `curtail`: `number_set`, `rated_w`, `limit_written`. Engine: `p1_now` (measured grid power).
- Tests: the wanted % and when to write; in HA the limit at a negative price and back to 100 %.

### 0.8.39 — Diagnose: energy counters
- New card **Energietellers** in Diagnose for ZEPHYR's own counters per set (SPEC-tellers T1/T2): charged, delivered and solar (kWh since the start), the part filled in after gaps (kWh and %), failed reads, an open gap (set unreachable or restart), and the latest gaps with duration, method (interpolated / from the state of charge / nothing to fill in) and kWh. With more sets also the installation's totals.
- `zephyr/events` gives `energy` (the counters' diagnostics).
- Tests: estimated share and gap order in vitest.

### 0.8.38 — Stroom: card Regeling, last 10 minutes
- New card on *Stroom*: the last 10 minutes of the controller, one sample per second.
  - Top: P1 against its target (0 W, or the airco), with the ±50 W band.
  - Bottom: the setpoint asked of the sets (dashed) and the battery power measured (+ charging).
  - Time ZEPHYR did not steer to zero is shaded.
- Below the chart: median recovery after a peak (> 150 W, back within the band), mean difference between asked and actual battery power while steering, number of peaks.
- *Stroom* refreshes every 5 s while open; on a phone the chart is drawn narrower so the labels stay readable.
- `zephyr/stroom` gives `regulation`; `core/stroom.RegulationLog`.
- Tests: window and one sample per second, peaks and recovery with an airco target; chart helpers in vitest.
### 0.8.37 — Short peaks counted (PLANNING 1.3)
- The step filter (B20) leaves short peaks (a boiling-water tap, a kettle) to the grid for up to 10 s; ZEPHYR now counts the energy of those peaks: the part of the grid power the controller did not see while a peak was held (not while charging, where the filter does not apply).
- Diagnostics `control.p1_filter`: `peak_kwh` (since the start), and per local day `kwh` and `holds` (last 14 days, in memory). Basis for the panel (Besparing) later.
- Tests: a 2 kW peak of 6 s counted; per day in the HA diagnostics.

### 0.8.36 — Solar now from inverters the sets do not see
- 27-11: *Nu* showed sun 0 W at noon, because ZEPHYR only knew the PV on the Zendure set. The house was too low by the same amount.
- New option **Zonnepanelen-vermogen** (Instellingen → Bronnen, also in the options flow): one or more power sensors (W or kW) of inverters that are not on a set, e.g. SolarEdge. They are added up and added to the sets' PV. Live, no reload. ZEPHYR's own sensors are skipped (the sets' PV is already counted).
- Without a power sensor ZEPHYR estimates the power from the solar energy counter (step / time between steps, fading out when the counter stops); *Nu* then says *geschat*.
- `now` gives `solar_sets_w`, `solar_external_w` and `solar_estimated` next to `solar_w`.
- Tests: W/kW, unavailable sensors, counter estimate; in HA two inverters added to the sets' PV.

### 0.8.35 — Surplus solar at a negative export price (PLANNING 1.1/1.2)
- **Planner:** surplus solar at a negative export price now **costs money** unless something curtails it. Before, the planner assumed it was always curtailed, while a SolarEdge (or any inverter outside the sets) simply keeps exporting. Now it makes room in the battery before such hours when that pays.
- **New setting** *Surplus solar at a negative price* (planner): **Off** (default; exported, costs money) / **Another system curtails** (e.g. an export limiter with its own negative-price mode; the planner counts the surplus as curtailed) / **ZEPHYR curtails**.
- **ZEPHYR curtails:** at the start of every quarter with a negative export price (market price with the tariffs, as in the cost log) ZEPHYR blocks export of the sets' own panels (`gridReverse` 2, back to 1 afterwards; only on a change, at most once a minute, counted as a flash write and riding along with a command of the same step) and turns on the new optional **inverter curtail switch** (off again after). A template switch can drive any limiter or script. Without a switch only the sets' panels are blocked and the planner still counts the inverter's surplus as exported.
- With saldering (2026) the export price includes the energy tax and is rarely negative (48 quarters in the 2026 prices); without saldering (2027) it was 308 quarters.
- Backtest 2027 rules (2-2 to 18-11-2026, learned use, Solcast, wear €0.03, nothing really curtailed): the planner that knows the surplus costs money €245.33 incl. wear, the old assumption €246.19 (−€0.86/year, 3 fewer charge starts). Small, as expected from the few negative quarters. `tools/backtest.py --curtail` plans with the old assumption.
- Diagnostics: `curtail` (mode, export price now, negative, blocked, last error).
- Tests: planner step and choice with and without curtailing; `gridReverse` in the engine (once, again after 60 s, riding along); in HA the switch and `gridReverse` at a negative price and back.

### 0.8.34 — Screen Stroom
- New screen **Stroom** after *Plan*, with four cards:
  - **Nu:** the live flow between sun, grid, house and battery (SOC ring, airco part of the house).
  - **Nul op de meter vandaag:** share of the steering time the meter stayed within ±50 W of its target (0 W, or the airco's power when the airco is kept out of the battery), with a 5-minute strip over the day, energy imported and exported while steering, and the mean deviation. Goal 80 %. Only live steering counts (not shadow, charging or holding). Kept over a restart on the same day.
  - **Energie per route vandaag:** sun → house/battery/grid, grid → house/battery, battery → house/grid, split per closed quarter of the cost log; share of the sun used yourself, share of the house from own sources, mean price of grid → battery.
  - **Airco vandaag** (when set up, B41): kWh, share of the house, fed by sun or grid, cost of its grid power.
- `zephyr/stroom` websocket command; `core/stroom.py` (route split, zero score).
- Tests: route split and airco share, zero score (band, gaps, new day, restart); websocket in HA; strip colours in vitest.
### 0.8.32 — Cost log on the own energy counters, corrected after a gap (SPEC-tellers T3)
- **Charged, delivered and set PV per quarter now come from the own energy counters** (the change of the installation totals between the quarter boundaries), like the grid import and export from the P1 counters. The meter of 0.8.26 stays as the fallback (first quarter after a start, no counters). Each quarter says which one it used: `battery_source` = `counters` or `meter`.
- **Correction after a gap:** when the counters fill a gap, the filled energy is spread over the closed quarters of the gap by time, and the cost log of the current month is **evaluated again** from the first corrected quarter up to now (costs, the three situations, the pools of solar/grid in the battery, saldering part), with the day totals updated. Corrected quarters get `estimated: true` and `corrected_at`. The quarter in which the set returns no longer gets the whole fill as a jump.
- Limits: gaps that started more than 48 hours ago (or quarters from before this version, or in an earlier month) are not corrected; their energy is left out of the current quarter. The tariffs of the day are used again for the new evaluation.
- Every quarter now also keeps the inputs for a correction: `pools` (before the quarter), `stored_kwh`, `daylight`, `coverage`. CSV export: `battery_source`, `estimated`, `corrected_at`.
- Diagnostics: `costs.gap_corrections` (the last gaps, kWh, whether corrected).
- Tests: shares of a gap per quarter; a corrected log equals one that measured the energy (costs, pools); day totals; quarters without inputs; in HA quarters from the counters and a gap over a quarter boundary corrected without a jump.

### 0.8.30 — Weekend profile and solar day total (diagnostics 27-11)
- **Load profile:** an hour of a day type that has not been learned yet (the weekend after a first install) now takes the other day type's hour, before the flat mean. Saturday's plan keeps the shape of the day (quiet night, busy evening) instead of the same 0.6 kWh every hour.
- **Solar history:** a missing hourly reading of the solar counter (e.g. a restart) no longer drops the whole day: the step between the readings around it is spread evenly over the hours. On 26-11 the real production stayed empty because of one missing hour.
- Tests: the vacation test now uses the fixed test day too (it failed on a real date other than 26-11).

### 0.8.29 — Recharge below the minimum starts right below min_SOC
- **Recharging below the minimum** (self-consumption in standby, SPEC-basis §10) started only at min_SOC − 1: with min_SOC 10 % and a set that reports whole percents, at 8 %. It now starts as soon as the SOC is below min_SOC (9 % with 10 %) and goes on up to min_SOC, with the same gentle power (default 300 W). Delivering still waits until min_SOC + 2 (hysteresis), so the battery does not swing around the minimum.
- Tests: recharge at 9 % and 5 % with min_SOC 10 %, none at 10 %.

### 0.8.28 — Energy counters fill their gaps (SPEC-tellers T2)
- When a set reports again after more than 60 s, the gap is **filled**:
  - **interpolate** (gap ≤ 15 min, same direction, power before and after within 20 % or 200 W): the power linearly between the report before and after; checked against the change of the energy in the packs (Σ capacity × SOC per pack), within the SOC resolution (1 % of the capacity) + 2 %;
  - **from the SOC** otherwise: the packs' gain divided by the charge efficiency (0.92), or their loss times the delivery efficiency (0.88), minus what was already counted during the hold. Net only; a change within the SOC resolution fills nothing;
  - set PV in the gap: the last power held by daylight (sun at the middle of the gap), 0 at night; off-grid: the last power held when it was above 0.
- **A restart of Home Assistant is a gap** from the last stored state: the counters now store their last powers, pack energy and direction too, in wall-clock time.
- Filled energy counts in the counters and in `estimated_kwh`; every gap is logged (start, end, seconds, method, kWh per counter, pack change, restart) in `last_gap` and the diagnostics (last 10). Not yet in the cost log (T3).
- Tests: short gap interpolated, other power and long gaps from the SOC, SOC drop, interpolation that disagrees with the packs, set PV by day and night, restart, unknown pack capacity; in HA a gap filled when the set returns.

### 0.8.27 — Own energy counters per set (SPEC-tellers T1)
- **New sensors** (kWh, `total_increasing`, usable in the Energy dashboard): per set `sensor.zephyr_set_<n>_energy_charged` and `_energy_discharged` (from `outputPackPower` / `packInputPower`, AC), `_solar_energy` (only for sets with PV inputs); for the installation `sensor.zephyr_energy_charged`, `_energy_discharged` and `_solar_energy`. Diagnostic, disabled by default: off-grid, battery side (DC) charged/discharged, from the grid, to the house.
- ZEPHYR integrates the powers of every read itself (zenSDK has no energy counters). A read that fails keeps the last power for **60 s** after the last good report; after that a **gap** starts, recorded (start, end, powers, energy in the packs) but not yet filled (T2). The installation totals add the increases of the sets, so a set that disappears or is replaced never makes them drop.
- States are kept in `zephyr.<entry>.counters` (every 5 minutes and on unload); a restart continues from the stored state. Entities write their state only when the rounded value changes (recorder).
- Diagnostics: `energy_counters` (totals, per set the counters, failed reads, open gap, the last gaps).
- Tests: constant power for a quarter, hold within and beyond 60 s, a long pause between reports, set PV as solar, totals with a replaced set, restore; in HA the sensors, hold, reload and diagnostics.

### 0.8.26 — Cost log: battery from the pack powers, set PV once (B44 T0)
- **No double count of the sets' own PV.** The cost log took the battery from the set's net exchange with the house (`gridInputPower − outputHomePower`), which includes the PV inputs of the set, and also counted those PV inputs as solar. 500 W from the set's own panels counted as 500 W *delivered from the battery* plus 500 W solar: the house use 500 W too high and the savings too high. Now: charged = Σ `outputPackPower`, delivered = Σ `packInputPower` (AC, MEET-zensdk W1), set PV only as solar. Without PV nothing changes.
- **Hold of 60 s per set:** a set that cannot be read keeps its last pack and PV power in the cost log for 60 s after its last good report, also when the controller already counts it as offline. With several sets an unreadable set no longer drops out silently: the battery coverage of the quarter (`complete`) only counts while every set is counted.
- Regulation unchanged (still the set's net exchange with the house).
- Tests: set PV with an idle battery, hold within and beyond 60 s, coverage with a missing set. Spec: `SPEC-tellers.md` (own energy counters, T1–T4 follow).

### 0.8.25 — Live: safer second-controller stop, set left alone while calibrating
From the check before going live (26-11, `TOETS-live-basis.md`).
- **Second controller detected:** ZEPHYR now writes 0 W once before going back to shadow mode, as when the switch is turned off by hand. Before, the set stayed at ZEPHYR's last power (for example 2 kW delivering).
- **Set calibrates itself (`socStatus` 1) or is in bypass (`pass` > 0):** ZEPHYR writes nothing to it: no 0 W, no standby after 5 minutes, no SOC limits, also not when stopping (SPEC-basis §8). Its own limit changes then no longer count as a second controller; neither do those of a set reporting a fault.
- `tools/replay_opname.py`: the entity ids of the recording are required options, no defaults from one installation.
- Tests: live scenarios for the basic functions with the slow 2400 Pro model (`tests/scenarios/test_live_basics.py`: zero on the meter, battery full from solar then standby and delivering in the evening, hysteresis when full, empty, Standby, fast charge/discharge, `socLimit`); no commands to a calibrating or bypassed set; 0 W after a second controller; a calibrating set stays live.

### 0.8.24 — Diagnose: plan tegen werkelijkheid; Instellingen: vakantie
- Diagnose has a card **Plan tegen werkelijkheid** for the last 14 days (from `zephyr/plan_check`): expected against actual for house use, sun, import, export and costs, with the difference in %, plus a small pair of bars per day.
- Instellingen has a group **Vakantie**: status (on by hand, automatic, since when, until when), a *Terug op* time and buttons to start or stop. The panel switches ZEPHYR's own vacation switch and end-time entity, so automations and the panel go one way (B42). The option *vakantie bij afwezigheid* moved into this group.
- `zephyr/settings/get` returns the vacation state and its two entities.
- Tests: vacation in the settings view; difference % of the plan check.

### 0.8.23 — Besparing: prices from EnergyZero for working out earlier days
- The tester's first run (26-11): 48 days worked out, but 1 138 of the hours had no price, because his Nord Pool sensor has no `state_class` and so no hourly statistics in HA.
- The form *Eerdere dagen terugrekenen* now offers **EnergyZero (marktprijs NL per uur)**: ZEPHYR fetches the bare Dutch day-ahead market price per hour from EnergyZero's public API (no key), one request per day, only when you press *Terugrekenen*. Default when the price sensor has no `state_class`; a sensor with statistics can still be chosen.
- Days EnergyZero gives no prices for are named in the result (*probeer het later nog eens*); the rest goes on.
- The last choices of the form are kept in the browser.
- Tests: EnergyZero answer and query; in HA a run with a working and a failing day (mocked), the sensor's statistics not asked.

### 0.8.22 — Besparing: days before the cost log worked out from hourly statistics
- **Screen *Besparing* → *Eerdere dagen terugrekenen*** (administrators, with P1 counters set): for the days before the cost log, ZEPHYR works out the savings again from Home Assistant's hourly statistics: grid import and export (the P1 counters), the battery's charge and discharge counters (for example those of the previous integration), solar and the price sensor. Every hour goes through the same calculation as a quarter of the cost log, so all days use one method (26-11, choice 2).
- Those days are marked: hatched in the day chart, *teruggerekend per uur* on hover, and a line in *Wat telt mee*. Hours without a counter reading do not count (the day is then incomplete); hours without a price get no amount. Working out again replaces the previous run; *Teruggerekende dagen weghalen* removes them. Days the cost log measured itself are never touched.
- Websocket `zephyr/savings/backfill`; `zephyr/savings` adds `measured_since`, `backfilled_days`, `can_backfill`, `hourly` per day.
- **Card *Nu*:** the battery chip from 0.8.18 is gone again; the card *Accu* right next to it already shows the percentage (26-11).
- New core module `core/backfill.py`. Tests: a day worked out like the cost log, night charging and missing hours, counters per hour; in HA a run, a second run, clearing and the errors.
### 0.8.21 — Plan against reality (B38)
- The planner keeps the **day-ahead plan**: every new plan overwrites what it expects for tomorrow (per quarter: use without the air conditioner, solar, grid import and export, cost, SOC); at midnight that is fixed, so a day is compared with the plan as it stood at the end of the day before. Only with tomorrow's real prices (not the indicative pattern). Stored with the planner (survives a restart).
- Every cost quarter gets `ahead_load_kwh`, `ahead_excluded_kwh`, `ahead_solar_kwh`, `ahead_import_kwh`, `ahead_export_kwh`, `ahead_cost`, `ahead_soc` (also in the CSV export, with `excluded_kwh` and `vacation`). Day totals add the expectation and the matching measured values over the quarters that have both, plus the absolute error per quarter for use and solar.
- New websocket `zephyr/plan_check` (`days`, default 14): per day expected / measured / difference for use, solar, import, export and cost, the SOC at the end of the day, and a summary over the finished days (mean absolute difference per day). Diagnostics: `costs.plan_check` (7 days).
- Tests: day totals and summary in the core; the day-ahead plan in the cost quarter and the websocket in HA.

### 0.8.20 — Panel: screen *Besparing* (M6 part 2)
- New menu item **Besparing**: what the battery saved, from the cost log (B38).
  - *Vandaag / Deze week / Deze maand / Dit jaar*: the amount saved (green) or lost (orange), with bars *Zonder accu* and *Betaald*; a warning when quarters are incomplete (HA off, no price).
  - **Where it comes from:** *Zon bewaard* (solar stored and used later) and *Prijsverschil* (cheap charging, dear delivering), with kWh charged and delivered and the saving per delivered kWh.
  - **Per day, last 30 days:** a bar per day; incomplete days lighter. One outlier (such as a test day) is cut at twice the typical day and drawn with an arrow and its amount, so the other days stay readable.
  - **What counts:** comparison with and without battery, fixed costs left out, net metering until 2027, since when the cost log runs.
- On a phone the period buttons read *Vandaag / Week / Maand / Jaar*.
- Websocket `zephyr/savings`.
- Tests: `zephyr/savings` (periods, week from Monday, incomplete and short days), day scale with an outlier, texts NL/EN.

### 0.8.19 — Holidays from Workday
- New optional setting **Workday sensor** (*Werkdag-sensor*, planner group): a `binary_sensor` of the Workday integration. When set, the planner asks Workday (`workday.check_date`) per day whether it is a workday, so a public holiday such as Christmas or King's Day counts as a *weekend* day: in the plan for today and the next two days, and when learning the load profile (live and from the recorder). Without the setting nothing changes: Saturday and Sunday are weekend.
- Setup suggests the Workday sensor when there is one. If Workday does not answer, the weekday decides.
- Diagnostics: `planner.inputs.day_types` shows the day type per day.
- Tests: `day_type_of` with holidays; the planner with a mocked `workday.check_date`.

### 0.8.18 — Panel: battery % in Nu, spread, use profile in Diagnose
- **Card *Nu*:** a battery chip next to the action (*46 %*, orange at 20 % or less), so on a phone it is clear at once how full the battery is.
- **Prices:** today and tomorrow show the **spread** as a percentage of the cheapest quarter (*spread 81 %*), with an explanation on hover; with prices around zero or below, the difference in euro.
- **Diagnose → Verbruiksprofiel:** the learned use per hour the planner works with, *Werkdag* and *Weekend*: house in blue, the air conditioner hatched on top (B41), day totals, and hours not learned yet lighter (there the planner uses the mean, which the screen names). An empty weekend says so.
- `zephyr/events` adds `profile` (source, hours, mean, per day type house/air conditioner/counts/min_count).
- Tests: profile in the events view (with the air conditioner apart), spread percentage, profile sums.

### 0.8.17 — Panel: solar in the action band (SPEC-ui-airco §3.2, UI-A3)
- **Solar lane under the action band** (design A, 26-11): a small yellow bar per quarter, height = solar relative to the sunniest quarter in view; full yellow = measured, lighter = forecast. A **green top** marks *solar to spare*: more solar than the house and the air conditioner use, so the battery can charge from solar. Legend *Zon* and *Zon over (accu kan laden)*.
- Quarter details also show the air conditioner: *Airco 0,30 kWh (niet uit de accu)*; *huis* is now the house without the air conditioner, in the past as well as in the plan.
- `zephyr/plan`: every quarter has `excluded` (kWh of the air conditioner outside the battery, B41): from the planner for the future, from the cost log for the past; `load` of a past quarter is the house minus the air conditioner, like the planner's.
- Tests: plan view with the air conditioner (past and future), the solar lane.

### 0.8.16 — Panel: Blokken and Waarom follow the chosen period
- The cards *Blokken* and *Waarom dit plan* now follow *Vandaag / Morgen / 48 uur* like the chart (26-11). *Vandaag*: what is still to come today, a block over midnight included. *Morgen*: every block that touches tomorrow (or *Nog geen blokken voor morgen*). *48 uur*: everything still to come. The cheapest charge time and the most expensive moment are taken from the same period; the plan's reason (about now) is left out for *Morgen*. Titles say which period.
- The period is kept by the panel (`zephyr-prices-plan` reports a change); still remembered in the browser.
- Test: `blocksFor` for the three periods, also over midnight.
### 0.8.15 — Vacation (B42)
- **`switch.zephyr_vacation`** (*Vacation*) with **`datetime.zephyr_vacation_until`** (*Vacation until*): set an end and the switch goes off by itself at that moment.
- **Option *Vacation when nobody is home*** (default off): on by itself after 24 hours with nobody home (`zone.home` = 0), off as soon as someone is back.
- **Planner while away:** uses the learned vacation use, else the **standby use** (lowest night hour of the normal profile); the air conditioner counts as off. After the end the normal profile applies again, so the battery is charged for the return home at the cheapest moment.
- **Learning:** vacation hours go into a separate **vacation profile** (stored, used next time), not into the house or air-conditioner profile. The recorder fill skips past vacations (periods kept 400 days).
- **Cost log:** quarters while away get `vacation: true`.
- Diagnostics: `planner.vacation`, `planner.vacation_profile`, `inputs.vacation`. Panel: the option in Settings (Planner).
- Tests: state, end, automatic, periods, base load; Home Assistant: switch + end, plan before/after the end, learning apart, away via `zone.home`, cost log flag.

### 0.8.13 — Panel: fixes after the first test of UI-8
- **Snel laden / Snel ontladen stay in place.** In a fast mode the buttons used to swap places, so a second tap could switch from fast discharge straight back to fast charge (seen in the tester's diagnostics of 26-11). Now both buttons keep their place; the running one reads *… stoppen* and goes back to the mode it came from, with a line *Daarna terug naar …*. After a tap the buttons wait until the new mode shows (at most 5 s).
- **Diagnose in shadow mode:** the counters are what ZEPHYR *would* send; the screen now says so (*Opdrachten, laatste 24 uur (schaduw)*). `zephyr/events` adds `shadow`.

### 0.8.12 — Panel: Diagnose and control (SPEC-ui §4.1, §4.2, §4.5; UI-8, UI-A4)
- **Header:** for administrators the mode is a choice list and *Rekent mee* / *Stuurt* a button. Turning live control on asks first and lists why it cannot start now (set offline, P1 silent, …); turning it off is immediate. The panel uses ZEPHYR's own entities (`select` mode, `switch` control), the same path as automations.
- **Plan:** buttons *Snel laden* and *Snel ontladen*; during a fast mode a line what it does and *Stoppen, terug naar …* (the mode it came from).
- **Screen *Diagnose*:** *Diagnose downloaden* (HA's diagnostics of the installation), *Kostenlogboek exporteren* (`zephyr.export_costs`, shows file and number of quarters), writes per set over 24 hours (power, flash, relay, failed, last error) and the **last 100 events**: other reason, other mode, live on/off, write test, second controller, flash writes, and the air conditioner going outside the battery and back (UI-A4).
- Websocket `zephyr/events` (`core/events.py` makes events from the decision log). `zephyr/subscribe` adds `entities` and `previous_mode`. The decision log keeps the reason's parameters (`reason_params`), so an event has its full sentence.
- Tests: events from the log (changes only, flash, air conditioner, limit 100, older lines), `zephyr/events`, entities in the snapshot; frontend: event sentences, fast buttons, live blockers in NL/EN.

### 0.8.11 — Panel: change settings (SPEC-ui §3.4, UI-7; SPEC-ui-airco §3.3, UI-A2)
- **Screen *Instellingen* is now editable for administrators.** Battery limits, tariffs, planner, zero meter and test phase save at once and go live **without a reload**: the engine gets the new limits, the planner plans again, a new supplier fetches the tariff table. *Standaard terugzetten* next to every changed field; an error shows under the field (for example *Kies een waarde van 5 tot en met 50 %*).
- **Sources and corrections** (P1, prices, solar, counters, air conditioner) are collected and saved together with *Bewaren en herstarten*, because ZEPHYR restarts for them. Rules over several fields (P1 pair, air conditioner) are checked first.
- Entity fields: pick or type an entity (filtered on domain and device class), clear with ×; counters as chips. Air-conditioner modes as a multi-select; at least one mode (switch off by clearing the counter).
- **Status next to the air-conditioner fields:** the counter's rhythm (*elke 8,5 min een stap van 0,25 kWh*, or *nog geen meting*), the climate entity's mode and action (*Verwarmen · draait*, *niet beschikbaar*).
- **Websocket `zephyr/settings/set`** (administrators): `changes` and `reset`, checked with the same ranges, steps and rules as the options flow (`settings_schema.apply_changes`); answers `ok`, `changed`, `reload` or `errors` per field.
- **Options:** a change of only live fields no longer reloads the installation, also from HA's options flow. New check in the options flow: a climate entity needs the air conditioner's energy counter (`excluded_needs_counter`).
- Tests: every field once through `settings/set` (live without reload, sources with reload), errors, administrators only, settings reach engine/planner/tariffs, air-conditioner status, options-flow check; frontend: number input in NL/EN, entity choice, multi-select, texts for every error.
### 0.8.10 — Planner actions: recalculate, reset profile, get plan
- **`zephyr.recalculate`**: a new plan now (for the panel and automations; otherwise every quarter and on new prices).
- **`zephyr.reset_profile`** (PT9): forgets the learned consumption (house and air conditioner). By default fills it again from the recorder (`refill: true`); with `refill: false` it starts empty and learns from the coming hours. Returns the source and the number of hours.
- **`zephyr.get_plan`** (response only): state, figures, blocks and the quarters of the current plan, for automations and templates.
- Without a running planner (no price sensor) the actions give a clear error.
- Tests: all three actions in Home Assistant.

### 0.8.9 — Planner without the air conditioner (B41, steps 2 and 3)
- **The consumption profile is the house without the air conditioner** while it ran in a mode the battery may not feed; the air conditioner is learned apart (`excluded_profile`). Before, its heating (~2 kWh/h at midday) counted as house use the battery would cover, so the plan charged and held more than needed.
- **Solar in the plan follows the control:** with the air conditioner running, solar first covers the rest of the house; the battery only gets a surplus once the air conditioner is covered too (`solar_for_planner`, SPEC-airco §5).
- **First fill from the recorder** takes the air conditioner's hourly counter out of the house, times the share of the hour the climate entity was in a blocked mode (`hvac_mode` history). A profile learned before the air conditioner was set is **filled again once** (64 h with the air conditioner in it); with too few recorder hours the old profile stays.
- **Cost log:** per quarter `excluded_kwh`, the air conditioner's kWh while it was excluded (from the counter steps); the profile learns from it.
- Plan timeline per quarter: `excluded` (kWh, expected), for the panel's chart (SPEC-ui-airco §2.2). Diagnostics: `planner.excluded_profile`, `control.excluded_load.energy_total_kwh`.
- Tests: solar rule, blocked share, history hour, energy total; Home Assistant: first fill with climate history, refill when the air conditioner is added, live learning, cost log field.

### 0.8.8 — Panel: air conditioner in the card *Nu* (SPEC-ui-airco §3.1, UI-A1)
- **Card *Nu*:** while the air conditioner runs in an excluded mode a line *Airco 1,8 kW · niet uit de accu*; when the battery covers only part of it, also *(1,1 kW nu buiten de accu)*. In an allowed mode *Airco verwarmen · mag uit de accu*. A *schatting* chip with an explanation while the power estimate is starting or fading. No line without a running air conditioner.
- **Settings:** the three air-conditioner fields move to a new group *Correcties* (they correct what the battery covers, they are not a source).
- Websocket `zephyr/subscribe`: section `excluded` (active, power, part outside the battery, mode, action, estimate quality).
- Removed a leftover conflict marker from the changelog.
- Tests: snapshot with and without climate entity; frontend: the airco line in all states.

### 0.8.7 — Cell balance judged near full (SPEC-celbalans.md)
- **Correction of 0.8.4.** The cell difference of LiFePO4 says little in the middle of the charge (the voltage curve is flat there); an imbalance shows near full. The panel now judges the cell difference only when a battery is **near full** (SOC ≥ 95 % or highest cell ≥ 3.40 V) **with a small current** (≤ 0.1 C: ≈ 290 W for an AB3000L, 240 W for the built-in battery, 200 W for an unknown type).
- Labels: **Good** (≤ 30 mV), **Balancing** (≤ 100 mV, normal near full; the set works it away) and **Imbalance** (> 100 mV). Outside a judged moment the value is shown with *judged when full*.
- **Per day** the largest judged difference; days without a judged moment stay empty. The history of 0.8.4 (measured mid-curve) is dropped at the update.
- **In short:** *stays out of balance* on 3 or more of the last 7 days (advice: let the set charge fully a few times, then Zendure), *out of balance now*, *was out of balance on …*, or *not (nearly) full this week*. The summary shows the cell difference now, or of the last judged day.
- Written on the clean side: own thresholds from public LiFePO4 knowledge and own measurements; a separate review compares with other projects functionally (`OPDRACHT-toets-celbalans.md`).
- Tests: judged moment (SOC, cell voltage, current per type), labels, the diagnostics of 26-11 (50/120/70/40 mV → Balancing/Imbalance/Balancing/Balancing), history incl. dropping the old rule; frontend summary.

### 0.8.6 — Air conditioner not from the battery (B41, step 1: control)
- **New options *Air conditioner: energy counter*, *climate entity* and *not from the battery when*** (default: heating). While the air conditioner runs in such a mode, zero-meter control (also in Dynamic Forecasting) does not deliver for it: the battery only covers the rest of the house, the air conditioner takes from the grid. Solar surplus still charges the battery, and ZEPHYR never charges from the grid for it.
- **Power from a coarse energy counter** (`core/excluded_load.py`): seen live, steps of 0.25 kWh every 8-9 minutes. Power = step / time since the previous step; between steps at most step / time since the last step, so a stopped device fades out by itself. The climate entity switches at once: `hvac_action` idle/off → 0, a start begins with the power of the previous run. Without a climate entity the load is always excluded.
- Decision log: `excluded` (W) on each decision and as a parameter of *delivering*; diagnostics: section `control.excluded_load` (mode, action, estimate, mean step interval).
- Panel (Settings, Sources): the three new fields with texts; a select with several values shows them all.
- Tests: estimator (steps, fading, start/stop, counter reset), closed-loop scenarios (battery delivers only the rest, estimate above the house demand, solar surplus, stop), Home Assistant (options, climate states, diagnostics).
- Next steps (B41): planner learns the house without the air conditioner; cost log per quarter.

### 0.8.5 — Panel: screen *Instellingen*, reading (SPEC-ui §4.4, UI-6)
- **Screen *Instellingen*:** groups on the left (Battery and limits, Sources, Tariffs, Planner, Zero on the meter without planner, Test phase) with the number of changed fields; per field the label, a short help text, an **i button with more explanation** (tap, one open at a time, also with the keyboard), the value, and for a changed field a dot and *standard: …*. Sources show how they are doing (*reports every 1 s*, *96 prices in the sensor*, *not set*, *not found*); with a supplier the tariff fields show the amount *in use* from the tariff table.
- Changing settings from the panel follows in UI-7; until then the screen points to the options flow. Users who are not administrators see a read-only note.
- **`settings_schema.py`:** one list of fields (group, type, range, step, unit, standard value, reload needed). A test keeps it in step with the options flow (same keys, ranges, steps and units), another checks that the panel has NL and EN texts for every field.
- **Websocket `zephyr/settings/get`** with values, *changed* flags, source status, suppliers, tariffs in use and `can_edit` (administrator).
- Tests: schema, options-flow sync, the command for an administrator and a read-only user, texts per field; frontend: number formatting by step, texts in both languages.

### 0.8.4 — Panel: screen *Accu* / *Sets* with the batteries in the set (SPEC-ui §4.3, UI-4)
- **Screen *Accu*** (one set; *Sets* with more): a summary (batteries online, SOC spread, warmest battery, largest cell difference, one sentence *in short*), the **set card** (status, SOC with limits, kWh, power, inverter temperature, last 100 %, relay switches in 24 h, limits in the set, *+ Add set* to the integration page) and **Batteries in the set**: per battery SOC, kWh, power on the battery side, temperature, lowest–highest cell voltage and the **cell difference** with *Good* (≤ 30 mV), *Watch* (≤ 80 mV) or *High*.
- **Cell difference only judged between 20 and 90 % SOC.** LiFePO4 cells spread out near full and empty (diagnostics 26-11: 120 mV on a full AB3000L); there the value is shown as *not judged*.
- **Cell difference per day, last 7 days** per battery (highest judged value, ▲ on days the battery reached 100 %), and **what the set did in the last 24 hours** from the cost log.
- **Websocket `zephyr/sets`** (no serial numbers, B18). New **pack history** (`core/packs.py`, `pack_recorder.py`): per battery and day the largest judged cell difference and whether it was full, 14 days in `zephyr.<entry>.packs`; when each set was last full.
- The panel refreshes the screen every 10 s while it is open. Several sets are shown one below the other for now; the overview for 2–3 sets follows in UI-5.
- Tests: core (cell difference, status window, history, pruning), HA (`zephyr/sets` with the four packs of the test set, no serials in the answer), frontend (pack names, summary).

### 0.8.3 — Planner: grid-charge threshold
- **New option *Planner: grid-charge threshold*** (default **€0.01 per kWh**): charging from the grid must win at least this much per kWh before the planner plans it. It counts only in the planner's choice, not in the costs, and not for solar into the battery. Seen at a tester: 0.78 kWh charged from the grid at €0.51 at 10:30 for about a cent of gain from the solar bonus.
- Backtest (1 Oct – 18 Nov 2026, learned consumption, Solcast, wear €0.03; costs incl. wear): €0 → 96.29 / 102.96, **€0.01 → 96.21 / 102.97**, €0.02 → 96.58 / 102.81, €0.05 → 98.18 / 103.84 (net metering 2026 / 2027). €0.01 is the lowest over both rules, with about 15 % less grid charging and fewer charge starts. Backtest tool: `--grid-charge`.
- Diagnostics: `grid_charge_cost` in the planner settings. Tests: the threshold against brute force, no charge for a cent, solar charging untouched.
- Tests: the planner tests in Home Assistant now always start on 26-11-2026 in Amsterdam; they failed depending on the real time of day (prices were set for the real day before the clock was frozen).

### 0.8.2 — Panel: what happened today (SPEC-ui §3.2, UI-3)
- **Prices and plan before now** come from the cost log: the band under the chart shows what the battery actually did per quarter (charge, deliver, hold; export when the plan said X and energy went to the grid), lighter than the plan. Less than 0.05 kWh in or out of the battery counts as holding. A quarter without a record (HA was off) stays empty, with *Not recorded* in the tooltip.
- **Measured SOC** as a solid line before now, joining the dashed expected line at *now*; broken where a quarter is missing. Prices before now as they were in the cost log (falls back to the price sensor).
- **Cost log:** new field **`soc`** (state of charge at the end of the quarter, %), also as the last CSV column of `zephyr.export_costs`. Quarters recorded before this version have no SOC, so today's measured line starts at the update.
- Tests: core (action from a cost quarter, past quarters from the log, gaps), HA (a closed quarter shows up in the panel's plan), frontend (measured SOC pieces).

### 0.8.1 — Panel: prices and plan (SPEC-ui §4.2, UI-2)
- **Card *Prijzen en plan*** on the Plan screen, as approved in the design:
  - **Price line:** the all-in price now; today and tomorrow lowest–highest, mean and the times of the lowest and highest quarter; *known since hh:mm* for tomorrow, or *not known yet (usually around 13:00)*.
  - **Period:** Today | Tomorrow | 48 hours, default Today (00:00–24:00); the choice is remembered in the browser.
  - **Chart:** the all-in price per quarter as bars (past lighter, the running quarter dark, tomorrow's indicative pattern striped, negative prices below zero), the lowest and highest quarter of each day labelled, the planned action as a coloured band underneath, the expected state of charge as a dashed line, *now* marker and day boundary. Point at a quarter (or use the arrow keys) for time, buy and export price, action, SOC, solar and consumption. On a phone the chart scrolls sideways and starts 2 hours before now.
  - Notes for *No prices*, the price reserve and an indicative tomorrow; above the chart a note when the mode is not Dynamic Forecasting or ZEPHYR only calculates (shadow).
- **Cards *Blokken*** (the coming blocks with time, action, kWh and average price; *tomorrow* where it applies) and ***Waarom dit plan*** (the planner's reason, the cheapest charging block, the most expensive moment, indicative tomorrow).
- **Websocket `zephyr/plan`:** every quarter from local midnight today to the end of tomorrow (92/100 on DST days) with market, buy and sell price; from now on also action, SOC, solar, consumption and indicative; the blocks, the reason and when tomorrow's prices were first seen. Quarters before now carry the price only; what happened follows in UI-3 from the cost log. The panel fetches it when the plan changes and every 5 minutes.
- Core: `core/plan_view.py` (pure, tested incl. DST days); the planner keeps when each day's prices first appeared.
- Tests: core (quarters, past/now, indicative, DST, view), HA (`zephyr/plan` with and without price source), frontend (days, stats, bands, scale with negative prices, ticks, SOC line, blocks).

### 0.8.0 — M6: own panel in the sidebar, step 1 (SPEC-ui, UI-1)
- **Panel *ZEPHYR*** in the Home Assistant sidebar (`/zephyr`), for every user. Header with logo, menu (Plan, Sets — *Accu* with one set —, Settings, Diagnostics), the mode and whether ZEPHYR controls (*In control*) or only calculates (*Shadow*). The Plan screen shows three cards:
  - **Now:** the action with power and the reason in one sentence, the grid power, and in shadow mode a note that this is what ZEPHYR would do.
  - **Battery:** state of charge, kWh of capacity, a bar with the min/max limits and the planning buffer, sets online.
  - **Next step:** the next block of the plan with time, countdown, kWh and average price; *indicative* while tomorrow's prices are unknown; clear texts without a price source and with *No prices*.
  - The other screens follow in UI-2 … UI-8 and show *comes in a later version* for now.
- **Websocket `zephyr/subscribe`:** a snapshot of now, then an update at most every 2 s (P1, sets, new plan). On a reload the panel gets `unloaded` and subscribes again; the panel stays in the sidebar during a reload and is removed when the installation is removed or disabled.
- Light and dark follow Home Assistant; Dutch or English follows the user's language; numbers and times in the user's notation and Home Assistant's time zone. Without connection the last values stay visible (grey) with the time.
- **Frontend:** TypeScript + Lit, built with Vite to one module `custom_components/zephyr/frontend/zephyr-panel.js` (44 kB), plus the logo and the fonts Inter and Space Grotesk (SIL OFL, latin only). Source in `frontend/`; CI builds it and fails when the committed build differs.
- Manifest: `after_dependencies` frontend, http, panel_custom, websocket_api. Without Home Assistant's frontend the integration loads as before, without panel.
- Tests: panel registration (also over a reload and removal), the subscription (snapshot, update, unsubscribe, reload), without installation and without price source; frontend: number/time formatting (incl. DST) and texts.

### 0.7.10 — Planner: no "charge" with a full battery
- A planned charge slot (L) that takes nothing from the grid — the battery is already full, so it costs the same as holding — is now shown and carried out as **hold** (H). The plan, the blocks, the timeline and `sensor.zephyr_plan_action` no longer say *charge* while nothing charges; the state is *Battery full* when that is the case now. Seen at a tester: a "charge" block of 14 hours of which only the first 45 minutes charged.

### 0.7.9 — Planner: price reserve after midnight (SPEC-planner §2.1, PT2, PT6, PT12)
- **Saved prices:** every calculation saves the known prices (today and tomorrow, by start time) in ZEPHYR's storage, so also over a restart. When the source has no price for the running quarter — the HACS sensor that does not move on after 00:00, or a sensor that is empty or unavailable — the planner fills the gaps with the saved prices for the same time slots and plans as usual.
- State **`price_reserve`** (Prijzenreserve) and the reason starts with *Bewaarde prijzen (de bron heeft nog geen prijs voor nu).* While on the reserve the planner checks the source every minute; the source always wins as soon as it has prices. Saved prices are never moved to another day; without a saved price for now it stays *No prices* + N.
- Diagnostics: `price_source` (source / reserve) and `reserve_slots`.
- Tests: a night from 22:00 with a source that loses tomorrow at 23:59, goes unavailable, a reload, and the source coming back; merge and update of the reserve in `core`.

### 0.7.8 — Planner: consumption profile from the recorder at the start (SPEC-planner §2.3)
- **First fill from the recorder's hourly statistics** (last 28 days) while fewer than 48 hours have been learned: house = import − export + solar − battery per hour, from the cost log's DSMR counters, the solar counter and the hourly mean of `sensor.zephyr_power`. Only complete hours count; the fill replaces the profile from 24 hours on. Without the recorder or the counters: the cost log as before.
- Why: at a tester the profile had learned only five night hours (0.23 kWh/h) and used that for every hour of the day, so the planner saw far too little consumption.
- Diagnostics: `profile_source` (recorder, cost log, stored). Manifest: `after_dependencies: recorder`.

### 0.7.7 — Test dashboard: view *Plan*
- New view **Plan** in `dashboards/zephyr-test.yaml` (standard cards only): mode and live switch, plan now with reason next to what ZEPHYR does (live or shadow), key figures (planned grid charge and cost, export, battery empty at, expected grid cost), the blocks, a table **per hour** from the plan's timeline (actions per quarter, price, solar, consumption, grid, SOC at the end of the hour) and 24-hour history of plan vs ZEPHYR, SOC, setpoint and grid.
- Fix: the block table used a folded YAML block (`>-`), which joined the table rows into one line; now a literal block (`|-`).

### 0.7.6 — M5: mode Dynamic Forecasting carries out the plan (SPEC-planner §7)
- **New mode `dynamic_forecasting`** (Dynamische Forecasting) in `select.zephyr_mode`, only when the planner runs (a price sensor is chosen). The engine takes the plan's action for the running quarter:
  - **L** (charge from the grid): full charge power. Starts only after 2 minutes without grid charging; keeps going 10 s after the plan stops saying L; at max SOC it holds instead (the plan may still say L with a full battery).
  - **H** (hold): zero on the meter without delivering; charging from solar surplus continues.
  - **N** (deliver) and no plan: zero on the meter.
  - **X** (export, only with the option on): full deliver power, not within 2 minutes after grid charging, stops at min SOC.
  - No price for now: the plan says N, so never grid charging without a price.
- New reasons: *Plan: laadt … W uit het net*, *Plan: laden uit het net start na een pauze van 2 minuten*, *Plan: vasthouden*, *Plan: levert … W terug uit de accu*.
- The plan is recalculated on a mode change (§5).
- Shadow mode as always: the twin carries out what ZEPHYR would do; live with `switch.zephyr_control`.
- Not yet: price reserve after midnight (c), the restart check of §7 (with ZEPHYR as the only controller the next step overwrites any charge or export left from before a restart).
- Tests: `tests/core/test_engine_forecast.py`, `tests/ha/test_planner.py` (mode follows the plan in shadow; no mode without a price sensor).

### 0.7.5 — M5: the planner in Home Assistant, shadow only (SPEC-planner §2, §4, §5)
- **The plan is calculated and shown, not carried out.** With a price sensor (Nord Pool) in the options, ZEPHYR plans every quarter (at :10 s), when the prices change (tomorrow known), after a restart and, while there is no price for now, every minute. The mode *Dynamic Forecasting* that carries out the plan follows in the next step.
- **Inputs:** Nord Pool prices by start time (€/kWh, €/MWh or cents recognised), per quarter to the end of tomorrow; hour prices count for all four quarters; before tomorrow's prices are known today's pattern stands in (*indicative*, not in the totals). All-in prices from the tariff table or own tariffs (with the solar bonus in daylight). Solar from Solcast's half-hour detail of the chosen forecast sensor and its sibling (`…_forecast_today` / `…_forecast_tomorrow`); without it yesterday's production per hour, else no solar. Consumption from the learned profile (per hour, workday/weekend), learned from the cost log (house = import − export + solar − charged + delivered; complete hours only) and filled once from the last 28 days of the cost log; 0.35 kWh/h until something is learned. Battery: capacity × (max SOC − min SOC − buffer), power limits of the online sets within the settings, efficiency 0.93 per direction.
- **No price for the running quarter → no plan:** state *No prices* and action Deliver (zero on the meter), never charging on prices of another day (PT1, PT2, PT8). A price sensor with a value but no readable slots raises a repair issue (PT5).
- **Entities** (only with a price sensor, PT11): `sensor.zephyr_plan_action` (charge / hold / deliver / export; attributes `code` L/H/N/X, `blocks`, `timeline` per quarter — the last two not recorded), `sensor.zephyr_plan_state` (active, no_prices, battery_empty, battery_full), `sensor.zephyr_plan_reason` (one sentence, NL/EN), `sensor.zephyr_planned_grid_charge` (kWh, attribute `cost`), `sensor.zephyr_planned_export` (kWh, attribute `revenue`), `sensor.zephyr_battery_empty_at`, `sensor.zephyr_plan_calculated_at` (diagnostic). Diagnostics: settings, inputs, outcome, blocks, timeline and snapshots every 15 minutes (≥ 24 hours).
- **Options:** wear cost (default €0.03/kWh, B39), allow export from the battery (off, B12), load margin (0 %), buffer above the minimum SOC (0 %, B37; the planner plans as if the battery is that much smaller).
- **Cost log:** every quarter gets `plan_action` and `plan_cost` (the first plan of that quarter, B38).
- Test dashboard: card *Plan (schaduw)* and a table of the blocks.
- Days with summer/winter time step in UTC (92 / 100 quarters, PT7). Tests: `tests/core/test_forecast_plan.py`, `tests/ha/test_planner.py`.

### 0.7.4 — backtest with the Solcast forecast and cautious solar (B32)
- **Backtest:** `--sun solcast --solcast solcast.json` uses Solcast's forecast history from the integration's `solcast.json` (half-hour `pv_estimate` and `pv_estimate10`), and `--alpha` the cautious solar of SPEC-planner §12.4 (mid − α × (mid − p10) for slots more than 1 hour ahead). No change in Home Assistant.
- Measured (2-2 to 18-11, learned consumption, wear €0.03, cost incl. wear): Solcast €151.49 (2026) / €237.03 (2027), against yesterday's solar €159.14 / €243.78 and zero meter €204.84 / €265.41. Cautious solar α = 0.5 was slightly worse in both years (€152.43 / €238.09), so by the rule of §12.2 α stays 0 for now (B32).

### 0.7.3 — learned consumption profile; backtest with forecasts
- **`core/load_profile.py`** (SPEC-planner §2.3): consumption per hour of the day, separately for workdays and weekends, as a running mean (memory about 4 working weeks / 5 weekends); an hour value counts after 3 (workday) or 2 (weekend) measurements, before that the daily mean / 24; steering on the last 3 hours (ratio bounded 0.6–1.6, half of it left after 2 hours). Stored as a plain dict, so a reset is immediate. Not yet in Home Assistant.
- **Backtest:** `--load learned` (profile learned online, replanning every hour) and `--sun yesterday` (yesterday's solar as a simple, pessimistic forecast); `--rules`, `--quick`.
- Measured (2-2 to 18-11, wear €0.03, cost incl. wear): the planner stays ahead of zero meter with forecasts — 2026: perfect €149.82, learned consumption €152.69, plus yesterday's solar €159.14 (zero meter €204.84); 2027: €230.15 / €234.96 / €243.78 (zero meter €265.41). Details in the project (BACKTEST-1).

### 0.7.2 — fix: a slow start was taken for a second controller
- **Seen 26-11 (0.6.2):** with the previous system off, ZEPHYR went live three times and was back in shadow mode within 9 s each time ("another system controls the set"), before the set delivered anything.
- **Cause:** the set was in standby. After ZEPHYR's command (730 W) it kept reporting its old limits (output 0 W, `smartMode` 0) until the relay had closed, which takes 9–17 s from 0 W. The check for a second controller looked at the reports 6 s after a write and counted two such reports as someone else writing; the same reports were also counted as "smartMode reverted".
- **Fix:** a report that still shows the limits the set had when ZEPHYR wrote counts as "not applied yet" for up to 20 s; only a different value, or the old value after 20 s, counts as a second controller. The smartMode check waits the same way.
- Tests: `test_slow_start_is_not_a_second_controller` (fails on 0.7.0) and `test_set_that_never_applies_counts_as_second_controller`.
### 0.7.1 — planner: wear cost per kWh (PU3), backtest with wear
- **`PlannerSettings.wear_cost`** (€ per kWh delivered by the battery, default 0): weighs battery wear in the choice, not in the grid costs, so the planner does not cycle the battery for a few cents (SPEC-planner §12.3, PU3). Not yet in Home Assistant.
- **Backtest:** option `--wear` (default €0.03/kWh); runs the planner and planner + X with and without wear and shows the cost including wear for every strategy.
- Measured on 9.5 months of own data (perfect knowledge): with wear €0.03 or €0.06 in the choice, the cost including wear is lower in both years (2026 and 2027 rules) than without, for the planner and for planner + X, at a slightly higher grid cost. Details in the project (BACKTEST-1).

### 0.7.0 — M5, step 3: planner core and backtest (no change in Home Assistant yet)
- **Planner core** `core/planner.py` (SPEC-planner §1, §3): per price slot one action — charge from the grid (L), hold (H), deliver (N) or, when allowed, export at full power (X, off by default, B12) — with the lowest total cost over the horizon. Dynamic programming backwards over the energy in the battery (40 steps, linear interpolation) and the previous action (switching costs €0.02 per charge start, €0.005 per hold start), then a forward pass from the real energy. End value: the cheapest price in the horizon × discharge efficiency. Solar surplus goes into the battery first; with a negative export price surplus solar earns nothing and X is not used. Load margin steers the choice only.
- Tests: within €0.005 of brute force on random scenarios (with and without X), cheap charging / expensive delivering, no charging when the spread does not cover the losses, holding for the evening peak, 192 quarters in well under a second.
- **Backtest** `tools/backtest.py` (§12.2): real quarter prices, P1 per hour, a solar counter and (optional) battery counters; house consumption derived per hour; strategies no battery, zero meter, planner, planner + X, with 2026 rules (net metering) and 2027 rules, using the tariff table (default Zonneplan). Price horizon as in practice (tomorrow from 13:00, before that today's pattern). Data stays private (B18). Smoke test on synthetic files.
- Not yet: the planner in Home Assistant (mode Dynamic Forecasting), consumption profile and solar forecast (perfect knowledge in the backtest for now), efficiency per power band, calibration penalty, PU1–PU6.

### 0.6.3 — tuning: aim for 5 W import while delivering (was 15 W)
- **Seen in the live test of 25-11 (0.5.4) next to the previous system:** ZEPHYR averaged +13 W on the grid while delivering; the previous system ±0 W (alternating import and export). Within the dead zone of ±25 W around the target, ZEPHYR does not correct, so with a target of 15 W the grid stayed between −10 and +40 W, mostly on the import side.
- **Change:** `target_grid_deliver` 15 → 5 W. With net metering (saldering) a little export costs nothing; smaller than 5 W makes little sense with commands in steps of 30 W.
- Simulator (slow-starting set, varying load with meter noise, 5 × 30 min): average grid +20 → +10 W, import 12.3 → 8.7 Wh, export 2.6 → 3.9 Wh, the same number of writes, within ±50 W 96 → 97 %.

### 0.6.2 — fix: counters emptied when switching live/shadow
- **Seen in the third live test (25-11, 0.5.4):** 33 successful live writes, but the counter showed 5 RAM writes after switching back to shadow mode.
- **Cause:** switching between live and shadow mode started the per-set bookkeeping over, and the write and relay counters with it. The flash safety net (PLAN-M4b §2.7) lost its history too, so after a switch it could allow more flash writes than 10 per hour / 50 per 24 hours.
- **Fix:** the counters (RAM, flash per cause, skipped, relay) now survive the switch; only the write bookkeeping starts over. The 0 W written when switching off (or when HA stops) now counts as a RAM write.
- Tests: `test_counters_survive_switching_live_and_back` (core) and `test_counters_keep_live_writes_after_switching_off` (HA); both fail on 0.5.4.
### 0.6.1 — M5, step 2: tariff table (B28)
- **Choose your energy supplier** in the options instead of entering tariffs: ZEPHYR then takes the supplier's margins, solar bonus and VAT on export after net metering, plus the country's energy tax and VAT per date, from its **tariff table** (`custom_components/zephyr/data/tariffs.json`). "Own tariffs" stays possible; the fixed costs per month apply in both cases.
- **Only checked amounts:** a supplier is listed once a user of that supplier has checked the amounts against an invoice (`verified`). The first entry is Zonneplan (checked against an invoice on 25-11-2026): margin €0.02 incl. VAT on import and export, 10 % solar bonus.
- **Kept up to date:** the table ships with every version; ZEPHYR fetches the newest one from GitHub once a month, when the supplier choice changes, and at startup when due (at most one attempt a day). Without a connection: the newest of the stored and the shipped table. No scraping of supplier websites.
- **Maintained with pull requests:** a format check runs in CI (`tests/core/test_tariff_table.py`): dates ascending, amounts in range, a link to the supplier's tariff page and the date it was checked.
- The tariffs in use and their source (supplier, period, date checked, table date) are in the cost sensors' attributes and in the diagnostics (`costs.tariffs`: origin of the table, last fetch, last error).

### 0.6.0 — M5, step 1: cost log with own tariffs (B38)
- **Cost log per quarter:** grid import and export, battery charged and delivered (AC), solar and the Nord Pool price at the start of the quarter. Costs in three situations: **actual**, **without battery** (the battery's exchange removed, netted per quarter) and **without battery and solar** (needs the solar counter). Savings split into solar (direct / exported) and battery, the battery part again into **solar via the battery** (two pools, solar and grid, conversion losses included) and the **price difference** (trade). Also in shadow mode: then it shows the costs of the current system.
- **Own tariffs** in the options: energy tax (default €0.09161, NL 2026), supplier margin on import and on export, VAT (21 %), fixed costs per month (optional, shown next to the totals). All-in import = (market + margin + energy tax) × (1 + VAT). **Net metering** for quarters before 1-1-2027: export at market incl. VAT plus energy tax incl. VAT; export above the year's import loses that part (yearly correction in the year total). **Solar bonus** (optional, %): extra over (market + export margin) for export between sunrise and sunset when that amount is positive, as Zonneplan's Zonnebonus (10 %); not part of net metering. The supplier table (B28) follows.
- **Energy:** the P1 power integrated every second (a P1 older than 10 s is a gap), or optionally the meter's kWh counters (tariff 1 + 2, suggested for DSMR), which then win. A quarter is complete when ≥ 95 % of it was measured.
- **Entities** `sensor.zephyr_costs_today|month|year` and `sensor.zephyr_savings_today|month|year` (€, `state_class: total`, `last_reset`), with the breakdown, kWh, effective price per kWh, mean import price and quarters without price or incomplete as attributes.
- **Action `zephyr.export_costs`** (start, end; default this month): all stored quarters as CSV in `config/zephyr/`; returns the path and the number of rows.
- Storage: quarters per month (24 months), day totals without limit; written at unload/reload too. Diagnostics: tariffs, pools, today, this month, the last 8 quarters. Test dashboard: a cost card.
- Specification: `SPEC-kosten` (replaces SPEC-planner §8). Plan fields (planned action and cost) are stored empty until the planner.

### 0.5.4 — fix: live control over- and undershot
- **Seen in the second live test (25-11, 0.5.3):** the start was right (no doubling), but then 510 → 940 W (export ~440 W), back to 390 W, 140 W (import ~340 W), and so on.
- **Cause:** 0.5.3 compared the set's report with the P1 value of 1.5 s earlier, assuming the report always lags that much. Here the report was nearly fresh, so a new battery value was set against an old P1 value from before the set had started.
- **Fix:** no fixed shift any more. After each command live control waits until the set has reached it (as in 0.5.3) **and then 2 s longer** (`after_reach`), so P1 and the report show the same state, whatever the report lag. Clearly-worse cases (export) still react at once.
- Simulator, varying load: with a report lag of 0.2 s 19 writes instead of 37, no stop to 0 W (was 2), 76 % within ±50 W (was 62 %); the same with lags of 1.5 and 3 s. New scenario `test_fresh_reports_do_not_cause_overshoot` (fails on 0.5.3).

### 0.5.3 — fix: live control doubled every start
- **Seen in the first live test (25-11):** house ~530 W, ZEPHYR commanded 520 W, then 1030 W, then 1290 W; the set exported ~700 W, ZEPHYR went to 0 W, the relay opened and the cycle started again about every 25 s.
- **Cause:** live control trusted its last command once the settle time (~5.6 s) had passed. A set starting from 0 W with the relay open needs 9–11 s before power shows in the report, so P1 still showed the full demand and ZEPHYR added it a second time. When stopping, the report still showed the old power while P1 already showed the export, so ZEPHYR stopped completely.
- **Fix:** live control now works from the **measured** power of the set, with P1 taken 1.5 s earlier so both describe the same moment (as the twin does), and after a command it **waits until the set has reached it** (or 15 s, `reach_timeout`) before correcting again, unless things get clearly worse (export).
- Simulator: a set model with a slow start after the relay opened (`relay_off_on_zero`); scenarios `tests/scenarios/test_live_start.py` (the first fails without the fix). With a realistic slow set the simulator shows no doubling and no on/off cycle; accuracy and grid energy are as before, with fewer writes.

### 0.5.2 — M4b, step 3: test dashboard
- **Test dashboard** `dashboards/zephyr-test.yaml` (standard cards only): the switch "ZEPHYR controls the battery", the mode, write-test buttons (deliver 300 W, charge 300 W, stop; shown only in Standby with the switch off), a graph of grid, battery and ZEPHYR's target, the current state and the counters. How to add it: see the README.
- **`binary_sensor.zephyr_expensive_hour`**: on in one of the most expensive hours; attributes: price now, next expensive hour, charging for the reserve now and in which slots. Unavailable without a price sensor.
- The write and relay counters per set are now enabled by default (new installations), with the flash writes per cause and `flash_paused` as attributes.
- README: live control and the test dashboard.

### 0.5.1 — M4b, step 2: expensive hours, reserve, safety
- **Deliver only in the most expensive hours** (zero-meter control, optional). Choose a Nord Pool price sensor in the options (the custom integration with `raw_today` / `raw_tomorrow`; suggested automatically). ZEPHYR then delivers only in the N most expensive hours of the day (default 4; quarter-hour prices count as N × 4 quarters), optionally only above a minimum price. Outside those hours the battery stays at 0 W in RAM and charges from solar as usual. Without prices: no delivering, and the reason says so. Without a price sensor nothing changes.
- **Reserve** (default 20 %, soft like the buffer of B37): below the reserve ZEPHYR charges from the grid in the cheapest hours before the next expensive block, just enough to reach it. In the expensive hours the reserve may be used down to the minimum SOC; it never stops delivering. 0 = off.
- **A second controller is detected**: while live, if the set twice in 5 minutes reports limits ZEPHYR did not write, ZEPHYR stops writing, switches back to shadow mode and raises a repair notice.
- **Flash safety net**: more than 10 flash writes per set in an hour (or 50 in 24 hours) and standby becomes 0 W in RAM until the count drops. Flash writes per cause (standby, SOC limits, write test) and `flash_paused` in the diagnostics.
- **smartMode check**: reports with `smartMode` 0 while ZEPHYR's last command was in RAM are counted (`control.live.writes.*.smartmode_reverted_24h`).
- Diagnostics: `control.price` with the decision (expensive now, next expensive hour, reserve charging slots).

### 0.5.0 — M4b, step 1: live control
- **`switch.zephyr_control` ("ZEPHYR controls the battery")**, off by default. Switching it on is refused (with the reason) when the P1 is not reporting, a set is offline, reports an error or a different serial number, or a write test runs. Switching it off writes 0 W once (RAM) and then nothing more, so the current system can take over.
- **Taking over without a dip** (B35): going live, ZEPHYR continues from the power the set delivers or charges now, not from 0 W.
- **Writer**: per set one request at a time; a newer command replaces one that waits; a failed write is not retried (the next step sends the current setpoint). Successful and failed writes, the last error and the duration are in the diagnostics (`control.live.writes`).
- **After a restart** (test phase, option *Live control off after a restart*, on by default): the switch stays off and a repair notice says so. With the option off, the switch comes back as it was.
- **Home Assistant stops, or ZEPHYR is reloaded while live**: all sets get 0 W first.
- **Write test**: action `zephyr.test_command` (power in W, + charging / − delivering; duration ≤ 60 s). Only in shadow mode with the mode Standby; writes the command in RAM, then standby (flash). The reports during the test are in the diagnostics (`control.live.test`).
- Not yet in this step (PLAN-M4b): detecting a second controlling system, the flash safety net, "only the N most expensive hours" with a reserve, and the test dashboard.

### 0.4.12
- **Shadow mode with a virtual set (twin).** Until now ZEPHYR computed from the real set's power, which the current system decides. Its loop never closed: every step corrected an error it did not cause, so the shadow counters said little about live control (seen at a tester: ~400 writes per hour). Now a virtual set carries out ZEPHYR's commands (start-up, ramp and report lag as measured) and ZEPHYR works with a virtual grid: measured P1 − real set + twin. The house and the solar panels stay real.
  - The real set's power is known from a report 1–3 s old, so P1 and the twin are taken `twin_delay` (1.5 s) earlier to match it. Without that, every change by the other system showed as a short spike that ZEPHYR chased.
  - Simulation, half an hour with noise, a kettle and a cloud, another controller driving the set: 86–110 shadow writes against 98 for ZEPHYR live, the same direction swaps, grid energy within a few Wh. With a grid charge by the other system the twin still charges only from solar, as live.
  - Replay of the tester's decision log (14 min): 28 writes and no direction swap, against 46 when following the real set.
  - Diagnostics: `control.twin` with grid import and export since the start, measured (current system) and virtual (ZEPHYR), and the real and virtual battery power. The decision log has `p1` and `battery` of the twin next to `p1_measured` and `battery_real`.
  - The relay counter now counts the twin's direction swaps and standby: what ZEPHYR would switch, not what the current system switches.
- **No direction swap for a small demand** (`reverse_min_power` 250 W, `reverse_window` 120 s). A set that was charging or delivering in the last 2 minutes only swaps for at least 250 W; below that it idles at 0 W. Seen in shadow mode: charging ~1.9 kW from solar, a 2.1 kW load for ~40 s. ZEPHYR stopped the charging (right), then delivered 110–190 W for 20 s and swapped back (two relay switches for ~1 Wh, and 16 s of exported solar on the way back). Now the charging stops and resumes at once. After 2 minutes idle the normal minimum of 100 W holds again (evening: delivering after a day of charging).
- **Swapping direction takes `switch_delay`, not longer.** Two things restarted the 10 s wait one sample after it began: the start hysteresis (two samples above `min_power`) and the step filter, which held the rise of the grid caused by ZEPHYR's own stop of the charging. Simulation: delivering 21 s after a large load instead of 11 s. The step filter now also lets the rise through while the last direction was charging; a short peak is still not delivered for, because the swap waits `switch_delay`.
- **Minimum change per power command** (`min_command_step` 30 W, was 20 W or 5 %). Changes of 10–20 W wait for the 60 s refresh, which now sends the latest setpoint. In live control the dead zone already keeps steps at ≥ 30 W; in shadow mode this removes the 10 W writes on meter noise (seen: −180, −170, −180, −190 W within 10 s), so the shadow counters come closer to what live control would write.

### 0.4.11
- ZEPHYR logo and icon. From Home Assistant 2026.3 they show on the integrations page and in HACS (light and dark variants, in `brand/`). Also at the top of the README.

### 0.4.10
- The refresh after 60 s is also skipped when the set reports a limit within 10 W of ZEPHYR's setpoint. In shadow mode the current system writes exact values (such as 296 W) while ZEPHYR rounds to 10 W; that caused a "write" every minute (seen at a tester: about 60 of 68 writes per hour).

### 0.4.9
- Shadow mode: when the grid is in balance, ZEPHYR's setpoint follows what the set really does (decided by the current system) and counts no write. Before, the setpoint of an earlier step stayed visible (seen at a tester: −410 W while the set delivered 150 W with the grid at +25 W). Live control is unchanged.
- Relay switches: sets that do not report `acStatus` (SolarFlow 2400 AC+) show *unknown* instead of 0, with the attribute `relay_reported: false`.

### 0.4.8
- Step filter only while delivering or idle. While the battery charges from solar, a rise of the grid power (a cloud over the panels or a load switching on) now lowers the charging at once. Before, the rise was held for up to 10 s and the charge setpoint could even go up, charging from the grid (seen in shadow mode at noon: +2.2 kW import with the charge setpoint raised).

### 0.4.7
- Product names are recognised with spaces, dashes or underscores and in any case (for example "SolarFlow800 Plus" or "solarflow-800-plus"), B23.

### 0.4.6
- **Solar forecast next to the real production** (B31, B32). Two optional sensors in the options:
  - the forecast for tomorrow with half-hour detail (Solcast `…_forecast_tomorrow`);
  - the solar production counter in kWh.
- Every evening at 23:00 ZEPHYR stores tomorrow's forecast (mid, low and high estimate per half hour) and every hour the counter. Kept for 400 days in ZEPHYR's own storage.
- The diagnostics show the last 60 days (forecast against production) and the raw data of the last 3 days.
- This is the yardstick for the planner's forecast correction and uncertainty (M5). The data cannot be recovered later, so collection starts now.
- P1 options: on a single-phase connection whose meter only offers per-phase sensors (`…_power_consumed_phase_1` / `…_power_produced_phase_1`), that pair is suggested. Not when other phases exist.

### 0.4.5
- Step filter: a rise is measured from the lowest P1 value of the last 2.5 s (`step_window`), not only from the previous sample. A meter sample can fall halfway a rise (seen live: −21, 417, 2263 W); the filter then held at 417 W instead of at the level before the peak.

### 0.4.4
- **P1 filters before the controller** (B20, B22), both on time so a slow meter is not filtered more:
  - *Noise filter:* within 75 W of the mean of the last 3 s, the controller gets that mean. Replay of recorded days: 17–32 % fewer writes, same accuracy and grid energy.
  - *Step filter:* a sudden rise of more than 800 W (above max(previous value, 0)) is held back for at most 10 s; a drop is never held. Short peaks such as a boiling-water tap heating its tank (every ~34 min, ~2 kW for 4–10 s) are no longer chased. A longer load is followed after 10 s (scenario B2 now allows step hold + 8 s).
  - The number of held steps is in the diagnostics (`p1_filter`).
- Replay tool: `--battery` for one signed battery sensor and `--compare-filters` to compare filter settings on a recording.

### 0.4.3
- P1 options: when the DSMR import and export sensors are found and no P1 sensor was chosen before, *Import and export* is the default. When only the two sensors are filled in, they are used even if the choice was left on *One net sensor*.

### 0.4.2
- **P1 as two sensors** (B30): in the options choose either one net sensor or the import and export sensors as the DSMR integration provides them (kW or W). ZEPHYR then sees every meter telegram, also when the value stays the same, instead of relying on a combined template sensor that only reports changes. The DSMR pair is suggested automatically. Both sensors of one telegram are combined after 0.2 s, so ZEPHYR never sees half a telegram.
- **Repair notice when no P1 meter is chosen**, for example right after a fresh install. It disappears as soon as a P1 source is set.

### 0.4.1
- Counters per set for writes and relay switches, over the last hour and 24 hours: power commands (RAM), standby and SOC limits (flash), skipped refreshes, and relay switches seen in `acStatus`. In the diagnostics and as two diagnostic sensors per set (*Writes (24 h)*, *Relay switches (24 h)*, off by default). In shadow mode the writes are what ZEPHYR would send; relay switches are what the set really does.
- The refresh every 60 s is skipped when the set already reports exactly the same command (same direction and limit, `smartMode` 1). Shadow data showed ~35 of 108 would-be writes in an hour were such refreshes at a constant 2400 W.

### 0.4.0
- **New name: ZEPHYR** (Zendure Energy Planning, Home Yield & Regulation), was ZEM. The repository is now `cardinal808/ZEPHYR` (the old address redirects).
- **Breaking:** the integration domain is now `zephyr` (was `zem`). Entities are renamed from `sensor.zem_…` to `sensor.zephyr_…`. To upgrade: remove the ZEM integration and the old custom repository in HACS, add `https://github.com/cardinal808/ZEPHYR`, install ZEPHYR, restart Home Assistant and add ZEPHYR again. Shadow mode only, so nothing is lost apart from history.

### 0.3.9
- `faultLevel` alone no longer counts as a fault; only `is_error` does. A 2400 AC+ at 100 % reported faultLevel 2 without an error, and ZEM then took the set out of control ("No set available"). (Was meant for 0.3.8 but missed the merge.)
- A silent P1 sensor with a balanced grid is not stale right away. Many P1 sensors only report changes; at exactly 0 W they stay silent, and ZEM went to 0 W after 10 s (seen several times per minute in shadow mode). Within the dead zone ZEM now holds the setpoint for up to 30 s; with an unbalanced grid the 10 s limit stays.

### 0.3.8
- `faultLevel` alone no longer counts as a fault; only `is_error` does. A 2400 AC+ at 100 % reported faultLevel 2 without an error, and ZEM then took the set out of control ("No set available"), so it would not have delivered in the evening. The value stays visible in the diagnostics.
- Battery recognition below was built as 0.3.4 but merged late. Versions 0.3.5–0.3.7 were merged without raising the version number in `manifest.json` (it stayed 0.3.3); a test now checks that the manifest matches this changelog.
- Batteries recognised by serial number: AB1000, AB1000S, AB2000(S/X), AB3000X, AB3000L and the built-in batteries of the 2400 Pro, 2400 AC+, 4000 AC+ and AIO 2400 (facts from the official Zendure integration, MIT).
- All sets with the local zenSDK API in the model table (800, 800 Plus, 800 Pro, 1600 AC+, 2400 AC, 2400 AC+, 2400 Pro, 4000 AC+); model names are matched case-insensitively.
- Unknown battery: repair notice in Home Assistant, capacity by hand via *Reconfigure* on the set, and type and serial prefix (not the full serial) in the diagnostics.

### 0.3.7
- The reason stays steady between two decisions. With a full battery and solar surplus it alternated every second between "Battery full" and "Demand too small" (seen in shadow mode).

### 0.3.6
- Slow meters (DSMR 4, a new value about every 10 s) are supported: "P1 too slow" now only above 25 s, and the 0 W / standby safety times scale with the meter (at least 2.5 and 6 intervals). Before, a DSMR 4 meter would regularly have been seen as too slow or stale.
- Slow meters use full correction (gain 1.0): the controller already waits for a new P1 value after the set has settled. Simulation with a 10 s meter (±1.5 s): 95 % within ±50 W; 15 s: 94 %; 20 s: 87 %.
- At start-up, until the meter's interval is known, only a lost P1 (60 s) counts.
- Simulator: meter jitter and stepping every second like Home Assistant.

### 0.3.5
- P1 interval is measured between new values, not between reports. Some integrations re-report the same value much more often than the meter sends one (seen: every 0.4 s for a meter with a new value every 10 s); ZEM then treated a slow meter as fast.
- The controller decides once per new P1 value. Repeats of the same value in between no longer lead to new setpoints (in shadow mode this gave a write every 3 s).

### 0.3.3
- SolarFlow 2400 AC+ recognised: model name, limits and the 2.4 kWh built-in battery (before, its capacity was too low by 2.4 kWh). Thanks to a tester for the diagnostics.

### 0.3.2
- Minimum and maximum state of charge in the options (Configure). Defaults stay 10 % and 95 %.

### 0.3.1
- After a (re)start, Zero meter waits up to 60 s for the first P1 report and leaves the sets alone. Before, it would have sent standby immediately (seen in the shadow-mode diagnostics).

### M3 – Controller and shadow mode (0.3.0)
- `core/controller.py`: zero-meter controller in position form. It starts from its own last command (the report lags), waits until the set has settled (start-up 2.5 s, ramp 330 W/s, report lag), then corrects the whole grid error. Separate grid targets for delivering (+15 W) and charging from solar (−30 W), dead zone, minimum power with start/stop hysteresis, 10 s delay before switching between charging and delivering, slow P1 meters handled.
- `core/engine.py`: modes Standby, Zero meter, Fast charge, Fast discharge; P1 freshness (0 W after 10 s, standby after 60 s); full/empty with hysteresis, temperature limits, discharge block; recharge below the minimum; SOC limits aligned once; write rules (only on change, 2 s apart, acMode only on a change of direction, 60 s refresh, standby after 5 min); reasons in English and Dutch.
- `sim/`: closed-loop simulator (set model with start-up, ramp and report lag) and scenarios B1–B12 as tests.
- `tools/replay_opname.py`: replays a recorded day (Home Assistant history CSV) through the simulator and compares with the recorded system. On two recorded evenings: within ±50 W 93–95 % of the time (recorded system 75–78 %).
- Home Assistant: P1 meter in the options (suggested automatically), mode select, setpoint, grid power, current action, reason, P1 status, would-be setpoint per set, decision log in diagnostics. **Shadow mode: nothing is sent to the sets.**
- Default gain 1.0 instead of 0.7/0.9 (SPEC-basis): the controller now waits for the set, so it can correct fully; this was clearly better in simulation.

### M2 – Home Assistant integration, read-only (0.2.0)
- Config flow: add a set by IP address or via discovery (`_zendure._tcp`); one ZEM installation with up to 3 sets as subentries; a known set that gets a new IP address is followed automatically.
- One reader per set (every 5 s). A set goes offline after 3 failed reads and comes back after 2 good ones; one unreachable set never blocks the others or the start of ZEM.
- A different serial number at a set's address is refused and reported as a repair issue.
- Entities per set and for the installation (English entity ids, Dutch and English names). Totals follow SPEC-meerdere-sets: capacity-weighted SOC, offline sets keep counting for energy for 5 minutes.
- Diagnostics with serial numbers and IP addresses hidden (only the first letter of pack serials, which identifies the pack type).
- Nothing is written to the sets.
- CI: core tests without Home Assistant, integration tests with Home Assistant, strict mypy, hassfest.

### M1 – Core: reading the local zenSDK API
- `core/zensdk.py`: interpret `/properties/report` (scales: 0.1 K temperatures, 0.01 V, 0.1 A with two's complement, SOC limits in 0.1 %), derive status (fault, calibration, bypass, full/empty, charging/delivering, standby), instantaneous conversion efficiency, and build commands (power in RAM, standby and SOC limits in flash, grid export). Only whitelisted properties can be written; requests stay below 512 bytes.
- `core/device_table.py`: known models and packs (SolarFlow 2400 Pro built-in battery, AB3000L), matched on model + packType + serial prefix; temperature limits with a safety margin.
- `core/client.py`: async HTTP client for one set with timeouts and clear errors.
- Tests with real reports from a SolarFlow 2400 Pro (serial numbers replaced): standby, charging 2.4 kW, delivering 0.76 kW and 2.4 kW.
- CI: ruff, mypy (strict on the core), pytest.

Sign convention: battery power + = charging, − = delivering; grid + = import.
