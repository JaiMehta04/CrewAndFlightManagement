"""initial migration

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('role', sa.String(50), nullable=False, server_default='crew'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    # Flights table
    op.create_table(
        'flights',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('flight_number', sa.String(20), nullable=False),
        sa.Column('departure_airport', sa.String(10), nullable=False),
        sa.Column('arrival_airport', sa.String(10), nullable=False),
        sa.Column('departure_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('arrival_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='scheduled'),
        sa.Column('aircraft_type', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_flights_flight_number', 'flights', ['flight_number'], unique=True)
    op.create_index('ix_flights_departure_time', 'flights', ['departure_time'])
    op.create_index('ix_flights_status', 'flights', ['status'])

    # Crew members table
    op.create_table(
        'crew_members',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('employee_id', sa.String(50), nullable=False),
        sa.Column('position', sa.String(50), nullable=False),
        sa.Column('license_number', sa.String(100), nullable=True),
        sa.Column('is_available', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('base_airport', sa.String(10), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_crew_members_employee_id', 'crew_members', ['employee_id'], unique=True)
    op.create_index('ix_crew_members_user_id', 'crew_members', ['user_id'], unique=True)
    op.create_index('ix_crew_members_position', 'crew_members', ['position'])

    # Flight assignments table
    op.create_table(
        'flight_assignments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('flight_id', sa.Integer(), nullable=False),
        sa.Column('crew_member_id', sa.Integer(), nullable=False),
        sa.Column('role_on_flight', sa.String(50), nullable=False),
        sa.Column('assigned_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['flight_id'], ['flights.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['crew_member_id'], ['crew_members.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('flight_id', 'crew_member_id', name='uq_flight_crew'),
    )
    op.create_index('ix_flight_assignments_flight_id', 'flight_assignments', ['flight_id'])
    op.create_index('ix_flight_assignments_crew_member_id', 'flight_assignments', ['crew_member_id'])


def downgrade() -> None:
    op.drop_table('flight_assignments')
    op.drop_table('crew_members')
    op.drop_table('flights')
    op.drop_table('users')
