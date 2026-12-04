### Several sets: start times learned per set, and a warning when sets do not start
- How long a start from 0 W may take now grows with what the set has learned: twice its own cold start time, at least 45 s. A slower model gets more room by itself instead of being blocked again and again.
- A set that is kept running because no other set can take over still has its start time learned when it comes.
- A repair issue when more than 3 starts of the sets failed in the last hour (which sets), gone again at 3 or fewer.
- Diagnostics per set: the start timeout used (from 0 W and awake) and the failed starts in the last hour.
