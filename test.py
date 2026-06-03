import requests
import json

BASE_URL = "http://localhost:5000"

# ===== ТЕСТ 1: ПОЛУЧЕНИЕ ССЫЛОК ДЛЯ АВТОРИЗАЦИИ =====
print("\n📡 Тест 1: /api/login")

login_data = [
    {
        "platform": "youtube",
        "client_id": "test_client_id",
        "client_secret": "test_secret",
        "redirect_uri": "http://localhost:5000/callback"
    }]
'''    {
        "platform": "vk",
        "client_id": "test_vk_id",
        "client_secret": "test_vk_secret",
        "redirect_uri": "http://localhost:5000/callback",
        "scopes": ["video", "wall"]
    }'''


try:
    resp = requests.post(f"{BASE_URL}/api/login", json=login_data)
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"Error: {e}")

# ===== ТЕСТ 2: ЗАГРУЗКА ВИДЕО (имитация) =====
print("\n\n📡 Тест 2: /api/upload")

upload_data = [
    {
        "platform": "youtube",
        "creds": {"access_token": "fake_token", "refresh_token": "fake_refresh"},
        "title": "Test Video",
        "description": "Test description",
        "category": "People & Blogs",
        "video_path": "/fake/path/video.mp4",
        "tags": ["test"],
        "privacy": "private"
    },
    {
        "platform": "vk",
        "creds": "fake_vk_token",
        "title": "Test Video VK",
        "description": "Test description",
        "video_path": "/fake/path/video.mp4",
        "privacy": "private"
    }
]

try:
    resp = requests.post(f"{BASE_URL}/api/upload", json=upload_data)
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"Error: {e}")

print("\n✅ Тесты завершены")