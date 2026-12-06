### A set stuck at a low power is recognised and reported
OPDRACHT-set-hangt-tekort-en-herstart §2.1–2.3, §2.5.
- A shortfall while delivering is no longer skipped when the battery is (almost) full; the exception near full only applies to charging, near empty only to delivering.
- New cause `stuck`: the set stays flat (less than 15 W of movement over 5 minutes) at no more than 60 % of what is asked while the asked power moves. ZEPHYR then stops raising its setpoint (what the set does + 150 W).
- After 10 minutes stuck, a notification in Home Assistant with the advice to restart the set; it goes away when the set follows again.
- The log and the diagnosis keep, per period, the packs at the start (power, state, highest cell voltage), whether the set came from standby, and what was asked.
- Battery overview: a battery that rests (0 W) while the set charges or delivers is marked "Not taking part".
