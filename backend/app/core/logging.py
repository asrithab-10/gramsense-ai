"""Logging configuration with AWS CloudWatch integration."""

import logging
import sys
import json
from typing import Any, Dict

from app.core.config import settings

try:
    import watchtower
    WATCHTOWER_AVAILABLE = True
except ImportError:
    WATCHTOWER_AVAILABLE = False


def setup_logging() -> None:
    """Configure logging with CloudWatch integration."""
    
    # Configure standard logging
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    
    # Create formatter
    if settings.is_production:
        # JSON format for production
        formatter = logging.Formatter(
            '{"time": "%(asctime)s", "level": "%(levelname)s", "name": "%(name)s", "message": "%(message)s"}'
        )
    else:
        # Human-readable format for development
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    # Create handlers
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    handlers = [console_handler]
    
    # Add CloudWatch handler if enabled and available
    if settings.enable_cloudwatch_logging and WATCHTOWER_AVAILABLE and settings.is_production:
        try:
            cloudwatch_handler = watchtower.CloudWatchLogHandler(
                log_group=settings.aws_cloudwatch_log_group,
                stream_name=f"{settings.environment}-{settings.app_name}",
                use_queues=True,
                send_interval=10,
            )
            cloudwatch_handler.setFormatter(formatter)
            handlers.append(cloudwatch_handler)
        except Exception as e:
            logging.warning(f"Failed to initialize CloudWatch logging: {e}")
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True
    )


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger
    """
    return logging.getLogger(name)


def log_request(
    logger: logging.Logger,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    **kwargs: Any
) -> None:
    """Log HTTP request with structured data.
    
    Args:
        logger: Logger instance
        method: HTTP method
        path: Request path
        status_code: Response status code
        duration_ms: Request duration in milliseconds
        **kwargs: Additional context
    """
    log_data = {
        "event": "http_request",
        "method": method,
        "path": path,
        "status_code": status_code,
        "duration_ms": duration_ms,
        **kwargs
    }
    logger.info(json.dumps(log_data) if settings.is_production else 
                f"HTTP {method} {path} - {status_code} ({duration_ms}ms)")


def log_error(
    logger: logging.Logger,
    error: Exception,
    context: Dict[str, Any] = None
) -> None:
    """Log error with structured context.
    
    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Additional context information
    """
    log_data = {
        "event": "error_occurred",
        "error_type": type(error).__name__,
        "error_message": str(error),
        **(context or {})
    }
    logger.error(json.dumps(log_data) if settings.is_production else 
                 f"Error: {type(error).__name__} - {str(error)}")
