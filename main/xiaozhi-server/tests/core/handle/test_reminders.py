"""Announcing reminders, and what the answers and the silence after them do."""

import asyncio
import json
import threading
import time
from types import SimpleNamespace

import pytest

from config import settings

settings.config_file_valid = True

from core.handle import receiveAudioHandle, reminderHandle
from core.handle.abortHandle import handleAbortMessage
from core.handle.intentHandler import check_direct_exit
from core.handle.reminderHandle import Reminders, get_announcement
from core.handle.sendAudioHandle import _do_send_audio
from core.utils.dialogue import Dialogue, Message
from plugins_func.functions.update_reminder import update_reminder
from tests.core.test_connection_abort_race import _FakeLogger, _FakeTTS


def reminder(id="1", kind="chore", title="Brush teeth", **values):
    return {
        "id": id, "kind": kind, "title": title, "say": None, "date": "2027-01-04",
        "time": "07:30", "early": False, "minutesLeft": 0, "announcedTimes": 0, **values,
    }


class Api:
    """The Java API"""

    def __init__(self, *reminders):
        self.due = list(reminders)
        self.open = list(reminders)
        self.announced = []
        self.answers = []
        self.result = True

    async def get_due(self, mac):
        return self.due

    async def get_open(self, mac):
        return self.open

    async def mark(self, mac, ids):
        self.announced += ids

    async def answer(self, mac, id, done, minutes=10):
        if self.result:
            self.answers.append((id, done, minutes))
        return self.result


class Tts(_FakeTTS):
    def tts_one_sentence(self, conn, content_type, content_detail=None, **kwargs):
        self.spoken.append(content_detail)
        if self.plays:
            flow = {"sentence_id": conn.sentence_id}
            asyncio.ensure_future(_do_send_audio(conn, b"opus", flow))

    spoken = None
    plays = True


def make_conn(plays=True):
    sent = []

    async def send(message):
        sent.append(message)

    conn = SimpleNamespace(
        device_id="mac", session_id="s", config={}, logger=_FakeLogger(), tts=Tts(), sent=sent,
        websocket=SimpleNamespace(send=send), dialogue=Dialogue(), sentence_id="old",
        client_abort=False, client_is_speaking=False, client_have_voice=False,
        close_after_chat=False, stop_event=threading.Event(), conn_from_mqtt_gateway=False,
        last_activity_time=time.time() * 1000, closed=0, clear_queues=lambda: None,
        need_bind=False, max_output_size=0,
    )
    conn.tts.spoken = []
    conn.tts.plays = plays
    conn.dialogue.put(Message(role="system", content="You are Buddy."))
    conn.reminders = Reminders(conn)

    def clear():
        conn.client_is_speaking = False
        conn.reminders.reply_ended()

    async def close():
        conn.closed += 1
        conn.stop_event.set()

    conn.clearSpeakStatus = clear
    conn.close = close
    return conn


@pytest.fixture
def run(monkeypatch):
    """Runs a test with an API, and with 100 times shorter waiting times"""

    async def sleep(seconds):
        future = asyncio.get_running_loop().create_future()
        asyncio.get_running_loop().call_later(seconds / 100, future.set_result, None)
        await future

    monkeypatch.setattr(asyncio, "sleep", sleep)
    monkeypatch.setattr(reminderHandle, "PAUSE_SECONDS", 0.05)
    monkeypatch.setattr(reminderHandle, "START_TIMEOUT_SECONDS", 0.2)

    def start(api, test):
        monkeypatch.setattr(reminderHandle, "get_due_reminders", api.get_due)
        monkeypatch.setattr(reminderHandle, "get_open_reminders", api.get_open)
        monkeypatch.setattr(reminderHandle, "mark_reminders_announced", api.mark)
        monkeypatch.setattr(reminderHandle, "answer_reminder", api.answer)
        return asyncio.run(test())

    return start


async def announce(conn, new_conversation=True, stopped=False):
    conn.reminders.handle_message(new_conversation, stopped)
    await conn.reminders._task


async def alarm_time_passes():
    await asyncio.sleep(reminderHandle.ALARM_OFF_SECONDS + 10)


# ---------- Announcing ----------


def test_announces_and_reports_once_it_plays(run):
    api, conn = Api(reminder()), make_conn()
    run(api, lambda: announce(conn))

    assert conn.tts.spoken == ["It's time! Brush teeth. Tell me when you're done!"]
    assert conn.dialogue.dialogue[-1].content == conn.tts.spoken[0]
    assert json.loads(conn.sent[0]) == {"type": "tts", "state": "start", "session_id": "s"}
    assert api.announced == ["1"]
    assert conn.client_is_speaking and not conn.closed
    assert '1. chore "Brush teeth", 2027-01-04 07:30, you just announced it' in conn.dialogue.reminders


def test_an_announcement_that_does_not_play_is_not_reported(run):
    api, conn = Api(reminder()), make_conn(plays=False)
    run(api, lambda: announce(conn))
    assert api.announced == []
    assert conn.closed == 1


@pytest.mark.parametrize("new_conversation, closed", [(True, 1), (False, 0)])
def test_nothing_due_ends_only_a_new_conversation(run, new_conversation, closed):
    conn = make_conn()
    run(Api(), lambda: announce(conn, new_conversation))
    assert conn.closed == closed
    assert conn.tts.spoken == []


def test_an_unavailable_api_ends_a_new_conversation(run):
    api, conn = Api(), make_conn()

    async def fail(mac):
        raise RuntimeError("offline")

    api.get_due = fail
    run(api, lambda: announce(conn))
    assert conn.closed == 1


def test_waits_for_the_current_reply(run):
    conn = make_conn()
    conn.client_is_speaking = True

    async def test():
        conn.reminders.handle_message(False, False)
        # A second message does not start a second announcement
        conn.reminders.handle_message(False, False)
        await asyncio.sleep(10)
        assert conn.tts.spoken == []
        conn.client_is_speaking = False
        await conn.reminders._task
        assert len(conn.tts.spoken) == 1

    run(Api(reminder()), test)


def test_does_not_speak_after_a_goodbye(run):
    conn = make_conn()
    conn.close_after_chat = True
    api = Api(reminder())
    run(api, lambda: announce(conn, new_conversation=False))
    assert conn.tts.spoken == [] and api.announced == []


def test_waits_for_the_voice(run):
    conn = make_conn()
    tts, conn.tts = conn.tts, None

    async def test():
        conn.reminders.handle_message(True, False)
        await asyncio.sleep(5)
        conn.tts = tts
        await conn.reminders._task

    run(Api(reminder()), test)
    assert len(tts.spoken) == 1


# ---------- Alarms ----------


def test_stopping_an_alarm_turns_it_off_but_does_not_confirm_a_chore(run):
    api, conn = Api(reminder("a", "alarm", "Wake up"), reminder("c")), make_conn()

    async def test():
        await announce(conn)
        await handleAbortMessage(conn)
        assert api.answers == []
        await alarm_time_passes()

    run(api, test)
    assert api.answers == [("a", True, 10)]


def test_the_alarm_is_turned_off_after_the_connection_closed(run):
    api, conn = Api(reminder("a", "alarm")), make_conn()

    async def test():
        await announce(conn)
        conn.reminders.user_spoke()
        await conn.close()
        await alarm_time_passes()

    run(api, test)
    assert api.answers == [("a", True, 10)]


def test_later_keeps_the_alarm(run):
    api, conn = Api(reminder("a", "alarm")), make_conn()

    async def test():
        await announce(conn)
        conn.reminders.user_spoke()
        await update_reminder(conn, [1], "later", 5)
        await alarm_time_passes()

    run(api, test)
    assert api.answers == [("a", False, 5)]


@pytest.mark.parametrize("early", [True, False])
def test_silence_and_early_reminders_do_not_turn_off_an_alarm(run, early):
    api, conn = Api(reminder("a", "alarm", early=early, minutesLeft=10)), make_conn()

    async def test():
        await announce(conn)
        if early:
            conn.reminders.user_spoke()
        await alarm_time_passes()

    run(api, test)
    assert api.answers == []


def test_stopping_another_reply_does_not_turn_off_an_alarm(run):
    api, conn = Api(reminder("a", "alarm")), make_conn()

    async def test():
        await announce(conn)
        conn.sentence_id = "next reply"
        await handleAbortMessage(conn)
        await alarm_time_passes()

    run(api, test)
    assert api.answers == []


def test_ringing_was_stopped_on_the_device(run):
    api = Api(reminder("a", "alarm"), reminder("e", "alarm", early=True), reminder("c"))
    conn = make_conn()
    run(api, lambda: announce(conn, stopped=True))
    assert api.answers == [("a", True, 10)]
    assert sorted(api.announced) == ["a", "c", "e"]
    assert conn.tts.spoken == ["It's time! Brush teeth. Tell me when you're done!"]


def test_ringing_was_stopped_and_nothing_else_is_due(run):
    conn = make_conn()
    run(Api(reminder("a", "alarm")), lambda: announce(conn, stopped=True))
    assert conn.closed == 1 and conn.tts.spoken == []


# ---------- Silence ----------


def silent_for(conn, seconds):
    conn.last_activity_time -= seconds * 1000
    conn.reminders._quiet_since -= seconds
    asyncio.run(receiveAudioHandle.no_voice_close_connect(conn, False))


def test_ends_quietly_without_an_answer(run):
    conn = make_conn()
    run(Api(reminder()), lambda: announce(conn))
    silent_for(conn, 30)
    assert not conn.closed  # Still speaking
    conn.clearSpeakStatus()
    conn.last_activity_time = time.time() * 1000
    silent_for(conn, 19)
    assert not conn.closed
    silent_for(conn, 2)
    assert conn.closed == 1
    # Not a goodbye, so that the conversation can continue
    assert not conn.close_after_chat and len(conn.tts.spoken) == 1


def test_noise_does_not_keep_the_conversation_open(run):
    conn = make_conn()
    run(Api(reminder()), lambda: announce(conn))
    conn.clearSpeakStatus()
    for _ in range(4):
        conn.last_activity_time = time.time() * 1000 + 16000
        silent_for(conn, 16)
    assert conn.closed == 1


def test_a_running_conversation_keeps_its_time_limit(run):
    conn = make_conn()
    run(Api(reminder()), lambda: announce(conn, new_conversation=False))
    conn.clearSpeakStatus()
    silent_for(conn, 30)
    assert not conn.closed


def test_a_longer_conversation_gets_the_usual_time_limit(run):
    conn = make_conn()
    run(Api(reminder()), lambda: announce(conn))
    conn.clearSpeakStatus()
    for _ in range(3):
        conn.reminders.user_spoke()
    silent_for(conn, 30)
    assert not conn.closed


def test_only_the_user_counts_as_an_answer(monkeypatch):
    conn = make_conn()
    conn.client_listen_mode = "auto"
    spoke = []
    conn.reminders.user_spoke = lambda: spoke.append(1)

    async def handled(*args, **kwargs):
        return True

    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", handled)
    asyncio.run(receiveAudioHandle.startToChat(conn, receiveAudioHandle.get_end_prompt({})))
    assert not spoke
    asyncio.run(receiveAudioHandle.startToChat(conn, "done"))
    assert spoke


@pytest.mark.parametrize(
    "text, exits",
    [("I'm done.", False), ("다 했어!", False), ("Goodbye.", True), ("Stop talking.", True)],
)
def test_done_answers_the_reminder_instead_of_ending(run, text, exits):
    """ "I'm done" is also an exit command"""
    api, conn = Api(reminder()), make_conn()
    conn.cmd_exit = ["I'm done", "다 했어", "goodbye", "stop talking"]

    async def test():
        await announce(conn)
        conn.reminders.user_spoke()
        assert await check_direct_exit(conn, text) is exits
        # Confirmed: now it ends the conversation again
        api.open = []
        await conn.reminders.load()
        assert await check_direct_exit(conn, text)

    run(api, test)


@pytest.mark.parametrize("times, turns, answer", [(1, 1, True), (0, 1, False), (1, 2, False)])
def test_done_answers_an_earlier_reminder_only_at_first(run, times, turns, answer):
    api, conn = Api(reminder(announcedTimes=times)), make_conn()

    async def test():
        await conn.reminders.load()
        for _ in range(turns):
            conn.reminders.user_spoke()
        assert conn.reminders.is_answer("Imdone") is answer

    run(api, test)
    assert ("you announced it earlier" in conn.dialogue.reminders) is bool(times)


# ---------- The tool ----------


def update(run, api, *args, load=True):
    conn = make_conn()
    result = []

    async def test():
        if load:
            await conn.reminders.load()
        result.append(await update_reminder(conn, *args))

    run(api, test)
    return conn, result[0].result


def test_saves_several_answers(run):
    api = Api(reminder("a"), reminder("b"))
    update(run, api, [1, 2, 2], "done")
    assert api.answers == [("a", True, 10), ("b", True, 10)]


@pytest.mark.parametrize(
    "kind, early, saved",
    [
        ("chore", False, False),
        ("chore", True, False),
        ("event", False, True),
        ("event", True, False),
        ("alarm", False, True),
        ("alarm", True, False),
    ],
)
def test_ok_confirms_only_what_needs_no_action(run, kind, early, saved):
    api = Api(reminder("a", kind, early=early, minutesLeft=10))
    _, result = update(run, api, [1], "heard")
    assert api.answers == ([("a", True, 10)] if saved else [])
    assert ("still open" in result) != saved


@pytest.mark.parametrize(
    "text, saved",
    [("I'm done.", ["1"]), ("Done!", ["1"]), ("다 했어.", ["1"]), ("I did both.", ["1", "2"]),
     ("I brushed and went to soccer.", ["1", "2"])],
)
def test_only_done_confirms_only_what_was_announced(run, text, saved):
    api = Api(reminder(announcedTimes=1), reminder("2", "event", "Soccer"))
    conn = make_conn()
    conn.dialogue.put(Message(role="user", content=text))

    async def test():
        await conn.reminders.load()
        await update_reminder(conn, [1, 2], "done")

    run(api, test)
    assert [id for id, done, _ in api.answers if done] == saved


def test_a_single_number_is_accepted(run):
    api = Api(reminder("a"))
    update(run, api, 1, "done", None, "Brush teeth")
    assert api.answers == [("a", True, 10)]


@pytest.mark.parametrize("minutes, saved", [(None, 10), (5, 5), ("20", 20), (-3, 1), (99999, 1440)])
def test_minutes(run, minutes, saved):
    api = Api(reminder("a"))
    update(run, api, [1], "later", minutes)
    assert api.answers == [("a", False, saved)]


@pytest.mark.parametrize("args", [([7], "done"), (["x"], "done"), (None, "done"), ([1], "maybe")])
def test_invalid_answers_change_nothing(run, args):
    api = Api(reminder("a"))
    _, result = update(run, api, *args)
    assert api.answers == []
    assert "saved as done" not in result


@pytest.mark.parametrize("answer, text", [(None, "not saved"), (False, "no longer open")])
def test_a_failed_answer_is_reported(run, answer, text):
    api = Api(reminder("a"))
    api.result = answer
    _, result = update(run, api, [1], "done")
    assert text in result


def test_numbers_stay_the_same(run):
    api, conn = Api(reminder("a"), reminder("b")), make_conn()

    async def test():
        await conn.reminders.load()
        api.open = [reminder("b"), reminder("c")]
        await conn.reminders.load()
        await update_reminder(conn, [1, 2], "done")

    run(api, test)
    assert api.answers == [("b", True, 10)]
    assert '2. chore' in conn.dialogue.reminders and '3. chore' in conn.dialogue.reminders


def test_the_prompt_has_the_open_reminders(run):
    conn, _ = update(run, Api(reminder(title="Feed {cat}")), [9], "done")
    system = conn.dialogue.get_llm_dialogue()[0]["content"]
    assert system.startswith("You are Buddy.") and 'chore "Feed {cat}"' in system

    conn, _ = update(run, Api(), [9], "done")
    assert "No open reminders." in conn.dialogue.get_llm_dialogue()[0]["content"]

    # Without the console there are no reminders, and nothing is said about them
    assert make_conn().dialogue.get_llm_dialogue()[0]["content"] == "You are Buddy."


# ---------- Texts ----------


@pytest.mark.parametrize(
    "values, text",
    [
        ({}, "It's time! Brush teeth. Tell me when you're done!"),
        ({"announcedTimes": 1}, "Here is your reminder again! Brush teeth. Tell me when you're done!"),
        ({"early": True, "minutesLeft": 10}, "In 10 minutes: Brush teeth."),
        ({"early": True, "minutesLeft": 0}, "In 1 minute: Brush teeth."),
        ({"early": True, "minutesLeft": 1530}, "In 1 day and 1 hour: Brush teeth."),
        ({"say": "Teeth time, champ"}, "Teeth time, champ."),
        ({"say": "Teeth time!", "early": True, "minutesLeft": 90}, "In 1 hour and 30 minutes: Brush teeth."),
        ({"kind": "event", "title": "Soccer!"}, "It's time! Soccer! Say okay if you heard me!"),
        ({"kind": "alarm", "title": "Wake up"}, "This is your 7:30 AM alarm! Wake up."),
        ({"kind": "alarm", "title": "Wake up", "time": "00:05"}, "This is your 12:05 AM alarm! Wake up."),
        ({"title": "양치하기"}, "할 일 시간이야! 양치하기. 다 하면 말해 줘!"),
        ({"title": "양치하기", "announcedTimes": 2}, "다시 알려 줄게! 양치하기. 다 하면 말해 줘!"),
        ({"title": "축구", "kind": "event"}, "시간 됐어! 축구. 들었으면 알겠다고 말해 줘!"),
        ({"title": "축구", "kind": "event", "early": True, "minutesLeft": 90}, "1시간 30분 뒤에 일정이 있어. 축구."),
        ({"title": "일어나기", "kind": "alarm"}, "오전 7시 30분 알람이야! 일어나기."),
        ({"title": "일어나기", "kind": "alarm", "time": "12:00"}, "오후 12시 알람이야! 일어나기."),
    ],
)
def test_sentences(values, text):
    assert get_announcement([reminder(**values)]) == text


def test_several_reminders_share_the_closing():
    assert get_announcement([reminder(), reminder("2", "event", "축구")]) == (
        "It's time! Brush teeth. 시간 됐어! 축구. Tell me when you're done!"
    )


def test_speech_recognition_expects_an_answer_only_after_an_announcement():
    conn = make_conn()
    conn.reminders.open = [reminder()]
    assert conn.reminders.get_keywords() == ()
    conn.reminders.open = [reminder(announcedTimes=1)]
    # Both, because "I'm not done" was heard as "I'm done" with only the first. No Korean
    # ones, because "안 했어" was heard as "다 했어"
    assert conn.reminders.get_keywords() == ("I'm done", "I'm not done")
    conn.reminders.open = []
    assert conn.reminders.get_keywords() == ()
