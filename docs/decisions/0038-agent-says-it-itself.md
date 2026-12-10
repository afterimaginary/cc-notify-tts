---
description: The agent can speak a message of its own with `cc-notify-tts say '<message>'`, a CLI command and daemon request handled like `fire`, gated as its own `say` event with mute and quiet hours on top, spoken as written up to 150 characters with only markdown, code, paths and URLs reduced, and shown to the agent through an example skill in the plugin.
status: accepted
---

# ADR-0038: The agent speaks for itself with `cc-notify-tts say`

## Context

Until now the notifier spoke only when a hook fired: a finished turn, a permission request, a question, a denial or a failure. The agent has no way to reach the user when it judges they need to hear something, such as a milestone or a blocker halfway through a long task, and a user who would rather have the agent decide when to speak can't swap the automatic announcements for that.

Two ways to expose it were compared: a CLI command the agent runs through its Bash tool, taught by a skill, and an MCP server with a `say` tool. Token cost came out within about 150 tokens of each other in a session that uses it and about 5 in one that doesn't, and the time to first sound within 50 ms, so neither decided it.

## Decision

- **Surface: the CLI.** `cc-notify-tts say '<message>'` sends a new `say` daemon request. The command is the product; the plugin ships `skills/say/SKILL.md` (listed as `cc-notify-tts:say`) as an example of using it, with `allowed-tools: Bash(cc-notify-tts say *)`.
- **The agent writes the whole message.** No project frame from code and no rewriting into one sentence. Markdown, code blocks, paths and URLs are reduced the way the last-message detail already is, so nothing unpronounceable is read.
- **At most 150 characters,** one constant (`say.MAX_CHARS`). A longer message is refused with an error saying so, never cut; so is one with nothing to say aloud.
- **It obeys the gate** as its own event, `events.say.speak`, default `away`, with mute and quiet hours on top and no flag that skips them. The command prints `Speaking: "…"` or `Silent: <reason>`.
- **Mute and quiet hours say when they end** in the gate's reason (`silent: quiet hours until 08:00`, `silent: muted until 14:30`), for every event, so an agent told it's silent knows how long the silence lasts and stops trying.
- **Handled like `fire`:** on the socket thread, reading the session's record but never changing it, replying once queued, and not counted toward the idle timeout. The session comes from `CLAUDE_CODE_SESSION_ID`; when it isn't on record, the folder and app the command runs in stand in.
- **No new switch to replace the automatic announcements.** Setting an event's `speak` to `never` already silences it; the config spec documents a recipe.

## Alternatives Considered

- **An MCP server with a `say` tool:** the text would be a JSON string, never passing through a shell, and the schema would enforce its shape. It lost on fit: one more process per open session (about 18 MiB) for a tool most sessions won't call, a second protocol to implement and test, a server that fails at every session start before `setup` has run, a tool that's deferred by default so the model may not know it exists, no way for the plugin to pre-approve it, and nobody but MCP clients could call it.
- **A frame from code naming the project ("Weather app says: …"):** it would tell the user which session spoke, but it adds words to every message and takes the choice away from the agent, which can name the project itself when several sessions are open.
- **Cutting a long message to fit:** a cut message can drop the part that matters, such as "but two tests still fail". Refusing it makes the agent say it shorter.
- **Letting the agent skip the gate (`--always`, as `fire` has):** the user's settings, mute and quiet hours would no longer be theirs to control.
- **Telling the agent beforehand that quiet hours or mute are on:** saves the call, but quiet hours are to be looked at again separately, so it waits for that.
- **A plugin `bin/` wrapper for the command:** not needed. `setup` puts `~/.local/bin` on the shell's `PATH`, and the Bash tool's shell has it.

## Rationale

The CLI adds a subcommand, a request and one Markdown file to what already exists, runs nothing at session start, keeps no process alive, and anyone (a person, a script, another agent) can call it, which is also how it's tested. The shell is its real weakness, and the permission check covers it: with the skill loaded, Claude Code approves `cc-notify-tts say '…'` without a prompt, but a command substitution or a chained command that does anything beyond Claude Code's built-in read-only commands still asks (checked in a headless session with only the skill allowed: `say "Hi $(touch x)"` and `say '…' && touch x` were refused, while `$(date)` and `&& echo` ran, as those are read-only).

Speaking the message as written keeps the agent responsible for what it says, and the 150-character limit (about 10 seconds of speech) keeps it inside the brief's non-goal of reading replies aloud. Going through the gate means the user's settings decide whether it's heard, as for every other event.

## Consequences

- With several sessions open, the user knows which one spoke only if the agent names it. The skill suggests doing so.
- A `say` and a turn-end announcement can land together; the single pending slot keeps the newer sentence. If double announcements show up in use, this is reopened. A user relying on `say` alone sets `finished` to `never`, which removes the overlap.
- `permission`, `denied` and `failed` have to stay automatic: the agent can't announce a request it's blocked on or a turn that failed.
- The first use of the skill in a session asks permission for the skill itself (in a headless session without it, the call is refused); after that, `say` runs without a prompt.
- `status` lists `say` with the other events, and its reasons for mute and quiet hours now say when they end.
