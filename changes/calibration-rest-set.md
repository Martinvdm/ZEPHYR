### No delivering while a set calibrates by itself
OPDRACHT-set-hangt-tekort-en-herstart (follow-up on the diagnosis of 6-12).
- A set that reports `socStatus` 1 (calibrating by itself) no longer delivers until it is done, at most 2 hours; charging stays allowed. Before, this only applied to a calibration that ZEPHYR itself had planned. With more sets only the calibrating set waits.
- The battery card shows "Calibrating since …" with the latest time delivering waits.
- The decision log records `soc_status` per set while one calibrates.
