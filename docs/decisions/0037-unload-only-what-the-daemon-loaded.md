---
description: The daemon unloads the wording model when no session is open or it exits only if the model wasn't already loaded when the daemon first loaded it.
status: accepted
---

# ADR-0037: Unload only a model the daemon loaded

## Context

ADR-0003 has the daemon unload the wording model with `keep_alive: 0` once no session is open or it exits, so nothing stays resident after Claude Code stops being used. That's right when the daemon loaded the model. When the user already had the same model loaded for their own work, in `ollama run` or another client, the daemon's unload took it away from them, and their next request paid a load.

## Decision

- **Before its first load of a model, the daemon reads `/api/ps`.** If the model is already loaded, the daemon didn't load it, and it leaves it loaded when it would otherwise unload it. It still sends its keep-warm pings, which only refresh the expiry and keep the 2048 context.
- **If `/api/ps` can't be read, the daemon assumes it loaded the model,** as before, so a model it loaded is never left resident by mistake.
- **The answer is kept per model until the daemon would unload it.** A session that opens later starts the check again. A failed unload keeps the model counted as the daemon's, so the next one retries.

## Consequences

- A model the user had loaded stays loaded after the daemon is done with it, until Ollama's own `keep_alive` runs out: at most an hour after the daemon's last ping.
- If the user's copy goes away while the daemon is keeping the model warm (`ollama stop`, or Ollama evicting it), the daemon's next ping loads it again, and it still counts as the user's, so the daemon leaves it loaded when it's done. Ollama unloads it within the hour.
- A daemon that crashed without unloading leaves its model loaded, and the next daemon sees it as someone else's. Ollama unloads it within the hour.
