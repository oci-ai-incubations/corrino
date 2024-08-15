from api.exceptions import ControlPlaneError, RecipeError
from django.conf import settings
from utils import Cmd
import string


class CorrinoCmd(Cmd):
    """
    Command pattern.
    """

    recipe_key = "recipe"

    recipe_key_deployment_name = "deployment_name"

    recipe_key_recipe_mode = "recipe_mode"
    recipe_key_recipe_mode_job = "job"
    recipe_key_recipe_mode_service = "service"

    recipe_key_recipe_replica_count = "recipe_replica_count"
    recipe_key_recipe_node_shape = "recipe_node_shape"

    # FIXME deprecated
    recipe_key_recipe_flex_shape_indicator = "isFlexibleShape"
    # FIXME deprecated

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

    # FIXME deprecated
    ml_flow_endpoint = "ml_flow_endpoint"
    # FIXME deprecated

    recipe_key_recipe_container_args = "recipe_container_command_args"
    recipe_key_recipe_container_command_use_shell = "recipe_container_command_use_shell"
    recipe_key_recipe_node_pool_size = "recipe_node_pool_size"
    recipe_key_recipe_node_boot_volume_size_in_gbs = "recipe_node_boot_volume_size_in_gbs"
    recipe_key_bypass_node_pool_provisioning = "bypass_node_pool_provisioning"
    recipe_key_recipe_node_selector_arch = "recipe_node_selector_arch"

    # These map to Kubernetes 'resources' stanza to deal with Taints

    recipe_key_recipe_nvidia_gpu_count = "recipe_nvidia_gpu_count"
    recipe_key_recipe_amd_gpu_count = "recipe_amd_gpu_count"
    recipe_key_recipe_ephemeral_storage_size = "recipe_ephemeral_storage_size"
    recipe_key_recipe_container_memory_size = "recipe_container_memory_size"

    canonical_name_max_length = 25

    # recipes currently support dedicated node pools only.  This node_selector_pool_key
    # l-value is used as a label to enforce correct k8s pod->node scheduling.
    node_selector_pool_key = "recipe"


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
        modified_name = name.translate(translator).lower().replace(' ', '-')
        self.add_data('canonical_name', modified_name[:self.canonical_name_max_length])
        self.add_log(f'deployment / {name} / canonical name assignment / {self.get_canonical_name()}')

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

    def is_recipe_boot_volume_expansion_requested(self):
        value =self.get_recipe().get(self.recipe_key_recipe_node_boot_volume_size_in_gbs)
        return value is not None

    def accept_contract_recipe(self, contract_dict):

        self.set_recipe(contract_dict)
        self.set_canonical_name(contract_dict[CorrinoCmd.recipe_key_deployment_name])
        # self.validate_and_ingest_contract_recipe(contract_dict)
        self.add_internal_template_properties()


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

        # note that there is an architecture / platform specific nature to recipe scheduling.
        # currently if a recipe is built to run on arm64 architecture, the
        # "recipe_key_recipe_node_selector_arch" must be set in the recipe.

        arch_selector = recipe.get(self.recipe_key_recipe_node_selector_arch)
        is_platform_arm64 = arch_selector and 'arm64' in arch_selector
        init_container_image = 'oci-util-arm64' if is_platform_arm64 else 'oci-util-amd64'
        internals['init_container_image_uri'] = f'{settings.IMAGE_REGISTRY_BASE_URI}:{init_container_image}'

        # ensure that this recipe will only be scheduled on nodes(s) in the node pool it created.

        internals['node_selector_pool_key'] = self.node_selector_pool_key
        internals['node_selector_canonical_name'] = canonical_name

        # add in helper internal properties that simplify the template conditionals

        for key, value in recipe.items():

            if key == self.recipe_key_recipe_container_command_use_shell:
                internals[self.recipe_key_recipe_container_command] = ["/bin/sh","-c"]

            elif key == self.recipe_key_recipe_flex_shape_memory_size_in_gbs:
                internals['shape_memory_size'] = value
                internals['shape_memory_size_with_units'] = f'{value}Gi'

            elif key == self.recipe_key_input_block_volume_mount_location:
                internals['input_volume_mount'] = value
                internals['input_volume_enabled'] = True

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

            elif key == self.recipe_key_recipe_nvidia_gpu_count:
                internals['resources_enabled'] = True

            elif key == self.recipe_key_recipe_amd_gpu_count:
                internals['resources_enabled'] = True

            elif key == self.recipe_key_recipe_ephemeral_storage_size:
                internals['resources_enabled'] = True
                internals[f'{key}_with_units'] = f'{value}Gi'

            elif key == self.recipe_key_recipe_container_memory_size:
                internals['resources_enabled'] = True
                internals[f'{key}_with_units'] = f'{value}Gi'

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


