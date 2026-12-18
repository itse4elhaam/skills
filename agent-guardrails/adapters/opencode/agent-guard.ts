// OpenCode adapter for agent-guard: refuses high-blast-radius shell commands before they run.
// The rules live in agent-guardrails/rules.json; this file only forwards the bash command.
// Exit 2 from agent-guard blocks (its stderr is the reason); anything else allows (fail open).
import { spawnSync } from "child_process"
import { homedir } from "os"
import { join } from "path"

const GUARD = join(homedir(), ".local/bin/agent-guard")

export const AgentGuard = async ({ directory }: { directory?: string }) => ({
  "tool.execute.before": async (input: { tool: string }, output: { args: Record<string, unknown> }) => {
    if (input.tool !== "bash") return
    const command = output.args?.command
    if (typeof command !== "string" || !command.trim()) return
    const cwd = typeof output.args?.workdir === "string" ? (output.args.workdir as string) : directory ?? process.cwd()
    const res = spawnSync(GUARD, ["hook", "--host", "opencode"], {
      input: JSON.stringify({ tool_name: "bash", cwd, tool_input: { command } }),
      encoding: "utf8",
      timeout: 10_000,
    })
    if (res.status === 2) throw new Error(res.stderr || "blocked by agent-guard")
  },
})
