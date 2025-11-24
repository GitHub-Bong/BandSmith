"""
S3/MinIO storage helper functions.
"""
import os
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def get_s3_client():
    """
    Get a boto3 S3 client configured for MinIO or AWS S3.
    """
    endpoint_url = getattr(settings, 'S3_ENDPOINT_URL', None)
    use_ssl = getattr(settings, 'S3_USE_SSL', False)
    
    s3_client = boto3.client(
        's3',
        endpoint_url=endpoint_url,
        aws_access_key_id=getattr(settings, 'S3_ACCESS_KEY', ''),
        aws_secret_access_key=getattr(settings, 'S3_SECRET_KEY', ''),
        config=Config(signature_version='s3v4'),
        use_ssl=use_ssl,
        verify=False if not use_ssl else True,
    )
    
    return s3_client


def ensure_bucket_exists():
    """
    Create the S3 bucket if it doesn't exist (idempotent).
    """
    try:
        s3_client = get_s3_client()
        bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
        
        # Check if bucket exists
        try:
            s3_client.head_bucket(Bucket=bucket_name)
            logger.info(f"Bucket {bucket_name} already exists")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                # Bucket doesn't exist, create it
                s3_client.create_bucket(Bucket=bucket_name)
                logger.info(f"Created bucket {bucket_name}")
            else:
                raise
        
        return True
    except Exception as e:
        logger.error(f"Error ensuring bucket exists: {e}")
        raise


def generate_presigned_put(key: str, content_type: str = 'audio/wav', expires_in: int = 900):
    """
    Generate a presigned PUT URL for uploading to S3.
    
    Args:
        key: S3 object key
        content_type: Content type of the file
        expires_in: URL expiration time in seconds (default 15 minutes)
    
    Returns:
        dict with 'url' and 'headers' keys
    """
    try:
        # Get the internal endpoint URL for S3 client (used by API inside Docker)
        internal_endpoint = getattr(settings, 'S3_ENDPOINT_URL', None)
        # Get external endpoint URL (for presigned URLs accessed from browser)
        external_endpoint = getattr(settings, 'S3_EXTERNAL_ENDPOINT_URL', None)
        
        # IMPORTANT: Use internal endpoint to create S3 client
        # This allows the API (running inside Docker) to connect to MinIO
        use_ssl = getattr(settings, 'S3_USE_SSL', False)
        s3_client = boto3.client(
            's3',
            endpoint_url=internal_endpoint,
            aws_access_key_id=getattr(settings, 'S3_ACCESS_KEY', ''),
            aws_secret_access_key=getattr(settings, 'S3_SECRET_KEY', ''),
            config=Config(signature_version='s3v4'),
            use_ssl=use_ssl,
            verify=False if not use_ssl else True,
        )
        
        bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
        max_size_mb = getattr(settings, 'MAX_AUDIO_MB', 10)
        max_size_bytes = max_size_mb * 1024 * 1024
        
        # Generate presigned URL with conditions
        url = s3_client.generate_presigned_url(
            'put_object',
            Params={
                'Bucket': bucket_name,
                'Key': key,
                'ContentType': content_type,
            },
            ExpiresIn=expires_in,
        )
        
        # Replace internal endpoint with external endpoint in the URL
        # This makes the presigned URL accessible from the browser
        if external_endpoint and internal_endpoint and internal_endpoint in url:
            url = url.replace(internal_endpoint, external_endpoint)
        
        return {
            'url': url,
            'headers': {
                'Content-Type': content_type,
            },
            'key': key,
        }
    except Exception as e:
        logger.error(f"Error generating presigned PUT URL: {e}")
        raise


def generate_presigned_get(key: str, expires_in: int = 900):
    """
    Generate a presigned GET URL for downloading from S3.
    
    Args:
        key: S3 object key
        expires_in: URL expiration time in seconds (default 15 minutes)
    
    Returns:
        str: Presigned URL
    """
    try:
        # Use internal endpoint for S3 client (API connects from inside Docker)
        s3_client = get_s3_client()
        bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
        
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': bucket_name,
                'Key': key,
            },
            ExpiresIn=expires_in,
        )
        
        # Replace internal endpoint with external endpoint in the URL
        # This makes the presigned URL accessible from the browser/Celery worker
        internal_endpoint = getattr(settings, 'S3_ENDPOINT_URL', None)
        external_endpoint = getattr(settings, 'S3_EXTERNAL_ENDPOINT_URL', None)
        
        if external_endpoint and internal_endpoint and internal_endpoint in url:
            url = url.replace(internal_endpoint, external_endpoint)
        
        return url
    except Exception as e:
        logger.error(f"Error generating presigned GET URL: {e}")
        raise

