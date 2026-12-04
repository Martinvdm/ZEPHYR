### Small-power measurement: fewer false stops, no misleading proposal, no pause in one direction
- The check for a jump in the house load now uses the real meter minus the battery at the moment of that reading, leaves out the first reading after each change and the first meter interval of a step, and only stops after two readings in a row beyond 200 W. A stop records the house load before and at the jump.
- An aborted measurement no longer gives a proposal; it says per direction down to which power the set did well and whether lower was tested.
- Steps in the same direction follow each other without the 0 W pause (the set opened its relay in the pause and started cold); only at the change from delivering to charging a pause. The series takes about 1½ minutes less.
