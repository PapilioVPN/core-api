CREATE FUNCTION record_access_audit() RETURNS trigger
LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE
    before_row jsonb;
    after_row jsonb;
    before_data jsonb;
    after_data jsonb;
    verb text;
    target_id bigint;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        before_row := to_jsonb(OLD);
        before_data := before_row - ARRAY['password_hash', 'sessions_valid_after'];
    END IF;
    IF TG_OP <> 'DELETE' THEN
        after_row := to_jsonb(NEW);
        after_data := after_row - ARRAY['password_hash', 'sessions_valid_after'];
    END IF;

    verb := lower(TG_OP);
    IF TG_OP = 'UPDATE' THEN
        IF TG_ARGV[0] = 'user' AND (before_row -> 'password_hash') IS DISTINCT FROM (after_row -> 'password_hash') THEN
            verb := 'change_password';
        ELSIF before_data IS NOT DISTINCT FROM after_data THEN
            RETURN NULL;
        ELSIF TG_ARGV[0] = 'user' AND (before_data -> 'role_id') IS DISTINCT FROM (after_data -> 'role_id') THEN
            verb := 'change_role';
        END IF;
    END IF;

    target_id := (coalesce(after_data, before_data) ->> 'id')::bigint;
    IF TG_ARGV[0] = 'role_scope' THEN
        target_id := (coalesce(after_data, before_data) ->> 'role_id')::bigint;
    END IF;

    INSERT INTO audit_events (actor_id, actor_username, resource_type, resource_id, action, before_data, after_data)
    VALUES (
        nullif(current_setting('papilio.actor_id', true), '')::bigint,
        nullif(current_setting('papilio.actor_username', true), ''),
        TG_ARGV[0], target_id, verb, before_data, after_data
    );

    RETURN NULL;
END;
$$
