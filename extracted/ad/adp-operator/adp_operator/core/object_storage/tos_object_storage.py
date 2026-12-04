import logging
import os
from datetime import timedelta
from typing import Iterator, Dict, Any

import requests
from tos import TosClientV2, HttpMethodType
from adp_operator.core.object_storage.base import BaseCloudObjectStorage

logger = logging.getLogger(__name__)


class TOSCloudObjectStorage(BaseCloudObjectStorage):
    @property
    def client(self) -> TosClientV2:
        if not self._client:
            if 'cn-shanghai' in self.object_storage.endpoint:
                region='cn-shanghai'
            else:
                region = 'cn-beijing'
            self._client = TosClientV2(
                ak=self.object_storage.access_key,
                sk=self.object_storage.access_secret,
                endpoint=self.object_storage.endpoint,
                region=region,
            )
        return self._client

    def generate_presigned_put_url(self, object_key: str, expiration: int = 600) -> str:
        """为火山引擎TOS生成预签名URL[1](@ref)"""
        try:
            # TOS生成预签名URL，支持PUT方法用于上传
            presigned_url = self.client.pre_signed_url(
                http_method=HttpMethodType.Http_Method_Put,
                bucket=self.object_storage.bucket_name,
                key=object_key,
                expires=expiration,
            )
            logger.info("Generated TOS presigned url for object: %s", object_key)
            return presigned_url.signed_url
        except Exception as e:
            logger.error("Failed to generate TOS presigned URL for %s: %s", object_key, str(e))
            raise

    def generate_presigned_get_url(self, object_key: str, expiration: int = 600) -> str:
        public_prefixes = ('dp_tech/', 'figure_extractor/', 'data_extreact/')
        if object_key.startswith(public_prefixes):
            endpoint = self.object_storage.endpoint.rstrip('/')
            scheme, separator, domain = endpoint.partition('://')
            if not separator:
                scheme, domain = 'https', endpoint
            bucket_prefix = f'{self.object_storage.bucket_name}.'
            if not domain.startswith(bucket_prefix):
                domain = f'{bucket_prefix}{domain}'
            return f'{scheme}://{domain}/{object_key.lstrip("/")}'
        try:
            # TOS生成预签名URL，支持PUT方法用于上传
            presigned_url = self.client.pre_signed_url(
                http_method=HttpMethodType.Http_Method_Get,
                bucket=self.object_storage.bucket_name,
                key=object_key,
                expires=expiration
            )
            logger.info("Generated TOS presigned url for object: %s", object_key)
            return presigned_url.signed_url
        except Exception as e:
            logger.error("Failed to generate TOS presigned URL for %s: %s", object_key, str(e))
            raise

    def list_objects(self, data_dir: str) -> Iterator[str]:
        """列出TOS存储桶中的对象"""
        try:
            # TOS使用list_objects_v2或类似方法列出对象
            list_params = {
                'bucket': self.object_storage.bucket_name,
                'prefix': data_dir
            }

            continuation_token = None
            while True:
                if continuation_token:
                    list_params['ContinuationToken'] = continuation_token

                # TOS的列表对象方法可能有所不同，这里使用通用模式
                response = self.client.list_objects(**list_params)

                if hasattr(response, 'contents') and response.contents:
                    for obj in response.contents:
                        yield obj.key

                # 检查是否有更多结果
                if hasattr(response, 'is_truncated') and response.is_truncated:
                    continuation_token = getattr(response, 'next_continuation_token', None)
                else:
                    break

        except Exception as e:
            logger.error(f"Failed to list objects in TOS directory({data_dir}), error: {str(e)}")
            raise ValueError(f"Failed to process TOS directory({data_dir}), error: {str(e)}")

    def head_object(self, path: str) -> Dict[str, Any]:
        """获取TOS对象元数据"""
        try:
            file_name = os.path.basename(path)
            # TOS使用head_object或类似方法获取对象元数据
            response = self.client.head_object(
                bucket=self.object_storage.bucket_name,
                key=path
            )

            return {
                'name': file_name,
                'path': path,
                'mime_type': getattr(response, 'content_type', 'application/octet-stream'),
                'size': getattr(response, 'content_length', 0),
                'file_metadata': {
                    'last_modified': getattr(response, 'last_modified', None),
                    'etag': getattr(response, 'etag', ''),
                },
            }
        except Exception as e:
            logger.warning(f"Failed to get TOS object metadata for {path}: {str(e)}")
            return {}

    def move_object(self, source_path: str, destination_path: str) -> bool:
        return False

    def bucket_exists(self, bucket_name: str) -> bool:
        return self.object_storage.bucket_name == bucket_name
    def get_object(self, object_name):
        # output = self.client.get_object(self.object_storage.bucket_name, object_name)
        raise NotImplementedError

    def fget_object(self, bucket_name: str, object_path: str, local_path: str) -> str:
        get_object_url = self.generate_presigned_get_url(
            object_path
        )
        with requests.get(get_object_url, stream=True, timeout=30) as response:
            response.raise_for_status()  # 检查HTTP状态码

            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:  # 过滤keep-alive的chunk
                        f.write(chunk)

        # 验证文件是否下载成功
        if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
            file_size = os.path.getsize(local_path)
            logger.info(f"Successfully downloaded {object_path} to {local_path} ({file_size} bytes)")
            return local_path
        else:
            raise ValueError(f"Downloaded file is empty or not created: {local_path}")

    def fput_object(
            self,
            bucket_name: str,
            object_name: str,
            file_path: str,
            content_type: str = "application/octet-stream",
            metadata=None,
            sse=None,
            progress=None,
            part_size=0,
            num_parallel_uploads=3,
            tags=None,
            retention=None,
            legal_hold=False,
    ) -> str:
        """
        上传文件到TOS
        """
        try:
            # 验证文件存在
            if not os.path.exists(file_path):
                raise ValueError(f"File not found: {file_path}")

            # 生成预签名URL
            put_url = self.generate_presigned_put_url(object_name)

            # 读取文件
            with open(file_path, 'rb') as f:
                # 上传文件
                response = requests.put(
                    put_url,
                    data=f,
                    headers={'Content-Type': content_type},
                    timeout=300
                )

            response.raise_for_status()

            # 返回成功
            logger.info(f"Successfully uploaded {file_path} to {object_name}")
            return "uploaded"

        except Exception as e:
            logger.error(f"Failed to upload file: {str(e)}")
            raise

    def presigned_get_object(
            self,
            bucket_name: str,
            object_name: str,
            expires=timedelta(days=7),
            response_headers=None,
            request_date=None,
            version_id=None,
            extra_query_params=None,
    ) -> str:
        """
        生成预签名GET URL
        """
        try:
            # 转换timedelta为秒
            expiration_seconds = int(expires.total_seconds())

            # 调用已有的方法生成URL
            return self.generate_presigned_get_url(
                object_key=object_name,
                expiration=expiration_seconds
            )

        except Exception as e:
            logger.error(f"Failed to generate presigned URL: {str(e)}")
            raise
