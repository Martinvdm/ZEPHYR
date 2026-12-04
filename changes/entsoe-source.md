### ENTSO-E as the price source (via its HACS integration)
- The ENTSO-e integration's sensor with all prices (*Average electricity price*: `prices`, `prices_today`, `prices_tomorrow` as `{time, price}` per quarter, €/kWh; seen 4-12) is now a readable price source. ZEPHYR reads only what that sensor shows, not the integration's code, and fetches nothing from ENTSO-E itself (the API key stays in that integration).
- It is read like the other sources (planner, cost log, curtailing): the prices become quarters; each price holds until the next one.
- Instellingen → Bronnen lists it as readable (one line for the integration: the sensor with the prices), checks it against EnergyZero's bare prices like Nord Pool, and ranks it after Nord Pool.
- New prices (tomorrow's, after ±13:00) start a new plan, as with Nord Pool.
- Set it up bare: VAT 0 and an empty price template; ZEPHYR adds markup, tax and VAT itself. The check against EnergyZero warns when it is not bare.
