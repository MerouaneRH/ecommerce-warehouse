#!/bin/bash
# Sign in as each service user and check what it can do, and what it must not be able to do.
# Run: SNOWFLAKE_ACCOUNT=ORG-ACCOUNT scripts/check_access.sh
# The key passphrase comes from the macOS keychain and is never displayed.
# It creates two small ACCESS_CHECK tables, then removes them.
set -uo pipefail

: "${SNOWFLAKE_ACCOUNT:?set SNOWFLAKE_ACCOUNT}"
folder="${SNOWFLAKE_KEY_FOLDER:-$HOME/.snowflake-keys/ecommerce}"
failures=0

run_as() { # user, sql
  PRIVATE_KEY_PASSPHRASE="$(security find-generic-password -a "$1" -s ecommerce-snowflake -w)" \
    snow sql --temporary-connection --account "$SNOWFLAKE_ACCOUNT" --user "$1" \
    --authenticator SNOWFLAKE_JWT --private-key-file "$folder/$1.p8" \
    --warehouse ECOM_WH --database ECOMMERCE_DW --format json -q "$2" 2>&1
}

allowed() { # label, user, sql
  if output="$(run_as "$2" "$3")"; then echo "ok    $1"
  else echo "FAIL  $1"; echo "$output" | tail -6; failures=$((failures + 1)); fi
}

# Each refusal must give the expected Snowflake error code: a typo must not look like a success.
# 003001 insufficient privileges, 003013 role not assigned to this user,
# 002003 and 002043 object hidden from this role (MARTS and BUSINESS_FAILURES do exist).
refused() { # label, user, expected code, sql
  output="$(run_as "$2" "$4")" && { echo "FAIL  $1 (it was allowed)"; failures=$((failures + 1)); return; }
  if echo "$output" | grep -q "$3"; then echo "ok    $1"
  else echo "FAIL  $1 (expected $3)"; echo "$output" | tail -6; failures=$((failures + 1)); fi
}

L=ECOM_LOADER_SVC
T=ECOM_TRANSFORMER_SVC
allowed "loader writes RAW" $L "create or replace table RAW.ACCESS_CHECK as select 1 as id"
allowed "loader writes the stage" $L "put 'file://$(cd "$(dirname "$0")" && pwd)/check_access.sh' @RAW.LANDING/access_check"
allowed "loader empties the stage" $L "remove @RAW.LANDING/access_check"
refused "loader cannot write MARTS" $L 002003 "create table MARTS.ACCESS_CHECK (id int)"
refused "loader cannot see the companies project" $L 002043 "show schemas in database BUSINESS_FAILURES"
allowed "transformer reads RAW" $T "select * from RAW.ACCESS_CHECK"
refused "transformer cannot change RAW" $T 003001 "insert into RAW.ACCESS_CHECK values (2)"
refused "transformer cannot create in RAW" $T 003001 "create table RAW.ACCESS_CHECK_2 (id int)"
allowed "transformer writes MARTS" $T "create or replace table MARTS.ACCESS_CHECK as select id from RAW.ACCESS_CHECK"
refused "transformer cannot see the companies project" $T 002043 "show schemas in database BUSINESS_FAILURES"
refused "transformer cannot become SYSADMIN" $T 003013 "use role SYSADMIN"
allowed "transformer cleans up" $T "drop table MARTS.ACCESS_CHECK"
allowed "loader cleans up" $L "drop table RAW.ACCESS_CHECK"

echo "$failures failure(s)"
[ "$failures" -eq 0 ]
