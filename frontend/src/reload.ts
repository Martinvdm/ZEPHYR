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

export type LinkStatus =
  "loading" | "ok" | "not_loaded" | "disconnected" | "reloading";
export interface LinkState {
  status: LinkStatus;
  /** Start of the reload (or of the first not_loaded), for the 60 s grace; null when ok. */
  since: number | null;
}
export type LinkEvent =
  | { type: "unloaded"; at: number }
  | { type: "not_loaded"; at: number }
  | { type: "now" };

/**
 * The panel's connection state on one event. `retryMs`: subscribe again after this long.
 * `refresh`: the first data after a reload, so the open screen (settings, sets, …) is fetched
 * again and shows what was saved.
 */
export function linkStep(
  s: LinkState,
  e: LinkEvent,
): { state: LinkState; retryMs?: number; refresh?: boolean } {
  if (e.type === "unloaded")
    return { state: { status: "reloading", since: e.at }, retryMs: 3_000 };
  if (e.type === "not_loaded") {
    const n = onNotLoaded(s.since, e.at);
    return { state: { status: n.status, since: n.since }, retryMs: n.retryMs };
  }
  return {
    state: { status: "ok", since: null },
    refresh: s.status === "reloading",
  };
}
