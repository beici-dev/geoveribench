# GeoVeriBench agent skill

`geoveribench/SKILL.md` is an OpenCode-compatible agent skill (Markdown frontmatter plus
instructions). It is **instructions only**: it adds no runtime code and assumes the
GeoVeriBench stdio MCP server is already registered and reachable.

## Install

1. Install the package in editable mode from the repository root (Python 3.10+):

   ```bash
   python -m pip install -e .
   ```

2. Register the stdio MCP server in your OpenCode config (adapt paths to your machine).
   The `cwd` matters because the `leaderboard` tool reads `results/leaderboard.json`
   relative to the server's working directory:

   ```json
   {
     "mcp": {
       "servers": {
         "geoveribench": {
           "type": "local",
           "command": ["python", "-m", "geoveribench.mcp_server"],
           "cwd": "/absolute/path/to/geoveribench"
         }
       }
     }
   }
   ```

   Any MCP client that can launch a stdio command works too; the server speaks JSON-RPC
   2.0 over stdin/stdout (`initialize`, `tools/list`, `tools/call`).

3. Copy the skill folder into your OpenCode skills directory:

   ```powershell
   # Windows
   Copy-Item -Recurse -Force "integrations\agent-skill\geoveribench" "$env:USERPROFILE\.config\opencode\skills\geoveribench"
   ```

   ```bash
   # Linux / macOS
   cp -R integrations/agent-skill/geoveribench ~/.config/opencode/skills/geoveribench
   ```

4. Start a new session (or reload plugins) so the skill is discovered.

## What the skill changes

- It tells the agent to call `list_tasks`, `get_task`, `grade_answer`, and `leaderboard`
  in a fixed order, report returned scores verbatim, and avoid using `grade_answer` as an
  iterative oracle during model evaluation. Expected values are hidden by default; the optional
  `debug=true` flag re-exposes per-check `expected`/`got` fields for local debugging only.
- It tells the agent to cite committed baseline decimals and keep the single-run snapshot
  and zero-scored error caveats.
- For number-provenance checks on benchmark prose it points to the optional claimforge
  integration in [`../claimforge/`](../claimforge/README.md).

It does **not** start model evaluation runs by itself, does not add reference answers to
task prompts, and does not claim that claimforge has an MCP server (claimforge v1.3.0 ships a
CLI and an OpenCode plugin; GeoVeriBench ships the stdio MCP server).
