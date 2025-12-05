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
        # Get the external endpoint URL (for presigned URLs accessed from browser)
        external_endpoint = getattr(settings, 'S3_EXTERNAL_ENDPOINT_URL', None)
        if not external_endpoint:
            # Fallback to internal endpoint if external not configured
            external_endpoint = getattr(settings, 'S3_ENDPOINT_URL', None)
        
        # IMPORTANT: Use external endpoint to create S3 client for presigned URLs
        # This ensures the signature is calculated correctly for the URL the browser will use
        use_ssl = getattr(settings, 'S3_USE_SSL', False)
        s3_client = boto3.client(
            's3',
            endpoint_url=external_endpoint,
            aws_access_key_id=getattr(settings, 'S3_ACCESS_KEY', ''),
            aws_secret_access_key=getattr(settings, 'S3_SECRET_KEY', ''),
            config=Config(signature_version='s3v4'),
            use_ssl=use_ssl,
            verify=False if not use_ssl else True,
        )
        
        bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
        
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


def download_file_from_s3(key: str, local_path: str) -> str:
    """
    Download a file directly from S3 to a local path.
    
    This is more reliable than presigned URLs when accessing from within Docker containers.
    
    Args:
        key: S3 object key
        local_path: Local file path to save the file to
    
    Returns:
        str: Path to the downloaded file
    """
    try:
        s3_client = get_s3_client()
        bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
        
        s3_client.download_file(bucket_name, key, local_path)
        logger.debug(f"Downloaded {key} from S3 to {local_path}")
        return local_path
    except Exception as e:
        logger.error(f"Error downloading file from S3: {e}")
        raise


def generate_presigned_get(key: str, expires_in: int = 900, use_internal_endpoint: bool = False):
    """
    Generate a presigned GET URL for downloading from S3.
    
    Args:
        key: S3 object key
        expires_in: URL expiration time in seconds (default 15 minutes)
        use_internal_endpoint: If True, keep the internal endpoint (for Docker containers).
                              If False, replace with external endpoint (for browser access).
    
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
        
        # Only replace internal endpoint with external endpoint if not using internal endpoint
        # This allows the URL to work from Docker containers (worker) or browser
        if not use_internal_endpoint:
            internal_endpoint = getattr(settings, 'S3_ENDPOINT_URL', None)
            external_endpoint = getattr(settings, 'S3_EXTERNAL_ENDPOINT_URL', None)
            
            if external_endpoint and internal_endpoint and internal_endpoint in url:
                url = url.replace(internal_endpoint, external_endpoint)
        
        return url
    except Exception as e:
        logger.error(f"Error generating presigned GET URL: {e}")
        raise

