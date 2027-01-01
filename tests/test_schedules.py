"""Author: Dominik Svoboda, C4a, Shift planning
Testy: spusti hledani a porovnaji pocet rozpisu se spravnym vysledkem.
"""
import json
import os
import sys
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from search import find_understaffed_days, search, split_work

def load(name, days):
    """Nacte JSON ze slozky config a nastavi pocet dni."""
    with open(os.path.join(ROOT, "config", name), encoding="utf-8") as file:
        settings = json.load(file)
    settings["pocet_dni"] = days
    return settings

def find_all(settings, beginning):
    """Najde vsechny rozpisy, ktere zacinaji danym zacatkem."""
    running = threading.Event()
    running.set()
    return list(search(beginning, settings, running, threading.Event()))

class TestSchedules(unittest.TestCase):
    """Kontroluje vysledky pro situace ze zadani."""
    def test_vo1(self):
        """VO1 ma presne 4 rozpisy."""
        self.assertEqual(len(find_all(load("VO1.json", 2), [])), 4)

    def test_vt2_three_days(self):
        """VT2 zkracena na 3 dny ma 437 rozpisu."""
        self.assertEqual(len(find_all(load("VT2.json", 3), [])), 437)

    def test_vu3_two_days(self):
        """VU3 zkracena na 2 dny ma 8550 rozpisu."""
        self.assertEqual(len(find_all(load("VU3.json", 2), [])), 8550)

    def test_tasks_give_same_result(self):
        """Rozdeleni prace na ukoly zadny rozpis neztrati ani nezdvoji."""
        settings = load("VT2.json", 3)
        schedules = []
        for task in split_work(settings, 40):
            schedules += find_all(settings, task)
        self.assertEqual(sorted(schedules), sorted(find_all(settings, [])))

    def test_r5x_friday_is_understaffed(self):
        """V R5X nejde obsadit patek (den 5)."""
        self.assertEqual(find_understaffed_days(load("R5X.json", 7)), [5])

if __name__ == "__main__":
    unittest.main()
