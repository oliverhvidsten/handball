"""keepalive(): a no-data function an external pinger calls to keep Supabase awake

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-01

Supabase pauses a free-tier project after about a week without activity. A daily
cron job (cron-job.org) calls

    GET https://<project>.supabase.co/rest/v1/rpc/keepalive   (apikey: publishable key)

so that a real query runs through the API every day. The publishable key acts as
`anon`, and every table denies `anon` on purpose, so the pinger can't read a table.
It calls this function instead: `select 1`, no table access, nothing exposed.
`anon` gets EXECUTE on it and nothing else. RLS and every table grant stay as
they are.
"""
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


# search_path pinned empty so the function can't be steered by a caller's path
# (and Supabase's linter stays quiet); `select 1` references nothing anyway.
_SCHEMA = r"""
create or replace function public.keepalive() returns int
  language sql stable
  set search_path = ''
  as $$ select 1 $$;
"""

_SCHEMA_DOWN = r"""
drop function if exists public.keepalive();
"""

_SUPABASE = """
do $do$
begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then
    return;              -- not Supabase (no API roles); nothing to grant
  end if;
  execute $q$ revoke all on function public.keepalive() from public $q$;
  execute $q$ revoke all on function public.keepalive() from authenticated $q$;
  execute $q$ grant execute on function public.keepalive() to anon $q$;
end
$do$;
"""


def upgrade() -> None:
    op.get_bind().exec_driver_sql(_SCHEMA)
    op.get_bind().exec_driver_sql(_SUPABASE)


def downgrade() -> None:
    op.get_bind().exec_driver_sql(_SCHEMA_DOWN)
