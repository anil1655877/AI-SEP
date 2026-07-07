import os
from abc import ABC, abstractmethod
from typing import Dict

class BaseStorage(ABC):
    """
    Abstract Base Class for file storage services, enabling clean swaps
    between local workspace files and Amazon S3 buckets.
    """
    @abstractmethod
    async def generate_presigned_upload_url(self, key: str, mime_type: str, size_bytes: int) -> Dict[str, str]:
        pass

    @abstractmethod
    async def generate_presigned_download_url(self, key: str, expire_seconds: int = 900) -> str:
        pass

    @abstractmethod
    async def delete_file(self, key: str) -> None:
        pass

class LocalStorageProvider(BaseStorage):
    """
    A concrete storage provider that mocks presigned interactions
    and performs operations on local system folders inside the workspace.
    """
    def __init__(self, upload_dir: str = "uploads"):
        self.upload_dir = upload_dir
        os.makedirs(self.upload_dir, exist_ok=True)

    async def generate_presigned_upload_url(self, key: str, mime_type: str, size_bytes: int) -> Dict[str, str]:
        # Return mock parameters instructing client to upload to local dev server routes
        return {
            "upload_url": f"http://localhost:8000/api/v1/attachments/upload-mock?key={key}",
            "file_key": key
        }

    async def generate_presigned_download_url(self, key: str, expire_seconds: int = 900) -> str:
        # Returns route serving file assets
        return f"http://localhost:8000/api/v1/attachments/download-mock/{key}"

    async def delete_file(self, key: str) -> None:
        file_path = os.path.join(self.upload_dir, key)
        if os.path.exists(file_path):
            os.remove(file_path)
