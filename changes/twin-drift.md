### Twin: learned efficiency, own use and days over a restart
- The twin learns the apparent efficiency of each real set (AC energy against the SOC change, only stretches without solar, median of the last week) and drains the set's own use. Diagnostics show per set the efficiency used, its source (`measured`/`default`) and the drift in %/h; a drift above 0.5 %/h is logged.
- The twin's closed days, resyncs and today's tally are saved with the shadow data: after a restart today continues with its content at 00:00 (`restarted: true`).
- Restoring the shadow data no longer holds up the start of the integration.
