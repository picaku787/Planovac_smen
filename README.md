# Plánování směn v malé nemocnici

Program najde všechny přípustné rozpisy denních a nočních služeb lékařů podle pravidel, která si uživatel napíše do souboru JSON. Hledá ve více procesech najednou a dá se za běhu ovládat.

| | |
| --- | --- |
| **Autor** | Dominik Svoboda, třída C4a |
| **Kontakt** | [github.com/picaku787](https://github.com/picaku787) |
| **Škola** | SPŠE Ječná, Praha 2 |
| **Datum** | 1. 1. 2027 |
| **Verze** | 1.0 |
| **Typ práce** | školní projekt do předmětu PV |

## Obsah

1. [Instalace a spuštění](#1-instalace-a-spuštění)
2. [Příkazy](#2-příkazy)
3. [Konfigurace](#3-konfigurace)
4. [Výstupy](#4-výstupy)
5. [Požadavky a jejich splnění](#5-požadavky-a-jejich-splnění)
6. [Architektura](#6-architektura)
7. [Průběh výpočtu](#7-průběh-výpočtu)
8. [Chybové stavy](#8-chybové-stavy)
9. [Testování](#9-testování)
10. [Verze a známá omezení](#10-verze-a-známá-omezení)
11. [Závislosti, autorství a licence](#11-závislosti-autorství-a-licence)
12. [Použití AI](#12-použití-ai)

## 1. Instalace a spuštění

Instalovat se nic nemusí, stačí **Python 3.10 nebo novější**. Program používá jen standardní knihovnu.

- **Dvojklikem:** `bin/run.bat`
- **Z příkazového řádku:** `python src/main.py`

Po spuštění program nic nepočítá a čeká na příkaz. Nejrychlejší vyzkoušení:

```
> start config/VO1.json
HOTOVO, rozpisů: 4, čas: 0.1 s
> show 1
Rozpis 1
  den  1 Po | denní: Adam                      | noční: Barbora
  den  2 Ut | denní: Adam                      | noční: Barbora
> exit
```

## 2. Příkazy

| Příkaz | Co udělá |
| --- | --- |
| `start config/VO1.json` | načte konfiguraci a začne hledat, předchozí výpočet ukončí |
| `status` | ukáže stav, počet nalezených rozpisů, čas a co dělá každý pracovník |
| `pause` | pozastaví všechny procesy |
| `resume` | nechá je pokračovat |
| `restart` | ukončí výpočet, znovu načte stejný JSON i se změnami a začne od začátku |
| `show 3` | vypíše rozpis číslo 3 (pamatuje se prvních 100) |
| `lock 25 1 3` | zamkne dny 1 až 3 z rozpisu 25 a znovu hledá zbytek |
| `unlock` | zruší všechny zámky a hledá znovu |
| `exit` | ukončí výpočet, všechny procesy i program |

### Něco navíc: zamykání dnů

Když se uživateli líbí jen část nalezeného rozpisu, nemusí ho celý zahodit. Příkazem `lock` si vybrané dny nechá a program najde všechny možnosti, jak doplnit ostatní. Zámky se dají přidávat postupně a zůstanou i po `restart`. Zruší je `unlock` nebo nový `start`. Soubor JSON se přitom nemění.

## 3. Konfigurace

Každá situace je jeden soubor JSON ve složce `config`. Pro jinou nemocnici stačí napsat jiný soubor, kód se nemění. Ukázky ze zadání jsou `VO1`, `VT2`, `VU3`, `O4V` a `R5X`.

```json
{
  "pocet_dni": 7,
  "lekari": {"Adam": ["chirurgie"], "Barbora": [], "Cyril": []},
  "obsazeni": {"D": 1, "N": 1},
  "pravidla": [
    {"typ": "jednou_denne"},
    {"typ": "nemuze", "lekar": "Adam", "dny": ["Po", "St"]}
  ],
  "procesy": 4,
  "limit": null,
  "timeout": null
}
```

| Klíč | Povinný | Význam a povolené hodnoty |
| --- | --- | --- |
| `pocet_dni` | ano | počet dní rozpisu, celé číslo od 1. První den je vždy pondělí |
| `lekari` | ano | jména lékařů a seznam jejich atestací, může být prázdný `[]` |
| `obsazeni` | ano | kolik lékařů je na denní `D` a noční `N` službě |
| `obsazeni`: `D_vikend`, `N_vikend` | ne | jiný počet pro sobotu a neděli |
| `pravidla` | ano | seznam pravidel z tabulky níže, může být prázdný `[]` |
| `procesy` | ano | počet pracovních procesů, celé číslo od 1 |
| `limit` | ano | `null`, nebo po kolika rozpisech skončit (celé číslo od 1) |
| `timeout` | ano | `null`, nebo po kolika sekundách skončit (číslo větší než 0) |

**Režimy:** bez omezení jsou `limit` i `timeout` nastavené na `null`. LIMIT N je `"limit": N` a TIMEOUT X je `"timeout": X`. Můžou být nastavené i oba, platí to, co nastane dřív.

### Pravidla

| `typ` | Další klíče | Význam |
| --- | --- | --- |
| `jednou_denne` | | lékař nemá denní i noční ve stejný den |
| `po_noci_volno` | | po noční nejde lékař další den na denní |
| `nemuze` | `lekar` | lékař neslouží ve vybrané dny nebo na vybraném druhu služby |
| `minimum` | `lekar`, `pocet` | lékař má aspoň tolik služeb |
| `maximum` | `lekar`, `pocet` | lékař má nejvýš tolik služeb |
| `kvalifikace` | `obor`, `pocet` | na službě je aspoň tolik lékařů s danou atestací |
| `ne_spolu` | `lekari` (dvě jména) | ti dva nejsou na stejné službě |
| `jen_s` | `lekar`, `s` (seznam jmen) | lékař slouží jen s někým ze seznamu |
| `max_v_rade` | `lekar`, `pocet` | lékař slouží nejvýš tolik dní za sebou |

Pravidla `nemuze`, `minimum`, `maximum`, `kvalifikace`, `ne_spolu` a `max_v_rade` jdou omezit dalšími nepovinnými klíči:

- `"sluzba"`: jen denní `"D"`, nebo jen noční `"N"`
- `"dny"`: názvy `"Po"`, `"Ut"`, `"St"`, `"Ct"`, `"Pa"`, `"So"`, `"Ne"`, nebo čísla dnů, třeba `[8, 9, 10]`
- `"obdobi": "tyden"`: jen u `minimum` a `maximum`, počítá se každý týden zvlášť

Příklad: „Gabriela nesmí mít dvě noční po sobě“ je `{"typ": "max_v_rade", "lekar": "Gabriela", "sluzba": "N", "pocet": 1}`.

## 4. Výstupy

Každý výpočet má vlastní složku `runs/<datum>_<čas>_<číslo procesu>`, takže se dva spuštěné programy nepřepisují.

| Soubor | Obsah |
| --- | --- |
| `results.txt` | nalezené rozpisy jako tabulka (prvních 10 000) a na konci stav, počet a čas |
| `log_main.txt` | pauza, pokračování a konec výpočtu |
| `log_0.txt`, `log_1.txt`, … | činnost jednotlivých pracovníků: start, začátek a konec každého úkolu |

Každý řádek logu má čas a číslo procesu a hned se ukládá na disk (`flush` a `fsync`). Po pádu počítače je tak vidět, co který pracovník dělal naposledy.

## 5. Požadavky a jejich splnění

| Požadavek ze zadání | Řešení |
| --- | --- |
| skutečně paralelní hledání | samostatné procesy (`multiprocessing`), počet je v konfiguraci |
| použitelné pro různé nemocnice | lékaři, obsazení i pravidla jsou v JSON |
| režimy BEZ OMEZENÍ, LIMIT, TIMEOUT | klíče `limit` a `timeout` |
| výpočet nezačne sám | program čeká na `start` |
| ovládání během výpočtu | `status`, `pause`, `resume`, `restart`, `exit` |
| žádná práce se neudělá dvakrát | každý úkol má jiný začátek rozpisu a číslo úkolu se bere pod zámkem |
| záznam činnosti procesů | samostatný log každého pracovníka |
| něco navíc | zamykání dnů z nalezeného rozpisu (`lock`) |

## 6. Architektura

```
bin/run.bat               spuštění dvojklikem
config/                   situace ve formátu JSON
src/main.py               příkazy uživatele, načtení a kontrola konfigurace
src/calculation.py        třída Calculation, pracovní procesy, sběrač, soubory
src/search.py             hledání rozpisů a rozdělení práce na úkoly
src/rules.py              pravidla
tests/test_schedules.py   automatické testy
```

```mermaid
flowchart TB
    U([Uživatel]) -->|příkazy| M
    J[(config/*.json)] --> M
    subgraph H [Hlavní proces]
        M["Hlavní vlákno<br/>main.py"] --> C["Calculation<br/>calculation.py"]
        S["Vlákno sběrač<br/>collect()"]
        C --> S
    end
    subgraph P [Pracovní procesy]
        W1["worker 0"]
        W2["worker 1"]
        W3["worker N"]
    end
    C -->|"Event running, stop"| P
    V["Value next_task<br/>se zámkem"] <--> P
    P -->|"Queue results"| S
    P --> F["search.py + rules.py"]
    S --> R[(runs/results.txt)]
    P --> L[(runs/log_N.txt)]
```

### Jak se hledá

Služby jsou očíslované od nuly: 0 je pondělí denní, 1 pondělí noční, 2 úterý denní. Program zkouší obsadit službu po službě. Po každé hned zkontroluje všechna pravidla, a když je některé porušené, tuhle možnost opustí. Když dojde na konec, má hotový rozpis a vrátí se o krok zpět, aby zkusil další možnost (backtracking).

Každé pravidlo je samostatná funkce a slovník `RULES` ji spojuje s názvem v JSON. Nové pravidlo tedy znamená jednu funkci a jeden řádek ve slovníku.

### Synchronizace

| Prostředek | K čemu je |
| --- | --- |
| `Value` se zámkem (`next_task`) | číslo dalšího úkolu, každý úkol dostane jen jeden proces |
| `Queue` (`results`) | pracovníci přes ni posílají rozpisy v balíčcích po 1000, má nejvýš 100 zpráv, aby se nezaplnila paměť |
| `Event` (`running`) | vypnutý znamená pauzu, všichni na něm čekají |
| `Event` (`stop`) | zapnutý znamená, že mají všichni skončit |
| vlákno sběrač | jako jediné počítá a zapisuje výsledky, takže nepotřebuje další zámek |

Práce se rozdělí aspoň na 20 úkolů na každý proces, pokud jich zadání tolik dovolí. Úkoly jsou různě velké, a kdo skončí dřív, vezme si další.

## 7. Průběh výpočtu

```mermaid
sequenceDiagram
    actor U as Uživatel
    participant M as Hlavní vlákno
    participant S as Sběrač
    participant W as Pracovní procesy
    U->>M: start config/VT2.json
    M->>M: načte a zkontroluje JSON, rozdělí práci na úkoly
    M->>W: spustí procesy
    M->>S: spustí vlákno
    loop dokud jsou úkoly
        W->>W: vezme si číslo úkolu (zámek)
        W->>S: balíčky rozpisů přes frontu
        S->>S: počítá, zapisuje, hlídá LIMIT a TIMEOUT
    end
    U->>M: pause
    M->>W: running vypnout, všichni čekají
    U->>M: resume
    M->>W: running zapnout
    W->>S: finished
    S->>U: HOTOVO, počet rozpisů a čas
```

```mermaid
stateDiagram-v2
    state "BĚŽÍ" as bezi
    state "PAUZA" as pauza
    state "HOTOVO" as hotovo
    state "LIMIT" as limit
    state "TIMEOUT" as timeout
    state "UKONČENO" as ukonceno
    [*] --> bezi: start
    bezi --> pauza: pause
    pauza --> bezi: resume
    bezi --> hotovo: všechny úkoly jsou hotové
    bezi --> limit: nalezeno N rozpisů
    bezi --> timeout: vypršel čas
    bezi --> ukonceno: exit, restart, lock, nový start
    pauza --> ukonceno: exit, restart, lock, nový start
```

Čas strávený v pauze se do času výpočtu ani do TIMEOUTu nepočítá.

## 8. Chybové stavy

Při chybě program vypíše zprávu a čeká na další příkaz, neskončí.

| Zpráva | Příčina | Řešení |
| --- | --- | --- |
| `Nejdřív napiš: start config/VO1.json` | ještě neběžel žádný výpočet | zadat `start` |
| `Nejde spustit: neznám pravidlo …` | překlep v `typ` | opravit podle tabulky pravidel |
| `Nejde spustit: lékař … není v seznamu lékařů` | překlep ve jméně | opravit jméno v pravidle |
| `Nejde spustit: tyto dny nejde obsadit: [5]` | pro uvedené dny není dost lékařů nebo si pravidla odporují | přidat lékaře, nebo uvolnit pravidla |
| `Chyba: … No such file or directory` | soubor neexistuje | opravit cestu, třeba `config/VO1.json` |
| `Chyba: Expecting …` | chyba v zápisu JSON, často chybí čárka nebo závorka | opravit místo uvedené ve zprávě |
| `Chyba: 'pocet'` | v JSON chybí uvedený klíč | doplnit ho |
| `Chyba: list index out of range` | chybí číslo za příkazem, nebo rozpis s tímto číslem není v paměti | zadat příkaz celý, třeba `show 1` |
| `Neznámý příkaz` | překlep v příkazu | viz [Příkazy](#2-příkazy) |
| `HOTOVO, rozpisů: 0` | pravidla dohromady nemají žádné řešení | uvolnit některé pravidlo |

Když jeden z procesů spadne, výpočet se sám neoznačí jako HOTOVO, takže neúplný výsledek nevypadá jako úplný. V `status` je u něj `běží: False` a pomůže `restart`.

## 9. Testování

### Automatické testy

```
python tests/test_schedules.py
```

| Test | Co ověřuje | Výsledek |
| --- | --- | --- |
| `test_vo1` | VO1 má 4 rozpisy | prošel |
| `test_vt2_three_days` | VT2 na 3 dny má 437 rozpisů | prošel |
| `test_vu3_two_days` | VU3 na 2 dny má 8550 rozpisů | prošel |
| `test_tasks_give_same_result` | rozdělení na úkoly žádný rozpis neztratí ani nezdvojí | prošel |
| `test_r5x_friday_is_understaffed` | v R5X nejde obsadit pátek | prošel |

### Situace ze zadání

| Situace | Výsledek |
| --- | --- |
| VO1 | 4 rozpisy |
| VT2 | 4 066 278 rozpisů na celý týden |
| VU3 | na celý týden jsou jich biliony, s `"limit": 10` najde deset rozpisů hned |
| O4V | s `"limit": 1` najde jeden rozpis na 28 dní |
| R5X | rozpis neexistuje, v pátek zbudou dva lékaři a potřeba jsou čtyři |
| VO1 a `lock 1 1 1` | 2 rozpisy |
| VT2 a `lock 7 1 7` | 1 rozpis, tedy přesně ten zamčený |

**Proč je výsledek VO1 správný a úplný:** každý den slouží Adam denní a Barbora noční, nebo naopak. To jsou 2 možnosti na den a 2 × 2 = 4 rozpisy na dva dny. Přesně tolik jich program najde.

Počty u VT2 a VU3 na 2 dny souhlasí i s nezávislým výpočtem jiným postupem.

### Vliv počtu procesů

Celá VT2 na mém počítači, počet rozpisů vyšel pokaždé stejný:

| Procesy | Čas | Zrychlení |
| --- | --- | --- |
| 1 | 38,5 s | 1× |
| 2 | 19,7 s | 2,0× |
| 4 | 14,6 s | 2,6× |

Měřeno před přidáním ukládání výsledků, s ním vyšel čas se čtyřmi procesy 16,3 s. Se čtyřmi procesy už zrychlení není čtyřnásobné hlavně proto, že všechny výsledky jdou přes jednu frontu k jednomu sběrači.

## 10. Verze a známá omezení

**1.0 (1. 1. 2027):** hledání ve více procesech, ovládání za běhu, LIMIT a TIMEOUT, ukládání výsledků a logů, kontrola konfigurace, zamykání dnů, testy.

- Přání, která nejsou závazná (třeba „Ivan preferuje noční“), program nezohledňuje.
- První den rozpisu je vždy pondělí.
- `show` a `lock` znají jen prvních 100 rozpisů. Pořadí se může při každém spuštění lišit, protože procesy posílají výsledky různě rychle.
- Kontrola před spuštěním zkouší každý den zvlášť. Když si pravidla odporují až mezi dny, zjistí se to teprve hledáním a u velkých zadání to trvá dlouho.
- Překlep v názvu dne (`"Pondeli"` místo `"Po"`) program nehlásí a pravidlo se nepoužije.
- Klíče `limit` a `timeout` musí v JSON být, i když mají hodnotu `null`. Když chybí, procesy po spuštění skončí s chybou.

## 11. Závislosti, autorství a licence

- **Knihovny třetích stran:** žádné. Ze standardní knihovny Pythonu se používá `multiprocessing`, `threading`, `queue`, `itertools`, `json`, `os`, `sys`, `time`, `datetime` a `unittest`.
- **Externí služby, databáze a síť:** program je nepoužívá.
- **Autor** projektu a všech jeho částí je Dominik Svoboda, podíl AI je popsaný v další kapitole.
- **Licence:** školní projekt určený ke studijním účelům. K jinému použití je potřeba souhlas autora.
- Jména lékařů jsou smyšlená. Pravidla jsou modelová a nemusí odpovídat zdravotnickým ani pracovněprávním předpisům, proto program není určený pro skutečný provoz.

## 12. Použití AI

Při ladění, testování a tvorbě dokumentace byly jako pomocný nástroj využity nástroje AI.