import json

from minio import Minio

from app.core.config import MinioConfig
from app.core.logger import logger

minio_client = None
def get_minio_client():
    global minio_client
    if minio_client is None:
        try:
            minio_client = Minio(
                endpoint = MinioConfig.minio_endpoint,
                access_key = MinioConfig.minio_access_key,
                secret_key = MinioConfig.minio_secret_key,
                secure = False # 默认为True 对应https协议
            )

            # 一个项目对应一个桶,创建桶
            bucket_name = MinioConfig.minio_bucket_name
            if not minio_client.bucket_exists(bucket_name):
                minio_client.make_bucket(bucket_name)
            # 设置权限
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": "*"},
                        "Action": ["s3:GetBucketLocation", "s3:ListBucket"],
                        "Resource": f"arn:aws:s3:::{bucket_name}",
                    },
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": "*"},
                        "Action": "s3:GetObject",
                        "Resource": f"arn:aws:s3:::{bucket_name}/*",
                    },
                ],
            }
            minio_client.set_bucket_policy(bucket_name=bucket_name, policy=json.dumps(policy))
        except Exception as e:
            logger.error(f"初始化minio_client失败{e}")
            raise e
    return minio_client

if __name__ == '__main__':
    get_minio_client()