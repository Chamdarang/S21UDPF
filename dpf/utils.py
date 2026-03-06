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

    def get_all_contents(self, prefix=''):
        res= self.s3.list_objects_v2(
            Bucket=self.bucket,
            Prefix=prefix,
            Delimiter='/')

        folders=[content['Prefix'] for content in res.get('CommonPrefixes',[])]
        files = [
            f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/{content['Key']}"
            for content in res.get('Contents', [])
            if not content['Key'].endswith('/') and content['Key'].lower().endswith(('.jpg', '.jpeg', '.png'))
        ]

        return {'folders': folders,'files': files}

    def get_recursive_photos(self, prefix=''):
        res = self.s3.list_objects_v2(
            Bucket=self.bucket,
            Prefix=prefix
        )#Delimiter 안넣으면 하위폴더 내용까지 전부 가져옴

        files = []
        if 'Contents' in res:
            for content in res['Contents']:
                key = content['Key']
                # 폴더 자체이거나 이미지가 아닌 파일은 제외
                if not key.endswith('/') and key.lower().endswith(('.jpg', '.jpeg', '.png')):
                    files.append(f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/{key}")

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



