import json
import logging

from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.control_plane.compute import ComputeInterface
from api.control_plane.model_garden import LLMMemoryCalculator, LLMGPUSelector
from api.models.models import LLMModel, InferenceEngine, GPUShape
from api.models.models import Precision, CheckpointFormat, GPUArch, LLMFamily, InterconnectType, DeploymentStrategy
from api.models.serializers import (
    LLMFamilySerializer, PrecisionSerializer, CheckpointFormatSerializer,
    GPUArchSerializer, InferenceEngineDatabaseSerializer, InterconnectTypeSerializer,
    GPUShapeDatabaseSerializer, LLMModelDatabaseSerializer
)
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils import performance

logger = logging.getLogger("drf")

# ----------------------------------------------------------------------------------------
# SERIALIZERS (for request/response validation)
# ----------------------------------------------------------------------------------------

class ComputeModelSizeSerializer(serializers.Serializer):
    """
    Serializer for compute model size request
    """
    model_id = serializers.IntegerField(help_text="ID of the LLM model")
    sequence_length = serializers.IntegerField(help_text="Number of tokens in a sequence at inference time")
    batch_size = serializers.IntegerField(help_text="Number of tokens in a batch at inference time")

    def validate_model_id(self, value):
        try:
            LLMModel.objects.get(id=value)
        except LLMModel.DoesNotExist:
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


class GPUSelectionSerializer(serializers.Serializer):
    """
    Serializer for GPU selection request
    """
    model_id = serializers.IntegerField(help_text="ID of the LLM model")
    gpu_shape_id = serializers.IntegerField(required=False, help_text="Optional: ID of specific GPU shape to filter by")
    sequence_length = serializers.IntegerField(default=2048, help_text="Number of tokens in a sequence at inference time")
    batch_size = serializers.IntegerField(default=8, help_text="Number of tokens in a batch at inference time")
    cost_priority = serializers.ChoiceField(
        choices=['cost', 'performance', 'balanced'], 
        default='balanced',
        help_text="Optimization priority for GPU selection"
    )
    max_nodes = serializers.IntegerField(default=4, help_text="Maximum number of nodes to consider")
    min_availability_score = serializers.FloatField(
        default=0.0,
        min_value=0.0,
        max_value=1.0,
        help_text="Minimum availability score required (0.0 to 1.0)"
    )

    def validate_model_id(self, value):
        try:
            LLMModel.objects.get(id=value)
        except LLMModel.DoesNotExist:
            raise serializers.ValidationError(f"LLM model with ID {value} does not exist.")
        return value

    def validate_gpu_shape_id(self, value):
        if value is not None:
            try:
                GPUShape.objects.get(id=value)
            except GPUShape.DoesNotExist:
                raise serializers.ValidationError(f"GPU shape with ID {value} does not exist.")
        return value

    def validate_sequence_length(self, value):
        if value <= 0:
            raise serializers.ValidationError("Sequence length must be positive.")
        return value

    def validate_batch_size(self, value):
        if value <= 0:
            raise serializers.ValidationError("Batch size must be positive.")
        return value

    def validate_max_nodes(self, value):
        if value <= 0 or value > 10:
            raise serializers.ValidationError("Max nodes must be between 1 and 10.")
        return value


# ----------------------------------------------------------------------------------------
# DEDICATED API VIEWSETS
# ----------------------------------------------------------------------------------------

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
                
                # Get the model
                model = LLMModel.objects.get(id=model_id)
                
                # Calculate memory requirements
                memory_breakdown = LLMMemoryCalculator.calculate_memory_requirements(model, sequence_length, batch_size)
                
                return Response({
                    'model_id': model_id,
                    'model_name': model.name,
                    'sequence_length': sequence_length,
                    'batch_size': batch_size,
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
                
            except LLMModel.DoesNotExist:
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


class GPUSelectionViewSet(viewsets.GenericViewSet):
    """
    ViewSet for GPU selection recommendations.
    
    This endpoint provides optimal GPU deployment configurations by:
    - Analyzing model memory requirements
    - Considering cost vs performance trade-offs
    - Recommending deployment strategies (TP/PP)
    - Factoring in hardware availability
    """
    serializer_class = GPUSelectionSerializer
    permission_classes = [IsAuthenticated]
    
    def create(self, request):
        """
        Get optimal GPU deployment configurations for a LLM model.
        Returns ranked list of viable deployment options with performance tiers, costs, and reasoning.
        """
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            try:
                model_id = serializer.validated_data['model_id']
                gpu_shape_id = serializer.validated_data.get('gpu_shape_id')
                sequence_length = serializer.validated_data['sequence_length']
                batch_size = serializer.validated_data['batch_size']
                cost_priority = serializer.validated_data['cost_priority']
                max_nodes = serializer.validated_data['max_nodes']
                min_availability_score = serializer.validated_data['min_availability_score']
                
                # Get the model
                model = LLMModel.objects.get(id=model_id)
                
                # Calculate memory requirements using the enhanced memory calculator
                memory_breakdown = LLMMemoryCalculator.calculate_memory_requirements(model, sequence_length, batch_size)
                
                # Filter GPU shapes if specific shape requested
                gpu_shapes = None
                exclude_shapes = []
                
                if gpu_shape_id:
                    try:
                        specific_shape = GPUShape.objects.get(id=gpu_shape_id)
                        gpu_shapes = [specific_shape]
                    except GPUShape.DoesNotExist:
                        return Response({
                            'error': f'GPU shape with ID {gpu_shape_id} does not exist.'
                        }, status=status.HTTP_404_NOT_FOUND)
                
                # Select GPU configurations
                selector = LLMGPUSelector(shapes=gpu_shapes)
                selection_result = selector.select_gpu_configurations(
                    total_memory_gb=memory_breakdown["total"],
                    cost_priority=cost_priority,
                    max_nodes=max_nodes,
                    exclude_shapes=exclude_shapes,
                    min_availability_score=min_availability_score
                )
                
                # Extract options and metadata from the result
                options = selection_result['options']
                excluded_shapes_info = selection_result['excluded_shapes']
                availability_summary = selection_result['availability_summary']
                
                # Format response data
                deployment_options = []
                for option_data, score in options:
                    deployment_options.append({
                        'gpu_shape': {
                            'id': option_data['shape'].id,
                            'name': option_data['shape'].name,
                            'gpu_vram_gb': option_data['shape'].gpu_vram_gb,
                            'gpus_per_node': option_data['shape'].gpus_per_node,
                            'total_gpu_memory_gb': option_data['shape'].total_gpu_memory_gb,
                            'per_gpu_memory_bandwidth_gbps': option_data['shape'].per_gpu_memory_bandwidth_gbps,
                            'per_gpu_compute_tflops_bf16': option_data['shape'].per_gpu_compute_tflops_bf16,
                            'interconnect_type': option_data['shape'].interconnect_type.code,
                            'has_nvlink': option_data['shape'].has_nvlink,
                            'supports_mig': option_data['shape'].supports_mig,
                            'performance_score': option_data['shape'].performance_score,
                            'estimated_cost_per_hour': option_data['shape'].estimated_cost_per_hour,
                            'memory_per_dollar_hour': option_data['shape'].memory_per_dollar_hour
                        },
                        'deployment_config': {
                            'strategy': option_data['strategy'],
                            'tensor_parallel_size': option_data['tensor_parallel_size'],
                            'pipeline_parallel_size': option_data['pipeline_parallel_size'],
                            'nodes_required': option_data['nodes_required'],
                            'memory_utilization': round(option_data['memory_utilization'], 3),
                            'estimated_cost_per_hour': round(option_data['estimated_cost_per_hour'], 2),
                            'performance_tier': option_data['performance_tier'],
                            'reasoning': option_data['reasoning']
                        },
                        'availability_info': {
                            'reasoning': option_data.get('availability_reasoning', 'No availability info'),
                            'capacity_status': option_data.get('capacity_status', 'unknown'),
                            'quota_status': option_data.get('quota_status', 'unknown')
                        },
                        'selection_score': round(score, 3)
                    })
                
                return Response({
                    'model': {
                        'id': model.id,
                        'name': model.name,
                        'num_param_in_billions': model.num_param_in_billions,
                        'family': model.family.name,
                        'precision': model.precision.code
                    },
                    'workload_config': {
                        'sequence_length': sequence_length,
                        'batch_size': batch_size,
                        'cost_priority': cost_priority,
                        'max_nodes': max_nodes,
                        'min_availability_score': min_availability_score
                    },
                    'memory_requirements': {
                        key: round(value, 2) for key, value in memory_breakdown.items()
                    },
                    'deployment_options': deployment_options,
                    'total_options_found': len(deployment_options),
                    'excluded_shapes': excluded_shapes_info,
                    'availability_summary': availability_summary
                }, status=status.HTTP_200_OK)
                
            except LLMModel.DoesNotExist:
                return Response({
                    'error': f'LLM model with ID {model_id} does not exist.'
                }, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                logger.error(f"Error in GPU selection: {e}")
                return Response({
                    'error': f'Error in GPU selection: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ----------------------------------------------------------------------------------------
# DATABASE VIEWSETS (ModelSerializers imported from api.models.serializers)
# ----------------------------------------------------------------------------------------

class InferenceEngineDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting InferenceEngine data.
    """
    queryset = InferenceEngine.objects.all()
    serializer_class = InferenceEngineDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='InferenceEngineDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

class GPUShapeDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting GPUShape data.
    """
    queryset = GPUShape.objects.all()
    serializer_class = GPUShapeDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='GPUShapeDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

class GenAIModelDatabaseViewSet(viewsets.ModelViewSet):
    """
    A ViewSet for listing, retrieving, creating, updating, and deleting LLMModel data.
    """
    queryset = LLMModel.objects.all()
    serializer_class = LLMModelDatabaseSerializer
    permission_classes = [IsAuthenticated]

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @performance(label='GenAIModelDatabaseViewSet', log_info=True, emit_metric=True)
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)



