import { describe, expect, it } from "vitest";
import { aircoExcludedToday, perMeter, type HouseDevice } from "../src/stroom";

const airco = (
  id: string,
  name: string,
  over: Partial<HouseDevice> = {},
): HouseDevice => ({
  id,
  name,
  kind: "airco",
  floor: "ground",
  shown: true,
  power_w: 1200,
  today_kwh: 6.2,
  today_excluded_kwh: 4.1,
  ...over,
});

describe("airco measured use (OPDRACHT-ui-verzameld-3-12 §1)", () => {
  it("joins air conditioners on a shared meter into one row", () => {
    const rows = perMeter(
      [
        airco("a", "Woonkamer", { shared_with: ["b"] }),
        airco("b", "Werkkamer", { shared_with: ["a"] }),
        airco("c", "Slaapkamer", { today_kwh: 1, today_excluded_kwh: 0.5 }),
      ],
      (k) => k,
    );
    expect(rows.map((r) => r.name)).toEqual([
      "Woonkamer + Werkkamer",
      "Slaapkamer",
    ]);
    expect(rows[0].today_kwh).toBe(6.2);
  });

  it("counts the excluded kWh of a shared meter once", () => {
    expect(
      aircoExcludedToday([
        airco("a", "A", { shared_with: ["b"] }),
        airco("b", "B", { shared_with: ["a"] }),
        airco("c", "C", { today_excluded_kwh: 0.5 }),
      ]),
    ).toBeCloseTo(4.6);
    expect(aircoExcludedToday([])).toBeNull();
  });
});
