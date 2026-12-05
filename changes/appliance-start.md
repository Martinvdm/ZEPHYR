### Start a planned appliance automatically

- New per appliance: *Start now* (`binary_sensor.zephyr_<appliance>_start_now`). It turns on at the advised (or your own) start of a planned run, once, for 30 minutes or until the run is seen. ZEPHYR also fires the event `zephyr_appliance_start`. From that moment the start of the run is fixed in the plan.
- New blueprint *ZEPHYR - start an appliance at the planned time*: starts the appliance via Home Connect, Miele or a smart plug, optionally only when remote start is ready, else e.g. a notification. ZEPHYR itself switches nothing.
