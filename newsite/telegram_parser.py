# telegram_parser_full.py
import os
import sys
import time
from datetime import datetime
import pytz

# Добавляем путь к проекту Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'newsite.settings')

import django
django.setup()

from telethon.sync import TelegramClient
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
from news.models import News

class FullChannelParser:
    def __init__(self):
        self.API_ID = 25706155
        self.API_HASH = 'acaababe00f8f02d943e25cc5fc1b634'
        self.CHANNEL_USERNAME = '@aicenterdubna'
        self.client = None
        self.max_retries = 3
        self.delay_between_retries = 5
        
        # Создаем папку для изображений
        os.makedirs('media/news_images', exist_ok=True)

    def start(self):
        """Запускает полный парсинг канала с немедленной загрузкой"""
        try:
            print("🚀 Запуск полного парсинга Telegram канала...")
            print("📥 Сообщения будут загружаться на сайт сразу при получении")
            print("🖼️ Скачивание: только фото")
            
            self.client = TelegramClient('session_name', self.API_ID, self.API_HASH)
            self.client.start()
            
            print("✅ Подключились к Telegram")
            
            # Получаем канал
            channel = self.retry_operation(
                lambda: self.client.get_entity(self.CHANNEL_USERNAME),
                "получения канала"
            )
            
            if not channel:
                print("❌ Не удалось получить канал")
                return
                
            print(f"📢 Канал: {channel.title}")
            
            # Счетчики для статистики
            success_count = 0
            skip_count = 0
            error_count = 0
            total_processed = 0
            photos_downloaded = 0
            
            print("🔄 Начинаем обработку сообщений в хронологическом порядке...")
            
            # Получаем и обрабатываем сообщения по одному в хронологическом порядке
            try:
                # Получаем все сообщения итеративно
                messages = self.client.iter_messages(channel, limit=None)
                
                # Собираем все сообщения в список для сортировки по дате
                batch_size = 50
                message_batch = []
                
                for message in messages:
                    message_batch.append(message)
                    total_processed += 1
                    
                    # Когда набрали batch_size сообщений, обрабатываем их
                    if len(message_batch) >= batch_size:
                        batch_results = self.process_batch(message_batch)
                        success_count += batch_results['success']
                        skip_count += batch_results['skip']
                        error_count += batch_results['error']
                        photos_downloaded += batch_results['photos']
                        message_batch = []
                    
                    # Показываем прогресс каждые 50 сообщений
                    if total_processed % 50 == 0:
                        print(f"📊 Получено {total_processed} сообщений...")
                    
                    # Небольшая задержка чтобы не перегружать API
                    if total_processed % 100 == 0:
                        time.sleep(1)
                
                # Обрабатываем оставшиеся сообщения
                if message_batch:
                    batch_results = self.process_batch(message_batch)
                    success_count += batch_results['success']
                    skip_count += batch_results['skip']
                    error_count += batch_results['error']
                    photos_downloaded += batch_results['photos']
                
                print(f"✅ Собрано всего {total_processed} сообщений")
                
            except Exception as e:
                print(f"⚠️ Ошибка при сборе сообщений: {e}")
                print("🔄 Продолжаем с тем, что успели собрать...")
            
            print(f"🎉 Полный парсинг завершен!")
            print(f"📊 Итоги:")
            print(f"   Обработано сообщений: {total_processed}")
            print(f"   ✅ Успешно сохранено: {success_count}")
            print(f"   📭 Пропущено: {skip_count}")
            print(f"   ❌ Ошибок: {error_count}")
            print(f"   🖼️ Скачано фото: {photos_downloaded}")
            
        except Exception as e:
            print(f"❌ Критическая ошибка: {e}")
        finally:
            if self.client:
                self.client.disconnect()
            print("🔌 Отключились от Telegram")

    def process_batch(self, message_batch):
        """Обрабатывает батч сообщений и сразу сохраняет их"""
        # Сортируем сообщения по дате (от старых к новым)
        sorted_messages = sorted(message_batch, key=lambda x: x.date)
        
        batch_results = {
            'success': 0,
            'skip': 0,
            'error': 0,
            'photos': 0
        }
        
        for i, message in enumerate(sorted_messages):
            print(f"🔍 Обрабатываем сообщение {i+1}/{len(sorted_messages)} из текущего батча...")
            
            result = self.process_message(message)
            if result == "success":
                batch_results['success'] += 1
            elif result == "skip":
                batch_results['skip'] += 1
            elif result == "error":
                batch_results['error'] += 1
            elif result == "success_with_photo":
                batch_results['success'] += 1
                batch_results['photos'] += 1
            
            # Задержка между сообщениями
            time.sleep(0.5)
        
        return batch_results

    def retry_operation(self, operation, operation_name):
        """Повторяет операцию при ошибках"""
        for attempt in range(self.max_retries):
            try:
                result = operation()
                return result
            except Exception as e:
                print(f"⚠️ Попытка {attempt + 1}/{self.max_retries} не удалась для {operation_name}: {e}")
                if attempt < self.max_retries - 1:
                    print(f"⏳ Повторная попытка через {self.delay_between_retries} секунд...")
                    time.sleep(self.delay_between_retries)
                else:
                    print(f"❌ Все попытки для {operation_name} не удались")
                    return None

    def process_message(self, message):
        """Обрабатывает одно сообщение и сразу сохраняет в базу"""
        try:
            # Пропускаем служебные сообщения и сообщения без текста
            if not message.text or len(message.text.strip()) < 10:
                print("📭 Пропущено: сообщение без текста или слишком короткое")
                return "skip"
            
            # Создаем заголовок
            title = self.create_title(message.text)
            
            # Преобразуем дату Telegram в datetime без временной зоны
            telegram_date = self.convert_telegram_date(message.date)
            
            # Форматируем дату для отображения
            formatted_date = telegram_date.strftime("%Y-%m-%d %H:%M:%S")
            
            # Проверяем дубликаты по заголовку и дате
            if News.objects.filter(title=title, telegram_date=telegram_date).exists():
                print(f"📭 Пропущено: дубликат '{title}' от {formatted_date}")
                return "skip"
            
            content = self.clean_content(message.text)
            
            # Создаем новость с датой из Telegram
            news = News(
                title=title,
                content=content,
                telegram_date=telegram_date,
                created_date=datetime.now()
            )
            
            # Сохраняем сначала без медиа, чтобы получить ID
            news.save()
            
            # Пробуем скачать фото (только фото, видео пропускаем)
            media_result = self.download_photo(message, news)
            
            # Если скачали фото, сохраняем изменения
            if media_result == "photo":
                news.save()
            
            if media_result == "photo":
                print(f"💾 Сохранено: '{title}' | Дата: {formatted_date} 🖼️")
                return "success_with_photo"
            else:
                print(f"💾 Сохранено: '{title}' | Дата: {formatted_date}")
                return "success"
            
        except Exception as e:
            print(f"❌ Ошибка обработки сообщения: {e}")
            return "error"

    def download_photo(self, message, news):
        """Скачивает фото (только фото, видео игнорирует)"""
        if not message.media:
            return "no_media"
        
        try:
            # Скачиваем только фото, игнорируем видео и другие документы
            if isinstance(message.media, MessageMediaPhoto):
                return self.download_image_file(message, news)
            else:
                print("📹 Пропускаем видео или другой медиафайл")
                return "no_media"
        
        except Exception as e:
            print(f"❌ Ошибка при определении типа медиа: {e}")
        
        return "no_media"

    def download_image_file(self, message, news):
        """Скачивает файл изображения"""
        for attempt in range(3):
            try:
                # Создаем уникальное имя файла
                filename = f"telegram_photo_{message.id}_{int(time.time())}.jpg"
                filepath = f"media/news_images/{filename}"
                
                print(f"🖼️ Попытка {attempt + 1}: Скачиваем фото...")
                
                # Скачиваем медиа
                downloaded_path = self.client.download_media(
                    message.media,
                    file=filepath
                )
                
                if downloaded_path and os.path.exists(downloaded_path):
                    file_size = os.path.getsize(downloaded_path)
                    print(f"✅ Фото скачано: {file_size} байт")
                    
                    # Проверяем минимальный размер файла (1KB)
                    if file_size > 1024:
                        news.image.name = f'news_images/{filename}'
                        return "photo"
                    else:
                        print("⚠️ Файл слишком маленький, возможно поврежден")
                        os.remove(downloaded_path)
                else:
                    print("⚠️ Файл не был скачан или не существует")
                    
            except Exception as e:
                print(f"⚠️ Ошибка скачивания фото (попытка {attempt + 1}): {e}")
                time.sleep(2)
        
        return "no_media"

    def convert_telegram_date(self, telegram_date):
        """Преобразует дату Telegram в datetime без временной зоны"""
        try:
            if telegram_date.tzinfo is None:
                return telegram_date
            
            utc_date = telegram_date.astimezone(pytz.UTC)
            return utc_date.replace(tzinfo=None)
            
        except Exception as e:
            print(f"⚠️ Ошибка преобразования даты: {e}")
            return datetime.now()

    def create_title(self, text):
        """Создает заголовок из текста сообщения"""
        clean_text = ' '.join(text.split())
        first_line = clean_text.split('\n')[0].strip()
        
        if len(first_line) > 100:
            return first_line[:97] + "..."
        
        if len(first_line) < 20:
            words = clean_text.split()[:10]
            return ' '.join(words)
            
        return first_line

    def clean_content(self, text):
        """Очищает контент, сохраняя структуру"""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        return '\n'.join(lines)

def main():
    """Запускает парсер"""
    parser = FullChannelParser()
    parser.start()

if __name__ == "__main__":
    main()