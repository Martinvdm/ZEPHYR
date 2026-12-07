### Prijsbron: de sensor van je leverancier (Tibber …) is een geldige bron

- De all-in sensor van een leverancier (Tibber, Zonneplan, Frank …) mag weer als prijsbron. ZEPHYR weigert of vervangt hem niet meer; de melding van de vorige versie verdwijnt bij de start.
- De prijs van nu is de sensorprijs, all-in: er komt geen opslag, energiebelasting of btw meer bij.
- Prijzen vooruit: bij Tibber de eigen prijzen van Tibber (actie `tibber.get_prices`); bij andere leveranciers, of als Tibber een dag nog niet heeft, de marktprijzen van EnergyZero met de tarieventabel van die leverancier.
- Staat er bij Tarieven geen leverancier of *eigen tarieven*, dan telt de leverancier van de sensor. Een gekozen andere leverancier blijft staan.
- In de diagnose per dag de afwijking tussen de sensor en EnergyZero + tarieventabel (`prices.supplier_check`), als controle.
