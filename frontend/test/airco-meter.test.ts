import { describe, expect, it } from "vitest";
import {
  aircoExcludedToday,
  commonLead,
  hvacState,
  perMeter,
  type HouseDevice,
} from "../src/stroom";
import { sharedMeters } from "../src/aircos-edit";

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

describe("shared meter per indoor unit", () => {
  it("keeps each unit's own climate state on the joined row", () => {
    const rows = perMeter(
      [
        airco("a", "Werkkamer", {
          shared_with: ["b"],
          hvac: { mode: "heat", action: "heating" },
        }),
        airco("b", "Logeerkamer", {
          shared_with: ["a"],
          hvac: { mode: "off", action: "off" },
        }),
        airco("c", "Zolder"),
      ],
      (k) => k,
    );
    expect(rows[0].units).toEqual([
      { name: "Werkkamer", state: "heating" },
      { name: "Logeerkamer", state: "off" },
    ]);
    expect(rows[1].units).toBeUndefined();
  });

  it("names a shared meter once with the common start", () => {
    expect(
      perMeter(
        [
          airco("a", "Airco woonkamer", { shared_with: ["b"] }),
          airco("b", "Airco slaapkamer", { shared_with: ["a"] }),
        ],
        (k) => k,
      )[0],
    ).toMatchObject({
      name: "Airco woonkamer + slaapkamer",
      units: [
        { name: "woonkamer", state: null },
        { name: "slaapkamer", state: null },
      ],
    });
  });

  it("keeps a name whole when nothing is shared", () => {
    expect(commonLead(["Airco", "Airco 2"])).toEqual({
      lead: "",
      rest: ["Airco", "Airco 2"],
    });
  });

  it("reads the climate state, action first", () => {
    expect(hvacState(null)).toBeNull();
    expect(hvacState({ mode: "heat", action: "idle" })).toBe("idle");
    expect(hvacState({ mode: "cool", action: null })).toBe("cooling");
    expect(hvacState({ mode: "fan_only", action: null })).toBe("on");
    expect(hvacState({ mode: "off", action: null })).toBe("off");
  });

  it("finds units on the same power meter with another counter", () => {
    const d = (energy: string, power: string) =>
      ({ energy_entity: energy, power_entity: power }) as never;
    const out = sharedMeters([
      d("sensor.e1", "sensor.p1"),
      d("sensor.e2", "sensor.p1"),
      d("sensor.e3", "sensor.p3"),
    ]);
    expect(out[0]).toEqual({ mates: [1], counterDiffers: true });
    expect(out[2]).toEqual({ mates: [], counterDiffers: false });
  });
});
