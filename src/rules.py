"""Author: Dominik Svoboda, C4a, Shift planning
Pravidla pro rozpis sluzeb a pomocne funkce pro cisla sluzeb.
"""
DAYS = ["Po", "Ut", "St", "Ct", "Pa", "So", "Ne"]

def day_number(shift_number):
    """Vrati cislo dne (pocita se od 1), do ktereho sluzba patri."""
    return shift_number // 2 +1

def shift_type(shift_number):
    """Vrati D pro denni sluzbu (sude cislo), nebo N pro nocni (liche cislo)."""
    if shift_number % 2 == 0:
        return "D"
    return "N"

def day_name(shift_number):
    """Vrati zkratku dne v tydnu, treba Po."""
    return DAYS[(day_number(shift_number)-1) % 7]

def once_per_day(schedule,shift_number,rule,settings):
    """Pravidlo jednou_denne: lekar nesmi mit denni i nocni ve stejny den."""
    if shift_type(shift_number) == "D":
        return True
    for doctor in schedule[shift_number]:
        if doctor in schedule[shift_number-1]:
            return False
    return True

def applies(rule,shift_number):
    """Zjisti, jestli se pravidlo tyka dane sluzby (podle klicu sluzba a dny)."""
    if "sluzba" in rule and rule["sluzba"] != shift_type(shift_number):
        return False
    if "dny" in rule and day_number(shift_number) not in rule["dny"] and day_name(shift_number) not in rule["dny"]:
        return False
    return True

def cannot_work(schedule,shift_number,rule,settings):
    """Pravidlo nemuze: lekar neslouzi v dane dny nebo na danem druhu sluzby."""
    if applies(rule,shift_number) and rule["lekar"] in schedule[shift_number]:
        return False
    return True

def rest_after_night(schedule,shift_number,rule,settings):
    """Pravidlo po_noci_volno: po nocni nesmi jit lekar dalsi den na denni."""
    if shift_type(shift_number) == "N" or shift_number == 0:
        return True
    for doctor in schedule[shift_number]:
        if doctor in schedule[shift_number-1]:
            return False
    return True

def count_shifts(schedule,shift_number,rule):
    """Spocita sluzby lekare od zacatku obdobi (nebo tydne) az po danou sluzbu."""
    start = 0
    if rule.get("obdobi") == "tyden":
        start = shift_number //14 * 14
    count = 0
    for number in range(start,shift_number +1):
        if applies(rule, number) and rule["lekar"] in schedule[number]:
            count += 1
    return count

def maximum (schedule,shift_number,rule,settings):
    """Pravidlo maximum: lekar nesmi mit vic sluzeb, nez urcuje pocet."""
    return count_shifts(schedule, shift_number, rule) <= rule["pocet"]

def minimum (schedule,shift_number,rule,settings):
    """Pravidlo minimum: lekar musi mit na konci obdobi aspon tolik sluzeb, kolik urcuje pocet."""
    end_of_period = shift_number ==settings["pocet_dni"] * 2 - 1
    if rule.get("obdobi") == "tyden" and shift_number % 14 == 13:
        end_of_period= True
    if not end_of_period:
        return True
    return count_shifts(schedule, shift_number, rule) >= rule["pocet"]

def qualification(schedule,shift_number,rule,settings):
    """Pravidlo kvalifikace: na sluzbe musi byt dost lekaru s danou atestaci."""
    if not applies(rule,shift_number):
        return True
    count=0
    for doctor in schedule[shift_number]:
        if rule["obor"] in settings["lekari"][doctor]:
            count += 1
    return count>=rule["pocet"]

def not_together(schedule,shift_number,rule,settings):
    """Pravidlo ne_spolu: dva lekari nesmi byt na stejne sluzbe."""
    if not applies(rule,shift_number):
        return True
    first, second = rule["lekari"]
    return not (first in schedule[shift_number] and second in schedule[shift_number])

def only_with(schedule,shift_number,rule,settings):
    """Pravidlo jen_s: lekar smi slouzit jen s nekym ze seznamu."""
    if rule["lekar"] not in schedule[shift_number]:
        return True
    for colleague in rule["s"]:
        if colleague in schedule[shift_number]:
            return True
    return False

def worked(schedule,rule,day):
    """Zjisti, jestli lekar v dany den slouzil."""
    for number in [day*2-2,day*2-1]:
        if number <len(schedule) and applies(rule,number)and rule["lekar"] in schedule[number]:
            return True
    return False

def max_in_row(schedule,shift_number,rule,settings):
    """Pravidlo max_v_rade: lekar nesmi slouzit vic dni (nebo noci) za sebou, nez urcuje pocet."""
    in_row = 0
    day= day_number(shift_number)
    while day >=1 and worked(schedule,rule,day):
        in_row += 1
        day-=1
    return in_row <= rule["pocet"]

def locked(schedule, shift_number, rule, settings):
    """Pravidlo zamek: na zamcene sluzbe musi byt presne dani lekari."""
    if not applies(rule, shift_number):
        return True
    return set(schedule[shift_number]) == set(rule["lekari"])

RULES = {
    "jednou_denne": once_per_day,
    "nemuze": cannot_work,
    "po_noci_volno": rest_after_night,
    "maximum": maximum,
    "minimum": minimum,
    "kvalifikace": qualification,
    "ne_spolu": not_together,
    "jen_s": only_with,
    "max_v_rade": max_in_row,
    "zamek": locked
}
