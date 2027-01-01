"""Author: Dominik Svoboda, C4a, Shift planning
Ovladani programu: nacteni JSON, kontrola nastaveni a prikazy uzivatele.
Pri spusteni se program prepne do hlavni slozky projektu, aby nasel config a runs.
"""
import json
import multiprocessing as mp
import os

from calculation import Calculation, format_table
from search import find_understaffed_days
from rules import RULES

def check_settings(settings):
    """Zkontroluje nastaveni z JSON, vrati text chyby, nebo None."""
    for rule in settings["pravidla"]:
        if rule["typ"] not in RULES:
            return f"neznám pravidlo {rule['typ']}"
        names = rule.get("lekari", []) + rule.get("s", [])
        if "lekar" in rule:
            names.append(rule["lekar"])
        for name in names:
            if name not in settings["lekari"]:
                return f"lékař {name} není v seznamu lékařů"
    understaffed = find_understaffed_days(settings)
    if understaffed:
        return f"tyto dny nejde obsadit: {understaffed}"
    return None

def start_calculation(path, locks):
    """Nacte JSON, prida zamky, zkontroluje nastaveni a spusti vypocet."""
    with open(path, encoding="utf-8") as file:
        settings = json.load(file)
    settings["pravidla"] += locks
    error = check_settings(settings)
    if error is not None:
        print("Nejde spustit:", error)
        return None
    return Calculation(settings)

def create_locks(schedule, first_day, last_day):
    """Vyrobi z rozpisu zamky pro dny od first_day do last_day."""
    locks = []
    for day in range(first_day, last_day + 1):
        day_shift = list(schedule[day * 2 - 2])
        night_shift = list(schedule[day * 2 - 1])
        locks.append({"typ": "zamek", "dny": [day], "sluzba": "D", "lekari": day_shift})
        locks.append({"typ": "zamek", "dny": [day], "sluzba": "N", "lekari": night_shift})
    return locks

def main():
    """Cte prikazy uzivatele a podle nich ovlada vypocet."""
    calculation = None
    path = ""
    locks = []
    print("Příkazy: start config/VO1.json, status, pause, resume, restart, show 1, lock 1 1 2, unlock, exit")
    while True:
        parts = input("> ").split()
        if not parts:
            continue
        try:
            match parts[0]:
                case "exit":
                    if calculation is not None:
                        calculation.shut_down()
                    break
                case "start":
                    if calculation is not None:
                        calculation.shut_down()
                    path = parts[1]
                    locks = []
                    calculation = start_calculation(path, locks)
                case _ if calculation is None:
                    print("Nejdřív napiš: start config/VO1.json")
                case "status":
                    calculation.print_status()
                case "pause":
                    calculation.pause()
                case "resume":
                    calculation.resume()
                case "restart":
                    calculation.shut_down()
                    calculation = start_calculation(path, locks)
                case "show":
                    number = int(parts[1])
                    print(format_table(number, calculation.found[number - 1]))
                case "lock":
                    schedule = calculation.found[int(parts[1]) - 1]
                    locks += create_locks(schedule, int(parts[2]), int(parts[3]))
                    calculation.shut_down()
                    calculation = start_calculation(path, locks)
                case "unlock":
                    locks = []
                    calculation.shut_down()
                    calculation = start_calculation(path, locks)
                case _:
                    print("Neznámý příkaz")
        except Exception as error:
            print("Chyba:", error)

if __name__ == "__main__":
    mp.freeze_support()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    main()
