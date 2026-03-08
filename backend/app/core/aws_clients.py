"""AWS service clients configuration."""

import json
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AWSClients:
    """Singleton class for AWS service clients."""
    
    _instance = None
    _s3_client = None
    _secrets_manager_client = None
    _sagemaker_runtime_client = None
    _cloudwatch_client = None
    _sns_client = None
    _ses_client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize AWS clients with configuration."""
        self._session_config = {
            "region_name": settings.aws_region,
        }
        
        # Add credentials if provided (for local development)
        if settings.aws_access_key_id and settings.aws_secret_access_key:
            self._session_config.update({
                "aws_access_key_id": settings.aws_access_key_id,
                "aws_secret_access_key": settings.aws_secret_access_key,
            })
    
    @property
    def s3(self):
        """Get S3 client."""
        if self._s3_client is None:
            self._s3_client = boto3.client("s3", **self._session_config)
            logger.info("Initialized S3 client", region=settings.aws_region)
        return self._s3_client
    
    @property
    def secrets_manager(self):
        """Get Secrets Manager client."""
        if self._secrets_manager_client is None:
            self._secrets_manager_client = boto3.client(
                "secretsmanager",
                **self._session_config
            )
            logger.info("Initialized Secrets Manager client", region=settings.aws_region)
        return self._secrets_manager_client
    
    @property
    def sagemaker_runtime(self):
        """Get SageMaker Runtime client."""
        if self._sagemaker_runtime_client is None:
            self._sagemaker_runtime_client = boto3.client(
                "sagemaker-runtime",
                **self._session_config
            )
            logger.info("Initialized SageMaker Runtime client", region=settings.aws_region)
        return self._sagemaker_runtime_client
    
    @property
    def cloudwatch(self):
        """Get CloudWatch client."""
        if self._cloudwatch_client is None:
            self._cloudwatch_client = boto3.client(
                "cloudwatch",
                **self._session_config
            )
            logger.info("Initialized CloudWatch client", region=settings.aws_region)
        return self._cloudwatch_client
    
    @property
    def sns(self):
        """Get SNS client."""
        if self._sns_client is None:
            self._sns_client = boto3.client("sns", **self._session_config)
            logger.info("Initialized SNS client", region=settings.aws_region)
        return self._sns_client
    
    @property
    def ses(self):
        """Get SES client."""
        if self._ses_client is None:
            self._ses_client = boto3.client("ses", **self._session_config)
            logger.info("Initialized SES client", region=settings.aws_region)
        return self._ses_client
    
    def get_secret(self, secret_name: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve secret from AWS Secrets Manager.
        
        Args:
            secret_name: Name of the secret (defaults to configured secret)
            
        Returns:
            Dictionary containing secret values
            
        Raises:
            ClientError: If secret retrieval fails
        """
        secret_name = secret_name or settings.aws_secrets_manager_secret_name
        
        try:
            response = self.secrets_manager.get_secret_value(SecretId=secret_name)
            
            if "SecretString" in response:
                secret = json.loads(response["SecretString"])
                logger.info("Retrieved secret from Secrets Manager", secret_name=secret_name)
                return secret
            else:
                logger.error("Secret does not contain SecretString", secret_name=secret_name)
                return {}
                
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            logger.error(
                "Failed to retrieve secret",
                secret_name=secret_name,
                error_code=error_code,
                error_message=str(e)
            )
            raise
    
    def upload_to_s3(
        self,
        data: bytes,
        key: str,
        bucket: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Upload data to S3.
        
        Args:
            data: Data to upload
            key: S3 object key
            bucket: S3 bucket name (defaults to configured bucket)
            metadata: Optional metadata for the object
            
        Returns:
            S3 URI of uploaded object
            
        Raises:
            ClientError: If upload fails
        """
        bucket = bucket or settings.aws_s3_bucket
        
        try:
            extra_args = {}
            if metadata:
                extra_args["Metadata"] = metadata
            
            self.s3.put_object(
                Bucket=bucket,
                Key=key,
                Body=data,
                **extra_args
            )
            
            s3_uri = f"s3://{bucket}/{key}"
            logger.info("Uploaded object to S3", s3_uri=s3_uri, size_bytes=len(data))
            return s3_uri
            
        except ClientError as e:
            logger.error(
                "Failed to upload to S3",
                bucket=bucket,
                key=key,
                error=str(e)
            )
            raise
    
    def download_from_s3(
        self,
        key: str,
        bucket: Optional[str] = None
    ) -> bytes:
        """Download data from S3.
        
        Args:
            key: S3 object key
            bucket: S3 bucket name (defaults to configured bucket)
            
        Returns:
            Downloaded data as bytes
            
        Raises:
            ClientError: If download fails
        """
        bucket = bucket or settings.aws_s3_bucket
        
        try:
            response = self.s3.get_object(Bucket=bucket, Key=key)
            data = response["Body"].read()
            
            logger.info(
                "Downloaded object from S3",
                s3_uri=f"s3://{bucket}/{key}",
                size_bytes=len(data)
            )
            return data
            
        except ClientError as e:
            logger.error(
                "Failed to download from S3",
                bucket=bucket,
                key=key,
                error=str(e)
            )
            raise
    
    def invoke_sagemaker_endpoint(
        self,
        endpoint_name: str,
        payload: Dict[str, Any],
        content_type: str = "application/json"
    ) -> Dict[str, Any]:
        """Invoke SageMaker endpoint for inference.
        
        Args:
            endpoint_name: Name of the SageMaker endpoint
            payload: Input data for inference
            content_type: Content type of the payload
            
        Returns:
            Inference response
            
        Raises:
            ClientError: If invocation fails
        """
        try:
            response = self.sagemaker_runtime.invoke_endpoint(
                EndpointName=endpoint_name,
                ContentType=content_type,
                Body=json.dumps(payload)
            )
            
            result = json.loads(response["Body"].read().decode())
            
            logger.info(
                "Invoked SageMaker endpoint",
                endpoint_name=endpoint_name,
                payload_size=len(json.dumps(payload))
            )
            return result
            
        except ClientError as e:
            logger.error(
                "Failed to invoke SageMaker endpoint",
                endpoint_name=endpoint_name,
                error=str(e)
            )
            raise


# Global AWS clients instance
aws_clients = AWSClients()
