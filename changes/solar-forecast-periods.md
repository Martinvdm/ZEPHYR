### Solar forecast from Forecast.Solar no longer doubled
Issue #394, OPDRACHT-zonverwachting-forecast-solar-dubbel.
- A forecast from the Energy dashboard is aligned to whole hours per source before the sources are added up, and each period is converted with its own length. Before, the shortest step of the day (sunrise at 08:37 → 09:00) was used for every hour, which made the forecast two or more times too high with Forecast.Solar.
- Forecast.Solar's times are the end of each period: its energy now lands in the hour before the time, so the sun is no longer an hour late in the plan.
- The last period of a forecast now counts for its full length in the plan (an hourly forecast lost half of its last hour), and the stored day total uses the same lengths.
- Diagnostics: for a forecast from the Energy dashboard, tomorrow's total in kWh and the number of periods.
