import json
import os
import sys
import tkinter as tk
from datetime import datetime, timedelta
from pathlib import Path
from tkinter import messagebox, ttk

APP_NAME = "Countdown"
MAX_ITEMS = 3
MIN_SCALE = 0.70
MAX_SCALE = 1.80
DEFAULT_SCALE = 1.0
GREEN = "#64ff70"
DARK = "#080d12"
PANEL = "#101820"
MUTED = "#9aa7b3"
DIVIDER = "#34414b"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def app_data_dir():
    base = os.getenv("LOCALAPPDATA") or str(Path.home())
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


SETTINGS_FILE = app_data_dir() / "settings.json"


def default_items():
    now = datetime.now().replace(microsecond=0)
    return [
        {"title": "项目上线", "target": (now + timedelta(days=12, hours=8, minutes=35, seconds=42)).strftime(DATE_FORMAT)},
        {"title": "周末出发", "target": (now + timedelta(days=3, hours=16, minutes=20, seconds=9)).strftime(DATE_FORMAT)},
        {"title": "年度目标", "target": (now + timedelta(days=31, hours=5, minutes=48, seconds=17)).strftime(DATE_FORMAT)},
    ]


def load_settings():
    fallback = {
        "items": default_items(),
        "scale": DEFAULT_SCALE,
        "x": 120,
        "y": 100,
        "topmost": False,
    }
    try:
        if SETTINGS_FILE.exists():
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            items = data.get("items", [])
            valid = []
            for item in items[:MAX_ITEMS]:
                title = str(item.get("title", "")).strip()
                target = str(item.get("target", ""))
                datetime.strptime(target, DATE_FORMAT)
                if title:
                    valid.append({"title": title, "target": target})
            if valid:
                fallback["items"] = valid
            fallback["scale"] = max(MIN_SCALE, min(MAX_SCALE, float(data.get("scale", DEFAULT_SCALE))))
            fallback["x"] = int(data.get("x", 120))
            fallback["y"] = int(data.get("y", 100))
            fallback["topmost"] = bool(data.get("topmost", False))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    return fallback


def save_json(data):
    temp = SETTINGS_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(SETTINGS_FILE)


class SettingsDialog(tk.Toplevel):
    def __init__(self, master, items, on_save):
        super().__init__(master)
        self.title("倒计时设置")
        self.configure(bg=DARK)
        self.resizable(True, True)
        self.minsize(720, 280)
        self.transient(master)
        self.grab_set()
        self.on_save = on_save
        self.rows = []

        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Dark.TButton", background="#1b2731", foreground="white", padding=(12, 8), borderwidth=0)
        style.map("Dark.TButton", background=[("active", "#283946")])
        style.configure("Green.TButton", background=GREEN, foreground="#061009", padding=(15, 8), borderwidth=0)
        style.map("Green.TButton", background=[("active", "#83ff8d")])

        outer = tk.Frame(self, bg=DARK, padx=22, pady=20)
        outer.pack(fill="both", expand=True)

        tk.Label(outer, text="倒计时设置", bg=DARK, fg="white", font=("Microsoft YaHei UI", 18, "bold")).pack(anchor="w")
        tk.Label(
            outer,
            text="最多 3 项。目标时间格式：年-月-日 时:分:秒，只能保存未来时间。",
            bg=DARK,
            fg=MUTED,
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", pady=(4, 16))

        self.list_frame = tk.Frame(outer, bg=DARK)
        self.list_frame.pack(fill="x")

        # Create the footer controls before loading rows. add_row() refreshes the
        # interface, so self.add_button must already exist at that point.
        self.error_label = tk.Label(outer, text="", bg=DARK, fg="#ff7373", font=("Microsoft YaHei UI", 9))
        self.error_label.pack(anchor="w", pady=(10, 0))

        footer = tk.Frame(outer, bg=DARK)
        footer.pack(fill="x", pady=(14, 0))
        self.add_button = ttk.Button(footer, text="＋ 添加项目", style="Dark.TButton", command=self.add_row)
        self.add_button.pack(side="left")
        ttk.Button(footer, text="取消", style="Dark.TButton", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(footer, text="确认并保存", style="Green.TButton", command=self.save).pack(side="right")

        # Load all saved items only after every control has been initialized.
        for item in items[:MAX_ITEMS]:
            self.rows.append({
                "title": tk.StringVar(value=item["title"]),
                "target": tk.StringVar(value=item["target"]),
            })
        if not self.rows:
            self.rows.append({
                "title": tk.StringVar(value="倒计时 1"),
                "target": tk.StringVar(value=(datetime.now().replace(microsecond=0) + timedelta(days=1)).strftime(DATE_FORMAT)),
            })

        self.refresh_rows()
        self.update_idletasks()
        x = master.winfo_x() + max(20, (master.winfo_width() - self.winfo_width()) // 2)
        y = master.winfo_y() + max(20, (master.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")
        self.focus_force()

    def add_row(self, title="", target=""):
        if len(self.rows) >= MAX_ITEMS:
            return
        if not target:
            target = (datetime.now().replace(microsecond=0) + timedelta(days=1)).strftime(DATE_FORMAT)
        row = {
            "title": tk.StringVar(value=title or f"倒计时 {len(self.rows) + 1}"),
            "target": tk.StringVar(value=target),
        }
        self.rows.append(row)
        self.refresh_rows()

    def delete_row(self, index):
        if len(self.rows) <= 1:
            self.error_label.config(text="至少保留一个倒计时项目。")
            return
        self.rows.pop(index)
        self.refresh_rows()

    def move_row(self, index, step):
        target = index + step
        if 0 <= target < len(self.rows):
            self.rows[index], self.rows[target] = self.rows[target], self.rows[index]
            self.refresh_rows()

    def refresh_rows(self):
        for child in self.list_frame.winfo_children():
            child.destroy()

        tk.Label(self.list_frame, text="标题", bg=DARK, fg=MUTED, font=("Microsoft YaHei UI", 9)).grid(row=0, column=0, sticky="w", padx=(0, 8))
        tk.Label(self.list_frame, text="目标日期和时间", bg=DARK, fg=MUTED, font=("Microsoft YaHei UI", 9)).grid(row=0, column=1, sticky="w")

        for index, row in enumerate(self.rows):
            line = tk.Frame(self.list_frame, bg=PANEL, padx=10, pady=10)
            line.grid(row=index + 1, column=0, columnspan=3, sticky="ew", pady=4)

            title_entry = tk.Entry(
                line, textvariable=row["title"], width=19, bg="#18232c", fg="white",
                insertbackground=GREEN, relief="flat", font=("Microsoft YaHei UI", 10)
            )
            title_entry.pack(side="left", ipady=7, padx=(0, 8))

            target_entry = tk.Entry(
                line, textvariable=row["target"], width=22, bg="#18232c", fg="white",
                insertbackground=GREEN, relief="flat", font=("Consolas", 10)
            )
            target_entry.pack(side="left", ipady=7, padx=(0, 8))

            controls = tk.Frame(line, bg=PANEL)
            controls.pack(side="left")
            for text, command, enabled in (
                ("↑", lambda i=index: self.move_row(i, -1), index > 0),
                ("↓", lambda i=index: self.move_row(i, 1), index < len(self.rows) - 1),
                ("删除", lambda i=index: self.delete_row(i), True),
            ):
                button = tk.Button(
                    controls, text=text, command=command, bg="#24323d", fg="white",
                    activebackground="#344856", activeforeground="white", relief="flat",
                    bd=0, padx=8, pady=6, font=("Microsoft YaHei UI", 9), cursor="hand2"
                )
                button.pack(side="left", padx=2)
                if not enabled:
                    button.config(state="disabled", disabledforeground="#64717b")

        self.add_button.config(state="normal" if len(self.rows) < MAX_ITEMS else "disabled")

    def save(self):
        output = []
        now = datetime.now()
        for index, row in enumerate(self.rows, start=1):
            title = row["title"].get().strip()
            target_text = row["target"].get().strip()
            if not title:
                self.error_label.config(text=f"第 {index} 项缺少标题。")
                return
            if len(title) > 24:
                self.error_label.config(text=f"第 {index} 项标题不能超过 24 个字符。")
                return
            try:
                target = datetime.strptime(target_text, DATE_FORMAT)
            except ValueError:
                self.error_label.config(text=f"第 {index} 项时间格式不正确，应为 2027-01-31 18:30:00。")
                return
            if target <= now:
                self.error_label.config(text=f"第 {index} 项只能输入未来日期和时间。")
                return
            output.append({"title": title, "target": target.strftime(DATE_FORMAT)})

        self.on_save(output)
        self.destroy()


class CountdownApp:
    def __init__(self):
        self.settings = load_settings()
        self.items = self.settings["items"]
        self.scale = self.settings["scale"]
        self.drag_origin = None
        self.blink_visible = True
        self.closed = False

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.configure(bg=DARK)
        self.root.overrideredirect(True)
        self.root.attributes("-alpha", 0.92)
        self.root.attributes("-topmost", self.settings.get("topmost", False))
        self.root.protocol("WM_DELETE_WINDOW", self.exit_app)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = max(-200, min(int(self.settings.get("x", 120)), screen_w - 200))
        y = max(0, min(int(self.settings.get("y", 100)), screen_h - 100))
        self.root.geometry(f"+{x}+{y}")

        self.panel = tk.Frame(self.root, bg=DARK, bd=1, relief="solid", highlightthickness=1, highlightbackground="#50606e")
        self.panel.pack(fill="both", expand=True)

        self.menu = tk.Menu(
            self.root, tearoff=False, bg="#111a22", fg="white",
            activebackground="#2b3c49", activeforeground=GREEN,
            bd=0, relief="flat", font=("Microsoft YaHei UI", 10)
        )
        self.menu.add_command(label="设置", command=self.open_settings)
        self.menu.add_separator()
        self.menu.add_command(label="退出", command=self.exit_app)

        self.bind_tree(self.panel)
        self.render()
        self.tick()
        self.blink_tick()

    def bind_tree(self, widget):
        widget.bind("<ButtonPress-1>", self.start_drag)
        widget.bind("<B1-Motion>", self.drag_window)
        widget.bind("<ButtonRelease-1>", self.end_drag)
        widget.bind("<Button-3>", self.show_menu)
        widget.bind("<Control-MouseWheel>", self.zoom)
        for child in widget.winfo_children():
            self.bind_tree(child)

    def render(self):
        for child in self.panel.winfo_children():
            child.destroy()

        self.row_widgets = []
        large_size = max(28, int(66 * self.scale))
        title_size = max(10, int(14 * self.scale))
        unit_size = max(9, int(15 * self.scale))
        pad_x = max(18, int(30 * self.scale))
        pad_y = max(10, int(16 * self.scale))

        for index, item in enumerate(self.items):
            row = tk.Frame(self.panel, bg=DARK, padx=pad_x, pady=pad_y)
            row.pack(fill="x")

            title = tk.Label(
                row, text=item["title"], bg=DARK, fg=GREEN,
                anchor="w", font=("Microsoft YaHei UI", title_size, "bold")
            )
            title.pack(fill="x", pady=(0, max(2, int(4 * self.scale))))

            time_frame = tk.Frame(row, bg=DARK)
            time_frame.pack(fill="x")

            groups = []
            widths = [4, 3, 3, 3]
            units = ["天", "小时", "分钟", "秒"]
            for col, (width, unit) in enumerate(zip(widths, units)):
                group = tk.Frame(time_frame, bg=DARK)
                group.grid(row=0, column=col, sticky="w", padx=(0, max(15, int(26 * self.scale))))
                number = tk.Label(
                    group, text="000", width=width, anchor="e", bg=DARK, fg=GREEN,
                    font=("Consolas", large_size, "bold"), padx=0, pady=0
                )
                number.pack(side="left")
                unit_label = tk.Label(
                    group, text=unit, bg=DARK, fg=GREEN,
                    font=("Microsoft YaHei UI", unit_size, "bold"), padx=max(2, int(4 * self.scale))
                )
                unit_label.pack(side="left", anchor="s", pady=(0, max(5, int(10 * self.scale))))
                groups.append((number, unit_label))

            self.row_widgets.append({"row": row, "title": title, "groups": groups})

            if index < len(self.items) - 1:
                divider = tk.Frame(self.panel, bg=DIVIDER, height=1)
                divider.pack(fill="x", padx=pad_x)

        self.bind_tree(self.panel)
        self.root.update_idletasks()

    def current_parts(self, target_text):
        target = datetime.strptime(target_text, DATE_FORMAT)
        delta = target - datetime.now()
        overdue = delta.total_seconds() <= 0
        total = int(abs(delta.total_seconds()))
        days, total = divmod(total, 86400)
        hours, total = divmod(total, 3600)
        minutes, seconds = divmod(total, 60)
        return overdue, days, hours, minutes, seconds

    def tick(self):
        if self.closed:
            return
        for item, widgets in zip(self.items, self.row_widgets):
            try:
                overdue, days, hours, minutes, seconds = self.current_parts(item["target"])
            except ValueError:
                overdue, days, hours, minutes, seconds = False, 0, 0, 0, 0

            values = [f"{days:03d}", f"{hours:02d}", f"{minutes:02d}", f"{seconds:02d}"]
            if overdue:
                values[0] = "−" + values[0]

            visible = not overdue or self.blink_visible
            color = GREEN if visible else DARK
            widgets["title"].config(fg=color)
            for (number, unit), value in zip(widgets["groups"], values):
                number.config(text=value, fg=color)
                unit.config(fg=color)

        self.root.after(200, self.tick)

    def blink_tick(self):
        if self.closed:
            return
        self.blink_visible = not self.blink_visible
        self.root.after(500, self.blink_tick)

    def start_drag(self, event):
        self.drag_origin = (event.x_root, event.y_root, self.root.winfo_x(), self.root.winfo_y())

    def drag_window(self, event):
        if not self.drag_origin:
            return
        start_x, start_y, win_x, win_y = self.drag_origin
        self.root.geometry(f"+{win_x + event.x_root - start_x}+{win_y + event.y_root - start_y}")

    def end_drag(self, _event):
        self.drag_origin = None
        self.save_settings()

    def show_menu(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def zoom(self, event):
        change = 0.05 if event.delta > 0 else -0.05
        new_scale = max(MIN_SCALE, min(MAX_SCALE, round(self.scale + change, 2)))
        if new_scale != self.scale:
            self.scale = new_scale
            self.render()
            self.save_settings()
        return "break"

    def open_settings(self):
        SettingsDialog(self.root, [dict(item) for item in self.items], self.apply_settings)

    def apply_settings(self, items):
        self.items = items
        self.settings["items"] = items
        self.render()
        self.save_settings()

    def save_settings(self):
        try:
            data = {
                "items": self.items,
                "scale": self.scale,
                "x": self.root.winfo_x(),
                "y": self.root.winfo_y(),
                "topmost": bool(self.settings.get("topmost", False)),
            }
            save_json(data)
        except OSError:
            pass

    def exit_app(self):
        if self.closed:
            return
        self.closed = True
        self.save_settings()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    try:
        CountdownApp().run()
    except Exception as exc:
        try:
            messagebox.showerror("Countdown", f"程序发生错误：\n{exc}")
        except Exception:
            print(exc, file=sys.stderr)
