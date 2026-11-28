import { describe, expect, it } from "vitest";
import { plannable } from "../src/appliances";

describe("appliance buttons under the plan", () => {
  it("only dishwasher, washer and dryer get a button", () => {
    const items = [
      { id: "pc", kind: "other" },
      { id: "dish", kind: "dishwasher" },
      { id: "fridge", kind: "other" },
      { id: "wash", kind: "washer" },
      { id: "dry", kind: "dryer_heat_pump" },
      { id: "dry2", kind: "dryer_condenser" },
    ];
    expect(plannable(items).map((a) => a.id)).toEqual([
      "dish",
      "wash",
      "dry",
      "dry2",
    ]);
  });
});
