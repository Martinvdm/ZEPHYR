### Several sets: a slow start from 0 W is no failure, and never all sets blocked
- A set that starts from 0 W (idle or standby) gets 45 s to deliver or charge instead of 15 s; an SF800 Plus needed more than 15 s after a few seconds at 0 W.
- The first failed start within an hour blocks a set for 1 minute instead of 5.
- When no other set can take over, a slow set is kept instead of stopped. When every set is blocked, the one whose block ends first tries again: there is never no set at all.
