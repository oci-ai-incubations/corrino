#!/usr/bin/env bash
source venv/bin/activate
set -a; source developer.env; set +a
env | sort
