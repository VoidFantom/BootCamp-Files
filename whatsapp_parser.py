"""
WhatsApp Chat Parser
---------------------
Reads a raw WhatsApp .txt export and turns it into a clean list of
structured messages: [{sender, timestamp, date, time, message}, ...]

Handles:
- Android format:  31/12/23, 11:59 PM - Name: message
- iOS format:       [31/12/23, 11:59:59 PM] Name: message
- Multi-line messages (continuation lines get merged into the previous message)
- System/notification lines with no sender (encryption notice, "X added Y", etc.)
- Hidden U+200E marks that WhatsApp sometimes inserts before timestamps
"""

import re
from datetime import datetime

# --- Regex patterns for the two export formats -----------------------------

ANDROID_PATTERN = re.compile(
    r'^(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2}(?:\s?[APap][Mm])?)\s-\s([^:]+):\s(.*)$'
)

IOS_PATTERN = re.compile(
    r'^\[(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2}(?::\d{2})?\s?[APap][Mm]?)\]\s([^:]+):\s(.*)$'
)

# System messages have a timestamp but no "Name:" part
ANDROID_SYSTEM_PATTERN = re.compile(
    r'^(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2}(?:\s?[APap][Mm])?)\s-\s(.*)$'
)
IOS_SYSTEM_PATTERN = re.compile(
    r'^\[(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2}(?::\d{2})?\s?[APap][Mm]?)\]\s(.*)$'
)

# Common date formats to try when normalizing (India exports are usually DD/MM/YY)
DATE_FORMATS = [
    "%d/%m/%y", "%d/%m/%Y",
    "%m/%d/%y", "%m/%d/%Y",  # fallback in case export is US-formatted
]


def _clean_line(line: str) -> str:
    """Strip invisible unicode marks WhatsApp sometimes injects."""
    return line.replace("\u200e", "").replace("\u200f", "").rstrip("\n")


def _parse_date(date_str: str):
    """Try known date formats, return a datetime.date or None if all fail."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None


def parse_whatsapp_chat(raw_text: str):
    """
    Parses raw WhatsApp export text into a list of structured messages.

    Returns:
        List[dict] with keys: sender, date (ISO string or None), time,
        raw_timestamp, message. System messages have sender=None.
    """
    messages = []
    current = None  # holds the message dict currently being built

    for raw_line in raw_text.splitlines():
        line = _clean_line(raw_line)
        if not line.strip():
            continue

        matched = False

        for pattern, has_sender in [
            (ANDROID_PATTERN, True),
            (IOS_PATTERN, True),
            (ANDROID_SYSTEM_PATTERN, False),
            (IOS_SYSTEM_PATTERN, False),
        ]:
            m = pattern.match(line)
            if not m:
                continue

            matched = True
            if current:
                messages.append(current)

            if has_sender:
                date_str, time_str, sender, text = m.groups()
            else:
                date_str, time_str, text = m.groups()
                sender = None

            parsed_date = _parse_date(date_str)
            current = {
                "sender": sender.strip() if sender else None,
                "date": parsed_date.isoformat() if parsed_date else None,
                "time": time_str.strip(),
                "raw_timestamp": f"{date_str}, {time_str}",
                "message": text.strip(),
            }
            break

        if not matched:
            # Continuation of a multi-line message (or unparseable junk)
            if current:
                current["message"] += "\n" + line
            # else: line before any timestamp was found — safely ignore

    if current:
        messages.append(current)

    return messages


def parse_whatsapp_file(file_path: str):
    """Convenience wrapper: reads a .txt file and parses it."""
    with open(file_path, "r", encoding="utf-8") as f:
        raw_text = f.read()
    return parse_whatsapp_chat(raw_text)


# --- Quick manual test when run directly ------------------------------------

if __name__ == "__main__":
    sample = """12/31/23, 11:59 PM - Messages and calls are end-to-end encrypted.
12/31/23, 11:59 PM - Rahul: Hey, I'll return your deposit by the 5th of next month
1/1/24, 9:15 AM - Priya: ok sounds good
1/1/24, 9:16 AM - Priya: also don't forget you said you'd fix the
leaking tap this weekend
1/2/24, 6:30 PM - Rahul: yes on it, will get plumber by Friday"""

    parsed = parse_whatsapp_chat(sample)
    for msg in parsed:
        print(msg)