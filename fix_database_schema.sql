-- Fix database schema for UK Restaurants Data Platform
-- This script adds the missing last_fetch_id column to the url_seeds table

-- Add the missing last_fetch_id column to url_seeds table
-- This column stores the ID of the last successful fetch for each URL
ALTER TABLE url_seeds 
ADD COLUMN IF NOT EXISTS last_fetch_id UUID;

-- Add a comment to document the column purpose
COMMENT ON COLUMN url_seeds.last_fetch_id IS 'ID of the last successful fetch for this URL seed';

-- Create an index on last_fetch_id for better query performance
CREATE INDEX IF NOT EXISTS idx_url_seeds_last_fetch_id ON url_seeds(last_fetch_id);

-- Verify the column was added successfully
SELECT column_name, data_type, is_nullable 
FROM information_schema.columns 
WHERE table_name = 'url_seeds' AND column_name = 'last_fetch_id';

-- Optional: Update any existing records to have a default value if needed
-- UPDATE url_seeds SET last_fetch_id = NULL WHERE last_fetch_id IS NULL;

-- Show the current structure of url_seeds table
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns 
WHERE table_name = 'url_seeds' 
ORDER BY ordinal_position;
