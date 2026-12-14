# Changelog

All notable changes to this project are recorded here. Versions follow [Semantic Versioning](https://semver.org).

## [Unreleased]

### Added

- **`cc-notify-tts say '<message>'`:** the agent can tell you something when it decides you need to hear it, not only when a hook fires. The message is spoken as written, up to 150 characters, with markdown, code, paths and URLs reduced; a longer one is refused, never cut. It goes through the when-to-speak check as its own event, `say`, default `away`, with mute on top, and prints `Speaking: "…"` or `Silent: <reason>`. The plugin ships a `cc-notify-tts:say` skill as an example of an agent using it, and the config spec has a recipe for relying on `say` in place of the automatic turn-end and question announcements (ADR-0038).

### Changed

- When mute keeps a notification silent, the reason says when the mute ends (`silent: muted until 14:30`), in `status`, `fire` and the daemon's log.

### Removed

- **Quiet hours:** the daily window with no speech and its `[quiet_hours]` setting are gone (ADR-0039). A `[quiet_hours]` table left in `config.toml` does no harm: the rest of the file applies as before, notifications are no longer silenced by the time of day, and `doctor` lists `quiet_hours` as an unknown key until you delete the table. `mute` and `mute --for` stay.

## [0.1.1] - 2026-12-01

### Added

- **Version check:** the hook shim logs a warning to `shim.log` when the running daemon's version isn't the plugin's, at `SessionStart` and after starting the daemon, since the plugin and the installed tool are updated separately.
- **Safe outcomes in eval reports:** next to Pass, each report counts Safe (nothing the case forbids is spoken, including when the guards reject an answer and the template is spoken) and Template (rejected answers). The recorded runs are unchanged; their reports are re-rendered from them. The README's eval tables say which models ran 48 cases and which ran 60.

### Fixed

- **Ollama models you loaded stay loaded:** the daemon unloads the wording model only if it wasn't already loaded before the daemon's first load (ADR-0037).
- **Keep-warm start-up:** the keep-warm thread starts exactly once, even when two threads ask to load the model at the same moment.
- **Config reads:** the daemon parses `config.toml` again only when the file changes, instead of about once a second while idle (ADR-0009).

### Changed

- The README leads with what it does, the demo and how to try it, with a short evidence summary linking to the full evidence.
- `STATE.md` and the brief moved to `docs/process/`.

## [0.1.0] - 2026-11-18

The first release: Claude Code speaks one sentence about what it finished or what it needs from you, at the moments you choose, with the speech and the wording made on your Mac.

### Added

- **Spoken notifications for seven events:** a finished turn, a finished turn with background work still running, background work all done, a permission request, a question or plan to approve, a denied action and a failed turn. Background work that runs all session, such as a dev server, is announced as still running once (ADR-0023), and "background done" waits for a still-queued announcement to play first (ADR-0026).
- **When to speak, per event:** `away` (the default), `always` or `never`, with mute and quiet hours. Away means no keyboard or mouse input for 20 s, or the session's app out of front for 10 s, read from a hook without extra permissions (ADR-0006, ADR-0009).
- **Local speech** with Kokoro-82M (int8) through `kokoro-onnx`, played with `afplay`, in a small daemon that hooks start on demand and that exits after two hours without an event (ADR-0002, ADR-0012, ADR-0013).
- **Optional local wording** by an Ollama model, `granite4:micro` by default, with guards that reject names and numbers not in Claude's reply and fall back to built-in templates. A turn that ends with failing tests is never worded as a success (ADR-0015, ADR-0018, ADR-0021).
- **Claude Code plugin** with seven async hooks and a standard-library hook shim, installed from the repository's own marketplace (ADR-0014).
- **CLI:** `setup`, `status`, `fire`, `mute`/`unmute` and `doctor` (ADR-0011, ADR-0017).
- **`make eval`:** a reproducible eval of local wording models over 53 hand-written cases, with ten models compared on the first 48 (ADR-0016, ADR-0018).
- **Measured latency:** a `timing` line per event in `daemon.log` and `bench.latency`. The first sound comes 0.74 s after the hook with templates and 0.99 s with `granite4:micro` (p95), and hooks other than the one that starts the daemon stay under 60 ms p95 (ADR-0019, ADR-0022).
- **`make demo`:** a scripted demo video with real speech, built by script from a clean state; the full cut is attached to this release (ADR-0020).

### Versioning

The Python package is versioned 0.1.0. The plugin manifests deliberately carry no version, so Claude Code treats each commit as the plugin's version: every push reaches `claude plugin update`, and the hooks stay in step with the package that `uv tool upgrade` installs from the same repository (ADR-0014).


### Also in the v0.1.0 tag, added

- **`OLLAMA_HOST` on this machine:** wording asks Ollama at `OLLAMA_HOST` when it names this machine (`localhost`, a loopback address, `0.0.0.0` or `::`), so Ollama on another local port still writes the detail. An `OLLAMA_HOST` on another machine is ignored with a log line, so wording stays local, and `doctor` shows the address in use (ADR-0029, #44).

### Also in the v0.1.0 tag, fixed

- **Answer-only turns:** the default model words most turns that only answer a question as what it explained ("Explained convert.py's three temperature conversion functions.") instead of work done ("Converted temperatures…"), and a turn that stops partway to ask you something still says it stopped or what it asked. Three answer-only eval cases and a second stop-and-ask case cover them (ADR-0036, #63).
- **Failing tests, more phrasings:** "the test suite still has 2 failures", "tests are still red", "test_a is failing" and "the test for leap years fails" now count as failing tests, while "still broken" about something other than tests no longer does. A failure cut from a long sentence keeps what failed ("Two tests, test_a and test_b, still fail."), model wording that gives a test summary ("41 passed, 2 failed") is accepted, and the guard checks the whole message, not only the part the model sees (ADR-0033, #62).
- **Eval results match the current guards:** the recorded eval runs in `evals/results/` are re-scored from their recorded answers with today's guards, `python -m evals.rescore` does it again after a guard change, and `make ready` fails until it has. Answers recorded before ADR-0021's guard that report failing tests as a success now count as rejected; no pass count changes (ADR-0016, ADR-0018, #74).
- **Detached tmux sessions:** a session in a detached tmux no longer keeps the app it was last attached from, so it counts as away and is spoken, and the next hook after reattaching names the new app (ADR-0030, #47).
- **Abbreviations in the detail:** the spoken detail no longer stops at an abbreviation such as "e.g." or "i.e." as if it ended the first sentence (#36).
- **Inline lead-ins:** a finished turn whose last message opens with a lead-in such as "Here's what was done:" or "Summary:" is spoken without it, starting at what the lead-in introduces (#50).
- **One-line choices:** a lead-in that introduces options or ways to do something, such as "Here are two options: keep the cache or drop it.", is kept, inline or on its own line above a list, so the choice isn't heard as an instruction (#73).
- **Labelled options:** a message that labels each option, such as "**Option A: Keep the cache**", "### Option 1: keep the cache" or "### Option A" above its description, is spoken with the first option's label ("Here are two options: keep the cache."), not only its description, so it's still heard as a choice (#80).
- **Sub-labels under options:** a label under a bare option label, such as "**Pros:**" below "### Option A", no longer drops the choice, so "Here are two options:" with pros listed under each option is spoken as "Here are two options: faster." (#83).
- **App names in reasons:** gate reasons and `status` name common browsers, editors and everyday apps, such as Chrome, Safari, Cursor and Slack, instead of showing their bundle ids (#64).
- **Phonemizer warning:** speaking a sentence with a number or a commit hash in it no longer logs `words count mismatch` in `daemon.log`. Other speech warnings and errors are still logged (ADR-0034, #65).

[Unreleased]: https://github.com/afterimaginary/cc-notify-tts/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/afterimaginary/cc-notify-tts/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/afterimaginary/cc-notify-tts/releases/tag/v0.1.0
