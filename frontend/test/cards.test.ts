import { describe, expect, it } from "vitest";
import { powerBar } from "../src/cards";

describe("powerBar (sets card)", () => {
  it("delivering (negative) fills to the right of the middle", () => {
    expect(powerBar(-400, 800)).toEqual({ left: 50, width: 25, dir: "deliver" });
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
