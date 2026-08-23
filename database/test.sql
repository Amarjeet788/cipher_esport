-- Read-only schema checks for the cipher_esport MySQL database.
-- Change these values before running the script.

SET @database_name = 'cipher_esport';
SET @table_name = 'matches';
SET @column_name = 'tournament_id';
SET @key_name = 'PRIMARY';

-- Check whether the requested table exists.
SELECT
    @database_name AS database_name,
    @table_name AS table_name,
    CASE WHEN EXISTS (
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = @database_name
          AND table_name = @table_name
          AND table_type = 'BASE TABLE'
    ) THEN 'YES' ELSE 'NO' END AS table_exists;

-- Check whether the requested column exists on the requested table.
SELECT
    @database_name AS database_name,
    @table_name AS table_name,
    @column_name AS column_name,
    CASE WHEN EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = @database_name
          AND table_name = @table_name
          AND column_name = @column_name
    ) THEN 'YES' ELSE 'NO' END AS column_exists;

-- Check whether the requested key or index exists on the requested table.
-- PRIMARY is valid here for a primary key; other values can be index names.
SELECT
    @database_name AS database_name,
    @table_name AS table_name,
    @key_name AS key_name,
    CASE WHEN EXISTS (
        SELECT 1
        FROM information_schema.statistics
        WHERE table_schema = @database_name
          AND table_name = @table_name
          AND index_name = @key_name
    ) THEN 'YES' ELSE 'NO' END AS key_or_index_exists;

-- Check whether the requested name is a table constraint, including
-- UNIQUE, PRIMARY KEY, and FOREIGN KEY constraints.
SELECT
    @database_name AS database_name,
    @table_name AS table_name,
    @key_name AS constraint_name,
    CASE WHEN EXISTS (
        SELECT 1
        FROM information_schema.table_constraints
        WHERE constraint_schema = @database_name
          AND table_name = @table_name
          AND constraint_name = @key_name
    ) THEN 'YES' ELSE 'NO' END AS constraint_exists;

-- Optional detail: list all columns and keys currently defined on the table.
SELECT
    column_name,
    column_type,
    is_nullable,
    column_default,
    ordinal_position
FROM information_schema.columns
WHERE table_schema = @database_name
  AND table_name = @table_name
ORDER BY ordinal_position;

SELECT
    index_name,
    non_unique,
    seq_in_index,
    column_name,
    index_type
FROM information_schema.statistics
WHERE table_schema = @database_name
  AND table_name = @table_name
ORDER BY index_name, seq_in_index;
