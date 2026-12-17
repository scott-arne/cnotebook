/*
 * Engine switch for the docs: shows the OpenEye or the RDKit blocks of a page.
 *
 * Loaded synchronously in the page head so that the class and the data-engine
 * attribute are in place before the first paint; the stylesheet hides the
 * inactive engine under html.engine-js[data-engine=...]. Without this script
 * both engines stay visible.
 */
(function () {
  "use strict";

  var STORAGE_KEY = "cnotebook-docs-engine";
  var ENGINES = ["openeye", "rdkit"];
  var root = document.documentElement;

  function isEngine(value) {
    return ENGINES.indexOf(value) !== -1;
  }

  // Storage can throw (privacy modes, blocked cookies), so every access is guarded.
  function readStored() {
    try {
      return window.localStorage.getItem(STORAGE_KEY);
    } catch (err) {
      return null;
    }
  }

  function store(engine) {
    try {
      window.localStorage.setItem(STORAGE_KEY, engine);
    } catch (err) {
      // The choice then only lasts for this page view.
    }
  }

  function currentEngine() {
    return root.dataset.engine;
  }

  function syncSelect() {
    var select = document.getElementById("engine-select");
    if (select) {
      select.value = currentEngine();
    }
  }

  function setEngine(engine) {
    root.dataset.engine = engine;
    store(engine);
    syncSelect();
  }

  function initialEngine() {
    var fromQuery = new URLSearchParams(window.location.search).get("engine");
    if (isEngine(fromQuery)) {
      store(fromQuery);
      return fromQuery;
    }
    var stored = readStored();
    return isEngine(stored) ? stored : "openeye";
  }

  function writeQuery(engine) {
    var params = new URLSearchParams(window.location.search);
    params.set("engine", engine);
    window.history.replaceState(
      null,
      "",
      window.location.pathname + "?" + params.toString() + window.location.hash
    );
  }

  // The fragment target and the engine whose block holds it, or null when the
  // URL has no fragment or its target sits outside every engine block.
  function fragmentTarget() {
    var id = window.location.hash.slice(1);
    if (!id) {
      return null;
    }
    try {
      id = decodeURIComponent(id);
    } catch (err) {
      return null;
    }
    var target = document.getElementById(id);
    var block = target && target.closest(".engine-block");
    if (!block) {
      return null;
    }
    for (var i = 0; i < ENGINES.length; i++) {
      if (block.classList.contains("engine-" + ENGINES[i])) {
        return { target: target, engine: ENGINES[i] };
      }
    }
    return null;
  }

  // A link to an anchor inside the hidden engine would land on nothing, so
  // switch to the engine that owns the target and bring it into view.
  function revealFragmentTarget() {
    var found = fragmentTarget();
    if (!found || found.engine === currentEngine()) {
      return;
    }
    setEngine(found.engine);
    if (new URLSearchParams(window.location.search).has("engine")) {
      writeQuery(found.engine);
    }
    found.target.scrollIntoView();
  }

  function onChange(event) {
    var engine = event.target.value;
    if (!isEngine(engine)) {
      return;
    }
    setEngine(engine);
    writeQuery(engine);
  }

  // A page restored from the back-forward cache does not re-run this script,
  // so it would still show the engine it was left with. Storage holds the
  // latest choice made on any page, and it wins over this page's query
  // parameter, which was already applied when the page first loaded. The
  // fragment target's engine wins over storage, as it does on a first load, so
  // the anchored section stays visible. The winner is settled before anything
  // changes, so a restore that keeps the visible engine leaves the restored
  // scroll position alone; the target is scrolled to only when the switch
  // reveals it. A query parameter, if present, is last rewritten to the winner.
  function onPageShow(event) {
    if (!event.persisted) {
      return;
    }
    var stored = readStored();
    var found = fragmentTarget();
    var wanted = found ? found.engine : isEngine(stored) ? stored : currentEngine();
    var revealed = wanted !== currentEngine();
    // A winning fragment target is also stored, as on a first load, even when
    // its engine is already the visible one.
    if (revealed || found) {
      setEngine(wanted);
    }
    if (revealed && found) {
      found.target.scrollIntoView();
    }
    if (new URLSearchParams(window.location.search).has("engine")) {
      writeQuery(currentEngine());
    }
  }

  function setup() {
    var select = document.getElementById("engine-select");
    if (select) {
      select.addEventListener("change", onChange);
    }
    syncSelect();
    revealFragmentTarget();
    window.addEventListener("hashchange", revealFragmentTarget);
  }

  root.classList.add("engine-js");
  root.dataset.engine = initialEngine();
  window.addEventListener("pageshow", onPageShow);

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", setup);
  } else {
    setup();
  }
})();
