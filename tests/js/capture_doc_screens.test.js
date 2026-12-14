import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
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
