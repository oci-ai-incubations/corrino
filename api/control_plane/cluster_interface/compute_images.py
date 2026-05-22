# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Compute-image selection for OKE node pools.

When Corrino provisions a node pool, it needs to know which compute image
to attach for a given shape. OCI exposes a 1-to-many ``shape → images``
relationship, and the cluster's current Kubernetes version also constrains
the choice. Picking the right image is therefore:

  1. Fetch the OKE-supported image list for the cluster (an expensive call).
  2. Walk every image and cross-reference with the
     ``ImageShapeCompatibilityEntry`` API to map shape → [images].
  3. For a requested shape, find the image whose source name matches the
     cluster's current Kubernetes version (``OKE-<version>``), falling back
     to the first compatible image otherwise.

The full shape→image map is **memoized** on the class — the build runs
once per process. A second cached method handles the rare case where a
shape was added after the map was first built; it asks OCI specifically
about that shape and adds it to the existing map.

:meth:`ComputeImageSelector.parse_oke_version_from_image_name` exists as
a small utility (string regex) used both inside this module and exposed
publicly for image-introspection callers.
"""

import re

from api.exceptions import OCINotFoundError, RecipeError
from api.sdk.k8s_dao import KubernetesDao
from api.sdk.oci_dao import OciComputeDao, OciContainerEngineDao
from project import settings


class ComputeImageSelector:
    """Selects compute images for OKE node pools, with a per-process cache."""

    # Lazy-built map of ``shape_name → [NodeSourceViaImageOption]``.
    # Populated on first call to :meth:`select_oke_compatible_image_map`.
    compatible_image_map = None

    @classmethod
    def parse_oke_version_from_image_name(cls, image_name):
        """Parse the OKE version (``vX.Y.Z``) from an image source name.

        Examples:
            ``Oracle-Linux-8.10-Gen2-GPU-2025.02.28-0-OKE-1.32.1-760`` → ``v1.32.1``
            ``Oracle-Linux-7.9-2025.04.16-0``                          → ``None``
        """
        match = re.search(r"(?<=OKE-)\d+\.\d+\.\d+", image_name)
        return f"v{match.group(0)}" if match else None

    @classmethod
    def select_node_image(cls, shape_name):
        """Return the best image for a shape, plus the kubernetes version.

        Returns: ``(NodeSourceViaImageOption, kubernetes_version: str)``.

        First consults the pre-built shape-image map; if the shape isn't
        there, makes a targeted OCI lookup for it. Raises ``RecipeError``
        if no compatible image exists.
        """
        # List[NodeSourceViaImageOption]
        compatible_images = cls.select_oke_compatible_image_map().get(shape_name)
        if compatible_images is None:
            # The compatible_image_map is built once per process; if the
            # requested shape was added later (or just isn't in our map),
            # do a targeted lookup before giving up.
            compatible_images = cls.select_shape_compatible_image_map(shape_name).get(shape_name)
            if compatible_images is None:
                raise RecipeError(f"no compatible images found for shape name / {shape_name}")

        kubernetes_version = KubernetesDao.get_kubernetes_version()
        kubernetes_version_pattern = f"OKE-{kubernetes_version[1:]}"
        # Prefer the image that matches the cluster's current k8s version.
        for source in compatible_images:
            if kubernetes_version_pattern in source.source_name:
                return source, kubernetes_version
        # Otherwise pick the first compatible image (already sorted by OS/date/OKE).
        source = compatible_images[0]
        k8s_version_from_image_name = cls.parse_oke_version_from_image_name(source.source_name)
        if k8s_version_from_image_name:
            kubernetes_version = k8s_version_from_image_name
        return compatible_images[0], kubernetes_version

    @classmethod
    def select_shape_compatible_image_map(cls, shape_name):
        """Targeted single-shape image lookup, used when the full map has gaps.

        Runs when ``select_node_image`` finds no entries for ``shape_name``
        in the cached map (e.g. shape added after the map was first built).
        Updates the map in place and returns it. If the result is still
        empty for the shape, ``select_node_image`` will raise.
        """
        options = OciContainerEngineDao.get_oke_node_pool_options(settings.OKE_CLUSTER_ID)
        for source in options.sources:
            # This returns a service error when shape is invalid.
            try:
                _ = OciComputeDao.get_image_shape_compatibility_entry(image_id=source.image_id, shape_name=shape_name)
            except OCINotFoundError:
                continue
            if "OKE" in source.source_name:
                shape_image_list = cls.compatible_image_map.get(shape_name)
                if shape_image_list is None:
                    cls.compatible_image_map[shape_name] = []
                cls.compatible_image_map[shape_name].append(source)

        return cls.compatible_image_map

    # TODO: This should be moved to run when blueprints starts.
    @classmethod
    def select_oke_compatible_image_map(cls):
        """Lazily build (and memoize) the ``shape → [images]`` map.

        This is a VERY expensive assembly — every OKE-supported source image
        is cross-referenced against every shape via OCI. We do it once per
        process and reuse the result across deployments.
        """
        if cls.compatible_image_map is not None:
            return cls.compatible_image_map

        cls.compatible_image_map = dict()
        options = OciContainerEngineDao.get_oke_node_pool_options(settings.OKE_CLUSTER_ID)
        for source in options.sources:
            image_id = source.image_id
            source_name = source.source_name
            # This corrects a bug where node pools were being created from
            # older node images instead of the current one being used by the
            # cluster itself.
            if "OKE" in source_name:
                entries = OciComputeDao.get_image_shape_compatibility_entries(image_id=image_id)
                for entry in entries:
                    shape_name = entry.shape

                    shape_image_list = cls.compatible_image_map.get(shape_name)
                    if shape_image_list is None:
                        shape_image_list = []
                        cls.compatible_image_map[shape_name] = shape_image_list

                    shape_image_list.append(source)

        return cls.compatible_image_map
