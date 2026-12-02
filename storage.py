"""File storage: Backblaze B2 (private bucket) in production, local folder in dev."""
import os, uuid
import boto3
from botocore.client import Config

BUCKET = os.environ.get("B2_BUCKET")
_s3 = None
if BUCKET:
    _s3 = boto3.client(
        "s3", endpoint_url=os.environ["B2_ENDPOINT"],
        aws_access_key_id=os.environ["B2_KEY_ID"],
        aws_secret_access_key=os.environ["B2_APP_KEY"],
        config=Config(signature_version="s3v4"))
LOCAL = os.path.join(os.path.dirname(__file__), "local_uploads")


def save(file, folder):
    """Store an uploaded file, return its key."""
    ext = os.path.splitext(file.filename or "")[1].lower()[:6]
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        raise ValueError("Only JPG, PNG or WEBP images are allowed")
    key = f"{folder}/{uuid.uuid4().hex}{ext}"
    if _s3:
        _s3.upload_fileobj(file, BUCKET, key)
    else:
        path = os.path.join(LOCAL, key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        file.save(path)
    return key


def url(key, seconds=300):
    """Short-lived link. Private files are never public."""
    if not key:
        return None
    if _s3:
        return _s3.generate_presigned_url(
            "get_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=seconds)
    return "/dev-file/" + key
