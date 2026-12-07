### Koelen naast stoken: koelgrens en een eigen dataset per stand

- Een airco die kan koelen krijgt een **koelgrens** (standaard 22 °C, 18–28 °C). Boven die buitentemperatuur rekent ZEPHYR met koelgraaddagen, zoals onder de stookgrens met graaddagen.
- ZEPHYR legt elk uur vast of de airco verwarmt of koelt (uit de klimaat-entiteit) en verdeelt het verbruik zo over de twee standen. Elke stand leert zijn eigen lijn, sluimer en uurprofiel.
- De dagen per stand blijven bewaard, ook na het seizoen: na de zomer geldt meteen weer wat in de winter geleerd is, en andersom.
- Bij de eerste start leest ZEPHYR eenmalig de statistieken van het afgelopen jaar (energieteller en buitentemperatuursensor), zodat koelen en stoken meteen een waarde hebben.
- Een warmtepomp of airco zonder koelstand krijgt geen koelgrens.
