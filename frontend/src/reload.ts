/**
 * What the panel does when the backend answers "not_loaded" (OPDRACHT-ui-herladen-niet-geladen).
 * After "unloaded", or when the panel first subscribes, the new setup may still be starting (with
 * several sets the first reading per set takes a while). For the first 60 s that is a reload, not a
 * broken installation: keep showing "reloading" and retry every 2 s. After that "not_loaded", retry
 * every 10 s.
 */
export const RELOAD_GRACE_MS = 60_000;
export const RELOAD_RETRY_MS = 2_000;
export const NOT_LOADED_RETRY_MS = 10_000;

export function onNotLoaded(
  since: number | null,
  nowMs: number,
): { status: "reloading" | "not_loaded"; retryMs: number; since: number } {
  const start = since ?? nowMs;
  return nowMs - start < RELOAD_GRACE_MS
    ? { status: "reloading", retryMs: RELOAD_RETRY_MS, since: start }
    : { status: "not_loaded", retryMs: NOT_LOADED_RETRY_MS, since: start };
}
