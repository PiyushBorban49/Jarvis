"""
Prometheus metrics for monitoring
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, REGISTRY
import time
from functools import wraps

# Metrics
request_count = Counter(
    'jarvis_requests_total',
    'Total number of requests',
    ['endpoint', 'status']
)

request_duration = Histogram(
    'jarvis_request_duration_seconds',
    'Request duration in seconds',
    ['endpoint']
)

active_users = Gauge(
    'jarvis_active_users',
    'Number of active users'
)

api_calls = Counter(
    'jarvis_api_calls_total',
    'Total API calls to external services',
    ['service', 'status']
)

cache_hits = Counter(
    'jarvis_cache_hits_total',
    'Total cache hits',
    ['cache_type']
)

task_queue_size = Gauge(
    'jarvis_task_queue_size',
    'Number of tasks in queue'
)

def track_request(endpoint: str):
    """Decorator to track request metrics"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise e
            finally:
                duration = time.time() - start_time
                request_count.labels(endpoint=endpoint, status=status).inc()
                request_duration.labels(endpoint=endpoint).observe(duration)
        
        return wrapper
    return decorator

def track_api_call(service: str):
    """Decorator to track external API calls"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            status = "success"
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise e
            finally:
                api_calls.labels(service=service, status=status).inc()
        
        return wrapper
    return decorator

def get_metrics():
    """Get current metrics in Prometheus format"""
    return generate_latest(REGISTRY)
