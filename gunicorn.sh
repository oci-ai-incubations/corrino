#!/bin/sh
gunicorn --bind 0.0.0.0:5000 --access-logfile - --error-logfile - --timeout 0 --config python:gunicorn_conf project.wsgi:application
