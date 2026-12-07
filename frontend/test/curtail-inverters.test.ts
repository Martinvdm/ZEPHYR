import { describe, expect, it } from "vitest";

import {
  type InverterDraft,
  inverterErrors,
  inverterPayload,
  inverterRoles,
  toInverterDrafts,
} from "../src/curtail-inverters";

const d = (
  kind: InverterDraft["kind"],
  entity: string,
  rated = "",
  id = "",
): InverterDraft => ({ id, name: "", kind, entity, rated });

describe("curtail inverters (OPDRACHT-afknijpen-meerdere-omvormers)", () => {
  it("lets the largest limit regulate, the rest go off, an export limiter blocks", () => {
    const list = [
      d("limit", "number.small", "2000"),
      d("switch", "switch.growatt", "1600"),
      d("limit", "number.big", "5000"),
      d("export_limit", "switch.export"),
    ];
    expect(inverterRoles(list)).toEqual([
      "unit",
      "unit",
      "regulator",
      "export_limit",
    ]);
  });

  it("has no regulator without a limit with a rated power", () => {
    expect(
      inverterRoles([d("limit", "number.a"), d("switch", "switch.b", "1000")]),
    ).toEqual(["unit", "unit"]);
  });

  it("checks the entity domain and the rated power before saving", () => {
    expect(
      inverterErrors([
        d("limit", "switch.wrong"),
        d("switch", "number.wrong", "abc"),
        d("export_limit", ""),
      ]),
    ).toEqual({
      "0.entity": "not_number",
      "0.rated_w": "required",
      "1.entity": "not_switch",
      "1.rated_w": "bad_number",
      "2.entity": "required",
    });
    expect(inverterErrors([d("limit", "number.ok", "5000")])).toEqual({});
  });

  it("sends the id only when known and no rated power for an export limiter", () => {
    expect(
      inverterPayload([
        { ...d("limit", "number.a", "5000", "inverter_1"), name: " Dak " },
        d("export_limit", "switch.x", "300"),
      ]),
    ).toEqual([
      {
        id: "inverter_1",
        name: "Dak",
        kind: "limit",
        entity: "number.a",
        rated_w: 5000,
      },
      { name: "", kind: "export_limit", entity: "switch.x", rated_w: null },
    ]);
  });

  it("turns the saved list into drafts", () => {
    expect(
      toInverterDrafts([
        {
          id: "inverter_1",
          name: "Dak",
          kind: "limit",
          entity: "number.a",
          rated_w: 5000,
        },
      ]),
    ).toEqual([
      {
        id: "inverter_1",
        name: "Dak",
        kind: "limit",
        entity: "number.a",
        rated: "5000",
      },
    ]);
  });
});
