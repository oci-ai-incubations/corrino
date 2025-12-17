import json
import logging
import os
import shutil
import tempfile

from django.http import StreamingHttpResponse
from django.conf import settings

from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework import serializers

from utils import performance

from drf_spectacular.utils import (
    extend_schema,
    OpenApiResponse,
)

from huggingface_hub import snapshot_download
from oci.object_storage import UploadManager

from api.sdk.oci_client import get_object_storage_client


logger = logging.getLogger("corrino")


class MgModelTransferRequestSerializer(serializers.Serializer):
    """Serializer for model transfer request"""
    hf_model_id = serializers.CharField()
    hf_token = serializers.CharField()
    bucket_name = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


class MgModelTransferViewSet(ViewSet):
    """
    Streaming endpoint to transfer a Hugging Face model into an OCI Object Storage bucket.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="mg_model_transfer_create",
        summary="Transfer Hugging Face model to OCI Object Storage",
        description="Download a model from Hugging Face and upload it to OCI Object Storage",
        request=MgModelTransferRequestSerializer,
        responses={
            200: OpenApiResponse(
                description="Model being imported",
            ),
            400: OpenApiResponse(description="Bad request-missing required fields"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["Model Transfer"]
    )
    @performance(label="MgModelTransferViewSet.create", log_info=True, emit_metric=True)
    def create(self, request):
        serializer = MgModelTransferRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            def error_stream():
                event = {
                    "type": "error",
                    "message": "Invalid request data",
                    "errors": serializer.errors,
                }
                yield json.dumps(event) + "\n"

            return StreamingHttpResponse(
                error_stream(),
                content_type="application/json",
                status=status.HTTP_400_BAD_REQUEST,
            )

        hf_model_id = serializer.validated_data["hf_model_id"]
        hf_token = serializer.validated_data["hf_token"]
        bucket_name = serializer.validated_data["bucket_name"]

        def event_stream():
            base_dir = os.getenv("HF_HOME", tempfile.gettempdir())
            temp_dir = tempfile.mkdtemp(prefix="hf_model_", dir=base_dir)
            try:
                os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "1")
                os.environ["HF_TOKEN"] = hf_token

                start_msg = f"Starting transfer for {hf_model_id}"
                logger.info(start_msg)
                yield json.dumps({"type": "log", "message": start_msg}) + "\n"

                download_msg = f"Downloading model {hf_model_id}"
                logger.info(download_msg)
                yield json.dumps({"type": "log", "message": download_msg}) + "\n"

                local_model_dir = snapshot_download(
                    repo_id=hf_model_id,
                    token=hf_token,
                    local_dir=os.path.join(temp_dir, hf_model_id.replace("/", "_")),
                    local_dir_use_symlinks=False,
                )

                downloaded_msg = f"Downloaded to {local_model_dir}"
                logger.info(downloaded_msg)
                yield json.dumps({"type": "log", "message": downloaded_msg}) + "\n"

                object_storage_client = get_object_storage_client()
                namespace = settings.TENANCY_NAMESPACE

                upload_manager = UploadManager(
                    object_storage_client,
                    allow_parallel_uploads=True,
                    parallel_process_count=4,
                    part_size=1024 * 1024 * 1024,
                )

                files = []
                for root, _, filenames in os.walk(local_model_dir):
                    for fname in filenames:
                        files.append(os.path.join(root, fname))

                total_files = len(files)
                total_size_mb = 0.0

                for idx, file_path in enumerate(files, start=1):
                    rel_path = os.path.relpath(file_path, local_model_dir)
                    object_name = f"{hf_model_id}/{rel_path}".replace("\\", "/")

                    size_mb = os.path.getsize(file_path) / (1024 * 1024)
                    total_size_mb += size_mb

                    msg = (
                        f"Uploading {rel_path} ({size_mb:.2f} MB) -> {object_name} "
                        f"[{idx}/{total_files}]"
                    )
                    logger.info(msg)
                    yield json.dumps(
                        {
                            "type": "log",
                            "message": msg,
                            "file_index": idx,
                            "file_count": total_files,
                            "bytes_mb": round(size_mb, 2),
                        }
                    ) + "\n"

                    upload_manager.upload_file(
                        namespace_name=namespace,
                        bucket_name=bucket_name,
                        object_name=object_name,
                        file_path=file_path,
                    )

                    yield json.dumps(
                        {
                            "type": "file_done",
                            "file_index": idx,
                            "file_count": total_files,
                            "path": rel_path,
                        }
                    ) + "\n"

                summary = (
                    f"Upload complete: {total_files} files, {total_size_mb:.2f} MB total"
                )
                logger.info(summary)
                yield json.dumps({"type": "log", "message": summary}) + "\n"
                yield json.dumps({"type": "done"}) + "\n"

            except Exception as exc:
                logger.exception("Model transfer failed")
                yield json.dumps(
                    {"type": "error", "message": str(exc)}
                ) + "\n"

            finally:
                try:
                    shutil.rmtree(temp_dir)
                except Exception:
                    logger.warning(
                        "Failed to clean temp_dir %s", temp_dir, exc_info=True
                    )

        return StreamingHttpResponse(
            event_stream(),
            content_type="application/json",
            status=status.HTTP_200_OK,
        )


