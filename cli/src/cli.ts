import { parseArgs } from "node:util";
import { AGENT_NAMES, type AgentName, type Environment, type Scope } from "./agents.ts";
import { install, type Options, status, uninstall } from "./commands.ts";

const HELP = `llm-lab: install and manage the research skills, the research agents and their MCP connection

Usage
  llm-lab install   [name...]   copy skills and agents in and connect the MCP server
  llm-lab update    [name...]   refresh what is already installed
  llm-lab uninstall [name...]   remove them; add --mcp to disconnect the server too
  llm-lab status                show what is installed, outdated or edited

Options
  --agent <name>   claude, codex or opencode; repeat for several (default: those on PATH)
  --scope <scope>  user (default) or project, meaning the current directory
  --no-mcp         install: leave MCP settings alone
  --mcp            uninstall: also remove the MCP server
  --force          replace or delete copies that were edited or came from elsewhere
  -h, --help
`;

export function main(argv: string[], env: Environment, print: (text: string) => void): number {
  try {
    const { values, positionals } = parseArgs({
      args: argv,
      allowPositionals: true,
      allowNegative: true,
      options: {
        agent: { type: "string", multiple: true },
        scope: { type: "string", default: "user" },
        mcp: { type: "boolean" },
        force: { type: "boolean", default: false },
        help: { type: "boolean", short: "h", default: false },
      },
    });
    const [command, ...names] = positionals;
    if (values.help || !command) {
      print(HELP);
      return values.help ? 0 : 1;
    }
    if (values.scope !== "user" && values.scope !== "project") {
      throw new Error(`--scope must be user or project, not "${values.scope}"`);
    }
    const agents = [...new Set(values.agent ?? AGENT_NAMES.filter((name) => env.hasCommand(name)))];
    const unknown = agents.filter((name) => !AGENT_NAMES.includes(name as AgentName));
    if (unknown.length > 0) throw new Error(`unknown agent: ${unknown.join(", ")}`);
    if (agents.length === 0) throw new Error("no agent found on PATH; name one with --agent");

    const options: Options = {
      agents: agents as AgentName[],
      scope: values.scope satisfies Scope,
      names,
      mcp: values.mcp ?? command === "install",
      force: values.force,
    };
    const commands: Record<string, () => { lines: string[]; ok: boolean }> = {
      install: () => install(env, options),
      update: () => install(env, options, true),
      uninstall: () => uninstall(env, options),
      status: () => status(env, options),
    };
    const action = Object.hasOwn(commands, command) ? commands[command] : undefined;
    if (!action) throw new Error(`unknown command: ${command}; see llm-lab --help`);
    const { lines, ok } = action();
    print(`${lines.join("\n")}\n`);
    return ok ? 0 : 1;
  } catch (error) {
    print(`error: ${error instanceof Error ? error.message : error}\n`);
    return 1;
  }
}
