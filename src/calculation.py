"""Author: Dominik Svoboda, C4a, Shift planning
Paralelni vypocet: procesy, sberac vysledku, zapis vysledku a logu.
"""
import multiprocessing as mp
import os
import queue
import threading
import time
from datetime import datetime

from search import search,split_work
from rules import DAYS


def new_folder():
    """Vytvori ve slozce runs novou slozku pro jeden vypocet a vrati jeji cestu."""
    name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + f"_{os.getpid()}"
    path = os.path.join("runs", name)
    while os.path.exists(path):
        path += "x"
    os.makedirs(path)
    return path

def write_log(folder,who,text):
    """Zapise do logu cas, cislo procesu a text a hned je ulozi na disk."""
    with open(os.path.join(folder, f"log_{who}.txt"), "a", encoding="utf-8") as file:
        file.write(f"{datetime.now()} PID {os.getpid()} {text}\n")
        file.flush()
        os.fsync(file.fileno())

def format_table(number,schedule):
    """Prevede rozpis na citelnou tabulku, jeden radek je jeden den."""
    text = f"Rozpis {number}\n"
    for day in range(1,len(schedule)// 2+1):
        day_shift = ", ".join(schedule[day * 2 - 2])
        night_shift = ", ".join(schedule[day * 2 - 1])
        day_label = DAYS[(day - 1) % 7]
        text += f"  den {day:2} {day_label} | denní: {day_shift:25} | noční: {night_shift}\n"
    return text

def worker(worker_id,settings,tasks,next_task,results,running,stop,folder):
    """Prace jednoho procesu: bere si ukoly, hleda rozpisy a posila je do fronty."""
    write_log(folder, worker_id, "start")
    batch_size = 1000
    if settings["limit"] is not None and settings["limit"] < 1000:
        batch_size = settings["limit"]
    while not stop.is_set():
        with next_task.get_lock():
            task_number=next_task.value
            next_task.value += 1
        if task_number >= len(tasks):
            break
        results.put((worker_id,"task",task_number))
        write_log(folder, worker_id, f"starting task {task_number + 1}")
        batch=[]
        for schedule in search(tasks[task_number],settings,running,stop):
            batch.append(schedule)
            if len(batch) == batch_size:
                results.put((worker_id,"solutions",batch))
                batch=[]
        results.put((worker_id,"solutions",batch))
        write_log(folder, worker_id, f"finished task {task_number + 1}")
    results.put((worker_id,"finished",None))
    write_log(folder, worker_id, "end")

class Calculation:
    """Jeden vypocet: spousti procesy, ovlada je a sbira jejich vysledky."""
    def __init__(self,settings):
        """Rozdeli praci, spusti procesy a sberac a pocka, az se vsechny procesy rozbehnou."""
        self.settings = settings
        self.state = "BĚŽÍ"
        self.count=0
        self.elapsed=0
        self.activity={}
        self.found=[]
        self.folder = new_folder()

        self.running= mp.Event()
        self.running.set()
        self.stop= mp.Event()
        self.next_task= mp.Value("i",0)
        self.results= mp.Queue(maxsize=100)
        self.tasks=split_work(settings,settings["procesy"]*20)

        self.processes=[]
        for worker_id in range(settings["procesy"]):
            process=mp.Process(target=worker,daemon=True,args=(
                worker_id,settings,self.tasks,self.next_task,self.results,self.running,self.stop,self.folder
            ))
            process.start()
            self.processes.append(process)

        self.collector = threading.Thread(target=self.collect, daemon=True)
        self.collector.start()

        start = time.time()
        while len(self.activity) < len(self.processes) and time.time() - start < 10:
            time.sleep(0.01)

    def request_stop(self,reason):
        """Rekne vsem procesum, ze maji skoncit, a zapamatuje si duvod."""
        if self.state == "BĚŽÍ":
            self.state = reason
        self.stop.set()
        self.running.set()

    def shut_down(self):
        """Ukonci vypocet a pocka na procesy, zaseknuty proces ukonci nasilim."""
        self.request_stop("UKONČENO")
        self.collector.join(5)
        for process in self.processes:
            process.join(1)
            if process.is_alive():
                process.terminate()

    def pause(self):
        """Pozastavi vsechny procesy."""
        self.running.clear()
        write_log(self.folder, "main", "pause")

    def resume(self):
        """Necha pozastavene procesy pokracovat."""
        self.running.set()
        write_log(self.folder, "main", "resume")

    def print_status(self):
        """Vypise stav vypoctu a co prave dela kazdy pracovnik."""
        state = self.state
        if not self.running.is_set():
            state="PAUZA"
        print(f"{state}, rozpisů: {self.count}, čas: {self.elapsed:.1f} s")
        for worker_id, process in enumerate(self.processes):
            print(f"  pracovník {worker_id}: {self.activity.get(worker_id, 'startuje')}, běží: {process.is_alive()}")

    def collect(self):
        """Vlakno sberace: cte frontu, pocita a uklada rozpisy, hlida LIMIT a TIMEOUT."""
        remaining = len(self.processes)
        last_time = time.time()
        file = open(os.path.join(self.folder,"results.txt"),"w",encoding="utf-8")
        while remaining>0:
            try:
                worker_id,kind,data=self.results.get(timeout=0.2)
            except queue.Empty:
                kind= None

            now = time.time()
            if self.running.is_set():
                self.elapsed+= now-last_time
            last_time = now

            if kind=="task":
                self.activity[worker_id] = f"úkol {data + 1} z {len(self.tasks)}"
            elif kind == "solutions":
                for schedule in data:
                    if self.settings["limit"] is not None and self.count >= self.settings["limit"]:
                        break
                    self.count+=1
                    if self.count<=100:
                        self.found.append(schedule)
                    if self.count <= 10000:
                        file.write(format_table(self.count,schedule))
            elif kind=="finished":
                self.activity[worker_id]="hotovo"
                remaining-=1

            if self.settings["limit"] is not None and self.count >= self.settings["limit"]:
                self.request_stop("LIMIT")
            if self.settings["timeout"] is not None and self.elapsed >= self.settings["timeout"]:
                self.request_stop("TIMEOUT")

        if self.state == "BĚŽÍ":
            self.state = "HOTOVO"
        message = f"{self.state}, rozpisů: {self.count}, čas: {self.elapsed:.1f} s"
        print(message)
        file.write(message + "\n")
        file.close()
        write_log(self.folder,"main",message)
        print("Výsledky:",self.folder)
