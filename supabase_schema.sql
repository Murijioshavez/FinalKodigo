begin;

create table if not exists public.tournaments (
    id uuid primary key,
    name text not null,
    participants jsonb not null,
    size bigint not null,
    byes integer not null check (byes >= 0),
    revision integer not null default 0,
    created_at timestamptz not null default now()
);

alter table public.tournaments drop constraint if exists tournaments_size_check;
alter table public.tournaments alter column size type bigint;
alter table public.tournaments
    add column if not exists owner_id uuid,
    add column if not exists status text not null default 'started',
    add column if not exists capacity bigint,
    add column if not exists registrations jsonb not null default '{}'::jsonb;
alter table public.tournaments add constraint tournaments_size_check check (
    (status = 'started' and size >= 2)
    or (status = 'open' and size = 0 and capacity is not null
        and capacity >= 3 and capacity >= jsonb_array_length(participants))
);

create table if not exists public.matches (
    tournament_id uuid not null references public.tournaments(id) on delete cascade,
    match_id text not null,
    data jsonb not null,
    primary key (tournament_id, match_id)
);

alter table public.tournaments enable row level security;
alter table public.matches enable row level security;
revoke all on public.tournaments, public.matches from public, anon, authenticated;
grant select, insert, update on public.tournaments, public.matches to service_role;

drop policy if exists backend_tournaments on public.tournaments;
create policy backend_tournaments on public.tournaments for all to service_role
    using (true) with check (true);
drop policy if exists backend_matches on public.matches;
create policy backend_matches on public.matches for all to service_role
    using (true) with check (true);

create or replace function public.save_managed_bracket(payload jsonb, expected_revision integer)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
    target_id uuid := (payload->>'id')::uuid;
begin
    if expected_revision is null then
        insert into public.tournaments(id, name, participants, size, byes, owner_id, status, capacity, registrations)
        values (target_id, payload->>'name', payload->'participants',
                (payload->>'size')::bigint, (payload->>'byes')::integer,
                (payload->>'owner_id')::uuid, payload->>'status', (payload->>'capacity')::bigint,
                payload->'registrations');
    else
        update public.tournaments set revision = revision + 1,
            participants = payload->'participants',
            size = (payload->>'size')::bigint,
            byes = (payload->>'byes')::integer,
            status = payload->>'status',
            registrations = payload->'registrations'
        where id = target_id and revision = expected_revision;
        if not found then
            return false;
        end if;
    end if;
    insert into public.matches(tournament_id, match_id, data)
    select target_id, node->>'id', node from jsonb_array_elements(payload->'matches') as item(node)
    on conflict (tournament_id, match_id) do update set data = excluded.data
    where matches.data is distinct from excluded.data;
    return true;
end;
$$;

revoke all on function public.save_managed_bracket(jsonb, integer) from public, anon, authenticated;
grant execute on function public.save_managed_bracket(jsonb, integer) to service_role;

commit;
