import { describe, expect, it } from "vitest";

import {
  aircoLine,
  aircoPending,
  consumerName,
  groupName,
  kindText,
  type ConsumerKind,
  type Excluded,
} from "../src/airco";

const ex = (extra: Partial<Excluded> = {}): Excluded => ({
  active: true,
  power_w: 1800,
  excluded_w: 1800,
  mode: "heat",
  action: "heating",
  blocked_modes: ["heat"],
  has_climate: true,
  seconds_since_step: 100,
  mean_step_interval_s: 500,
  last_step_kwh: 0.25,
  quality: "ok",
  ...extra,
});

describe("airco line (SPEC-ui-airco §4)", () => {
  it("is empty when not set up or off", () => {
    expect(aircoLine(null, "nl", "nl")).toBeNull();
    expect(
      aircoLine(ex({ active: false, power_w: 0, action: "idle" }), "nl", "nl"),
    ).toBeNull();
    expect(
      aircoLine(
        ex({ active: false, power_w: 0, mode: "off", action: "off" }),
        "nl",
        "nl",
      ),
    ).toBeNull();
  });

  it("shows the power while heating", () => {
    const line = aircoLine(ex(), "nl", "nl")!;
    expect(line.text).toBe("Airco 1.800 W · niet uit de accu");
    expect(line.allowed).toBe(false);
    expect(line.icon).toBe("heat");
    expect(line.estimate).toBeNull();
    expect(aircoLine(ex(), "en", "en")!.text).toBe(
      "Air conditioner 1,800 W · not from the battery",
    );
  });

  it("adds what is kept off the battery when that is less", () => {
    expect(aircoLine(ex({ excluded_w: 1100 }), "nl", "nl")!.text).toBe(
      "Airco 1.800 W · niet uit de accu (1.100 W nu buiten de accu)",
    );
    expect(aircoLine(ex({ excluded_w: 0 }), "nl", "nl")!.text).toBe(
      "Airco 1.800 W · niet uit de accu",
    ); // charging from solar
  });

  it("marks an estimate when starting or fading", () => {
    expect(
      aircoLine(ex({ quality: "starting" }), "nl", "nl")!.estimate,
    ).toContain("0,25 kWh");
    expect(
      aircoLine(ex({ quality: "fading", power_w: 900 }), "nl", "nl")!.estimate,
    ).not.toBeNull();
  });

  it("says cooling may use the battery", () => {
    const line = aircoLine(
      ex({ active: false, power_w: 0, mode: "cool", action: "cooling" }),
      "nl",
      "nl",
    )!;
    expect(line.text).toBe("Airco koelen · mag uit de accu");
    expect(line.allowed).toBe(true);
    expect(line.icon).toBe("cool");
  });
});

describe("more air conditioners (OPDRACHT-meerdere-aircos §6)", () => {
  const items = [
    {
      id: "airco",
      name: "Woonkamer",
      floor: "ground",
      power_w: 1200,
      active: true,
    },
    {
      id: "airco_2",
      name: "Slaapkamer",
      floor: "first",
      power_w: 380,
      active: true,
    },
    { id: "airco_3", name: null, floor: "first", power_w: 0, active: false },
  ];
  it("says the total in the plural and lists the ones running", () => {
    const line = aircoLine(ex({ power_w: 1580, items }), "nl", "nl");
    expect(line?.text).toBe("Airco's 1.580 W · niet uit de accu");
    expect(line?.detail).toBe("Woonkamer 1.200 W · Slaapkamer 380 W");
  });
  it("names an unnamed one by its place in the list", () => {
    const line = aircoLine(
      ex({ items: [items[0], { ...items[2], active: true, power_w: 500 }] }),
      "nl",
      "nl",
    );
    expect(line?.detail).toBe("Woonkamer 1.200 W · Airco 2 500 W");
  });
  it("stays singular with one, by its own name", () => {
    const line = aircoLine(ex({ items: [items[0]] }), "nl", "nl");
    expect(line?.text).toBe("Woonkamer 1.800 W · niet uit de accu");
    expect(line?.detail).toBeNull();
  });
});

describe("running without power yet (30-11)", () => {
  it("one air conditioner: on, with the label instead of the estimate", () => {
    const line = aircoLine(ex({ power_w: 0, quality: "starting" }), "nl", "nl");
    expect(line?.text).toBe("Airco aan · niet uit de accu");
    expect(line?.pending).toBe(true);
    expect(line?.estimate).toBeNull();
    expect(aircoPending(ex({ power_w: 0 }), "airco")).toBe(true);
    expect(aircoPending(ex(), "airco")).toBe(false);
  });
  it("only without a W or A meter, per air conditioner", () => {
    const items = [
      {
        id: "airco",
        name: "Woonkamer",
        floor: "ground",
        power_w: 1200,
        active: true,
        power_source: "power",
      },
      {
        id: "airco_2",
        name: "Slaapkamer",
        floor: "first",
        power_w: 0,
        active: true,
        power_source: "counter",
      },
      {
        id: "airco_3",
        name: "Werkkamer",
        floor: "first",
        power_w: 0,
        active: false,
        power_source: "counter",
      },
      {
        id: "airco_4",
        name: "Zolder",
        floor: "attic",
        power_w: 0,
        active: true,
        power_source: "current",
      },
    ];
    const e = ex({ power_w: 1200, items });
    expect(items.map((i) => aircoPending(e, i.id))).toEqual([
      false,
      true,
      false,
      false,
    ]);
    expect(aircoLine(e, "nl", "nl")?.detail).toBe(
      "Woonkamer 1.200 W · Slaapkamer aan · schatting volgt · Zolder 0 W",
    );
  });
});

describe("names by kind (OPDRACHT-ui-verbruiker-naam-per-soort)", () => {
  const item = (
    id: string,
    kind: ConsumerKind,
    active: boolean,
    power_w = 0,
  ) => ({
    id,
    name: "",
    kind,
    floor: null,
    power_w,
    active,
  });
  it("heat pump + charge point without names: the charge point, nowhere Airco", () => {
    const line = aircoLine(
      ex({
        power_w: 4000,
        excluded_w: 4000,
        mode: null,
        items: [
          item("airco", "heat_pump", false),
          item("airco_2", "ev", true, 4000),
        ],
      }),
      "nl",
      "nl",
    );
    expect(line?.text).toBe("Laadpaal 4.000 W · niet uit de accu");
    expect(line?.icon).toBeNull();
    expect(line?.text).not.toContain("Airco");
  });
  it("two unnamed air conditioners: Airco 1 and Airco 2", () => {
    const list = [item("airco", "airco", true), item("airco_2", "airco", true)];
    expect(consumerName(list, 0, "nl")).toBe("Airco 1");
    expect(consumerName(list, 1, "nl")).toBe("Airco 2");
  });
  it("an own name wins; other is a Verbruiker", () => {
    expect(consumerName([{ name: "Zolder", kind: "airco" }], 0, "nl")).toBe(
      "Zolder",
    );
    expect(consumerName([{ name: "", kind: "other" }], 0, "nl")).toBe(
      "Verbruiker",
    );
    expect(kindText("other", "en")).toBe("Consumer");
  });
  it("more of one kind: the kind in the plural; mixed: n consumers", () => {
    expect(
      groupName([{ kind: "heat_pump" }, { kind: "heat_pump" }], "nl"),
    ).toBe("Warmtepompen");
    expect(groupName([{ kind: "airco" }, { kind: "ev" }], "nl")).toBe(
      "2 verbruikers",
    );
  });
});
