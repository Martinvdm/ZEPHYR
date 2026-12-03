import { describe, expect, it } from "vitest";

import en from "../src/locales/en.json";
import nl from "../src/locales/nl.json";
import {
  blockedKey,
  diverges,
  minutesLeft,
  perDayKwh,
  progress,
  selfUseShown,
  setLabels,
  shownResult,
  stopKey,
  totalLeftS,
  type SelfUseResult,
  type SelfUseSet,
  type SelfUseView,
} from "../src/self-use";

const set = (over: Partial<SelfUseSet> = {}): SelfUseSet => ({
  standby_w: 6,
  awake_w: 19,
  extra_awake_w: 13,
  standby_packs_w: 5.5,
  awake_packs_w: 19,
  ...over,
});
const result = (over: Partial<SelfUseResult> = {}): SelfUseResult => ({
  minutes: 60,
  started: "2026-11-29T19:14:00+00:00",
  finished: "2026-11-29T21:16:00+00:00",
  stopped: null,
  complete: true,
  sets: { a: set() },
  ...over,
});
const view = (over: Partial<SelfUseView> = {}): SelfUseView => ({
  shadow: true,
  blocked: null,
  running: null,
  last: null,
  ...over,
});

describe("selfUseShown", () => {
  it("shows the card in shadow mode only, never live, also not with an old result", () => {
    expect(selfUseShown(view(), false)).toBe(true);
    expect(selfUseShown(view(), undefined)).toBe(true);
    expect(selfUseShown(view({ shadow: false, last: result() }), false)).toBe(
      false,
    );
    expect(selfUseShown(view(), true)).toBe(false);
    expect(selfUseShown(undefined, false)).toBe(false);
  });

  it("always shows the card when the backend gives what the plan uses (0.8.223)", () => {
    expect(
      selfUseShown(
        view({ shadow: false, source: "estimated", used_w: 12 }),
        true,
      ),
    ).toBe(true);
    expect(selfUseShown(view({ shadow: false, source: "none" }), true)).toBe(
      true,
    );
  });
});

describe("blockedKey", () => {
  it("has a line per reason, in both languages", () => {
    for (const b of ["mode", "busy", "no_sets", "something_new"]) {
      const [, , k] = blockedKey(b).split(".");
      expect(
        nl.selfuse.blocked[k as keyof typeof nl.selfuse.blocked],
      ).toBeTruthy();
      expect(
        en.selfuse.blocked[k as keyof typeof en.selfuse.blocked],
      ).toBeTruthy();
    }
    expect(blockedKey("mode")).toBe("selfuse.blocked.mode");
    expect(blockedKey("x")).toBe("selfuse.blocked.other");
  });
});

describe("running", () => {
  const r = {
    phase: "standby" as const,
    minutes: 60,
    started: "x",
    phase_left_s: 37 * 60,
  };
  it("counts the awake phase still to come while in standby", () => {
    expect(totalLeftS(r)).toBe(37 * 60 + 60 * 60 + 30);
    expect(totalLeftS({ ...r, phase: "awake" })).toBe(37 * 60);
  });
  it("shows progress over both phases", () => {
    expect(progress(r)).toBeCloseTo(23 / 120);
    expect(progress({ ...r, phase: "awake", phase_left_s: 0 })).toBe(1);
    expect(progress({ ...r, phase_left_s: 4000 })).toBe(0);
  });
  it("rounds minutes up, never 0 while time is left", () => {
    expect(minutesLeft(10)).toBe(1);
    expect(minutesLeft(61)).toBe(2);
    expect(minutesLeft(0)).toBe(0);
  });
});

describe("result", () => {
  it("works out the extra per day", () => {
    expect(perDayKwh(13)).toBeCloseTo(0.312);
  });
  it("flags counters and packs more than 5 W apart", () => {
    expect(diverges(set())).toBe(false);
    expect(diverges(set({ awake_w: 24, awake_packs_w: 16.2 }))).toBe(true);
    expect(diverges(set({ standby_packs_w: null, awake_packs_w: null }))).toBe(
      false,
    );
  });
  it("keeps a full result next to an aborted later attempt", () => {
    const attempt = result({
      complete: false,
      stopped: "solar",
      finished: null,
    });
    expect(shownResult(result({ last_attempt: attempt }))).toEqual({
      result: result({ last_attempt: attempt }),
      attempt,
    });
    expect(shownResult(attempt)).toEqual({ result: null, attempt });
    expect(shownResult(null)).toEqual({ result: null, attempt: null });
    expect(shownResult(result())).toEqual({ result: result(), attempt: null });
  });
  it("names every stop reason in both languages", () => {
    for (const r of [
      "live",
      "mode",
      "solar",
      "offline",
      "user",
      "restart",
      "new",
      null,
    ]) {
      const k = stopKey(r).split(".")[2] as keyof typeof nl.selfuse.stop;
      expect(nl.selfuse.stop[k]).toBeTruthy();
      expect(en.selfuse.stop[k]).toBeTruthy();
    }
  });
  it("labels sets by their own name, their number, else by position", () => {
    expect(setLabels(["a", "b"], { a: 2, b: 1 })).toEqual({
      a: "Set 2",
      b: "Set 1",
    });
    expect(setLabels(["a", "b"], {})).toEqual({ a: "Set 1", b: "Set 2" });
    expect(setLabels(["a", "b"], { a: 2, b: 1 }, { 2: "Schuur" })).toEqual({
      a: "Schuur",
      b: "Set 1",
    });
  });
});
