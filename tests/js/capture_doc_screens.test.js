import { expect, it } from "vitest";
import { validateJobs } from "../../scripts/capture_doc_screens.mjs";

const job = { id: "j", page: "/tmp/p.html", viewport: [800, 600], scale: 2, actions: [["click", ".a"]], wait_for: null, capture: null, output: "/tmp/o.png" };

it("accepts a valid job file", () => expect(validateJobs({ jobs: [job] })).toHaveLength(1));
it("rejects a missing id", () => expect(() => validateJobs({ jobs: [{ ...job, id: undefined }] })).toThrow(/id/));
it("rejects a bad viewport", () => expect(() => validateJobs({ jobs: [{ ...job, viewport: [800] }] })).toThrow(/j.*viewport/));
it("rejects an unknown verb", () => expect(() => validateJobs({ jobs: [{ ...job, actions: [["hover", ".a"]] }] })).toThrow(/j.*hover/));
it("rejects a relative output path", () => expect(() => validateJobs({ jobs: [{ ...job, output: "o.png" }] })).toThrow(/j.*output/));
