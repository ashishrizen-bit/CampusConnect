-- Apply this migration in the Supabase SQL editor before enabling registrations.
-- The table lock serializes registration attempts per event. The unique index
-- also closes the duplicate-registration race across clients.
create unique index if not exists registrations_user_event_unique
  on public.registrations (user_id, event_id);

create or replace function public.register_for_event(user_id uuid, event_id uuid)
returns setof public.registrations
language plpgsql
security invoker
set search_path = public
as $$
declare
  selected_event public.events%rowtype;
  registration_count bigint;
  created_registration public.registrations%rowtype;
begin
  select * into selected_event
  from public.events
  where id = register_for_event.event_id
  for update;

  if not found then
    raise exception 'Event not found';
  end if;
  if selected_event.status <> 'open' then
    raise exception 'Event is closed';
  end if;

  if exists (
    select 1 from public.registrations r
    where r.user_id = register_for_event.user_id
      and r.event_id = register_for_event.event_id
  ) then
    raise exception 'User is already registered for this event';
  end if;

  if selected_event.capacity is not null then
    select count(*) into registration_count
    from public.registrations r
    where r.event_id = register_for_event.event_id;
    if registration_count >= selected_event.capacity then
      raise exception 'Event is full';
    end if;
  end if;

  insert into public.registrations (user_id, event_id)
  values (register_for_event.user_id, register_for_event.event_id)
  returning * into created_registration;

  return next created_registration;
end;
$$;

grant execute on function public.register_for_event(uuid, uuid) to anon, authenticated;
