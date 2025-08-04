# api/models/serializers.py
from rest_framework import serializers
from .models import DeploymentOption, GPUShape, LLMModel, DeploymentStrategy


class DeploymentOptionSerializer(serializers.ModelSerializer):
    """
    Serializer for DeploymentOption model.
    
    Handles conversion from the GPU selector's computed data to Django model instances.
    This is the Django/DRF standard way to handle data transformation and validation.
    """
    
    # Accept strategy as string (from GPU selector logic)
    strategy = serializers.CharField()
    
    class Meta:
        model = DeploymentOption
        fields = [
            'shape', 'strategy', 'tensor_parallel_size', 
            'pipeline_parallel_size', 'memory_utilization',
            'estimated_cost_per_hour', 'performance_tier',
            'reasoning', 'nodes_required', 'model'
        ]
        extra_kwargs = {
            'model': {'required': False},  # Optional LLM model association
        }
    
    def validate_strategy(self, value):
        """
        Convert strategy string to DeploymentStrategy instance.
        Creates the strategy if it doesn't exist.
        """
        try:
            return DeploymentStrategy.objects.get(code=value)
        except DeploymentStrategy.DoesNotExist:
            # Create the strategy if it doesn't exist
            return DeploymentStrategy.objects.create(
                code=value,
                description=f"Auto-generated strategy: {value}"
            )
    
    def validate_performance_tier(self, value):
        """Validate performance tier choices"""
        valid_choices = ['premium', 'high', 'good', 'basic']
        if value not in valid_choices:
            raise serializers.ValidationError(
                f"Invalid performance tier: {value}. Must be one of {valid_choices}"
            )
        return value
    
    def validate(self, data):
        """Cross-field validation"""
        # Ensure memory utilization is reasonable
        if data.get('memory_utilization', 0) > 1.0:
            raise serializers.ValidationError(
                "Memory utilization cannot exceed 100%"
            )
        
        # Ensure cost is positive
        if data.get('estimated_cost_per_hour', 0) <= 0:
            raise serializers.ValidationError(
                "Estimated cost per hour must be positive"
            )
        
        return data


class DeploymentOptionListSerializer(serializers.ListSerializer):
    """
    Custom list serializer for bulk operations if needed.
    """
    
    def create(self, validated_data):
        """Bulk create deployment options"""
        return DeploymentOption.objects.bulk_create([
            DeploymentOption(**item) for item in validated_data
        ])


# Set the custom list serializer as the default for bulk operations
DeploymentOptionSerializer.Meta.list_serializer_class = DeploymentOptionListSerializer