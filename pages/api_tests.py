"""API и маршрутные тесты приложения pages."""
import pytest
from django.test import Client
from django.contrib.auth.models import User
from django.urls import reverse

from pages.models import Page, PageCategory


@pytest.fixture
def client(db):
    return Client()


@pytest.fixture
def category(db):
    return PageCategory.objects.create(title='Новости', slug='news')


@pytest.fixture
def page(db, category):
    return Page.objects.create(title='Страница', slug='nasha-stranica', category=category, status=Page.PUBLISHED)


class TestHealth:
    def test_health_ok(self, client):
        r = client.get(reverse('pages:api_health'))
        assert r.status_code == 200
        assert r.json()['status'] == 'ok'


class TestPublicRoutes:
    def test_home(self, client):
        assert client.get(reverse('pages:home')).status_code == 200

    def test_page_list(self, client):
        assert client.get(reverse('pages:page_list')).status_code == 200

    def test_page_detail_published(self, client, page):
        assert client.get(reverse('pages:page_detail', args=[page.slug])).status_code == 200

    def test_page_detail_404(self, client):
        assert client.get('/page/ne-suschestvuet/').status_code == 404

    def test_category_detail(self, client, category):
        assert client.get(reverse('pages:category_detail', args=[category.slug])).status_code == 200

    def test_sitemap(self, client):
        r = client.get(reverse('pages:sitemap_xml'))
        assert r.status_code == 200
        assert 'xml' in r['Content-Type']

    def test_robots(self, client):
        assert client.get(reverse('pages:robots_txt')).status_code == 200


class TestAuthRoutes:
    def test_create_requires_login(self, client):
        r = client.get(reverse('pages:page_create'))
        assert r.status_code == 302

    def test_authenticated_can_access_create(self, client, db):
        User.objects.create_user(username='admin', password='admin123')
        assert client.login(username='admin', password='admin123')
        assert client.get(reverse('pages:page_create')).status_code == 200


class TestGallery:
    def test_gallery_list(self, client):
        assert client.get(reverse('pages:gallery_list')).status_code == 200