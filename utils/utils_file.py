# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import os

logger = logging.getLogger("corrino")


class FileUtil:
    config_root_dir = "logic/json"
    cached_filepaths = None

    @classmethod
    def get_config_filepath(cls, file_name):
        cls.cached_filepaths = cls._get_cached_filepaths(cls.config_root_dir, cls.cached_filepaths)
        filepath = cls.cached_filepaths.get(file_name)
        return filepath

    @classmethod
    def get_config_filepath_contents(cls, file_name):
        filepath = cls.get_config_filepath(file_name)
        return cls.read_contents(filepath)

    @classmethod
    def get_matching_config_filepaths(cls, match_term):
        """ """

        filepaths = dict()
        cls.cached_filepaths = cls._get_cached_filepaths(cls.config_root_dir, cls.cached_filepaths)
        for filename, filepath in cls.cached_filepaths.items():
            if match_term in filepath:
                filepaths[filename] = filepath

        return filepaths

    @classmethod
    def _get_cached_filepaths(cls, root_dir, file_dict):
        """
        reads the entire subdirectory file contents and caches them.
        TODO: you will need add invalidation or disable caching if files are expected to appear at runtime.
        """

        if file_dict is None:
            file_dict = dict()
            for dir_, _, files in os.walk(root_dir):
                for file_name in files:
                    # rel_dir = os.path.relpath(dir_, root_dir)
                    # rel_file = os.path.join(rel_dir, file_name)
                    file_dict[file_name] = f"{dir_}/{file_name}"

        return file_dict

    @classmethod
    def list_files_in_directory(cls, root_dir, include_full_path=False, exclude_hidden_files=True):
        """ """

        file_list = list()
        for dir_, _, files in os.walk(root_dir):
            for file_name in files:
                # rel_dir = os.path.relpath(dir_, root_dir)
                # rel_file = os.path.join(rel_dir, file_name)

                if exclude_hidden_files and file_name.startswith("."):
                    continue

                if include_full_path:
                    file_list.append(f"{dir_}/{file_name}")
                else:
                    file_list.append(file_name)

        return file_list

    @classmethod
    def read_contents(cls, filepath):
        with open(filepath) as f:
            text = f.read()
            return text
