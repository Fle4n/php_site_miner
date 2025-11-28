# news/management/commands/parse_full_channel.py
from django.core.management.base import BaseCommand
import subprocess
import sys
import os

class Command(BaseCommand):
    help = 'Запускает полный парсинг Telegram канала'
    
    def add_arguments(self, parser):
        parser.add_argument('--chunks', action='store_true', help='Использовать чанкованный парсер')
        parser.add_argument('--limit', type=int, help='Ограничить количество сообщений')

    def handle(self, *args, **options):
        self.stdout.write("🚀 Запуск полного парсинга Telegram канала...")
        
        if options['chunks']:
            script_name = 'telegram_parser.py'
        else:
            script_name = 'telegram_parser.py'
            
        script_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), script_name)
        
        try:
            self.stdout.write("⏳ Это может занять длительное время...")
            self.stdout.write("💡 Для остановки нажмите Ctrl+C")
            
            result = subprocess.run([sys.executable, script_path], capture_output=True, text=True)
            
            self.stdout.write(result.stdout)
            if result.stderr:
                self.stdout.write(self.style.ERROR(result.stderr))
                
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\n🛑 Парсинг прерван пользователем"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Ошибка: {e}"))