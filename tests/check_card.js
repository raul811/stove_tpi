// Checks the dashboard card without a browser: both languages have the same texts and the file loads.
// Run with: node tests/check_card.js
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const file = path.join(__dirname, "..", "custom_components", "stove_tpi", "www", "stove-tpi-card.js");
const code = fs.readFileSync(file, "utf8");
const defined = [];
const ctx = {
  console: { info() {} },
  HTMLElement: class {},
  customElements: { get: () => undefined, define: (name) => defined.push(name) },
  window: {},
  document: { createElement: () => ({}) },
  Intl, Date, Math, Object, JSON, Number, String, parseFloat, parseInt, isNaN: Number.isNaN,
};
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(code, ctx);

const strings = vm.runInContext("STRINGS", ctx);
const flat = (o, p = "") => Object.entries(o).flatMap(([k, v]) => (v && typeof v === "object" ? flat(v, `${p}${k}.`) : [`${p}${k}`]));
const en = new Set(flat(strings.en)), ro = new Set(flat(strings.ro));
const missing = [...en].filter((k) => !ro.has(k)), extra = [...ro].filter((k) => !en.has(k));
let failed = false;
const fail = (m) => { console.error("FAIL:", m); failed = true; };
if (missing.length) fail(`missing in Romanian: ${missing.join(", ")}`);
if (extra.length) fail(`only in Romanian: ${extra.join(", ")}`);
if (!defined.includes("stove-tpi-card") || !defined.includes("stove-tpi-card-editor")) fail("custom elements not defined");
if (!ctx.window.customCards.some((c) => c.type === "stove-tpi-card")) fail("card not listed in customCards");
// every s.xxx used in the template exists
const used = [...code.matchAll(/\bs\.([a-z_]+)\b/g)].map((m) => m[1]);
const bad = [...new Set(used)].filter((k) => !(k in strings.en));
if (bad.length) fail(`texts used but not defined: ${bad.join(", ")}`);
console.log(failed ? "card check FAILED" : `card check ok (${en.size} texts in 2 languages)`);
process.exit(failed ? 1 : 0);
