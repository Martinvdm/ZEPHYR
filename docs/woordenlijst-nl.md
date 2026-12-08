# Woordenlijst (Nederlands)

Eén term per begrip in de Nederlandse teksten van ZEPHYR: het paneel (`frontend/src/locales/nl.json`), de HA-vertaling (`custom_components/zephyr/translations/nl.json`), de Nederlandse teksten in Python en de Nederlandse documentatie. Sleutels, entity-id's en state-sleutels blijven zoals ze zijn.

Gebaseerd op de taalsuggesties uit [#434](https://github.com/cardinal808/ZEPHYR/pull/434).

De tabel hieronder is ook de invoer voor een test: de kolom **Patroon** (een reguliere expressie, hoofdlettergevoelig) mag in geen enkele Nederlandse tekst voorkomen. `{placeholders}` tellen niet mee.

| Term | Niet gebruiken | Patroon | Voorbeeld |
|---|---|---|---|
| mislukte uitlezingen | reads | `\breads?\b` | *Mislukte uitlezingen* |
| P1-meting weggevallen | P1 weg | `P1 weg\b` | *P1-meting weggevallen* |
| P1-meting verouderd | P1 niet vers | `P1 niet vers` | *P1-meting verouderd* |
| Vaste kosten per maand | Vast per maand | `Vast per maand` | *Vul Vaste kosten per maand in.* |
| automatisering | automation | `\b[Aa]utomations?\b` | *een HA-automatisering* |
| stand-by | standby | `\b[Ss]tandby\b` | *Modus Stand-by* |
| Snel laden | Snel opladen | `[Ss]nel opladen` | *Snel laden tot 80 %* (*Snel ontladen* blijft) |
| zonne-overschot | zonoverschot | `\b[Zz]onoverschot` | *Zonne-overschot bij negatieve prijs* |
| zonneverwachting | zonverwachting | `\b[Zz]onverwachting` | *Zonneverwachting* |
| minimaal vermogen | kleinste vermogen | `[Kk]leinste vermogen` | *zijn minimaal vermogen* |
| max. (afkorting met punt) | max zonder punt | `(?<![{\w])[Mm]ax\b(?![.}])` | *Laden max. 2.400 W* |
| Doelwaarde net | Doel net | `\bDoel net\b` | *Doelwaarde net bij leveren* |
| opslaan (instellingen) | bewaren | `\b[Bb]ewaren\b` | *Opslaan en herstarten*; energie: *vasthouden* |
| klimaatentiteit | klimaat-entiteit | `klimaat-entiteit` | *Airco: klimaatentiteit* |
| werkdagsensor | werkdag-sensor | `[Ww]erkdag-sensor` | *Werkdagsensor* |
| ct/kWh | c€/kWh | `c€` | *rond 1,5 ct/kWh* |
| procentpunt | %-punt | `%-punt` | *5 procentpunt* |
| kosten per laadstart | kost per laadstart | `\b[Kk]ost per` | *Kosten per laadstart* |
| programma (apparaat) | run | `\bruns?\b` | *geleerd uit 4 programma's* |
| prijsverschil | spread | `\bspread\b` | *prijsverschil 29 %* |
| rendement (laden + leveren) | round-trip efficiency, RTE | `[Rr]ound-trip\|\bRTE\b` | *Rendement 88 %* |
| SOC | SoC, laadstand | `\bSoC\b\|[Ll]aadstand` | *de SOC van de set* |
| afname / teruglevering | Import / Export (losse labels) | `^(Import\|Export)$` | *Afname*, *Teruglevering* |
| flashgeheugen (lopende tekst) | flash | `\bflash\b` | *in het flashgeheugen*; als kolomkop mag *Flash* |
| Tellers zonnepanelen | Zonnepanelen-tellers | `Zonnepanelen-tellers` | *Tellers zonnepanelen* |
| terugrekening op vorig jaar | backtest | `[Bb]acktest` | *bij terugrekenen op het vorige jaar* |
| Dynamische planning | Dynamische Forecasting | `Dynamische Forecasting` | *Dynamische planning* (state-sleutel `dynamic_forecasting` blijft) |
| melding op GitHub | issue op GitHub | `\bissue op GitHub` | *een melding op GitHub (issue)* |
| binaire sensor | binary sensor | `binary sensor` | *een binaire sensor* |

## Laten staan
- *live*: klein in lopende tekst, *Live* aan het begin van een zin of label.
- *Marketplace*: zo heet HACS in onze teksten.
- Sensornamen van andere integraties (*Lifetime energy*, *Active power*, *Average electricity price*): laten staan, als naam.
- *min* en *u* als eenheid van tijd (*5 min*, *2 u 10 min*): zonder punt.
