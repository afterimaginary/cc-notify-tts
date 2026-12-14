---
description: Quiet hours are removed, so mute is the only way to silence every notification; a `[quiet_hours]` table left in a config file is treated like any other unknown key.
status: accepted
---

# ADR-0039: Quiet hours are removed

## Context

Versions 0.1.0 and 0.1.1 had quiet hours: a `[quiet_hours]` table with a daily window in which nothing was spoken (ADR-0009, item 5), alongside `mute`, which silences on demand. The brief asked for both. The project's owner decided to drop quiet hours. Config files written for those versions can still have the table, and they must keep working.

## Decision

- **Remove quiet hours entirely:** the setting, its parsing and the gate's rule for it. Mute stays, including `mute --for`, and its reason still says when it ends.
- **No special handling for a leftover table.** `quiet_hours` is now an unknown key: it's ignored, the rest of the file applies, the problem is logged, and `doctor` lists it until the table is deleted (ADR-0009, item 2).

This replaces item 5 of ADR-0009. The rest of that decision stands.

## Alternatives Considered

- **Keeping quiet hours:** the owner doesn't want the feature.
- **Ignoring a leftover `[quiet_hours]` table silently:** someone who relied on it would start hearing notifications in those hours with nothing telling them why.
- **A message of its own for the removed table:** more code, to say little more than the unknown-key report already does.

## Rationale

Treating the table as unknown needs no code, can't stop a notification, and still tells a user who had it that it no longer does anything.

## Consequences

- Nothing silences notifications on a schedule. `mute --for` covers a stretch of time, started by hand.
- `doctor` exits with a failure on a config that still has the table, until it's deleted.
- A wish for scheduled silence would reopen this.
