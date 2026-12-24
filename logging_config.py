import logging
import sys
from contextvars import ContextVar


request_id_context: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_context.get()
        return True


def setup_logging(level: str = "INFO") -> None:
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | request_id=%(request_id)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)

    # Avoid duplicate handlers when the module is initialized more than once.
    console = next(
        (handler for handler in root.handlers if getattr(handler, "_petino_console", False)),
        None,
    )

    if console is None:
        console = logging.StreamHandler(sys.stdout)
        console._petino_console = True
        root.addHandler(console)

    console.setFormatter(formatter)
    if not any(isinstance(item, RequestIdFilter) for item in console.filters):
        console.addFilter(RequestIdFilter())
