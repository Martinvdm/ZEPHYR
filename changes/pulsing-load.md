### Pulsing load: hold the base load
- An oven or induction hob that switches ~2 kW on and off every 20-60 s is recognised (at least 3 comparable steps up and down within 5 minutes, each phase 10-120 s). While the pattern runs, the battery holds the base load (the off-phase level) instead of following one pulse behind; the step filter is off meanwhile. Reason `pulsing_load` with the period, both levels and the power.
- Released after 2 periods without a pulse, or a step that does not fit the pattern.
- Diagnostics: `control.pulsing_load` with the current pattern and per day the episodes and minutes.
