import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

import consulta

APP_NAME = "CONSULTAR OPERADORAS"
AUTHOR_URL = "https://daanrox.com"

BG = "#0a0a0f"
CARD = "#13131b"
BORDER = "#23232f"
INPUT_BG = "#0e0e14"
ACCENT = "#d53dff"
ACCENT_HOVER = "#e268ff"
ACCENT_DIM = "#4a1d57"
TEXT = "#f2f2f7"
MUTED = "#8a8a9b"
SUCCESS = "#2ecc71"
DANGER = "#ff5d6c"

FONT = "Segoe UI"
ALL_OPS = "Todas as operadoras"


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class FlatButton(tk.Label):

    def __init__(self, master, text, command, primary=False, danger=False, **kw):
        self.primary = primary
        self.command = command
        self.enabled = True
        if primary:
            self.bg_normal, self.bg_hover, self.fg_normal = ACCENT, ACCENT_HOVER, "#ffffff"
        elif danger:
            self.bg_normal, self.bg_hover, self.fg_normal = CARD, "#3a1620", DANGER
        else:
            self.bg_normal, self.bg_hover, self.fg_normal = CARD, BORDER, TEXT
        super().__init__(
            master, text=text, bg=self.bg_normal, fg=self.fg_normal,
            font=(FONT, 10, "bold"), cursor="hand2", padx=20, pady=9,
            highlightthickness=0 if primary else 1,
            highlightbackground=DANGER if danger else BORDER, **kw,
        )
        self.bind("<Enter>", lambda e: self.enabled and self.config(bg=self.bg_hover))
        self.bind("<Leave>", lambda e: self.enabled and self.config(bg=self.bg_normal))
        self.bind("<Button-1>", lambda e: self.enabled and self.command())

    def set_enabled(self, enabled):
        self.enabled = enabled
        if enabled:
            self.config(bg=self.bg_normal, fg=self.fg_normal, cursor="hand2")
        else:
            self.config(bg=ACCENT_DIM if self.primary else CARD, fg=MUTED, cursor="arrow")


class DarkScrollbar(tk.Canvas):

    def __init__(self, master, command, **kw):
        super().__init__(master, width=10, bg=INPUT_BG, highlightthickness=0, bd=0, **kw)
        self.command = command
        self.first, self.last = 0.0, 1.0
        self.drag_offset = None
        self.hover = False
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self.on_press)
        self.bind("<B1-Motion>", self.on_drag)
        self.bind("<ButtonRelease-1>", self.on_release)
        self.bind("<Enter>", lambda e: self.set_hover(True))
        self.bind("<Leave>", lambda e: self.set_hover(False))

    def set_hover(self, value):
        self.hover = value
        self.redraw()

    def on_release(self, _event):
        self.drag_offset = None
        self.redraw()

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.redraw()

    def thumb(self):
        h = self.winfo_height()
        top = self.first * h
        bottom = max(self.last * h, top + 24)
        return top, bottom

    def redraw(self):
        self.delete("all")
        if self.first <= 0.0 and self.last >= 1.0:
            return
        top, bottom = self.thumb()
        color = ACCENT if (self.hover or self.drag_offset is not None) else ACCENT_DIM
        self.create_rectangle(2, top + 1, 8, bottom - 1, fill=color, outline=color)

    def on_press(self, e):
        top, bottom = self.thumb()
        if top <= e.y <= bottom:
            self.drag_offset = e.y - top
        else:
            self.drag_offset = (bottom - top) / 2
            self.on_drag(e)
        self.redraw()

    def on_drag(self, e):
        if self.drag_offset is None:
            return
        h = max(self.winfo_height(), 1)
        self.command("moveto", (e.y - self.drag_offset) / h)


class ProgressBar(tk.Canvas):
    def __init__(self, master, **kw):
        super().__init__(master, height=8, bg=CARD, highlightthickness=0, bd=0, **kw)
        self.value = 0
        self.bind("<Configure>", lambda e: self.redraw())

    def set(self, value):
        self.value = max(0, min(100, value))
        self.redraw()

    def redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.create_rectangle(0, 0, w, h, fill=BORDER, outline=BORDER)
        if self.value > 0:
            self.create_rectangle(0, 0, w * self.value / 100, h, fill=ACCENT, outline=ACCENT)


def card(master, title):
    outer = tk.Frame(master, bg=BORDER)
    inner = tk.Frame(outer, bg=CARD, padx=20, pady=16)
    inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
    if title:
        tk.Label(inner, text=title.upper(), bg=CARD, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor=tk.W, pady=(0, 10))
    return outer, inner


def bordered(master, focus_color=BORDER):
    frame = tk.Frame(master, bg=focus_color)
    inner = tk.Frame(frame, bg=INPUT_BG)
    inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
    return frame, inner


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.set_icon()
        self.center(940, 800)

        self.is_running = False
        self.stop_requested = False
        self.failed = []
        self.events = queue.Queue()
        self.numeros = consulta.read_numbers()
        self.results = []

        self.setup_styles()
        self.build()
        self.load_list_into_editor()
        self.refresh_results()
        self.show_tab("consulta")
        self.poll_events()

    def set_icon(self):
        try:
            self.root.iconbitmap(resource_path("rox-footer.ico"))
        except Exception:
            pass

    def center(self, w, h):
        x = (self.root.winfo_screenwidth() - w) // 2
        y = max((self.root.winfo_screenheight() - h) // 2 - 20, 0)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox", fieldbackground=INPUT_BG, background=CARD, foreground=TEXT,
            arrowcolor=ACCENT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            selectbackground=INPUT_BG, selectforeground=TEXT, padding=7,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", INPUT_BG)],
            foreground=[("readonly", TEXT)],
            selectbackground=[("readonly", INPUT_BG)],
            selectforeground=[("readonly", TEXT)],
            bordercolor=[("focus", ACCENT)],
            background=[("active", BORDER)],
        )
        style.configure(
            "Dark.Treeview", background=INPUT_BG, fieldbackground=INPUT_BG, foreground=TEXT,
            rowheight=28, borderwidth=0, font=(FONT, 10),
        )
        style.map("Dark.Treeview",
                  background=[("selected", ACCENT_DIM)],
                  foreground=[("selected", "#ffffff")])
        style.configure(
            "Dark.Treeview.Heading", background=CARD, foreground=MUTED, relief="flat",
            borderwidth=0, font=(FONT, 9, "bold"), padding=(10, 8),
        )
        style.map("Dark.Treeview.Heading", background=[("active", BORDER)])
        style.layout("Dark.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

        self.root.option_add("*TCombobox*Listbox.background", INPUT_BG)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.font", (FONT, 10))
        self.root.option_add("*TCombobox*Listbox.borderWidth", 0)

    def build(self):
        main = tk.Frame(self.root, bg=BG, padx=40, pady=26)
        main.pack(fill=tk.BOTH, expand=True)

        header = tk.Frame(main, bg=BG)
        header.pack(fill=tk.X, pady=(0, 14))
        tk.Label(header, text=APP_NAME, bg=BG, fg=TEXT,
                 font=(FONT, 18, "bold")).pack(anchor=tk.W)

        footer = tk.Frame(main, bg=BG)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Frame(footer, bg=BORDER, height=1).pack(fill=tk.X, pady=(0, 10))
        line = tk.Frame(footer, bg=BG)
        line.pack()
        tk.Label(line, text="Desenvolvido por ", bg=BG, fg=MUTED, font=(FONT, 9)).pack(side=tk.LEFT)
        link = tk.Label(line, text="DAANROX", bg=BG, fg=ACCENT, cursor="hand2",
                        font=(FONT, 9, "bold"))
        link.pack(side=tk.LEFT)
        link.bind("<Button-1>", lambda e: webbrowser.open(AUTHOR_URL))
        link.bind("<Enter>", lambda e: link.config(fg=ACCENT_HOVER, font=(FONT, 9, "bold underline")))
        link.bind("<Leave>", lambda e: link.config(fg=ACCENT, font=(FONT, 9, "bold")))

        tabbar = tk.Frame(main, bg=BG)
        tabbar.pack(fill=tk.X, pady=(0, 14))
        tk.Frame(tabbar, bg=BORDER, height=1).pack(side=tk.BOTTOM, fill=tk.X)
        self.tab_buttons = {}
        for key, label in (("consulta", "Consulta"), ("lista", "Lista de números"),
                           ("resultados", "Resultados")):
            holder = tk.Frame(tabbar, bg=BG)
            holder.pack(side=tk.LEFT, padx=(0, 6))
            btn = tk.Label(holder, text=label, bg=BG, fg=MUTED, cursor="hand2",
                           font=(FONT, 10, "bold"), padx=14, pady=8)
            btn.pack()
            bar = tk.Frame(holder, bg=BG, height=2)
            bar.pack(fill=tk.X)
            btn.bind("<Button-1>", lambda e, k=key: self.show_tab(k))
            self.tab_buttons[key] = (btn, bar)

        self.pages = {}
        container = tk.Frame(main, bg=BG)
        container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        for key in ("consulta", "lista", "resultados"):
            self.pages[key] = tk.Frame(container, bg=BG)
        self.build_consulta(self.pages["consulta"])
        self.build_lista(self.pages["lista"])
        self.build_resultados(self.pages["resultados"])

    def show_tab(self, key):
        for k, page in self.pages.items():
            page.pack_forget()
            btn, bar = self.tab_buttons[k]
            btn.config(fg=TEXT if k == key else MUTED)
            bar.config(bg=ACCENT if k == key else BG)
        self.pages[key].pack(fill=tk.BOTH, expand=True)
        if key == "resultados":
            self.refresh_results()
        elif key == "lista" and not self.is_running:
            self.load_list_into_editor()

    def build_consulta(self, page):
        outer, inner = card(page, "Resumo")
        outer.pack(fill=tk.X, pady=(0, 14))
        stats = tk.Frame(inner, bg=CARD)
        stats.pack(fill=tk.X)
        self.stat_vars = {}
        for key, label in (("lista", "Na lista"), ("feitos", "Já consultados"),
                           ("pendentes", "Pendentes")):
            col = tk.Frame(stats, bg=CARD)
            col.pack(side=tk.LEFT, expand=True, fill=tk.X)
            var = tk.StringVar(value="0")
            self.stat_vars[key] = var
            tk.Label(col, textvariable=var, bg=CARD, fg=TEXT,
                     font=(FONT, 20, "bold")).pack(anchor=tk.W)
            tk.Label(col, text=label, bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor=tk.W)

        outer, inner = card(page, "Execução")
        outer.pack(fill=tk.X, pady=(0, 14))
        row = tk.Frame(inner, bg=CARD)
        row.pack(fill=tk.X, pady=(0, 8))
        self.status_var = tk.StringVar(value="Pronto para iniciar")
        tk.Label(row, textvariable=self.status_var, bg=CARD, fg=TEXT,
                 font=(FONT, 10)).pack(side=tk.LEFT)
        self.progress_var = tk.StringVar(value="0%")
        tk.Label(row, textvariable=self.progress_var, bg=CARD, fg=ACCENT,
                 font=(FONT, 10, "bold")).pack(side=tk.RIGHT)
        self.progress = ProgressBar(inner)
        self.progress.pack(fill=tk.X, pady=(0, 16))

        buttons = tk.Frame(inner, bg=CARD)
        buttons.pack(fill=tk.X)
        self.start_button = FlatButton(buttons, "INICIAR", self.start_automation, primary=True)
        self.start_button.pack(side=tk.LEFT, padx=(0, 10))
        self.stop_button = FlatButton(buttons, "PARAR", self.stop_automation)
        self.stop_button.pack(side=tk.LEFT)
        self.stop_button.set_enabled(False)
        FlatButton(buttons, "Ver resultados", lambda: self.show_tab("resultados")).pack(side=tk.RIGHT)

    def build_lista(self, page):
        outer, inner = card(page, "Lista de números")
        outer.pack(fill=tk.BOTH, expand=True)
        frame, box = bordered(inner)
        frame.pack(fill=tk.BOTH, expand=True)
        self.text_area = tk.Text(
            box, bg=INPUT_BG, fg=TEXT, insertbackground=ACCENT, relief=tk.FLAT,
            font=("Consolas", 11), wrap=tk.NONE, padx=12, pady=10, borderwidth=0,
            highlightthickness=0, selectbackground=ACCENT, selectforeground="#ffffff",
            undo=True,
        )
        sb = DarkScrollbar(box, command=self.text_area.yview)
        self.text_area.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        actions = tk.Frame(inner, bg=CARD)
        actions.pack(fill=tk.X, pady=(12, 0), side=tk.BOTTOM, before=frame)
        FlatButton(actions, "Salvar lista", self.save_list, primary=True).pack(side=tk.LEFT, padx=(0, 10))
        FlatButton(actions, "Recarregar", self.load_list_into_editor).pack(side=tk.LEFT, padx=(0, 10))
        FlatButton(actions, "Limpar lista", self.clear_list, danger=True).pack(side=tk.LEFT)
        self.count_var = tk.StringVar()
        tk.Label(actions, textvariable=self.count_var, bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(side=tk.RIGHT)

    def build_resultados(self, page):
        outer, inner = card(page, "Resultados")
        outer.pack(fill=tk.BOTH, expand=True)

        filters = tk.Frame(inner, bg=CARD)
        filters.pack(fill=tk.X, pady=(0, 10))

        sframe, sbox = bordered(filters)
        sframe.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        tk.Label(sbox, text="Buscar", bg=INPUT_BG, fg=MUTED,
                 font=(FONT, 9)).pack(side=tk.LEFT, padx=(10, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.apply_filter())
        entry = tk.Entry(sbox, textvariable=self.search_var, bg=INPUT_BG, fg=TEXT,
                         insertbackground=ACCENT, relief=tk.FLAT, font=(FONT, 10),
                         highlightthickness=0, selectbackground=ACCENT)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7, padx=(0, 10))
        entry.bind("<FocusIn>", lambda e: sframe.config(bg=ACCENT))
        entry.bind("<FocusOut>", lambda e: sframe.config(bg=BORDER))

        self.op_var = tk.StringVar(value=ALL_OPS)
        self.op_combo = ttk.Combobox(filters, textvariable=self.op_var, values=[ALL_OPS],
                                     state="readonly", width=24, font=(FONT, 10),
                                     style="Dark.TCombobox")
        self.op_combo.pack(side=tk.LEFT)
        self.op_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())

        frame, box = bordered(inner)
        frame.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(box, columns=("numero", "operadora"), show="headings",
                                 style="Dark.Treeview", selectmode="browse")
        self.tree.heading("numero", text="NÚMERO", anchor=tk.W)
        self.tree.heading("operadora", text="OPERADORA", anchor=tk.W)
        self.tree.column("numero", width=260, anchor=tk.W)
        self.tree.column("operadora", width=480, anchor=tk.W)
        self.tree.tag_configure("odd", background="#101017")
        sb = DarkScrollbar(box, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        actions = tk.Frame(inner, bg=CARD)
        actions.pack(fill=tk.X, pady=(12, 0), side=tk.BOTTOM, before=frame)
        FlatButton(actions, "Atualizar", self.refresh_results).pack(side=tk.LEFT, padx=(0, 10))
        FlatButton(actions, "Abrir resultado.txt", self.open_result).pack(side=tk.LEFT, padx=(0, 10))
        FlatButton(actions, "Zerar resultados", self.clear_results, danger=True).pack(side=tk.LEFT)
        self.result_count_var = tk.StringVar()
        tk.Label(actions, textvariable=self.result_count_var, bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(side=tk.RIGHT)

    def load_list_into_editor(self):
        try:
            with open(consulta.path("lista.txt"), "r", encoding="utf-8") as f:
                content = f.read()
        except FileNotFoundError:
            content = ""
        except Exception as e:
            messagebox.showerror("Erro", "Erro ao carregar lista.txt:\n" + str(e))
            return
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", content)
        self.numeros = consulta.read_numbers()
        self.update_count()

    def write_list(self):
        content = self.text_area.get("1.0", tk.END).strip()
        with open(consulta.path("lista.txt"), "w", encoding="utf-8") as f:
            f.write(content)
        self.numeros = consulta.read_numbers()
        self.update_count()

    def save_list(self):
        try:
            self.write_list()
        except Exception as e:
            messagebox.showerror("Erro", "Não foi possível salvar:\n" + str(e))
            return
        messagebox.showinfo("Sucesso", "Lista salva com sucesso.")

    def clear_list(self):
        if self.is_running:
            messagebox.showwarning("Aviso", "Aguarde a consulta terminar.")
            return
        if messagebox.askyesno("Limpar lista", "Deseja apagar todos os números da lista?"):
            self.text_area.delete("1.0", tk.END)
            try:
                self.write_list()
            except Exception as e:
                messagebox.showerror("Erro", str(e))

    def update_count(self):
        n = len(self.numeros)
        self.count_var.set(f"{n} {'número' if n == 1 else 'números'}")
        self.update_stats()

    def update_stats(self):
        if not hasattr(self, "stat_vars"):
            return
        done = {n for n, _ in consulta.read_results()}
        pend = [n for n in self.numeros if n not in done]
        self.stat_vars["lista"].set(str(len(self.numeros)))
        self.stat_vars["feitos"].set(str(len(self.numeros) - len(pend)))
        self.stat_vars["pendentes"].set(str(len(pend)))

    def refresh_results(self):
        self.results = consulta.read_results()
        ops = sorted({op for _, op in self.results}, key=str.lower)
        self.op_combo.config(values=[ALL_OPS] + ops)
        if self.op_var.get() not in [ALL_OPS] + ops:
            self.op_var.set(ALL_OPS)
        self.apply_filter()
        self.update_stats()

    def apply_filter(self):
        text = self.search_var.get().strip().lower()
        term = "".join(ch for ch in text if ch.isdigit())
        op = self.op_var.get()
        self.tree.delete(*self.tree.get_children())
        shown = 0
        for num, oper in self.results:
            if op != ALL_OPS and oper != op:
                continue
            if text and not ((term and term in num) or text in oper.lower()):
                continue
            self.tree.insert("", tk.END, values=(num, oper),
                             tags=("odd",) if shown % 2 else ())
            shown += 1
        total = len(self.results)
        plural = "s" if total != 1 else ""
        self.result_count_var.set(
            f"{shown} de {total} resultado{plural}" if shown != total
            else f"{total} resultado{plural}")

    def open_result(self):
        p = consulta.path("resultado.txt")
        if os.path.exists(p):
            os.startfile(p)
        else:
            messagebox.showinfo("Resultado", "Ainda não existe um resultado.txt.")

    def clear_results(self):
        if self.is_running:
            messagebox.showwarning("Aviso", "Aguarde a consulta terminar.")
            return
        if not self.results:
            messagebox.showinfo("Resultados", "O arquivo de resultados já está vazio.")
            return
        if messagebox.askyesno(
                "Zerar resultados",
                f"Isso apagará os {len(self.results)} resultados salvos em resultado.txt.\n\n"
                "Esta ação não pode ser desfeita. Deseja continuar?", icon="warning"):
            try:
                open(consulta.path("resultado.txt"), "w", encoding="utf-8").close()
            except Exception as e:
                messagebox.showerror("Erro", str(e))
                return
            self.refresh_results()

    def update_progress(self, value, total):
        pct = int(value / total * 100) if total else 0
        self.progress_var.set(f"{pct}%")
        self.progress.set(pct)

    def start_automation(self):
        if self.is_running:
            return
        try:
            self.write_list()
        except Exception as e:
            messagebox.showerror("Erro", "Não foi possível salvar a lista:\n" + str(e))
            return
        if not self.numeros:
            messagebox.showerror("Erro", "A lista de números está vazia. Preencha a aba Lista de números.")
            return
        key = consulta.read_key()
        if not key:
            messagebox.showerror("Erro", "Coloque a chave da API do Anti-Captcha no arquivo chave.txt, ao lado do programa.")
            return
        done = {n for n, _ in consulta.read_results()}
        pending = [n for n in dict.fromkeys(self.numeros) if n not in done]
        if not pending:
            messagebox.showinfo("Consulta", "Todos os números da lista já estão em resultado.txt.")
            return
        self.is_running = True
        self.stop_requested = False
        self.failed = []
        self.start_button.set_enabled(False)
        self.stop_button.set_enabled(True)
        self.status_var.set("Iniciando...")
        self.update_progress(0, len(pending))
        threading.Thread(target=self.run_automation, args=(key, pending), daemon=True).start()

    def stop_automation(self):
        if not self.is_running:
            return
        self.stop_requested = True
        self.status_var.set("Cancelando após a consulta atual...")

    def poll_events(self):
        try:
            while True:
                fn, args = self.events.get_nowait()
                fn(*args)
        except queue.Empty:
            pass
        self.root.after(100, self.poll_events)

    def post(self, fn, *args):
        self.events.put((fn, args))

    def on_result(self, numero, operadora):
        with open(consulta.path("resultado.txt"), "a", encoding="utf-8") as f:
            f.write(f"{numero}|{operadora}\n")
        self.post(self.refresh_results)

    def on_fail(self, numero, motivo):
        self.failed.append((numero, motivo))

    def run_automation(self, key, numeros):
        total = len(numeros)
        consultor = consulta.Consultor(
            key,
            on_status=lambda m: self.post(self.status_var.set, m),
            should_stop=lambda: self.stop_requested,
        )
        error = None
        interrompido = None
        try:
            interrompido = consultor.run(
                numeros,
                on_progress=lambda i, t: self.post(self.update_progress, i, t),
                on_result=self.on_result,
                on_fail=self.on_fail,
            )
        except Exception as e:
            error = str(e)
        self.is_running = False
        self.post(self.on_finished, total, error, interrompido)

    def on_finished(self, total, error=None, interrompido=None):
        self.start_button.set_enabled(True)
        self.stop_button.set_enabled(False)
        self.refresh_results()
        if error:
            self.status_var.set("Erro durante a execução")
            messagebox.showerror("Erro", error)
            return
        if interrompido:
            self.status_var.set("Execução interrompida")
            messagebox.showwarning(
                "Execução interrompida",
                interrompido + "\n\nOs números já consultados foram salvos. "
                "Resolva o problema e clique em INICIAR para continuar de onde parou.")
            return
        if self.stop_requested:
            self.status_var.set("Execução cancelada")
            return
        self.update_progress(total, total)
        if self.failed:
            self.status_var.set(f"Concluído com {len(self.failed)} falha(s)")
            detail = "\n".join(f"{n}: {m}" for n, m in self.failed[:15])
            more = f"\n... e mais {len(self.failed) - 15}" if len(self.failed) > 15 else ""
            messagebox.showwarning(
                "Concluído com falhas",
                "Estes números não foram gravados (rode novamente para tentar de novo):\n\n"
                + detail + more)
        else:
            self.status_var.set("Tarefa concluída")
            messagebox.showinfo("Concluído", "Consulta finalizada. Veja a aba Resultados.")

    def on_closing(self):
        if self.is_running:
            if not messagebox.askokcancel("Sair", "A consulta está em andamento. Deseja parar e sair?"):
                return
            self.stop_requested = True
        self.root.destroy()


def main():
    root = tk.Tk()
    app = App(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
