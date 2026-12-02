import logging
import sys
from logging.handlers import RotatingFileHandler


def setup_logging(level: str = "INFO") -> None:
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)

    # فایل با چرخش (حداکثر ۵ مگابایت، ۳ بکاپ)
    file = RotatingFileHandler(
        "app.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8"
    )
    file.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(console)
    root.addHandler(file)