# news/views.py
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import News

def news_list(request):
    # Получаем параметры для бесконечной прокрутки
    page = request.GET.get('page', 1)
    per_page = 20
    
    # Получаем 10 последних новостей для бегущей строки
    latest_news = News.objects.all().order_by('-telegram_date')[:10]
    
    # Получаем все новости для основной ленты
    news_list = News.objects.all().order_by('-telegram_date')
    
    # Пагинация для бесконечной прокрутки
    paginator = Paginator(news_list, per_page)
    
    try:
        news_page = paginator.page(page)
    except:
        news_page = paginator.page(1)
    
    # Если это AJAX запрос, возвращаем JSON
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        news_data = []
        for news in news_page:
            news_data.append({
                'id': news.id,
                'title': news.title,
                'short_description': news.short_description,
                'image_url': news.image.url if news.image else '',
                'date': news.telegram_date.strftime("%d.%m.%Y"),
                'url': f'/news/{news.id}/'
            })
        
        return JsonResponse({
            'news': news_data,
            'has_next': news_page.has_next(),
            'next_page': news_page.next_page_number() if news_page.has_next() else None
        })
    
    # Обычный запрос - отдаем шаблон
    return render(request, 'news/news_list.html', {
        'news_list': news_page,
        'latest_news': latest_news,
    })

def news_detail(request, pk):
    news = get_object_or_404(News, pk=pk)
    return render(request, 'news/news_detail.html', {'news': news})

def about(request):
    return render(request, 'news/about.html')

def contacts(request):
    return render(request, 'news/contacts.html')

def home(request):
    return render(request, 'news/home.html')