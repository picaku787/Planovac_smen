"""Author: Dominik Svoboda, C4a, Shift planning
Hledani rozpisu (backtracking) a rozdeleni prace na ukoly.
"""
from itertools import combinations
from rules import RULES ,shift_type, day_name

def doctors_needed(settings,shift_number):
    """Vrati, kolik lekaru sluzba potrebuje (vikend muze mit jiny pocet)."""
    weekend = shift_type(shift_number) + "_vikend"
    if day_name(shift_number) in ["So","Ne"] and weekend in settings["obsazeni"]:
        return settings["obsazeni"][weekend]
    return settings["obsazeni"][shift_type(shift_number)]

def is_valid(schedule, shift_number, settings):
    """Zkontroluje jednu sluzbu v rozpisu podle vsech pravidel."""
    for rule in settings["pravidla"]:
        function = RULES[rule["typ"]]
        if not function(schedule, shift_number, rule, settings):
            return False
    return True

def find_options(schedule,settings):
    """Vrati vsechny skupiny lekaru, ktere jdou dat na dalsi sluzbu."""
    shift_number = len(schedule)
    valid = []
    for group in combinations(settings["lekari"],doctors_needed(settings,shift_number)):
        schedule.append(group)
        if is_valid(schedule, shift_number, settings):
            valid.append(group)
        schedule.pop()
    return valid

def search(schedule, settings, running, stop):
    """Doplnuje rozpis sluzbu po sluzbe a postupne vydava vsechny hotove rozpisy."""
    if len(schedule) == settings["pocet_dni"] * 2:
        yield list(schedule)
        return
    running.wait()
    if stop.is_set():
        return
    for group in find_options(schedule, settings):
        schedule.append(group)
        yield from search(schedule, settings, running, stop)
        schedule.pop()

def split_work(settings,target):
    """Rozdeli praci na ukoly, kazdy ukol je jiny zacatek rozpisu."""
    tasks=[[]]
    while 0 < len(tasks) < target and len(tasks[0]) < settings["pocet_dni"]*2:
        new_tasks=[]
        for schedule in tasks:
            for group in find_options(schedule,settings):
                new_tasks.append(schedule+[group])
        tasks=new_tasks
    return tasks

def find_understaffed_days(settings):
    """Najde dny, ktere nejde obsadit, i kdyz se zkousi kazdy zvlast."""
    without_minimum = dict(settings)
    without_minimum["pravidla"] = []
    for rule in settings["pravidla"]:
        if rule["typ"] != "minimum":
            without_minimum["pravidla"].append(rule)
    understaffed = []
    for day in range(1, settings["pocet_dni"] + 1):
        empty = [()] * (day * 2 - 2)
        possible = False
        for day_shift in find_options(empty, without_minimum):
            if find_options(empty + [day_shift], without_minimum):
                possible = True
        if not possible:
            understaffed.append(day)
    return understaffed
