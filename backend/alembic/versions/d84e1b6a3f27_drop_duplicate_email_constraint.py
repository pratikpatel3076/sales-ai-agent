"""Drop the duplicate unique constraint on users.email.

Revision ID: d84e1b6a3f27
Revises: b37f4c92d8a1
"""

from typing import Union

from alembic import op


revision: str = "d84e1b6a3f27"
down_revision: Union[str, None] = "b37f4c92d8a1"
branch_labels: Union[str, tuple[str, ...], None] = None
depends_on: Union[str, tuple[str, ...], None] = None


def upgrade() -> None:
    # The unique index ix_users_email still blocks duplicate emails.
    # SQLite can't drop this constraint because it has no name there.
    if op.get_context().dialect.name == "postgresql":
        op.drop_constraint("users_email_key", "users", type_="unique")


def downgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.create_unique_constraint("users_email_key", "users", ["email"])
