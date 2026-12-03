"""
Кастомный обработчик загрузки файлов для CKEditor 5.

Ограничивает загрузку только изображениями: проверяет расширение файла,
MIME-тип и максимальный размер. Переопределяет встроенную view пакета.
"""
import os

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from django_ckeditor_5.permissions import check_upload_permission
from django_ckeditor_5.storage_utils import get_django_storage


# Разрешённые расширения и их MIME-типы (только растровые изображения)
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp', 'tiff'}

# Распознаём MIME по содержимому (надёжнее, чем доверять заявленному типу)
IMAGE_MAGIC_BYTES = {
    b'\xff\xd8\xff': 'jpeg',
    b'\x89PNG\r\n\x1a\n': 'png',
    b'GIF87a': 'gif',
    b'GIF89a': 'gif',
    b'RIFF': 'webp',
    b'BM': 'bmp',
    b'II*\x00': 'tiff',
    b'MM\x00*': 'tiff',
}


def _detect_image_type(content):
    """Определяем тип изображения по сигнатуре (magic bytes)."""
    for magic, ext in IMAGE_MAGIC_BYTES.items():
        if content.startswith(magic):
            return ext
    return None


# Типы, которые считаем эквивалентными при сверке расширения и содержимого
_EQUIVALENT_TYPES = {
    'jpg': 'jpeg',
    'jpeg': 'jpeg',
    'tif': 'tiff',
    'tiff': 'tiff',
}


def _normalize_type(ext):
    return _EQUIVALENT_TYPES.get(ext, ext)


@require_POST
@check_upload_permission
def upload_file(request):
    """Загрузка файла через CKEditor 5 с проверками безопасности."""
    files = request.FILES
    if not files or 'upload' not in files:
        return JsonResponse(
            {'error': {'message': 'No file uploaded'}},
            status=400,
        )

    upload = files['upload']
    ext = os.path.splitext(upload.name)[1].lstrip('.').lower()

    max_size = getattr(settings, 'CKEDITOR_5_MAX_FILE_SIZE', 10 * 1024 * 1024)

    # 1. Проверка размера
    if upload.size > max_size:
        max_mb = max_size // (1024 * 1024)
        return JsonResponse(
            {'error': {'message': f'File size exceeds {max_mb} MB limit.'}},
            status=400,
        )

    # 2. Проверка расширения
    if ext not in ALLOWED_EXTENSIONS:
        return JsonResponse(
            {'error': {'message': 'Only image files (jpg, png, gif, webp, bmp, tiff) are allowed.'}},
            status=400,
        )

    # 3. Проверка содержимого — реальное изображение по magic bytes
    try:
        header = upload.read(16)
        upload.seek(0)
    except Exception:
        header = b''

    detected = _detect_image_type(header)
    if detected is None:
        return JsonResponse(
            {'error': {'message': 'Uploaded file is not a valid image.'}},
            status=400,
        )

    # 4. Расширение и реальный тип должны совпадать (защита от подмены)
    if _normalize_type(detected) != _normalize_type(ext):
        return JsonResponse(
            {'error': {'message': 'File extension does not match its content.'}},
            status=400,
        )

    # Сохраняем файл в storage
    fs = get_django_storage()
    try:
        filename = fs.save(upload.name, upload)
    except Exception:
        return JsonResponse(
            {'error': {'message': 'Could not save the uploaded file.'}},
            status=500,
        )

    return JsonResponse({'url': fs.url(filename)})