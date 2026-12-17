from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import engine_from_config, pool
from dotenv import load_dotenv
from sqlmodel import SQLModel

load_dotenv()

# Import all table models so SQLModel.metadata is fully populated.
import models  # noqa: F401
from database import engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Use the same DATABASE_URL and engine configuration as the application.
config.set_main_option("sqlalchemy.url", str(engine.url).replace("%", "%%"))
target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    url = str(engine.url)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
