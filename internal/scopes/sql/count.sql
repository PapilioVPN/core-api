SELECT count(*)
FROM tbl_scopes
WHERE ($1::text = '' OR strpos(translate(lower(title), 'يك٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', 'یک01234567890123456789'), lower($1)) > 0)
  AND ($2::boolean IS NULL OR is_active = $2);
