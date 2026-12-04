### Several sets: start times from 0 W kept over a restart
- The learned start times per set (from 0 W and while awake) are kept over a restart of Home Assistant. Until a set has its own, an SF800 Plus counts 17 s from 0 W (measured live) instead of 5 s.
- A set that shows power while it starts gets 15 s more from that moment (missed in the previous version).
