import { describe, expect, it } from "vitest";

import {
  controlValue,
  fromTable,
  formatNumber,
  groupSections,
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
