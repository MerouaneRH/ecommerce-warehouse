#!/bin/bash
# Run dbt on Snowflake: SNOWFLAKE_ACCOUNT=ORG-ACCOUNT scripts/dbt_snowflake.sh build
# The key passphrase comes from the environment (Docker) or from the macOS keychain.
# It is never displayed.
set -euo pipefail

: "${SNOWFLAKE_ACCOUNT:?set SNOWFLAKE_ACCOUNT}"
user=ECOM_TRANSFORMER_SVC
folder="${SNOWFLAKE_KEY_FOLDER:-$HOME/.snowflake-keys/ecommerce}"
if [ -z "${ECOM_TRANSFORMER_SVC_KEY_PASSPHRASE:-}" ]; then
  ECOM_TRANSFORMER_SVC_KEY_PASSPHRASE="$(security find-generic-password -a "$user" -s ecommerce-snowflake -w)"
fi
export DBT_ENV_SECRET_SNOWFLAKE_KEY_PASSPHRASE="$ECOM_TRANSFORMER_SVC_KEY_PASSPHRASE"
export SNOWFLAKE_PRIVATE_KEY_PATH="$folder/$user.p8" DBT_TARGET=snowflake

cd "$(dirname "$0")/../dbt"
exec uv run dbt "$@" --profiles-dir . --target-path target/snowflake
