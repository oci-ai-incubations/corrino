from api.control_plane.compute import ComputeInterface
from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.exceptions import RecipeSchemaValidationError
from api.sdk.oci_dao import OciObjectStorageDao, OciFileStorageDao
from api.sdk.rest_dao import ObjectStorageParRestAPIDao
from api.control_plane import MIG_PROFILES
from utils import JsonUtil
from django.conf import settings
import logging
import traceback
import os

logger = logging.getLogger("control")


class ApiContractValidator(object):

    @classmethod
    def validate_recipe(cls, recipe: dict):
        cmd = Digest()
        cmd.set_recipe(contract_recipe=recipe)
        logger.debug(f"{recipe=}")
        cls.validate_digest(cmd=cmd)
        return cmd

    @classmethod
    def validate_digest(cls, cmd: Digest):
        """
        Iterates through the registered validators (bottom of module)
        reporting all errors and warnings possible.
        """

        if settings.RECIPE_VALIDATION_ENABLED is False:
            cmd.log_validation_warning(f"ALL validation checks have been disabled")
            return cmd

        for v in validators:
            try:
                v.validate(cmd=cmd)

            except RecipeSchemaValidationError as schema_issue:
                cmd.log_validation_error(f'{schema_issue}')
                break

            except Exception as transgression:
                logger.debug(f'{traceback.print_exc()}')
                cmd.log_validation_error(f'Validator logic error / {transgression}')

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

class ShapeValidator(object):

    prefix = "Shape Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if cmd.is_recipe_skipping_quota_validation() or cmd.is_recipe_skipping_capacity_validation():
            return

        if cmd.is_shared_pool_mode():
            shape_name = cmd.get_shared_node_pool_shape()
            logger.debug(f'{shape_name=}')
        else:
            shape_name = cmd.get_recipe_shape()

        shape = ComputeInterface.get_shape_for_name(shape_name=shape_name)
        if shape is None:
            cmd.log_validation_error(f'{cls.prefix} / {shape_name} / is not available in this region')
            return

        cls.check_shape_availability(cmd=cmd)
        cls.check_flex_shape_compatibility(cmd=cmd, shape=shape)
        # cls.check_arm64_shape_compatibility(cmd=cmd, shape=shape)

    @classmethod
    def check_shape_availability(cls, cmd: Digest):

        if settings.RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED is False:
            cmd.log_validation_warning(f"{cls.prefix} / shape availability checks have been disabled")
            return

        if cmd.is_recipe_using_shared_node_pool():
            cmd.log_validation_warning(f"{cls.prefix} / recipe is using shared node pool / skipping shape availability checks")
            return

        if cmd.is_shared_pool_mode():
            shape_name = cmd.get_shared_node_pool_shape()
            pool_size = cmd.get_shared_node_pool_size()
        else:
            shape_name = cmd.get_recipe_shape()
            pool_size = cmd.get_recipe_node_pool_size()

        if shape_name is None:
            cmd.log_validation_error(f'{cls.prefix} / Shape is required')
            return

        if pool_size is None:
            cmd.log_validation_error(f'{cls.prefix} / Pool size is required')
            return

        report = ComputeInterface.get_shape_availability_report(shape_name)
        total = report.get('total')

        if total == 0:
            cmd.log_validation_error(f'{cls.prefix} / no capacity is available / {shape_name} / {settings.REGION_NAME}')
            return

        ad_with_enough = False
        where = report.get('where')
        for ad in where:
            count = ad['count']
            if count >= pool_size:
                ad_with_enough = True
                break

        if ad_with_enough is False:
            # cmd.log_validation_error(f'{cls.prefix} / overall capacity / {total} / {settings.REGION_NAME}')
            cmd.log_validation_error(f'{cls.prefix} / None of the availability domains have enough capacity to accommodate pool size / {shape_name} / {pool_size}')


    # @classmethod
    # def check_arm64_shape_compatibility(cls, cmd: Digest, shape):
    #
    #     if cmd.is_arm64_shape() is False:
    #         return


    @classmethod
    def check_flex_shape_compatibility(cls, cmd: Digest, shape):

        if shape is None:
            return

        if shape.is_flexible is False:
            return

        if cmd.is_recipe_using_shared_node_pool():
            return

        if cmd.is_shared_pool_mode():
            flex_ocpus = cmd.get_shared_node_flex_shape_ocpu_count()
            flex_memory = cmd.get_shared_node_flex_shape_memory()
        else:
            flex_ocpus = cmd.get_recipe_flex_shape_ocpu_count()
            flex_memory = cmd.get_recipe_flex_shape_memory_size_in_gbs()

        if flex_memory is None or flex_ocpus is None:
            cmd.log_validation_error(f'{cls.prefix} / Flex memory and OCPU request must be specified for {shape.shape}')
            return

        #         "memory_options": {
        #             "default_per_ocpu_in_g_bs": 16.0,
        #             "max_in_g_bs": 1760.0,
        #             "max_per_numa_node_in_gbs": 1024.0,
        #             "max_per_ocpu_in_gbs": 64.0,
        #             "min_in_g_bs": 1.0,
        #             "min_per_ocpu_in_gbs": 1.0
        #         },
        #         "ocpu_options": {
        #             "max": 114.0,
        #             "max_per_numa_node": 64.0,
        #             "min": 1.0
        #         }

        memory_options = shape.memory_options
        ocpu_options = shape.ocpu_options

        if flex_ocpus > ocpu_options.max:
            cmd.log_validation_error(f'{cls.prefix} / Flex OCPU request ({flex_ocpus}) > max ({ocpu_options.max}) / {shape.name}')

        if flex_ocpus < ocpu_options.min:
            cmd.log_validation_error(f'{cls.prefix} / Flex OCPU request ({flex_ocpus}) < min ({ocpu_options.min}) / {shape.name}')

        if flex_memory > memory_options.max_in_g_bs:
            cmd.log_validation_error(f'{cls.prefix} / Flex memory request ({flex_memory}) > max ({memory_options.max_in_g_bs}) / {shape.name}')

        if flex_memory < memory_options.min_in_g_bs:
            cmd.log_validation_error(f'{cls.prefix} / Flex memory request ({flex_memory}) < min ({memory_options.min_in_g_bs}) / {shape.name}')

        ratio = flex_memory / flex_ocpus

        if ratio > memory_options.max_per_ocpu_in_gbs:
            cmd.log_validation_error(f'{cls.prefix} / Flex ratio of memory to OCPUs ({ratio}) is too large / {shape.name}')

        if ratio < memory_options.min_per_ocpu_in_gbs:
            cmd.log_validation_error(f'{cls.prefix} / Flex ratio of memory to OCPUs ({ratio}) is too small / {shape.name}')



class JobModeValidator(AbstractValidator):

    prefix = "Recipe Job Mode"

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

    prefix = "Service Mode Validator"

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

class FileSystemValidator(object):

    prefix = "File System Validator"
    logger.debug(f"{prefix}: validating.")

    @classmethod
    def validate(cls, cmd: Digest):

        if cmd.is_shared_pool_mode():
            return
        
        inputs = cmd.get_recipe_file_system_list()
        for declaration in inputs:
            cls.check_file_system_declaration(cmd=cmd, declaration=declaration)

    @classmethod
    def check_file_system_declaration(cls, cmd: Digest, declaration: dict):
        cls.check_file_system_is_accessible(cmd, declaration)
        cls.check_mount_target_is_accessible(cmd, declaration)
        cls.check_file_system_mount_location_format(cmd, declaration)
        cls.check_file_system_volume_size(cmd, declaration)

    @classmethod
    def check_file_system_is_accessible(cls, cmd: Digest, declaration: dict):
        fs_id = cmd.get_recipe_file_system_ocid(object_storage_decl=declaration)
        if fs_id is None:
            cmd.log_validation_error(f"{cls.prefix} / OCID of file system to mount required / ex: 'ocid1.filesystem.oc1.iad.aaaaa___aaa'")
        fs_info = OciFileStorageDao.get_file_system(fs_id)
        if fs_info is None:
            cmd.log_validation_error(f"{cls.prefix} / File system does not exist, or is inaccessible / {fs_id}")
        return
    
    @classmethod
    def check_mount_target_is_accessible(cls, cmd: Digest, declaration: dict):
        mt_id = cmd.get_recipe_mount_target_ocid(object_storage_decl=declaration)
        if mt_id is None:
            cmd.log_validation_error(f"{cls.prefix} / OCID of mount target required / ex: 'ocid1.mounttarget.oc1.iad.aaaaa___aaa'")
        mt_info = OciFileStorageDao.get_mount_target(mt_id)
        if mt_info is None:
            cmd.log_validation_error(f"{cls.prefix} / Mount target does not exist, or is inaccessible / {mt_id}")
        return

    @classmethod
    def check_file_system_mount_location_format(cls, cmd: Digest, declaration: dict):

        mount_location =  cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
        if not mount_location.startswith('/'):
            cmd.log_validation_error(f"{cls.prefix} / Mount location must start with '/' character / {mount_location}")

    @classmethod
    def check_file_system_volume_size(cls, cmd: Digest, declaration: dict):

        volume_size =  cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)

        if volume_size is None:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size is required")

        if not isinstance(volume_size, int):
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be an integer")

        if volume_size == 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size cannot be zero")

        if volume_size < 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be a positive integer")


class ObjectStorageValidator(object):

    prefix = "Object Storage Validator"

    @classmethod
    def validate(cls, cmd : Digest):

        if cmd.is_shared_pool_mode():
            return

        inputs = cmd.get_recipe_input_object_storage_list()
        for declaration in inputs:
            cls.check_input_object_storage_declaration(cmd=cmd, declaration=declaration)

        outputs = cmd.get_recipe_output_object_storage_list()
        for declaration in outputs:
            cls.check_output_object_storage_declaration(cmd=cmd, declaration=declaration)

        combined = inputs + outputs
        cls.check_combined_object_storage_mount_location_overlaps(cmd=cmd, declarations=combined)


    @classmethod
    def check_input_object_storage_declaration(cls, cmd: Digest, declaration: dict):

        cls.check_common_object_storage_declaration(cmd=cmd, declaration=declaration)

        par_url = cmd.get_recipe_object_storage_par(declaration)
        if par_url is not None:

            is_accessible, is_empty = ObjectStorageParRestAPIDao.is_bucket_usable(par_url=par_url)

            if not is_accessible:
                msg = f"{cls.prefix} / bucket does not exist, is inaccessible, or PAR is missing 'list' permissions / {par_url}"
                cmd.log_validation_error(msg)

            if is_empty:
                msg = f"{cls.prefix} / bucket is accessible but appears to be empty / {par_url}"
                cmd.log_validation_error(msg)


    @classmethod
    def check_output_object_storage_declaration(cls, cmd : Digest, declaration:dict):

        cls.check_common_object_storage_declaration(cmd=cmd, declaration=declaration)


    @classmethod
    def check_common_object_storage_declaration(cls, cmd : Digest, declaration:dict):

        bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
        if bucket_name is not None:
            bucket = OciObjectStorageDao.get_bucket_info(bucket_name=bucket_name)
            cls.check_object_storage_bucket_is_accessible(cmd=cmd, declaration=declaration, bucket=bucket)
            cls.check_object_storage_pvc_size_sufficiency(cmd=cmd, declaration=declaration, bucket=bucket)
            cls.check_object_storage_mount_location_format(cmd=cmd, declaration=declaration)
            cls.check_object_storage_volume_size(cmd=cmd, declaration=declaration)
            return

    # @classmethod
    # def check_individual_object_storage_declaration(cls, cmd : Digest, declaration:dict):
    #
    #     bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
    #     if bucket_name is not None:
    #         bucket = OciObjectStorageDao.get_bucket_info(bucket_name=bucket_name)
    #         cls.check_object_storage_bucket_is_accessible(cmd=cmd, declaration=declaration, bucket=bucket)
    #         cls.check_object_storage_pvc_size_sufficiency(cmd=cmd, declaration=declaration, bucket=bucket)
    #
    #     par = cmd.get_recipe_object_storage_par(declaration)
    #     if par is not None:
    #         cmd.log_validation_warning('pre-authenticated-request / validation not implemented yet')
    #
    #     cls.check_object_storage_mount_location_format(cmd=cmd, declaration=declaration)
    #     cls.check_object_storage_volume_size(cmd=cmd, declaration=declaration)
    #

    @classmethod
    def check_object_storage_bucket_is_accessible(cls, cmd:Digest, declaration, bucket):

        if bucket is None:
            bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
            cmd.log_validation_error(f"{cls.prefix} / bucket is inaccessible or does not exist / {bucket_name}")


    @classmethod
    def check_object_storage_mount_location_format(cls, cmd:Digest, declaration:dict):

        mount_location =  cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
        if not mount_location.startswith('/'):
            cmd.log_validation_error(f"{cls.prefix} / Mount location must start with '/' character / {mount_location}")

    @classmethod
    def check_object_storage_volume_size(cls, cmd:Digest, declaration:dict):

        volume_size =  cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)

        if volume_size is None:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size is required")

        if not isinstance(volume_size, int):
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be an integer")

        if volume_size == 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size cannot be zero")

        if volume_size < 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be a positive integer")


    @classmethod
    def check_object_storage_pvc_size_sufficiency(cls, cmd:Digest, declaration:dict, bucket):

        if bucket is None:
            return

        volume_size =  cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)
        approx_size = bucket.approximate_size

        if approx_size is None:
            return
            # cmd.log_validation_warning(f"{cls.prefix} / Bucket accessible BUT unable to determine if volume size is adequate / {bucket.name}")

        elif approx_size > volume_size:
            cmd.log_validation_error(f"{cls.prefix} / Bucket approx size > volume size / {bucket.name} / {approx_size} / {volume_size}")

    @classmethod
    def check_combined_object_storage_mount_location_overlaps(cls, cmd:Digest, declarations):

        mount_paths = {}

        for declaration in declarations:
            mount_location = cmd.get_recipe_object_storage_mount_location(declaration)
            colliding_declaration = mount_paths.get(mount_location)
            if colliding_declaration is not None:
                cmd.log_validation_error(f"{cls.prefix} / Object storage mount location is not unique / {mount_location}")

            mount_paths[mount_location] = declaration



class DedicatedNodePoolValidator(object):

    prefix = "Dedicated Node Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        if cmd.is_shared_pool_mode() is True:
            return

        shape_name = cmd.get_recipe_shape()
        shape = ComputeInterface.get_shape_for_name(shape_name=shape_name)

        if shape is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} is incorrectly specified or is otherwise unavailable in your tenancy")

        if cls.is_gpu_shape(cmd=cmd,shape_name=shape_name):
            cls.check_gpu_count(cmd=cmd, shape_name=shape_name)
            cls.check_gpu_ephemeral_memory(cmd=cmd, shape_name=shape_name)
            cls.check_shm_shared_memory_volume(cmd=cmd, shape_name=shape_name)
            cls.check_boot_volume_size(cmd=cmd, shape_name=shape_name)
            cls.check_mig_profile(cmd=cmd, shape_name=shape_name)


    @classmethod
    def check_boot_volume_size(cls, cmd: Digest, shape_name):

        boot_vol_size = cmd.get_recipe_boot_volume_size_in_gbs()
        if boot_vol_size is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} node pools require expanded boot volumes to accommodate recipe ephemeral storage")

    @classmethod
    def check_mig_profile(cls, cmd: Digest, shape_name):
        if not cmd.is_mig_enabled():
            return
        if shape_name not in MIG_PROFILES:
            cmd.log_validation_error(f"{cls.prefix} / MIG is not supported for {shape_name}. Current support: {MIG_PROFILES}")

    @classmethod
    def is_gpu_shape(cls, cmd:Digest, shape_name):
        return ComputeInterface.is_shape_reporting_gpus(shape_name)


    @classmethod
    def check_gpu_count(cls, cmd:Digest, shape_name):

        requested_gpu_count = cmd.get_recipe_nvidia_gpu_count()
        if requested_gpu_count is None:
            requested_gpu_count = 0

        shape_gpu_count = ComputeInterface.get_shape_gpu_count(shape_name)
        if shape_gpu_count is None:
            shape_gpu_count = 0

        if requested_gpu_count == 0:
            cmd.log_validation_error(f"{cls.prefix} / Recipe Nvidia GPU request required for {shape_name}")

        if requested_gpu_count > shape_gpu_count:
            cmd.log_validation_error(f"{cls.prefix} / Recipe Nvidia GPU request ({requested_gpu_count}) is greater than GPU count ({shape_gpu_count}) for {shape_name}")


    @classmethod
    def check_gpu_ephemeral_memory(cls, cmd:Digest, shape_name):

        ephemeral_decl =  cmd.get_recipe_ephemeral_storage()
        boot_vol_size_decl =  cmd.get_recipe_boot_volume_size_in_gbs()

        if ephemeral_decl is None:
            cmd.log_validation_error(f"{cls.prefix} / Recipe shape {shape_name} requires declaration of "
                                     f"ephemeral storage resource request.")

        if boot_vol_size_decl is None:
            cmd.log_validation_error(f"{cls.prefix} / Recipe shape {shape_name} requires declaration of expanded "
                                     f"boot volume size to accommodate ephemeral storage resource requests.")

        if ephemeral_decl and boot_vol_size_decl:

            ephemeral_value = float(ephemeral_decl)
            boot_vol_size_value = float(boot_vol_size_decl)

            if ephemeral_value > boot_vol_size_value:
                cmd.log_validation_warning(f"{cls.prefix} / Ephemeral memory ({ephemeral_value}) resource "
                                           f"request is more than boot volume size ({boot_vol_size_value}).")



    @classmethod
    def check_shm_shared_memory_volume(cls, cmd:Digest, shape_name):

        shm_volume_size_decl = cmd.get_recipe_shared_memory_volume_size()
        if shm_volume_size_decl is None:
            cmd.log_validation_warning(f"{cls.prefix} / shared memory (shm) volume size was not declared. "
                                       f"This may be an issue if your recipe used shm to communicate across multiple GPUs within the same node.")


class SharedNodePoolValidator(object):
    prefix = "Shared Node Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        if cmd.is_shared_pool_mode() is False:
            return

        shape_name = cmd.get_shared_node_pool_shape()
        cls.check_mig_profile(cmd=cmd, shape_name=shape_name)
        cls.check_shared_pool_boot_volume_size(cmd=cmd, shape_name=shape_name)


    @classmethod
    def check_shared_pool_boot_volume_size(cls, cmd: Digest, shape_name):

        boot_vol_size = cmd.get_shared_node_pool_boot_volume_size_in_gbs()

        if boot_vol_size is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} shared node pools require expanded boot volumes to accommodate ephemeral storage")

    @classmethod
    def check_mig_profile(cls, cmd: Digest, shape_name):
        if not cmd.is_mig_enabled():
            return
        if shape_name not in MIG_PROFILES:
            cmd.log_validation_error(f"{cls.prefix} / MIG is not supported for {shape_name}. Current support: {MIG_PROFILES}")


class ContainerValidator(object):

    prefix = "Container Validator"

    @classmethod
    def validate(cls, cmd : Digest):

        cls.check_container_image_availability(cmd=cmd)

    @classmethod
    def check_container_image_availability(cls, cmd:Digest):
        """
        TODO: look at this:
        https://docker-py.readthedocs.io/en/stable/images.html
        """
        pass


class RayClusterValidator(object):

    prefix = "RayCluster Validator"

    @classmethod
    def validate(cls, cmd : Digest):
        if not cmd.is_raycluster_mode() and not cmd.does_recipe_have_raycluster_params():
            return
        cls.check_basic_required_params(cmd=cmd)
        raycluster_params_object = cmd.get_recipe_raycluster_params_object()
        cls.check_head_and_worker_nodes(cmd=cmd, raycluster_params=raycluster_params_object)
        cls.check_model_path_in_container(cmd=cmd, raycluster_params=raycluster_params_object)
        cls.check_if_kuberay_is_installed(cmd=cmd)


    @classmethod
    def check_basic_required_params(cls, cmd:Digest):
        if not cmd.is_raycluster_mode() and cmd.does_recipe_have_raycluster_params():
            cmd.log_validation_error(f"{cls.prefix} / {cmd.is_raycluster_mode()=} but {cmd.does_recipe_have_raycluster_params()=}")

        if cmd.is_raycluster_mode() and not cmd.does_recipe_have_raycluster_params():
            cmd.log_validation_error(f"{cls.prefix} / {cmd.does_recipe_have_raycluster_params()=} but {cmd.is_raycluster_mode()=}")

        if cmd.get_recipe().get(cmd.recipe_key_recipe_container_port) is None:
            cmd.log_validation_error(f"{cls.prefix} / {cmd.recipe_key_recipe_container_port} is required")
        

    @classmethod
    def check_model_path_in_container(cls, cmd:Digest, raycluster_params:dict):
        # only check here is for object storage for storing model weights as only OS has been tested with RayCluster Corrino feature
        model_path_in_container = raycluster_params.get(cmd.recipe_key_raycluster_model_path_in_container)

        inputs = cmd.get_recipe_input_object_storage_list()
        for declaration in inputs:
            mount_location = cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
            norm_mount = os.path.normpath(mount_location)
            norm_model_dir = os.path.normpath(os.path.dirname(model_path_in_container))
            if not (norm_model_dir == norm_mount or norm_model_dir.startswith(norm_mount + os.sep)):
                cmd.log_validation_error(f"{cls.prefix} / mount_location for input_object_storage must be the directory for {cmd.recipe_key_raycluster_model_path_in_container}")

    @classmethod
    def check_head_and_worker_nodes(cls, cmd:Digest, raycluster_params:dict):
        head_node_num_cpus = raycluster_params.get(cmd.recipe_key_raycluster_head_node_num_cpus)
        head_node_num_gpus = raycluster_params.get(cmd.recipe_key_raycluster_head_node_num_gpus)
        worker_node_num_cpus = raycluster_params.get(cmd.recipe_key_raycluster_worker_node_num_cpus)
        worker_node_num_gpus = raycluster_params.get(cmd.recipe_key_raycluster_worker_node_num_gpus)
        head_node_cpu_mem_in_gbs = raycluster_params.get(cmd.recipe_key_raycluster_head_node_cpu_mem_in_gbs)
        worker_node_cpu_mem_in_gbs = raycluster_params.get(cmd.recipe_key_raycluster_worker_node_cpu_mem_in_gbs)
        num_worker_nodes = raycluster_params.get(cmd.recipe_key_raycluster_num_worker_nodes)
        recipe_node_pool_size = cmd.get_recipe_node_pool_size()
        if head_node_num_cpus != worker_node_num_cpus:
            cmd.log_validation_error(f"{cls.prefix} / head node and worker node must have the same number of CPUs")
        
        if head_node_num_gpus != worker_node_num_gpus:
            cmd.log_validation_error(f"{cls.prefix} / head node and worker node must have the same number of GPUs")

        if head_node_cpu_mem_in_gbs != worker_node_cpu_mem_in_gbs:
            cmd.log_validation_error(f"{cls.prefix} / head node and worker node must have same cpu memory")

        if (num_worker_nodes + 1 != recipe_node_pool_size):
            cmd.log_validation_error(f"{cls.prefix} / {cmd.recipe_key_recipe_node_pool_size} must be 1 + {cmd.recipe_key_raycluster_num_worker_nodes}")

    @classmethod
    def check_if_kuberay_is_installed(cls, cmd: Digest):
        """
        Checks if the Kuberay operator is installed in the cluster by examining
        the workspace information returned by ClusterInterface.get_workspace()
        """
        try:
            workspace = ClusterInterface.get_workspace()
            add_ons = workspace.get("add_ons", {})
            if "kuberay" not in add_ons:
                cmd.log_validation_error(f"{cls.prefix} / Kuberay operator is not installed into your Corrino cluster so RayCluster feature will not work")
        except Exception as e:
            cmd.log_validation_error(f"{cls.prefix} / Error checking if Kuberay is installed: {str(e)}")

validators = [
    SchemaValidator,
    JobModeValidator,
    ServiceModeValidator,
    ShapeValidator,
    DedicatedNodePoolValidator,
    SharedNodePoolValidator,
    ContainerValidator,
    ObjectStorageValidator,
    FileSystemValidator,
    RayClusterValidator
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
    #     boot_volume = self.cmd.get_recipe_boot_volume_size_in_gbs()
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



