from typing import Iterator, Any, Dict

from adp_operator.core.object_storage.base_stream_object import BaseStreamObject

class ObjectStorage(object):
    def __init__(self, **kwargs):
        self.access_key = kwargs['access_key']
        self.access_secret = kwargs['access_secret']
        self.endpoint = kwargs['endpoint']
        self.bucket_name = kwargs['bucket_name']

class BaseCloudObjectStorage:
    _client = None

    def __init__(self, object_storage: ObjectStorage):
        self.object_storage = object_storage

    @property
    def client(self):
        raise NotImplementedError

    def generate_presigned_put_url(self, object_key: str, expiration: int = 600) -> str:
        """生成预签名URL用于上传"""
        raise NotImplementedError

    def generate_presigned_get_url(self, object_key: str, expiration: int = 600) -> str:
        """生成预签名URL用于上传或下载对象"""
        raise NotImplementedError

    def list_objects(self, data_dir: str) -> Iterator[str]:
        """列出存储桶中的对象"""
        raise NotImplementedError

    def head_object(self, path: str) -> Dict[str, Any]:
        """获取对象元数据"""
        raise NotImplementedError

    def move_object(self, path: str, new_path: str) -> bool:
        raise NotImplementedError

    def get_object(self, object_name) -> BaseStreamObject:
        raise NotImplementedError

    def fget_object(self, bucket_name: str, object_path: str, local_path: str) -> str:
        raise NotImplementedError
