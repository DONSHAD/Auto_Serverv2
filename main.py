import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import platform
import os
from datetime import datetime

OS_TYPE = platform.system().lower()
PGM_FLAG = "/tmp/pgm_unlocked.flag"
DRY_RUN = False

MYSQL_CONNECTIONS = {
    "ai-server": ("ai-server", "6yhnmko0"),
    "dashboard": ("dashboard", "1qase4"),
    "dcdash": ("dcdash", "2wsdr5"),
    "ddr5": ("ddr5", "adataddr5@"),
    "spare_parts": ("spare_parts", "6Yhnmko)")
}

LOG_FILE = f"ai_server_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

def write_log(msg):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def run(cmd):
    if DRY_RUN:
        return f"[DRY-RUN] {cmd}"
    r = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    return r.stdout + r.stderr

def log(msg):
    ts = datetime.now().strftime("[%H:%M:%S]")
    line = f"{ts} {msg}"
    text_output.insert(tk.END, line + "\n")
    text_output.see(tk.END)
    write_log(line)

def update_progress(v):
    progress["value"] = v
    app.update_idletasks()

def pgm_already_unlocked():
    return os.path.exists(PGM_FLAG)

def unlock_pgm():
    if pgm_already_unlocked():
        log("PGM já desbloqueada")
        return True

    if OS_TYPE == "linux":
        if DRY_RUN:
            log("[DRY-RUN] Abrir pasta /6.0 TB/Ai-Server/PGM")
            return True

        subprocess.run(["xdg-open", "/6.0 TB/Ai-Server/PGM"])
        confirm = messagebox.askyesno(
            "Passo 1 - Confirmação",
            "A pasta PGM foi aberta e fechada?"
        )

        if confirm:
            open(PGM_FLAG, "w").close()
            log("PGM desbloqueada com confirmação")
            return True

        messagebox.showerror("Bloqueado", "Passo 1 não confirmado.")
        log("PGM não confirmada")
        return False

    messagebox.showinfo(
        "Passo 1 - Ação manual",
        "Abra manualmente:\n6.0 TB → Ai-Server → PGM\n\nAbra e feche a pasta."
    )
    return True

def mysql_service(action):
    cmd = f"service mysql {action}"
    log(cmd)
    log(run(cmd))

def test_schema(name):
    user, pwd = MYSQL_CONNECTIONS[name]
    cmd = f'mysql -u {user} -p{pwd} -e "USE `{name}`; SHOW TABLES;"'
    out = run(cmd)
    if DRY_RUN:
        return True, out
    if "ERROR" in out or "denied" in out.lower():
        return False, out
    return True, out

def autoexecute():
    global DRY_RUN
    text_output.delete("1.0", tk.END)
    progress["value"] = 0

    DRY_RUN = messagebox.askyesno(
        "Modo de Execução",
        "Deseja executar em modo DRY-RUN (simulação)?"
    )

    log("AUTOEXECUTE INICIADO")
    log("Modo: DRY-RUN" if DRY_RUN else "Modo: NORMAL")

    log("Passo 1 - Desbloquear PGM")
    if not unlock_pgm():
        return
    update_progress(25)

    log("Passo 2 - MySQL Service")
    for a in ["stop", "start", "status"]:
        mysql_service(a)
    update_progress(50)

    log("Passo 3 - MySQL Schemas")
    for name in MYSQL_CONNECTIONS:
        log(f"Acessando {name}")
        ok, out = test_schema(name)
        log(out)
        if not ok:
            messagebox.showerror("Erro", f"Falha ao acessar {name}")
            return
    update_progress(80)

    log("Passo 4 - PROFTPD")
    log(run("service proftpd restart"))
    update_progress(100)

    log("AUTOEXECUTE FINALIZADO")
    app.bell()
    messagebox.showinfo("Concluído", "Processo finalizado com sucesso")

app = tk.Tk()
app.title("AI-SERVER TOOLKIT")
app.geometry("950x620")
app.minsize(900, 600)

frame_left = tk.Frame(app, padx=10, pady=10)
frame_left.pack(side="left", fill="y")

frame_right = tk.Frame(app, padx=10, pady=10)
frame_right.pack(side="right", fill="both", expand=True)

ttk.Label(frame_left, text="Passos do Processo", font=("Arial", 12, "bold")).pack(pady=5)

steps = [
    "Passo 1: Desbloquear PGM",
    "Passo 2: Service MySQL",
    "Passo 3: MySQL Schemas",
    "Passo 4: PROFTPD"
]

for s in steps:
    ttk.Label(frame_left, text="• " + s).pack(anchor="w")

ttk.Label(frame_left, text="\nMySQL Service", font=("Arial", 12, "bold")).pack(pady=10)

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
    command=autoexecute
).pack(pady=5)

progress = ttk.Progressbar(frame_right, orient="horizontal", mode="determinate")
progress.pack(fill="x", pady=10)

text_output = tk.Text(frame_right, wrap="word", font=("Consolas", 10))
text_output.pack(fill="both", expand=True)

scrollbar = ttk.Scrollbar(frame_right, orient="vertical", command=text_output.yview)
scrollbar.pack(side="right", fill="y")
text_output.configure(yscrollcommand=scrollbar.set)

app.mainloop()