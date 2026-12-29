// Nav coherence check (no new deps): every sidebar `to` must have a Route,
// every staff Route must be reachable from the menu, every lazy page file exists.
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const app = readFileSync(join(root, "src/App.jsx"), "utf8");
const layout = readFileSync(join(root, "src/components/layout/AppLayout.jsx"), "utf8");

const fail = (m) => {
  console.error("NAV-FAIL:", m);
  process.exitCode = 1;
};

// 1. lazy imports -> files exist
const imports = [...app.matchAll(/import\("(\.\/[^"]+)"\)/g)].map((m) => m[1]);
for (const p of new Set(imports)) {
  if (!existsSync(join(root, "src", p.slice(2) + (p.endsWith(".jsx") ? "" : ".jsx")))) {
    fail(`missing page file for import ${p}`);
  }
}

// 2. routes defined
const routes = [...app.matchAll(/R\("([^"]+)",\s*(\w+)/g)].map((m) => ({ path: m[1], comp: m[2] }));
const routeSet = new Set(routes.map((r) => r.path));

// 3. menu items
const tos = [...layout.matchAll(/to:\s*"([^"]+)"/g)].map((m) => m[1]);
for (const to of new Set(tos)) {
  if (to === "/") continue; // landing route exists (plain Route)
  if (!routeSet.has(to)) fail(`menu item ${to} has no Route`);
}

// 4. every staff route reachable (except public/wildcard)
for (const r of routes) {
  if (r.path === "*" || r.path === "/") continue;
  const inMenu = tos.includes(r.path) || tos.some((t) => r.path.startsWith(t + "/"));
  if (!inMenu) fail(`route ${r.path} not reachable from menu`);
}

// 5. no duplicate menu targets
const seen = new Set();
for (const to of tos) {
  if (seen.has(to)) fail(`duplicate menu target ${to}`);
  seen.add(to);
}

if (!process.exitCode) console.log(`NAV-OK: ${routes.length} routes, ${tos.length} menu links, ${imports.length} page imports`);
