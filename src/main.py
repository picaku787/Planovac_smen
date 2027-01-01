"""Author: Dominik Svoboda, C4a, Shift planning"""
import json
import multiprocessing as mp

from calculation import Calculation, format_table
from search import find_understaffed_days
from rules import RULES

def check_settings(settings):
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
    with open(path, encoding="utf-8") as file:
        settings = json.load(file)
    settings["pravidla"] += locks
    error = check_settings(settings)
    if error is not None:
        print("Nejde spustit:", error)
        return None
    return Calculation(settings)

def main():
    calculation = None
    path = ""
    locks = []
    print("Příkazy: start config/VO1.json, status, pause, resume, restart, exit")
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
                case _:
                    print("Neznámý příkaz")
        except Exception as error:
            print("Chyba:", error)

if __name__ == "__main__":
    mp.freeze_support()
    main()