### More than one solar counter, summed
OPDRACHT-zonteller-meerdere.
- The solar production counter setting takes several kWh counters (for example an inverter plus micro-inverters); ZEPHYR uses their total. An existing single counter is moved over automatically.
- When one of the counters is unavailable, ZEPHYR skips that reading instead of using a partial sum: no power estimate from it and no hourly reading for the solar forecast.
- The cost log takes the difference per counter, so a reset of one inverter does not give a negative quarter. The consumption profile and the backfill from the statistics also sum the counters.
- The diagnostics show the number of counters and per counter whether it is readable.
