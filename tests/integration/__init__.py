# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Integration tests for the Corrino control plane.

These tests POST recipes through a live Corrino server's HTTP API and check
that:

  - the validator chain accepts well-formed recipes
  - the validator chain rejects malformed recipes
  - sample_blueprints/ files all pass `/validate/`
  - the deployment-group constraint validators (cycles, missing deps, missing
    exports) fire as expected

They are gated by ``RUN_INTEGRATION_TESTS=1``. By default the Django test
runner will skip them (see ``IntegrationTestCase._should_skip``). To run:

    docker-compose up -d
    source util_setup_local_env.sh <region>.local.env
    ./manage.py runserver &
    RUN_INTEGRATION_TESTS=1 ./manage.py test tests.integration

Environment variables consumed:

  CORRINO_HOST    default http://127.0.0.1:8000
  CORRINO_TOKEN   required when RUN_INTEGRATION_TESTS=1 (DRF token)
"""
