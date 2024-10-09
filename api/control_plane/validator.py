from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest
from api.sdk.oci_dao import OciObjectStorageDao
from utils import JsonUtil
from django.conf import settings


class ApiContractValidator(object):

    @classmethod
    def validate_recipe(cls, recipe: dict):
        cmd = Digest()
        cmd.set_recipe(contract_recipe=recipe)
        cls.validate_digest(cmd=cmd)
        return cmd

    @classmethod
    def validate_digest(cls, cmd: Digest):
        """
        Iterates through the registered validators (bottom of module)
        reporting all errors and warnings possible.
        """

        for v in validators:
            try:
                v.validate(cmd=cmd)
            except Exception as transgression:
                cmd.log_validation_error(str(transgression))

        return cmd


class AbstractValidator(object):

    @classmethod
    def validate(cls, recipe: dict):
        pass


class SchemaValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):
        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        JsonUtil.validate_json_schema(instance=cmd.get_recipe(), schema=schema)


class ShapeAvailabilityValidator(object):

    @classmethod
    def validate(cls, cmd: Digest):
        cls.check_shape_availability(cmd=cmd)

    @classmethod
    def check_shape_availability(cls, cmd: Digest):

        if cmd.is_shared_pool_mode():
            shape_name = cmd.get_shared_node_pool_shape()
            pool_size = cmd.get_shared_node_pool_size()
        else:
            shape_name = cmd.get_recipe_shape()
            pool_size = cmd.get_recipe_node_pool_size()

        if shape_name is None:
            cmd.log_validation_error(f'Compute shape is required')
            return

        if pool_size is None:
            cmd.log_validation_error(f'Pool size is required')
            return

        report = ComputeInterface.get_shape_availability_report(shape_name)
        total = report.get('total')

        if total == 0:
            cmd.log_validation_error(f'No {shape_name} capacity is available in {settings.REGION_NAME}')
            return

        ad_with_enough = False
        where = report.get('where')
        for ad in where:
            count = ad['count']
            if count >= pool_size:
                ad_with_enough = True
                break

        if ad_with_enough is False:
            cmd.log_validation_error(f'{shape_name} overall capacity is currently {total} instances within {settings.REGION_NAME}')
            cmd.log_validation_error(f'None of the availability domains have enough capacity to accommodate a {shape_name} pool of size {pool_size}')


class JobModeValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):
        if not cmd.is_job_mode():
            return

        cls.check_job_compatibility(cmd=cmd)
        cls.check_properties_required(cmd=cmd)
        cls.check_properties_excluded(cmd=cmd)
        cls.check_shared_node_pool_dependencies(cmd=cmd)
        cls.check_shared_node_pool_dependency_availability_status(cmd=cmd)


    @classmethod
    def check_job_compatibility(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_required(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_excluded(cls, cmd:Digest):
        pass

    @classmethod
    def check_shared_node_pool_dependencies(cls, cmd:Digest):
        pass

    @classmethod
    def check_shared_node_pool_dependency_availability_status(cls, cmd:Digest):
        pass


class ServiceModeValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):
        if not cmd.is_service_mode():
            return

        cls.check_service_compatibility(cmd=cmd)
        cls.check_properties_required(cmd=cmd)
        cls.check_properties_excluded(cmd=cmd)
        cls.check_ingress_fqdn_resolves_to_pubic_ip(cmd=cmd)
        cls.check_ingress_fqdn_not_overlapping(cmd=cmd)
        cls.check_shared_node_pool_dependencies(cmd=cmd)
        cls.check_shared_node_pool_dependency_availability_status(cmd=cmd)

    @classmethod
    def check_service_compatibility(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_required(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_excluded(cls, cmd:Digest):
        pass

    @classmethod
    def check_ingress_fqdn_resolves_to_pubic_ip(cls, cmd:Digest):
        pass

    @classmethod
    def check_ingress_fqdn_not_overlapping(cls, cmd:Digest):
        pass

    @classmethod
    def check_shared_node_pool_dependencies(cls, cmd:Digest):
        pass

    @classmethod
    def check_shared_node_pool_dependency_availability_status(cls, cmd:Digest):
        pass


class SharedNodePoolModeValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):

        if not cmd.is_shared_pool_mode():
            return

        cls.check_properties_required(cmd=cmd)
        cls.check_properties_excluded(cmd=cmd)
        cls.check_shared_node_pool_compatibility(cmd=cmd)


    @classmethod
    def check_properties_required(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_excluded(cls, cmd:Digest):
        pass

    @classmethod
    def check_shared_node_pool_compatibility(cls, cmd:Digest):
        pass



class ObjectStorageValidator(object):


    @classmethod
    def validate(cls, cmd : Digest):

        if cmd.is_shared_pool_mode():
            return

        inputs = cmd.get_recipe_input_object_storage_list()
        outputs = cmd.get_recipe_output_object_storage_list()

        declarations = inputs + outputs
        for declaration in declarations:
            cls.check_individual_object_storage_declaration(cmd=cmd, declaration=declaration)

        cls.check_combined_object_storage_mount_location_overlaps(cmd=cmd, declarations=declarations)


    @classmethod
    def check_individual_object_storage_declaration(cls, cmd : Digest, declaration:dict):

        bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
        bucket = OciObjectStorageDao.get_bucket_info(bucket_name=bucket_name)
        cls.check_object_storage_bucket_is_accessible(cmd=cmd, declaration=declaration, bucket=bucket)
        cls.check_object_storage_pvc_size_sufficiency(cmd=cmd, declaration=declaration, bucket=bucket)
        cls.check_object_storage_mount_location_format(cmd=cmd, declaration=declaration)
        cls.check_object_storage_volume_size(cmd=cmd, declaration=declaration)


    @classmethod
    def check_object_storage_bucket_is_accessible(cls, cmd:Digest, declaration, bucket):

        if bucket is None:
            bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
            cmd.log_validation_error(f"Object storage bucket '{bucket_name} 'is inaccessible or does not exist")


    @classmethod
    def check_object_storage_mount_location_format(cls, cmd:Digest, declaration:dict):

        mount_location =  cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
        if not mount_location.startswith('/'):
            cmd.log_validation_error(f"Mount location '{mount_location}' must start with '/' character")

    @classmethod
    def check_object_storage_volume_size(cls, cmd:Digest, declaration:dict):

        volume_size =  cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)

        if volume_size is None:
            cmd.log_validation_error(f"Object storage volume size is required")

        if not isinstance(volume_size, int):
            cmd.log_validation_error(f"Object storage volume size must be an integer")

        if volume_size == 0:
            cmd.log_validation_error(f"Object storage volume size cannot be zero")

        if volume_size < 0:
            cmd.log_validation_error(f"Object storage volume size must be a positive integer")


    @classmethod
    def check_object_storage_pvc_size_sufficiency(cls, cmd:Digest, declaration:dict, bucket):

        if bucket is None:
            return

        volume_size =  cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)
        approx_size = bucket.approximate_size

        if approx_size is not None and approx_size > volume_size:
            cmd.log_validation_error(f"Bucket '{bucket.name}' approx size {approx_size} > volume size {volume_size}")

    @classmethod
    def check_combined_object_storage_mount_location_overlaps(cls, cmd:Digest, declarations):

        mount_paths = {}

        for declaration in declarations:
            mount_location = cmd.get_recipe_object_storage_mount_location(declaration)
            colliding_declaration = mount_paths.get(mount_location)
            if colliding_declaration is not None:
                cmd.log_validation_error(f"Object storage mount location '{mount_location}' is not unique.")

            mount_paths[mount_location] = declaration


class GpuShapeValidator(object):

    @classmethod
    def validate(cls, cmd : Digest):

        if not cls.is_gpu_shape(cmd=cmd):
            return

        cls.check_properties_required(cmd=cmd)
        cls.check_properties_excluded(cmd=cmd)
        cls.check_gpu_count_matches_shape(cmd=cmd)
        cls.check_gpu_container_memory(cmd=cmd)
        cls.check_gpu_ephemeral_memory(cmd=cmd)
        cls.check_shared_memory_volume(cmd=cmd)

    @classmethod
    def is_gpu_shape(cls, cmd:Digest):
        return False

    @classmethod
    def check_properties_required(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_excluded(cls, cmd:Digest):
        pass

    @classmethod
    def check_gpu_count_matches_shape(cls, cmd:Digest):
        pass

    @classmethod
    def check_gpu_container_memory(cls, cmd:Digest):
        pass

    @classmethod
    def check_gpu_ephemeral_memory(cls, cmd:Digest):
        pass

    @classmethod
    def check_shared_memory_volume(cls, cmd:Digest):
        pass



class NonGpuFixedShapeValidator(object):

    @classmethod
    def validate(cls, cmd : Digest):

        if GpuShapeValidator.is_gpu_shape(cmd=cmd):
            return

        cls.check_ampere_resource_requests(cmd=cmd)

    @classmethod
    def check_ampere_resource_requests(cls, cmd:Digest):
        pass

    @classmethod
    def check_ampere_shape_compatibility(cls, cmd:Digest):
        pass



class NonGpuFlexShapeValidator(object):

    @classmethod
    def validate(cls, cmd : Digest):

        if not cls.is_flex_shape(cmd=cmd):
            return

        cls.check_flex_properties_present(cmd=cmd)
        cls.check_flex_properties_ratio(cmd=cmd)


    @classmethod
    def is_flex_shape(cls, cmd:Digest):
        return False

    @classmethod
    def check_flex_properties_present(cls, cmd:Digest):
        pass

    @classmethod
    def check_flex_properties_ratio(cls, cmd:Digest):
        pass


class ContainerValidator(object):

    @classmethod
    def validate(cls, cmd : Digest):
        pass

    @classmethod
    def check_properties_required(cls, cmd:Digest):
        pass

    @classmethod
    def check_properties_excluded(cls, cmd:Digest):
        pass

    @classmethod
    def check_container_command(cls, cmd:Digest):
        pass

    @classmethod
    def check_container_args(cls, cmd:Digest):
        pass

    @classmethod
    def check_container_env_variables(cls, cmd:Digest):
        pass

    @classmethod
    def check_container_image_availability(cls, cmd:Digest):
        pass


validators = [
    SchemaValidator,
    JobModeValidator,
    ServiceModeValidator,
    SharedNodePoolModeValidator,
    ShapeAvailabilityValidator,
    GpuShapeValidator,
    NonGpuFixedShapeValidator,
    NonGpuFlexShapeValidator,
    ContainerValidator,
    ObjectStorageValidator,
]


# class RecipeValidator(object):
#     """
#     This class validates the recipe contract per JSON Schema.  If also performs validation checks
#     of specific combinations of properties that are known to create issues if not caught prior to deployment.
#     """
#
#     def __init__(self, recipe: dict):
#         self.cmd = Digest()
#         self.cmd.set_recipe(recipe)
#         self.errors = []
#
#     def validate(self, throw_exception=True):
#
#         self.validate_json_schema()
#         # self.validate_recipe_shape()
#         # self.validate_pool()
#         # self.validate_storage()
#         # self.validate_container()
#         # self.validate_addons()
#
#         if throw_exception and self.has_errors():
#             raise RecipeSchemaValidationError('; '.join(self.errors))
#
#         return self
#
#     def is_valid(self):
#         return len(self.errors) == 0
#
#     def has_errors(self):
#         return len(self.errors) > 0
#
#     def get_errors(self):
#         return self.errors
#
#     # ------------------------------
#     # JSON Schema
#     # ------------------------------
#
#     def validate_json_schema(self):
#
#         schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
#         JsonUtil.validate_json_schema(instance=self.cmd.get_recipe(), schema=schema)
#
#
#     # ------------------------------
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



