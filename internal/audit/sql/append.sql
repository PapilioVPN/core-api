INSERT INTO tbl_audit_events (actor_id, action, resource_type, resource_id, details)
SELECT $1::bigint, $2::text, $3::text, entry.resource_id, entry.details
FROM jsonb_to_recordset($4::jsonb) AS entry(resource_id bigint, details jsonb);
