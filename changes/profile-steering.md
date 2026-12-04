### Consumption profile: stronger steering during the day and a warning when it is too low
- The forecast for the rest of today follows how today went so far against the profile (from 4 hours, at most 1.6×, weighted by the hours), on top of the correction from the last 3 hours (now up to 2×, fading in 2 hours).
- A warning in Home Assistant when the house used more than 30 % above the profile 3 days in a row; it goes away after a day within 30 %. Diagnostics: `planner.profile_check`.
- *Stroom* in shadow mode: `shadow_today` with import and export of ZEPHYR against the current control today, and the difference in battery content (a calculation).
