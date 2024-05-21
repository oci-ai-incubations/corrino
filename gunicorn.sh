#!/bin/sh
gunicorn --bind 0.0.0.0:5000 --access-logfile - --error-logfile - --timeout 0 project.wsgi:application
