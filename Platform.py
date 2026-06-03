import secrets
import hashlib
import base64
import string
from typing import List, Optional
import os
import requests

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import vk_api
from vk_api.upload import VkUpload


class Platform:
    def __init__(self):
        self.code_verifier = self.generate_code_verifier()
        self.code_challenge = self.generate_code_challenge(self.code_verifier)

    @staticmethod
    def generate_code_verifier(length: int = 64) -> str:
        if not (43 <= length <= 128):
            raise ValueError("Длина code_verifier должна быть от 43 до 128 символов")

        alphabet = string.ascii_letters + string.digits + "_-"
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    @staticmethod
    def generate_code_challenge(code_verifier: str) -> str:
        digest = hashlib.sha256(code_verifier.encode('utf-8')).digest()
        return base64.urlsafe_b64encode(digest).decode('utf-8').strip('=')
    
    def get_authorization_url(self):
        raise NotImplementedError

class YouTube(Platform):
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str):
        super().__init__()
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def get_authorization_url(self) -> str:
        from google_auth_oauthlib.flow import Flow

        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.redirect_uri]
                }
            },
            scopes=["https://www.googleapis.com/auth/youtube.upload"],
            redirect_uri=self.redirect_uri,
        )

        authorization_url, _ = flow.authorization_url(
            access_type='offline',
            prompt='consent',
            code_challenge=self.code_challenge,
            code_challenge_method='S256'
        )
        return authorization_url

class VK(Platform):
    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        scopes: Optional[List[str]] = None,
        state: Optional[str] = None
    ):
        super().__init__()
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scopes = scopes or ["vkid.personal_info"] 
        self.state = state or secrets.token_urlsafe(16)  
        self.auth_url = "https://id.vk.com/authorize"
        self.token_url = "https://api.vk.com/oauth/access_token"

    def get_authorization_url(self) -> str:
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": ",".join(self.scopes),  
            "code_challenge": self.code_challenge,
            "code_challenge_method": "S256",
            "state": self.state
        }
        import urllib.parse
        query = urllib.parse.urlencode(params)
        return f"{self.auth_url}?{query}"

    def exchange_code_for_tokens(self, code: str, device_id: str = None) -> dict:
        import requests

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": self.redirect_uri,
            "code": code,
            "grant_type": "authorization_code",
            "code_verifier": self.code_verifier,
        }
        if device_id:
            data["device_id"] = device_id

        response = requests.post(self.token_url, data=data)
        return response.json()


class Uploader:
    def __init__(self):
        raise NotImplementedError
    
    @staticmethod
    def get_category_id(category):
        category_to_id = {
        'Film & Animation':'1',
        'Cars & Vehicles':'2',
        'Music':'10',
        'Pets & Animals':'15',
        'Sport':'17',
        'Travel & Events':'19',
        'Gaming':'20',
        'People & Blogs':'22',
        'Comedy':'23',
        'Entertainment':'24',
        'News & Politics':'25',
        'How-to & Style':'26',
        'Education':'27',
        'Science & Technology':'28',
        'Non-profits & Activism':'29'
        }
        return category_to_id.get(category, '22')

    def upload_video(self, title, video_path, description=None, category=None, image_path=None,
                     tags=None, privacy="private"):
        raise NotImplementedError
    
class YouTubeUploader(Uploader):
    def __init__(self, creds_dict):
        self.creds = Credentials(
            token=creds_dict['token'],
            refresh_token=creds_dict['refresh_token'],
            token_uri=creds_dict['token_uri'],
            client_id=creds_dict['client_id'],
            client_secret=creds_dict['client_secret'],
            scopes=creds_dict['scopes']
        )

    def get_service(self):
        if self.creds.expired and self.creds.refresh_token:
            self.creds.refresh(Request())
        return build('youtube', 'v3', credentials=self.creds)

    def upload_video(self, title, description, category, video_path, image_path=None,
                     tags=None, privacy="private"):
        youtube = self.get_service()

        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': tags or [],
                'categoryId': self.get_category_id(category)
            },
            'status': {
                'privacyStatus': privacy,
                'selfDeclaredMadeForKids': False
            }
        }

        media = MediaFileUpload(video_path, chunksize=1024*1024, resumable=True)
        request = youtube.videos().insert(part='snippet,status', body=body, media_body=media)

        response = None
        while response is None:
            status, response = request.next_chunk()

        video_id = response['id']

        if image_path:
            try:
                youtube.thumbnails().set(
                    videoId=video_id,
                    media_body=MediaFileUpload(image_path, mimetype='image/jpeg')
                ).execute()
            except Exception as e:
                print(f"⚠️ Ошибка обложки: {e}")

        return response
    
class VKUploader(Uploader):
    def __init__(self, access_token=None):
        self.access_token = access_token
        self.session = vk_api.VkApi(token=access_token)
        self.upload = VkUpload(self.session)
        self.api = self.session.get_api()

    def upload_video(self, video_path, title, privacy_view, description="", group_id=None):
        try:
            if not os.path.exists(video_path):
                return {
                    'status': 'error',
                    'error': f'File not found: {video_path}'
                }
            
            file_size = os.path.getsize(video_path)
            
            video_info = self.api.video.save(
                name=title,
                description=description,
                group_id=group_id,
                privacy_view=privacy_view,
                wallpost=False,
                no_comments=False,
                repeat=True
            )
            
            upload_url = video_info['upload_url']
            video_id = video_info.get('video_id')
            
            # Загружаем видео
            with open(video_path, 'rb') as f:
                files = {'video_file': f}
                response = requests.post(upload_url, files=files)
            
            # Проверяем ответ
            if response.status_code == 200:
                result = response.json()
                return {
                    'status': 'success',
                    'video_id': result.get('video_id', video_id),
                    'message': 'Video uploaded successfully'
                }
            else:
                return {
                    'status': 'error',
                    'error': f'Upload failed with status {response.status_code}',
                    'details': response.text
                }
                
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }