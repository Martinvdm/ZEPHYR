### Large consumers against the outdoor temperature: the planner uses the forecast (step 2)
OPDRACHT-verbruikers-temperatuur, step 2. Only for a consumer with *Op buitentemperatuur* on and an active line (from 10 cold days); otherwise nothing changes.
- The house profile and the profile of the excluded part (B41) hold the mean of the last ±2 weeks. The planner now adds per day a × (expected degree days − the mean degree days of the last 14 days): more on a cold day, less on a mild one. Bounded: never below no use at all, at most twice the consumer's mean day.
- Spread over the hours by the consumer's own hourly profile (its own control and night setback decide when it runs).
- Split between the house and the excluded part by the share of the consumer's use the excluded profile holds (the excluded part is not fed from the battery; the rest may be).
- Diagnosis `temperature_use.corrections` for today and tomorrow (`delta_kwh`, `baseline_kwh`).
