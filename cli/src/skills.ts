import { createHash } from "node:crypto";
import {
  cpSync,
  existsSync,
  lstatSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  renameSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join, relative } from "node:path";

/**
 * - `missing`: not installed
 * - `current`: installed, same as the packaged version
 * - `outdated`: installed and untouched, but the packaged version is different
 * - `modified`: installed by this kit, then edited
 * - `foreign`: a skill of the same name that this kit did not install
 */
export type SkillState = "missing" | "current" | "outdated" | "modified" | "foreign";

/** Records what was installed, so that later runs can tell an old copy from an edited one. */
const STAMP = ".llm-lab.json";

export function packagedSkills(kit: string): string[] {
  const root = join(kit, "skills");
  return readdirSync(root)
    .filter((name) => existsSync(join(root, name, "SKILL.md")))
    .sort();
}

function digest(directory: string): string {
  const hash = createHash("sha256");
  const files = readdirSync(directory, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile() && entry.name !== STAMP)
    .map((entry) => join(entry.parentPath, entry.name))
    .map((path) => ({ path, name: relative(directory, path).replaceAll("\\", "/") }))
    .sort((a, b) => (a.name < b.name ? -1 : 1));
  for (const { path, name } of files) {
    const content = readFileSync(path);
    hash.update(`${name}\0${content.length}\0`).update(content);
  }
  return hash.digest("hex");
}

export function skillState(source: string, target: string): SkillState {
  const found = lstatSync(target, { throwIfNoEntry: false });
  if (!found) return "missing";
  // A link leads to files that belong to someone else, stamped or not.
  if (!found.isDirectory()) return "foreign";
  let installed: unknown;
  try {
    installed = JSON.parse(readFileSync(join(target, STAMP), "utf8")).digest;
  } catch {
    return "foreign";
  }
  const actual = digest(target);
  if (actual !== installed) return "modified";
  return actual === digest(source) ? "current" : "outdated";
}

/** Whether replacing or deleting a skill in this state would lose someone's work. */
export function isProtected(state: SkillState): boolean {
  return state === "modified" || state === "foreign";
}

/** Copy a skill into place. The old copy is removed only once the new one is complete. */
export function installSkill(source: string, target: string): void {
  const incoming = `${target}.incoming`;
  rmSync(incoming, { recursive: true, force: true });
  mkdirSync(incoming, { recursive: true });
  cpSync(source, incoming, { recursive: true });
  writeFileSync(join(incoming, STAMP), `${JSON.stringify({ digest: digest(source) })}\n`);
  rmSync(target, { recursive: true, force: true });
  renameSync(incoming, target);
}

export function removeSkill(target: string): void {
  rmSync(target, { recursive: true, force: true });
}
