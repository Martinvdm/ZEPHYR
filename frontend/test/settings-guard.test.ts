import { describe, expect, it } from "vitest";

import {
  filledEntity,
  onlyWithMoreSets,
  type SettingField,
} from "../src/settings";

const field = (key: string, value: unknown): SettingField =>
  ({ key, kind: "entity", value, optional: true }) as unknown as SettingField;

describe("grid guard with one set (OPDRACHT-ui-netbewaking-velden-en-sensorveld §1)", () => {
  it("shows a filled voltage sensor, hides an empty one", () => {
    const filled = field("p1_l3_voltage_entity", "sensor.wrong_voltage");
    const empty = field("p1_l3_voltage_entity", null);
    expect(
      onlyWithMoreSets(filled.key, 1, filledEntity(filled, filled.value)),
    ).toBe(false);
    expect(
      onlyWithMoreSets(empty.key, 1, filledEntity(empty, empty.value)),
    ).toBe(true);
  });

  it("keeps a sensor just cleared in the draft until saved", () => {
    const f = field("p1_l1_current_entity", "sensor.l1_current");
    expect(filledEntity(f, null)).toBe(true);
  });

  it("shows the grid guard with two sets, and other fields always", () => {
    expect(onlyWithMoreSets("p1_l3_voltage_entity", 2, false)).toBe(false);
    expect(onlyWithMoreSets("p1_entity", 1, false)).toBe(false);
    expect(onlyWithMoreSets("main_fuse", 1, false)).toBe(true);
  });
});
