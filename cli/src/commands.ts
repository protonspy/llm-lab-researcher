import { join } from "node:path";
import { AGENTS, type AgentName, type Environment, loadServers, type Scope } from "./agents.ts";
import {
  installSkill,
  isProtected,
  packagedSkills,
  removeSkill,
  type State,
  skillState,
} from "./skills.ts";
import {
  installResearcher,
  packagedResearchers,
  removeResearcher,
  render,
  researcherState,
} from "./team.ts";

export interface Options {
  agents: AgentName[];
  scope: Scope;
  /** Skills and research agents to act on. Empty means all of them. */
  names: string[];
  mcp: boolean;
  force: boolean;
}

export interface Outcome {
  lines: string[];
  ok: boolean;
}

/** One packaged thing in one directory, whatever its kind. */
interface Item {
  name: string;
  state: State;
  install: () => void;
  remove: () => void;
}

interface Group {
  title: string;
  items: Item[];
}

/** Everything to act on, by directory. Agents that share a directory are handled once. */
function groups(env: Environment, options: Options): Group[] {
  const skills = packagedSkills(env.kit);
  const researchers = packagedResearchers(env.kit);
  const available = [...skills, ...researchers];
  const unknown = options.names.filter((name) => !available.includes(name));
  if (unknown.length > 0) {
    throw new Error(
      `unknown skill or agent: ${unknown.join(", ")} (available: ${available.join(", ")})`,
    );
  }
  const chosen = (name: string) => options.names.length === 0 || options.names.includes(name);
  const base = options.scope === "user" ? env.home : env.project;

  const roots = new Map<string, string>();
  for (const name of options.agents) {
    const root = join(base, AGENTS[name].skills);
    const labels = roots.get(root);
    roots.set(root, labels ? `${labels} and ${AGENTS[name].label}` : AGENTS[name].label);
  }
  const found: Group[] = [...roots].map(([root, label]) => ({
    title: `${label}: ${root}`,
    items: skills.filter(chosen).map((name) => {
      const source = join(env.kit, "skills", name);
      const target = join(root, name);
      return {
        name,
        state: skillState(source, target),
        install: () => installSkill(source, target),
        remove: () => removeSkill(target),
      };
    }),
  }));
  for (const agent of options.agents) {
    const { label, team } = AGENTS[agent];
    const root = join(base, team[options.scope]);
    const items = researchers.filter(chosen).map((name) => {
      const file = name + team.extension;
      const content = render(env.kit, name, agent);
      return {
        name,
        state: researcherState(root, file, content),
        install: () => installResearcher(root, file, content),
        remove: () => removeResearcher(root, file),
      };
    });
    found.push({ title: `${label} agents: ${root}`, items });
  }
  return found.filter(({ items }) => items.length > 0);
}

export function install(env: Environment, options: Options, onlyExisting = false): Outcome {
  const lines: string[] = [];
  let ok = true;
  for (const { title, items } of groups(env, options)) {
    lines.push(title);
    for (const { name, state, install } of items) {
      if (state === "missing" && onlyExisting) continue;
      if (state === "current") {
        lines.push(`  ${name}: up to date`);
      } else if (isProtected(state) && !options.force) {
        ok = false;
        const reason = state === "modified" ? "was edited here" : "was not installed by llm-lab";
        lines.push(`  ${name}: kept, it ${reason}; --force replaces it`);
      } else {
        install();
        lines.push(`  ${name}: ${state === "missing" ? "installed" : "replaced"}`);
      }
    }
  }
  if (options.mcp) ok = connect(env, options, lines) && ok;
  return { lines, ok };
}

function connect(env: Environment, options: Options, lines: string[]): boolean {
  let ok = true;
  for (const [server, { url }] of Object.entries(loadServers(env.kit))) {
    for (const name of options.agents) {
      const agent = AGENTS[name];
      const say = (text: string) => lines.push(`MCP ${server} in ${agent.label}: ${text}`);
      if (!env.hasCommand(name)) {
        ok = false;
        say(`skipped, the ${name} command is not on PATH`);
        continue;
      }
      if (agent.isConfigured(env, server)) {
        say("already configured");
        continue;
      }
      const args = agent.add(server, url, options.scope);
      if (typeof args === "string") {
        say(`skipped. ${args}`);
        continue;
      }
      const result = env.run(name, args);
      ok &&= result.ok;
      say(result.ok ? "connected; sign in when the agent asks" : `failed. ${result.output.trim()}`);
    }
  }
  return ok;
}

/** Remove skills and agents. MCP servers go only with `mcp`: other tools may rely on them. */
export function uninstall(env: Environment, options: Options): Outcome {
  const lines: string[] = [];
  let ok = true;
  for (const { title, items } of groups(env, options)) {
    lines.push(title);
    for (const { name, state, remove } of items) {
      if (state === "missing") continue;
      if (isProtected(state) && !options.force) {
        ok = false;
        lines.push(`  ${name}: kept, it is ${state}; --force deletes it`);
      } else {
        remove();
        lines.push(`  ${name}: removed`);
      }
    }
  }
  if (!options.mcp) return { lines, ok };
  for (const server of Object.keys(loadServers(env.kit))) {
    for (const name of options.agents) {
      const agent = AGENTS[name];
      if (!env.hasCommand(name) || !agent.isConfigured(env, server)) continue;
      const args = agent.remove(server, options.scope);
      const result = typeof args === "string" ? { ok: false, output: args } : env.run(name, args);
      ok &&= result.ok;
      const text = result.ok ? "removed" : `not removed. ${result.output.trim()}`;
      lines.push(`MCP ${server} in ${agent.label}: ${text}`);
    }
  }
  return { lines, ok };
}

/** Report every skill, agent and server. Not ok when something needs attention. */
export function status(env: Environment, options: Options): Outcome {
  const lines: string[] = [];
  let ok = true;
  for (const { title, items } of groups(env, options)) {
    lines.push(title);
    for (const { name, state } of items) {
      ok &&= state === "current";
      lines.push(`  ${name}: ${state}`);
    }
  }
  for (const server of Object.keys(loadServers(env.kit))) {
    for (const name of options.agents) {
      const configured = env.hasCommand(name) && AGENTS[name].isConfigured(env, server);
      ok &&= configured;
      const text = configured ? "configured" : "not configured";
      lines.push(`MCP ${server} in ${AGENTS[name].label}: ${text}`);
    }
  }
  const uv = env.hasCommand("uv");
  lines.push(
    `uv: ${uv ? "found" : "missing, the research engine needs it (https://docs.astral.sh/uv)"}`,
  );
  return { lines, ok: ok && uv };
}
