# 🎮 Cassius Fitness - Адаптивная система автокликера

> Профессиональная система автоматизации для тренажерных залов Malinovka SAMP

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![Flet](https://img.shields.io/badge/Flet-0.21-purple.svg)](https://flet.dev/)
[![License](https://img.shields.io/badge/License-Proprietary-red.svg)](LICENSE)

---

## 📋 Описание

**Cassius Fitness** - это продвинутый автокликер с системой компьютерного зрения для автоматического определения подсвеченных клавиш в игре. Приложение использует технологию распознавания образов и обеспечивает естественное нажатие клавиш через драйвер Interception.

### ✨ Основные возможности:

- 🎯 **Компьютерное зрение** - автоматическое обнаружение активных клавиш
- ⚡ **Два режима работы**:
  - Режим 1: Стандартный (Q/W/E/S/A/D)
  - Режим 2: Рывок (Space + W/A/S/D)
- 🔐 **Система лицензирования** - с привязкой к HWID
- 🔄 **Автоматическое обновление** - централизованная система апдейтов
- 🎨 **Современный UI** - красивый интерфейс на Flet
- 🖥️ **Overlay индикатор** - минималистичный виджет поверх игры
- ⌨️ **Горячие клавиши**:
  - `F9` / `F10` - Старт/Стоп
  - `F11` - Смена режима

---

## 🚀 Быстрый старт

### Требования:

- Windows 10/11 (x64)
- Python 3.11+
- MySQL база данных (для лицензий)

### Установка:

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com/Drakkkyla/fitnesmalinovka.git
   cd fitnesmalinovka
   ```

2. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Установите драйвер Interception:**
   ```bash
   cd Interception\Interception\command line installer
   install-interception.exe /install
   ```
   > ⚠️ Требуется перезагрузка после установки драйвера

4. **Настройте базу данных:**
   ```bash
   # Выполните SQL скрипт для создания таблиц
   mysql -h your-host -u your-user -p your-db < SQL_SETUP.sql
   ```

5. **Запустите приложение:**
   ```bash
   python app_flet.py
   ```

---

## 📦 Структура проекта

```
fitnesmalinovka/
├── app_flet.py              # Главное приложение (UI)
├── autoclicker_simple.py    # Ядро автокликера
├── db_utils.py              # Работа с БД (лицензии)
├── hwid_utils.py            # Генерация HWID
├── security_utils.py        # Криптография
├── update_manager.py        # Система автообновлений
├── direct_input.py          # Interception API
├── keygen_flet.py           # Генератор ключей
├── updater.bat              # Скрипт установки обновлений
├── test_update.py           # Тестирование обновлений
├── version.json             # Конфигурация версии
├── config.json              # Настройки пользователя
├── requirements.txt         # Python зависимости
├── Interception/            # Драйвер для нажатия клавиш
├── RELEASE/                 # Готовая сборка для дистрибуции
└── docs/
    ├── UPDATE_GUIDE.md      # Руководство по обновлениям
    └── AUTOUPDATE_README.md # Документация автообновлений
```

---

## 🔧 Сборка релиза

Для создания standalone EXE файла:

```bash
build_release.bat
```

Результат будет в папке `RELEASE/`:
- `FitnessBot.exe` - основное приложение
- `KeyGen.exe` - генератор ключей
- `Interception/` - драйвер
- Документация и инструкции

---

## 🎨 Скриншоты

### Главное окно
![Dashboard](https://via.placeholder.com/800x600/4f46e5/ffffff?text=Cassius+Fitness+Dashboard)

### Система обновлений
![Update Dialog](https://via.placeholder.com/400x300/0ea5e9/ffffff?text=Update+Dialog)

### Overlay индикатор
![Overlay](https://via.placeholder.com/300x100/10b981/ffffff?text=Overlay)

---

## 🔐 Система лицензирования

Приложение использует защищенную систему лицензий с привязкой к HWID:

- ✅ Генерация уникальных ключей
- ✅ Привязка к оборудованию
- ✅ Проверка через MySQL
- ✅ Защита от дублирования

### Генерация ключа:

```bash
python keygen_flet.py
```

### Сброс HWID (для администратора):

```python
from db_utils import reset_hwid
reset_hwid("YOUR-KEY-HERE")
```

---

## 🔄 Система автообновлений

Приложение включает полноценную систему автоматических обновлений:

### Возможности:
- ✅ Автоматическая проверка при запуске
- ✅ Уведомления о новых версиях
- ✅ Загрузка с прогресс-баром
- ✅ Безопасная установка с backup
- ✅ Автоматический перезапуск

### Для разработчиков:

Полная документация в файлах:
- `UPDATE_GUIDE.md` - как выпускать обновления
- `AUTOUPDATE_README.md` - архитектура системы

Быстрый старт:
```bash
python test_update.py  # Тестирование системы
```

---

## ⚙️ Настройки

Приложение сохраняет настройки в `config.json`:

```json
{
  "key": "YOUR-LICENSE-KEY",
  "treadmill_mode": 1,
  "speed_key": 0.4,
  "speed_global": 0.15
}
```

---

## 🛠️ Технологии

- **Python 3.11** - основной язык
- **Flet** - современный UI фреймворк
- **OpenCV + NumPy** - компьютерное зрение
- **MSS** - захват экрана
- **Interception Driver** - низкоуровневый ввод
- **PyMySQL** - работа с БД
- **Requests** - загрузка обновлений

---

## 📚 Документация

- [Руководство по обновлениям](UPDATE_GUIDE.md)
- [Система автообновлений](AUTOUPDATE_README.md)
- [Руководство пользователя](USER_GUIDE.txt)
- [Информация о лицензировании](LICENSE_SYSTEM_README.txt)

---

## 🤝 Разработка

### Требования для разработки:

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск в режиме разработки
python app_flet.py
```

### Тестирование:

```bash
# Тест системы обновлений
python test_update.py

# Тест генерации ключей
python keygen_flet.py
```

---

## 📝 Changelog

### v2.6 (24.12.2023)
- ✨ Добавлена система автообновлений
- 🔧 Улучшена стабильность работы
- 🐛 Исправлены мелкие баги интерфейса
- ⚡ Оптимизирован алгоритм обнаружения

### v2.5
- 🎨 Обновлен дизайн интерфейса
- 🔐 Улучшена система лицензирования
- 📊 Добавлена статистика использования

---

## ⚠️ Важные замечания

1. **Драйвер Interception** требует прав администратора
2. **Перезагрузка** обязательна после установки драйвера
3. **Антивирусы** могут блокировать драйвер (добавьте в исключения)
4. **HWID привязка** - один ключ на один компьютер

---

## 🔒 Безопасность

Приложение использует:
- ✅ Шифрование данных
- ✅ Защищенное соединение с БД
- ✅ HWID верификацию
- ✅ Безопасное обновление с резервным копированием

---

## 📞 Поддержка

- **Telegram:** @your_support_bot
- **Discord:** discord.gg/your-server
- **Email:** support@example.com

---

## 📄 Лицензия

Proprietary Software © 2023-2024  
Все права защищены.

Использование без действующей лицензии запрещено.

---

## 👨‍💻 Автор

**Drakkkyla**

- GitHub: [@Drakkkyla](https://github.com/Drakkkyla)
- Project: [fitnesmalinovka](https://github.com/Drakkkyla/fitnesmalinovka)

---

## 🌟 Благодарности

- **Flet Team** - за отличный UI фреймворк
- **Interception Driver** - за низкоуровневый ввод
- **Malinovka SAMP** - за вдохновение

---

<p align="center">
  Сделано с ❤️ для Malinovka SAMP
</p>

