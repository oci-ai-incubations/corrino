import logging
import json
from django.core.management.base import BaseCommand
from django.db import transaction
from api.models.gen_ai_model import GenAIModel, Precision, ModelFamily

logger = logging.getLogger("corrino")


class Command(BaseCommand):
    help = "Seeds the database with initial data if it's empty"

    def handle(self, *args, **options):
        logger.info("Seeding database with initial data")
        
        try:
            with transaction.atomic():
                self.populate_precisions()
                self.populate_model_families()
                self.populate_genai_models()

            self.stdout.write(
                self.style.SUCCESS('Successfully populated Model Garden data')
            )
        except Exception as e:
            logger.error(f"Error populating Model Garden data: {e}")
            self.stdout.write(
                self.style.ERROR(f'Failed to populate data: {e}')
            )

    def populate_precisions(self):
        """Populate Precision model with data from precision_data.json"""
        with open('api/models/seed_data/precision_data.json', 'r') as f:
            precisions = json.load(f)
        for precision_data in precisions:
            Precision.objects.get_or_create(**precision_data)
        logger.info(f"Populated {len(precisions)} precision records")

    def populate_model_families(self):
        """Populate ModelFamily model with data from model_family_data.json"""
        with open('api/models/seed_data/model_family_data.json', 'r') as f:
            families = json.load(f)
        for family_name in families:
            ModelFamily.objects.get_or_create(name=family_name)
        logger.info(f"Populated {len(families)} model family records")

    def populate_genai_models(self):
        """Populate GenAIModel with data from gen_ai_models_data.json"""
        with open('api/models/seed_data/gen_ai_models_data.json', 'r') as f:
            gen_ai_models = json.load(f)
        
        for gen_ai_model_data in gen_ai_models:
            # Convert string references to actual model instances
            family_name = gen_ai_model_data.pop('family')
            precision_code = gen_ai_model_data.pop('precision')
            
            # Get the foreign key objects
            family = ModelFamily.objects.get(name=family_name)
            precision = Precision.objects.get(code=precision_code)
            
            # Create the GenAI model with proper foreign key relationships
            GenAIModel.objects.get_or_create(
                name=gen_ai_model_data['name'],
                defaults={
                    **gen_ai_model_data,
                    'family': family,
                    'precision': precision
                }
            )
        logger.info(f"Populated {len(gen_ai_models)} GenAI model records")

