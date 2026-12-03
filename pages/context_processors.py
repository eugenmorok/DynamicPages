"""
Контекстный процессор для общих переменных шаблонов.
Всегда доступны: site_title, site_description, categories, last_year.
"""
from .models import PageCategory, SiteSetting
from django.db.models import Count
from django.utils import timezone


def common_settings(request):
    return {
        'site_title': SiteSetting.get_value('site_title', 'DynamicPages'),
        'site_description': SiteSetting.get_value('site_description', ''),
        'last_year': str(timezone.now().year),
        'categories': PageCategory.objects.filter(
            is_active=True
        ).annotate(page_count=Count('pages')).order_by('title'),
    }
