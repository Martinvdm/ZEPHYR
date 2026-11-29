import { describe, expect, it } from "vitest";

import {
  aircoName,
  draftErrors,
  draftMeterKind,
  draftsChanged,
  meterKind,
  newDraft,
  suggestedFirst,
  toDrafts,
  toPayload,
  type AircoSetting,
} from "../src/aircos-edit";

const states = {
  "sensor.ac_w": {
    attributes: { unit_of_measurement: "W", device_class: "power" },
  },
  "sensor.ac_kw": { attributes: { unit_of_measurement: "kW" } },
  "sensor.ac_a": {
    attributes: { unit_of_measurement: "A", device_class: "current" },
  },
  "sensor.ac_ma": { attributes: { unit_of_measurement: "mA" } },
  "sensor.ac_kwh": { attributes: { unit_of_measurement: "kWh" } },
  "sensor.v": { attributes: { unit_of_measurement: "V" } },
};

const saved: AircoSetting[] = [
  {
    id: "airco",
    name: "",
    energy_entity: "sensor.e1",
    power_entity: null,
    voltage_entity: null,
    climate_entity: "climate.woonkamer",
    floor: "ground",
  },
];

describe("meter kind (OPDRACHT §1b)", () => {
  it("recognises W/kW, A/mA and refuses other units", () => {
    expect(meterKind("W")).toBe("power");
    expect(meterKind("kW")).toBe("power");
    expect(meterKind("A")).toBe("current");
    expect(meterKind("mA")).toBe("current");
    expect(meterKind("kWh")).toBeNull();
    expect(meterKind(undefined, "current")).toBe("current");
  });
  it("reads the chosen sensor", () => {
    const d = { ...newDraft(), energy_entity: "sensor.e" };
    expect(draftMeterKind(d, states)).toBeNull();
    expect(draftMeterKind({ ...d, power_entity: "sensor.ac_kw" }, states)).toBe(
      "power",
    );
    expect(draftMeterKind({ ...d, power_entity: "sensor.ac_ma" }, states)).toBe(
      "current",
    );
    expect(
      draftMeterKind({ ...d, power_entity: "sensor.ac_kwh" }, states),
    ).toBe("bad");
  });
});

describe("form", () => {
  it("turns the saved list into drafts and sees no change", () => {
    const d = toDrafts(saved);
    expect(d[0]).toMatchObject({
      id: "airco",
      power_entity: "",
      floor: "ground",
    });
    expect(draftsChanged(d, toDrafts(saved))).toBe(false);
    expect(draftsChanged([...d, newDraft()], toDrafts(saved))).toBe(true);
  });
  it("needs a counter and a known unit", () => {
    const list = [
      ...toDrafts(saved),
      { ...newDraft(), power_entity: "sensor.ac_kwh" },
    ];
    expect(draftErrors(list, states)).toEqual({
      "1.energy_entity": "required",
      "1.power_entity": "bad_unit",
    });
  });
  it("sends a voltage only with a current meter, and no id for a new one", () => {
    const list = [
      {
        ...toDrafts(saved)[0],
        power_entity: "sensor.ac_w",
        voltage_entity: "sensor.v",
      },
      {
        ...newDraft(),
        name: " Slaapkamer ",
        energy_entity: "sensor.e2",
        power_entity: "sensor.ac_a",
        voltage_entity: "sensor.v",
        floor: "first",
      },
    ];
    expect(toPayload(list, states)).toEqual([
      {
        id: "airco",
        name: "",
        energy_entity: "sensor.e1",
        power_entity: "sensor.ac_w",
        voltage_entity: null,
        climate_entity: "climate.woonkamer",
        floor: "ground",
      },
      {
        name: "Slaapkamer",
        energy_entity: "sensor.e2",
        power_entity: "sensor.ac_a",
        voltage_entity: "sensor.v",
        climate_entity: null,
        floor: "first",
      },
    ]);
  });
  it("puts suggested sensors first", () => {
    const c = [
      { id: "a", name: "A" },
      { id: "b", name: "B" },
      { id: "c", name: "C" },
    ];
    expect(suggestedFirst(c, ["c", "b"]).map((x) => x.id)).toEqual([
      "c",
      "b",
      "a",
    ]);
  });
  it("names an air conditioner: own name, else Airco or Airco n", () => {
    expect(aircoName(" Woonkamer ", 0, 3, "Airco")).toBe("Woonkamer");
    expect(aircoName("", 0, 1, "Airco")).toBe("Airco");
    expect(aircoName(null, 1, 3, "Airco")).toBe("Airco 2");
  });
});
