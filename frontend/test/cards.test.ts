import { describe, expect, it } from "vitest";
import { powerBar } from "../src/cards";

describe("powerBar (sets card)", () => {
  it("delivering (negative) fills to the right of the middle", () => {
    expect(powerBar(-400, 800)).toEqual({
      left: 50,
      width: 25,
      dir: "deliver",
    });
  });
  it("charging (positive) fills to the left", () => {
    expect(powerBar(800, 800)).toEqual({ left: 0, width: 50, dir: "charge" });
  });
  it("idle and unknown are empty", () => {
    expect(powerBar(3, 800).dir).toBeNull();
    expect(powerBar(null, 800).dir).toBeNull();
  });
  it("never past the end", () => {
    expect(powerBar(-2000, 800).width).toBe(50);
  });
});

describe("sets card header", () => {
  const set = (soc: number, cap: number, w: number, cycles: number | null) =>
    ({ soc, capacity_kwh: cap, power_w: w, cycles, packs: [{}, {}] }) as never;
  it("weights the SoC by capacity and adds up power, batteries and cycles", async () => {
    const { setsSummary } = await import("../src/cards");
    const s = setsSummary([set(10, 8, -400, 1.5), set(70, 2, 0, null)]);
    expect(s.soc).toBeCloseTo(22, 5);
    expect(s.total).toBe(-400);
    expect(s.cap).toBe(10);
    expect(s.packs).toBe(4);
    expect(s.cycles).toEqual([1.5]);
  });
  it("numbers the batteries of a set in order", async () => {
    const { packNumbers } = await import("../src/cards");
    expect(packNumbers(4)).toEqual([1, 2, 3, 4]);
  });
});
