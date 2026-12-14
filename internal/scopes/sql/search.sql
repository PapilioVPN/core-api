SELECT id, key, title, description, is_active, created_at, updated_at
FROM tbl_scopes
WHERE ($1::text = '' OR strpos(translate(lower(title), 'يك٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', 'یک01234567890123456789'), lower($1)) > 0)
  AND ($2::boolean IS NULL OR is_active = $2)
ORDER BY id
LIMIT $3 OFFSET $4;
