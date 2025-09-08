import random
import string
from datetime import datetime

from src.workers.base import BaseWorker


class ExampleWorkerTwo(BaseWorker):
    """Another example worker that logs every second"""
    
    async def run(self) -> str:
        """Log a message with random string"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        random_string = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        message = f"ExampleWorkerTwo heartbeat at {timestamp} - Code: {random_string}"
        self.logger.info(message)
        
        return message