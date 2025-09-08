import asyncio
import signal
from typing import List

import structlog
from structlog import get_logger

from src.config import Settings
from src.db.database import Database
from src.workers.base import BaseWorker
from src.workers.example_worker_one import ExampleWorkerOne
from src.workers.example_worker_two import ExampleWorkerTwo

logger = get_logger()


class WorkerCoordinator:
    """Coordinates multiple async workers"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.db = Database(settings.database_path)
        self.workers: List[BaseWorker] = []
        self._shutdown_event = asyncio.Event()
        
    def add_worker(self, worker: BaseWorker) -> None:
        """Add a worker to the coordinator"""
        self.workers.append(worker)
        logger.info(f"Added worker: {worker.name}")
    
    async def start(self) -> None:
        """Start all workers"""
        # Initialize database
        await self.db.init_db()
        
        # Start all workers
        for worker in self.workers:
            await worker.start()
        
        logger.info(f"Started {len(self.workers)} workers")
        
        # Wait for shutdown signal
        await self._shutdown_event.wait()
    
    async def stop(self) -> None:
        """Stop all workers"""
        logger.info("Stopping all workers...")
        
        # Stop all workers
        stop_tasks = [worker.stop() for worker in self.workers]
        await asyncio.gather(*stop_tasks, return_exceptions=True)
        
        logger.info("All workers stopped")
    
    def request_shutdown(self) -> None:
        """Request shutdown of the coordinator"""
        self._shutdown_event.set()


async def main() -> None:
    """Main entry point"""
    # Configure structured logging
    import logging
    import sys
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )
    
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer()  # Changed to ConsoleRenderer for readable output
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Load settings
    settings = Settings()
    
    # Create coordinator
    coordinator = WorkerCoordinator(settings)
    
    # Create and add workers
    db = coordinator.db
    
    # Example worker one - runs every 1 second
    example_one = ExampleWorkerOne(
        name="example_worker_one",
        interval=1,
        db=db
    )
    coordinator.add_worker(example_one)
    
    # Example worker two - runs every 1 second
    example_two = ExampleWorkerTwo(
        name="example_worker_two", 
        interval=1,
        db=db
    )
    coordinator.add_worker(example_two)
    
    # Set up signal handlers
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}")
        coordinator.request_shutdown()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Start the coordinator
        await coordinator.start()
    except Exception as e:
        logger.exception(f"Error in main loop: {e}")
    finally:
        # Ensure cleanup
        await coordinator.stop()


if __name__ == "__main__":
    asyncio.run(main())