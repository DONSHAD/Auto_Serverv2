import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import platform
import os
from datetime import datetime
from loguru import logger
import mysql.connector
from concurrent.futures import ThreadPoolExecutor

# ================= CONFIG ================= #

OS_TYPE = platform.system().lower()
PGM_FLAG = "/tmp/pgm_unlocked.flag"

MYSQL_CONNECTIONS = {
    "ai-server": ("ai-server", "6yhnmko0"),
    "dashboard": ("dashboard", "1qase4"),
    "dcdash": ("dcdash", "2wsdr5"),
    "ddr5": ("ddr5", "adataddr5@"),
    "spare_parts": ("spare_parts", "6Yhnmko)")
}

os.makedirs("logs", exist_ok=True)
LOG_FILE = f"logs/ai_server_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logger.add(LOG_FILE)

executor = ThreadPoolExecutor(max_workers=1)

# ================= UTILS ================= #

def log(msg):
    ts = datetime.now().strftime("[%H:%M:%S]")
    line = f"{ts} {msg}"
    text_output.insert(tk.END, line + "\n")
    text_output.see(tk.END)
    logger.info(msg)

def run(cmd_list):
    try:
        result = subprocess.run(
            cmd_list,
            capture_output=True,
            text=True,
            timeout=15
        )
        return result.stdout + result.stderr
    except Exception as e:
        return str(e)

def update_progress(v):
    progress["value"] = v
    app.update_idletasks()

# ================= PGM ================= #

def pgm_already_unlocked():
    return os.path.exists(PGM_FLAG)

def unlock_pgm():
    if pgm_already_unlocked():
        log("PGM já desbloqueada")
        return True

    if OS_TYPE == "linux":
        subprocess.Popen(["xdg-open", "/6.0 TB/Ai-Server/PGM"])

        confirm = messagebox.askyesno(
            "Passo 1",
            "A pasta PGM foi aberta e fechada?"
        )

        if confirm:
            open(PGM_FLAG, "w").close()
            log("PGM desbloqueada")
            return True

        log("PGM não confirmada")
        return False

    messagebox.showinfo(
        "Manual",
        "Abra manualmente:\n6.0 TB → Ai-Server → PGM"
    )
    return True

# ================= MYSQL ================= #

def mysql_service(action):
    log(f"MySQL: {action}")
    out = run(["service", "mysql", action])
    log(out)

def test_schema(name):
    user, pwd = MYSQL_CONNECTIONS[name]

    try:
        conn = mysql.connector.connect(
            host="localhost",
            user=user,
            password=pwd,
            database=name
        )
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES;")
        tables = cursor.fetchall()
        conn.close()

        return True, f"{name}: OK ({len(tables)} tabelas)"

    except Exception as e:
        return False, f"{name}: ERRO → {str(e)}"

# ================= PROCESS ================= #

def autoexecute():
    text_output.delete("1.0", tk.END)
    progress["value"] = 0

    log("AUTOEXECUTE INICIADO")

    steps_total = 4
    step = 0

    # Passo 1 (OK)
    log("Passo 1 - PGM")
    if not unlock_pgm():
        return
    step += 1
    update_progress((step / steps_total) * 100)

    # Passo 2 (OK)
    log("Passo 2 - MySQL Service")
    for action in ["stop", "start", "status"]:
        mysql_service(action)

    step += 1
    update_progress((step / steps_total) * 100)

    # Passo 3 (teste)
    log("Passo 3 - Schemas")

    for name in MYSQL_CONNECTIONS:
        log(f"Acessando {name}")
        ok, out = test_schema(name)
        log(out)

        if not ok:
            messagebox.showerror("Erro", f"Falha no schema: {name}")
            return

    step += 1
    update_progress((step / steps_total) * 100)

    # Passo 4 (OK)
    log("Passo 4 - PROFTPD")
    log(run(["service", "proftpd", "restart"]))

    step += 1
    update_progress((step / steps_total) * 100)

    log("FINALIZADO")
    app.bell()
    messagebox.showinfo("OK", "Processo concluído")

def run_threaded():
    executor.submit(autoexecute)

# ================= UI ================= #

app = tk.Tk()
app.title("AI-SERVER TOOLKIT")
app.geometry("950x620")

frame_left = tk.Frame(app, padx=10, pady=10)
frame_left.pack(side="left", fill="y")

frame_right = tk.Frame(app, padx=10, pady=10)
frame_right.pack(side="right", fill="both", expand=True)

ttk.Label(frame_left, text="Processo", font=("Arial", 12, "bold")).pack(pady=5)

steps = [
    "1. PGM",
    "2. MySQL Service",
    "3. Schemas",
    "4. PROFTPD"
]

for s in steps:
    ttk.Label(frame_left, text="• " + s).pack(anchor="w")

ttk.Label(frame_left, text="\nMySQL", font=("Arial", 12, "bold")).pack(pady=10)

for a in ["status", "start", "stop", "restart"]:
    ttk.Button(
        frame_left,
        text=a.upper(),
        width=22,
        command=lambda x=a: mysql_service(x)
    ).pack(pady=2)

ttk.Label(frame_left, text="\nAUTOEXECUTE", font=("Arial", 12, "bold")).pack(pady=10)

ttk.Button(
    frame_left,
    text="Executar Tudo",
    width=22,
    command=run_threaded
).pack(pady=5)

progress = ttk.Progressbar(frame_right, orient="horizontal", mode="determinate")
progress.pack(fill="x", pady=10)

text_output = tk.Text(frame_right, wrap="word", font=("Consolas", 10))
text_output.pack(fill="both", expand=True)

scrollbar = ttk.Scrollbar(frame_right, command=text_output.yview)
scrollbar.pack(side="right", fill="y")
text_output.configure(yscrollcommand=scrollbar.set)

app.mainloop()