import { spawnSync } from "node:child_process";
import { symlinkSync } from "node:fs";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it, vi } from "vitest";
import { main, validateJobs } from "../../scripts/capture_doc_screens.mjs";

const job = { id: "j", page: "/tmp/p.html", viewport: [800, 600], scale: 2, actions: [["click", ".a"]], wait_for: null, capture: null, output: "/tmp/o.png" };

it("accepts a valid job file", () => expect(validateJobs({ jobs: [job] })).toHaveLength(1));
it("rejects a missing id", () => expect(() => validateJobs({ jobs: [{ ...job, id: undefined }] })).toThrow(/id/));
it("rejects a bad viewport", () => expect(() => validateJobs({ jobs: [{ ...job, viewport: [800] }] })).toThrow(/j.*viewport/));
it("rejects an unknown verb", () => expect(() => validateJobs({ jobs: [{ ...job, actions: [["hover", ".a"]] }] })).toThrow(/j.*hover/));
it("rejects a relative output path", () => expect(() => validateJobs({ jobs: [{ ...job, output: "o.png" }] })).toThrow(/j.*output/));

it("reports a browser launch failure against the first job", async () => {
  const dir = await mkdtemp(join(tmpdir(), "capture-test-"));
  const errors = vi.spyOn(console, "error").mockImplementation(() => {});
  try {
    const jobFile = join(dir, "jobs.json");
    await writeFile(jobFile, JSON.stringify({ jobs: [{ ...job, id: "first" }, { ...job, id: "second" }] }));
    const loadPlaywright = async () => ({
      chromium: { launch: async () => { throw new Error("no browser"); } },
    });
    expect(await main([jobFile], { loadPlaywright })).toBe(1);
    expect(errors).toHaveBeenCalledTimes(1);
    expect(errors.mock.calls[0][0]).toMatch(/^capture failed: first: /);
  } finally {
    errors.mockRestore();
    await rm(dir, { recursive: true, force: true });
  }
});

const withJob = (fields) => ({ jobs: [{ ...job, ...fields }] });

it("rejects a duplicate id", () => expect(() => validateJobs({ jobs: [job, job] })).toThrow(/j.*duplicate id/));
it("rejects a zero scale", () => expect(() => validateJobs(withJob({ scale: 0 }))).toThrow(/j.*scale/));
it("rejects actions that are not an array", () =>
  expect(() => validateJobs(withJob({ actions: "click" }))).toThrow(/j.*actions: must be an array/));
it("rejects a click with no selector", () =>
  expect(() => validateJobs(withJob({ actions: [["click"]] }))).toThrow(/j.*click takes 1 argument/));
it("rejects a negative wait", () =>
  expect(() => validateJobs(withJob({ actions: [["wait", -5]] }))).toThrow(/j.*wait argument 1 is invalid/));
it("rejects a non-string verb", () =>
  expect(() => validateJobs(withJob({ actions: [[["click"], ".a"]] }))).toThrow(/j.*unknown action verb/));
it("rejects a non-png output", () =>
  expect(() => validateJobs(withJob({ output: "/tmp/o.jpg" }))).toThrow(/j.*output/));
it("rejects a relative page path", () =>
  expect(() => validateJobs(withJob({ page: "p.html" }))).toThrow(/j.*page/));
it("accepts an http page URL", () =>
  expect(validateJobs(withJob({ page: "http://localhost:8000/p.html" }))).toHaveLength(1));

/** Run *body* with a temporary directory and console.error captured; both are cleaned up. */
async function withTempDir(body) {
  const dir = await mkdtemp(join(tmpdir(), "capture-test-"));
  const errors = vi.spyOn(console, "error").mockImplementation(() => {});
  vi.spyOn(console, "log").mockImplementation(() => {});
  try {
    await body(dir, errors);
  } finally {
    vi.restoreAllMocks();
    await rm(dir, { recursive: true, force: true });
  }
}

it("reports an empty job list without launching a browser", () =>
  withTempDir(async (dir, errors) => {
    const file = join(dir, "jobs.json");
    await writeFile(file, JSON.stringify({ jobs: [] }));
    const loadPlaywright = () => { throw new Error("launched"); };
    expect(await main([file], { loadPlaywright })).toBe(1);
    const stderr = errors.mock.calls.map((call) => call[0]).join("\n");
    expect(stderr).toContain("capture failed:");
    expect(stderr).toContain("no jobs");
    expect(stderr).not.toContain("launched");
  }));

/** A Playwright stand-in whose browser.close() rejects; *goto* is the page's goto. */
function fakePlaywright(goto) {
  const page = {
    goto,
    waitForSelector: async () => {},
    click: async () => {},
    screenshot: async ({ path }) => writeFile(path, "x"),
  };
  const context = { newPage: async () => page, close: async () => {} };
  const browser = { newContext: async () => context, close: async () => { throw new Error("close broke"); } };
  return async () => ({ chromium: { launch: async () => browser } });
}

it("keeps the job result when browser.close() fails", () =>
  withTempDir(async (dir, errors) => {
    const file = join(dir, "jobs.json");
    await writeFile(file, JSON.stringify({ jobs: [{ ...job, output: join(dir, "o.png") }] }));
    expect(await main([file], { loadPlaywright: fakePlaywright(async () => {}) })).toBe(0);
    expect(errors.mock.calls.map((call) => call[0])).toContain("capture failed: browser.close: close broke");

    const failing = fakePlaywright(async () => { throw new Error("no page"); });
    expect(await main([file], { loadPlaywright: failing })).toBe(1);
    expect(errors.mock.calls.map((call) => call[0])).toContain("capture failed: j: no page");
  }));

it("runs when invoked through a symlink", () =>
  withTempDir(async (dir) => {
    const script = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "scripts", "capture_doc_screens.mjs");
    const link = join(dir, "link.mjs");
    symlinkSync(script, link);
    const bad = join(dir, "bad.json");
    await writeFile(bad, JSON.stringify({ jobs: "none" }));
    const result = spawnSync("node", [link, bad], { encoding: "utf8" });
    expect(result.status).toBe(1);
    expect(result.stderr).toContain("capture failed");
  }));
