"""Юнит-тесты моделей и форм приложения pages."""
import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from pages.models import Page, PageCategory, PageBlock, SiteSetting, Comment, Subscription, MediaGallery
from pages.forms import PageForm, PageCategoryForm, SearchForm


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(username='admin', password='admin123', is_staff=True)


@pytest.fixture
def category(db):
    return PageCategory.objects.create(title='Новости', slug='news', description='Новости проекта')


@pytest.fixture
def published_page(db, admin_user, category):
    return Page.objects.create(
        title='Привет мир',
        slug='hello-world',
        content='<p>Контент</p>',
        excerpt='Описание',
        category=category,
        author=admin_user,
        status=Page.PUBLISHED,
        published_at=timezone.now(),
    )


# ==================== Модели ====================

class TestPage:
    def test_auto_slug_on_create(self, db, category):
        page = Page.objects.create(title='Test Page', category=category)
        assert page.slug == 'test-page'

    def test_slug_unique_increment(self, db, category):
        Page.objects.create(title='Test', category=category)
        page2 = Page.objects.create(title='Test', category=category)
        assert page2.slug == 'test-1'

    def test_published_at_auto_set(self, db, category):
        page = Page.objects.create(title='Публикация', status=Page.PUBLISHED, category=category)
        assert page.published_at is not None

    def test_draft_has_no_published_at(self, db, category):
        page = Page.objects.create(title='Черновик', status=Page.DRAFT, category=category)
        assert page.published_at is None

    def test_increment_view_count(self, db, published_page):
        published_page.increment_view_count()
        published_page.refresh_from_db()
        assert published_page.view_count == 1

    def test_str(self, db, published_page):
        assert str(published_page) == 'Привет мир'

    def test_get_absolute_url(self, db, published_page):
        assert published_page.get_absolute_url() == '/page/hello-world/'


class TestPageCategory:
    def test_str_and_url(self, db, category):
        assert str(category) == 'Новости'
        assert category.get_absolute_url() == '/category/news/'


class TestComment:
    def test_str(self, db, published_page):
        comment = Comment.objects.create(page=published_page, name='Иван', text='Отличная статья')
        assert 'Иван' in str(comment)

    def test_default_status_pending(self, db, published_page):
        comment = Comment.objects.create(page=published_page, name='Иван', text='Текст')
        assert comment.status == 'pending'


class TestSubscription:
    def test_unique_email(self, db):
        Subscription.objects.create(email='test@example.com')
        with pytest.raises(ValidationError):
            s = Subscription(email='test@example.com')
            s.full_clean()


class TestSiteSetting:
    def test_get_value_default(self, db):
        assert SiteSetting.get_value('site_title', 'Default') == 'Default'

    def test_get_value_existing(self, db):
        SiteSetting.objects.create(key='site_title', value='MySite', label='Название')
        assert SiteSetting.get_value('site_title', 'Default') == 'MySite'


# ==================== Формы ====================

class TestPageForm:
    def test_valid_form(self, db, category):
        form = PageForm(data={
            'title': 'Тестовая страница',
            'slug': 'test-page',
            'category': category.pk,
            'content': '<p>Hello</p>',
            'status': Page.PUBLISHED,
        })
        assert form.is_valid(), form.errors


class TestSearchForm:
    def test_valid(self):
        form = SearchForm(data={'q': 'новости'})
        assert form.is_valid()

    def test_empty_q(self):
        form = SearchForm(data={'q': ''})
        assert not form.is_valid()