"""Author: Dominik Svoboda, C4a, Shift planning"""
from itertools import combinations
from rules import RULES ,shift_type, day_name

def doctors_needed(settings,shift_number):
    weekend = shift_type(shift_number) + "_vikend"
    if day_name(shift_number) in ["So","Ne"] and weekend in settings["obsazeni"]:
        return settings["obsazeni"][weekend]
    return settings["obsazeni"][shift_type(shift_number)]

def is_valid(schedule, shift_number, settings):
    for rule in settings["pravidla"]:
        function = RULES[rule["typ"]]
        if not function(schedule, shift_number, rule, settings):
            return False
    return True

def find_options(schedule,settings):
    shift_number = len(schedule)
    valid = []
    for group in combinations(settings["lekari"],doctors_needed(settings,shift_number)):
        schedule.append(group)
        if is_valid(schedule, shift_number, settings):
            valid.append(group)
        schedule.pop()
    return valid

def search(schedule, settings, running, stop):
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
    tasks=[[]]
    while 0 < len(tasks) < target and len(tasks[0]) < settings["pocet_dni"]*2:
        new_tasks=[]
        for schedule in tasks:
            for group in find_options(schedule,settings):
                new_tasks.append(schedule+[group])
        tasks=new_tasks
    return tasks
