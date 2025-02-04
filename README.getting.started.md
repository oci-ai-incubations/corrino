# Corrino Control Plane / Getting Started

---
## Set Your Environment Variables

Copy the [local.template.env](./local.template.env) to create a <code>local.env</code> file. 
Provide values for the environment variables found there.


## Create Python Environment and Install Dependencies

From the root directory:

    % python3 -m venv venv
    % source util_setup_local_env.sh
    (venv) %

Installing dependencies is a one time effort which needs to be carried out only during the first setup. 

    pip3 install -r requirements.txt

## Initiate Docker Compose

Docker compose will run until you stop it with CTRL-C unless you use the `-d` option.
Best top open a new terminal window using CMD-T.

    (venv) % docker-compose up -d

## Docker Compose Logs

See logs:

    (venv) % docker-compose logs

Follow logs:

    (venv) % docker-compose logs -f


## Stop & Start Docker Compose (don't use down)

docker-compose down destroys your objects ... in this case the Postres database.  Use stop and start instead.

    (venv) % docker-compose stop
    (venv) % docker-compose start

## Setup PostgresSQL for Django

With docker compose running ... confirm you have access to database running in Docker.  Once in, 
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

Optional / Log into PostgresSQL directly

    (venv) % docker ps | grep postgres_corrino
    (venv) % docker exec -it <postgres container ID> psql -U postgres

## Run Tests

    (venv) % ./manage.py test

## Create Superuser

You will need to login to the REST Web Interface to use it.  Create a 
superuser for that:

    (venv) % ./manage.py createsuperuser

## Run Server

    (venv) % ./manage.py runserver
    INFO Watching for file changes with StatReloader
    Performing system checks...
    
    System check identified no issues (0 silenced).
    May 29, 2024 - 00:10:22
    Django version 4.2.2, using settings 'project.settings'
    Starting development server at http://127.0.0.1:8000/
    Quit the server with CONTROL-C.

## Access via Web UI

The URL displayed is a web page.  You need to 'login' with superuser credentials.

http://127.0.0.1:8000/

## Access via REST API

Create a token for your superuser

    ./manage.py drf_create_token <superuser name>
    1234567890

Then invoke the REST API:

    curl -X GET http://127.0.0.1:8000/tenancy/ -H 'Authorization: Token 1234567890'