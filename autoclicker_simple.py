"""
Профессиональная версия автокликера для беговой дорожки
Оптимизирована для надежной работы без ошибок и двойных кликов
FIX: Режим 2 теперь ищет КРАСНЫЙ цвет (как на скриншоте), а не белый.
ADDED: Динамическая настройка скорости.
"""
import cv2
import numpy as np
import mss
import time
import os
import direct_input
from collections import deque

class SimpleFitnessAutoClicker:
    def __init__(self, debug=False, mode=1, key_interval=0.4, global_interval=0.15):
        self.running = False
        self.mode = mode  # 1 = QWESAD, 2 = Space+WASD
        self.sct = None
        self.last_press_time = {}
        self.last_global_press_time = 0
        self.last_pressed_key = None
        self.debug = debug
        self.log_callback = print
        self.frame_count = 0
        
        # История детекции для стабильности
        self.detection_history = deque(maxlen=3)
        self.stable_detection_threshold = 2
        
        # Тайминги (используем переданные значения)
        self.min_key_interval = float(key_interval)
        self.min_global_interval = float(global_interval)
        self.key_cooldown = {}
        
        self.debug_dir = os.path.abspath("debug_screenshots")
        if not os.path.exists(self.debug_dir):
            try:
                os.makedirs(self.debug_dir)
            except:
                self.debug_dir = os.getcwd()
        
        self.set_mode(mode)
    
    def update_timings(self, key_interval, global_interval):
        """Обновляет тайминги на лету"""
        self.min_key_interval = float(key_interval)
        self.min_global_interval = float(global_interval)

    def set_mode(self, mode):
        """Устанавливает режим работы"""
        if mode not in [1, 2]:
            mode = 1
        
        self.mode = mode
        if mode == 1:
            # Режим 1: Q, W, E, A, S, D
            self.keys = ['q', 'w', 'e', 'a', 's', 'd']
            self.key_points = [
                (0.573, 0.836), (0.608, 0.837), (0.643, 0.838),
                (0.573, 0.896), (0.608, 0.894), (0.642, 0.896)
            ]
        else:
            # Режим 2: Пробел, W, A, S, D
            self.keys = ['space', 'w', 'a', 's', 'd']
            self.key_points = [
                (0.580, 0.861), # Space
                (0.545, 0.920), # W
                (0.574, 0.919), # A
                (0.612, 0.917), # S
                (0.645, 0.918)  # D
            ]
        
        self.detection_history.clear()
        self.key_cooldown.clear()
    
    def set_logger(self, callback):
        self.log_callback = callback
    
    def log(self, msg):
        if self.log_callback:
            try: self.log_callback(msg)
            except: pass
    
    def ensure_sct(self):
        if self.sct is None:
            try: self.sct = mss.mss()
            except Exception as e: self.log(f"ERROR: Init SCT: {e}")
        return self.sct

    def check_pixel_color(self, img_hsv, x, y, is_space=False):
        try:
            margin = 25 if is_space else 15
            y_start = max(0, y - margin)
            y_end = min(img_hsv.shape[0], y + margin + 1)
            x_start = max(0, x - margin)
            x_end = min(img_hsv.shape[1], x + margin + 1)
            
            if y_end <= y_start or x_end <= x_start: return 0
            
            roi = img_hsv[y_start:y_end, x_start:x_end]
            
            lower_red1 = np.array([0, 40, 50])
            upper_red1 = np.array([25, 255, 255])
            lower_red2 = np.array([155, 40, 50])
            upper_red2 = np.array([180, 255, 255])
            
            mask1 = cv2.inRange(roi, lower_red1, upper_red1)
            mask2 = cv2.inRange(roi, lower_red2, upper_red2)
            
            return cv2.countNonZero(mask1 + mask2)

        except Exception as e:
            return 0

    def run_check(self, screenshot):
        try:
            img = np.array(screenshot)
            if img.size == 0: return None, []
            
            img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            img_hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
            
            h, w = img.shape[:2]
            points_px = []
            
            for px, py in self.key_points:
                points_px.append((int(w * px), int(h * py)))
            
            best_idx = None
            max_score = 0
            
            for i, (x, y) in enumerate(points_px):
                is_space = (self.mode == 2 and i == 0)
                score = self.check_pixel_color(img_hsv, x, y, is_space)
                threshold = 5
                
                if score > threshold:
                    if score > max_score:
                        max_score = score
                        best_idx = i
            
            if best_idx is not None:
                self.detection_history.append(best_idx)
                
                if self.mode == 2 and best_idx == 0 and max_score > 20:
                     return best_idx, points_px

                if len(self.detection_history) >= self.stable_detection_threshold:
                    if list(self.detection_history).count(best_idx) >= self.stable_detection_threshold:
                        return best_idx, points_px
            else:
                if self.mode == 1: self.detection_history.clear()

            return None, points_px
            
        except Exception as e:
            self.log(f"ERROR: Check failed: {e}")
            return None, []
    
    def press_key(self, key):
        if key not in self.keys: 
            self.log(f"[PRESS_KEY] Клавиша {key} не в списке keys")
            return False
        
        current_time = time.time()
        
        # Защита от спама (Cooldown)
        if key in self.key_cooldown:
            if current_time < self.key_cooldown[key]:
                remaining = self.key_cooldown[key] - current_time
                self.log(f"[PRESS_KEY] {key} в cooldown (осталось {remaining:.2f}s)")
                return False

        # --- ЛОГИКА MODE 2 (SPACE) ---
        if self.mode == 2 and key == 'space':
            global_wait = current_time - self.last_global_press_time
            if global_wait < self.min_global_interval:
                self.log(f"[PRESS_KEY] Глобальный интервал не прошёл ({global_wait:.2f}s < {self.min_global_interval}s)")
                return False
            
            if key in self.last_press_time:
                key_wait = current_time - self.last_press_time[key]
                if key_wait < self.min_key_interval:
                    self.log(f"[PRESS_KEY] Интервал для {key} не прошёл ({key_wait:.2f}s < {self.min_key_interval}s)")
                    return False
            
            self.log(f"[PRESS_KEY] Пробуем нажать space (режим 2)")
            result1 = direct_input.press(' ')
            if not result1:
                result1 = direct_input.press('space')
            
            if result1:
                self.last_press_time[key] = current_time
                self.last_global_press_time = current_time
                self.last_pressed_key = key
                self.key_cooldown[key] = current_time + self.min_key_interval
                self.log(f"[PRESS_KEY] Успешно нажат пробел")
                return True
            else:
                self.log(f"[PRESS_KEY] ERROR: Не удалось нажать пробел.")
            return False

        # --- ОБЫЧНОЕ НАЖАТИЕ ---
        global_wait = current_time - self.last_global_press_time
        if global_wait < self.min_global_interval:
            self.log(f"[PRESS_KEY] Глобальный интервал не прошёл ({global_wait:.2f}s < {self.min_global_interval}s)")
            return False
        
        if key in self.last_press_time:
            key_wait = current_time - self.last_press_time[key]
            if key_wait < self.min_key_interval:
                self.log(f"[PRESS_KEY] Интервал для {key} не прошёл ({key_wait:.2f}s < {self.min_key_interval}s)")
                return False
        
        self.log(f"[PRESS_KEY] Пробуем нажать {key}")
        key_to_press = ' ' if key == 'space' else key
        result = direct_input.press(key_to_press)
        
        if result:
            self.last_press_time[key] = current_time
            self.last_global_press_time = current_time
            self.last_pressed_key = key
            self.key_cooldown[key] = current_time + self.min_key_interval
            self.log(f"[PRESS_KEY] Успешно нажата {key}")
            return True
        else:
            self.log(f"[PRESS_KEY] ERROR: direct_input.press({key_to_press}) вернул False")
        
        return False