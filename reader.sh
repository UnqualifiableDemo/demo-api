#!/bin/sh
set -eu
psql -U demo -d demo -v ON_ERROR_STOP=1 <<'SQL'
\getenv pass ROBOT_PASSWORD
CREATE ROLE robot_reader LOGIN PASSWORD :'pass';
ALTER ROLE robot_reader SET default_transaction_read_only = on;
SQL
