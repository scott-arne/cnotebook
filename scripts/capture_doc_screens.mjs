/**
 * Capture the screenshots used by the RDKit docs outputs with Playwright.
 *
 * Usage:
 *
 *     node scripts/capture_doc_screens.mjs <job.json>
 *
 * The job file is ``{"jobs": [job, ...]}``. Each job is:
 *
 *     {
 *       "id": str,                 // reported in errors
 *       "page": str,               // absolute file path, or an http(s)/file URL
 *       "viewport": [int, int],    // width and height in CSS pixels
 *       "scale": number,           // device scale factor
 *       "actions": [[verb, ...args]],
 *       "wait_for": str | null,    // selector to wait for after load
 *       "capture": str | null,     // element to screenshot; null for the viewport
 *       "output": str              // absolute PNG path
 *     }
 *
 * Verbs: ["click", selector], ["type", selector, text], ["select", selector, value],
 * ["press", key] and ["wait", milliseconds].
 *
 * Each job gets a fresh browser context. The page is loaded, then ``wait_for`` is awaited
 * when given, then the actions run in order, then the screenshot is taken. The script exits
 * 0 when every job wrote its PNG; on the first failure it prints
 * ``capture failed: <id>: <reason>`` and exits 1.
 *
 * scripts/render_doc_examples.py writes the job file and runs this script, so the job
 * contract above is an interface: change both together.
 */
import { realpathSync } from "node:fs";
import { mkdir, readFile, stat } from "node:fs/promises";
import { dirname, isAbsolute } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

/** Argument types per verb; "string" args must be non-empty, "number" args non-negative. */
const VERBS = {
  click: ["string"],
  type: ["string", "text"],
  select: ["string", "text"],
  press: ["string"],
  wait: ["number"],
};

const URL_PATTERN = /^(https?|file):\/\//;

/**
 * @typedef {object} Job
 * @property {string} id
 * @property {string} page
 * @property {[number, number]} viewport
 * @property {number} scale
 * @property {Array<Array<string | number>>} actions
 * @property {string | null} wait_for
 * @property {string | null} capture
 * @property {string} output
 */

function isNonEmptyString(value) {
  return typeof value === "string" && value.length > 0;
}

function isNullableSelector(value) {
  return value === null || isNonEmptyString(value);
}

function checkAction(action, fail) {
  if (!Array.isArray(action) || action.length === 0) {
    fail("actions", "each action must be a non-empty array [verb, ...args]");
  }
  const [verb, ...args] = action;
  // Object.hasOwn coerces its key, so ["click"] would pass as "click" without this check.
  if (typeof verb !== "string" || !Object.hasOwn(VERBS, verb)) {
    fail("actions", `unknown action verb ${JSON.stringify(verb)}`);
  }
  const expected = VERBS[verb];
  if (args.length !== expected.length) {
    fail("actions", `${verb} takes ${expected.length} argument(s), got ${args.length}`);
  }
  expected.forEach((kind, i) => {
    const arg = args[i];
    const ok =
      kind === "string" ? isNonEmptyString(arg)
        : kind === "text" ? typeof arg === "string"
          : Number.isFinite(arg) && arg >= 0;
    if (!ok) fail("actions", `${verb} argument ${i + 1} is invalid: ${JSON.stringify(arg)}`);
  });
}

/**
 * Check a parsed job file against the job contract.
 *
 * @param {unknown} data The parsed JSON.
 * @returns {Job[]} The jobs, unchanged.
 * @throws {Error} Naming the job id (or index, when the id is missing) and the bad field.
 */
export function validateJobs(data) {
  if (data === null || typeof data !== "object" || !Array.isArray(data.jobs)) {
    throw new Error('job file must be an object with a "jobs" array');
  }
  const seen = new Set();
  data.jobs.forEach((job, index) => {
    if (job === null || typeof job !== "object" || Array.isArray(job)) {
      throw new Error(`job ${index}: must be an object`);
    }
    if (!isNonEmptyString(job.id)) {
      throw new Error(`job ${index}: id must be a non-empty string`);
    }
    const fail = (field, message) => {
      throw new Error(`job ${JSON.stringify(job.id)}: ${field}: ${message}`);
    };
    if (seen.has(job.id)) fail("id", "duplicate id");
    seen.add(job.id);

    if (!isNonEmptyString(job.page) || !(isAbsolute(job.page) || URL_PATTERN.test(job.page))) {
      fail("page", "must be an absolute file path or an http(s)/file URL");
    }
    if (
      !Array.isArray(job.viewport) ||
      job.viewport.length !== 2 ||
      !job.viewport.every((n) => Number.isInteger(n) && n > 0)
    ) {
      fail("viewport", "must be [width, height] as positive integers");
    }
    if (!Number.isFinite(job.scale) || job.scale <= 0) {
      fail("scale", "must be a positive number");
    }
    if (!Array.isArray(job.actions)) fail("actions", "must be an array");
    job.actions.forEach((action) => checkAction(action, fail));
    if (!isNullableSelector(job.wait_for)) fail("wait_for", "must be a selector string or null");
    if (!isNullableSelector(job.capture)) fail("capture", "must be a selector string or null");
    if (!isNonEmptyString(job.output) || !isAbsolute(job.output) || !job.output.endsWith(".png")) {
      fail("output", "must be an absolute .png path");
    }
  });
  return data.jobs;
}

function pageUrl(page) {
  return URL_PATTERN.test(page) ? page : pathToFileURL(page).href;
}

async function runAction(page, [verb, ...args]) {
  switch (verb) {
    case "click":
      await page.click(args[0]);
      break;
    case "type":
      await page.fill(args[0], args[1]);
      break;
    case "select":
      await page.selectOption(args[0], args[1]);
      break;
    case "press":
      await page.keyboard.press(args[0]);
      break;
    case "wait":
      await page.waitForTimeout(args[0]);
      break;
  }
}

async function runJob(browser, job) {
  const context = await browser.newContext({
    viewport: { width: job.viewport[0], height: job.viewport[1] },
    deviceScaleFactor: job.scale,
  });
  try {
    const page = await context.newPage();
    await page.goto(pageUrl(job.page), { waitUntil: "load" });
    if (job.wait_for !== null) await page.waitForSelector(job.wait_for);
    for (const action of job.actions) await runAction(page, action);
    await mkdir(dirname(job.output), { recursive: true });
    if (job.capture === null) {
      await page.screenshot({ path: job.output });
    } else {
      await page.locator(job.capture).screenshot({ path: job.output });
    }
    const { size } = await stat(job.output);
    if (size === 0) throw new Error(`wrote an empty file: ${job.output}`);
  } finally {
    await context.close();
  }
}

/**
 * Run the jobs in a job file.
 *
 * @param {string[]} argv The command-line arguments after the script path.
 * @param {{loadPlaywright?: () => Promise<{chromium: object}>}} [options] ``loadPlaywright``
 *   replaces the dynamic ``playwright`` import, so tests can force a startup failure.
 * @returns {Promise<number>} The process exit code.
 */
export async function main(argv, { loadPlaywright = () => import("playwright") } = {}) {
  if (argv.length !== 1) {
    console.error("usage: node scripts/capture_doc_screens.mjs <job.json>");
    return 2;
  }
  let jobs;
  try {
    jobs = validateJobs(JSON.parse(await readFile(argv[0], "utf8")));
  } catch (error) {
    console.error(`capture failed: ${argv[0]}: ${error.message}`);
    return 1;
  }
  if (jobs.length === 0) {
    console.error(`capture failed: ${argv[0]}: job file has no jobs`);
    return 1;
  }
  let browser;
  try {
    const { chromium } = await loadPlaywright();
    // SwiftShader gives the headless shell a software WebGL context, which C3D needs.
    browser = await chromium.launch({
      headless: true,
      args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
    });
  } catch (error) {
    // A startup failure stops every job; it is reported against the first one so that the
    // caller still gets the job-attributed "capture failed" line it parses.
    console.error(`capture failed: ${jobs[0]?.id ?? argv[0]}: ${error.message}`);
    return 1;
  }
  try {
    for (const job of jobs) {
      try {
        await runJob(browser, job);
      } catch (error) {
        console.error(`capture failed: ${job.id}: ${error.message}`);
        return 1;
      }
      console.log(`captured ${job.id}: ${job.output}`);
    }
  } finally {
    // A failing close must not replace the job result the loop above returns.
    try {
      await browser.close();
    } catch (error) {
      console.error(`capture failed: browser.close: ${error.message}`);
    }
  }
  return 0;
}

// Both sides are resolved to real paths, so the script also runs when started through a
// symlink (or a symlinked directory such as macOS's /var -> /private/var).
if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  process.exitCode = await main(process.argv.slice(2));
}
