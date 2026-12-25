#!/bin/bash
# Run docker compose with the secrets of the macOS keychain, never displayed and never written in a
# project file. Example: SNOWFLAKE_ACCOUNT=ORG-ACCOUNT scripts/airflow.sh up --build --detach
# Then open http://localhost:8080. Stop with: scripts/airflow.sh down
set -euo pipefail

# Password of the local Airflow database and keys of Airflow: random, created the first time.
local_secret() { # name, command that creates it
  if ! security find-generic-password -a "$1" -s ecommerce-airflow -w 2>/dev/null; then
    created="$($2)"
    # Sent through standard input, so the secret never appears in the process list.
    printf 'add-generic-password -a %s -s ecommerce-airflow -w %s\n' "$1" "$created" | security -i
    echo "$created"
  fi
}
random_hex() { openssl rand -hex 32; }
random_fernet_key() { openssl rand -base64 32 | tr '+/' '-_'; }
passphrase() { security find-generic-password -a "$1" -s ecommerce-snowflake -w; }

AIRFLOW_DB_PASSWORD="$(local_secret db-password random_hex)"
AIRFLOW_JWT_SECRET="$(local_secret jwt-secret random_hex)"
AIRFLOW_FERNET_KEY="$(local_secret fernet-key random_fernet_key)"
ECOM_LOADER_SVC_KEY_PASSPHRASE="$(passphrase ECOM_LOADER_SVC)"
ECOM_TRANSFORMER_SVC_KEY_PASSPHRASE="$(passphrase ECOM_TRANSFORMER_SVC)"
export AIRFLOW_DB_PASSWORD AIRFLOW_JWT_SECRET AIRFLOW_FERNET_KEY
export ECOM_LOADER_SVC_KEY_PASSPHRASE ECOM_TRANSFORMER_SVC_KEY_PASSPHRASE
export SNOWFLAKE_KEY_FOLDER="${SNOWFLAKE_KEY_FOLDER:-$HOME/.snowflake-keys/ecommerce}"

cd "$(dirname "$0")/.."
exec docker compose "$@"
