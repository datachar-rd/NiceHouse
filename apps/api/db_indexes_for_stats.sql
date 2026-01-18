-- Database indexes for stats endpoint performance
-- These indexes optimize the /api/v1/stats/public endpoint queries
-- Run these manually or integrate into next Alembic migration

-- Index on properties.status for fast counting of active properties
CREATE INDEX IF NOT EXISTS idx_properties_status
ON properties(status);

-- Index on users.is_verified for fast counting of verified users
CREATE INDEX IF NOT EXISTS idx_users_is_verified
ON users(is_verified);

-- Verification query for index creation:
-- SELECT indexname, tablename FROM pg_indexes WHERE indexname IN ('idx_properties_status', 'idx_users_is_verified');
