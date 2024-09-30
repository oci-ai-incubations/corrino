from api.control_plane.digest import Digest
from api.exceptions import RecipeError, RecipeSchemaValidationError
from utils import JsonUtil


class RecipeValidator(object):
    """
    This class validates the recipe contract per JSON Schema.  If also performs validation checks
    of specific combinations of properties that are known to create issues if not caught prior to deployment.
    """

    def __init__(self, recipe: dict):
        self.cmd = Digest()
        self.cmd.set_recipe(recipe)
        self.errors = []

    def validate(self, throw_exception=True):

        self.validate_json_schema()
        # self.validate_recipe_shape()
        # self.validate_pool()
        # self.validate_storage()
        # self.validate_container()
        # self.validate_addons()

        if throw_exception and self.has_errors():
            raise RecipeSchemaValidationError('; '.join(self.errors))

        return self

    def is_valid(self):
        return len(self.errors) == 0

    def has_errors(self):
        return len(self.errors) > 0

    def get_errors(self):
        return self.errors

    # ------------------------------
    # JSON Schema
    # ------------------------------

    def validate_json_schema(self):

        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        JsonUtil.validate_json_schema(instance=self.cmd.get_recipe(), schema=schema)


    # ------------------------------
    # Shapes
    # ------------------------------

    # def validate_recipe_shape(self):
    #     self.is_recipe_gpu_shape_params_sufficient()
    #     self.is_recipe_shape_and_platform_compatible()
    #     self.is_recipe_shape_quota_available_in_region()
    #     pass
    #
    #
    # def is_recipe_gpu_shape_params_sufficient(self):
    #
    #     if self.cmd.is_shared_pool_mode():
    #         return
    #
    #     shape = self.cmd.get_recipe_shape()
    #     gpu_count = self.cmd.get_recipe_nvidia_gpu_count()
    #     ephemeral = self.cmd.get_recipe_ephemeral_storage()
    #     boot_volume = self.cmd.get_recipe_boot_volume_size()
    #
    #     if shape:
    #         if '.GPU.' in shape:
    #
    #             if gpu_count is None:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_nvidia_gpu_count} required for shape {shape}')
    #
    #             if ephemeral is None:
    #                 error = f'{self.cmd.recipe_key_recipe_ephemeral_storage_size} is required for {shape}.'
    #                 self.errors.append(error)
    #
    #             if boot_volume is None:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_node_boot_volume_size_in_gbs} required for shape {shape}')
    #
    #         else:
    #
    #             if gpu_count is not None:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_nvidia_gpu_count} not supported for shape {shape}')
    #
    #             if ephemeral is not None:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_ephemeral_storage_size} not supported for shape {shape}')

    #
    # def is_recipe_shape_and_platform_compatible(self):
    #
    #     if self.cmd.is_shared_pool_mode():
    #         return
    #
    #     shape = self.cmd.get_recipe_shape()
    #     arch = self.cmd.get_recipe_node_architecture()
    #
    #     if shape:
    #         if '.GPU.' in shape:
    #
    #             if arch is None:
    #                 pass
    #
    #             elif arch == Digest.recipe_key_arch_arm64:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_node_selector_arch} not compatible for shape {shape}')
    #
    #         elif '.A1.' in shape:
    #
    #             if arch is None:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_node_selector_arch} is required for shape {shape}')
    #
    #             elif arch != Digest.recipe_key_arch_arm64:
    #                 self.errors.append(
    #                     f'{self.cmd.recipe_key_recipe_node_selector_arch} not compatible for shape {shape}')
    #
    #
    # def is_recipe_shape_quota_available_in_region(self):
    #     pass


    # # ------------------------------
    # # Pool
    # # ------------------------------
    #
    # def validate_pool(self):
    #     self.is_shared_node_pool_ready()
    #     self.is_node_pool_replica_count_reasonable()
    #
    #
    # def is_shared_node_pool_ready(self):
    #     pass
    #
    # def is_node_pool_replica_count_reasonable(self):
    #     pass
    #
    #
    # # ------------------------------
    # # Object Storage
    # # ------------------------------
    #
    # def validate_storage(self):
    #     self.is_object_storage_accessible()
    #     self.is_pvc_space_sufficient()
    #
    # def is_object_storage_accessible(self):
    #     pass
    #
    # def is_pvc_space_sufficient(self):
    #     pass
    #
    #
    # # ------------------------------
    # # Container Image
    # # ------------------------------
    #
    # def validate_container(self):
    #     self.is_container_image_accessible()
    #     self.is_command_and_args_compatible()
    #     self.is_env_variable_references_valid()
    #
    # def is_container_image_accessible(self):
    #     pass
    #
    # def is_command_and_args_compatible(self):
    #     pass
    #
    # def is_env_variable_references_valid(self):
    #     pass
    #
    # # ------------------------------
    # # Addons
    # # ------------------------------
    #
    # def validate_addons(self):
    #     self.is_operator_descriptor_sufficient()
    #     self.is_adb_descriptor_sufficient()
    #
    # def is_operator_descriptor_sufficient(self):
    #     pass
    #
    # def is_adb_descriptor_sufficient(self):
    #     pass
