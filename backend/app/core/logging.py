import logging
import sys
import re

class RedactingFormatter(logging.Formatter):
    """Filter out sensitive keywords like password, secret, token, api_key from logs."""
    SENSITIVE_PATTERNS = [
        (re.compile(r'(password=)[^\s&]+', re.IGNORECASE), r'\1***'),
        (re.compile(r'(secret=)[^\s&]+', re.IGNORECASE), r'\1***'),
        (re.compile(r'(token=)[^\s&]+', re.IGNORECASE), r'\1***'),
        (re.compile(r'(api_key=)[^\s&]+', re.IGNORECASE), r'\1***'),
        (re.compile(r'(:)[^\s:/]+(@)', re.IGNORECASE), r':***@'), # sanitize postgresql://user:pass@host
    ]

    def format(self, record):
        msg = super().format(record)
        for pattern, replacement in self.SENSITIVE_PATTERNS:
            msg = pattern.sub(replacement, msg)
        return msg

def setup_logging():
    handler = logging.StreamHandler(sys.stdout)
    formatter = RedactingFormatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    
    root_logger = logging.getLogger("twinops")
    root_logger.setLevel(logging.INFO)
    root_logger.handlers = [handler]
    root_logger.propagate = False

logger = logging.getLogger("twinops")
setup_logging()
