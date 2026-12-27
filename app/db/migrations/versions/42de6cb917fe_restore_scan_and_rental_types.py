"""Bring fresh installations in line with previously patched databases."""
from alembic import op

revision = "42de6cb917fe"
down_revision = "96ddd44f3f8b"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE user_searches ADD COLUMN IF NOT EXISTS last_full_scan_at TIMESTAMPTZ")
    for enum in ("listing_rental_type_enum", "rental_type_enum"):
        for label in ("PENTHOUSE", "HOUSE", "CHALET"):
            op.execute(f"ALTER TYPE {enum} ADD VALUE IF NOT EXISTS '{label}'")


def downgrade():
    # Keep enum labels because existing rows may already refer to them.
    op.drop_column("user_searches", "last_full_scan_at")
