import { describe, expect, it } from "vitest";

import { blockerText, eventText, setText, type DiagEvent } from "../src/diag";
import {
  byPhase,
  setLabel,
  setNames,
  shortSerial,
  type SetInfo,
  type SetsView,
} from "../src/sets";

const set = (number: number, over: Partial<SetInfo> = {}): SetInfo => ({
  id: `s${number}`,
  number,
  model: "SolarFlow 800",
  online: true,
  status: "standby",
  soc: 50,
  capacity_kwh: 2,
  energy_kwh: 1,
  power_w: 0,
  solar_w: 0,
  enclosure_temp: 6,
  limits: null,
  last_full: null,
  relays_24h: null,
  packs: [],
  ...over,
});

describe("set names and phases (OPDRACHT-ui-sets-naam-fase)", () => {
  it("uses the own name, else Set n", () => {
    expect(setLabel(set(1, { name: "Schuur" }), "nl")).toBe("Schuur");
    expect(setLabel(set(2, { name: "  " }), "nl")).toBe("Set 2");
    expect(setLabel(set(3), "en")).toBe("Set 3");
  });
  it("shows only the last 4 of the serial on a card", () => {
    expect(shortSerial("PRZ0000000001234")).toBe("…1234");
    expect(shortSerial(null)).toBeNull();
  });
  it("groups the sets per phase, unknown last", () => {
    const sets = [
      set(1, { phase: "L2" }),
      set(2),
      set(3, { phase: "L1" }),
      set(4, { phase: "L1" }),
    ];
    expect(
      byPhase(sets).map((g) => [g.phase, g.sets.map((s) => s.number)]),
    ).toEqual([
      ["L1", [3, 4]],
      ["L2", [1]],
      ["?", [2]],
    ]);
  });
  it("puts the own name in events, blockers and the diagnostics", () => {
    const view = {
      now: "",
      activity_24h: [],
      sets: [set(1, { name: "Schuur" }), set(2)],
    } as SetsView;
    const names = setNames(view);
    expect(names).toEqual({ 1: "Schuur" });
    expect(setText(1, "nl", names)).toBe("Schuur");
    expect(setText(2, "nl", names)).toBe("Set 2");
    expect(blockerText("set 1 is offline", "nl", names)).toBe(
      "Schuur is offline.",
    );
    expect(blockerText("set 2 is offline", "nl", names)).toBe(
      "Set 2 is offline.",
    );
    const e = {
      kind: "flash",
      set: 1,
      cause: "standby",
      at: "",
    } as unknown as DiagEvent;
    expect(eventText(e, "nl", "nl", names).startsWith("Schuur: ")).toBe(true);
  });
});
