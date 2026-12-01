import { describe, expect, it } from "vitest";

import { onNotLoaded } from "../src/reload";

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
