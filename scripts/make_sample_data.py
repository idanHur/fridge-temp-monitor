"""Write made-up logger data into samples/. Run: python scripts/make_sample_data.py

The same output every time. The week matches the dates in Summer's email.
"""

import math
import random
from datetime import datetime, timedelta
from pathlib import Path

SAMPLES = Path(__file__).parents[1] / "samples"
START = datetime(2026, 9, 10, 6, 0)
END = datetime(2026, 9, 17, 6, 0)
STEP = timedelta(minutes=15)

BRANCHES = [
    "Tel Aviv", "Jerusalem", "Haifa", "Rishon LeZion", "Netanya", "Ashdod",
    "Beersheba", "Petah Tikva", "Holon", "Herzliya", "Rehovot", "Kfar Saba",
]
OLD_HAIFA_LOGGER = "TL-1005"  # records Fahrenheit
MOVED_AT = datetime(2026, 9, 14, 6, 0)


def fridges() -> list[tuple[str, str, str]]:
    """(logger, branch, fridge). Every branch has two or three."""
    found = []
    for index, branch in enumerate(BRANCHES):
        names = ["Dairy", "Walk-in"] + (["Cream cakes"] if index % 2 == 0 else [])
        for name in names:
            found.append((f"TL-{1000 + len(found) + 1}", branch, name))
    return found


def times():
    time = START
    while time <= END:
        yield time
        time += STEP


def normal(random_: random.Random, base: float, time: datetime, index: int) -> float:
    """A healthy fridge: the compressor cycles, and now and then a door is opened."""
    if 7 <= time.hour <= 18 and index % 97 == 40:
        return round(base + random_.uniform(3.5, 5.0), 1)
    return round(base + 0.3 * math.sin(index / 2) + random_.uniform(-0.15, 0.15), 1)


def readings(logger: str, branch: str, fridge: str):
    """(time, temperature as the logger writes it) for one logger."""
    random_ = random.Random(logger)
    base = random_.uniform(2.8, 3.8)
    for index, time in enumerate(times()):
        value = normal(random_, base, time, index)
        if (branch, fridge) == ("Rishon LeZion", "Dairy"):
            slow = (time - (END - timedelta(days=2))) / timedelta(days=2)
            value = round(value + max(slow, 0) * 4.5, 1)
        if (branch, fridge) == ("Ashdod", "Walk-in"):
            if datetime(2026, 9, 15, 11) <= time < datetime(2026, 9, 15, 13):
                value = round(value + 3.0, 1)
        if (branch, fridge) == ("Jerusalem", "Dairy"):
            if datetime(2026, 9, 14, 9) <= time < datetime(2026, 9, 14, 12):
                continue
        if (branch, fridge) == ("Netanya", "Dairy") and time == datetime(2026, 9, 13, 14):
            yield time, "ERR"
            continue
        yield time, f"{value * 9 / 5 + 32:.1f}" if logger == OLD_HAIFA_LOGGER else f"{value:.1f}"


def combined_sheet() -> str:
    """The way Summer pastes it: one sheet with logger, branch and fridge added."""
    lines = ["Logger,Branch,Fridge,Time,Temp"]
    for logger, branch, fridge in fridges():
        moves = (branch, fridge) == ("Tel Aviv", "Walk-in")
        for time, value in readings(logger, branch, fridge):
            name = "Display 2" if moves and time >= MOVED_AT else fridge
            lines.append(f"{logger},{branch},{name},{time:%Y-%m-%d %H:%M},{value}")
    return "\n".join(lines) + "\n"


def new_logger_file() -> str:
    """A raw logger file (time and temperature only) from a logger the app has not seen.

    Laid out unlike the sheet: semicolons, temperature first, day/month/year.
    It holds a door opening, a gap, a failed reading and a fridge that is warming.
    """
    random_ = random.Random("TL-0999")
    lines = ["Temperature (°C);Date/Time"]
    for index, time in enumerate(times()):
        if datetime(2026, 9, 13, 1) <= time < datetime(2026, 9, 13, 5):
            continue  # gap
        value = normal(random_, 3.4, time, index)
        warming = (time - datetime(2026, 9, 16, 6)) / timedelta(days=1)
        value = round(value + max(warming, 0) * 4.0, 1)
        text = "ERR" if time == datetime(2026, 9, 12, 10) else f"{value:.1f}".replace(".", ",")
        lines.append(f"{text};{time:%d/%m/%Y %H:%M}")
    return "\n".join(lines) + "\n"


def main() -> None:
    SAMPLES.mkdir(exist_ok=True)
    for name, text in [("twelve_branches.csv", combined_sheet()), ("TL-0999.csv", new_logger_file())]:
        (SAMPLES / name).write_text(text, encoding="utf-8-sig", newline="\n")
        print(f"samples/{name}: {text.count(chr(10)) - 1} rows")


if __name__ == "__main__":
    main()
