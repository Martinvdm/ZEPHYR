### Sets on different phases: guard per phase, and a phase suggestion
- Charging from the grid with sets on different phases: when one phase goes over the fuse limit, only the sets on that phase charge less; the others keep their power. Sets with an unknown phase count on the busiest phase. Without phases per set the total is guarded as before.
- With power per phase from the P1 meter, ZEPHYR watches which phase changes when a set jumps; after 10 clear jumps with 80 % on one phase, the sets view shows `phase_suggestion`. It is never filled in automatically.
