# Plan: chores, events, and alarms

A parent adds chores, events, and alarms in the web console. Buddy announces them, listens to the answer, and reminds again if nobody confirms.

## What each kind does

| | Chore | Event | Alarm |
| --- | --- | --- | --- |
| Example | Brush teeth | Soccer practice | Wake up |
| Starts with | Short chime | Short chime | Ringing sound |
| Confirmed by | "Done", "I did it" | "OK", "Got it" | Any answer, "Stop talking", or `BOOT` |
| Early reminder (default) | 10 minutes before | 30 minutes before | Off |
| Repeats if not confirmed (default) | Every 10 minutes, 3 times | Every 5 minutes, 2 times | Every 5 minutes, 3 times |

- These numbers are only the values that a new reminder starts with. All three kinds have the same settings, and each reminder has its own:
  - **Early reminders:** none, one, or several, each at any number of minutes, hours, or days before
  - **Repeated reminders:** on or off, the minutes between them (1 to 120), and how many (1 to 20)
- For a chore, "OK, I will" is not a confirmation: Buddy reminds again. "Stop talking" only makes Buddy quiet.
- "In 5 minutes" or "later" moves the next reminder, for every kind.
- No exact words are needed: the language model understands the meaning, in Korean and English. "I am done", "finished", "turn off the alarm", and "alarm off" all work, and "almost done" is not a confirmation. "I'm done" may also be an exit command. While a reminder waits for an answer, it confirms the reminder and does not end the conversation
- This works while Buddy listens. While the alarm rings or Buddy talks, it only hears its built-in phrases, such as "Stop talking", and `BOOT`. So an alarm rings for about 12 seconds, then Buddy speaks and listens
- Speech recognition sometimes hears "I'm done" as a similar Korean word, such as "아이언맨". While an announced reminder is open, it is told to expect "I'm done" and "I'm not done". If the answer still makes no sense, Buddy asks whether the user is done, and it keeps speaking the language of the announcement
- It also works later: "Hey, Buddy", then "I brushed my teeth". Every conversation knows the open reminders of the day. If several fit, Buddy asks which one
- An early reminder plays once. If the child says at that point that the chore is done, the main reminder is skipped.
- After the last repetition, the reminder is marked as missed.

## Web console

A new page, **Reminders**, that is quick to use:

- Today's reminders are on one side, with Done and Skip. All reminders are on the other, and can be filtered by kind
- One button adds a reminder. A click on a reminder opens the same form to edit it
- Each reminder has a switch to pause it and a button to delete it. A deleted reminder can be brought back with Undo
- The form starts with the usual values, so a title, a date, and a time are enough. Rarely used settings are under "More options"
- Before saving, the form says in words what will happen, with the next three dates
- It also works on the small screen of a phone
- A reminder belongs to a device, not to an agent, so it stays when the same user gives the device another agent. The page has a choice of device, and with only one device it is already chosen. The voice and the language come from the agent of the device

- **Repeat:** never, daily, weekdays, weekends, weekly on chosen days, every N days or weeks, monthly, yearly
- **Ends:** never, on a date, or after a number of times
- A reminder can be paused, and a single day can be skipped. Changing only one day of a series is not in the first version

## How Buddy learns about a reminder

Buddy has no connection to the server while idle. It only connects for a conversation, so the server cannot call it. Therefore **Buddy asks the server once a minute** what comes next, and starts the conversation itself when the time comes.

```
Console ──save──> Java API and database
                      ^
                      │ every minute: what is next?
                      │ "Brush teeth, in 42 seconds"
                    Buddy
                      │ at the time: opens a normal conversation
                      v
                Python server ── speaks, listens, reports the answer ──> Java API
```

- A new or changed reminder reaches Buddy within about a minute
- The answer contains the remaining seconds, so Buddy does not need a correct clock
- It also says whether to ring (`ring`). Only the alarm itself rings. Its early reminder starts with the chime
- Buddy also gets the alarms of the next 24 hours. If the server cannot be reached at that time, Buddy still plays the ringing sound, without speech

Considered and rejected:

- **MQTT gateway:** could reach an idle device, but it is another service to run and changes the transport of all audio
- **The `notify` message of the firmware:** plays a recording but cannot listen to an answer, and also needs MQTT
- **A permanently open WebSocket:** today a connection is a conversation, on both sides. Changing that risks what works now

## Special cases

| Case | What happens |
| --- | --- |
| Buddy is in a conversation | It finishes its current reply, then announces the reminder |
| Two reminders at the same time | One conversation announces both |
| Nobody answers | Buddy stops listening after 20 seconds, without the usual goodbye, and reminds again later |
| Buddy is off or has no Wi-Fi | On return, it announces what is at most 30 minutes late. Older ones are marked as missed |
| The server is off | Alarms ring without speech, if Buddy stayed on. Chores and events wait, with the same 30 minutes |
| Volume was turned down | An alarm rings at 70 percent or louder, never above the volume limit. Chores and events use the current volume |
| Daylight saving time | 7:00 stays 7:00. A time that does not exist moves one hour later |
| Monthly on the 31st | Shorter months use their last day |

Buddy cannot ring while it is switched off with `PWR`.

## Implementation

### Java API and database

- `ai_reminder`: device, kind, title, sentence, start, time zone, repeat rule, end, early reminders, repetition, paused
- `ai_reminder_occurrence`: one row for each reminder and date, with its status (`pending`, `done`, `missed`, `skipped`), the time of the next announcement, and how often it was announced. A unique key prevents duplicates
- The repeat rule is stored as a unit, an interval, and days of the week, as in the calendar format RRULE, so that a calendar import stays possible
- Endpoints for the console check that the device belongs to the user. The endpoint for Buddy checks the token that Buddy already has for the conversation, and returns only the kind and the remaining time, never the title
- The reply that Buddy gets at startup contains the address of this endpoint. Devices with other firmware ignore it

### Python server

- A new message `reminder` from the device starts the announcement. The sentence comes from the reminder or a fixed Korean or English text, not from the language model, so it is fast and always correct
- The language model understands the answer and calls a new tool, `update_reminder`, with `done`, `heard` ("OK", "I will"), or `later`. The server decides what `heard` means: it confirms an event or an alarm, but not a chore or an early reminder
- Any answer, "Stop talking", or `BOOT` turns off an alarm. The server saves this 30 seconds later, so that "in 5 minutes" can still move it
- In a conversation that a reminder opened, 20 seconds of silence also end it after the first two answers. Later the usual time limit applies
- Buddy cannot add reminders by voice. It says that a parent can do it on the Reminders page
- An announcement counts only once it starts to play. If the connection fails, Buddy tries again

The message from the device:

```json
{"session_id": "...", "type": "reminder", "new_conversation": true, "stopped": false}
```

- `new_conversation`: the device opened the connection for the reminder. If nothing is due, or nothing can be played, the server closes it
- `stopped`: the user turned off the ringing sound before the announcement. Alarms are then done without speech, and chores and events that are due are still announced
- After the message, the device listens as in any conversation. During a running conversation it sends the message right away, and the server waits for a pause

### Firmware

- A small background task asks for the next reminder. It is an option that only the bear and the cat turn on, so other boards do not change
- Try "Alarm off" as another built-in phrase, so that it also works while the alarm rings. Keep it only if the other phrases are heard as well as before
- At the time, Buddy plays the chime or the ringing sound and opens a conversation as with a wake word
- Budget: the firmware has about 210 KB left in its slot, and the lowest free internal memory was about 73 KB

## Tasks

One pull request each. Every task has automated tests.

| # | Task | Repository | Blocked by | Done when |
| --- | --- | --- | --- | --- |
| 17 (#41) | Store reminders and calculate their dates | Server | – | Tests cover every repeat option, both clock changes, month ends, and access by another user |
| 18 (#42) | Reminders page in the console | Server | 17 | Add, change, pause, skip, delete, and undo work in the browser, also at the width of a phone. Early and repeated reminders can be set for each reminder |
| 19 (#43) | Announce reminders and understand the answer | Server | 17 | "Done", "later", "OK", and silence give the right status, in Korean and English |
| 13 (juhgiyo/xiaozhi-esp32#30) | Ask for reminders and start the conversation | Firmware | 19 | The bear announces each kind from idle and during a conversation. "Hey, Buddy" still works, and free memory stays safe |
| 20 (#44) | Test at home for some days | Both | 18, firmware 13 | Early, repeated, and missed reminders work on the real schedule, also with the server off |

Later, if wanted: add reminders by voice, ask "What do I have to do today?", change a single day of a series, import a calendar, stars for finished chores, the mobile app.
