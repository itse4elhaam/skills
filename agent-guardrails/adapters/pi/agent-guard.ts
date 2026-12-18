// pi adapter for agent-guard: refuses high-blast-radius shell commands before they run.
// The rules live in agent-guardrails/rules.json; this file only forwards the bash command.
// Exit 2 from agent-guard blocks (its stderr is the reason); anything else allows (fail open).
import { spawnSync } from "child_process";
import { homedir } from "os";
import { join } from "path";

const GUARD = join(homedir(), ".local/bin/agent-guard");

export default function (pi: any) {
  pi.on("tool_call", async (event: any, ctx: any) => {
    if (event.toolName !== "bash") return;
    const command = event.input?.command;
    if (typeof command !== "string" || !command.trim()) return;
    const res = spawnSync(GUARD, ["hook", "--host", "pi"], {
      input: JSON.stringify({ tool_name: "bash", cwd: ctx?.cwd ?? process.cwd(), tool_input: { command } }),
      encoding: "utf8",
      timeout: 10_000,
    });
    if (res.status === 2) return { block: true, reason: res.stderr || "blocked by agent-guard" };
  });
}
