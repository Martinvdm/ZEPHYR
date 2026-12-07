### Een zonteller die elke dag op 0 begint is geen storing meer

Sommige omvormers hebben alleen een teller voor vandaag, die 's nachts weer op 0 begint. ZEPHYR zag die daling als een storing: het kostenlogboek bleef de hele nacht op de oude stand wachten, en de werkelijke zonopbrengst per dag bleef leeg.

Een daling van een teller wordt nu één meting vastgehouden, zoals HA's eigen statistiek dat doet:
- Komt de teller daarna terug op de oude stand of hoger, dan was het een storing en telt er niets.
- Blijft hij laag, of stijgt hij vanaf de nieuwe waarde, dan is het een reset en telt ZEPHYR vanaf die waarde verder.

Dit geldt voor het kostenlogboek, de zonopbrengst per uur en per dag, en het zonvermogen dat uit de teller wordt geschat. Een eenmalige 0 geeft daar ook geen vermogenspiek meer. Resets staan apart in de diagnose (`counter_resets`).

ZEPHYR herkent ook een dagteller aan de naam, `last_reset` of `state_class: total`. Het paneel kan dan aanraden een totaalteller te kiezen.
