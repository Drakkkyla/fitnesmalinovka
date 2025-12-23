import flet as ft
import security_utils
import db_utils
import threading
import webbrowser
from datetime import datetime

def main(page: ft.Page):
    page.title = "License Manager | Fitness Pro"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0f0f0f"
    
    # Фиксированный размер окна (больше для таблицы)
    page.window_width = 1000
    page.window_height = 700
    page.window_min_width = 1000
    page.window_min_height = 700
    page.window_max_width = 1000
    page.window_max_height = 700
    page.window_resizable = False
    page.window_maximizable = False
    
    page.fonts = {
        "Roboto Mono": "https://github.com/google/fonts/raw/main/apache/robotomono/RobotoMono-Regular.ttf"
    }
    
    # Инициализация БД
    def init_db_thread():
        db_utils.init_db()
    threading.Thread(target=init_db_thread, daemon=True).start()

    # Цветовая схема
    C = {
        "bg": "#0f0f0f",
        "surface": "#1a1a1a",
        "surface_alt": "#252525",
        "border": "#333333",
        "accent": "#00d9ff",
        "success": "#00ff88",
        "error": "#ff4444",
        "warning": "#ffaa00",
        "text": "#ffffff",
        "text_secondary": "#888888"
    }
    
    # ============ TAB 1: ГЕНЕРАЦИЯ КЛЮЧЕЙ ============
    
    status_text = ft.Text("", size=14, text_align=ft.TextAlign.CENTER)

    def generate_click(e):
        try:
            days = int(days_input.value)
            
            generate_btn.text = "ГЕНЕРАЦИЯ..."
            generate_btn.disabled = True
            page.update()
            
            new_key = security_utils.generate_key(days)
            success = db_utils.add_key_to_db(new_key, days)
            
            generate_btn.text = "СГЕНЕРИРОВАТЬ"
            generate_btn.disabled = False
            
            if success:
                key_field.value = new_key
                status_text.value = "✅ Ключ создан и сохранен!"
                status_text.color = C["success"]
                copy_btn.disabled = False
                # Обновляем список ключей
                refresh_keys_list()
            else:
                status_text.value = "❌ Ошибка сохранения!"
                status_text.color = C["error"]
            
            page.update()
        except ValueError:
            status_text.value = "❌ Введите корректное число дней!"
            status_text.color = C["error"]
            page.update()

    def copy_click(e):
        page.set_clipboard(key_field.value)
        status_text.value = "📋 Скопировано!"
        status_text.color = C["accent"]
        page.update()

    days_input = ft.TextField(
        label="Срок действия (дней)",
        value="30",
        width=250,
        text_align=ft.TextAlign.CENTER,
        border_color=C["border"],
        focused_border_color=C["accent"],
        keyboard_type=ft.KeyboardType.NUMBER,
        text_size=16
    )

    generate_btn = ft.ElevatedButton(
        text="СГЕНЕРИРОВАТЬ",
        width=250,
        height=50,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=12),
            color="#000000",
            bgcolor=C["accent"],
            text_style=ft.TextStyle(size=14, weight="bold")
        ),
        on_click=generate_click
    )

    key_field = ft.TextField(
        label="Сгенерированный ключ",
        read_only=True,
        text_size=11,
        width=500,
        border_color=C["border"],
        multiline=True,
        min_lines=2,
        max_lines=3
    )

    copy_btn = ft.IconButton(
        icon=ft.Icons.COPY,
        icon_color=C["accent"],
        tooltip="Копировать",
        disabled=True,
        on_click=copy_click,
        icon_size=24
    )
    
    generation_tab = ft.Container(
        padding=40,
        content=ft.Column(
            [
                ft.Icon(name=ft.Icons.KEY, size=60, color=C["accent"]),
                ft.Text("ГЕНЕРАЦИЯ КЛЮЧЕЙ", size=28, weight="bold", color=C["text"]),
                ft.Text("Создание новых лицензионных ключей", size=12, color=C["text_secondary"]),
                ft.Container(height=30),
                days_input,
                ft.Text("0 = Вечный ключ", size=12, color=C["text_secondary"]),
                ft.Container(height=20),
                generate_btn,
                ft.Container(height=30),
                ft.Row(
                    [key_field, copy_btn],
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER
                ),
                ft.Container(height=10),
                status_text
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER
        )
    )
    
    # ============ TAB 2: УПРАВЛЕНИЕ КЛЮЧАМИ ============
    
    keys_list = ft.ListView(spacing=5, padding=10, expand=True)
    search_field = ft.TextField(
        hint_text="🔍 Поиск по ключу или HWID...",
        width=400,
        border_color=C["border"],
        focused_border_color=C["accent"],
        on_change=lambda e: filter_keys(e.control.value)
    )
    
    # Используем словарь для хранения состояния (чтобы избежать проблем с nonlocal/global)
    state = {"all_keys_data": []}
    
    def format_hwid(hwid):
        """Форматирует HWID для отображения"""
        if not hwid or hwid == "":
            return "—"
        return hwid[:16] + "..." if len(hwid) > 16 else hwid
    
    def format_date(date_str):
        """Форматирует дату"""
        if not date_str:
            return "—"
        try:
            dt = datetime.strptime(str(date_str), "%Y-%m-%d %H:%M:%S")
            return dt.strftime("%d.%m.%Y %H:%M")
        except:
            return str(date_str)
    
    def create_key_card(key_data):
        """Создает карточку для одного ключа"""
        key_value = key_data['key_value']
        days = key_data['days']
        hwid = key_data.get('hwid', '')
        is_active = key_data['is_active']
        created_at = key_data.get('created_at', '')
        
        # Определяем цвет статуса
        if is_active == 1:
            if hwid:
                status_color = C["warning"]  # Желтый - активен и привязан
                status_text = "🔗 ПРИВЯЗАН"
            else:
                status_color = C["success"]  # Зеленый - активен, не привязан
                status_text = "✅ АКТИВЕН"
        else:
            status_color = C["error"]  # Красный - заблокирован
            status_text = "🚫 ЗАБЛОКИРОВАН"
        
        # Формат срока
        days_text = "∞ ВЕЧНЫЙ" if days == 0 else f"{days} дн."
        
        def copy_key(e):
            page.set_clipboard(key_value)
            e.control.icon = ft.Icons.CHECK
            e.control.icon_color = C["success"]
            page.update()
            
            def reset_icon():
                import time
                time.sleep(1)
                e.control.icon = ft.Icons.COPY
                e.control.icon_color = C["text_secondary"]
                page.update()
            
            threading.Thread(target=reset_icon, daemon=True).start()
        
        def reset_hwid_click(e):
            success, msg = db_utils.reset_hwid(key_value)
            if success:
                refresh_keys_list()
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=C["success"])
            else:
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=C["error"])
            page.snack_bar.open = True
            page.update()
        
        def toggle_status_click(e):
            success, new_status, msg = db_utils.toggle_key_status(key_value)
            if success:
                refresh_keys_list()
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=C["success"])
            else:
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=C["error"])
            page.snack_bar.open = True
            page.update()
        
        return ft.Container(
            padding=15,
            margin=ft.margin.only(bottom=8),
            border_radius=10,
            bgcolor=C["surface"],
            border=ft.border.all(1, C["border"]),
            content=ft.Column(
                [
                    # Строка 1: Статус и действия
                    ft.Row(
                        [
                            ft.Container(
                                padding=ft.padding.symmetric(horizontal=12, vertical=6),
                                border_radius=20,
                                bgcolor=status_color + "22",
                                border=ft.border.all(1, status_color),
                                content=ft.Text(status_text, size=11, weight="bold", color=status_color)
                            ),
                            ft.Container(
                                padding=ft.padding.symmetric(horizontal=10, vertical=5),
                                border_radius=16,
                                bgcolor=C["accent"] + "22",
                                content=ft.Text(days_text, size=11, weight="bold", color=C["accent"])
                            ),
                            ft.Row(
                                [
                                    ft.IconButton(
                                        icon=ft.Icons.COPY,
                                        icon_size=18,
                                        icon_color=C["text_secondary"],
                                        tooltip="Копировать ключ",
                                        on_click=copy_key
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.REFRESH if hwid else ft.Icons.REFRESH,
                                        icon_size=18,
                                        icon_color=C["warning"] if hwid else C["text_secondary"],
                                        tooltip="Сбросить привязку HWID",
                                        on_click=reset_hwid_click,
                                        disabled=not hwid
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.BLOCK if is_active == 1 else ft.Icons.CHECK_CIRCLE,
                                        icon_size=18,
                                        icon_color=C["error"] if is_active == 1 else C["success"],
                                        tooltip="Заблокировать" if is_active == 1 else "Разблокировать",
                                        on_click=toggle_status_click
                                    )
                                ],
                                spacing=5
                            )
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER
                    ),
                    ft.Divider(height=1, color=C["border"]),
                    # Строка 2: Информация
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text("🔑 Ключ:", size=11, color=C["text_secondary"], width=80),
                                    ft.Text(key_value[:40] + "..." if len(key_value) > 40 else key_value, 
                                           size=11, color=C["text"], font_family="Roboto Mono", selectable=True)
                                ]
                            ),
                            ft.Row(
                                [
                                    ft.Text("💻 HWID:", size=11, color=C["text_secondary"], width=80),
                                    ft.Text(format_hwid(hwid), size=11, color=C["warning"] if hwid else C["text_secondary"], 
                                           font_family="Roboto Mono", selectable=True)
                                ]
                            ),
                            ft.Row(
                                [
                                    ft.Text("📅 Создан:", size=11, color=C["text_secondary"], width=80),
                                    ft.Text(format_date(created_at), size=11, color=C["text_secondary"])
                                ]
                            )
                        ],
                        spacing=5
                    )
                ],
                spacing=10
            )
        )
    
    def refresh_keys_list():
        """Обновляет список ключей"""
        state["all_keys_data"] = db_utils.get_all_keys()
        print(f"[DEBUG] Загружено ключей из БД: {len(state['all_keys_data'])}")
        filter_keys("")
    
    def filter_keys(search_query):
        """Фильтрует ключи по поисковому запросу"""
        all_keys_data = state["all_keys_data"]
        print(f"[DEBUG] filter_keys вызван, all_keys_data: {len(all_keys_data) if all_keys_data else 0}")
        keys_list.controls.clear()
        
        if not all_keys_data:
            keys_list.controls.append(
                ft.Container(
                    padding=40,
                    content=ft.Column(
                        [
                            ft.Icon(ft.Icons.KEY_OFF, size=50, color=C["text_secondary"]),
                            ft.Text("Ключи не найдены", size=16, color=C["text_secondary"])
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER
                    )
                )
            )
        else:
            filtered_data = all_keys_data
            if search_query:
                query_lower = search_query.lower()
                filtered_data = [
                    k for k in all_keys_data 
                    if query_lower in k['key_value'].lower() or 
                       (k.get('hwid') and query_lower in k['hwid'].lower())
                ]
            
            if not filtered_data:
                keys_list.controls.append(
                    ft.Container(
                        padding=40,
                        content=ft.Text(f"Ничего не найдено по запросу: {search_query}", 
                                       size=14, color=C["text_secondary"])
                    )
                )
            else:
                for key_data in filtered_data:
                    keys_list.controls.append(create_key_card(key_data))
        
        print(f"[DEBUG] Добавлено карточек: {len(keys_list.controls)}")
        try:
            page.update()
            print("[DEBUG] page.update() выполнен успешно")
        except Exception as e:
            print(f"[DEBUG] Ошибка page.update(): {e}")
    
    def refresh_click(e):
        # Анимация вращения кнопки обновления
        if e.control.rotate is None:
            e.control.rotate = 0
        e.control.rotate = e.control.rotate + 3.14159
        page.update()
        refresh_keys_list()
    
    management_tab = ft.Container(
        padding=20,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("УПРАВЛЕНИЕ КЛЮЧАМИ", size=24, weight="bold", color=C["text"]),
                        ft.IconButton(
                            icon=ft.Icons.REFRESH,
                            icon_color=C["accent"],
                            tooltip="Обновить список",
                            on_click=refresh_click,
                            icon_size=28
                        )
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER
                ),
                ft.Container(height=10),
                search_field,
                ft.Container(height=10),
                ft.Container(
                    content=keys_list,
                    border=ft.border.all(1, C["border"]),
                    border_radius=12,
                    bgcolor=C["bg"],
                    expand=True
                )
            ],
            expand=True
        )
    )
    
    # ============ TABS ============
    
    def on_tab_change(e):
        """Вызывается при переключении вкладок"""
        if e.control.selected_index == 1:  # Вкладка "УПРАВЛЕНИЕ"
            print("[DEBUG] Переключение на вкладку УПРАВЛЕНИЕ")
            refresh_keys_list()
    
    tabs = ft.Tabs(
        selected_index=0,
        animation_duration=200,
        on_change=on_tab_change,
        tabs=[
            ft.Tab(
                text="ГЕНЕРАЦИЯ",
                icon=ft.Icons.ADD_CIRCLE,
                content=generation_tab
            ),
            ft.Tab(
                text="УПРАВЛЕНИЕ",
                icon=ft.Icons.SETTINGS,
                content=management_tab
            )
        ],
        expand=True
    )
    
    # ============ FOOTER ============

    def open_cassius(e):
        webbrowser.open("https://cassiustech.online/")

    footer = ft.Container(
        padding=10,
        content=ft.Row(
            [
                ft.Text("POWERED BY", size=10, color=C["text_secondary"]),
                ft.Text("CASSIUS TECH", size=10, color=C["accent"], weight="bold"),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=5
        ),
        on_click=open_cassius
    )

    # ============ MAIN LAYOUT ============
    
    page.add(
        ft.Column(
            [
                tabs,
                footer
            ],
            expand=True,
            spacing=0
        )
    )
    
    # Загружаем ключи после добавления UI на страницу
    refresh_keys_list()

if __name__ == "__main__":
    ft.app(target=main)
