"""Alembic migration environment for VIGIL.

Resolves the database URL from `app.core.config.resolve_database_url()`
(DATABASE_URL -> VIGIL_DB_URL -> local SQLite fallback) and binds
`app.core.database.Base.metadata` with all ORM models registered.
"""
from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.models  # noqa: F401  (ensures all ORM models are registered on Base.metadata)
from app.core.config import normalize_database_url, resolve_database_url
from app.core.database import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    """Return configured URL, or allow -x sqlalchemy.url=... override for offline/test runs."""
    x_args = context.get_x_argument(as_dictionary=True)
    if "url" in x_args:
        return normalize_database_url(x_args["url"])
    return resolve_database_url()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (generates SQL without a live DB connection)."""
    url = get_url()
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
    """Run migrations in 'online' mode using an active SQLAlchemy Engine."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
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
