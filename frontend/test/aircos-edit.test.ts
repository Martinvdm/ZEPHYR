import { describe, expect, it } from "vitest";

import {
  aircoName,
  choosesModes,
  displayOrder,
  draftErrors,
  draftMeterKind,
  draftsChanged,
  meterKind,
  newDraft,
  coolingLimit,
  seasonOf,
  suggestedFirst,
  toDrafts,
  toPayload,
  toggleMode,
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
        kind: "airco",
        not_from_battery: true,
        excluded_modes: ["heat"],
        energy_entities: ["sensor.e1"],
        temperature: false,
        heating_limit_c: 16,
        cooling_limit_c: 22,
        outdoor_entity: null,
      },
      {
        name: "Slaapkamer",
        energy_entity: "sensor.e2",
        power_entity: "sensor.ac_a",
        voltage_entity: "sensor.v",
        climate_entity: null,
        floor: "first",
        kind: "airco",
        not_from_battery: true,
        excluded_modes: ["heat"],
        energy_entities: ["sensor.e2"],
        temperature: false,
        heating_limit_c: 16,
        cooling_limit_c: 22,
        outdoor_entity: null,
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

describe("outdoor temperature (OPDRACHT-verbruikers-temperatuur)", () => {
  it("keeps the saved fields and sends them back", () => {
    const d = toDrafts([
      {
        ...saved[0],
        temperature: true,
        heating_limit_c: 17.5,
        outdoor_entity: "sensor.buiten",
      },
    ])[0];
    expect(d).toMatchObject({
      temperature: true,
      heating_limit_c: "17.5",
      outdoor_entity: "sensor.buiten",
    });
    expect(
      toPayload([{ ...d, heating_limit_c: "18,5" }], states)[0],
    ).toMatchObject({
      temperature: true,
      heating_limit_c: 18.5,
      outdoor_entity: "sensor.buiten",
    });
  });
  it("checks the heating limit only when the switch is on", () => {
    const d = { ...toDrafts(saved)[0], heating_limit_c: "30" };
    expect(draftErrors([d], states)).toEqual({});
    expect(draftErrors([{ ...d, temperature: true }], states)).toEqual({
      "0.heating_limit_c": "heating_limit",
    });
  });
});

describe("kinds of consumers (0.8.246)", () => {
  it("reads an old entry as an airco not from the battery", () => {
    expect(toDrafts(saved)[0]).toMatchObject({
      kind: "airco",
      not_from_battery: true,
      extra_energy: [],
    });
  });
  it("a new heat pump may use the battery and is on the outdoor temperature", () => {
    expect(newDraft("heat_pump")).toMatchObject({
      kind: "heat_pump",
      not_from_battery: false,
      temperature: true,
    });
  });
  it("sends all counters and no climate entity for a heat pump", () => {
    const d = {
      ...newDraft("heat_pump"),
      energy_entity: "sensor.wp_heat",
      extra_energy: ["sensor.wp_unit", "", "sensor.wp_heat"],
      climate_entity: "climate.x",
    };
    expect(toPayload([d], states)[0]).toMatchObject({
      kind: "heat_pump",
      not_from_battery: false,
      climate_entity: null,
      energy_entities: ["sensor.wp_heat", "sensor.wp_unit"],
    });
  });
  it("lists heat pumps first, then air conditioners, then the rest", () => {
    const list = [
      newDraft("airco"),
      newDraft("other"),
      newDraft("heat_pump"),
      newDraft("airco"),
    ];
    expect(displayOrder(list)).toEqual([2, 0, 3, 1]);
  });
});

describe("modes per airco (OPDRACHT-airco-standen)", () => {
  const base = () => ({
    ...newDraft(),
    energy_entity: "sensor.a",
    climate_entity: "climate.a",
  });

  it("starts a new airco with heating and may end with none", () => {
    const d = base();
    expect(d.excluded_modes).toEqual(["heat"]);
    const cool = { ...d, ...toggleMode(d, "cool") };
    expect(cool).toMatchObject({
      excluded_modes: ["heat", "cool"],
      not_from_battery: true,
    });
    const none = { ...d, ...toggleMode(d, "heat") };
    expect(none).toMatchObject({ excluded_modes: [], not_from_battery: false });
    expect(toPayload([none], {})[0]).toMatchObject({
      excluded_modes: [],
      not_from_battery: false,
    });
  });

  it("keeps the switch without a climate entity", () => {
    const d = { ...base(), climate_entity: "", excluded_modes: [] };
    expect(choosesModes(d)).toBe(false);
    expect(toPayload([d], {})[0]).toMatchObject({ not_from_battery: true });
  });
});

describe("cooling limit and season (OPDRACHT-airco-koelgrens)", () => {
  it("checks the cooling limit between 18 and 28 °C", () => {
    const d = { ...newDraft(), cooling_limit_c: "" };
    expect(coolingLimit(d)).toBe(22);
    expect(coolingLimit({ ...d, cooling_limit_c: "24,5" })).toBe(24.5);
    expect(coolingLimit({ ...d, cooling_limit_c: "30" })).toBeNull();
  });

  it("names the season of the last learned day", () => {
    expect(seasonOf("2026-07-14")).toEqual({ season: "summer", year: "2026" });
    expect(seasonOf("2026-12-20")).toEqual({
      season: "winter",
      year: "2026/27",
    });
    expect(seasonOf("2027-02-01")).toEqual({
      season: "winter",
      year: "2026/27",
    });
  });
});
