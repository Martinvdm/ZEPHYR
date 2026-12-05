import { describe, expect, it } from "vitest";

import en from "../src/locales/en.json";
import nl from "../src/locales/nl.json";
import {
  batteryWorth,
  belowAdvance,
  billShares,
  billState,
  type Bill,
} from "../src/bill";

const bill = (over: Partial<Bill> = {}): Bill => ({
  month: "2026-12",
  days_in_month: 31,
  days_passed: 14,
  days_left: 17,
  cost_so_far: 56.9,
  cost_no_battery_so_far: 70,
  cost_no_solar_so_far: 101,
  mean_day_cost: 3.82,
  mean_day_cost_no_battery: 4.5,
  mean_day_cost_no_solar: 7,
  mean_days: 7,
  rest: 65,
  fixed_month: 19.5,
  expected: 141.4,
  expected_no_battery: 170.5,
  expected_no_solar: 245,
  advance_month: 160,
  import_kwh: 212,
  export_kwh: 18,
  year: {
    since: "2026-02-02",
    cost: 977,
    fixed: 203,
    total: 1180,
    total_no_battery: 1402,
    total_no_solar: 2311,
  },
  ...over,
});

describe("energy bill (OPDRACHT-energierekening)", () => {
  it("shows the expectation, asks for the fixed costs, or waits for the first days", () => {
    expect(billState(bill())).toBe("full");
    expect(billState(bill({ fixed_month: null, expected: null }))).toBe(
      "no_fixed",
    );
    expect(billState(bill({ days_passed: 2, expected: null }))).toBe("early");
  });
  it("splits the bar into so far, rest and fixed", () => {
    const s = billShares(bill());
    expect(s?.soFar).toBeCloseTo(56.9 / 141.4);
    expect(s?.fixed).toBeCloseTo(19.5 / 141.4);
    expect(billShares(bill({ expected: null }))).toBeNull();
  });
  it("compares with the advance payment and the battery", () => {
    expect(belowAdvance(bill())).toBeCloseTo(18.6);
    expect(belowAdvance(bill({ advance_month: 120 }))).toBeCloseTo(-21.4);
    expect(belowAdvance(bill({ advance_month: null }))).toBeNull();
    expect(batteryWorth(bill())).toBeCloseTo(29.1);
    expect(batteryWorth(bill({ expected_no_battery: null }))).toBeNull();
  });
  it("has the same texts in both languages", () => {
    expect(Object.keys(en.bill).sort()).toEqual(Object.keys(nl.bill).sort());
  });
});

describe("capacity tariff on the bill (Flanders)", () => {
  it("counts with the fixed costs in the bar", () => {
    const plain = billShares(bill())!;
    const withCap = billShares(
      bill({ capacity_month: 15, expected: (bill().expected ?? 0) + 15 }),
    )!;
    expect(withCap.fixed).toBeGreaterThan(plain.fixed);
    expect(withCap.soFar + withCap.rest + withCap.fixed).toBeCloseTo(1, 6);
  });
  it("has a row text in both languages", async () => {
    for (const lang of ["nl", "en"]) {
      const loc = (await import(`../src/locales/${lang}.json`))
        .default as Record<string, any>;
      expect(loc.bill.row_capacity).toBeTruthy();
      expect(loc.bill.row_capacity_sub).toContain("{kw}");
    }
  });
});
