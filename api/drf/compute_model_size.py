import logging
from rest_framework import serializers
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.models.gen_ai_model import GenAIModel
from api.control_plane.genai_model_mem_calc import GenAIModelMemoryCalculator

logger = logging.getLogger("drf")


class ComputeModelSizeSerializer(serializers.Serializer):
    """
    Serializer for compute model size request
    """
    model_id = serializers.IntegerField(help_text="ID of the LLM model")
    sequence_length = serializers.IntegerField(
        help_text="Tokens per sequence at inference time (max tokens in any single sequence)"
    )
    batch_size = serializers.IntegerField(
        help_text="Number of sequences processed concurrently (effective batch size)"
    )
    kv_bytes_per_element = serializers.IntegerField(
        required=False,
        default=1,
        help_text="Bytes per element for KV cache runtime dtype (e.g., 2 for fp16/bf16, 1 for int8, 4 for fp32). Defaults to 1."
    )

    def validate_model_id(self, value):
        try:
            GenAIModel.objects.get(id=value)
        except GenAIModel.DoesNotExist:
            raise serializers.ValidationError(f"LLM model with ID {value} does not exist.")
        return value

    def validate_sequence_length(self, value):
        if value <= 0:
            raise serializers.ValidationError("Sequence length must be positive.")
        return value

    def validate_batch_size(self, value):
        if value <= 0:
            raise serializers.ValidationError("Batch size must be positive.")
        return value

    def validate_kv_bytes_per_element(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("kv_bytes_per_element must be positive.")
        return value

class ComputeModelSizeViewSet(viewsets.GenericViewSet):
    """
    ViewSet for computing LLM model memory requirements.
    
    This endpoint calculates memory requirements for LLM models based on:
    - Model architecture parameters
    - Sequence length for inference
    - Batch size for processing
    """
    serializer_class = ComputeModelSizeSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request):
        """
        Compute the memory requirements for a LLM model given sequence length and batch size.
        """
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            try:
                model_id = serializer.validated_data['model_id']
                sequence_length = serializer.validated_data['sequence_length']
                batch_size = serializer.validated_data['batch_size']
                kv_bytes_per_element = serializer.validated_data['kv_bytes_per_element']

                # Get the model
                model = GenAIModel.objects.get(id=model_id)

                # Calculate memory requirements
                memory_breakdown = GenAIModelMemoryCalculator.calculate_memory_requirements(
                    model=model,
                    sequence_length=sequence_length,
                    batch_size=batch_size,
                    kv_bytes_per_element=kv_bytes_per_element,
                )

                return Response({
                    'model_id': model_id,
                    'model_name': model.name,
                    'sequence_length': sequence_length,
                    'batch_size': batch_size,
                    'kv_bytes_per_element': kv_bytes_per_element,
                    'model_size_gb': round(memory_breakdown['total'], 2),
                    'memory_breakdown': {
                        'model_weights': round(memory_breakdown['model_weights'], 2),
                        'kv_cache': round(memory_breakdown['kv_cache'], 2),
                        'activations': round(memory_breakdown['activations'], 2),
                        'framework_overhead': round(memory_breakdown['framework_overhead'], 2),
                        'subtotal': round(memory_breakdown['subtotal'], 2),
                        'safety_margin': round(memory_breakdown['safety_margin'], 2),
                        'total': round(memory_breakdown['total'], 2)
                    }
                }, status=status.HTTP_200_OK)

            except GenAIModel.DoesNotExist:
                return Response({
                    'error': f'LLM model with ID {model_id} does not exist.'
                }, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                logger.error(f"Error computing model size: {e}")
                return Response({
                    'error': f'Error computing model size: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

