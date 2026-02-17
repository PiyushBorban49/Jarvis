"""
Google Drive integration
"""
import os
import io
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
from utils.logging_config import logger
from utils.error_handling import retry_with_backoff

class GoogleDriveClient:
    def __init__(self):
        self.creds = None
        self.service = None
        
    def authenticate(self):
        """Authenticate with Google Drive (reuse Gmail OAuth)"""
        from integrations.gmail_oauth import gmail_oauth
        self.creds = gmail_oauth.authenticate()
        
        if self.creds:
            self.service = build('drive', 'v3', credentials=self.creds)
            logger.info("Google Drive authenticated")
        
    @retry_with_backoff(max_retries=3)
    def upload_file(self, file_path: str, folder_id: str = None) -> dict:
        """Upload file to Google Drive"""
        if not self.service:
            self.authenticate()
        
        if not self.service:
            return {"error": "Google Drive not authenticated"}
        
        try:
            file_name = Path(file_path).name
            file_metadata = {'name': file_name}
            
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            media = MediaFileUpload(file_path, resumable=True)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()
            
            logger.info(f"Uploaded {file_name} to Google Drive")
            return {
                "status": "success",
                "file_id": file['id'],
                "name": file['name'],
                "link": file.get('webViewLink', '')
            }
        except Exception as e:
            logger.error(f"Google Drive upload error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def download_file(self, file_id: str, destination: str) -> dict:
        """Download file from Google Drive"""
        if not self.service:
            self.authenticate()
        
        if not self.service:
            return {"error": "Google Drive not authenticated"}
        
        try:
            request = self.service.files().get_media(fileId=file_id)
            
            fh = io.FileIO(destination, 'wb')
            downloader = MediaIoBaseDownload(fh, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
                logger.info(f"Download progress: {int(status.progress() * 100)}%")
            
            logger.info(f"Downloaded file to {destination}")
            return {"status": "success", "path": destination}
        except Exception as e:
            logger.error(f"Google Drive download error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def list_files(self, query: str = "", max_results: int = 10) -> dict:
        """List files in Google Drive"""
        if not self.service:
            self.authenticate()
        
        if not self.service:
            return {"error": "Google Drive not authenticated"}
        
        try:
            results = self.service.files().list(
                q=query,
                pageSize=max_results,
                fields="files(id, name, mimeType, modifiedTime, webViewLink)"
            ).execute()
            
            files = results.get('files', [])
            
            return {
                "status": "success",
                "files": [
                    {
                        "id": f['id'],
                        "name": f['name'],
                        "type": f['mimeType'],
                        "modified": f.get('modifiedTime', ''),
                        "link": f.get('webViewLink', '')
                    }
                    for f in files
                ]
            }
        except Exception as e:
            logger.error(f"Google Drive list error: {e}")
            return {"error": str(e)}
    
    @retry_with_backoff(max_retries=3)
    def create_folder(self, folder_name: str, parent_id: str = None) -> dict:
        """Create folder in Google Drive"""
        if not self.service:
            self.authenticate()
        
        if not self.service:
            return {"error": "Google Drive not authenticated"}
        
        try:
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            
            if parent_id:
                file_metadata['parents'] = [parent_id]
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id, name, webViewLink'
            ).execute()
            
            logger.info(f"Created folder: {folder_name}")
            return {
                "status": "success",
                "folder_id": folder['id'],
                "name": folder['name'],
                "link": folder.get('webViewLink', '')
            }
        except Exception as e:
            logger.error(f"Google Drive create folder error: {e}")
            return {"error": str(e)}

# Singleton
gdrive_client = GoogleDriveClient()
