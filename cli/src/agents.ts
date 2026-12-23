import { accessSync, constants, readFileSync } from "node:fs";
import { delimiter, join } from "node:path";

export type Scope = "user" | "project";
export type AgentName = "claude" | "codex" | "opencode";

export interface Server {
  url: string;
  description: string;
}

/** Where things live and how to reach the outside world. Tests replace all of it. */
export interface Environment {
  home: string;
  project: string;
  /** Directory holding the packaged `skills/`, `agents/` and `mcp/`. */
  kit: string;
  run: (command: string, args: string[]) => { ok: boolean; output: string };
  hasCommand: (command: string) => boolean;
}

export interface Agent {
  label: string;
  /** Skill directory relative to the home or project directory. */
  skills: string;
  /** Where research agents go in each scope, and the extension their files need. */
  team: Record<Scope, string> & { extension: string };
  isConfigured: (env: Environment, server: string) => boolean;
  /** Arguments that add a server, or a reason why this scope cannot. */
  add: (server: string, url: string, scope: Scope) => string[] | string;
  remove: (server: string, scope: Scope) => string[] | string;
}

const CODEX_IS_PER_USER = "Codex keeps MCP servers per user; run again with --scope user";

/**
 * MCP settings are changed through each agent's own command, never by editing its files: the
 * formats differ, change between versions, and hold settings that are not ours.
 */
export const AGENTS: Record<AgentName, Agent> = {
  claude: {
    label: "Claude Code",
    skills: ".claude/skills",
    team: { user: ".claude/agents", project: ".claude/agents", extension: ".md" },
    isConfigured: (env, server) => env.run("claude", ["mcp", "get", server]).ok,
    add: (server, url, scope) => [
      ...["mcp", "add", "--transport", "http", "--scope", scope],
      ...[server, url],
    ],
    remove: (server, scope) => ["mcp", "remove", server, "--scope", scope],
  },
  codex: {
    label: "Codex",
    skills: ".agents/skills",
    team: { user: ".codex/agents", project: ".codex/agents", extension: ".toml" },
    isConfigured: (env, server) => env.run("codex", ["mcp", "get", server]).ok,
    add: (server, url, scope) =>
      scope === "user" ? ["mcp", "add", server, "--url", url] : CODEX_IS_PER_USER,
    remove: (server, scope) => (scope === "user" ? ["mcp", "remove", server] : CODEX_IS_PER_USER),
  },
  opencode: {
    label: "opencode",
    // opencode also reads .agents/skills, so it shares one copy with Codex.
    skills: ".agents/skills",
    team: { user: ".config/opencode/agents", project: ".opencode/agents", extension: ".md" },
    isConfigured: (env, server) => {
      const { ok, output } = env.run("opencode", ["mcp", "list"]);
      return ok && new RegExp(`(^|[^\\w-])${server}([^\\w-]|$)`, "m").test(output);
    },
    add: (server, url, scope) => [
      ...["mcp", "add", server, "--url", url],
      ...(scope === "user" ? ["--global"] : []),
    ],
    remove: (server) => `opencode has no remove command; delete "${server}" from its config file`,
  },
};

export const AGENT_NAMES = Object.keys(AGENTS) as AgentName[];

/** The MCP servers the kit connects to. Values reach a shell on Windows, so they are checked. */
export function loadServers(kit: string): Record<string, Server> {
  const servers = JSON.parse(readFileSync(join(kit, "mcp", "servers.json"), "utf8"));
  for (const [name, server] of Object.entries<Server>(servers)) {
    if (!/^[a-z0-9-]+$/.test(name) || !/^https:\/\/[\w.-]+(\/[\w./-]*)?$/.test(server.url)) {
      throw new Error(`mcp/servers.json: "${name}" has an invalid name or URL`);
    }
  }
  return servers;
}

/** Whether a command is on PATH, without running it. */
export function onPath(command: string, env: NodeJS.ProcessEnv = process.env): boolean {
  const windows = process.platform === "win32";
  const extensions = windows ? (env.PATHEXT ?? ".EXE;.CMD").split(";") : [""];
  return (env.PATH ?? env.Path ?? "").split(delimiter).some((directory) =>
    extensions.some((extension) => {
      try {
        accessSync(join(directory, command + extension), constants.X_OK);
        return directory !== "";
      } catch {
        return false;
      }
    }),
  );
}
