import { describe, expect, it } from "vitest";

import {
  controlValue,
  fromTable,
  formatNumber,
  groupSections,
  gridDirection,
  isGridGuardKey,
  salderingEnded,
  SOLAR_CHARGE_KEYS,
  solarStartBelowMin,
  MAX_POWER_KEYS,
  SLOW_P1_S,
  targetsCrossed,
  targetsShown,
  type SettingField,
} from "../src/settings";
import { t } from "../src/i18n";
import en from "../src/locales/en.json";
import nl from "../src/locales/nl.json";

describe("settings", () => {
  it("formats numbers by step", () => {
    expect(formatNumber(10, 1, "nl")).toBe("10");
    expect(formatNumber(0.03, 0.001, "nl")).toBe("0,03");
    expect(formatNumber(0.09161, "any", "nl")).toBe("0,09161");
    expect(formatNumber(21, 0.1, "en")).toBe("21");
    expect(formatNumber(1.25, 0.01, "en")).toBe("1.25");
  });

  it("has a label, help and more text for every field in both languages", () => {
    const keys = Object.keys(en.settings.fields);
    expect(Object.keys(nl.settings.fields).sort()).toEqual(keys.sort());
    for (const key of keys) {
      for (const part of ["label", "help", "more"]) {
        expect(t("nl", `settings.fields.${key}.${part}`)).not.toBe(
          `settings.fields.${key}.${part}`,
        );
        expect(t("en", `settings.fields.${key}.${part}`)).not.toBe(
          `settings.fields.${key}.${part}`,
        );
      }
    }
  });
});

describe("tariff fields from the table", () => {
  const field = (over: Partial<SettingField>): SettingField =>
    ({
      key: "tariff_markup_import",
      kind: "number",
      tariff: true,
      active: false,
      in_use: 0.01653,
      value: 0,
      ...over,
    }) as SettingField;

  it("fills an empty field with the amount in use from the table (Bjorn 1-12)", () => {
    expect(controlValue(field({ active: true }), null)).toBe(0.01653);
    expect(controlValue(field({ active: true }), "")).toBe(0.01653);
    expect(
      fromTable(field({ table: { value: 0.018, incl_vat: true } }), null),
    ).toBe(true);
    expect(fromTable(field({ table: { value: 0.018 } }), 0.02)).toBe(false);
    expect(fromTable(field({ table: null }), null)).toBe(false);
  });

  it("shows the own value with own tariffs or without an amount in use", () => {
    expect(controlValue(field({ active: true }), 0.02)).toBe(0.02);
    expect(controlValue(field({ in_use: null }), null)).toBeNull();
    expect(controlValue(field({ tariff: false }), 5)).toBe(5);
  });

  it("explains that an empty margin takes the table's value (P4)", () => {
    expect(t("nl", "settings.fields.tariff_markup_import.help")).toContain(
      "Leeg = de tabel",
    );
    expect(
      t("en", "settings.fields.tariff_markup_export_in_saldo.label"),
    ).toContain("net metering");
  });
});

describe("subtabs", () => {
  const f = (key: string, section: string | null): SettingField =>
    ({ key, section }) as SettingField;

  it("lists the sections in the order of their first field", () => {
    expect(
      groupSections([
        f("p1", "meter"),
        f("price", "prices"),
        f("fc", "solar"),
        f("p1b", "meter"),
      ]),
    ).toEqual(["meter", "prices", "solar"]);
  });

  it("has none for a group without sections", () => {
    expect(groupSections([f("min_soc", null), f("max_soc", null)])).toEqual([]);
  });

  it("has a name for every section in both languages", () => {
    for (const s of [
      "meter",
      "prices",
      "solar",
      "counters",
      "plan",
      "curtail",
    ]) {
      expect(t("nl", `settings.sections.${s}`)).not.toBe(
        `settings.sections.${s}`,
      );
      expect(t("en", `settings.sections.${s}`)).not.toBe(
        `settings.sections.${s}`,
      );
    }
  });
});

describe("grid targets (OPDRACHT-ui-doel-net)", () => {
  const dir = (w: number) => {
    const d = gridDirection(w);
    return t("nl", `settings.target_dir.${d.key}`, { w: d.w });
  };
  it("labels the direction as on the Now card", () => {
    expect(dir(5)).toBe("5 W afname");
    expect(dir(-30)).toBe("30 W teruglevering");
    expect(dir(0)).toBe("0 W");
    expect(dir(-0.4)).toBe("0 W");
  });
  it("warns when the charge target is above the deliver target", () => {
    expect(targetsCrossed(25, -25)).toBe(true);
    expect(targetsCrossed(-30, 5)).toBe(false);
    expect(targetsCrossed(5, 5)).toBe(false);
    expect(targetsCrossed(null, 5)).toBe(false);
    expect(targetsCrossed("", 5)).toBe(false);
  });
  it("shows the targets only for a slow meter or once changed (Bjorn 1-12)", () => {
    expect(SLOW_P1_S).toBe(2.5);
    expect(targetsShown(10, false)).toBe(true);
    expect(targetsShown(1, false)).toBe(false);
    expect(targetsShown(null, false)).toBe(false);
    expect(targetsShown(1, true)).toBe(true);
  });
  it("has the texts in both languages", () => {
    for (const loc of [nl, en] as Record<string, any>[]) {
      const s = loc.settings;
      for (const k of [
        "target_box",
        "target_box_sub",
        "target_crossed",
        "target_slow",
        "target_fast",
      ])
        expect(s[k]).toBeTruthy();
      for (const k of ["t1", "t2", "t3", "t4", "t5"])
        expect(s.target_more[k]).toBeTruthy();
      for (const f of ["target_grid_deliver", "target_grid_charge"])
        for (const k of ["label", "help", "more"])
          expect(s.fields[f][k]).toBeTruthy();
    }
  });
});

describe("charging from solar (OPDRACHT-zonneladen-instelbaar)", () => {
  it("hints only for a threshold between 0 and the minimum power", () => {
    expect(solarStartBelowMin(60)).toBe(true);
    expect(solarStartBelowMin(0)).toBe(false);
    expect(solarStartBelowMin(250)).toBe(false);
    expect(solarStartBelowMin(120, 150)).toBe(true);
    expect(solarStartBelowMin(NaN)).toBe(false);
  });
  it("puts the four thresholds together in a box, with texts in both languages", () => {
    expect([...SOLAR_CHARGE_KEYS]).toEqual([
      "solar_start_power",
      "solar_start_window",
      "solar_stop_delay",
      "solar_min_on",
    ]);
    for (const loc of [nl, en] as Record<string, any>[]) {
      expect(loc.settings.sections.solar_charge).toBeTruthy();
      expect(loc.settings.section_sub.solar_charge).toBeTruthy();
      expect(loc.settings.solar_below_min).toContain("{w}");
    }
  });
});

describe("max power (total)", () => {
  it("are the two total fields", () => {
    expect([...MAX_POWER_KEYS]).toEqual([
      "max_charge_power",
      "max_deliver_power",
    ]);
    for (const loc of [nl, en] as Record<string, any>[])
      for (const k of [
        "auto",
        "auto_sets",
        "auto_set",
        "auto_own",
        "auto_above",
      ])
        expect(loc.settings[k]).toBeTruthy();
  });
});

describe("markup within saldering", () => {
  const v = (x: object) => ({ groups: [], ...x }) as never;
  it("is hidden only once the backend says saldering has ended", () => {
    expect(salderingEnded(v({ saldering_until: "2027-01-01" }))).toBe(false);
    expect(salderingEnded(v({ saldering_until: null }))).toBe(true);
    expect(salderingEnded(v({}))).toBe(false);
    expect(salderingEnded(null)).toBe(false);
  });
});

describe("grid guard fields (only with more than one set, Bjorn 1-12)", () => {
  it("are the fuse, the margin, the max import and current/voltage per phase", () => {
    for (const k of [
      "main_fuse",
      "fuse_margin",
      "group_fuse",
      "p1_l1_current_entity",
      "p1_l3_voltage_entity",
    ])
      expect(isGridGuardKey(k)).toBe(true);
    for (const k of [
      "grid_phases",
      "p1_l1_entity",
      "target_grid_charge",
      "max_grid_import",
    ])
      expect(isGridGuardKey(k)).toBe(false);
  });
});
