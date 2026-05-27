import logging
import re

# Patterns to redact in logs (case-insensitive)
SENSITIVE_PATTERNS = [
    re.compile(r"(?i)authorization:.*"),
    re.compile(r"(?i)password[:=].*"),
    re.compile(r"(?i)token[:=].*"),
    re.compile(r"(?i)senha[:=].*"),
    re.compile(r"(?i)phone[:=].*"),
    re.compile(r"(?i)telefone[:=].*"),
]


class SensitiveFilter(logging.Filter):
    """Logging filter that redacts sensitive values from messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
            for pat in SENSITIVE_PATTERNS:
                msg = pat.sub("[REDACTED]", msg)
            # replace the message in the record
            record.msg = msg
        except Exception:
            # never raise from logging filter
            pass
        return True


def configure_logging():
    root = logging.getLogger()
    root.addFilter(SensitiveFilter())
