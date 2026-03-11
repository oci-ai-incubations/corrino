# Scaffold a New Exporter

Creates a new variable type that can be passed between deployment group sub-deployments.

## Usage
```
/new-exporter <export_type>
```
Where `<export_type>` is the snake_case identifier (e.g. `service_port`, `load_balancer_ip`).

## Steps

### 1. Create `api/control_plane/exporter/<export_type>.py`

```python
import logging
from api.control_plane.exporter.abstract_exporter import AbstractExporter
from api.control_plane.exporter.export_collector import ExportCollector

logger = logging.getLogger("control")


class <ExportType>Exporter(AbstractExporter):
    """Exports <export_type> from a completed deployment."""

    @classmethod
    def get_export_type(cls) -> str:
        return "<export_type>"

    @classmethod
    def extract(cls, completed_command) -> str:
        """
        Extract <export_type> from the completed deployment.

        Args:
            completed_command: The completed Digest command object

        Returns:
            The <export_type> value as a string

        Raises:
            ExportingVariableError: If the value cannot be extracted
        """
        # TODO: implement extraction logic
        # Use ExportCollector.get_deployed_resources(completed_command, context_key, resource_kind)
        # to access deployed K8s resources stored in the Digest context.
        raise NotImplementedError
```

### 2. Register in `api/control_plane/exporter/__init__.py`

```python
from .<export_type> import <ExportType>Exporter

ExportCollector.register_exporter(<ExportType>Exporter)

# Add to __all__
__all__ = [..., '<ExportType>Exporter']
```

### 3. Create tests in `api/control_plane/exporter/tests.py`
Add a new test class following the existing pattern:

```python
class <ExportType>ExporterTests(TestCase):

    def setUp(self):
        self.mock_command = Mock()

    def test_get_export_type(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        self.assertEqual(<ExportType>Exporter.get_export_type(), "<export_type>")

    def test_extract_valid(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        # TODO: mock completed_command and assert correct value returned

    def test_extract_missing_raises(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        # TODO: assert ExportingVariableError raised when resource missing
```

### 4. Run the new tests
```bash
source util_setup_local_env.sh && ./manage.py test api.control_plane.exporter.tests
```
