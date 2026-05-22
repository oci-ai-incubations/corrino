# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

import requests

from utils import JsonUtil

logger = logging.getLogger("sdk")


# ----------------------------------------------------------------------------
# Requests Helpers
# ----------------------------------------------------------------------------

requests_adapter = None


def get_adapter():
    global requests_adapter
    if requests_adapter is None:
        requests_adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=200)

    return requests_adapter


def get_session():
    session = requests.Session()
    adapter = get_adapter()
    session.mount("https://", adapter)
    return session


# ----------------------------------------------------------------------------
# OCI Object Storage REST API
# ----------------------------------------------------------------------------


class ObjectStorageParRestAPIDao:
    @classmethod
    def is_bucket_usable(cls, par_url) -> tuple:
        """
        Use pre-authenticated-request to see if we can access the bucket.
        Optionally, check to see that the bucket is non-empty

        Returns a tuple (is_accessible, is_empty)
        """

        is_accessible = True
        is_empty = None

        try:
            bucket_contents = cls.get_object_list(par_url=par_url)
            is_empty = len(bucket_contents) == 0

        except Exception as error:
            logger.warning(f"bucket usability test / {par_url} / {str(error)}")
            is_accessible = False

        return is_accessible, is_empty

    @classmethod
    def get_object_list(cls, par_url):
        """
        Use pre-authenticated-request for bucket to list the objects in the bucket.
        Note that PAR must have permissions to list bucket for this to work.
        """

        session = get_session()

        try:
            http_headers = {"Content-type": "application/json"}
            get_response = session.get(par_url, headers=http_headers)
            if get_response.status_code not in [200, 202]:
                raise RuntimeError(f"POST Error / {get_response.status_code} / {get_response.text}")

            data = JsonUtil.loads_if_json(get_response.text)
            if data:
                return data.get("objects")

        finally:
            session.close()

    @classmethod
    def download_object_to_dest_dir(cls, par_url, object_name, dest_dir):
        """
        Use pre-authenticated-request for bucket to download one named object.
        Note that PAR is combined with the object name to create the new URL
        """

        session = get_session()

        try:
            cls.download_object(par_url=par_url, object_name=object_name, session=session, dest_dir=dest_dir)

        finally:
            session.close()

    @classmethod
    def download_objects_to_dest_dir(cls, par_url, dest_dir):
        """
        Download all bucket contents to dest directory.
        """

        session = get_session()

        try:
            object_list = cls.get_object_list(par_url=par_url)
            for object_desc in object_list:
                object_name = object_desc["name"]
                cls.download_object(par_url=par_url, object_name=object_name, session=session, dest_dir=dest_dir)

        finally:
            session.close()

    @classmethod
    def download_object(cls, par_url, object_name, dest_dir, session):
        object_url = f"{par_url}{object_name}"
        filepath = f"{dest_dir}/{object_name}"
        logger.debug(f"downloading: {filepath}")

        with session.get(object_url, stream=True) as r:
            r.raise_for_status()
            with open(filepath, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    # If you have chunk encoded response uncomment if
                    # and set chunk_size parameter to None.
                    f.write(chunk)
