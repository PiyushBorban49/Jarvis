"""
Utility decorators and helpers for error handling and resilience
"""
import time
import functools
from typing import Callable, Any, Optional
from loguru import logger


class CircuitBreaker:
    """Circuit breaker pattern for external API calls"""
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failures = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
                logger.info(f"Circuit breaker HALF_OPEN for {func.__name__}")
            else:
                raise Exception(f"Circuit breaker OPEN for {func.__name__}")
        
        try:
            result = func(*args, **kwargs)
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.failures = 0
                logger.info(f"Circuit breaker CLOSED for {func.__name__}")
            return result
        except Exception as e:
            self.failures += 1
            self.last_failure_time = time.time()
            
            if self.failures >= self.failure_threshold:
                self.state = "OPEN"
                logger.error(f"Circuit breaker OPEN for {func.__name__} after {self.failures} failures")
            
            raise e


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Retry decorator with exponential backoff
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay between retries (seconds)
        max_delay: Maximum delay between retries (seconds)
        exponential_base: Base for exponential backoff
        exceptions: Tuple of exceptions to catch and retry
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    retries += 1
                    if retries >= max_retries:
                        logger.error(f"{func.__name__} failed after {max_retries} retries: {e}")
                        raise
                    
                    delay = min(base_delay * (exponential_base ** (retries - 1)), max_delay)
                    logger.warning(f"{func.__name__} failed (attempt {retries}/{max_retries}), retrying in {delay}s: {e}")
                    time.sleep(delay)
            
            return None
        return wrapper
    return decorator


def safe_execute(default_return: Any = None, log_error: bool = True):
    """
    Safely execute a function and return default value on error
    
    Args:
        default_return: Value to return if function fails
        log_error: Whether to log the error
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if log_error:
                    logger.error(f"{func.__name__} failed: {e}", exc_info=True)
                return default_return
        return wrapper
    return decorator


# Global circuit breakers for external services
email_circuit = CircuitBreaker(failure_threshold=3, timeout=300)
github_circuit = CircuitBreaker(failure_threshold=3, timeout=300)
news_circuit = CircuitBreaker(failure_threshold=3, timeout=300)
weather_circuit = CircuitBreaker(failure_threshold=3, timeout=300)
