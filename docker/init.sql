SELECT 'CREATE DATABASE workflow_test'
WHERE NOT EXISTS (
    SELECT FROM pg_database
    WHERE datname = 'workflow_test'
)\gexec

\connect workflow_test

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL
);