import { describe, expect, it } from "vitest";
import {
  buildRobots,
  buildRobotsMeta,
  isSearchIndexingEnabled,
} from "./search-indexing";

describe("isSearchIndexingEnabled", () => {
  it("off のときだけ載せない", () => {
    expect(isSearchIndexingEnabled("off")).toBe(false);
  });
  it("無いとき・ほかの値のときは載せる", () => {
    for (const v of [undefined, "", "on", "OFF", "false", "0", " off"]) {
      expect(isSearchIndexingEnabled(v)).toBe(true);
    }
  });
});

describe("buildRobots", () => {
  it("載せる：全部を許し、/preview・/api は巡回しない、サイトマップの URL を書く", () => {
    expect(buildRobots(true, "https://example.jp/")).toEqual({
      rules: { userAgent: "*", allow: "/", disallow: ["/preview", "/api"] },
      sitemap: "https://example.jp/sitemap.xml",
    });
  });
  it("載せる：AI の巡回を名前で止める行は書かない", () => {
    const text = JSON.stringify(buildRobots(true, "https://example.jp"));
    for (const bot of ["GPTBot", "ClaudeBot", "CCBot", "Google-Extended"]) {
      expect(text).not.toContain(bot);
    }
  });
  it("載せない：全部を断る", () => {
    expect(buildRobots(false, "https://example.jp")).toEqual({
      rules: { userAgent: "*", disallow: "/" },
    });
  });
});

describe("buildRobotsMeta", () => {
  it("載せない：noindex・nofollow", () => {
    expect(buildRobotsMeta(false)).toMatchObject({
      index: false,
      follow: false,
      googleBot: { index: false, follow: false },
    });
  });
  it("載せる：index・follow（いままでと同じ）", () => {
    expect(buildRobotsMeta(true)).toMatchObject({ index: true, follow: true });
  });
});
