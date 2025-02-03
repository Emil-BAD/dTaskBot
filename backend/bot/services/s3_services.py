from contextlib import asynccontextmanager

from aiobotocore.session import get_session
from botocore.exceptions import ClientError

import loader


class S3Services:
    def __init__(self, bucket_name: str):
        self.config = {
            "aws_access_key_id": loader.S3_KEY_ID,
            "aws_secret_access_key": loader.S3_SECRET_KEY,
            "endpoint_url": loader.S3_ENDPOINT_URL,
        }
        self.bucket_name = bucket_name
        self.session = get_session()

    @asynccontextmanager
    async def get_client(self):
        try:
            async with self.session.create_client("s3", **self.config) as client:
                await client.create_bucket(Bucket=self.bucket_name)
                yield client
        except Exception as e:
            print(f'Create S3 client error: {e}')

    async def upload_file(self, object_name: str, file: any):
        try:
            async with self.get_client() as client:
                await client.put_object(
                    Bucket=self.bucket_name,
                    Key=object_name,
                    Body=file,
                    ACL='public-read')
                file_url = '%s/%s/%s' % (client.meta.endpoint_url, self.bucket_name, object_name)
            return file_url
        except Exception as e:
            print(f'Upload file error: {e}')

    async def get_file(self, object_name: str) -> str | bytes:
        try:
            async with self.get_client() as client:
                response = await client.get_object(Bucket=self.bucket_name, Key=object_name)
                async with response['Body'] as stream:
                    data = await stream.read()
                return data
        except ClientError as e:
            print(f'Get file error: {e}')

    async def delete_file(self, object_name: str):
        try:
            async with self.get_client() as client:
                await client.delete_object(Bucket=self.bucket_name, Key=object_name)
        except ClientError as e:
            print(f'Delete file error: {e}')
