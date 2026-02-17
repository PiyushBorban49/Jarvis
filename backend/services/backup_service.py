"""
Backup service for database and ChromaDB
"""
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from utils.logging_config import logger
from utils.error_handling import safe_execute

class BackupService:
    def __init__(self):
        self.backup_dir = Path(__file__).parent.parent / "backups"
        self.backup_dir.mkdir(exist_ok=True)
    
    @safe_execute(default_return=False)
    def backup_database(self) -> bool:
        """Backup PostgreSQL database"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"db_backup_{timestamp}.sql"
        
        db_url = os.getenv("DATABASE_URL", "")
        if not db_url:
            logger.warning("DATABASE_URL not set, skipping database backup")
            return False
        
        # Extract connection details
        # Format: postgresql://user:password@host:port/database
        parts = db_url.replace("postgresql://", "").split("@")
        user_pass = parts[0].split(":")
        host_db = parts[1].split("/")
        
        user = user_pass[0]
        password = user_pass[1] if len(user_pass) > 1 else ""
        host_port = host_db[0].split(":")
        host = host_port[0]
        port = host_port[1] if len(host_port) > 1 else "5432"
        database = host_db[1]
        
        # Use pg_dump
        env = os.environ.copy()
        env["PGPASSWORD"] = password
        
        cmd = [
            "pg_dump",
            "-h", host,
            "-p", port,
            "-U", user,
            "-d", database,
            "-f", str(backup_file)
        ]
        
        subprocess.run(cmd, env=env, check=True)
        logger.info(f"Database backup created: {backup_file}")
        
        # Keep only last 7 backups
        self._cleanup_old_backups("db_backup_*.sql", keep=7)
        return True
    
    @safe_execute(default_return=False)
    def backup_chromadb(self) -> bool:
        """Backup ChromaDB directory"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        chroma_dir = Path(__file__).parent.parent / "jarvis_memory"
        backup_file = self.backup_dir / f"chromadb_backup_{timestamp}"
        
        if not chroma_dir.exists():
            logger.warning("ChromaDB directory not found")
            return False
        
        shutil.copytree(chroma_dir, backup_file)
        logger.info(f"ChromaDB backup created: {backup_file}")
        
        # Keep only last 7 backups
        self._cleanup_old_backups("chromadb_backup_*", keep=7)
        return True
    
    @safe_execute(default_return=False)
    def backup_config(self) -> bool:
        """Backup configuration files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        config_backup = self.backup_dir / f"config_backup_{timestamp}"
        config_backup.mkdir(exist_ok=True)
        
        # Backup .env (without sensitive data)
        env_file = Path(__file__).parent.parent / ".env"
        if env_file.exists():
            with open(env_file) as f:
                lines = f.readlines()
            
            # Redact sensitive values
            safe_lines = []
            for line in lines:
                if "=" in line and not line.startswith("#"):
                    key = line.split("=")[0]
                    safe_lines.append(f"{key}=REDACTED\n")
                else:
                    safe_lines.append(line)
            
            with open(config_backup / ".env.template", "w") as f:
                f.writelines(safe_lines)
        
        logger.info(f"Config backup created: {config_backup}")
        return True
    
    def _cleanup_old_backups(self, pattern: str, keep: int = 7):
        """Remove old backups, keeping only the most recent"""
        backups = sorted(self.backup_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        for old_backup in backups[keep:]:
            if old_backup.is_dir():
                shutil.rmtree(old_backup)
            else:
                old_backup.unlink()
            logger.info(f"Removed old backup: {old_backup}")
    
    def backup_all(self) -> dict:
        """Backup everything"""
        results = {
            "database": self.backup_database(),
            "chromadb": self.backup_chromadb(),
            "config": self.backup_config()
        }
        logger.info(f"Backup completed: {results}")
        return results

# Singleton
backup_service = BackupService()
