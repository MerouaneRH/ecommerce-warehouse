-- Roles and service users of the e-commerce warehouse.
-- Run: snow sql -c ecom --role USERADMIN -f snowflake/01_roles.sql
-- Running it again changes nothing. No password and no key appear here.
use role USERADMIN;

create role if not exists ECOM_LOADER comment = 'E-commerce: writes the RAW layer';
create role if not exists ECOM_TRANSFORMER comment = 'E-commerce: reads RAW, builds the dbt schemas';

grant role ECOM_LOADER to role SYSADMIN;
grant role ECOM_TRANSFORMER to role SYSADMIN;

-- A SERVICE user cannot have a password: it signs in with a key pair only.
-- Empty secondary roles: a session has the rights of its main role and nothing more.
create user if not exists ECOM_LOADER_SVC
    type = SERVICE
    default_role = ECOM_LOADER
    default_warehouse = ECOM_WH
    default_secondary_roles = ()
    comment = 'E-commerce: Python loading, called by Airflow';

create user if not exists ECOM_TRANSFORMER_SVC
    type = SERVICE
    default_role = ECOM_TRANSFORMER
    default_warehouse = ECOM_WH
    default_secondary_roles = ()
    comment = 'E-commerce: dbt, called by Airflow';

grant role ECOM_LOADER to user ECOM_LOADER_SVC;
grant role ECOM_TRANSFORMER to user ECOM_TRANSFORMER_SVC;
