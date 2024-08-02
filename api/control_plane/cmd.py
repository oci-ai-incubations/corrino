from api.handlers.handler_exceptions import ControlPlaneError
from utils import Cmd



# Example
# {
#   "recipe": {
#     "recipe_mode": "service",
#     "deployment_name": "Inferencing Recipe -- Ampere A1",
#     "recipe_image_uri": "ghcr.io/amperecomputingai/llama.cpp:1.2.0",
#     "recipe_container_command_args": [
#       "pwd; ls -al; ./server -m /input/models/llama-2-7b-chat.Q4_K_M.gguf -c 512 --host 0.0.0.0 --port 8084"
#     ],
#     "recipe_container_port": "8084",
#     "recipe_replica_count": 1,
#     "recipe_node_shape": "VM.Standard.A1.Flex",
#     "isFlexibleShape": true,
#     "recipe_flex_shape_ocpu_count": 1,
#     "recipe_flex_shape_memory_size_in_gbs": 100,
#     "input_block_volume_mount_location": "/input/models",
#     "input_object_storage_bucket_namespace": "nmobsa",
#     "input_object_storage_bucket": "corrino-huggingface-models",
#     "input_block_volume_size_in_gbs": 50,
#     "output_block_volume_size_in_gbs": 50,
#     "output_block_volume_mount_location": "/output/models",
#     "output_object_storage_bucket_namespace": "nmobsa",
#     "output_volume_object_storage_bucket": "corrino-output-bucket-1",
#     "node_selector_arch": "arm64"
#   }
# }

class CorrinoCmd(Cmd):
    """

    """

    recipe_key = "recipe"

    recipe_key_deployment_name = "deployment_name"

    recipe_key_recipe_mode = "recipe_mode"
    recipe_key_recipe_mode_job = "job"
    recipe_key_recipe_mode_service = "service"

    recipe_key_recipe_replica_count = "recipe_replica_count"
    recipe_key_recipe_node_shape = "recipe_node_shape"

    recipe_key_recipe_flex_shape_indicator = "isFlexibleShape"
    recipe_key_recipe_flex_shape_ocpu_count = "recipe_flex_shape_ocpu_count"
    recipe_key_recipe_flex_shape_memory_size_in_gbs = "recipe_flex_shape_memory_size_in_gbs"

    recipe_key_recipe_container_image_uri = "recipe_image_uri"
    recipe_key_recipe_container_command = "recipe_container_command"
    recipe_key_recipe_container_port = "recipe_container_port"

    recipe_key_input_block_volume_size_in_gbs = "input_block_volume_size_in_gbs"
    recipe_key_input_block_volume_mount_location = "input_block_volume_mount_location"
    recipe_key_input_object_storage_bucket_namespace = "input_object_storage_bucket_namespace"
    recipe_key_input_object_storage_bucket = "input_object_storage_bucket"

    recipe_key_output_block_volume_size_in_gbs = "output_block_volume_size_in_gbs"
    recipe_key_output_block_volume_mount_location = "output_block_volume_mount_location"
    recipe_key_output_object_storage_bucket_namespace = "output_object_storage_bucket_namespace"
    recipe_key_output_volume_object_storage_bucket = "output_volume_object_storage_bucket"

    ml_flow_endpoint = "ml_flow_endpoint"

    # FixMe NOT IN THE SPEC
    # FixMe NOT IN THE SPEC
    # FixMe NOT IN THE SPEC

    recipe_key_recipe_node_pool_size = "recipe_node_pool_size"
    recipe_key_recipe_container_args = "recipe_container_command_args"
    recipe_key_recipe_container_command_use_shell = "recipe_key_recipe_container_command_use_shell"
    recipe_key_recipe_node_selector_arch = "recipe_key_recipe_node_selector_arch"

    # FixMe NOT IN THE SPEC
    # FixMe NOT IN THE SPEC
    # FixMe NOT IN THE SPEC

    # def __init__(self, kind = 'general', context = 'default', dry_run = False, **kwargs):
    #
    #     super().__init__(**kwargs)
    #     self.context = context
    #     self.dry_run = dry_run

    def __init__(self, iterable=(), **kwargs):

        super().__init__(iterable, **kwargs)
        self.context = self.get_data('context', default='default')
        self.dry_run = self.get_bool_data('dry_run', default=False)

    def get_uuid(self) -> str:
        return self.get_data('uuid')

    def get_canonical_name(self) -> str:
        return self.get_data('canonical_name')

    def set_canonical_name(self, name):
        name = name.lower().replace(' ', '-').replace('_', '-')
        self.add_data('canonical_name', name)

    def is_dry_run(self):
        return self.dry_run

    def get_recipe(self):
        return self.get_data(self.recipe_key)


    # def get_template_variables(self):
    #
    #     variables = self.template_variables
    #     canonical_name = self.get_canonical_name()
    #     variables['canonical_name'] = canonical_name
    #     variables['recipe_job_name'] = f'{canonical_name}-job'
    #     variables['recipe_service_name'] = f'{canonical_name}-svc'
    #     variables['cleanup_job_name'] = f'{canonical_name}-cleanup-job'
    #     variables['input_volume_name'] = f'{canonical_name}-input-pvc'
    #     variables['output_volume_name'] = f'{canonical_name}-output-pvc'
    #     variables['init_container_name'] = f'{canonical_name}-init'
    #     return variables
    #
    #
    # def set_template_variable(self, key, value):
    #     self.template_variables[key] = value
    #
    # def add_object_to_template_variables(self, obj:dict):
    #     self.template_variables = DictUtil.merge_dictionaries(self.template_variables, obj)
    #
    # def add_recipe_to_template_variables(self):
    #     variables = self.get_data('recipe')
    #     self.add_object_to_template_variables(variables)

    def set_recipe(self, contract_dict):

        if self.get_canonical_name() is None:
            raise ControlPlaneError('must set canonical name first')

        internal_recipe = {'node_selector_canonical_name', self.get_canonical_name()}
        self.add_data(self.recipe_key, internal_recipe)
        self.add_internal_template_properties()
        self.ingest_contract_recipe(contract_dict)


    def ingest_contract_recipe(self,contract_dict):

        recipe = self.get_recipe()

        for key, value in contract_dict.items():

            if key == self.recipe_key_recipe_mode:
                recipe[key] = value

            elif key == self.recipe_key_deployment_name:
                recipe[key] = value

            elif key == self.recipe_key_recipe_container_image_uri:
                recipe[key] = value

            elif key == self.recipe_key_recipe_container_command:
                recipe[key] = value

            elif key == self.recipe_key_recipe_container_args:
                recipe[key] = value

            elif key == self.recipe_key_recipe_container_command_use_shell:
                recipe[self.recipe_key_recipe_container_command] = ["/bin/sh","-c"]

            elif key == self.recipe_key_recipe_container_port:
                recipe[key] = value

            elif key == self.recipe_key_recipe_replica_count:
                recipe[key] = value

            elif key == self.recipe_key_recipe_node_shape:
                recipe[key] = value

            elif key == self.recipe_key_recipe_flex_shape_indicator:
                recipe[key] = value

            elif key == self.recipe_key_recipe_flex_shape_ocpu_count:
                recipe[key] = value

            elif key == self.recipe_key_recipe_flex_shape_memory_size_in_gbs:
                recipe[key] = f'{value}Gi'

            elif key == self.recipe_key_input_block_volume_mount_location:
                recipe['input_volume_mount'] = value

            elif key == self.recipe_key_input_object_storage_bucket:
                recipe['input_volume_bucket'] = value

            elif key == self.recipe_key_input_block_volume_size_in_gbs:
                recipe['input_volume_size'] = f'{value}Gi'

            elif key == self.recipe_key_input_object_storage_bucket_namespace:
                recipe[key] = value

            elif key == self.recipe_key_output_block_volume_mount_location:
                recipe['output_volume_mount'] = value
                recipe['output_volume_enabled'] = True

            elif key == self.recipe_key_output_volume_object_storage_bucket:
                recipe['output_volume_bucket'] = value

            elif key == self.recipe_key_output_block_volume_size_in_gbs:
                recipe['output_volume_size'] = f'{value}Gi'

            elif key == self.recipe_key_output_object_storage_bucket_namespace:
                recipe[key] = value

            elif key == self.recipe_key_recipe_node_selector_arch:
                recipe[key] = value

            elif key == self.ml_flow_endpoint:
                recipe[key] = value

            else:
                raise ControlPlaneError(f'unsupported recipe key / {key} / value / {value}')



    def add_internal_template_properties(self):

        canonical_name = self.get_canonical_name()
        recipe = self.get_recipe()

        recipe['canonical_name'] = canonical_name
        recipe['recipe_job_name'] = f'{canonical_name}-job'
        recipe['recipe_service_name'] = f'{canonical_name}-svc'
        recipe['cleanup_job_name'] = f'{canonical_name}-cleanup-job'
        recipe['input_volume_name'] = f'{canonical_name}-input-pvc'
        recipe['output_volume_name'] = f'{canonical_name}-output-pvc'
        recipe['init_container_name'] = f'{canonical_name}-init'

        recipe['init_container_image_uri'] = 'iad.ocir.io/hpc_limited_availability/corrino-ocir:oci-cli'
        recipe['oci_cli_node_selector_arch'] = 'arm64'

        recipe['image_pull_secrets_name'] = 'ocirsecret'

    # ------------------------------------------------
    # Data Context Helpers
    # ------------------------------------------------

    """
    The Cmd base class maintains a single data dictionary.  As a convenience, we provide a 
    way to set a data context which just means that, for problem domain-specific helper methods,
    we can create and then use dictionary object within the cmd data dictionary as the place where gets and puts 
    are directed.  This allows logic to read and write the same key/value pairs to different nested dictionaries.
    """

    def get_data_context(self):
        return self.context

    def set_data_context(self, context):
        self.context = context

    def get_data_context_object(self):
        context_object = self.get_data(self.context)
        if context_object is not None:
            return context_object

        self.add_data(self.context, {})
        return self.get_data_context_object()

    def add_context_data(self, key, data):
        self.get_data_context_object()[key] = data

    def get_context_data(self, key):
        return self.get_data_context_object().get(key)


    # ------------------------------------------------
    # Data Context-Aware Methods
    # ------------------------------------------------

    def get_manifest_reference(self) -> str:
        return self.get_data_context_object().get('reference')

    def set_manifest_reference(self, name):
        self.get_data_context_object()['reference'] = name


    # def get_manifest_name(self) -> str:
    #     return self.get_data_context_object().get('manifest_name')
    #
    # def set_manifest_name(self, name):
    #     self.get_data_context_object()['manifest_name'] = name


    def is_manifest_deployed(self) -> bool:
        # key = f'{self.context}.manifest_deployed'
        # return self.get_data(key, default=False)
        return bool(self.get_data_context_object().get('manifest_deployed'))


    def set_manifest_deployed(self, is_deployed: bool):
        # key = f'{self.context}.manifest_deployed'
        # self.add_data(key, is_deployed)
        self.get_data_context_object()['manifest_deployed'] = is_deployed


    def get_manifest_type(self) -> str:
        return self.get_data_context_object().get('manifest_type')


    def set_manifest_type(self, type_name):
        self.get_data_context_object()['manifest_type'] = type_name


    def get_namespace(self):
        return self.get_data_context_object().get('namespace')

    def set_namespace(self, namespace):
        self.get_data_context_object()['namespace'] = namespace


    def get_template_name(self):
        return self.get_data_context_object().get('template_name')

    def set_template_name(self, name):
        self.get_data_context_object()['template_name'] = name


    def get_manifest_audit_filename(self):
        filename = f'generated.{self.get_canonical_name()}.{self.get_data_context()}.yaml'
        return filename


