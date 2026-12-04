### Sensoren per accupack en cycli per set
- Per accupack, onder het apparaat van de set: **SOC** en **temperatuur** (hoogste celtemperatuur). Daarnaast laagste en hoogste celspanning en het celverschil, als diagnose en standaard uit. De naam heeft het nummer van de pack (*Pack 1 SOC*); het attribuut `serial_end` toont de laatste vier tekens van het serienummer.
- Een pack houdt zijn entiteiten als de volgorde in het rapport verandert. Een pack die verdwijnt, wordt *niet beschikbaar*; een nieuwe pack krijgt nieuwe entiteiten.
- **Cycli** per set: geleverd (accukant als de set dat meldt, anders AC) ÷ bruikbare capaciteit (capaciteit × (max-SOC − min-SOC)), vanaf de installatie van ZEPHYR. Plus **Cycli accu** voor de hele accu, gewogen naar de bruikbare capaciteit per set. De attributen `delivered_kwh`, `usable_kwh` en `offset` laten zien hoe de waarde berekend is.
- Per set een startwaarde *cycli vóór ZEPHYR* (bijv. uit de Zendure-app), via `zephyr/sets/update` (`cycles_before`) en zichtbaar in `zephyr/sets`. Het veld in het paneel volgt.
- Een andere integratie kan cycli anders tellen; kleine verschillen zijn normaal.
