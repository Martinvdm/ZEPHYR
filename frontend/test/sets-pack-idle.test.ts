import { describe, expect, it } from "vitest";

import { packIdle, type Pack } from "../src/sets";

const pack = (over: Partial<Pack>): Pack =>
  ({
    index: 1,
    model: "AB3000L",
    built_in: false,
    number: 1,
    capacity_kwh: 2.88,
    soc: 97,
    energy_kwh: 2.79,
    power_w: 0,
    state: 0,
    temp: 15,
    cell_min_v: 3.3,
    cell_max_v: 3.48,
    cell_delta_mv: 180,
    cell_judged: true,
    cell_status: "imbalance",
    history: [],
    ...over,
  }) as Pack;

const set = (power_w: number | null, online = true) => ({
  online,
  power_w,
  limits: { min: 10, max: 100 },
});

describe("packIdle (6-12: one pack rests while the set delivers)", () => {
  it("marks a resting pack while the set delivers at 97 %", () => {
    expect(packIdle(pack({}), set(-445))).toBe(-1);
  });
  it("not a pack that takes part", () => {
    expect(packIdle(pack({ state: 2, power_w: -207 }), set(-445))).toBe(0);
  });
  it("not when the set does little or is offline", () => {
    expect(packIdle(pack({}), set(-50))).toBe(0);
    expect(packIdle(pack({}), set(-445, false))).toBe(0);
  });
  it("not a full pack while charging, nor an empty one while delivering", () => {
    expect(packIdle(pack({ soc: 98 }), set(800))).toBe(0);
    expect(packIdle(pack({ soc: 12 }), set(-800))).toBe(0);
    expect(packIdle(pack({ soc: 60 }), set(800))).toBe(1);
  });
  it("not with an older backend without state", () => {
    expect(packIdle(pack({ state: undefined }), set(-445))).toBe(0);
  });
});
