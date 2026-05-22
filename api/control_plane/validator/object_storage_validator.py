# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest
from api.sdk.oci_dao import OciObjectStorageDao
from api.sdk.rest_dao import ObjectStorageParRestAPIDao

logger = logging.getLogger("control")


class ObjectStorageValidator:
    prefix = "Object Storage Validator"

    @classmethod
    def validate(cls, cmd: Digest):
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
                msg = (
                    f"{cls.prefix} / bucket does not exist, is inaccessible, or PAR is missing "
                    f"'list' permissions / {par_url}"
                )
                cmd.log_validation_error(msg)

            if is_empty:
                msg = f"{cls.prefix} / bucket is accessible but appears to be empty / {par_url}"
                cmd.log_validation_error(msg)

    @classmethod
    def check_output_object_storage_declaration(cls, cmd: Digest, declaration: dict):
        cls.check_common_object_storage_declaration(cmd=cmd, declaration=declaration)

    @classmethod
    def check_common_object_storage_declaration(cls, cmd: Digest, declaration: dict):
        bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
        if bucket_name is not None:
            bucket = OciObjectStorageDao.get_bucket_info(bucket_name=bucket_name)
            cls.check_object_storage_bucket_is_accessible(cmd=cmd, declaration=declaration, bucket=bucket)
            cls.check_object_storage_pvc_size_sufficiency(cmd=cmd, declaration=declaration, bucket=bucket)
            cls.check_object_storage_mount_location_format(cmd=cmd, declaration=declaration)
            cls.check_object_storage_volume_size(cmd=cmd, declaration=declaration)
            return

    @classmethod
    def check_object_storage_bucket_is_accessible(cls, cmd: Digest, declaration, bucket):
        if bucket is None:
            bucket_name = cmd.get_recipe_object_storage_bucket_name(declaration)
            cmd.log_validation_error(f"{cls.prefix} / bucket is inaccessible or does not exist / {bucket_name}")

    @classmethod
    def check_object_storage_mount_location_format(cls, cmd: Digest, declaration: dict):
        mount_location = cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
        if not mount_location.startswith("/"):
            cmd.log_validation_error(f"{cls.prefix} / Mount location must start with '/' character / {mount_location}")

    @classmethod
    def check_object_storage_volume_size(cls, cmd: Digest, declaration: dict):
        volume_size = cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)

        if volume_size is None:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size is required")

        if not isinstance(volume_size, int):
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be an integer")

        if volume_size == 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size cannot be zero")

        if volume_size < 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be a positive integer")

    @classmethod
    def check_object_storage_pvc_size_sufficiency(cls, cmd: Digest, declaration: dict, bucket):
        if bucket is None:
            return

        volume_size = cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)
        approx_size = bucket.approximate_size

        if approx_size is None:
            return

        elif approx_size > volume_size:
            cmd.log_validation_error(
                f"{cls.prefix} / Bucket approx size > volume size / {bucket.name} / {approx_size} / {volume_size}"
            )

    @classmethod
    def check_combined_object_storage_mount_location_overlaps(cls, cmd: Digest, declarations):
        mount_paths = {}

        for declaration in declarations:
            mount_location = cmd.get_recipe_object_storage_mount_location(declaration)
            colliding_declaration = mount_paths.get(mount_location)
            if colliding_declaration is not None:
                cmd.log_validation_error(
                    f"{cls.prefix} / Object storage mount location is not unique / {mount_location}"
                )

            mount_paths[mount_location] = declaration
