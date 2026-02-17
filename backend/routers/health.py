"""
Health check endpoints for monitoring
"""
from fastapi import APIRouter, Response, status
from typing import Dict, Any
import psutil
import time
from utils.logging_config import logger

router = APIRouter()

start_time = time.time()

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Basic health check"""
    return {
        "status": "healthy",
        "uptime": time.time() - start_time,
        "timestamp": time.time()
    }

@router.get("/health/detailed")
async def detailed_health_check() -> Dict[str, Any]:
    """Detailed health check with system metrics"""
    try:
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Service checks
        services = {
            "database": check_database(),
            "redis": check_redis(),
            "chromadb": check_chromadb()
        }
        
        overall_status = "healthy" if all(services.values()) else "degraded"
        
        return {
            "status": overall_status,
            "uptime": time.time() - start_time,
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_percent": disk.percent
            },
            "services": services,
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.time()
        }

def check_database() -> bool:
    """Check database connectivity"""
    try:
        # TODO: Add actual database check
        return True
    except:
        return False

def check_redis() -> bool:
    """Check Redis connectivity"""
    try:
        # TODO: Add actual Redis check
        return True
    except:
        return False

def check_chromadb() -> bool:
    """Check ChromaDB connectivity"""
    try:
        from services.memory_service import memory_service
        # Simple test query
        memory_service.retrieve_facts("test", n=1)
        return True
    except:
        return False
