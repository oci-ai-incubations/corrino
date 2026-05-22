# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest
from api.sdk.oci_dao import OciFileStorageDao

logger = logging.getLogger("control")


class FileSystemValidator:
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
            cmd.log_validation_error(
                f"{cls.prefix} / OCID of file system to mount required / ex: 'ocid1.filesystem.oc1.iad.aaaaa___aaa'"
            )
        fs_info = OciFileStorageDao.get_file_system(fs_id)
        if fs_info is None:
            cmd.log_validation_error(f"{cls.prefix} / File system does not exist, or is inaccessible / {fs_id}")
        return

    @classmethod
    def check_mount_target_is_accessible(cls, cmd: Digest, declaration: dict):
        mt_id = cmd.get_recipe_mount_target_ocid(object_storage_decl=declaration)
        if mt_id is None:
            cmd.log_validation_error(
                f"{cls.prefix} / OCID of mount target required / ex: 'ocid1.mounttarget.oc1.iad.aaaaa___aaa'"
            )
        mt_info = OciFileStorageDao.get_mount_target(mt_id)
        if mt_info is None:
            cmd.log_validation_error(f"{cls.prefix} / Mount target does not exist, or is inaccessible / {mt_id}")
        return

    @classmethod
    def check_file_system_mount_location_format(cls, cmd: Digest, declaration: dict):
        mount_location = cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
        if not mount_location.startswith("/"):
            cmd.log_validation_error(f"{cls.prefix} / Mount location must start with '/' character / {mount_location}")

    @classmethod
    def check_file_system_volume_size(cls, cmd: Digest, declaration: dict):
        volume_size = cmd.get_recipe_object_storage_volume_size(object_storage_decl=declaration)

        if volume_size is None:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size is required")
            return

        if not isinstance(volume_size, int):
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be an integer")
            return

        if volume_size == 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size cannot be zero")
            return

        if volume_size < 0:
            cmd.log_validation_error(f"{cls.prefix} / Object storage volume size must be a positive integer")
