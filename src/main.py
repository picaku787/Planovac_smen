"""Author: Dominik Svoboda, C4a, Shift planning"""
import json
import multiprocessing as mp

from calculation import Calculation

def start_calculation(path, locks):
    with open(path, encoding="utf-8") as file:
        settings = json.load(file)
    settings["pravidla"] += locks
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
        command = parts[0]
        try:
            if command == "exit":
                if calculation is not None:
                    calculation.shut_down()
                break
            elif command == "start":
                if calculation is not None:
                    calculation.shut_down()
                path = parts[1]
                locks = []
                calculation = start_calculation(path, locks)
            elif calculation is None:
                print("Nejdřív napiš: start config/VO1.json")
            elif command == "status":
                calculation.print_status()
            elif command == "pause":
                calculation.pause()
            elif command == "resume":
                calculation.resume()
            elif command == "restart":
                calculation.shut_down()
                calculation = start_calculation(path, locks)
            else:
                print("Neznámý příkaz")
        except Exception as error:
            print("Chyba:", error)

if __name__ == "__main__":
    mp.freeze_support()
    main()