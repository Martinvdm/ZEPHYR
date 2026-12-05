### Shadow mode: the comparison in euros

- In shadow mode ZEPHYR now prices every quarter: what the current system and ZEPHYR's twin cost on the grid, with that quarter's import and export price.
- Per day ZEPHYR's cost is corrected for what it left more or less in the battery (average import price of the day × efficiency per kWh), so it cannot win by emptying the battery. The saving is in the diagnostics (`control.twin.days`) and on *Stroom* (`shadow_today`).
