import { describe, expect, it } from "vitest";

import { byFloor, RANK_MS, rankDevices } from "../src/house";
import type { HouseDevice } from "../src/stroom";

const dev = (id: string, floor: string, shown = true): HouseDevice =>
  ({
    id,
    name: id,
    kind: "plug",
    floor,
    shown,
    power_w: 0,
    today_kwh: 0,
  }) as HouseDevice;

describe("byFloor", () => {
  it("groups shown consumers per floor in order", () => {
    const out = byFloor([
      dev("was", "attic"),
      dev("droger", "attic"),
      dev("vaat", "ground"),
    ]);
    expect(out.attic.map((d) => d.id)).toEqual(["was", "droger"]);
    expect(out.ground.map((d) => d.id)).toEqual(["vaat"]);
    expect(out.first).toBeUndefined();
  });

  it("leaves hidden consumers out", () => {
    expect(byFloor([dev("tv", "first", false)])).toEqual({});
  });
});

describe("rankDevices (floor box order, Bjorn 02-12)", () => {
  const dev = (id: string, power_w: number | null) =>
    ({
      id,
      name: id,
      kind: "other",
      floor: "ground",
      shown: true,
      power_w,
      today_kwh: null,
    }) as HouseDevice;

  it("keeps the settings order with up to two consumers", () => {
    const devs = [dev("a", 0), dev("b", 500)];
    const r = rankDevices(devs, undefined, 0);
    expect(r.devs.map((d) => d.id)).toEqual(["a", "b"]);
    expect(r.ranking).toBeUndefined();
  });

  it("ranks more than two by use, ties in settings order", () => {
    const r = rankDevices(
      [dev("a", 0), dev("b", 128), dev("c", null), dev("d", 285)],
      undefined,
      1000,
    );
    expect(r.devs.map((d) => d.id)).toEqual(["d", "b", "a", "c"]);
    expect(r.ranking?.at).toBe(1000);
  });

  it("keeps the ranking for five minutes, then ranks again", () => {
    const first = rankDevices(
      [dev("a", 300), dev("b", 100), dev("c", 0)],
      undefined,
      0,
    );
    const later = [dev("a", 0), dev("b", 100), dev("c", 900)];
    const kept = rankDevices(later, first.ranking, RANK_MS - 1);
    expect(kept.devs.map((d) => d.id)).toEqual(["a", "b", "c"]);
    const again = rankDevices(later, kept.ranking, RANK_MS);
    expect(again.devs.map((d) => d.id)).toEqual(["c", "b", "a"]);
  });

  it("ranks again at once when the consumers change", () => {
    const first = rankDevices(
      [dev("a", 300), dev("b", 100), dev("c", 0)],
      undefined,
      0,
    );
    const r = rankDevices(
      [dev("a", 300), dev("b", 100), dev("d", 900)],
      first.ranking,
      10,
    );
    expect(r.devs.map((d) => d.id)).toEqual(["d", "a", "b"]);
  });
});
