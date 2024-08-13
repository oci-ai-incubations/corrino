from api.exceptions import ControlPlaneError, RecipeError
from django.conf import settings
from utils import Cmd
import string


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

    recipe_key_recipe_container_args = "recipe_container_command_args"
    recipe_key_recipe_container_command_use_shell = "recipe_container_command_use_shell"
    recipe_key_recipe_node_pool_size = "recipe_node_pool_size"
    recipe_key_recipe_node_selector_arch = "recipe_node_selector_arch"
    recipe_key_recipe_node_boot_volume_size_in_gbs = "recipe_node_boot_volume_size_in_gbs"
    recipe_key_bypass_node_pool_provisioning = "bypass_node_pool_provisioning"

    # FixMe NOT IN THE SPEC
    # FixMe NOT IN THE SPEC
    # FixMe NOT IN THE SPEC

    canonical_name_max_length = 25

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
        """
        Remove any punctuation, convert to lower case,
        replace spaces with dash and truncate if max length
        """

        translator = str.maketrans('', '', string.punctuation)
        name = name.translate(translator).lower().replace(' ', '-')
        self.add_data('canonical_name', name[:self.canonical_name_max_length])

    def is_dry_run(self):
        return self.dry_run

    def set_recipe(self, contract_recipe):
        return self.add_data(self.recipe_key, contract_recipe)

    def get_recipe(self):
        return self.get_data(self.recipe_key)

    def set_internals(self, dictionary):
        return self.add_data('internals', dictionary)

    def get_internals(self):
        return self.get_data('internals')

    def get_recipe_mode(self):
        recipe = self.get_recipe()
        mode = recipe.get(CorrinoCmd.recipe_key_recipe_mode)

        if mode not in [CorrinoCmd.recipe_key_recipe_mode_job,
                        CorrinoCmd.recipe_key_recipe_mode_service]:
            raise RecipeError(f'recipe mode is invalid / {recipe}')

        return mode


    def is_recipe_service_mode(self):
        return self.get_recipe_mode() == CorrinoCmd.recipe_key_recipe_mode_service


    def is_recipe_job_mode(self):
        return self.get_recipe_mode() == CorrinoCmd.recipe_key_recipe_mode_job

    def is_recipe_bypassing_node_pool_provisioning(self):
        return self.get_recipe().get(self.recipe_key_bypass_node_pool_provisioning)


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

    def accept_contract_recipe(self, contract_dict):

        self.set_recipe(contract_dict)
        self.set_canonical_name(contract_dict[CorrinoCmd.recipe_key_deployment_name])
        # self.validate_and_ingest_contract_recipe(contract_dict)
        self.add_internal_template_properties()

        # internal_recipe = {'node_selector_canonical_name', self.get_canonical_name()}
        # self.add_data(self.recipe_key, internal_recipe)


    # def validate_and_ingest_contract_recipe(self,contract_dict):
    #     """
    #     This method validates that all key/value pairs present in the contract recipe are expected.
    #     If that is true, then a recipe object is added to the command.
    #     """
    #
    #     recipe = dict()
    #     self.set_recipe(recipe)
    #
    #     for key, value in contract_dict.items():
    #
    #         if key == self.recipe_key_recipe_mode:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_deployment_name:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_container_image_uri:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_container_command:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_container_args:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_container_command_use_shell:
    #             recipe[self.recipe_key_recipe_container_command] = ["/bin/sh","-c"]
    #
    #         elif key == self.recipe_key_recipe_container_port:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_replica_count:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_node_shape:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_node_pool_size:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_flex_shape_indicator:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_flex_shape_ocpu_count:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_flex_shape_memory_size_in_gbs:
    #             recipe[key] = f'{value}Gi'
    #
    #         elif key == self.recipe_key_input_block_volume_mount_location:
    #             recipe['input_volume_mount'] = value
    #
    #         elif key == self.recipe_key_input_object_storage_bucket:
    #             recipe['input_volume_bucket'] = value
    #
    #         elif key == self.recipe_key_input_block_volume_size_in_gbs:
    #             recipe['input_volume_size'] = f'{value}Gi'
    #
    #         elif key == self.recipe_key_input_object_storage_bucket_namespace:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_output_block_volume_mount_location:
    #             recipe['output_volume_mount'] = value
    #             recipe['output_volume_enabled'] = True
    #
    #         elif key == self.recipe_key_output_volume_object_storage_bucket:
    #             recipe['output_volume_bucket'] = value
    #
    #         elif key == self.recipe_key_output_block_volume_size_in_gbs:
    #             recipe['output_volume_size'] = f'{value}Gi'
    #
    #         elif key == self.recipe_key_output_object_storage_bucket_namespace:
    #             recipe[key] = value
    #
    #         elif key == self.recipe_key_recipe_node_selector_arch:
    #             recipe[key] = value
    #
    #         elif key == self.ml_flow_endpoint:
    #             recipe[key] = value
    #
    #         else:
    #             raise ControlPlaneError(f'unsupported recipe key / {key} / value / {value}')
    #

    # def add_internal_template_properties_from_contract(self):
    #     """
    #     This method validates that all key/value pairs present in the contract recipe are expected.
    #     If that is true, then a recipe object is added to the command.
    #     """
    #
    #     recipe = self.get_recipe()
    #     internals =  self.get_internals()
    #
    #     for key, value in recipe.items():
    #
    #         if key == self.recipe_key_recipe_container_command_use_shell:
    #             internals[self.recipe_key_recipe_container_command] = ["/bin/sh","-c"]
    #
    #         elif key == self.recipe_key_recipe_flex_shape_memory_size_in_gbs:
    #             internals['shape_memory_size'] = value
    #             internals['shape_memory_size_with_units'] = f'{value}Gi'
    #
    #         elif key == self.recipe_key_input_block_volume_mount_location:
    #             internals['input_volume_mount'] = value
    #
    #         elif key == self.recipe_key_input_object_storage_bucket:
    #             internals['input_volume_bucket'] = value
    #
    #         elif key == self.recipe_key_input_block_volume_size_in_gbs:
    #             internals['input_volume_size'] = value
    #             internals['input_volume_size_with_units'] = f'{value}Gi'
    #
    #         elif key == self.recipe_key_output_block_volume_mount_location:
    #             internals['output_volume_mount'] = value
    #             internals['output_volume_enabled'] = True
    #
    #         elif key == self.recipe_key_output_volume_object_storage_bucket:
    #             internals['output_volume_bucket'] = value
    #
    #         elif key == self.recipe_key_output_block_volume_size_in_gbs:
    #             internals['output_volume_size'] = value
    #             internals['output_volume_size_with_units'] = f'{value}Gi'




    def add_internal_template_properties(self):

        internals = dict()
        self.set_internals(internals)
        recipe = self.get_recipe()

        canonical_name = self.get_canonical_name()
        internals['canonical_name'] = canonical_name
        internals['recipe_service_name'] = f'recipe-{canonical_name}'
        internals['recipe_job_name'] = f'recipe-{canonical_name}'
        internals['cleanup_job_name'] = f'recipe-{canonical_name}-cleanup'
        internals['input_volume_name'] = f'recipe-{canonical_name}-input'
        internals['output_volume_name'] = f'recipe-{canonical_name}-output'
        internals['init_container_name'] = f'recipe-{canonical_name}-init'

        # set up the ocir registry and utility images URIs

        internals['image_pull_secrets_name'] = settings.IMAGE_PULL_SECRETS_NAME
        internals['image_registry_base_uri'] = settings.IMAGE_REGISTRY_BASE_URI

        arch_selector = recipe.get(self.recipe_key_recipe_node_selector_arch)
        is_platform_arm64 = arch_selector and 'arm64' in arch_selector
        init_container_image = 'oci-util-arm64' if is_platform_arm64 else 'oci-util-amd64'
        internals['init_container_image_uri'] = f'{settings.IMAGE_REGISTRY_BASE_URI}:{init_container_image}'

        for key, value in recipe.items():

            if key == self.recipe_key_recipe_container_command_use_shell:
                internals[self.recipe_key_recipe_container_command] = ["/bin/sh","-c"]

            elif key == self.recipe_key_recipe_flex_shape_memory_size_in_gbs:
                internals['shape_memory_size'] = value
                internals['shape_memory_size_with_units'] = f'{value}Gi'

            elif key == self.recipe_key_input_block_volume_mount_location:
                internals['input_volume_mount'] = value

            elif key == self.recipe_key_input_object_storage_bucket:
                internals['input_volume_bucket'] = value

            elif key == self.recipe_key_input_block_volume_size_in_gbs:
                internals['input_volume_size'] = value
                internals['input_volume_size_with_units'] = f'{value}Gi'

            elif key == self.recipe_key_output_block_volume_mount_location:
                internals['output_volume_mount'] = value
                internals['output_volume_enabled'] = True

            elif key == self.recipe_key_output_volume_object_storage_bucket:
                internals['output_volume_bucket'] = value

            elif key == self.recipe_key_output_block_volume_size_in_gbs:
                internals['output_volume_size'] = value
                internals['output_volume_size_with_units'] = f'{value}Gi'

        recipe_image_uri = recipe.get(self.recipe_key_recipe_container_image_uri)
        if recipe_image_uri is None:
            raise RecipeError('recipes require a recipe image URI')


    # ------------------------------------------------
    # Data Context Helpers
    # ------------------------------------------------

    """
    The Cmd base class maintains a single data dictionary.  As a convenience, we provide a 
    way to set a data context which just means that, for problem domain-specific helper methods,
    we can create and then use dictionary object within the cmd data dictionary as the place where gets and puts 
    are directed.  This allows logic to read and write the same key/value pairs to different nested dictionaries.
    """

    # def get_data_context(self):
    #     return self.context
    #
    # def set_data_context(self, context):
    #     self.context = context
    #
    # def get_data_context_object(self):
    #     context_object = self.get_data(self.context)
    #     if context_object is not None:
    #         return context_object
    #
    #     self.add_data(self.context, {})
    #     return self.get_data_context_object()

    # def add_context_data(self, key, data):
    #     self.get_data_context_object()[key] = data
    #
    # def get_context_data(self, key):
    #     return self.get_data_context_object().get(key)


    # ------------------------------------------------
    # Data Context-Aware Methods
    # ------------------------------------------------

    def get_manifest_reference(self, context_key: str) -> str:
        return self.get_context_data(context_key=context_key, data_key='manifest_reference')

    def set_manifest_reference(self, context_key: str, name: str):
        return self.add_context_data(context_key=context_key, data_key='manifest_reference', value=name)


    def is_manifest_deployed(self, context_key: str) -> bool:
        return bool(self.get_context_data(context_key=context_key, data_key='manifest_deployed'))


    def set_manifest_deployed(self, context_key: str, is_deployed: bool):
        return self.add_context_data(context_key=context_key, data_key='manifest_deployed', value=is_deployed)


    def get_manifest_type(self, context_key: str) -> str:
        return self.get_context_data(context_key=context_key, data_key='manifest_type')


    def set_manifest_type(self, context_key: str, manifest_type):
        return self.add_context_data(context_key=context_key, data_key='manifest_type', value=manifest_type)


    def get_namespace(self, context_key: str):
        return self.get_context_data(context_key=context_key, data_key='namespace')


    def set_namespace(self, context_key: str, namespace):
        return self.add_context_data(context_key=context_key, data_key='namespace', value=namespace)


    def get_template_name(self, context_key: str):
        return self.get_context_data(context_key=context_key, data_key='template_name')


    def set_template_name(self, context_key: str, name):
        return self.add_context_data(context_key=context_key, data_key='template_name', value=name)


    def get_manifest_audit_filename(self, context_key: str):
        filename = f'generated.{self.get_canonical_name()}.{context_key}.yaml'
        return filename


