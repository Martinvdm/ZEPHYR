<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
    <img src="docs/logo.png" alt="ZEPHYR" width="280">
  </picture>
</p>

# ZEPHYR

*Zendure Energy Planning, Home Yield & Regulation*  
**Forecasting Tomorrow. Planning Today.**

[English](README.md)

**ZEPHYR** is een Home Assistant-integratie (HACS) voor thuisaccu's van Zendure. ZEPHYR praat rechtstreeks met je Zendure-set in je eigen netwerk (de lokale zenSDK-API, geen cloud), houdt je P1-meter op nul en plant per kwartier wanneer de accu laadt, vasthoudt of levert, op basis van dynamische stroomprijzen, de zonverwachting en wat je huis gewoonlijk verbruikt.

![Het scherm Plan: prijzen en het accuplan voor vandaag en morgen](docs/plan-nl.webp)

*Het scherm Plan (voorbeelddata): wat de accu nu doet, de prijzen van vandaag en morgen, het verwachte laadpercentage en in gewone taal waarom dit het plan is. Hier levert ZEPHYR aan het huis tijdens de dure avond, laadt het uit het net in de goedkoopste kwartieren van de nacht en dekt het de ochtend- en avondpiek van de volgende dag.*

> **Status: in ontwikkeling.** ZEPHYR werkt en wordt getest op echte installaties, maar is nog niet af. Er verandert nog van alles. Zie de [CHANGELOG](CHANGELOG.md) voor de wijzigingen.

## Wat het doet

**Stuurt de accu**
- **Nul op de meter:** volgt je P1-meter, laadt de accu met zonne-overschot en levert wat het huis verbruikt, zodat er zo min mogelijk naar of van het net gaat.
- **Dynamische Forecasting:** dezelfde regeling, gestuurd door een plan. ZEPHYR bepaalt per kwartier of de accu laadt (met zon of uit het net), de lading vasthoudt voor later, of levert.
- Daarnaast **Standby**, **Snel opladen** en **Snel ontladen**.
- **Schaduwmodus:** ZEPHYR kan eerst naast je huidige systeem meedraaien en alleen uitrekenen wat het zou doen, zonder de accu aan te sturen. Live sturen is één schakelaar.
- **Veiligheid voorop:** bij twijfel (geen meterdata, set offline, een ander systeem stuurt de set) gaat ZEPHYR naar 0 W. Stopt Home Assistant, dan gaat de accu eerst naar 0 W.

**Plant vooruit**
- Gebruikt de day-ahead-prijzen (Nord Pool) van vandaag en, zodra bekend, morgen; optioneel een prijsverwachting voor de dagen daarna.
- Gebruikt je zonverwachting (Solcast of de verwachting uit het Energie-dashboard).
- Leert je huishoudelijk verbruik per kwartier, voor werkdagen, weekenden en feestdagen.
- Laadt alleen uit het net als dat goedkoper is dan wachten, inclusief rondgangsverlies en slijtage van de accu.
- Houdt rekening met verbruik dat je niet uit de accu wilt halen (zoals verwarmen met de airco), apparaten die je inplant (wasmachine, droger, vaatwasser), een vakantiemodus en negatieve terugleverprijzen (dan kan het je omvormer begrenzen).
- Kan een ingepland apparaat op de geadviseerde tijd starten: ZEPHYR zet *Nu starten* aan (`binary_sensor.zephyr_<apparaat>_start_now`) en de [blueprint start apparaat](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fcardinal808%2FZEPHYR%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fzephyr%2Fstart_appliance.yaml) start het via Home Connect, Miele of een slimme stekker.

**Laat zien en legt uit**
- Een eigen paneel in de zijbalk van Home Assistant: **Plan**, **Stroom** (live stroomflows door je huis), **Accu** (laadpercentage, cellen, wat de accu per dag deed), **Besparing**, **Instellingen** en **Diagnose**. Nederlands en Engels, licht en donker.
- Houdt per kwartier een kostenlogboek bij: wat je betaalde, en wat je zonder accu of zonder zon had betaald.
- Houdt eigen energietellers bij voor de accu, met gaten gevonden en opgevuld.

## Installatie
1. In HACS: *Aangepaste repositories* → `https://github.com/cardinal808/ZEPHYR` toevoegen als type *Integratie*, daarna **ZEPHYR** installeren.
2. Herstart Home Assistant.
3. Meestal wordt je set automatisch gevonden (*Instellingen → Apparaten en diensten*). Anders voeg je **ZEPHYR** toe en vul je het IP-adres van de set in.
4. Open het paneel **ZEPHYR** in de zijbalk → *Instellingen* en kies je P1-meter, prijsbron en zonverwachting (er worden voorstellen getoond). ZEPHYR start in de schaduwmodus.

Vereisten: HEMS uit in de Zendure-app; Home Assistant 2026.1 of nieuwer.

Overstappen van de pakketten van Gielz of de Forecasting-fork: [oude entiteiten en hun vervanger](docs/migratie-nl.md).

## Ondersteunde sets en accu's
ZEPHYR herkent een set aan het veld `product` in de lokale zenSDK-melding en een accu aan het begin van het serienummer.

| Set | Status |
|---|---|
| SolarFlow 2400 Pro | **Getest**, live |
| SolarFlow 2400 AC+ | **Getest**, live (ook op firmware 2.1.0) |
| SolarFlow 2400 AC | **Getest**, live (één gebruiker, vier AB3000X) |
| SolarFlow 800 Plus | **Getest**, live (drie sets met elk een AB2000L) |
| SolarFlow 1600 AC+ | **In gebruik** in schaduwmodus (één gebruiker, twee AB2000L, naast een 800 Plus) |
| SolarFlow 800, 800 Pro, 4000 (Mix) AC+ | In de tabellen, nog niet getest |
| SolarFlow 800 AC+, 800 Pro 2, 3000 Mix AC+, 4000 Mix Pro | Lokale API verwacht, nog niet in de tabellen: uitlezen werkt, de capaciteit vul je zelf in |
| SolarFlow Hub 1200/2000, Hyper 2000, Ace 1500, AIO 2400, SuperBase | **Niet ondersteund** (geen lokale zenSDK-API) |

| Accu | Status |
|---|---|
| AB2000L, AB3000L, AB3000X, ingebouwde accu's van de 2400 Pro, 2400 AC+ en 800 Plus | **Getest** |
| AB1000, AB1000S, AB2000, AB2000S, AB2000X; ingebouwde accu's van de 800 Pro, 1600 AC+ en 4000 AC+; de accu van de AIO 2400 als pack aan een SolarFlow | In de tabellen, nog niet getest |
| AB3000S, Satellite Battery B6400 | Nog niet in de tabellen |

- **Meer dan één set:** tot zes sets in één installatie, in schaduwmodus en live. ZEPHYR verdeelt het vermogen over de sets (eerst een voorkeursset, als je die kiest), binnen de groepszekering per fase.
- **Jouw model of accu staat er niet bij, of is nog niet getest?** Een diagnose-download (Home Assistant → ZEPHYR → ⋮ → *Diagnostische gegevens downloaden*) is genoeg om hem toe te voegen; serienummers staan er niet in.
- Accu niet herkend? Home Assistant toont een reparatiemelding. Vul de capaciteit in via ZEPHYR → de set → *Opnieuw configureren*, en open graag een issue met de regel uit de melding.

## Herkomst
ZEPHYR is een nieuwe implementatie. Het bevat geen code of tekst uit andere Zendure-integraties of -pakketten. Waar andere projecten zijn geraadpleegd, is alleen hun gedrag vergeleken, nadat onze eigen specificatie was geschreven.

## Licentie
MIT, zie [LICENSE](LICENSE).
