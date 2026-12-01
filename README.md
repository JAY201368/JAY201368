<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/rack-00-mainframe-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/rack-00-mainframe-light.webp">
  <img width="834" src="assets/rack-00-mainframe-dark.webp" alt="JAY — Undergraduate, Software Institute, Nanjing University. Focus in descending priority: 01 Agent Systems Engineering, 02 Agent Workflows &amp; Skills, 03 Full-Stack Web Apps, 04 Photography Tools.">
</picture>
</p>

<p align="center">
<a href="https://github.com/JAY201368/CodingAgentNeo"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/slot-01-coding-agent-neo-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/slot-01-coding-agent-neo-light.webp">
  <img width="414" src="assets/slot-01-coding-agent-neo-dark.webp" alt="Slot 01 — CodingAgentNeo. Local coding agent runtime built from scratch. Zero frameworks, permission walls &amp; linear resume.">
</picture></a>
<a href="https://github.com/JAY201368/codex-castor"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/slot-02-codex-castor-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/slot-02-codex-castor-light.webp">
  <img width="414" src="assets/slot-02-codex-castor-dark.webp" alt="Slot 02 — codex-castor. Zero-dependency async MCP bridge &amp; orchestrator. Zero polling, Git worktree isolation &amp; telemetry.">
</picture></a>
</p>

<p align="center">
<a href="https://github.com/JAY201368/maestro"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/slot-03-maestro-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/slot-03-maestro-light.webp">
  <img width="274" src="assets/slot-03-maestro-dark.webp" alt="Slot 03 — maestro. Requirement-driven Codex skill with durable contracts, tiered subagents &amp; stage gates.">
</picture></a>
<a href="https://github.com/JAY201368/HikariDaily"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/slot-04-hikari-daily-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/slot-04-hikari-daily-light.webp">
  <img width="274" src="assets/slot-04-hikari-daily-dark.webp" alt="Slot 04 — HikariDaily. Photography weather daily with folding broadsheet, 24h dial and Smyth-sewn field planner.">
</picture></a>
<a href="https://github.com/JAY201368/zf2lumix"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/slot-05-zf2lumix-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/slot-05-zf2lumix-light.webp">
  <img width="274" src="assets/slot-05-zf2lumix-dark.webp" alt="Slot 05 — zf2lumix. Offline Nikon Zf to S5M2 RW2 desktop converter with knob, dot-matrix LCD &amp; paper ledger.">
</picture></a>
</p>

<p align="center">
<sub><code>LIVE SURFACES</code> · <a href="https://jay201368.github.io/codex-castor/">codex-castor Guide ↗</a> · <a href="https://jay201368.github.io/maestro/">maestro Guide ↗</a> · <a href="https://hikari.jay2312.top/">HikariDaily Demo ↗</a> · <a href="https://jay201368.github.io/zf2lumix/">zf2lumix Guide ↗</a></sub>
</p>

<details>
<summary><strong>Architecture Notes</strong> — boundaries, mechanisms &amp; interface craft</summary>

| System | Domain | Core Boundary &amp; Mechanism | Interface Craft |
| --- | --- | --- | --- |
| CodingAgentNeo | Agent Systems | The session store appends numbered events to JSONL. On resume it distinguishes an incomplete final record from corruption earlier in the log. | The Vue timeline groups tool calls into cards and brings permission requests into a dedicated approval dialog. |
| codex-castor | Systems &amp; Workflow | The MCP server can fork a Git worktree at a chosen commit for a Codex task. Each review round keeps its own event log. | The monitor puts the worker's model, reasoning effort and elapsed time beside its live activity. |
| maestro | Skills | The workflow validator walks task dependencies to detect cycles and flags completed tasks whose prerequisites are still open. | Acceptance items sit beside the work they govern, so a reviewer can trace a stage decision back to its contract. |
| HikariDaily | Web | Account planner edits carry an operation ID and a notebook revision. A saved receipt lets the server recognize a retried edit. | A folding weather sheet opens onto a 24-hour dial. The field planner gives the photographer a place to record a shooting plan. |
| zf2lumix | Photo | The converter maps the Nikon mosaic into S5M2 geometry, encodes RW2 stripes, then decodes the file to check its samples and crop before saving. | A filmstrip keeps the batch in view while a rotary control selects the conversion profile and a paper ledger records the run. |

</details>

<details>
<summary><strong>Engineering &amp; Design Stance</strong> — four operating principles</summary>

- **Architecture &amp; Boundaries** — Give each boundary a contract. Write down what crosses it, who owns the state, and how work resumes after an interruption.
- **User Experience** — Keep the next action in view. Let the person doing the work open the trace when a decision needs explaining.
- **Editorial Precision** — Use the same name for an operation on its control, in the log, and in the guide.
- **Tactile Interface Craft** — Give a dial distinct stops and a display a readable resting state. Each visual cue should tell the operator something about the instrument.

Static profile generated deterministically from `profile.toml` and the static hardware shells in `hardware/` — zero external runtime dependencies.

</details>
