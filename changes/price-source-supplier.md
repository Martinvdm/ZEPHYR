### Prijsbron: geen leveranciersensor, en een all-in Nord Pool-sensor zonder dubbele belasting

- De all-in sensor van een leverancier (Tibber, Zonneplan, Frank …) is niet meer te kiezen als prijsbron, niet in het paneel en niet in de opties (`supplier_all_in`). ZEPHYR heeft de kale marktprijs nodig en rekent de prijs van je leverancier zelf uit.
- Staat er al zo'n sensor ingesteld, dan kiest ZEPHYR vanzelf de beste gevonden marktbron (Nord Pool, ENTSO-e, EnergyZero), met een melding. Is er geen marktbron, dan alleen de melding: de toestand van de leveranciersensor gaat nooit als marktprijs naar de planner of de kosten.
- Nieuwe instelling *Deze bron is al all-in* (`price_all_in`) voor een Nord Pool- of ENTSO-e-sensor met btw/opslag erin: ZEPHYR rekent hem met de tarieventabel terug naar de marktprijs. De inkoopprijs is dan precies de sensorprijs (€ 0,5232 blijft € 0,5232, niet € 0,76). Teruglevering en saldering volgen de tabel.
- De status van de prijssensor meldt `no_prices` (geen prijzen in de sensor) en `supplier_all_in` als fout, en de vervanging (`replaced`), voor het paneel.
