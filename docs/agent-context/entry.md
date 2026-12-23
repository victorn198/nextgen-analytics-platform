# Working on NextGen

Use the [workspace map](../../CONTEXT.md) to choose the smallest contract that covers the change. Review the [agent security rules](../AI_AGENT_SECURITY.md) before editing, and follow the [setup guide](../../SETUP_GUIDE.md) if the required services are not running. Do not infer a successful build, test or deployment from the existence of source files.

The root agent instructions are [intentionally local](../../.gitignore); this tracked entry gives a fresh clone a starting point without publishing anyone’s local instructions.

When replacing a framework, data source or entry point, update the affected map and working contract in the same change. Link to the new source of truth and replace the old acceptance check. A new stack should not leave a fresh clone following a retired path.

**When changing metrics or the release path:** follow the [source-to-release verification skill](verify-metric-release/SKILL.md). Portfolio quality now rejects drift before Pages can publish; its proof is an aggregate artifact, not the public website.
