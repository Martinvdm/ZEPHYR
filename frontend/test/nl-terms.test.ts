import { describe, expect, it } from "vitest";

import md from "../../docs/woordenlijst-nl.md?raw";
import nl from "../src/locales/nl.json";

/** The patterns from the word list (docs/woordenlijst-nl.md), column *Patroon*. */
function patterns(): { term: string; re: RegExp }[] {
  const out: { term: string; re: RegExp }[] = [];
  for (const line of md.split("\n")) {
    if (
      !line.startsWith("| ") ||
      line.startsWith("| Term") ||
      line.startsWith("|---")
    )
      continue;
    const cells = line
      .slice(2, -2)
      .split(/(?<!\\)\|/)
      .map((c: string) => c.trim().replace(/\\\|/g, "|"));
    const pattern = /^`(.+)`$/.exec(cells[2] ?? "")?.[1];
    if (pattern) out.push({ term: cells[0], re: new RegExp(pattern, "m") });
  }
  return out;
}

function texts(node: unknown, key = ""): [string, string][] {
  if (typeof node === "string") return [[key, node.replace(/\{[^}]*\}/g, "")]];
  if (node && typeof node === "object")
    return Object.entries(node).flatMap(([k, v]) =>
      texts(v, key ? `${key}.${k}` : k),
    );
  return [];
}

describe("Dutch texts follow the word list (OPDRACHT-nl-termen)", () => {
  it("reads the word list", () => {
    expect(patterns().length).toBeGreaterThan(20);
  });

  it("uses none of the words to avoid", () => {
    const bad: string[] = [];
    for (const { term, re } of patterns())
      for (const [key, text] of texts(nl))
        if (re.test(text)) bad.push(`${key}: "${text.slice(0, 80)}" → ${term}`);
    expect(bad).toEqual([]);
  });
});
