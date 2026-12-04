### Settings per set
- **Set gebruiken** (use this set): off = ZEPHYR still reads the set, but gives it no power and leaves it out of the capacity for the plan (maintenance, a fault). At least one set stays in use.
- **Own maximum** for charging and delivering per set (W), below what the device can do, e.g. for a set on a weaker circuit.
- **Own minimum SOC** per set (B24), only above the general one: the set counts as empty there and the other sets take over.
- **Capacity** per set can be overwritten from the panel (it was only in *Reconfigure*).
- All live, without a restart; `zephyr/sets` and `zephyr/sets/update` carry them for the panel.
