import { describe, expect, it } from "vitest";

import { batteryEta } from "../src/now";

const base = {
  soc: 39,
  capacity_kwh: 11.5,
  min_soc: 15,
  max_soc: 100,
  buffer_pct: 0,
};

describe("battery empty in / full in", () => {
  it("delivering 2,399 W from 39 % to 15 % of 11.5 kWh: about 69 min", () => {
    expect(batteryEta({ ...base, battery_w: -2399 })).toEqual({
      kind: "empty",
      minutes: 69,
    });
  });
  it("charging 1,000 W to 100 %: about 7 h", () => {
    expect(batteryEta({ ...base, battery_w: 1000 })).toEqual({
      kind: "full",
      minutes: 421,
    });
  });
  it("the buffer counts as empty", () => {
    expect(
      batteryEta({ ...base, battery_w: -1150, buffer_pct: 10 })?.minutes,
    ).toBe(84);
  });
  it("nothing while standing still or at the limit", () => {
    expect(batteryEta({ ...base, battery_w: 20 })).toBeNull();
    expect(batteryEta({ ...base, soc: 15, battery_w: -800 })).toBeNull();
    expect(batteryEta({ ...base, soc: 100, battery_w: 800 })).toBeNull();
  });
});
