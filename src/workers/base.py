import asyncio
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Optional

from structlog import get_logger

from src.db.database import Database
from src.models.job import Job, JobStatus

logger = get_logger()


class BaseWorker(ABC):
    """Base class for all async workers"""
    
    def __init__(self, name: str, interval: int, db: Database):
        self.name = name
        self.interval = interval  # in seconds
        self.db = db
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.logger = logger.bind(worker=name)
    
    @property
    def worker_type(self) -> str:
        return self.__class__.__name__
    
    @abstractmethod
    async def run(self) -> str:
        """Execute the worker's main logic. Should return a result string."""
        pass
    
    async def start(self) -> None:
        """Start the worker's periodic execution"""
        if self.is_running:
            logger.warning(f"Worker {self.name} is already running")
            return
        
        self.is_running = True
        self._task = asyncio.create_task(self._worker_loop())
        logger.info(f"Worker {self.name} started with interval {self.interval}s")
    
    async def stop(self) -> None:
        """Stop the worker"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info(f"Worker {self.name} stopped")
    
    async def _worker_loop(self) -> None:
        """Main worker loop"""
        while self.is_running:
            try:
                self.logger.info(f"Worker {self.name} executing scheduled job...")
                await self._execute_job()
            except Exception as e:
                logger.exception(f"Error in worker {self.name}: {e}")
            
            # Wait for the next interval
            self.logger.info(f"Worker {self.name} sleeping for {self.interval} seconds...")
            await asyncio.sleep(self.interval)
    
    async def _execute_job(self) -> None:
        """Execute a single job run"""
        job = await self._get_or_create_job()
        
        # Update job status to running
        async with self.db.get_connection() as conn:
            await conn.execute(
                """UPDATE jobs SET status = ?, started_at = ? 
                   WHERE id = ?""",
                (JobStatus.RUNNING.value, datetime.utcnow(), job.id)
            )
            await conn.commit()
        
        # Execute the actual work
        try:
            result = await self.run()
            
            # Update job as completed
            async with self.db.get_connection() as conn:
                await conn.execute(
                    """UPDATE jobs SET status = ?, completed_at = ?, result = ?, 
                       next_run = ?, error_message = NULL
                       WHERE id = ?""",
                    (
                        JobStatus.COMPLETED.value,
                        datetime.utcnow(),
                        result,
                        datetime.utcnow() + timedelta(seconds=self.interval),
                        job.id
                    )
                )
                await conn.commit()
            
            logger.info(f"Worker {self.name} completed successfully", result=result)
            
        except Exception as e:
            # Update job as failed
            async with self.db.get_connection() as conn:
                await conn.execute(
                    """UPDATE jobs SET status = ?, completed_at = ?, error_message = ?,
                       next_run = ?
                       WHERE id = ?""",
                    (
                        JobStatus.FAILED.value,
                        datetime.utcnow(),
                        str(e),
                        datetime.utcnow() + timedelta(seconds=self.interval),
                        job.id
                    )
                )
                await conn.commit()
            
            logger.error(f"Worker {self.name} failed", error=str(e))
            raise
    
    async def _get_or_create_job(self) -> Job:
        """Get existing job or create new one"""
        async with self.db.get_connection() as conn:
            # Try to get existing job
            cursor = await conn.execute(
                "SELECT * FROM jobs WHERE name = ? AND worker_type = ?",
                (self.name, self.worker_type)
            )
            row = await cursor.fetchone()
            
            if row:
                return Job(**dict(row))
            
            # Create new job
            cursor = await conn.execute(
                """INSERT INTO jobs (name, worker_type, status, created_at, next_run)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    self.name,
                    self.worker_type,
                    JobStatus.PENDING.value,
                    datetime.utcnow(),
                    datetime.utcnow()
                )
            )
            await conn.commit()
            
            return Job(
                id=cursor.lastrowid,
                name=self.name,
                worker_type=self.worker_type,
                status=JobStatus.PENDING,
                created_at=datetime.utcnow(),
                next_run=datetime.utcnow()
            )