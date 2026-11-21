# 3dmol-js-gui Submodule Integration

## Summary

Integrate the [3dmol-js-gui](https://github.com/scott-arne/3dmol-js-gui) repository as a git submodule and add an invoke task to automate building and copying its minified assets into `cnotebook/c3d/static/`.

## Submodule Setup

- Add 3dmol-js-gui as a git submodule at `vendor/3dmol-js-gui`
- Points to `https://github.com/scott-arne/3dmol-js-gui.git`, tracking the `master` branch
- The `vendor/` directory is not included in the Python package distribution — the existing `include = ["cnotebook*"]` in `pyproject.toml` already excludes it. Built assets are committed directly to `cnotebook/c3d/static/`

## Invoke Task: `update_gui`

A new task in `tasks.py` with the following steps:

1. **Update submodule** — ensure the submodule is initialized (`git submodule update --init` if needed), then:
   - **Without `--ref`**: fetch and checkout latest `master` via `git fetch origin master && git checkout origin/master` inside the submodule
   - **With `--ref`**: fetch all refs via `git fetch origin`, then `git checkout <ref>` inside the submodule
2. **Clean stale build artifacts** — remove `vendor/3dmol-js-gui/dist/` if it exists, to prevent stale hashed files from accumulating
3. **Install npm dependencies** — run `npm install` in `vendor/3dmol-js-gui`
4. **Build** — run `npm run build` to produce minified assets in `vendor/3dmol-js-gui/dist/assets/`
5. **Copy assets** — Vite produces content-hashed filenames (e.g., `index-BJUwLrvK.js`). Glob for the single `*.js` and single `*.css` file in `dist/assets/` and copy them to fixed names: `cnotebook/c3d/static/3dmol-gui.js` and `cnotebook/c3d/static/3dmol-gui.css`. Fail if more than one file of either type is found.
6. **Report** — print the version from `package.json`

### Parameters

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `--ref`   | No       | None    | Git ref (tag, branch, commit) to checkout before building. If omitted, pulls latest `master`. |

### Usage

```bash
invoke update-gui            # build latest master
invoke update-gui --ref v0.3.0    # build a specific tag
```

## Error Handling

- **npm not on PATH** — fail with a message directing the user to install Node.js
- **Submodule not initialized** — automatically run `git submodule update --init` if `vendor/3dmol-js-gui` is empty
- **Build failure** — stop and surface npm error output
- **Missing dist assets** — after build, verify exactly one `*.js` and one `*.css` exist in `dist/assets/`; fail if none found or if multiple files of either type exist

## Files Changed

| File | Change |
|------|--------|
| `.gitmodules` (new) | Submodule definition for `vendor/3dmol-js-gui` |
| `tasks.py` | New `update_gui` task |
| `.gitignore` | Add `vendor/3dmol-js-gui/node_modules/` and `vendor/3dmol-js-gui/dist/` |
