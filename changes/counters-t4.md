### Energy counters: efficiency per power band and day balance
- Per set the counters learn the efficiency of charging (DC/AC) and delivering (AC/DC) per power band (< 500, 500–1 500, > 1 500 W), from measured time without solar, over the last 14 days. Filling a gap from the SOC uses the learned efficiency instead of the fixed 0.92/0.88.
- Per day and set: the day balance, AC charged × η_in − AC delivered ÷ η_out against the change of the energy in the packs, in kWh and %. Both in the diagnostics (`energy_counters.sets[].efficiency`, `day_balance`).
