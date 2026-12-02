"""Object storage access used by the dataset cache."""


def field(value, name):
    return value[name] if isinstance(value, dict) else getattr(value, name)


def create_storage(config):
    from adp_operator.core.object_storage.base import ObjectStorage

    storage_type = field(config, "ttype")
    if storage_type in ("minio", "s3"):
        from adp_operator.core.object_storage.minio_object_storage import MinioCloudObjectStorage
        storage_class = MinioCloudObjectStorage
    elif storage_type == "tos":
        from adp_operator.core.object_storage.tos_object_storage import TOSCloudObjectStorage
        storage_class = TOSCloudObjectStorage
    else:
        raise ValueError(f"不支持的对象存储类型: {storage_type}")
    return storage_class(ObjectStorage(
        access_key=field(config, "access_key"),
        access_secret=field(config, "access_secret"),
        endpoint=field(config, "host"),
        bucket_name=field(config, "bucket_name"),
    ))
