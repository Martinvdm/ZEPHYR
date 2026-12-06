### Night charging no longer drops when the buffer is empty
OPDRACHT-planner-buffer-bijvullen-laat.
- The set's own use (a few watts) now counts the same whether the battery is empty or not. Before, an empty battery seemed to use nothing while a refilled buffer lost its own use at the high value the planner gives the buffer. The plan then kept the buffer empty until the end of the horizon, refilled it there, and dropped a cheap night charge that still paid off.
