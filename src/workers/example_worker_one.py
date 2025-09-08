import random
from datetime import datetime

from src.workers.base import BaseWorker


class ExampleWorkerOne(BaseWorker):
    """Example worker that logs every second"""
    
    async def run(self) -> str:
        """Log a message with random data"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        random_number = random.randint(1, 100)
        
        message = f"ExampleWorkerOne active at {timestamp} - Random value: {random_number}"
        self.logger.info(message)
        
        return message