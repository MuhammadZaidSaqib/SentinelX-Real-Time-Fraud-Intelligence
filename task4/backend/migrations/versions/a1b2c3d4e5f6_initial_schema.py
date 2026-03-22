"""initial schema: transactions, predictions, graph_edges

Revision ID: a1b2c3d4e5f6
Revises:
Create Date: 2025-03-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("transaction_id", sa.String(length=64), nullable=False),
        sa.Column("card_id", sa.String(length=64), nullable=False),
        sa.Column("merchant_id", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("time_delta", sa.Float(), nullable=False),
        sa.Column("features", sa.JSON(), nullable=True),
        sa.Column("raw_payload", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_transactions_card_id", "transactions", ["card_id"], unique=False)
    op.create_index(
        "ix_transactions_merchant_id", "transactions", ["merchant_id"], unique=False
    )
    op.create_index(
        "ix_transactions_transaction_id", "transactions", ["transaction_id"], unique=True
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("transaction_id", sa.String(length=64), nullable=False),
        sa.Column("fraud_probability", sa.Float(), nullable=False),
        sa.Column("anomaly_score", sa.Float(), nullable=False),
        sa.Column("graph_risk", sa.Float(), nullable=False),
        sa.Column("final_risk_score", sa.Float(), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column("latency_ms", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_predictions_transaction_id", "predictions", ["transaction_id"], unique=False
    )

    op.create_table(
        "graph_edges",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("src_node", sa.String(length=128), nullable=False),
        sa.Column("dst_node", sa.String(length=128), nullable=False),
        sa.Column("transaction_id", sa.String(length=64), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_graph_edges_src_node", "graph_edges", ["src_node"], unique=False)
    op.create_index("ix_graph_edges_dst_node", "graph_edges", ["dst_node"], unique=False)
    op.create_index(
        "ix_graph_edges_transaction_id", "graph_edges", ["transaction_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_graph_edges_transaction_id", table_name="graph_edges")
    op.drop_index("ix_graph_edges_dst_node", table_name="graph_edges")
    op.drop_index("ix_graph_edges_src_node", table_name="graph_edges")
    op.drop_table("graph_edges")

    op.drop_index("ix_predictions_transaction_id", table_name="predictions")
    op.drop_table("predictions")

    op.drop_index("ix_transactions_transaction_id", table_name="transactions")
    op.drop_index("ix_transactions_merchant_id", table_name="transactions")
    op.drop_index("ix_transactions_card_id", table_name="transactions")
    op.drop_table("transactions")
