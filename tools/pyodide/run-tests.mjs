// Run the fork's test suite inside Pyodide: the same Python, in WebAssembly,
// that runs it in the browser. Pyodide 0.26.4 (Python 3.12) is the version the
// Triad Coding site pins; keep package.json and PACKAGES below in step with it.
//
//     cd tools/pyodide && npm ci && npm test
import { loadPyodide } from "pyodide";
import path from "node:path";

const fork = path.resolve(process.argv[2]);
const PACKAGES = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
const py = await loadPyodide({ packageBaseUrl: PACKAGES });
py.FS.mkdirTree("/fork");
py.FS.mount(py.FS.filesystems.NODEFS, { root: fork }, "/fork");
// pgzero's test_tone needs numpy, which Pyodide serves from its CDN.
try {
  await py.loadPackage("numpy", { messageCallback: () => {} });
} catch (e) {
  console.log("numpy not loaded:", String(e).split("\n")[0]);
}
console.log("Pyodide", py.version, "Python", py.runPython("import sys; sys.version.split()[0]"));
const code = `
import sys, os, unittest
os.chdir("/fork")
sys.path.insert(0, "/fork")
sys.dont_write_bytecode = True
suite = unittest.defaultTestLoader.discover("test", pattern="*test*.py", top_level_dir="/fork")
result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
skipped = len(result.skipped)
(result.testsRun, len(result.failures), len(result.errors), skipped)
`;
const [run, failures, errors, skipped] = py.runPython(code).toJs();
console.log(JSON.stringify({ run, failures, errors, skipped }));
process.exit(failures || errors ? 1 : 0);
