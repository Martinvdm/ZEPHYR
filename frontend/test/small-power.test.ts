import { describe, expect, it } from "vitest";
import { stepReached } from "../src/small-power";

const step = (asked: number, ac: number | null, stdev = 3) => ({
  asked_w: asked,
  ac_w: ac,
  deviation_w: null,
  stdev_w: stdev,
  within_10w_s: null,
  dc_w: null,
  efficiency: null,
});

describe("stepReached", () => {
  it("within 10 W and steady", () => {
    expect(stepReached(step(-30, -24))).toBe(true);
    expect(stepReached(step(-30, -12))).toBe(false);
  });
  it("10 % counts for larger steps", () => {
    expect(stepReached(step(-150, -136))).toBe(true);
  });
  it("not steady is not reached", () => {
    expect(stepReached(step(50, 49, 14))).toBe(false);
  });
  it("no measurement is unknown", () => {
    expect(stepReached(step(50, null))).toBeNull();
  });
});

describe("countdown", () => {
  it("counts down step and total from when it was read", async () => {
    const { runningNow, mmss } = await import("../src/small-power");
    const r = {
      started: "",
      step: 3,
      of: 7,
      asked_w: -75,
      got_w: -72,
      remaining_s: 380,
      step_remaining_s: 42,
      step_s: 60,
    };
    const t = runningNow(r, 12);
    expect(mmss(t.stepLeft!)).toBe("0:30");
    expect(mmss(t.totalLeft)).toBe("6:08");
    expect(t.progress).toBeCloseTo((2 + 0.5) / 7, 3);
    expect(runningNow(r, 100).stepLeft).toBe(0);
  });
});

describe("normalizeSmallPower (the backend's shape)", () => {
  it("reads blocked, runs (newest first) and the passive count per set", async () => {
    const { normalizeSmallPower } = await import("../src/small-power");
    const v = normalizeSmallPower({
      shadow: true,
      blocked: [
        { code: "soc", soc: 24 },
        { code: "low_load", house_w: 90 },
        { code: "fault" },
      ],
      running: null,
      runs: [
        {
          started: "a",
          status: "done",
          steps: [{ power: -30, ac_w: 26, stdev_w: 3 }],
          proposal: { deliver: 30, charge: null },
        },
        { started: "b", status: "aborted", reason: "load_jump", steps: [] },
      ],
      passive: [
        {
          set: 1,
          bands: {
            "charge 30-60": {
              count: 10,
              within_share: 0,
              median_ratio: 0,
              last: "2026-12-03",
            },
          },
        },
        {
          set: 2,
          bands: {
            "charge 30-60": {
              count: 30,
              within_share: 1,
              median_ratio: 1,
              last: "2026-12-04",
            },
            "deliver 60-100": { count: 5, within_share: 0.8 },
          },
        },
      ],
    })!;
    expect(v.blocked).toEqual([
      { code: "soc", value: 24 },
      { code: "low_use", value: 90 },
      { code: "set_error", value: null },
    ]);
    expect(v.runs.map((r) => r.start)).toEqual(["b", "a"]);
    expect(v.runs[0].reason).toBe("jump");
    expect(v.runs[1].steps[0].asked_w).toBe(-30);
    expect(v.passive!.charge[0]).toMatchObject({
      band: "30-60",
      samples: 40,
      within: 0.75,
      last: "2026-12-04",
    });
    expect(v.passive!.deliver[0].samples).toBe(5);
  });
  it("running: total countdown from left_s, reached with the sign of the step", async () => {
    const { normalizeSmallPower } = await import("../src/small-power");
    const v = normalizeSmallPower({
      running: { step: 3, of: 7, asked_w: -75, reached_w: 72, left_s: 380 },
      runs: [],
    })!;
    expect(v.running).toMatchObject({
      step: 3,
      asked_w: -75,
      got_w: -72,
      remaining_s: 380,
      pause: false,
    });
  });
  it("anything else gives no card instead of an error", async () => {
    const { normalizeSmallPower } = await import("../src/small-power");
    expect(normalizeSmallPower(null)).toBeUndefined();
    expect(
      normalizeSmallPower({ passive: { odd: 1 } as never, runs: "x" as never })!
        .runs,
    ).toEqual([]);
  });
});
