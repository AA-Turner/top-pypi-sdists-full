import logging
import os
from datetime import timedelta, datetime
from typing import Iterator, Dict, Any, Optional

from minio import Minio
from minio.commonconfig import CopySource
from minio.helpers import DictType
from urllib3 import BaseHTTPResponse

from adp_operator.core.object_storage.base import BaseCloudObjectStorage
from adp_operator.core.object_storage.base_stream_object import BaseStreamObject



class MinioStreamObject(BaseStreamObject):
    def __init__(self, resp: BaseHTTPResponse):
        self.resp = resp
        self.content = None
        self.chunk = 2000

    def read(self):
        if not self.content:
            self.content = self.resp.read().decode()
        return self.content


class MinioCloudObjectStorage(BaseCloudObjectStorage):
    @property
    def client(self):
        if not self._client:
            if 'http://' in self.object_storage.endpoint:
                secure = False
                endpoint = self.object_storage.endpoint[len('http://'):]
            else:
                secure = True
                endpoint = self.object_storage.endpoint[len('https://'):]
            self._client = Minio(
                endpoint=endpoint,
                access_key=self.object_storage.access_key,
                secret_key=self.object_storage.access_secret,
                secure=secure,
            )
        return self._client

    def generate_presigned_put_url(self, object_key: str, expiration: int = 600) -> str:
        presigned_url = self.client.get_presigned_url(
            "PUT",
            bucket_name=self.object_storage.bucket_name, object_name=object_key, expires=timedelta(seconds=expiration)
        )
        logging.info("Generated presigned url: %s", presigned_url)
        return presigned_url

    def generate_presigned_get_url(self, object_key: str, expiration: int = 600) -> str:
        # import copy
        # endpoint =copy.copy(self.object_storage.endpoint)
        # scheme, domain = endpoint[:endpoint.find('://') + 3 ], endpoint[endpoint.find('://') + 3:]
        # new_object_key = copy.copy(object_key)
        # if self.object_storage.bucket_name in object_key:
        #     new_object_key = object_key.replace(self.object_storage.bucket_name, '')
        # return f'{scheme}{self.object_storage.bucket_name}.{domain}/{new_object_key}'
        # if any([target in object_key for target in ['dp_tech/', 'figure_extractor/', 'data_extreact/']]):
        #     return f'{self.object_storage.endpoint}/{object_key}'
        presigned_url = self.client.get_presigned_url(
            "GET",
            bucket_name=self.object_storage.bucket_name, object_name=object_key, expires=timedelta(seconds=expiration)
        )
        logging.info("Generated presigned get  url: %s", presigned_url)
        return presigned_url

    def bucket_exists(self, bucket_name: str) -> bool:
        """
        Check if a bucket exists.

        :param bucket_name: Name of the bucket.
        :return: True if the bucket exists.

        Example::
            if client.bucket_exists("my-bucket"):
                print("my-bucket exists")
            else:
                print("my-bucket does not exist")
        """
        return self.client.bucket_exists(bucket_name)

    def list_objects(self, data_dir: str) -> Iterator[str]:
        """列出MinIO存储桶中的对象"""
        try:
            # Minio的list_objects方法返回Object的迭代器
            objects = self.client.list_objects(
                bucket_name=self.object_storage.bucket_name,
                prefix=data_dir,
                recursive=True
            )
            for obj in objects:
                yield obj.object_name
        except Exception as e:
            logging.error(f"Failed to list objects in MinIO directory({data_dir}), error: {str(e)}")
            raise ValueError(f"Failed to process MinIO directory({data_dir}), error: {str(e)}")

    def head_object(self, path: str) -> Dict[str, Any]:
        """获取MinIO对象元数据"""
        try:
            # Minio使用stat_object来获取对象元数据
            file_name = os.path.basename(path)
            stats = self.client.stat_object(self.object_storage.bucket_name, path)
            return {
                'name': file_name,
                'path': path,
                'mime_type': getattr(stats, 'content_type', 'application/octet-stream'),
                'size': stats.size,
                'file_metadata': {
                    'last_modified': stats.last_modified,
                    'etag': stats.etag,
                },
            }
        except Exception as e:
            logging.warning(f"Failed to get MinIO object metadata for {path}: {str(e)}")
            return {}

    def move_object(self, source_path: str, destination_path: str) -> bool:
        """
        移动MinIO对象到新位置

        实现原理：先复制对象到新位置，然后删除原对象
        """
        try:
            # 检查源对象是否存在
            try:
                self.client.stat_object(self.object_storage.bucket_name, source_path)
            except Exception as e:
                logging.error(f"Source object {source_path} does not exist: {str(e)}")
                return False

            self.client.copy_object(
                bucket_name=self.object_storage.bucket_name,
                object_name=destination_path,
                source=CopySource(self.object_storage.bucket_name, source_path)
            )

            # 复制成功后删除原对象
            self.client.remove_object(
                bucket_name=self.object_storage.bucket_name,
                object_name=source_path
            )

            logging.info(f"Successfully moved object from {source_path} to {destination_path}")
            return True

        except Exception as e:
            logging.error(f"Failed to move object from {source_path} to {destination_path}: {str(e)}")
            return False

    def get_object(self, object_name) -> BaseStreamObject:
        response = self.client.get_object(self.object_storage.bucket_name, object_name)
        return MinioStreamObject(response)

    def fget_object(self, bucket_name: str, object_path: str, local_path: str) -> str:
        self.client.fget_object(
            bucket_name,
            object_path,
            local_path
        )

    def fput_object(self,
                    bucket_name: str,
                    object_name: str,
                    file_path: str,
                    content_type: str = "application/octet-stream",
                    metadata: Optional[DictType] = None,
                    sse = None,
                    progress = None,
                    part_size = 0,
                    num_parallel_uploads = 3,
                    tags = None,
                    retention = None,
                    legal_hold = False,
                    ) -> str:
        return self.client.fput_object(
            bucket_name,
            object_name,
            file_path,
            content_type,
            metadata,
            sse,
            progress,
            part_size,
            num_parallel_uploads,
            tags,
            retention,
            legal_hold,
        )


    def presigned_get_object(
            self,
            bucket_name: str,
            object_name: str,
            expires: timedelta = timedelta(days=7),
            response_headers: Optional[DictType] = None,
            request_date: Optional[datetime] = None,
            version_id: Optional[str] = None,
            extra_query_params: Optional[DictType] = None,
    ) -> str:
        return self.client.presigned_get_object(
            bucket_name=bucket_name,
            object_name=object_name,
            expires=expires,
            response_headers=response_headers,
            request_date=request_date,
            version_id=version_id,
            extra_query_params=extra_query_params
        )
