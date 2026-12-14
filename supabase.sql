-- UstaGözü Supabase Şeması (KondiSofra Auth + Kota altyapısı korunarak güncellenmiştir)
begin;

create table if not exists public.device_sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users on delete cascade,
    title text not null check (length(trim(title)) between 1 and 140),
    device_type text not null default '',
    brand text not null default '',
    model text not null default '',
    status text not null check (status in ('kontrol', 'soru', 'servis', 'tamam')),
    risk_level text not null check (risk_level in ('DÜŞÜK', 'ORTA', 'YÜKSEK', 'KRİTİK')),
    memory_json jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.ai_usage (
    user_id uuid default auth.uid() references auth.users on delete cascade,
    usage_date date,
    requests int not null check (requests between 1 and 10),
    primary key (user_id, usage_date)
);

alter table public.device_sessions enable row level security;
revoke all on public.device_sessions from public, anon, authenticated;
grant select, insert, update, delete on public.device_sessions to authenticated;
drop policy if exists own_rows on public.device_sessions;
create policy own_rows on public.device_sessions for all to authenticated
    using (user_id = (select auth.uid()))
    with check (user_id = (select auth.uid()));

alter table public.ai_usage enable row level security;
revoke all on public.ai_usage from public, anon, authenticated;
grant select on public.ai_usage to authenticated;
drop policy if exists own_usage on public.ai_usage;
create policy own_usage on public.ai_usage for select to authenticated
    using (user_id = (select auth.uid()));

create or replace function public.take_ai_request() returns boolean
language plpgsql security definer set search_path = '' as $$
begin
    if auth.uid() is null then return false; end if;
    insert into public.ai_usage (user_id, usage_date, requests)
    values (auth.uid(), (now() at time zone 'Europe/Istanbul')::date, 1)
    on conflict (user_id, usage_date) do update
        set requests = ai_usage.requests + 1 where ai_usage.requests < 10;
    return found;
end $$;

revoke execute on function public.take_ai_request() from public, anon, authenticated;
grant execute on function public.take_ai_request() to authenticated;

commit;
