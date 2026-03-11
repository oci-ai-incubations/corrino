# Scaffold a New Handler

Creates a commission+decommission handler pair and its test file, then prompts for registration.

## Usage
```
/new-handler <name>
```
Where `<name>` is the snake_case resource name (e.g. `my_resource`).

## Steps

### 1. Create `api/handlers/<name>_handler.py`

```python
import logging
from api.control_plane.digest import Digest
from api.control_plane.cluster import ClusterInterface
from api.models.deployment import Deployment

logger = logging.getLogger("control")


class <Name>CommissionHandler:
    """Commissions <name> resources."""

    @classmethod
    def get_display_name(cls) -> str:
        return "<name>"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest):
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest) -> bool:
        logger.info(f'{cls.__name__} / handle_step')
        # TODO: implement commission logic
        # Return True on success, False to keep polling, raise on hard failure
        return True


class <Name>DecommissionHandler:
    """Decommissions <name> resources."""

    @classmethod
    def get_display_name(cls) -> str:
        return "<name>"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest):
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest) -> bool:
        logger.info(f'{cls.__name__} / handle_step')
        # TODO: implement decommission logic
        return True
```

### 2. Create `api/handlers/tests/test_<name>_handler.py`

```python
import logging
from unittest.mock import Mock, patch
from django.test import TestCase

from api.control_plane.digest import Digest
from api.handlers.<name>_handler import <Name>CommissionHandler, <Name>DecommissionHandler
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class <Name>CommissionHandlerTests(TestCase):

    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        self.assertEqual(<Name>CommissionHandler.get_display_name(), "<name>")

    def test_get_nominal_deployment_state(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        self.assertEqual(<Name>CommissionHandler.get_nominal_deployment_state(self.cmd), Deployment.States.DEPLOYING)

    def test_handle_step(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        # TODO: add meaningful assertions
        result = <Name>CommissionHandler.handle_step(self.cmd)
        self.assertTrue(result)


class <Name>DecommissionHandlerTests(TestCase):

    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        self.assertEqual(<Name>DecommissionHandler.get_display_name(), "<name>")

    def test_get_nominal_deployment_state(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        self.assertEqual(<Name>DecommissionHandler.get_nominal_deployment_state(self.cmd), Deployment.States.UNDEPLOYING)

    def test_handle_step(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        result = <Name>DecommissionHandler.handle_step(self.cmd)
        self.assertTrue(result)
```

### 3. Register in `api/handlers/__init__.py`
Add the import alongside existing handler imports.

### 4. Register in `api/control_plane/manager.py`
Add to the `handlers` dict:
```python
"deploy_<name>": <Name>CommissionHandler,
"decommission_<name>": <Name>DecommissionHandler,
```
Then insert `{"name": "deploy_<name>", "state": "-"}` and `{"name": "decommission_<name>", "state": "-"}` at the appropriate position in the relevant `*_commission_steps` / `*_decommission_steps` list.

### 5. Run the new tests
```bash
source util_setup_local_env.sh && ./manage.py test api.handlers.tests.test_<name>_handler
```
