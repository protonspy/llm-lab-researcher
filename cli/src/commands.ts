import { join } from "node:path";
import { AGENTS, type AgentName, type Environment, loadServers, type Scope } from "./agents.ts";
import { installSkill, isProtected, packagedSkills, removeSkill, skillState } from "./skills.ts";

export interface Options {
  agents: AgentName[];
  scope: Scope;
  /** Empty means every packaged skill. */
  skills: string[];
  mcp: boolean;
  force: boolean;
}

export interface Outcome {
  lines: string[];
  ok: boolean;
}

function chosenSkills(env: Environment, options: Options): string[] {
  const available = packagedSkills(env.kit);
  const unknown = options.skills.filter((name) => !available.includes(name));
  if (unknown.length > 0) {
    throw new Error(`unknown skill: ${unknown.join(", ")} (available: ${available.join(", ")})`);
  }
  return options.skills.length > 0 ? options.skills : available;
}

/** Skill directories to act on. Agents that share a directory are handled once. */
function skillRoots(env: Environment, options: Options): Map<string, string> {
  const base = options.scope === "user" ? env.home : env.project;
  const roots = new Map<string, string>();
  for (const name of options.agents) {
    const root = join(base, AGENTS[name].skills);
    const labels = roots.get(root);
    roots.set(root, labels ? `${labels} and ${AGENTS[name].label}` : AGENTS[name].label);
  }
  return roots;
}

export function install(env: Environment, options: Options, onlyExisting = false): Outcome {
  const lines: string[] = [];
  let ok = true;
  const skills = chosenSkills(env, options);
  for (const [root, label] of skillRoots(env, options)) {
    lines.push(`${label}: ${root}`);
    for (const skill of skills) {
      const source = join(env.kit, "skills", skill);
      const target = join(root, skill);
      const state = skillState(source, target);
      if (state === "missing" && onlyExisting) continue;
      if (state === "current") {
        lines.push(`  ${skill}: up to date`);
      } else if (isProtected(state) && !options.force) {
        ok = false;
        const reason = state === "modified" ? "was edited here" : "was not installed by llm-lab";
        lines.push(`  ${skill}: kept, it ${reason}; --force replaces it`);
      } else {
        installSkill(source, target);
        lines.push(`  ${skill}: ${state === "missing" ? "installed" : "replaced"}`);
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

/** Remove skills. MCP servers go only with `mcp`, because other tools may rely on them. */
export function uninstall(env: Environment, options: Options): Outcome {
  const lines: string[] = [];
  let ok = true;
  const skills = chosenSkills(env, options);
  for (const [root, label] of skillRoots(env, options)) {
    lines.push(`${label}: ${root}`);
    for (const skill of skills) {
      const target = join(root, skill);
      const state = skillState(join(env.kit, "skills", skill), target);
      if (state === "missing") continue;
      if (isProtected(state) && !options.force) {
        ok = false;
        lines.push(`  ${skill}: kept, it is ${state}; --force deletes it`);
      } else {
        removeSkill(target);
        lines.push(`  ${skill}: removed`);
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

/** Report every skill and server. Not ok when something needs attention. */
export function status(env: Environment, options: Options): Outcome {
  const lines: string[] = [];
  let ok = true;
  for (const [root, label] of skillRoots(env, options)) {
    lines.push(`${label}: ${root}`);
    for (const skill of chosenSkills(env, options)) {
      const state = skillState(join(env.kit, "skills", skill), join(root, skill));
      ok &&= state === "current";
      lines.push(`  ${skill}: ${state}`);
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
