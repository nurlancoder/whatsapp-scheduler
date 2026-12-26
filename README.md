# WhatsApp Scheduler

A desktop app that sends WhatsApp messages at a chosen date and time through WhatsApp Web. Built with Python and Tkinter. The interface is in Azerbaijani.

## Features

- Schedule a message for an exact date and time; each job is sent once
- Jobs are stored in `data/jobs.json`, so they survive a restart
- Phone number, date, time and message are validated before a job is saved
- Local Azerbaijani numbers such as `0501234567` are converted to `+994…`
- Job list with statuses: `pending`, `sent`, `failed`, `cancelled`
- Pending jobs can be cancelled
- Group messages, using the group ID from the invite link
- Activity log in `data/app.log`

## Requirements

- Python 3.9+ with Tkinter (on Debian/Ubuntu: `sudo apt install python3-tk`)
- A default browser already signed in to [WhatsApp Web](https://web.whatsapp.com)

## Getting started

```bash
git clone https://github.com/nurlancoder/whatsapp-scheduler.git
cd whatsapp-scheduler
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## How it works

A background thread checks the saved jobs every 15 seconds and sends the ones that are due. Sending is handled by [`pywhatkit`](https://pypi.org/project/pywhatkit/), which opens WhatsApp Web and simulates the key press.

```text
main.py                 Entry point
scheduler_app/
  models.py             ScheduledMessage data model
  validators.py         Phone, date, time and message checks
  storage.py            JSON persistence
  scheduler.py          Background scheduler
  sender.py             pywhatkit wrapper
  gui.py                Tkinter interface
tests/                  Unit tests
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The 22 tests cover validation, storage and scheduling, including that a job is sent exactly once. `pywhatkit` is mocked, so no message is sent.

## Limitations

- The computer must be on and unlocked at the scheduled time, and the keyboard should not be in use while a message is being sent.
- This is browser automation, not the official WhatsApp API. WhatsApp may restrict accounts that send automated messages, so keep the volume low.

## License

MIT. See [LICENSE](LICENSE). This project is a restructured version of an earlier single-file script, and the original copyright notice is kept.
