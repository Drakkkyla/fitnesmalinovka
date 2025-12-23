-- SQL скрипт для создания таблицы версий и добавления тестовых данных
-- Запустите этот скрипт на вашем MySQL сервере

-- Создание таблицы версий приложения
CREATE TABLE IF NOT EXISTS app_versions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    version VARCHAR(50) NOT NULL,
    download_url TEXT NOT NULL,
    changelog TEXT,
    size_mb DECIMAL(10,2) DEFAULT 0,
    required TINYINT(1) DEFAULT 0,
    is_active TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_version (version),
    INDEX idx_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Пример добавления текущей версии (2.6) в БД
INSERT INTO app_versions (version, download_url, changelog, size_mb, required, is_active) 
VALUES (
    '2.6',
    'https://example.com/updates/FitnessBot_2.6.exe',
    'Текущая стабильная версия',
    5.2,
    0,
    1
);

-- Пример добавления новой версии для тестирования автообновления
-- (Раскомментируйте, когда будете готовы выпустить версию 2.7)
/*
INSERT INTO app_versions (version, download_url, changelog, size_mb, required, is_active) 
VALUES (
    '2.7',
    'https://example.com/updates/FitnessBot_2.7.exe',
    '✨ Добавлена система автообновления\n🔧 Улучшена стабильность работы\n🐛 Исправлены мелкие баги интерфейса\n⚡ Оптимизирован алгоритм обнаружения',
    5.5,
    0,
    1
);
*/

-- Чтобы деактивировать старую версию и активировать новую:
-- UPDATE app_versions SET is_active = 0 WHERE version = '2.6';
-- UPDATE app_versions SET is_active = 1 WHERE version = '2.7';

-- Проверка текущей активной версии:
SELECT * FROM app_versions WHERE is_active = 1 ORDER BY id DESC LIMIT 1;

