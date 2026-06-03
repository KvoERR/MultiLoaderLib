from flask import Flask, request, jsonify
from flask_cors import CORS
from typing import List, Dict, Optional
import datetime
from Platform import YouTube,VK,YouTubeUploader,VKUploader

app = Flask(__name__)
CORS(app)

@app.route("/api/login", methods=["POST"])
def login():
    """
    Даёт ссылки для авторизации
    [
        {
            "platform": "youtube",
            "client_id": "xxx",
            "client_secret": "xxx",
            "redirect_uri": "https://example.com/callback"
        },
        {
            "platform": "vk",
            "client_id": "xxx",
            "client_secret": "xxx",
            "redirect_uri": "https://example.com/callback",
            "scopes": ["photos", "wall"]
        }
    ]
    """
    data = request.get_json()

    if not isinstance(data, list):
        return jsonify({
            'error': 'Invalid data format',
            'message': 'Expected an array of objects, got ' + type(data).__name__,
            'received': data
        }), 400
    
    urls = []  # Список для результатов

    for idx, client_data in enumerate(data):
        # Извлекаем данные
        platform = client_data.get('platform')
        client_id = client_data.get('client_id')
        client_secret = client_data.get('client_secret')
        redirect_uri = client_data.get('redirect_uri')
        
        # Генерируем URL в зависимости от платформы
        url_item = {
            'index': idx,
            'platform': platform
        }
        
        try:
            if platform == 'youtube':
                youtube = YouTube(client_id, client_secret, redirect_uri)
                url_item['url'] = youtube.get_authorization_url()
                url_item['status'] = 'success'
                
            elif platform == 'vk':
                scopes = client_data.get('scopes', [])
                vk = VK(client_id, client_secret, redirect_uri, scopes)
                url_item['url'] = vk.get_authorization_url()
                url_item['status'] = 'success'
                if scopes:
                    url_item['scopes'] = scopes
            else:
                url_item['status'] = 'error'
                url_item['error'] = f'Unsupported platform: {platform}'
                
        except Exception as e:
            url_item['status'] = 'error'
            url_item['error'] = str(e)
        
        urls.append(url_item)
    
    # Проверяем, есть ли успешные результаты
    success_urls = [item for item in urls if item.get('status') == 'success']
    
    if not success_urls:
        return jsonify({
            'error': 'No valid authorization URLs generated',
            'details': urls
        }), 400
    
    return jsonify(urls), 200
    
@app.route("/api/upload", methods=["POST"])
def upload_video():
    """
    Загружает видео на площадки
    [
        {
            "platform": "youtube",
            "creds": {"access_token": "...", "refresh_token": "..."},
            "title": "xxx",
            "description": "xxx",
            "category": "xxx",
            "video_path": "xxx",
            "image_path": "xxx",
            "tags": [],
            "privacy": "xxx"
        },
        {
            "platform": "vk",
            "creds": "vk_token_123",
            "title": "xxx",
            "description": "xxx",
            "video_path": "xxx"
        }
    ]
    """
    data = request.get_json()

    if not isinstance(data, list):
        return jsonify({
            'error': 'Invalid data format',
            'message': 'Expected an array of objects, got ' + type(data).__name__,
            'received': data
        }), 400

    results = []  # Отчёты по каждой загрузке

    for idx, client_data in enumerate(data):
        # Извлекаем данные
        platform = client_data.get('platform')
        title = client_data.get('title')
        video_path = client_data.get('video_path')
        description = client_data.get('description', '')
        category = client_data.get('category', '22')
        image_path = client_data.get('image_path', '')
        tags = client_data.get('tags', [])
        privacy = client_data.get('privacy', 'public')

        upload_result = {
            'index': idx,
            'platform': platform,
            'status': 'pending',
            'video_title': title
        }

        try:
            if platform == 'youtube':
                creds = client_data.get('creds')
                uploader = YouTubeUploader(creds)
                result = uploader.upload_video(
                    title=title,
                    description=description,
                    category=category,
                    video_path=video_path,
                    image_path=image_path,
                    tags=tags,
                    privacy=privacy
                )
                upload_result['status'] = result['status']
                upload_result['video_id'] = result['video_id']

            elif platform == 'vk':
                creds = client_data.get('creds')
                uploader = VKUploader(creds)
                result = uploader.upload_video(
                    video_path=video_path,
                    title=title,
                    privacy_view=privacy,
                    description=description
                )
                upload_result['status'] = result['status']
                upload_result['video_id'] = result['video_id']

            else:
                upload_result['status'] = 'error'
                upload_result['error'] = f'Unsupported platform: {platform}'

        except Exception as e:
            upload_result['status'] = 'error'
            upload_result['error'] = str(e)

        results.append(upload_result)

    return jsonify({
        'success': all(r['status'] == 'success' for r in results if r['platform'] != 'error'),
        'results': results
    }), 200 if all(r.get('status') == 'success' for r in results) else 400