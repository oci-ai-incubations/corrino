# Corrino Control Plane

---
## Set Your Environment Variables

Copy the [developer.new.env](./developer.env) to create a <code>developer.env</code> file. Provide values for the environment variables found there.


## Create Python Environment

From the root directory:

    % python3 -m venv venv
    % source setup_developer_env.sh
    (venv) %

## Start Docker Compose

Docker compose will run until you stop it with CTRL-C.
Best top open a new terminal window using CMD-T.

    (venv) % docker-compose up


## Setup PostgresSQL for Django

Confirm you have access to database running in Docker.  Once in, 
use [psql](https://www.geeksforgeeks.org/postgresql-psql-commands/) syntax.

    (venv) % ./manage.py dbshell
    <db_name>=# \h
    <db_name>=# \?
    <db_name>=# \dt
    <db_name>=# \d <table_name>
    <db_name>=# \q
    (venv) %


Make migrations

    (venv) % ./manage.py makemigrations

Migrate

    (venv) % ./manage.py migrate

Log into PostgresSQL directly

    (venv) % docker ps | grep postgres_thunderbird
    (venv) % docker exec -it <postgres container ID> psql -U postgres

## Run Tests

    (venv) % ./manage.py test

## Run Server

    (venv) % ./manage.py runserver



