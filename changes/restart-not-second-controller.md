### A set back from a restart no longer counts as a second controller
OPDRACHT-set-hangt-tekort-en-herstart §2.4.
- For 3 minutes after a set comes back online or restarts (its `messageId` drops), a limit that differs from what ZEPHYR sent is not taken for a second controller. ZEPHYR writes its own limits once more; only a difference that comes back after that counts as before.
- The log records this as `restart_rewrite`.
