"""Messages the agent speaks itself, with `cc-notify-tts say '<message>'`.

The agent writes the whole message. It's spoken as written, except that
markdown, code, paths and URLs are reduced as in any other detail
(`wording.plain`), and it goes through the gate as the `say` event, so mute,
quiet hours and its `speak` setting apply. See ADR-0038.
"""

from cc_notify_tts.events import EventKind, Notification
from cc_notify_tts.wording import plain

# The longest message accepted, in characters: about 10 seconds of speech.
MAX_CHARS = 150

# The session id a message carries when its session isn't on record.
SESSION_ID = "say"


def refusal(message: str) -> str | None:
    """Why `message` can't be spoken, or None if it can. Too long is refused, never cut."""
    text = message.strip()
    if len(text) > MAX_CHARS:
        return (
            f"the message is {len(text)} characters and the limit is {MAX_CHARS}; "
            "say it in fewer words"
        )
    if not any(c.isalnum() for c in plain(text)):
        return "the message has nothing to say aloud"
    return None


def notification(message: str, session_id: str, cwd: str, host_app: str) -> Notification:
    """A `say` notification for a session in `cwd`, hosted by `host_app` ("" if unknown)."""
    return Notification(
        kind=EventKind.SAY,
        session_id=session_id,
        cwd=cwd,
        payload={"message": message.strip(), "session_id": session_id, "cwd": cwd},
        turn_seconds=None,
        background=(),
        host_app=host_app,
    )
