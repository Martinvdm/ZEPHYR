import { describe, expect, it } from "vitest";
import { sourceLabel, type PriceSource } from "../src/settings";

const src = (over: Partial<PriceSource>): PriceSource => ({
  entity: "sensor.x",
  name: "X",
  readable: true,
  ...over,
});

describe("sourceLabel", () => {
  it("bare is good and pickable", () => {
    expect(sourceLabel(src({ status: "bare" }))).toEqual({
      key: "bare",
      tone: "good",
      pick: true,
    });
  });
  it("vat, markup and cents cannot be picked", () => {
    for (const s of ["vat", "markup", "cents"])
      expect(sourceLabel(src({ status: s }))).toEqual({
        key: s,
        tone: "bad",
        pick: false,
      });
  });
  it("different warns but can be picked", () => {
    expect(sourceLabel(src({ status: "different" })).tone).toBe("warn");
    expect(sourceLabel(src({ status: "different" })).pick).toBe(true);
  });
  it("unknown status stays pickable", () => {
    expect(sourceLabel(src({}))).toEqual({
      key: "unknown",
      tone: "muted",
      pick: true,
    });
  });
  it("not readable shows the reason and cannot be picked", () => {
    expect(
      sourceLabel(src({ readable: false, reason: "supplier_all_in" })),
    ).toEqual({
      key: "supplier_all_in",
      tone: "muted",
      pick: false,
    });
    expect(sourceLabel(src({ readable: false })).key).toBe("not_supported_yet");
  });
});
