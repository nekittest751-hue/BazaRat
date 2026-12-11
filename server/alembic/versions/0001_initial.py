"""initial schema"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

agent_status = sa.Enum("online", "offline", "dead", name="agent_status")
task_status = sa.Enum("pending", "sent", "running", "done", "error", "cancelled", name="task_status")
stolen_type = sa.Enum(
    "cookies", "passwords", "discord", "roblox", "files", "screenshots", "system", name="stolen_type"
)
panel_role = sa.Enum("admin", "operator", "viewer", name="panel_role")
build_status = sa.Enum("queued", "running", "success", "failed", name="build_status")

UUID = postgresql.UUID(as_uuid=True)
JSONB = postgresql.JSONB(astext_type=sa.Text())


def upgrade() -> None:
    for e in (agent_status, task_status, stolen_type, panel_role, build_status):
        e.create(op.get_bind(), checkfirst=True)

    op.execute("CREATE SEQUENCE IF NOT EXISTS task_seq")

    op.create_table(
        "panel_users",
        sa.Column("id", UUID, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", panel_role, nullable=False, server_default="admin"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "agents",
        sa.Column("id", UUID, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("hwid", sa.String(128), nullable=False, unique=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("hostname", sa.String(255), nullable=False, server_default=""),
        sa.Column("username", sa.String(128), nullable=False, server_default=""),
        sa.Column("os", sa.String(128), nullable=False, server_default=""),
        sa.Column("os_version", sa.String(255), nullable=False, server_default=""),
        sa.Column("arch", sa.String(32), nullable=False, server_default=""),
        sa.Column("ip", sa.String(64), nullable=False, server_default=""),
        sa.Column("country", sa.String(64), nullable=False, server_default=""),
        sa.Column("privileges", sa.String(32), nullable=False, server_default="user"),
        sa.Column("status", agent_status, nullable=False, server_default="offline"),
        sa.Column("last_seen", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("connected_at", sa.DateTime(timezone=True)),
        sa.Column("agent_version", sa.String(32), nullable=False, server_default=""),
        sa.Column("tags", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("note", sa.Text, nullable=False, server_default=""),
        sa.Column("pinned", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_agents_status_last_seen", "agents", ["status", "last_seen"])
    op.create_index("ix_agents_ip", "agents", ["ip"])

    op.create_table(
        "tasks",
        sa.Column("id", UUID, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("seq", sa.BigInteger, nullable=False, server_default=sa.text("nextval('task_seq')")),
        sa.Column("agent_id", UUID, sa.ForeignKey("agents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("command", JSONB, nullable=False),
        sa.Column("status", task_status, nullable=False, server_default="pending"),
        sa.Column("result", JSONB),
        sa.Column("error", sa.Text),
        sa.Column("exit_code", sa.Integer),
        sa.Column("duration_ms", sa.Integer),
        sa.Column("created_by", UUID, sa.ForeignKey("panel_users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_tasks_seq", "tasks", ["seq"])
    op.create_index("ix_tasks_agent_id", "tasks", ["agent_id"])
    op.create_index("ix_tasks_status", "tasks", ["status"])
    op.create_index("ix_tasks_agent_status_seq", "tasks", ["agent_id", "status", "seq"])
    op.create_index("ix_tasks_created_at", "tasks", ["created_at"])

    op.create_table(
        "stolen_data",
        sa.Column("id", UUID, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("agent_id", UUID, sa.ForeignKey("agents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", stolen_type, nullable=False),
        sa.Column("data", JSONB, nullable=False),
        sa.Column("domain", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_stolen_data_agent_id", "stolen_data", ["agent_id"])
    op.create_index("ix_stolen_data_type", "stolen_data", ["type"])
    op.create_index("ix_stolen_data_domain", "stolen_data", ["domain"])
    op.create_index("ix_stolen_agent_type_created", "stolen_data", ["agent_id", "type", "created_at"])
    op.create_index("ix_stolen_data_gin", "stolen_data", ["data"], postgresql_using="gin")

    op.create_table(
        "stored_files",
        sa.Column("id", UUID, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("agent_id", UUID, sa.ForeignKey("agents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("upload_id", sa.String(64), nullable=False, unique=True),
        sa.Column("remote_path", sa.Text, nullable=False),
        sa.Column("local_path", sa.Text, nullable=False),
        sa.Column("size", sa.BigInteger, nullable=False, server_default="0"),
        sa.Column("sha256", sa.String(64), nullable=False, server_default=""),
        sa.Column("direction", sa.String(8), nullable=False, server_default="down"),
        sa.Column("complete", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_stored_files_agent_id", "stored_files", ["agent_id"])

    op.create_table(
        "build_jobs",
        sa.Column("id", UUID, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("config", JSONB, nullable=False),
        sa.Column("status", build_status, nullable=False, server_default="queued"),
        sa.Column("progress", sa.Integer, nullable=False, server_default="0"),
        sa.Column("log", sa.Text, nullable=False, server_default=""),
        sa.Column("artifact_path", sa.Text),
        sa.Column("artifact_name", sa.String(255)),
        sa.Column("size", sa.BigInteger),
        sa.Column("created_by", UUID, sa.ForeignKey("panel_users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    for t in ("build_jobs", "stored_files", "stolen_data", "tasks", "agents", "panel_users"):
        op.drop_table(t)
    op.execute("DROP SEQUENCE IF EXISTS task_seq")
    for e in (build_status, panel_role, stolen_type, task_status, agent_status):
        e.drop(op.get_bind(), checkfirst=True)
