from io import BytesIO

import boto3
from PIL import Image
from django.conf import settings


class S3Manager:
    def __init__(self):
        self.s3 = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME)
        self.bucket = settings.AWS_S3_BUCKET_NAME

    def generate_presigned_url(self, key, expiration=3600):
        try:
            response = self.s3.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket,
                    'Key': key
                },
                ExpiresIn=expiration
            )
            return response
        except Exception as e:
            print(f"Presigned URL 생성 실패: {e}")
            return None

    def get_presigned_url(self, key, expiration=604800):
        """
        특정 Key에 대해 일정 시간 동안만 유효한 URL 생성
        """
        return self.s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': self.bucket, 'Key': key},
            ExpiresIn=expiration
        )

    def get_all_contents(self, prefix=''):
        folders = []
        files = []
        continuation_token = None

        while True:
            # 요청 파라미터 구성
            list_kwargs = {
                'Bucket': self.bucket,
                'Prefix': prefix,
                'Delimiter': '/'
            }
            if continuation_token:
                list_kwargs['ContinuationToken'] = continuation_token

            res = self.s3.list_objects_v2(**list_kwargs)

            # 1. 폴더 목록 수집 (CommonPrefixes)
            if 'CommonPrefixes' in res:
                for content in res['CommonPrefixes']:
                    folders.append(content['Prefix'])

            # 2. 파일 목록 수집 및 프리사인 URL 생성 (Contents)
            if 'Contents' in res:
                for content in res['Contents']:
                    key = content['Key']
                    # 폴더 자체이거나 이미지가 아닌 파일은 제외
                    if not key.endswith('/') and key.lower().endswith(('.jpg', '.jpeg', '.png')):
                        files.append(self.get_presigned_url(key))

            # 3. 다음 페이지가 있는지 확인
            if res.get('IsTruncated'):
                continuation_token = res.get('NextContinuationToken')
            else:
                break

        return {'folders': folders, 'files': files}

    def get_recursive_photos(self, prefix=''):
        files = []
        continuation_token = None

        while True:
            list_kwargs = {
                'Bucket': self.bucket,
                'Prefix': prefix
            }
            if continuation_token:
                list_kwargs['ContinuationToken'] = continuation_token

            res = self.s3.list_objects_v2(**list_kwargs)

            if 'Contents' in res:
                for content in res['Contents']:
                    key = content['Key']
                    # 폴더 제외 및 이미지 확장자 체크
                    if not key.endswith('/') and key.lower().endswith(('.jpg', '.jpeg', '.png')):
                        files.append(self.get_presigned_url(key))

            if res.get('IsTruncated'):
                continuation_token = res.get('NextContinuationToken')
            else:
                break

        return files

    def upload_with_resizing(self, file_obj, target_path):
        img = Image.open(file_obj)
        if hasattr(img, '_getexif') and img._getexif():
            from PIL import ImageOps
            img = ImageOps.exif_transpose(img)
        img.thumbnail((1920,1920),Image.Resampling.LANCZOS)

        buffer = BytesIO()
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img.save(buffer, format='JPEG',quality=85)
        buffer.seek(0)

        self.s3.put_object(
            Bucket=self.bucket,
            Key=target_path,
            Body=buffer,
            ContentType='image/jpeg'
        )

        return f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/{target_path}"



