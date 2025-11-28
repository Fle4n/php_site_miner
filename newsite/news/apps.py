# news/apps.py
from django.apps import AppConfig
import logging
import os

logger = logging.getLogger(__name__)

class NewsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'news'
    
    def ready(self):
        """Запускается при готовности приложения"""
        # Защита от двойного запуска
        if os.environ.get('RUN_MAIN') == 'true' and not os.environ.get('PARSER_STARTED'):
            try:
                from .telegram_parser import start_parser
                logger.info("🚀 Автозапуск Telegram парсера...")
                start_parser()
                os.environ['PARSER_STARTED'] = 'true'
            except Exception as e:
                logger.error(f"⚠️ Не удалось запустить парсер: {e}")