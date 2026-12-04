### Air conditioners: modes per air conditioner, none chosen = always from the battery
- Each air conditioner now has its own modes in which it may not run from the battery, instead of one list for all. No mode chosen is allowed: the air conditioner may then always run from the battery, and ZEPHYR still counts and forecasts it. With a climate entity the modes are the choice itself; without one the switch *Not from the battery* stays (always out of the battery, ZEPHYR cannot see the mode).
- Air conditioners on one shared meter: the meter runs excluded as soon as one of them runs in one of its own modes.
- Existing installations keep what they had: an air conditioner that was not fed from the battery gets the shared list, the others none.
- The shared list may now be empty; the message "Choose at least one" no longer mentions clearing the counter.
