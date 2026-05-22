# OpenAPI Schema Generation with drf-spectacular

This document provides an overview of how we use [drf-spectacular](https://drf-spectacular.readthedocs.io/en/latest/) to automatically generate OpenAPI 3.0 schemas for our Django REST Framework APIs.

## What is drf-spectacular?

**drf-spectacular** is a sane and flexible OpenAPI 3 schema generation library for Django REST Framework. It automatically introspects your DRF views, serializers, and viewsets to generate comprehensive API documentation in the OpenAPI 3.0 format.

### Key Benefits

- **Automatic Schema Generation**: Analyzes your DRF code to generate schemas
- **Rich Documentation**: Supports examples, descriptions, and detailed parameter documentation
- **Multiple Output Formats**: Generates YAML, JSON, and interactive documentation (SwaggerUI/ReDoc)
- **Client Generation Ready**: Output works seamlessly with OpenAPI client generators

## Project Configuration

### Settings Configuration (`project/settings.py`)

The project is configured with drf-spectacular in several places:

```python
INSTALLED_APPS = [
    # ... other apps
    'drf_spectacular',
]

REST_FRAMEWORK = {
    # ... other settings
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'OCI AI Blueprints API',
    'DESCRIPTION': 'API for managing OCI AI Blueprints',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}
```

## Using drf-spectacular in Practice

### Example: Secrets API (`api/drf/secrets.py`)

The `SecretsViewSet` demonstrates comprehensive usage of drf-spectacular decorators and utilities:

#### 1. Import drf-spectacular Utilities

```python
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_serializer,
    inline_serializer,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiExample,
    OpenApiResponse,
)
```

#### 2. Define Reusable Examples

Create reusable examples that appear in the generated documentation:

```python
CREATE_OPAQUE_EXAMPLE = OpenApiExample(
    "Create opaque secret",
    summary="Opaque secret (API keys/tokens)",
    value={
        "secrets_payload": [{
            "name": "hf-secret",
            "action": "create",
            "type": "opaque",
            "namespace": "default",
            "data": {
                "hf-token": "hf_abc123456789...",
                "api-key": "sk_xyz789012345..."
            }
        }]
    },
    request_only=True
)
```

#### 3. Document Serializers with Examples

Use `@extend_schema_serializer` to add examples to serializers:

```python
@extend_schema_serializer(
    examples=[CREATE_OPAQUE_EXAMPLE, CREATE_REGISTRY_EXAMPLE, BATCH_OPS_EXAMPLE_REQUEST]
)
class SecretPayloadSerializer(serializers.Serializer):
    # ... serializer fields
```

#### 4. Document ViewSet Methods

Use `@extend_schema` to provide detailed documentation for each endpoint:

```python
@extend_schema(
    operation_id="secrets_list",
    summary="List secrets in a namespace",
    description="List all secrets in a namespace with metadata only...",
    parameters=[
        OpenApiParameter(
            name="namespace",
            description="Kubernetes namespace to list secrets from (defaults to `default`)",
            required=False,
            type=OpenApiTypes.STR,
            location=OpenApiParameter.QUERY,
        )
    ],
    responses=SecretSerializer(many=True),
)
def list(self, request):
    # ... method implementation
```

#### 5. Define Complex Response Schemas

Use `inline_serializer` for complex response structures:

```python
ResultSerializer = inline_serializer(
    name="SecretOperationResult",
    fields={
        "operations_processed": serializers.IntegerField(
            help_text="Total number of operations processed in the batch"
        ),
        "results": serializers.ListField(
            child=serializers.DictField(),
            help_text="Array of operation results with status, action, name, namespace, and message for each secret"
        ),
    },
)

@extend_schema(
    operation_id="secrets_mutate",
    summary="Atomically create / update / delete multiple secrets",
    description="Processes a list of secret operations and returns per-item results.",
    request=SecretPayloadSerializer,
    examples=[BATCH_OPS_EXAMPLE_REQUEST],
    responses={
        200: OpenApiResponse(
            response=ResultSerializer,
            description="Per-item outcome",
            examples=[BATCH_OPS_SUCCESS_EXAMPLE_RESPONSE]
        ),
        400: OpenApiResponse(
            response=SecretValidationErrorSerializer,
            description="Schema validation error",
            examples=[VALIDATION_EXAMPLE, REGISTRY_VALIDATION_EXAMPLE]
        )
    },
)
def create(self, request):
    # ... method implementation
```

#### 6. Dynamic Serializer Selection

Implement `get_serializer_class()` to help drf-spectacular understand which serializer to use for documentation:

```python
def get_serializer_class(self):
    """Tell drf-spectacular which serializer goes with each action"""
    if self.action == "create":
        return SecretPayloadSerializer           # ↩ POST body
    return SecretSerializer                      # ↩ list / retrieve
```

## Schema Generation Process

### Environment Setup

**Important**: You must set up your environment variables before running the schema generation command. This is required because the Django application needs to initialize properly to introspect the API.

Reference the environment configuration in `local.env`:

```bash
# Example environment variables that need to be set:
export KUBECTL_CONTEXT=context-caen4yyyc2a
export OCI_CLI_PROFILE=aiincubations
export COMPARTMENT_NAME=Grant-Compartment
export COMPARTMENT_ID=ocid1.compartment.oc1..aaaaaaaass...
# ... (see the env file for complete list)
```

**Setup Steps:**

1. Source your environment file: `source local.env`
2. Ensure database connection is available
3. Run the schema generation command

### Generate Schema

Use the Django management command to generate the OpenAPI schema:

```bash
./manage.py spectacular --color --file docs/api/openapi.yml
```

This command:

- Analyzes all registered DRF views, viewsets, and serializers
- Generates a complete OpenAPI 3.0 schema
- Outputs the result to `docs/api/openapi.yml` in YAML format
- Uses color output for better readability during generation

### Generated Output

The generated `docs/api/openapi.yml` file contains:

- Complete OpenAPI 3.0 specification
- All endpoint definitions with request/response schemas
- Example payloads and responses
- Parameter documentation
- Authentication requirements
- Error response specifications

## Best Practices

1. **Use Descriptive Operation IDs**: Always provide `operation_id` for consistent client generation
2. **Add Rich Examples**: Use `OpenApiExample` to provide realistic use cases
3. **Document All Parameters**: Use `OpenApiParameter` for query parameters, headers, etc.
4. **Provide Multiple Response Examples**: Show both success and error scenarios
5. **Use Meaningful Descriptions**: Write clear, helpful descriptions for all endpoints
6. **Leverage Type Hints**: Use proper type annotations in serializers for better schema inference
7. **Test Schema Generation**: Regularly run the generation command to catch any issues early

## Troubleshooting

### Common Issues

- **Missing Environment Variables**: Ensure all required environment variables are set before running the command
- **Database Connection Errors**: Verify database connectivity and proper configuration
- **Import Errors**: Make sure all dependencies are installed and imports are correct
- **Serializer Detection Issues**: Implement `get_serializer_class()` in ViewSets for proper documentation

### Validation

After generating the schema, you can:

1. Validate the OpenAPI spec using online validators
2. Import into API testing tools like Postman or Insomnia
3. Generate client SDKs using OpenAPI generators
4. Use tools like SwaggerUI or ReDoc for interactive documentation

## References

- [drf-spectacular Documentation](https://drf-spectacular.readthedocs.io/en/latest/)
- [OpenAPI 3.0 Specification](https://swagger.io/specification/)
- Generated schema file: `docs/api/openapi.yml`
- Example implementation: `api/drf/secrets.py`
