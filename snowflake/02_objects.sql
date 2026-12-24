-- Warehouse, database, schemas and grants of the e-commerce warehouse. Run after 01_roles.sql.
-- Run: snow sql -c ecom --role SYSADMIN -f snowflake/02_objects.sql
-- Running it again changes nothing.
-- noqa: disable=LT02
use role SYSADMIN;

-- STANDARD is explicit: without it, this account creates an ADAPTIVE warehouse, billed per query.
-- The account spending limit (TRIAL_LIMIT, 20 credits) already covers this warehouse.
create warehouse if not exists ECOM_WH with
    warehouse_type = STANDARD
    warehouse_size = XSMALL
    enable_query_acceleration = FALSE
    auto_suspend = 60
    auto_resume = TRUE
    initially_suspended = TRUE
    statement_timeout_in_seconds = 600
    comment = 'E-commerce: loading and dbt';

create database if not exists ECOMMERCE_DW comment = 'Olist orders, 2016 to 2018';

-- WITH MANAGED ACCESS: only the schema owner grants access, not the role that creates a table.
create schema if not exists ECOMMERCE_DW.RAW with managed access;
create schema if not exists ECOMMERCE_DW.STAGING with managed access;
create schema if not exists ECOMMERCE_DW.SNAPSHOTS with managed access;
create schema if not exists ECOMMERCE_DW.INTERMEDIATE with managed access;
create schema if not exists ECOMMERCE_DW.MARTS with managed access;

create stage if not exists ECOMMERCE_DW.RAW.LANDING comment = 'One folder per replayed month';

-- ECOM_LOADER: writes RAW, sees nothing else.
grant usage on warehouse ECOM_WH to role ECOM_LOADER;
grant usage on database ECOMMERCE_DW to role ECOM_LOADER;
grant usage, create table on schema ECOMMERCE_DW.RAW to role ECOM_LOADER;
grant read on stage ECOMMERCE_DW.RAW.LANDING to role ECOM_LOADER;
grant write on stage ECOMMERCE_DW.RAW.LANDING to role ECOM_LOADER;

-- ECOM_TRANSFORMER: reads RAW without being able to change it, builds the dbt schemas.
grant usage on warehouse ECOM_WH to role ECOM_TRANSFORMER;
grant usage on database ECOMMERCE_DW to role ECOM_TRANSFORMER;
grant usage on schema ECOMMERCE_DW.RAW to role ECOM_TRANSFORMER;
grant select on all tables in schema ECOMMERCE_DW.RAW to role ECOM_TRANSFORMER;
grant select on future tables in schema ECOMMERCE_DW.RAW to role ECOM_TRANSFORMER;
grant usage, create table, create view on schema ECOMMERCE_DW.STAGING to role ECOM_TRANSFORMER;
grant usage, create table, create view on schema ECOMMERCE_DW.SNAPSHOTS to role ECOM_TRANSFORMER;
grant usage, create table, create view on schema ECOMMERCE_DW.INTERMEDIATE to role ECOM_TRANSFORMER;
grant usage, create table, create view on schema ECOMMERCE_DW.MARTS to role ECOM_TRANSFORMER;
