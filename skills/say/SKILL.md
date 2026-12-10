---
name: say
description: Speak a short message aloud to the user through cc-notify-tts. Use when the user asks to be told something out loud, or mid-turn when a long task reaches a milestone or a blocker they'd want to hear about while away. Not for the end of a turn, a permission request or a question, which are announced already.
allowed-tools: Bash(cc-notify-tts say *)
---

# Say something aloud

Run:

```bash
cc-notify-tts say 'Weather app: the migration finished, two tests still fail.'
```

- Say what the user needs to hear, in your own words, inside single quotes. It's spoken as written, up to 150 characters; a longer message is refused, so shorten it and run it again.
- Write for the ear: plain words, no markdown, code, paths, URLs or apostrophes.
- Nothing is added to the message, so name the project when the user may have several sessions open.
- The user's settings decide whether it's heard (away, mute, quiet hours). The command prints `Speaking: "…"` or `Silent: <reason>`. Either is fine: carry on, and never retry a silent message or try to get round it.
- Don't announce the end of your turn, a permission request or a question. Those are spoken already.
- A newer message replaces one still waiting to play, so send one at a time.
