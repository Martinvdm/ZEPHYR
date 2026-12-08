import { describe, expect, it } from "vitest";

import {
  deviceName,
  looksLikeEntity,
  nameGroup,
  type HouseDevice,
} from "../src/stroom";

const dev = (p: Partial<HouseDevice>): HouseDevice => ({
  id: "x",
  name: null,
  kind: "dishwasher",
  floor: "ground",
  shown: true,
  power_w: null,
  today_kwh: null,
  ...p,
});

describe("appliance names (OPDRACHT-naam-apparaten-wijzigen)", () => {
  it("sees an entity id as no name yet", () => {
    expect(looksLikeEntity("sensor.energy_socket_vermogen_2")).toBe(true);
    expect(looksLikeEntity("Vaatwasser")).toBe(false);
    expect(looksLikeEntity(null)).toBe(false);
  });

  it("shows the friendly name for an entity id, else the id", () => {
    const d = dev({ name: "sensor.energy_socket_vermogen_2" });
    const tr = (k: string) => k;
    expect(deviceName(d, tr, () => "Energy Socket Vaatwasser")).toBe(
      "Energy Socket Vaatwasser",
    );
    expect(deviceName(d, tr, () => undefined)).toBe(
      "sensor.energy_socket_vermogen_2",
    );
    expect(deviceName(dev({ name: "Vaatwasser" }), tr)).toBe("Vaatwasser");
  });

  it("sends the pencil to Apparaten or Grote verbruikers", () => {
    expect(nameGroup(dev({}))).toBe("house");
    expect(nameGroup(dev({ kind: "airco" }))).toBe("corrections");
    expect(nameGroup(dev({ kind: "other", excluded_w: 0 }))).toBe(
      "corrections",
    );
  });
});
