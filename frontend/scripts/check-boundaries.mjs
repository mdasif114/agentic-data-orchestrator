// Guard direct local imports. Features own internals and may depend on shared.
import { readdir, readFile } from "node:fs/promises";
import { dirname, join, relative, resolve, sep } from "node:path";

const root = resolve("src");
async function walk(directory) {
  const entries = await readdir(directory, { withFileTypes: true });
  const result = await Promise.all(entries.map((entry) => {
    const path = join(directory, entry.name);
    return entry.isDirectory() ? walk(path) : [path];
  }));
  return result.flat();
}
const errors = [];
for (const file of await walk(root)) {
  if (!/\.(ts|tsx)$/.test(file)) continue;
  const source = await readFile(file, "utf8");
  const owner = relative(root, file).split(sep);
  const imports = source.matchAll(/(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["'](\.[^"']+)["']/g);
  for (const [, specifier] of imports) {
    const target = relative(root, resolve(dirname(file), specifier)).split(sep);
    const invalid =
      (owner[0] === "shared" && target[0] !== "shared") ||
      (owner[0] === "features" && !(target[0] === "shared" || (target[0] === "features" && target[1] === owner[1]))) ||
      (owner[0] === "app" && target[0] === "features" && target.length > 2 && !["index", "index.ts"].includes(target[2]));
    if (invalid) errors.push(relative(root, file) + " -> " + specifier);
  }
}
if (errors.length) {
  console.error("Module boundary violations:\n" + errors.join("\n"));
  process.exitCode = 1;
} else {
  console.log("Module boundaries passed.");
}
