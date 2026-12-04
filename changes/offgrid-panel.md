### Off-grid socket: switch it from the panel
OPDRACHT-offgrid-paneel-data (with the backend parts of OPDRACHT-offgrid-stopcontact).
- The set's report gives `gridOffMode` (0 on, 1 economic, 2 off). `zephyr/sets` has per set `offgrid`: `mode` (as the set reports it, also when changed in the Zendure app), `power_w`, `pending` (written, not reported yet), `failed_at` (not taken after the one retry; cleared when the set reports another mode itself) and `shadow`. `null` for a set without a socket.
- New `zephyr/sets/offgrid` (`set_id`, `mode` `on`/`off`; admins only): writes only `gridOffMode` 0 or 2, alone; checks after 15 s, writes once more, then `failed_at`. Shadow mode: nothing written, error `shadow`. Offline or no socket: error `not_supported`. The set is passed as `set_id`: `id` is the message number of the websocket (the panel sent it as `id`; changed with this).
- ZEPHYR writes `gridOffMode` only on a user's action and never economic (1). Each write counts as a flash write (cause `offgrid`). Diagnosis `offgrid` per set: reported mode, writes, last write, failed_at.
- Standby (§7): the set does not go to standby while the socket is on (not 2) and feeds more than 5 W; with the socket off, standby as usual.
- Not built: a select entity in HA for the socket (the panel switch covers it).
