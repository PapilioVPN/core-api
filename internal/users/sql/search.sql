SELECT id, first_name, last_name, username, email, role_id, is_active, is_super_admin, created_at, updated_at
FROM tbl_users
WHERE ($1::text = '' OR
       strpos(translate(lower(first_name || ' ' || last_name), 'يك٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', 'یک01234567890123456789'), lower($1)) > 0 OR
       strpos(username, lower($1)) > 0)
  AND ($2::bigint IS NULL OR role_id = $2)
  AND ($3::boolean IS NULL OR is_active = $3)
ORDER BY id
LIMIT $4 OFFSET $5;
