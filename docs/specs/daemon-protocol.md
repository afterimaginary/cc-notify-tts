# Daemon protocol

How the hook shim and the CLI talk to the daemon. The protocol is internal: the shim and the CLI ship with the daemon, so there's no versioning. The plugin and the installed tool are updated separately, though, so the shim compares the daemon's `ping` version with its own at `SessionStart` and after starting the daemon, and logs a warning to `shim.log` when they differ. The decisions behind it are in ADR-0013.

Code: `src/cc_notify_tts/daemon.py` (`Daemon.handle_request`) and `src/cc_notify_tts/client.py` (`request()`, `is_answering()` and `deliver()` for the shim and the CLI).

## Transport

- A Unix stream socket at `~/Library/Application Support/cc-notify-tts/daemon.sock`, mode `0600`.
- One request per connection: the client connects, sends one JSON object on one line ending in `\n`, reads one JSON object on one line, and closes.
- A request is at most 8 MiB. A client that sends nothing for 2 s is disconnected without a reply.
- Every reply has `ok`. When it's `false`, `error` says why in a few words, and the request had no effect.

## Requests

### `ping`

Answered as soon as the daemon has bound its socket, before the speech model loads. A client that gets no answer within 200 ms may start a daemon; a second daemon exits on its own (see "Single instance").

```json
{"type": "ping"}
```

```json
{"ok": true, "pid": 4242, "version": "0.1.1"}
```

### `event`

One hook event. The reply means it was queued, not that it was classified or spoken.

```json
{"type": "event", "fired_at": 1763452800.125, "sent_at": 1763452800.136, "host_app": "com.apple.Terminal", "payload": {"session_id": "…", "hook_event_name": "Stop", "…": "…"}}
```

| Field | Required | Meaning |
| - | - | - |
| `payload` | yes | The hook's JSON input, unchanged. |
| `fired_at` | no | Wall-clock time (Unix seconds) the hook started, read as the shim's first step. Events are classified in this order. Missing, not a number, or later than arrival: arrival time is used. |
| `sent_at` | no | Wall-clock time (Unix seconds) the shim first sent the event, before any daemon start and retries, for the latency log only. Not a number, or later than arrival: arrival time is logged. |
| `host_app` | no | Bundle id of the app the session runs in (ADR-0006). The shim sends it at `SessionStart`, and inside tmux on every hook that can announce something. A non-empty string replaces the one on record for the session. `null` says the shim looked and found none, such as in a detached tmux session, and clears it, so the host is unknown (ADR-0030). Missing, or any other value: the one on record is kept. |

```json
{"ok": true}
```

### `fire`

A sample notification for `cc-notify-tts fire` ([CLI](cli.md#fire-event)). It skips classification and session state, goes through the gate unless `always` is true, and is worded and queued like any other. It's handled on the socket thread, and the reply comes once the sentence is queued (after any model wording), not once it's spoken. It doesn't count as an event for the idle timeout.

```json
{"type": "fire", "event": "permission", "always": false, "cwd": "/src/weather-app", "host_app": "com.apple.Terminal"}
```

| Field | Required | Meaning |
| - | - | - |
| `event` | yes | One of the seven hook events (not `say`). Anything else is refused: `unknown event: …`. |
| `always` | no | `true` skips the gate (mute and quiet hours included). |
| `cwd` | no | The folder that names the project in the sentence. |
| `host_app` | no | Bundle id of the app the CLI runs in, which the gate treats as the session's host. |

```json
{"ok": true, "speak": true, "reason": "speaking: fired with --always", "text": "Weather app needs your okay to run npm test.", "speech": "ready"}
```

`text` is `null` when `speak` is `false`. `speech` is as in `status`.

### `say`

A message the agent chose to speak, for `cc-notify-tts say` ([CLI](cli.md#say-message), ADR-0038). It goes through the gate as the `say` event and is queued as written, with markdown, code, paths and URLs reduced. Like `fire`, it's handled on the socket thread, reads the session's state but never changes it, replies once the message is queued, and doesn't count as an event for the idle timeout.

```json
{"type": "say", "text": "Weather app: the migration finished.", "session_id": "…", "cwd": "/src/weather-app", "host_app": "com.apple.Terminal"}
```

| Field | Required | Meaning |
| - | - | - |
| `text` | yes | The message, at most 150 characters after trimming. Not a string: `say needs a text string`. Too long, or nothing to say aloud: refused with a sentence that says so. |
| `session_id` | no | The Claude Code session that's speaking. When it's on record, its folder and host app are used and the decision carries its id. |
| `cwd` | no | The folder that stands in when the session isn't on record (or no id is sent). |
| `host_app` | no | Bundle id of the app the CLI runs in, which stands in for the host when the session isn't on record. |

```json
{"ok": true, "speak": true, "reason": "speaking: no keyboard or mouse input for 45 s", "text": "Weather app: the migration finished.", "speech": "ready"}
```

`text` is the message as it will be spoken, or `null` when `speak` is `false`. Decisions for a session not on record have the session id `say`.

### `status`

What the daemon is doing, for `cc-notify-tts status`.

```json
{"type": "status"}
```

```json
{
  "ok": true,
  "pid": 4242,
  "version": "0.1.1",
  "started_at": 1763452700.0,
  "last_event_at": 1763452800.2,
  "idle_timeout_seconds": 7200.0,
  "speech": "ready",
  "speaking": "Finished up in weather app.",
  "pending": null,
  "front_app": "com.apple.Terminal",
  "sessions": [
    {"session_id": "…", "project": "weather app", "host_app": "com.apple.Terminal", "out_of_front_seconds": 0.0}
  ],
  "recent": [
    {"at": 1763452800.2, "session_id": "…", "project": "weather app", "event": "finished", "speak": true, "reason": "speaking: finished is set to always"}
  ]
}
```

| Field | Meaning |
| - | - |
| `speech` | `loading` while the model loads, `ready`, or `unavailable` if it failed to load (the log says why). |
| `speaking`, `pending` | The sentence playing now and the one waiting, or `null`. |
| `front_app` | Bundle id of the app in front, or `null` when the frontmost app can't be followed. |
| `sessions` | Open sessions, with how long each one's host app has been out of front (`null` when unknown). |
| `recent` | The last 20 gate decisions, oldest first, with the gate's reason. Decisions for `fire` have the session id `fire`. |

## Processing

1. **Order.** Each event is held for 100 ms after it arrives, and held events are classified earliest `fired_at` first. Hooks run async in separate processes, so a turn's `Stop` can reach the socket before its own `UserPromptSubmit`; classifying them in arrival order would make the user's turn silent (ADR-0007). An event that arrives more than 100 ms after a later-fired one was classified is classified on arrival.
2. **Classification** updates the session's state and returns at most one notification ([event classification](../designs/event-classification.md)).
3. **The gate** decides whether to speak, with a reason ([when to speak](../designs/when-to-speak.md)). The config file is read for each notification.
4. **Wording:** the template sentence ([spoken messages](spoken-messages.md)).
5. **Queue.** One sentence plays at a time, and at most one waits. A newer sentence replaces the waiting one. A sentence whose hook fired more than 30 s before it would start playing is dropped.
6. **Speech** synthesizes and plays it. After a `still_running` sentence, or a `finished` one while background work is live, actually plays, the daemon records it as heard in the session's state, on the same worker as classification.

## Lifetime

- **Start:** `<data>/venv/bin/python -I -m cc_notify_tts.daemon`, detached (ADR-0002, ADR-0011). The shim sends its event straight away, without a `ping` first. When nothing answers within 200 ms, it starts the daemon and retries the event every 25 ms for up to 5 s (ADR-0014). Retrying at least every 50 ms keeps events from several hooks within the 100 ms ordering window. A reply with `ok: false` isn't retried.
- **Single instance:** the daemon holds an exclusive `flock` on `daemon.sock.lock` for its whole life. A daemon that can't take it exits with status 0: at once if the socket answers a `ping`, otherwise after waiting up to 3 s for the lock, in case the holder is exiting. The holder removes any socket file before binding, since it can only be a dead daemon's.
- **Idle exit:** once no event has arrived for `daemon.idle_timeout_minutes` (config, default 120) and nothing is waiting or playing, the daemon removes its socket and exits with status 0. A session ends with an event, and a session without `SessionEnd` counts as closed once the timeout has passed since its last event, so this is also "no session open for the timeout". `ping`, `status`, `fire` and `say` don't count as events.
- **Signals:** `SIGTERM` and `SIGINT` stop it the same way.
- **Log:** `~/Library/Logs/cc-notify-tts/daemon.log`, rotated at 1 MB with two old files kept. Each gate decision is logged with its reason, and each sentence queued to speak with its text.
- **Latency log:** every event, and every `fire` and `say`, ends with one `timing` line in the same log: a JSON object with an `event` number, the `hook`, `session`, notification `kind`, how it ended (`outcome`: `no notification`, `silenced`, `replaced`, `dropped as stale`, `speech unavailable`, `speech failed`, `playback failed` or `played`), the synthesized `audio_seconds`, and `marks`, the wall-clock time of each stage it reached: `hook`, `sent`, `received`, `dequeued`, `gated`, `worded`, `synthesizing`, `synthesized`, `playing` and `ended`. `python -m bench.latency summarize` reads them back (ADR-0019).
