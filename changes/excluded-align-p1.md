### "Niet uit de accu" met een snel apparaat: geen dip of piek meer

Bij een apparaat op *niet uit de accu* trekt ZEPHYR het vermogen van de meter van dat apparaat af van de P1, zoals een Quooker met een stekkermeter of een cloudmeter. Die meter loopt niet gelijk met de P1. Bij het aangaan liep hij achter of gaf hij rare tussenwaarden, en bij het uitgaan liep hij voor. Daardoor zakte de accu even naar ±100 W als de Quooker aanging, en ging hij bij het uitgaan kort naar het maximum. Op het moment dat de Quooker echt stopte, ging er ±1,6 kW het net op.

Nu volgt de aftrek wat de P1 laat zien:
- **Bij het aangaan** trekt ZEPHYR niet meer af dan het verbruik van het huis gestegen is. Toont de P1 de sprong al wel en de meter nog niet, dan neemt ZEPHYR na 3 s de sprong van de P1, begrensd op het vermogen dat het apparaat de vorige keer had.
- **Bij het uitgaan** houdt ZEPHYR de aftrek vast tot de P1 de daling ook laat zien, hooguit 60 s.
- **Na 30 s** gaat het weer zoals voorheen.

De aftrek gaat nu vóór het filter dat korte pieken tegenhoudt, zodat dat filter en de regelaar hetzelfde zien.

In het logboek staan het aan- en uitgaan met de basis en het tijdsverschil tussen meter en P1. Bij een beslissing staat ook de ruwe meterwaarde, als die anders was.
