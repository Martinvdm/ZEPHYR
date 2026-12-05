import { describe, expect, it } from "vitest";
import { filterOptions, pickGroups, type PickOption } from "../src/pick";

const opts: PickOption[] = [
  { value: "own", label: "Eigen tarieven" },
  { value: "anwb", label: "ANWB Energie" },
  { value: "frank", label: "Frank Energie", popular: true },
  { value: "frijk", label: "EnergieFrijk" },
  { value: "zonneplan", label: "Zonneplan", popular: true },
];

describe("supplier pick list", () => {
  it("without a query: pinned, then the well-known, then all A–Z", () => {
    const g = pickGroups(opts, "", ["own"]);
    expect(g.map((x) => x.title)).toEqual(["pinned", "popular", "all"]);
    expect(g[1].options.map((o) => o.value)).toEqual(["frank", "zonneplan"]);
    expect(g[2].options).toHaveLength(4);
  });

  it("filters on every word, case and accents ignored", () => {
    expect(filterOptions(opts, "fr").map((o) => o.value)).toEqual([
      "frank",
      "frijk",
    ]);
    expect(filterOptions(opts, "ENERGIE frank").map((o) => o.value)).toEqual([
      "frank",
    ]);
    expect(
      filterOptions([{ value: "b", label: "Wallonië" }], "wallonie"),
    ).toHaveLength(1);
  });

  it("with a query only the hits, nothing when none", () => {
    expect(pickGroups(opts, "zon", ["own"])).toEqual([
      { title: "hits", options: [opts[4]] },
    ]);
    expect(pickGroups(opts, "xyz", ["own"])).toEqual([]);
  });
});
