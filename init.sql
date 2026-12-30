\set ON_ERROR_STOP on
\getenv fp FLOWPW
\getenv mp MEMPW
CREATE ROLE flows LOGIN PASSWORD :'fp';
CREATE ROLE memory LOGIN PASSWORD :'mp';
CREATE DATABASE flows OWNER flows;
CREATE DATABASE personal;
REVOKE CONNECT ON DATABASE flows,personal,postgres FROM PUBLIC;
GRANT CONNECT ON DATABASE flows TO flows;
GRANT CONNECT ON DATABASE personal TO memory;
\connect personal
CREATE EXTENSION vector;
CREATE TABLE facts(id bigint generated always as identity primary key, body text not null, embedding vector(768) not null, category text not null default 'personal', created timestamptz default now());
GRANT SELECT,INSERT,UPDATE,DELETE ON facts TO memory;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO memory;
