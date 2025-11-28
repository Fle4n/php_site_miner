# news/models.py
from django.db import models
from django.utils import timezone

class News(models.Model):
    title = models.CharField(max_length=200, verbose_name='Заголовок')
    content = models.TextField(verbose_name='Содержание')
    short_description = models.TextField(max_length=300, verbose_name='Краткое описание', blank=True)
    image = models.ImageField(upload_to='news_images/', verbose_name='Изображение', blank=True, null=True)
    telegram_date = models.DateTimeField(verbose_name='Дата публикации в Telegram', default=timezone.now)
    created_date = models.DateTimeField(default=timezone.now, verbose_name='Дата создания в системе')
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-telegram_date']  # Сортировка по дате Telegram по убыванию
    
    def save(self, *args, **kwargs):
        if not self.short_description and self.content:
            self.short_description = self.content[:297] + '...' if len(self.content) > 300 else self.content
        super().save(*args, **kwargs)
