### Herstart van de set alleen bij een echte herstart, en de setgeschiedenis blijft bewaard

- **`restart_rewrite`** kwam op een gewone dag ruim 130 keer voor. De sets tellen `messageId` van 0 tot 255 en beginnen daarna opnieuw bij 0. ZEPHYR zag elke keer dat de teller rondliep (om de paar minuten) als een herstart van de set. In de 3 minuten daarna telde een afwijkende limiet niet als tweede regelaar, en ZEPHYR schreef zijn limiet een extra keer. Een herstart is nu alleen:
  - de set komt terug na een offline-periode van minstens 60 s;
  - de eigen tijd van de set springt meer dan 60 s terug;
  - `messageId` daalt met meer dan 1.000.

  Een rapport dat nog een opdracht van ZEPHYR van de laatste 30 s toont, is nooit een herstart. In het logboek staat nu de reden met de waarden ervoor en erna. In de diagnose staat per set `restart_rewrite_24h`.
- **Setgeschiedenis na een herstart van HA:** sinds 0.8.270 begon de geschiedenis per set (24 uur) na elke herstart opnieuw. Bij een drukke start las ZEPHYR het bewaarde bestand pas nadat het zijn eerste opslag al had klaargezet. HA gaf dan die nieuwe, lege opslag terug in plaats van het bestand, en de volgende opslag overschreef het. ZEPHYR slaat nu pas op nadat het bestand gelezen is. Dat geldt ook voor de tellers, tekortperiodes en kalibratieperiodes. De hoogste temperaturen per dag (14 dagen) worden nu ook bewaard. De diagnose toont onder `shadow_store` wat er bij het opstarten is teruggelezen.
