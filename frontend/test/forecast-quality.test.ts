import { describe, expect, it } from "vitest";
import {
  bestSource,
  daysAhead,
  shownSources,
  type ForecastPanelView,
} from "../src/forecast-quality";

const view: ForecastPanelView = {
  mode: "use",
  uses_dyntarnl: false,
  anchor_on: false,
  sources: {
    dyntarnl: {
      name: "DynTarNL",
      runs: 2,
      quality: { "1": { quarters: 96, mean_error: 0.11 } },
      suspect_offset: null,
    },
    jeroen: {
      name: "jeroen.nl",
      runs: 8,
      quality: {
        "0": { quarters: 4, mean_error: 0.1 },
        "2": { quarters: 96, mean_error: 0.14 },
        "1": { quarters: 96, mean_error: 0.11 },
      },
      suspect_offset: null,
    },
  },
  compare: null,
};

describe("price forecast quality card", () => {
  it("lists jeroen.nl first and the days ahead from 1", () => {
    expect(shownSources(view)).toEqual(["jeroen", "dyntarnl"]);
    expect(daysAhead(view)).toEqual(["1", "2"]);
  });

  it("hides a source without runs", () => {
    const v = {
      ...view,
      sources: {
        ...view.sources,
        dyntarnl: { ...view.sources.dyntarnl, runs: 0 },
      },
    };
    expect(shownSources(v)).toEqual(["jeroen"]);
  });

  it("marks the better source per row, none on a tie or a single value", () => {
    expect(bestSource({ a: 0.7, b: 0.8 }, "high")).toBe("b");
    expect(bestSource({ a: 0.11, b: 0.1 }, "low")).toBe("b");
    expect(bestSource({ a: -0.02, b: 0.05 }, "abs_low")).toBe("a");
    expect(bestSource({ a: 0.5, b: 0.5 }, "high")).toBeNull();
    expect(bestSource({ a: 0.5, b: null }, "high")).toBeNull();
  });
});
