import assert from "node:assert/strict";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, join, resolve } from "node:path";
import { afterEach, beforeEach, test } from "node:test";
import { type Environment, loadServers, onPath } from "../src/agents.ts";
import { main } from "../src/cli.ts";
import { packagedSkills } from "../src/skills.ts";
import { packagedResearchers, render } from "../src/team.ts";

let root: string;
let env: Environment;
let calls: string[];
let configured: Set<string>;
let commands: Set<string>;

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), "llm-lab-"));
  calls = [];
  configured = new Set();
  commands = new Set(["claude", "codex", "opencode", "uv"]);
  env = {
    home: join(root, "home"),
    project: join(root, "project"),
    kit: join(root, "kit"),
    hasCommand: (command, ...rest: unknown[]) => {
      assert.equal(rest.length, 0, "onPath takes an optional second argument");
      return commands.has(command);
    },
    run: (command, args) => {
      if (args[1] === "get") return { ok: configured.has(command), output: "" };
      if (args[1] === "list") {
        return { ok: true, output: configured.has(command) ? "* alphaxiv connected" : "none" };
      }
      calls.push([command, ...args].join(" "));
      if (args[1] === "add") configured.add(command);
      else configured.delete(command);
      return { ok: true, output: "" };
    },
  };
  for (const name of ["alpha", "beta"]) packageSkill(name, "v1");
  mkdirSync(join(env.kit, "mcp"));
  writeServers({ alphaxiv: { url: "https://api.alphaxiv.org/mcp/v1", description: "papers" } });
});

afterEach(() => rmSync(root, { recursive: true, force: true }));

function packageSkill(name: string, text: string) {
  mkdirSync(join(env.kit, "skills", name, "references"), { recursive: true });
  writeFileSync(join(env.kit, "skills", name, "SKILL.md"), text);
  writeFileSync(join(env.kit, "skills", name, "references", "more.md"), "more");
}

function writeServers(servers: object) {
  writeFileSync(join(env.kit, "mcp", "servers.json"), JSON.stringify(servers));
}

function lab(...argv: string[]) {
  let output = "";
  const code = main(argv, env, (text) => {
    output += text;
  });
  return { code, output };
}

const claudeSkill = (name: string) => join(env.home, ".claude", "skills", name, "SKILL.md");
const sharedSkill = (name: string) => join(env.home, ".agents", "skills", name, "SKILL.md");

test("install copies every skill once per directory and connects each agent", () => {
  const { code, output } = lab("install");
  assert.equal(code, 0, output);
  assert.equal(readFileSync(claudeSkill("alpha"), "utf8"), "v1");
  assert.equal(readFileSync(sharedSkill("beta"), "utf8"), "v1");
  assert.ok(existsSync(join(env.home, ".claude/skills/alpha/references/more.md")));
  assert.match(output, /Codex and opencode: /);
  const url = "https://api.alphaxiv.org/mcp/v1";
  assert.deepEqual(calls, [
    `claude mcp add --transport http --scope user alphaxiv ${url}`,
    `codex mcp add alphaxiv --url ${url}`,
    `opencode mcp add alphaxiv --url ${url} --global`,
  ]);
});

test("a second install changes nothing", () => {
  lab("install");
  calls = [];
  const { code, output } = lab("install");
  assert.equal(code, 0);
  assert.deepEqual(calls, []);
  assert.match(output, /alpha: up to date/);
  assert.match(output, /already configured/);
});

test("project scope stays inside the project", () => {
  const { code, output } = lab("install", "alpha", "--scope", "project");
  assert.equal(code, 0);
  assert.ok(existsSync(join(env.project, ".claude/skills/alpha/SKILL.md")));
  assert.ok(!existsSync(join(env.project, ".claude/skills/beta")));
  assert.ok(!existsSync(env.home));
  assert.ok(!calls.some((call) => call.startsWith("codex")));
  assert.match(output, /Codex keeps MCP servers per user/);
});

test("--no-mcp and --agent narrow the install", () => {
  assert.equal(lab("install", "--no-mcp", "--agent", "claude").code, 0);
  assert.deepEqual(calls, []);
  assert.ok(!existsSync(join(env.home, ".agents")));
});

test("update refreshes untouched copies and never adds a skill", () => {
  lab("install", "alpha", "--agent", "claude");
  packageSkill("alpha", "v2");
  packageSkill("beta", "v2");
  assert.match(lab("status", "--agent", "claude").output, /alpha: outdated/);
  const { code, output } = lab("update", "--agent", "claude");
  assert.equal(code, 0, output);
  assert.equal(readFileSync(claudeSkill("alpha"), "utf8"), "v2");
  assert.ok(!existsSync(claudeSkill("beta")));
});

test("an edited skill survives install, update and uninstall unless forced", () => {
  lab("install", "--agent", "claude");
  writeFileSync(claudeSkill("alpha"), "mine");
  for (const command of ["install", "update", "uninstall"]) {
    const { code, output } = lab(command, "alpha", "--agent", "claude");
    assert.equal(code, 1, command);
    assert.match(output, /alpha: kept/);
    assert.equal(readFileSync(claudeSkill("alpha"), "utf8"), "mine");
  }
  assert.equal(lab("install", "alpha", "--agent", "claude", "--force").code, 0);
  assert.equal(readFileSync(claudeSkill("alpha"), "utf8"), "v1");
});

test("a skill from elsewhere is left alone", () => {
  mkdirSync(join(env.home, ".claude/skills/alpha"), { recursive: true });
  writeFileSync(claudeSkill("alpha"), "someone else's");
  const { code, output } = lab("install", "--agent", "claude");
  assert.equal(code, 1);
  assert.match(output, /was not installed by llm-lab/);
  assert.equal(readFileSync(claudeSkill("alpha"), "utf8"), "someone else's");
  assert.ok(existsSync(claudeSkill("beta")));
});

test("forcing over a linked skill never touches what the link points to", () => {
  const original = join(root, "original");
  mkdirSync(original);
  writeFileSync(join(original, "SKILL.md"), "linked");
  mkdirSync(join(env.home, ".claude/skills"), { recursive: true });
  symlinkSync(original, join(env.home, ".claude/skills/alpha"), "junction");
  assert.equal(lab("install", "alpha", "--agent", "claude").code, 1);
  assert.equal(lab("install", "alpha", "--agent", "claude", "--force").code, 0);
  assert.equal(readFileSync(join(original, "SKILL.md"), "utf8"), "linked");
  assert.equal(readFileSync(claudeSkill("alpha"), "utf8"), "v1");
});

const ROLE = `---
name: critic
description: Finds the flaw, "politely"
disallowedTools: Edit, Write
---

Look for C:\\temp and "quotes".
`;

function packageResearcher(text: string) {
  mkdirSync(join(env.kit, "agents"), { recursive: true });
  writeFileSync(join(env.kit, "agents", "critic.md"), text);
}

const teamFiles = () => [
  join(env.home, ".claude/agents/critic.md"),
  join(env.home, ".codex/agents/critic.toml"),
  join(env.home, ".config/opencode/agents/critic.md"),
];

test("a research agent reaches every tool in its own format", () => {
  packageResearcher(ROLE);
  const { code, output } = lab("install", "critic");
  assert.equal(code, 0, output);
  const [claude, codex, opencode] = teamFiles().map((path) => readFileSync(path, "utf8"));
  assert.equal(claude, ROLE);
  assert.match(codex ?? "", /^name = "critic"\ndescription = "Finds the flaw, \\"politely\\""\n/);
  assert.match(codex ?? "", /developer_instructions = "Look for C:\\\\temp and \\"quotes\\"\."\n$/);
  assert.match(opencode ?? "", /mode: subagent\npermissions:\n {2}- action: edit/);
  assert.ok(!existsSync(claudeSkill("alpha")));
  assert.equal(lab("status", "critic").code, 0);
});

test("a research agent that may write is not restricted", () => {
  packageResearcher(ROLE.replace("disallowedTools: Edit, Write\n", ""));
  assert.doesNotMatch(render(env.kit, "critic", "opencode"), /permissions/);
});

test("an edited or foreign research agent survives unless forced", () => {
  packageResearcher(ROLE);
  const [target = ""] = teamFiles();
  mkdirSync(join(env.home, ".claude/agents"), { recursive: true });
  writeFileSync(target, "mine");
  assert.match(lab("install", "critic", "--agent", "claude").output, /not installed by llm-lab/);
  assert.equal(readFileSync(target, "utf8"), "mine");
  assert.equal(lab("install", "critic", "--agent", "claude", "--force").code, 0);
  writeFileSync(target, "edited");
  for (const command of ["update", "uninstall"]) {
    assert.equal(lab(command, "critic", "--agent", "claude").code, 1, command);
    assert.equal(readFileSync(target, "utf8"), "edited");
  }
});

test("research agents are updated and removed, leaving others in the directory", () => {
  packageResearcher(ROLE);
  lab("install", "critic", "--agent", "claude");
  const [target = ""] = teamFiles();
  const other = join(env.home, ".claude/agents/other.md");
  writeFileSync(other, "someone else's");
  packageResearcher(`${ROLE}More.\n`);
  assert.match(lab("status", "critic", "--agent", "claude").output, /critic: outdated/);
  assert.equal(lab("update", "critic", "--agent", "claude").code, 0);
  assert.match(readFileSync(target, "utf8"), /More\./);
  assert.equal(lab("uninstall", "critic", "--agent", "claude").code, 0);
  assert.ok(!existsSync(target));
  assert.ok(!existsSync(join(env.home, ".claude/agents/.llm-lab.json")));
  assert.equal(readFileSync(other, "utf8"), "someone else's");
});

test("a research agent without instructions is refused", () => {
  packageResearcher("---\nname: critic\n---\n");
  assert.match(lab("install").output, /needs a name, a description and instructions/);
});

test("uninstall keeps the MCP server unless asked", () => {
  lab("install");
  calls = [];
  assert.equal(lab("uninstall").code, 0);
  assert.ok(!existsSync(claudeSkill("alpha")));
  assert.deepEqual(calls, []);
  const { code, output } = lab("uninstall", "--mcp");
  assert.deepEqual(calls, ["claude mcp remove alphaxiv --scope user", "codex mcp remove alphaxiv"]);
  assert.equal(code, 1);
  assert.match(output, /opencode has no remove command/);
});

test("status is clean only when everything is in place", () => {
  assert.equal(lab("status").code, 1);
  lab("install");
  assert.equal(lab("status").code, 0);
  commands.delete("uv");
  const { code, output } = lab("status");
  assert.equal(code, 1);
  assert.match(output, /uv: missing/);
});

test("a failing agent command is reported", () => {
  env.run = (_, args) => ({ ok: false, output: args[1] === "add" ? "boom" : "" });
  const { code, output } = lab("install", "--agent", "claude");
  assert.equal(code, 1);
  assert.match(output, /failed\. boom/);
});

test("an agent that is not installed is skipped with a reason", () => {
  commands.delete("codex");
  const { code, output } = lab("install", "--agent", "codex");
  assert.equal(code, 1);
  assert.match(output, /the codex command is not on PATH/);
});

test("bad input is refused before anything is written", () => {
  const cases: [string[], RegExp][] = [
    [["install", "../alpha"], /unknown skill or agent: \.\.\/alpha/],
    [["install", "--agent", "vim"], /unknown agent: vim/],
    [["install", "--scope", "global"], /--scope must be/],
    [["toString"], /unknown command: toString/],
    [["install", "--wat"], /Unknown option/],
  ];
  for (const [argv, expected] of cases) {
    const { code, output } = lab(...argv);
    assert.equal(code, 1);
    assert.match(output, expected);
  }
  assert.ok(!existsSync(env.home));
});

test("no agent on PATH is an error that says what to do", () => {
  commands.clear();
  assert.match(lab("install").output, /name one with --agent/);
});

test("help", () => {
  assert.equal(lab("--help").code, 0);
  assert.equal(lab().code, 1);
});

test("server definitions that could reach a shell are rejected", () => {
  for (const url of ["https://a.b/c & calc", "http://a.b", "https://a.b/$(id)"]) {
    writeServers({ alphaxiv: { url, description: "" } });
    assert.throws(() => loadServers(env.kit), /invalid name or URL/);
  }
});

test("onPath finds real commands only", () => {
  assert.ok(onPath("node"));
  assert.ok(!onPath("no-such-command-here"));
  assert.ok(!onPath("node", { PATH: delimiter }));
});

test("the packaged kit is valid", () => {
  const kit = resolve(import.meta.dirname, "../..");
  const skills = packagedSkills(kit);
  assert.ok(skills.length >= 4);
  for (const name of skills) {
    const text = readFileSync(join(kit, "skills", name, "SKILL.md"), "utf8");
    const header = /^---\r?\n([\s\S]*?)\r?\n---\r?\n/.exec(text)?.[1] ?? "";
    assert.equal(/^name: (.+)$/m.exec(header)?.[1], name);
    const description = /^description: (.+)$/m.exec(header)?.[1] ?? "";
    assert.ok(description.length > 0 && description.length <= 1024, name);
  }
  const team = packagedResearchers(kit);
  assert.ok(team.length >= 5);
  for (const name of team) {
    for (const format of ["claude", "codex", "opencode"] as const) {
      assert.ok(render(kit, name, format).length > 500, name);
    }
    const header = readFileSync(join(kit, "agents", `${name}.md`), "utf8").split("---")[1] ?? "";
    assert.equal(/^name: (.+)$/m.exec(header)?.[1], name);
    // Claude Code reads this as YAML, where a colon and a space would start a mapping.
    assert.doesNotMatch(/^description: (.+)$/m.exec(header)?.[1] ?? "", /: |^["'>|]/);
  }
  const committed = JSON.parse(readFileSync(join(kit, ".mcp.json"), "utf8")).mcpServers;
  for (const [name, { url }] of Object.entries(loadServers(kit))) {
    assert.equal(committed[name].url, url);
  }
});
