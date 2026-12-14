"""What `say` accepts and how its message is spoken."""

import pytest

from cc_notify_tts import say
from cc_notify_tts.wording import word


def spoken(message: str) -> str:
    return word(say.notification(message, "s1", "/src/weather-app", "")).text()


def test_the_limit_is_inclusive() -> None:
    assert say.refusal("a" * say.MAX_CHARS) is None
    assert say.refusal(f"  {'a' * say.MAX_CHARS}\n") is None
    refused = say.refusal("a" * (say.MAX_CHARS + 1))
    assert refused is not None
    assert f"limit is {say.MAX_CHARS}" in refused


@pytest.mark.parametrize("message", ["", "   ", "...", "```\nmake test\n```"])
def test_nothing_speakable_is_refused(message: str) -> None:
    assert say.refusal(message) == "the message has nothing to say aloud"


def test_spoken_as_written_with_no_frame() -> None:
    # Several sentences and no project name: nothing is added or cut.
    message = "Migration finished. Two tests still fail, both in the date parser."
    assert spoken(message) == message


def test_markdown_paths_and_urls_are_reduced() -> None:
    assert spoken("**Deploy** done: see `./build/report.html` at https://ci.example.com/run/9") == (
        "Deploy done: see report.html at ci.example.com"
    )


def test_a_slot_marker_in_the_message_is_just_text() -> None:
    assert spoken("Use {detail} as the key.") == "Use {detail} as the key."
