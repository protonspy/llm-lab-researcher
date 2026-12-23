#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { homedir } from "node:os";
import { fileURLToPath } from "node:url";
import { onPath } from "./agents.ts";
import { main } from "./cli.ts";

/** Run an agent's own command line. */
function run(command: string, args: string[]) {
  // On Windows these commands are often .cmd shims, which only a shell can start. Every argument
  // is a constant or was checked by loadServers, so there is nothing to quote.
  const result =
    process.platform === "win32"
      ? spawnSync([command, ...args].join(" "), { shell: true, encoding: "utf8" })
      : spawnSync(command, args, { encoding: "utf8" });
  const output = `${result.stdout ?? ""}${result.stderr ?? ""}${result.error?.message ?? ""}`;
  return { ok: result.status === 0, output };
}

const kit = fileURLToPath(new URL("..", import.meta.url));
const env = { home: homedir(), project: process.cwd(), kit, run, hasCommand: onPath };
process.exitCode = main(process.argv.slice(2), env, (text) => process.stdout.write(text));
