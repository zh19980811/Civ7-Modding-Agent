const fs = require("fs"),
  path = require("path"),
  acorn = require("acorn");
if (!process.argv[2])
  throw Error("Pass the path to Civilization VII/Base/modules");
const root = fs.realpathSync(process.argv[2]);
if (!fs.existsSync(path.join(root, "base-standard/ui")))
  throw Error("Invalid modules folder");
const files = [],
  rows = [],
  errors = [],
  maps = { total: 0, embedded: 0, sources: 0 },
  counts = {};
function chain(n) {
  if (!n) return "";
  if (n.type === "Identifier") return n.name;
  if (n.type === "ThisExpression") return "this";
  if (n.type === "ChainExpression") return chain(n.expression);
  if (n.type === "CallExpression") return chain(n.callee) + "()";
  if (n.type === "MemberExpression")
    return (
      chain(n.object) +
      "." +
      (n.computed ? (n.property.value ?? "[]") : n.property.name)
    );
  return "";
}
for (const f of fs.readdirSync(root, { recursive: true }).sort()) {
  if (!f.endsWith(".js")) continue;
  const abs = path.join(root, f),
    rel = f.replaceAll("\\", "/"),
    src = fs.readFileSync(abs, "utf8"),
    lines = src.split(/\r?\n/);
  let ts = [];
  if (fs.existsSync(abs + ".map")) {
    maps.total++;
    try {
      const m = JSON.parse(fs.readFileSync(abs + ".map", "utf8"));
      ts = m.sources.filter((s, i) => m.sourcesContent?.[i]?.trim());
      if (ts.length) maps.embedded++;
      maps.sources += ts.length;
    } catch (e) {
      errors.push([rel + ".map", e.message]);
    }
  }
  const area = rel.includes("/automation/")
    ? "automation"
    : rel.includes("/maps/")
      ? "maps"
      : rel.includes("/scripts/")
        ? "scripts"
        : rel.includes("/ui-next/")
          ? "ui-next"
          : rel.includes("/ui/")
            ? "ui"
            : "other";
  const id = files.push({ path: rel, area, ts }) - 1;
  let tree;
  try {
    tree = acorn.parse(src, {
      ecmaVersion: "latest",
      sourceType: "module",
      locations: true,
    });
  } catch (e) {
    errors.push([rel, e.message]);
    continue;
  }
  const stack = [tree];
  while (stack.length) {
    const n = stack.pop();
    if (!n?.type) continue;
    for (const v of Object.values(n))
      if (Array.isArray(v)) stack.push(...v);
      else if (v?.type) stack.push(v);
    let kind = "",
      key = "";
    if (n.type === "CallExpression") {
      key = chain(n.callee);
      if (
        !key.includes(".") ||
        /^(this|console|document|Math|Object|Array|JSON|String|Number|Promise|window|Date|CSS|Reflect|RegExp|super|)\./.test(
          key,
        )
      )
        continue;
      kind = "call";
      if (
        /^(engine\.(on|once|off|call|trigger)|.*\.listenForEngineEvent)$/.test(
          key,
        ) &&
        typeof n.arguments[0]?.value === "string"
      ) {
        key += ":" + n.arguments[0].value;
        kind = key.startsWith("engine.call:") ? "bridge" : "event";
      }
    } else if (n.type === "MemberExpression") {
      key = chain(n);
      if (
        !/^(Game|Players|GameInfo|Configuration|UI|Autoplay|GameplayMap|MapConfiguration|TerrainBuilder|ResourceBuilder|Units|Cities|Network|Camera|Automation|CityOperationTypes|CityCommandTypes|UnitOperationTypes|PlayerOperationTypes)\.|\.(Stats|Religion|VictoryManager|Culture|Science|Treasury|Happiness|Modifiers|BuildQueue|Constructibles|Production|Diplomacy)\.|\.(nextGoldenAgeThreshold|settlementCap|numSettlements|Cost|Plots|Success)$/.test(
          key,
        )
      )
        continue;
      if (src.slice(n.end, n.end + 3).match(/^(\(|\?\.\(|\.|\?\.)/)) continue;
      kind = "field";
    } else continue;
    const l = n.loc.start.line;
    const example = src
      .slice(n.start, Math.min(n.end, n.start + 210))
      .replace(/\s+/g, " ");
    rows.push([
      key,
      kind,
      id,
      l,
      kind === "field" ? lines[l - 1].trim().slice(0, 200) : example,
    ]);
    counts[kind] = (counts[kind] || 0) + 1;
  }
}
const meta = { root, files: files.length, maps, counts, errors };
fs.writeFileSync(
  path.join(__dirname, "index.json"),
  JSON.stringify({ meta, files, rows }),
);
console.log(JSON.stringify(meta).slice(0, 1100));
