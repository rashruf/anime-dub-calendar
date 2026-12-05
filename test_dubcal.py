"""Tests voor uitgestelde afleveringen. Draaien met: python -m unittest test_dubcal"""
import unittest
from datetime import datetime, timezone

import dubcal

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
UNKNOWN = "0001-01-01T00:00:00Z"


def entry(ep, date, **extra):
    return {"route": "heavy-knight", "english": "Heavy Knight", "episodeNumber": ep,
            "episodeDate": date, "airingStatus": "aired", **extra}


def events(items):
    ics = dubcal.build_ics(items).replace("\r\n ", "")
    return [block for block in ics.split("BEGIN:VEVENT")[1:]]


class DelayedEpisodes(unittest.TestCase):
    def test_delayed_episode_moves_to_the_week_it_comes_back(self):
        items = [
            entry(20, "2026-11-26T16:00:00Z"),
            entry(21, "2026-12-03T16:00:00Z", airingStatus="delayed-air", delayedText="Delayed",
                  delayedFrom="2026-12-03T16:00:00Z", delayedUntil="2026-12-10T16:00:00Z"),
            entry(21, "2026-12-10T16:00:00Z", airingStatus="upcoming"),
            entry(22, "2026-12-17T16:00:00Z", airingStatus="upcoming"),
        ]
        picked = dubcal.pick_releases(items, NOW)
        self.assertEqual([(it["episodeNumber"], it["episodeDate"][:10]) for it, _ in picked],
                         [(20, "2026-11-26"), (21, "2026-12-10"), (22, "2026-12-17")])
        ep21 = events(items)[1]
        self.assertIn("DTSTART:20261210T160000Z", ep21)
        self.assertNotIn("⏸", ep21)
        self.assertIn("stond eerst gepland op 03-12-2026 16:00 UTC", ep21)

    def test_unknown_new_date_takes_the_next_listed_slot_and_keeps_the_pause_sign(self):
        items = [
            entry(21, "2026-12-03T16:00:00Z", airingStatus="delayed-air", delayedText="Delayed",
                  delayedFrom=UNKNOWN, delayedUntil=UNKNOWN),
            entry(21, "2026-12-10T16:00:00Z", airingStatus="upcoming", delayedText="Delayed",
                  delayedFrom=UNKNOWN, delayedUntil=UNKNOWN),
        ]
        ep21 = events(items)[0]
        self.assertIn("DTSTART:20261210T160000Z", ep21)
        self.assertIn("SUMMARY:⏸ Heavy Knight", ep21)
        self.assertIn("Nieuwe datum is een schatting", ep21)

    def test_delay_text_outside_the_hold_does_not_mark_the_episode(self):
        item = entry(22, "2026-12-17T16:00:00Z", delayedText="Delayed",
                     delayedFrom="2026-12-03T16:00:00Z", delayedUntil="2026-12-10T16:00:00Z")
        self.assertFalse(dubcal.held_back(item))
        self.assertNotIn("⏸", events([item])[0])

    def test_only_listing_is_the_missed_slot(self):
        items = [entry(21, "2026-12-03T16:00:00Z", airingStatus="delayed-air", delayedText="Delayed")]
        ep21 = events(items)[0]
        self.assertIn("DTSTART:20261203T160000Z", ep21)
        self.assertIn("SUMMARY:⏸ Heavy Knight", ep21)


if __name__ == "__main__":
    unittest.main()
