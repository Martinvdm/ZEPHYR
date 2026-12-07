import { describe, expect, it } from "vitest";

import { onlyWithMoreSets, overrulesPreferred } from "../src/settings";

describe("preferred set (OPDRACHT-ui-voorkeursset)", () => {
  it("is hidden with one set unless a value is kept", () => {
    expect(onlyWithMoreSets("preferred_set", 1, false)).toBe(true);
    expect(onlyWithMoreSets("preferred_set", 1, true)).toBe(false);
    expect(onlyWithMoreSets("preferred_set", 2, false)).toBe(false);
  });

  it("warns only with a preferred set and equal power or all sets on", () => {
    expect(overrulesPreferred("equal_power", "1", true)).toBe(true);
    expect(overrulesPreferred("all_sets_active", "2", true)).toBe(true);
    expect(overrulesPreferred("equal_power", "", true)).toBe(false);
    expect(overrulesPreferred("equal_power", "1", false)).toBe(false);
    expect(overrulesPreferred("swap_kwh", "1", true)).toBe(false);
  });
});
