import { describe, expect, it } from "vitest";

import {
  type LinkEvent,
  type LinkState,
  linkStep,
  onNotLoaded,
} from "../src/reload";

describe("not_loaded while reloading (OPDRACHT-ui-herladen-niet-geladen)", () => {
  it("stays 'reloading' and retries every 2 s in the first 60 s", () => {
    const start = 1_000_000; // "unloaded"
    let since: number | null = start;
    for (const t of [start + 3_000, start + 5_000]) {
      const r = onNotLoaded(since, t);
      expect(r.status).toBe("reloading");
      expect(r.retryMs).toBe(2_000);
      since = r.since;
    }
    expect(since).toBe(start);
  });
  it("is 'not_loaded' after 60 s, retrying every 10 s", () => {
    const r = onNotLoaded(0, 60_000);
    expect(r.status).toBe("not_loaded");
    expect(r.retryMs).toBe(10_000);
  });
  it("starts the 60 s at the first answer when the panel is freshly opened", () => {
    const first = onNotLoaded(null, 5_000);
    expect(first).toEqual({
      status: "reloading",
      retryMs: 2_000,
      since: 5_000,
    });
    expect(onNotLoaded(first.since, 64_999).status).toBe("reloading");
    expect(onNotLoaded(first.since, 65_000).status).toBe("not_loaded");
  });
});

describe("the panel's connection state over a reload", () => {
  const run = (events: LinkEvent[]) => {
    let s: LinkState = { status: "ok", since: null };
    const seen: string[] = [];
    let refresh = false;
    for (const e of events) {
      const r = linkStep(s, e);
      s = r.state;
      seen.push(s.status);
      refresh = Boolean(r.refresh);
    }
    return { seen, refresh, s };
  };
  it("unloaded → twice not_loaded → now: reloading throughout, then ok and a refresh", () => {
    const { seen, refresh } = run([
      { type: "unloaded", at: 0 },
      { type: "not_loaded", at: 3_000 },
      { type: "not_loaded", at: 5_000 },
      { type: "now" },
    ]);
    expect(seen).toEqual(["reloading", "reloading", "reloading", "ok"]);
    expect(refresh).toBe(true);
  });
  it("a reload of 12 s (a setting with restart) still ends in ok with a refresh", () => {
    const events: LinkEvent[] = [{ type: "unloaded", at: 0 }];
    for (let t = 3_000; t <= 12_000; t += 2_000)
      events.push({ type: "not_loaded", at: t });
    events.push({ type: "now" });
    const { seen, refresh } = run(events);
    expect(seen).not.toContain("not_loaded");
    expect(seen.at(-1)).toBe("ok");
    expect(refresh).toBe(true);
  });
  it("not_loaded for more than 60 s → not_loaded", () => {
    const { s } = run([
      { type: "unloaded", at: 0 },
      { type: "not_loaded", at: 30_000 },
      { type: "not_loaded", at: 61_000 },
    ]);
    expect(s.status).toBe("not_loaded");
  });
  it("an ordinary update is no refresh", () => {
    expect(run([{ type: "now" }, { type: "now" }]).refresh).toBe(false);
  });
});
