import flet as ft
import threading
import json
import os
import time
import asyncio
import queue
import winreg
from autoclicker_simple import SimpleFitnessAutoClicker
import db_utils
import hwid_utils
import mss
import win32gui
import webbrowser
from pynput import keyboard
import winsound
import update_manager

CONFIG_FILE = "config.json"

def play_sound_start():
    try: winsound.PlaySound("SystemDefault", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except: pass

def play_sound_stop():
    try: winsound.PlaySound("SystemExit", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except: pass

def play_sound_toggle():
    try: winsound.PlaySound("SystemQuestion", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except: pass

class ClickerState:
    def __init__(self):
        self.running = False
        self.mode = 1
        self.instance = None
        self.thread = None
        self.key_interval = 0.4
        self.global_interval = 0.15
    
    def create_instance(self, mode=None):
        if mode is None: mode = self.mode
        self.mode = mode
        self.instance = SimpleFitnessAutoClicker(mode=mode, key_interval=self.key_interval, global_interval=self.global_interval)
        return self.instance
    
    def update_settings(self, k_int, g_int):
        self.key_interval = k_int
        self.global_interval = g_int
        if self.instance: self.instance.update_timings(k_int, g_int)

clicker_state = ClickerState()

hotkey_callbacks = {'toggle': None, 'switch_mode': None, 'page': None}
hotkey_listener = None
overlay_callbacks = {"increment_key": None}

def on_hotkey_toggle():
    if hotkey_callbacks['toggle']: hotkey_callbacks['toggle'](None)

def on_hotkey_switch_mode():
    if hotkey_callbacks['switch_mode']: hotkey_callbacks['switch_mode'](None)

def setup_hotkeys():
    global hotkey_listener
    def on_press(key):
        try:
            if key == keyboard.Key.f9 or key == keyboard.Key.f10: on_hotkey_toggle()
            elif key == keyboard.Key.f11: on_hotkey_switch_mode()
        except: pass
    hotkey_listener = keyboard.Listener(on_press=on_press)
    hotkey_listener.start()
    return hotkey_listener

def find_game_window():
    def callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if any(x in title for x in ["GTA", "Malinovka", "SAMP"]): windows.append(hwnd)
    windows = []
    win32gui.EnumWindows(callback, windows)
    return windows[0] if windows else None

def run_clicker_thread(log_callback, mode):
    clicker_state.running = True
    if clicker_state.instance is None or clicker_state.instance.mode != mode:
        clicker_state.create_instance(mode)
    
    clicker_state.instance.update_timings(clicker_state.key_interval, clicker_state.global_interval)
    clicker_state.instance.running = True
    clicker_state.instance.set_logger(log_callback)
    
    log_callback(f"Started: Mode {mode}")
    
    local_sct = None
    try:
        local_sct = mss.mss()
        clicker_state.instance.sct = local_sct
    except Exception as e:
        log_callback(f"Error: {e}")
        clicker_state.running = False
        return
    
    error_count = 0
    check_count = 0
    while clicker_state.running:
        try:
            screenshot = local_sct.grab(local_sct.monitors[1])
            if screenshot is None:
                error_count += 1
                if error_count >= 10: break
                time.sleep(0.1); continue
            
            error_count = 0
            check_count += 1
            highlighted_idx, points = clicker_state.instance.run_check(screenshot)
            
            if highlighted_idx is not None:
                try:
                    key = clicker_state.instance.keys[highlighted_idx]
                    log_callback(f"[DEBUG] Обнаружена кнопка #{highlighted_idx} ({key})")
                    press_result = clicker_state.instance.press_key(key)
                    if press_result:
                        log_callback(f"[OK] Нажата: {key}")
                        if overlay_callbacks["increment_key"]: overlay_callbacks["increment_key"]()
                    else:
                        log_callback(f"[FAIL] Не удалось нажать {key} (cooldown или ошибка)")
                except Exception as e:
                    log_callback(f"[ERROR] Ошибка при нажатии: {e}")
            elif check_count % 100 == 0:
                log_callback(f"[DEBUG] Проверено {check_count} кадров, подсветки нет")
            time.sleep(0.05)
        except Exception as e:
            log_callback(f"[ERROR] Ошибка в цикле: {e}")
            time.sleep(0.5)
            try: local_sct = mss.mss(); clicker_state.instance.sct = local_sct
            except: pass
    
    clicker_state.running = False
    if clicker_state.instance: clicker_state.instance.running = False
    log_callback("Stopped")

# --- UI / UX DESIGN (FIXED) ---

def main(page: ft.Page):
    page.title = "Cassius Fitness"
    page.window_width = 750
    page.window_height = 650
    page.window_resizable = False
    # Жёстко фиксируем размер: мин=макс, чтобы нельзя было растягивать/ужимать
    page.window_min_width = 750
    page.window_max_width = 750
    page.window_min_height = 650
    page.window_max_height = 650
    page.bgcolor = "#ffffff"
    page.scroll = ft.ScrollMode.ADAPTIVE
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    
    page.fonts = {
        "Inter": "https://github.com/rsms/inter/raw/master/docs/font-files/Inter-Regular.woff2",
        "Inter-Medium": "https://github.com/rsms/inter/raw/master/docs/font-files/Inter-Medium.woff2",
        "Inter-Bold": "https://github.com/rsms/inter/raw/master/docs/font-files/Inter-Bold.woff2"
    }
    page.theme = ft.Theme(font_family="Inter")

    C = {
        "bg": "#ffffff",
        "panel": "#f8f9fa",
        "surface": "#ffffff",
        "surface_alt": "#f3f4f6",
        "border": "#e5e7eb",
        "text_primary": "#1f2937",
        "text_secondary": "#6b7280",
        "accent": "#4f46e5",       # Indigo-600 (более профессиональный, чем ярко-фиолетовый)
        "accent_alt": "#0ea5e9",   # Sky-500
        "success": "#10b981",
        "error": "#ef4444",
        "muted": "#f9fafb"
    }

    # --- HELPER ДЛЯ ПРОЗРАЧНОСТИ (FIX) ---
    def hex_with_opacity(opacity: float, hex_color: str) -> str:
        """Добавляет прозрачность к hex цвету без использования ft.colors"""
        hex_color = hex_color.lstrip("#")
        alpha = int(opacity * 255)
        return f"#{alpha:02x}{hex_color}"

    # --- CONFIG ---
    def load_config():
        defaults = {'key': '', 'treadmill_mode': 1, 'speed_key': 0.4, 'speed_global': 0.15}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                    for k, v in defaults.items():
                        if k not in data: data[k] = v
                    return data
            except: pass
        return defaults
    
    def save_config(**kwargs):
        cfg = load_config()
        for k, v in kwargs.items(): cfg[k] = v
        with open(CONFIG_FILE, 'w') as f: json.dump(cfg, f)

    cfg = load_config()
    clicker_state.key_interval = float(cfg.get('speed_key', 0.4))
    clicker_state.global_interval = float(cfg.get('speed_global', 0.15))

    # --- OVERLAY ---
    overlay_state = {"running": False, "start_ts": 0.0, "key_count": 0, "mode_label": "—"}
    overlay_lock = threading.Lock()
    overlay_q = {"queue": None, "thread": None}
    
    # Thread-safe page update lock
    page_update_lock = threading.Lock()

    def format_duration(seconds: float) -> str:
        total = int(seconds)
        return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}"

    def append_log(msg):
        try:
            ts = time.strftime('%H:%M')
            color = C["text_secondary"]
            if "Error" in msg: color = C["error"]
            elif "Started" in msg or "Stopped" in msg: color = C["text_primary"]
            
            # Check if log_view is properly attached to page
            if log_view.page is None:
                print(f"[WARNING] log_view not attached to page, skipping log: {msg}")
                return
            
            log_view.controls.insert(
                0,
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text(ts, size=11, color=C["text_secondary"], font_family="Inter"),
                            ft.Text(
                                msg,
                                size=12,
                                color=color,
                                font_family="Inter-Medium",
                                selectable=True,
                                no_wrap=False,
                            ),
                        ],
                        spacing=10,
                    ),
                    padding=ft.padding.symmetric(vertical=2),
                ),
            )
            if len(log_view.controls) > 50: log_view.controls.pop()
            
            # Thread-safe page update
            with page_update_lock:
                try:
                    page.update()
                except Exception as e:
                    print(f"[WARNING] Could not update page: {e}")
        except Exception as e:
            print(f"[ERROR] append_log failed: {e}")

    # --- MODERN COMPACT OVERLAY (DYNAMIC ISLAND STYLE) ---
    def start_tk_overlay():
        if overlay_q["thread"] and overlay_q["thread"].is_alive(): return
        overlay_q["queue"] = queue.Queue()

        def tk_worker(q_obj: queue.Queue):
            try:
                import tkinter as tk
                import ctypes
                # Включаем High-DPI (убирает мыло и пикселизацию)
                try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
                except: pass
            except: return
            
            root = tk.Tk()
            root.overrideredirect(True) # Убираем рамки окна
            root.attributes("-topmost", True) # Всегда поверх
            
            # ЦВЕТА (Совпадают с темой приложения)
            BG_COLOR = "#09090b"  # Почти черный (Zinc 950)
            BORDER_COLOR = "#27272a" # Рамка (Zinc 800)
            TEXT_WHITE = "#f4f4f5"
            TEXT_GRAY = "#a1a1aa"
            ACCENT_GREEN = "#10b981" # Emerald

            # СТИЛИЗАЦИЯ ОКНА
            root.configure(bg=BORDER_COLOR) # Цвет рамки (фон окна)
            
            # Внутренний контейнер (создает эффект рамки в 1px)
            # Отступаем по 1px с каждой стороны
            main_frame = tk.Frame(root, bg=BG_COLOR)
            main_frame.pack(fill="both", expand=True, padx=1, pady=1)

            # --- ЛЕЙАУТ (Горизонтальная строка) ---
            # Структура: [STATUS ●]  [TIME]  [MODE | KEYS]
            
            # 1. Status Indicator (Зеленая точка + текст)
            status_frame = tk.Frame(main_frame, bg=BG_COLOR)
            status_frame.pack(side="left", padx=(12, 5))
            
            lbl_dot = tk.Label(status_frame, text="●", fg=ACCENT_GREEN, bg=BG_COLOR, font=("Segoe UI", 10))
            lbl_dot.pack(side="left")
            
            lbl_status = tk.Label(status_frame, text="ACTIVE", fg=ACCENT_GREEN, bg=BG_COLOR, font=("Segoe UI", 8, "bold"))
            lbl_status.pack(side="left", padx=(2, 0))

            # Разделитель
            tk.Frame(main_frame, bg="#3f3f46", width=1, height=14).pack(side="left", padx=8, pady=8)

            # 2. Таймер (Самый крупный и яркий)
            lbl_time = tk.Label(main_frame, text="00:00:00", fg=TEXT_WHITE, bg=BG_COLOR, font=("Consolas", 11, "bold"))
            lbl_time.pack(side="left")

            # Разделитель
            tk.Frame(main_frame, bg="#3f3f46", width=1, height=14).pack(side="left", padx=8, pady=8)

            # 3. Инфо (Режим и клики)
            lbl_info = tk.Label(main_frame, text="M1 | 0", fg=TEXT_GRAY, bg=BG_COLOR, font=("Segoe UI", 9))
            lbl_info.pack(side="left", padx=(0, 12))

            # --- ГЕОМЕТРИЯ ---
            # Ставим по центру сверху (или можно переместить чуть ниже)
            root.update_idletasks() # Просчитать размеры
            width = root.winfo_reqwidth()
            height = root.winfo_reqheight()
            
            screen_width = root.winfo_screenwidth()
            x = int((screen_width - width) / 2)
            y = 15 # Отступ сверху экрана
            
            root.geometry(f"{width}x{height}+{x}+{y}")
            
            # Прозрачность (Опционально, 0.95 выглядит солидно)
            try: root.attributes("-alpha", 0.95)
            except: pass

            def poll():
                try:
                    while True:
                        data = q_obj.get_nowait()
                        if data == "STOP": root.destroy(); return
                        if isinstance(data, dict):
                            # Обновляем данные
                            lbl_time.config(text=data.get("time"))
                            # Форматируем строку: "Mode 1" -> "M1" для компактности
                            mode_short = "M1" if "1" in str(data.get("mode")) else "M2"
                            lbl_info.config(text=f"{mode_short} | {data.get('keys')}")
                except queue.Empty: pass
                root.after(100, poll) # Обновление чаще (10fps) для плавности

            poll()
            root.mainloop()

        overlay_q["thread"] = threading.Thread(target=tk_worker, args=(overlay_q["queue"],), daemon=True)
        overlay_q["thread"].start()

    async def overlay_loop():
        while True:
            try:
                with overlay_lock:
                    if not overlay_state["running"]: break
                    elapsed = format_duration(time.time() - overlay_state["start_ts"])
                    if overlay_q["queue"]:
                        try: overlay_q["queue"].put_nowait({
                            "time": elapsed, 
                            "mode": overlay_state["mode_label"].split(":")[0].strip(),
                            "keys": overlay_state["key_count"]
                        })
                        except: pass
                    
                    # Check if controls are attached before updating
                    if stat_time.page is None or stat_keys.page is None:
                        print("[WARNING] Stat controls not attached, stopping overlay_loop")
                        break
                    
                    stat_time.value = elapsed
                    stat_keys.value = str(overlay_state["key_count"])
                
                # Thread-safe page update
                with page_update_lock:
                    try:
                        page.update()
                    except Exception as e:
                        print(f"[WARNING] overlay_loop update failed: {e}")
                        break
            except Exception as e:
                print(f"[ERROR] overlay_loop exception: {e}")
                break
            await asyncio.sleep(0.5)

    def overlay_increment_key():
        with overlay_lock: overlay_state["key_count"] += 1

    def start_overlay(mode_label):
        with overlay_lock:
            overlay_state.update({"running": True, "start_ts": time.time(), "key_count": 0, "mode_label": mode_label})
        start_tk_overlay()
        page.run_task(overlay_loop)

    def stop_overlay():
        with overlay_lock: overlay_state["running"] = False
        if overlay_q["queue"]: 
            try: overlay_q["queue"].put_nowait("STOP")
            except: pass

    # --- UI COMPONENTS ---
    
    def glass_card(content, padding=14, gradient=None):
        return ft.Container(
            content=content,
            padding=padding,
            border_radius=12,
            bgcolor=C["surface"],
            border=ft.border.all(1, C["border"]),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=10,
                color=hex_with_opacity(0.06, "#000000"),
                offset=ft.Offset(0, 4),
                blur_style=ft.ShadowBlurStyle.NORMAL,
            ),
            gradient=gradient
        )

    def pill(text, color=C["accent"]):
        return ft.Container(
            bgcolor=hex_with_opacity(0.15, color),
            border=ft.border.all(1, hex_with_opacity(0.35, color)),
            border_radius=20,
            padding=ft.padding.symmetric(horizontal=12, vertical=6),
            content=ft.Text(text, size=12, weight="bold", color=color)
        )

    def metric(title, value_control, icon_name):
        return glass_card(
            ft.Row([
                ft.Container(
                    padding=10,
                    border_radius=10,
                    bgcolor=C["surface_alt"],
                    content=ft.Icon(icon_name, size=20, color=C["accent"])
                ),
                ft.Column([
                    ft.Text(title, size=10, color=C["text_secondary"], weight="bold"),
                    value_control
                ], spacing=2)
            ], alignment=ft.MainAxisAlignment.START, spacing=10),
            padding=12
        )

    # --- ACTION HANDLERS ---

    def toggle_clicker(e):
        hotkey_used = e is None
        if clicker_state.running:
            # STOP
            clicker_state.running = False
            play_sound_stop()
            
            btn_toggle.text = "Активировать систему"
            btn_toggle.style.bgcolor = C["accent"]
            btn_toggle.style.color = "white"
            
            status_badge.gradient = ft.LinearGradient(begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0), colors=[hex_with_opacity(0.4, C["accent"]), hex_with_opacity(0.35, C["accent_alt"])])
            status_text.value = "Система готова"
            status_text.color = C["text_primary"]
            
            stop_overlay()
            append_log("Система остановлена")
        else:
            # START
            mode = 1 if mode_tabs.selected_index == 0 else 2
            mode_name = "Mode 1" if mode == 1 else "Mode 2"
            
            play_sound_start()
            clicker_state.thread = threading.Thread(target=run_clicker_thread, args=(append_log, mode), daemon=True)
            clicker_state.thread.start()
            
            btn_toggle.text = "Остановить"
            btn_toggle.style.bgcolor = C["error"]
            btn_toggle.style.color = "white"
            
            # --- ИСПРАВЛЕННАЯ СТРОКА: используем локальную функцию ---
            status_badge.gradient = ft.LinearGradient(begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0), colors=[hex_with_opacity(0.45, C["success"]), hex_with_opacity(0.3, C["accent_alt"])])
            status_text.value = "Система активна"
            status_text.color = "white"
            
            start_overlay(mode_name)
            append_log(f"Запущено ({mode_name})")
        
        with page_update_lock:
            page.update()

    def on_mode_change(e):
        idx = e.control.selected_index
        new_mode = 1 if idx == 0 else 2
        save_config(treadmill_mode=new_mode)
        append_log(f"Настройки изменены на режим {new_mode}")

    # --- UI LAYOUT ---

    status_text = ft.Text("Система готова", size=11, weight="bold", color=C["text_primary"])
    status_badge = ft.Container(
        padding=ft.padding.symmetric(horizontal=12, vertical=6),
        border_radius=18,
        bgcolor=hex_with_opacity(0.1, C["success"]),
        border=ft.border.all(1, hex_with_opacity(0.2, C["success"])),
        content=ft.Row([
            ft.Container(width=6, height=6, border_radius=20, bgcolor=C["success"]),
            status_text
        ], spacing=6, alignment=ft.MainAxisAlignment.CENTER)
    )
    
    # Бейдж лицензии для header
    license_badge_text = ft.Text("—", size=10, weight="bold", color=C["text_primary"])
    license_badge = ft.Container(
        padding=ft.padding.symmetric(horizontal=10, vertical=5),
        border_radius=18,
        bgcolor=hex_with_opacity(0.1, C["accent"]),
        border=ft.border.all(1, hex_with_opacity(0.2, C["accent"])),
        content=ft.Row([
            ft.Icon(name="vpn_key", size=14, color=C["accent"]),
            license_badge_text
        ], spacing=4, alignment=ft.MainAxisAlignment.CENTER)
    )
    
    # Бейдж обновления (скрыт по умолчанию)
    update_badge = ft.Container(
        padding=ft.padding.symmetric(horizontal=10, vertical=5),
        border_radius=18,
        bgcolor=hex_with_opacity(0.15, C["accent_alt"]),
        border=ft.border.all(1, hex_with_opacity(0.3, C["accent_alt"])),
        content=ft.Row([
            ft.Icon(name="download", size=14, color=C["accent_alt"]),
            ft.Text("Обновление", size=10, weight="bold", color=C["accent_alt"])
        ], spacing=4, alignment=ft.MainAxisAlignment.CENTER),
        visible=False,
        on_click=lambda e: show_update_dialog()
    )

    header = ft.Row([
        ft.Row([
            ft.Icon(name="bolt", color=C["accent"], size=22),
            ft.Column([
                ft.Text("Cassius Fitness", size=16, weight="bold", color=C["text_primary"]),
                ft.Text("Адаптивная система автокликера", size=11, color=C["text_secondary"])
            ], spacing=0)
        ], spacing=10),
        ft.Row([update_badge, license_badge, status_badge], spacing=8)
    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    stat_time = ft.Text("00:00:00", size=20, weight="bold", color=C["text_primary"], font_family="Inter")
    stat_keys = ft.Text("0", size=20, weight="bold", color=C["text_primary"], font_family="Inter")
    stat_license = ft.Text("—", size=20, weight="bold", color=C["text_primary"], font_family="Inter")
    
    metrics_row = ft.Row([
        metric("Время сессии", stat_time, "schedule"),
        metric("Нажатий", stat_keys, "keyboard_alt"),
        metric("Лицензия", stat_license, "vpn_key")
    ], spacing=10, expand=True)

    mode_tabs = ft.CupertinoSlidingSegmentedButton(
        selected_index=0 if load_config().get('treadmill_mode', 1) == 1 else 1,
        thumb_color=C["accent"],
        padding=ft.padding.symmetric(vertical=10),
        on_change=on_mode_change,
        controls=[
            ft.Text("Стандарт (QWESAD)", weight="bold"),
            ft.Text("Рывок (Space+WASD)", weight="bold"),
        ]
    )

    def slider_change(e, key):
        val = float(e.control.value)
        if key == 'key':
            clicker_state.update_settings(val, clicker_state.global_interval)
            lbl_speed_key.value = f"{val:.2f}s"
            save_config(speed_key=val)
        else:
            clicker_state.update_settings(clicker_state.key_interval, val)
            lbl_speed_global.value = f"{val:.2f}s"
            save_config(speed_global=val)
        
        with page_update_lock:
            page.update()

    lbl_speed_key = ft.Text(f"{clicker_state.key_interval}s", size=12, color=C["text_primary"])
    lbl_speed_global = ft.Text(f"{clicker_state.global_interval}s", size=12, color=C["text_primary"])

    settings_col = ft.Column([
        ft.Container(content=mode_tabs, width=300, padding=0),
        ft.Container(height=6),
        ft.Row([ft.Text("Задержка клавиш", size=11, color=C["text_secondary"]), lbl_speed_key], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ft.Slider(min=0.1, max=1.0, value=clicker_state.key_interval, active_color=C["accent"], thumb_color=C["text_primary"], on_change=lambda e: slider_change(e, 'key')),
        ft.Row([ft.Text("Общий темп", size=11, color=C["text_secondary"]), lbl_speed_global], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ft.Slider(min=0.05, max=0.5, value=clicker_state.global_interval, active_color=C["accent_alt"], thumb_color=C["text_primary"], on_change=lambda e: slider_change(e, 'global')),
    ], spacing=6)

    btn_toggle = ft.ElevatedButton(
        text="Активировать систему",
        style=ft.ButtonStyle(
            bgcolor=C["accent"],
            color="white",
            padding=12,
            shape=ft.RoundedRectangleBorder(radius=12),
            text_style=ft.TextStyle(size=13, weight="bold")
        ),
        width=float("inf"),
        on_click=toggle_clicker
    )

    control_card = ft.Container(
        width=335,
        padding=16,
        border_radius=12,
        bgcolor=C["surface"],
        border=ft.border.all(1, C["border"]),
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=10,
            color=hex_with_opacity(0.06, "#000000"),
            offset=ft.Offset(0, 4),
            blur_style=ft.ShadowBlurStyle.NORMAL,
        ),
        content=ft.Column([
            ft.Text("Управление", size=12, color=C["text_primary"], weight="bold"),
            ft.Container(height=4),
            settings_col,
            ft.Container(height=8),
            btn_toggle,
            ft.Container(height=4),
            ft.Text("F9 старт/стоп · F11 смена режима", size=11, color=C["text_secondary"])
        ], spacing=4)
    )

    log_view = ft.ListView(expand=True, spacing=4, padding=8)

    activity_card = ft.Container(
        width=335,
        padding=16,
        border_radius=12,
        bgcolor=C["surface"],
        border=ft.border.all(1, C["border"]),
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=10,
            color=hex_with_opacity(0.06, "#000000"),
            offset=ft.Offset(0, 4),
            blur_style=ft.ShadowBlurStyle.NORMAL,
        ),
        content=ft.Column(
            [
                ft.Text("Лог активности", size=12, color=C["text_primary"], weight="bold"),
                ft.Container(height=4),
                log_view,
            ],
            spacing=4,
        ),
    )

    # --- REKLAMA / TICKER ---
    
    base_text = "🔥 NeoMusic.su — Музыкальная вселенная! Хиты, новинки, эксклюзивы. Слушай бесплатно прямо сейчас! 🎧   "
    ticker_text = ft.Text(base_text * 3, size=12, color="white", weight="bold", no_wrap=True)
    
    ticker_container = ft.Container(
        content=ticker_text,
    )

    ad_card = ft.Container(
        margin=ft.margin.symmetric(vertical=10),
        border_radius=12,
        bgcolor="#111827",
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        on_click=lambda e: page.launch_url("https://neo-music.su/"),
        content=ft.Column([
            ft.Container(
                padding=12,
                content=ft.Row([
                    ft.Icon(ft.Icons.MUSIC_NOTE, color="#4f46e5"),
                    ft.Column([
                        ft.Text("NeoMusic", color="white", weight="bold", size=14),
                        ft.Text("Твоя музыка — бесплатно", color="#9ca3af", size=10)
                    ], spacing=0),
                    ft.Icon(ft.Icons.OPEN_IN_NEW, color="#6b7280", size=16)
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            ),
            ft.Container(
                bgcolor="#4f46e5",
                padding=ft.padding.symmetric(vertical=6),
                content=ticker_container,
                clip_behavior=ft.ClipBehavior.HARD_EDGE
            )
        ], spacing=0)
    )

    def build_dashboard(msg_license):
        # Запускаем бегущую строку через изменение текста
        def start_ticker_animation():
            # Ждём пока контейнер добавится на страницу
            while ticker_text.page is None:
                time.sleep(0.1)
            
            rolling_text = base_text * 4  # Длинная строка для прокрутки
            while True:
                try:
                    # Сдвигаем текст на 1 символ влево
                    rolling_text = rolling_text[1:] + rolling_text[0]
                    ticker_text.value = rolling_text
                    
                    # Thread-safe page update
                    with page_update_lock:
                        try:
                            page.update()
                        except Exception as e:
                            print(f"[WARNING] ticker animation update failed: {e}")
                            break
                    time.sleep(0.03)  # Скорость прокрутки (чем меньше, тем быстрее и плавнее)
                except Exception as e:
                    print(f"[ERROR] ticker animation exception: {e}")
                    break

        # Используем threading
        threading.Thread(target=start_ticker_animation, daemon=True).start()

        # Обновляем метрику лицензии
        try:
            if "Тариф:" in msg_license:
                # Формат: "Доступ разрешен. Тариф: 30 дней."
                days_part = msg_license.split("Тариф: ")[1]
                days_str = days_part.split(" ")[0]  # Берем только число
                days_num = int(days_str)
                
                if days_num == 0:
                    stat_license.value = "∞"
                    stat_license.color = C["success"]
                    license_badge_text.value = "∞ Вечная"
                    license_badge.bgcolor = hex_with_opacity(0.15, C["success"])
                    license_badge.border = ft.border.all(1, hex_with_opacity(0.3, C["success"]))
                    license_badge.content.controls[0].color = C["success"]
                    license_badge_text.color = C["success"]
                else:
                    stat_license.value = f"{days_str} дн."
                    stat_license.color = C["text_primary"]
                    license_badge_text.value = f"{days_str} дней"
                    license_badge.bgcolor = hex_with_opacity(0.1, C["accent"])
                    license_badge.border = ft.border.all(1, hex_with_opacity(0.2, C["accent"]))
                    license_badge.content.controls[0].color = C["accent"]
                    license_badge_text.color = C["text_primary"]
            else:
                stat_license.value = "Активна"
                stat_license.color = C["success"]
                license_badge_text.value = "Активна"
                license_badge.bgcolor = hex_with_opacity(0.15, C["success"])
                license_badge.border = ft.border.all(1, hex_with_opacity(0.3, C["success"]))
                license_badge.content.controls[0].color = C["success"]
                license_badge_text.color = C["success"]
        except Exception as e:
            print(f"[ERROR] Ошибка парсинга лицензии: {e}")
            stat_license.value = "Активна"
            stat_license.color = C["success"]
            license_badge_text.value = "Активна"
        
        license_text = ft.Text(f"v2.6 • {msg_license}", size=11, color=C["text_secondary"])

        return ft.Container(
            expand=True,
            padding=16,
            content=ft.Column(
                [
                    header,
                    ft.Container(height=8),
                    metrics_row,
                    ft.Container(height=8),
                    ft.Row(
                        [
                            control_card,
                            activity_card,
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(height=4),
                    ad_card, # Вставляем рекламу
                    ft.Container(height=4),
                    ft.Row(
                        [
                            license_text,
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=8,
                scroll=ft.ScrollMode.ADAPTIVE,
            ),
        )

    # --- UPDATE DIALOG ---
    update_info_global = {"version": None, "url": None, "changelog": None, "size_mb": 0}
    
    def show_update_dialog():
        """Показывает диалог с информацией об обновлении"""
        if not update_info_global["version"]:
            return
        
        changelog_text = update_info_global.get("changelog", "Новая версия доступна")
        size_text = f"{update_info_global.get('size_mb', 0):.1f} MB"
        
        progress_bar = ft.ProgressBar(width=400, visible=False, color=C["accent"])
        progress_text = ft.Text("", size=12, color=C["text_secondary"], visible=False)
        
        def start_update(e):
            nonlocal progress_bar, progress_text
            btn_update.disabled = True
            btn_later.disabled = True
            progress_bar.visible = True
            progress_text.visible = True
            progress_text.value = "Загрузка обновления..."
            
            with page_update_lock:
                page.update()
            
            def progress_callback(percent):
                progress_bar.value = percent / 100
                progress_text.value = f"Загружено: {percent:.1f}%"
                with page_update_lock:
                    try:
                        page.update()
                    except:
                        pass
            
            def download_thread():
                success = update_manager.download_and_install(
                    update_info_global["url"],
                    progress_callback
                )
                
                if success:
                    progress_text.value = "Обновление устанавливается... Приложение будет перезапущено."
                    with page_update_lock:
                        try:
                            page.update()
                        except:
                            pass
                    time.sleep(2)
                    # Приложение закроется автоматически через updater
                else:
                    progress_text.value = "Ошибка загрузки! Попробуйте позже."
                    progress_text.color = C["error"]
                    btn_update.disabled = False
                    btn_later.disabled = False
                    with page_update_lock:
                        try:
                            page.update()
                        except:
                            pass
            
            threading.Thread(target=download_thread, daemon=True).start()
        
        btn_update = ft.ElevatedButton(
            "Обновить сейчас",
            style=ft.ButtonStyle(
                bgcolor=C["accent"],
                color="white",
                padding=12,
                shape=ft.RoundedRectangleBorder(radius=8)
            ),
            on_click=start_update
        )
        
        btn_later = ft.TextButton(
            "Позже",
            on_click=lambda e: page.close(update_dialog)
        )
        
        update_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Icon(name="upgrade", color=C["accent_alt"], size=24),
                ft.Text(f"Доступна новая версия {update_info_global['version']}", size=16, weight="bold")
            ], spacing=10),
            content=ft.Container(
                width=450,
                content=ft.Column([
                    ft.Container(
                        padding=12,
                        border_radius=8,
                        bgcolor=C["surface_alt"],
                        content=ft.Column([
                            ft.Text("Что нового:", size=12, weight="bold", color=C["text_primary"]),
                            ft.Container(height=4),
                            ft.Text(changelog_text, size=11, color=C["text_secondary"])
                        ], spacing=4)
                    ),
                    ft.Container(height=8),
                    ft.Row([
                        ft.Icon(name="info_outline", size=16, color=C["text_secondary"]),
                        ft.Text(f"Размер: {size_text}", size=11, color=C["text_secondary"])
                    ], spacing=6),
                    ft.Container(height=8),
                    progress_bar,
                    progress_text
                ], spacing=8)
            ),
            actions=[btn_later, btn_update],
            actions_alignment=ft.MainAxisAlignment.END
        )
        
        page.open(update_dialog)
    
    def check_updates_background():
        """Проверяет обновления в фоновом потоке"""
        try:
            time.sleep(3)  # Задержка перед проверкой
            manager = update_manager.UpdateManager()
            has_update, info = manager.check_for_updates()
            
            if has_update and info:
                update_info_global.update(info)
                update_badge.visible = True
                
                with page_update_lock:
                    try:
                        page.update()
                        append_log(f"Доступна новая версия {info['version']}")
                    except:
                        pass
        except Exception as e:
            print(f"[UPDATE] Ошибка проверки обновлений: {e}")
    
    def try_login(e):
        key = key_input.value.strip()
        if not key:
            return

        loading_overlay.visible = True
        page.update()

        # Получаем HWID текущего компьютера
        current_hwid = hwid_utils.get_hwid()
        valid, msg = db_utils.check_key_in_db(key, hwid=current_hwid)

        loading_overlay.visible = False

        if valid:
            save_config(key=key)
            root.controls[0] = build_dashboard(msg)
            with page_update_lock:
                page.update()
            # Запускаем проверку обновлений после успешного логина
            threading.Thread(target=check_updates_background, daemon=True).start()
        else:
            key_input.error_text = msg
            with page_update_lock:
                page.update()

    key_input = ft.TextField(
        value=load_config().get('key', ""),
        password=True, can_reveal_password=True,
        width=320, text_size=14,
        bgcolor=C["surface"], border_color=C["border"],
        cursor_color=C["text_primary"],
        hint_text="Введите ключ доступа",
        content_padding=15,
        text_style=ft.TextStyle(font_family="Inter"),
        on_submit=try_login
    )

    login_view = ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        content=ft.Column(
            [
                ft.Icon("lock_outline", size=30, color=C["text_secondary"]),
                ft.Container(height=20),
                ft.Text("Аутентификация", size=20, weight="bold", color=C["text_primary"]),
                ft.Container(height=30),
                key_input,
                ft.Container(height=20),
                ft.ElevatedButton(
                    "Войти в панель",
                    width=320,
                    height=45,
                    style=ft.ButtonStyle(
                        bgcolor=C["text_primary"],
                        color=C["bg"],
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                    on_click=try_login,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    # Lottie-прелоадер поверх страницы (с безопасным импортом)
    try:
        from flet_lottie import Lottie as FletLottie  # type: ignore[import]
    except ImportError:
        FletLottie = None

    loading_content = (
        FletLottie(
            src="https://assets10.lottiefiles.com/packages/lf20_usmfx6bp.json",
            width=140,
            height=140,
            repeat=True,
            animate=True,
            background_loading=True,
        )
        if FletLottie is not None
        else ft.ProgressRing(width=40, height=40, stroke_width=3)
    )

    loading_overlay = ft.Container(
        expand=True,
        bgcolor=hex_with_opacity(0.65, C["bg"]),
        alignment=ft.alignment.center,
        visible=False,
        content=loading_content,
    )

    # Корневой контейнер для подмены содержимого (login/dashboard) + прелоадер
    root = ft.Stack(expand=True, controls=[])

    overlay_callbacks["increment_key"] = overlay_increment_key
    hotkey_callbacks['toggle'] = toggle_clicker
    hotkey_callbacks['switch_mode'] = lambda _: None
    
    setup_hotkeys()
    
    def is_interception_installed():
        try:
            if os.path.exists(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "drivers", "interception.sys")): return True
        except: pass
        return False

    if not is_interception_installed():
        page.snack_bar = ft.SnackBar(ft.Text("Внимание: драйвер Interception не найден!"), bgcolor=C["error"])
        page.snack_bar.open = True

    # Инициализация корневого layout и авто-логин
    saved_key = load_config().get("key")
    body = login_view

    # Сначала добавляем стек с login и оверлеем на страницу
    root.controls.clear()
    root.controls.append(body)
    root.controls.append(loading_overlay)
    page.add(root)
    page.update()

    # Если есть сохранённый ключ, показываем прелоадер на время проверки
    if saved_key:
        loading_overlay.visible = True
        page.update()
        # Получаем HWID для проверки
        current_hwid = hwid_utils.get_hwid()
        valid, msg = db_utils.check_key_in_db(saved_key, hwid=current_hwid)
        if valid:
            body = build_dashboard(msg)
            root.controls[0] = body
            # Запускаем проверку обновлений после авто-логина
            threading.Thread(target=check_updates_background, daemon=True).start()
        loading_overlay.visible = False
        page.update()

if __name__ == "__main__":
    ft.app(target=main)