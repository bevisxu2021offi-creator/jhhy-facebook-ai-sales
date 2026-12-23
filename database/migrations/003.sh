#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname sales --set app_password="$APP_PASSWORD" <<'SQL'
CREATE ROLE sales_bridge LOGIN PASSWORD :'app_password';
GRANT CONNECT ON DATABASE sales TO sales_bridge;
GRANT USAGE, CREATE ON SCHEMA public TO sales_bridge;
SQL
