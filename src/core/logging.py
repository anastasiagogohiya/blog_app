import logging
from logging.config import dictConfig
from pathlib import Path

import yaml

# =============================
# Настройка глобального логирования приложения
# =============================


def configure_logging(yaml_path="src/core/logging_config.yml") -> None:
    """
    Конфигурирует логирование приложения из YAML файла.
    Args:
        yaml_path (str): путь к YAML файлу с конфигурацией
    Raises:
        FileNotFoundError: если файл не найден
        Exception: при ошибках загрузки/применения конфигурации
    """
    try:
        if not Path(yaml_path).exists():
            raise FileNotFoundError(f"Yaml file {yaml_path} not found")

        with open(yaml_path, "r") as f:
            config = yaml.safe_load(f)
            logging.config.dictConfig(config)

    except Exception as e:
        logging.basicConfig(level=logging.ERROR)
        logging.error(f"Failed to configure logging: {e}")


def get_logger(name=None) -> logging.Logger:
    """Ф-ция возвращает логгер с указанным именем."""
    return logging.getLogger(name)
