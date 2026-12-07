import { describe, expect, it } from "vitest";

import { nowFlows } from "../src/now";

// OPDRACHT-ui-huis-schaduwmodus-mengt §5: shadow mode, mode Standby.
const shadow = {
  live: false,
  solar_w: 0,
  grid_w: 733,
  grid_measured_w: -15,
  battery_w: -751,
};

describe("one scenario per screen in the shadow mode", () => {
  it("measured: the battery delivers, the grid is quiet", () => {
    const f = nowFlows(shadow, "measured");
    expect(f.battery).toBe(-751);
    expect(f.grid).toBe(-15);
    expect(f.house).toBe(736);
  });

  it("computed: the battery stands still, the house comes from the grid", () => {
    const f = nowFlows(shadow, "computed");
    expect(f.grid).toBe(733);
    expect(Math.abs(f.battery)).toBeLessThan(10);
    expect(f.house).toBe(736);
  });

  it("never the mix of both (1,484 W)", () => {
    for (const sc of ["measured", "computed"] as const)
      expect(nowFlows(shadow, sc).house).not.toBe(1484);
  });

  it("live: both scenarios are the same", () => {
    const live = { ...shadow, live: true, grid_measured_w: null, grid_w: -15 };
    expect(nowFlows(live, "measured")).toEqual(nowFlows(live, "computed"));
  });
});
