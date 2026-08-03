import logging
import sys

def setup_logger():
    logger = logging.getLogger("codecompass")
    logger.setLevel(logging.INFO)
    
    # Check if handler already exists to prevent duplicate logs
    if not logger.handlers:
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s [%(name)s:%(filename)s:%(lineno)d] - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        # Standard output handler
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setFormatter(formatter)
        logger.addHandler(stdout_handler)
        
    return logger

logger = setup_logger()
