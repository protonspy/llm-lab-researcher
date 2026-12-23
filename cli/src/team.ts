import { createHash } from "node:crypto";
import {
  existsSync,
  lstatSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join } from "node:path";
import type { AgentName } from "./agents.ts";
import type { State } from "./skills.ts";

/** What was installed next to each other in one directory: file name to digest. */
const STAMP = ".llm-lab.json";

interface Researcher {
  name: string;
  description: string;
  /** Whether the role only reports, and so must not change files. */
  readOnly: boolean;
  body: string;
}

export function packagedResearchers(kit: string): string[] {
  const root = join(kit, "agents");
  if (!existsSync(root)) return [];
  return readdirSync(root)
    .filter((file) => file.endsWith(".md"))
    .map((file) => file.slice(0, -3))
    .sort();
}

function parse(text: string, file: string): Researcher {
  const [, head, body] = /^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/.exec(text) ?? [];
  const fields = new Map(
    (head ?? "").split(/\r?\n/).map((line) => {
      const colon = line.indexOf(":");
      return [line.slice(0, colon).trim(), line.slice(colon + 1).trim()] as const;
    }),
  );
  const name = fields.get("name");
  const description = fields.get("description");
  if (!name || !description || !body?.trim()) {
    throw new Error(`${file}: needs a name, a description and instructions`);
  }
  const readOnly = /\bEdit\b/.test(fields.get("disallowedTools") ?? "");
  return { name, description, readOnly, body: body.trim() };
}

/**
 * The packaged file is in Claude Code's format. Codex takes TOML and opencode names its fields
 * differently, so those are derived from it and the roles are written only once. Codex has no
 * per-agent list of denied tools: there, read-only is stated in the instructions alone.
 */
export function render(kit: string, name: string, format: AgentName): string {
  const file = join(kit, "agents", `${name}.md`);
  const text = readFileSync(file, "utf8");
  const role = parse(text, file);
  if (format === "claude") return text;
  // A JSON string is also a valid TOML basic string and a valid YAML double-quoted one.
  const quoted = JSON.stringify;
  if (format === "codex") {
    return [
      `name = ${quoted(role.name)}`,
      `description = ${quoted(role.description)}`,
      `developer_instructions = ${quoted(role.body)}`,
      "",
    ].join("\n");
  }
  const deny = ["permissions:", "  - action: edit", '    resource: "*"', "    effect: deny"];
  return [
    "---",
    `description: ${quoted(role.description)}`,
    "mode: subagent",
    ...(role.readOnly ? deny : []),
    "---",
    "",
    role.body,
    "",
  ].join("\n");
}

const digest = (text: string) => createHash("sha256").update(text).digest("hex");

function readStamp(directory: string): Record<string, string> {
  try {
    return JSON.parse(readFileSync(join(directory, STAMP), "utf8"));
  } catch {
    return {};
  }
}

function writeStamp(directory: string, stamp: Record<string, string>): void {
  const path = join(directory, STAMP);
  if (Object.keys(stamp).length === 0) rmSync(path, { force: true });
  else writeFileSync(path, `${JSON.stringify(stamp, null, 1)}\n`);
}

export function researcherState(directory: string, file: string, content: string): State {
  const target = join(directory, file);
  const found = lstatSync(target, { throwIfNoEntry: false });
  if (!found) return "missing";
  if (!found.isFile()) return "foreign";
  const stamp = readStamp(directory);
  if (!Object.hasOwn(stamp, file)) return "foreign";
  const actual = digest(readFileSync(target, "utf8"));
  if (actual !== stamp[file]) return "modified";
  return actual === digest(content) ? "current" : "outdated";
}

export function installResearcher(directory: string, file: string, content: string): void {
  const target = join(directory, file);
  mkdirSync(directory, { recursive: true });
  // Writing through a link would change the file it points to.
  rmSync(target, { force: true });
  writeFileSync(target, content);
  writeStamp(directory, { ...readStamp(directory), [file]: digest(content) });
}

export function removeResearcher(directory: string, file: string): void {
  rmSync(join(directory, file), { force: true });
  const { [file]: _, ...rest } = readStamp(directory);
  writeStamp(directory, rest);
}
