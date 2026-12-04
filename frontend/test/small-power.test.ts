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
