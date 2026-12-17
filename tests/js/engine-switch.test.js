import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Paths are resolved from this file; see the note in molgrid.test.js.
const HERE = dirname(fileURLToPath(import.meta.url));
const SCRIPT_PATH = join(HERE, "..", "..", "docs", "_static", "js", "engine-switch.js");
const SOURCE = readFileSync(SCRIPT_PATH, "utf8");
// Recent Node versions define a localStorage getter on globalThis that returns undefined
// unless --localstorage-file is given, which hides the happy-dom one. happy-dom's
// sessionStorage is the same Storage class, so it stands in for localStorage here.
// The descriptor is inspected rather than the value because reading Node's getter
// prints an ExperimentalWarning.
const desc = Object.getOwnPropertyDescriptor(globalThis, "localStorage");
if (desc && desc.get) {
  Object.defineProperty(globalThis, "localStorage", { value: sessionStorage, configurable: true });
}

const KEY = "cnotebook-docs-engine";

const FIXTURE = `
<select id="engine-select"><option value="openeye"></option><option value="rdkit"></option></select>
<div class="engine-block engine-openeye"><p id="oe-target">oe</p></div>
<div class="engine-block engine-rdkit"><p id="rd-target">rd</p></div>
`;

function run(url = "/page.html") {
  history.replaceState(null, "", url);
  document.body.innerHTML = FIXTURE;
  new Function(SOURCE)();
}

const engine = () => document.documentElement.dataset.engine;

// happy-dom aliases PageTransitionEvent to Event, which drops `persisted`, so the
// flag is set on the event directly.
function pageshow(persisted) {
  const event = new Event("pageshow");
  Object.defineProperty(event, "persisted", { value: persisted });
  window.dispatchEvent(event);
}

// Every run() adds window listeners; they are recorded so that afterEach can remove
// them and a later test does not see an earlier run's handlers fire.
const added = [];

describe("engine-switch", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    const realAdd = window.addEventListener.bind(window);
    vi.spyOn(window, "addEventListener").mockImplementation((type, fn, opts) => {
      added.push([type, fn, opts]);
      realAdd(type, fn, opts);
    });
    localStorage.clear();
    document.documentElement.classList.remove("engine-js");
    delete document.documentElement.dataset.engine;
    history.replaceState(null, "", "/page.html");
    Element.prototype.scrollIntoView = vi.fn();
  });

  afterEach(() => {
    for (const [type, fn, opts] of added.splice(0)) {
      window.removeEventListener(type, fn, opts);
    }
  });

  it("prefers the query parameter over storage and saves it", () => {
    localStorage.setItem(KEY, "openeye");
    run("/page.html?engine=rdkit");
    expect(engine()).toBe("rdkit");
    expect(localStorage.getItem(KEY)).toBe("rdkit");
  });

  it("uses storage without a query parameter", () => {
    localStorage.setItem(KEY, "rdkit");
    run();
    expect(engine()).toBe("rdkit");
  });

  it("defaults to openeye", () => {
    run();
    expect(engine()).toBe("openeye");
  });

  it("ignores invalid values", () => {
    localStorage.setItem(KEY, "bogus");
    run("/page.html?engine=chemaxon");
    expect(engine()).toBe("openeye");
  });

  it("marks the document as scripted", () => {
    run();
    expect(document.documentElement.classList.contains("engine-js")).toBe(true);
  });

  it("sets the select to the active engine", () => {
    localStorage.setItem(KEY, "rdkit");
    run();
    expect(document.getElementById("engine-select").value).toBe("rdkit");
  });

  it("switches, saves and rewrites the URL on change", () => {
    run("/page.html?a=1#sec");
    const spy = vi.spyOn(history, "replaceState");
    const select = document.getElementById("engine-select");
    select.value = "rdkit";
    select.dispatchEvent(new Event("change", { bubbles: true }));
    expect(engine()).toBe("rdkit");
    expect(localStorage.getItem(KEY)).toBe("rdkit");
    expect(location.search).toContain("a=1");
    expect(location.search).toContain("engine=rdkit");
    expect(location.hash).toBe("#sec");
    expect(spy).toHaveBeenCalled();
  });

  it("switches to the engine of a hidden fragment target", () => {
    localStorage.setItem(KEY, "openeye");
    run("/page.html#rd-target");
    expect(engine()).toBe("rdkit");
    expect(localStorage.getItem(KEY)).toBe("rdkit");
    expect(Element.prototype.scrollIntoView).toHaveBeenCalled();
    expect(Element.prototype.scrollIntoView.mock.contexts[0].id).toBe("rd-target");
  });

  it("keeps the engine when the fragment target is visible", () => {
    localStorage.setItem(KEY, "openeye");
    run("/page.html#oe-target");
    expect(engine()).toBe("openeye");
  });

  it("follows hashchange into a hidden block", () => {
    run();
    expect(engine()).toBe("openeye");
    location.hash = "#rd-target";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(engine()).toBe("rdkit");
  });

  it("leaves no listener from an earlier run attached", () => {
    run();
    const spy = Element.prototype.scrollIntoView;
    // A stale listener skips scrollIntoView once the first one has switched the
    // engine, but every listener looks the target up first, so the lookups count them.
    const lookup = vi.spyOn(document, "getElementById");
    location.hash = "#rd-target";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(spy).toHaveBeenCalledTimes(1);
    expect(lookup.mock.calls.filter(([id]) => id === "rd-target")).toHaveLength(1);
  });

  it("rewrites a stale query parameter when the fragment target switches the engine", () => {
    run("/page.html?engine=openeye#rd-target");
    expect(engine()).toBe("rdkit");
    expect(location.search).toContain("engine=rdkit");
    expect(location.search).not.toContain("engine=openeye");
  });

  it("rewrites the query parameter on a hashchange into the other engine's block", () => {
    run("/page.html?engine=openeye");
    location.hash = "#rd-target";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(location.search).toContain("engine=rdkit");
  });

  it("adds no query parameter when the page had none", () => {
    run("/page.html#rd-target");
    expect(location.search).toBe("");
  });

  it("follows storage when restored from the back-forward cache", () => {
    run();
    expect(engine()).toBe("openeye");
    // Another page switched the engine while this one sat in the cache.
    localStorage.setItem(KEY, "rdkit");
    pageshow(true);
    expect(engine()).toBe("rdkit");
    expect(document.getElementById("engine-select").value).toBe("rdkit");
  });

  it("lets storage beat a stale query parameter on a cache restore", () => {
    run("/page.html?engine=openeye#sec");
    localStorage.setItem(KEY, "rdkit");
    pageshow(true);
    expect(engine()).toBe("rdkit");
    expect(localStorage.getItem(KEY)).toBe("rdkit");
    expect(location.search).toContain("engine=rdkit");
    expect(location.hash).toBe("#sec");
  });

  it("keeps the fragment target's engine over storage on a cache restore", () => {
    run("/page.html#rd-target");
    expect(engine()).toBe("rdkit");
    // Another page switched to openeye while this one sat in the cache.
    localStorage.setItem(KEY, "openeye");
    pageshow(true);
    expect(engine()).toBe("rdkit");
    expect(document.getElementById("engine-select").value).toBe("rdkit");
  });

  it("rewrites the query parameter to the fragment target's engine on a cache restore", () => {
    run("/page.html?engine=openeye#rd-target");
    expect(engine()).toBe("rdkit");
    localStorage.setItem(KEY, "openeye");
    pageshow(true);
    expect(engine()).toBe("rdkit");
    expect(location.search).toContain("engine=rdkit");
    expect(location.search).not.toContain("engine=openeye");
    expect(location.hash).toBe("#rd-target");
  });

  it("does not scroll on a cache restore that keeps the visible engine", () => {
    localStorage.setItem(KEY, "openeye");
    run("/page.html#oe-target");
    Element.prototype.scrollIntoView.mockClear();
    pageshow(true);
    expect(engine()).toBe("openeye");
    expect(Element.prototype.scrollIntoView).not.toHaveBeenCalled();
  });

  it("does not scroll when storage loses to the fragment target's visible engine", () => {
    run("/page.html#rd-target");
    expect(engine()).toBe("rdkit");
    Element.prototype.scrollIntoView.mockClear();
    // Another page switched to openeye; the anchored rdkit section is still on screen.
    localStorage.setItem(KEY, "openeye");
    pageshow(true);
    expect(engine()).toBe("rdkit");
    expect(localStorage.getItem(KEY)).toBe("rdkit");
    expect(Element.prototype.scrollIntoView).not.toHaveBeenCalled();
  });

  it("reveals a hidden fragment target on a restore when storage already matches", () => {
    localStorage.setItem(KEY, "openeye");
    run("/page.html");
    Element.prototype.scrollIntoView.mockClear();
    location.hash = "#rd-target"; // the restored entry carries a fragment; no hashchange fires
    pageshow(true);
    expect(engine()).toBe("rdkit");
    expect(Element.prototype.scrollIntoView).toHaveBeenCalledTimes(1);
    expect(Element.prototype.scrollIntoView.mock.contexts[0].id).toBe("rd-target");
  });

  it("ignores a pageshow that is not a cache restore", () => {
    run();
    localStorage.setItem(KEY, "rdkit");
    pageshow(false);
    expect(engine()).toBe("openeye");
  });

  it("still switches when storage throws", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("denied");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("denied");
    });
    run("/page.html?engine=rdkit");
    expect(engine()).toBe("rdkit");
    const select = document.getElementById("engine-select");
    select.value = "openeye";
    select.dispatchEvent(new Event("change", { bubbles: true }));
    expect(engine()).toBe("openeye");
  });
});
