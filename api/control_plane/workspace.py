from cachetools import TTLCache
from api.control_plane.digest import Digest
from api.sdk.k8s_dao import KubernetesDao
from project import settings
import logging

logger = logging.getLogger("control")

class WorkspaceInterface(object):
    """
    This class is responsible for managing workspace-related operations and information.
    """

    cache = TTLCache(maxsize=1, ttl=60)

    @classmethod
    def get_workspace(cls):
        """
        Gets information about the workspace including environment, system resources,
        add-ons, and recipes.
        
        Returns:
            dict: A dictionary containing workspace information
        """
        # Check cache first
        workspace = cls.cache.get('workspace')
        if workspace:
            return workspace
        
        # Initialize workspace structure
        recipes = {}
        add_ons = {}
        system = {}
        env = cls.get_environment_info()
        
        workspace = {
            "env": env,
            "system": system,
            "add_ons": add_ons,
            "recipes": recipes
        }
        
        # Process resources
        cls.process_ingress_resources(workspace)
        cls.process_service_resources(workspace)
        
        # Cache the result
        cls.cache['workspace'] = workspace
        return workspace

    @classmethod
    def get_environment_info(cls):
        """Returns environment information for the workspace."""
        return {
            "tenancy_id": settings.TENANCY_ID,
            "compartment_id": settings.COMPARTMENT_ID,
            "oke_cluster_id": settings.OKE_CLUSTER_ID,
            "corrino_version": settings.CORRINO_VERSION,
            "kubernetes_version": KubernetesDao.get_kubernetes_version(),
            "terraform_timestamp": settings.TERRAFORM_TIMESTAMP,
            "endpoint_base": settings.PUBLIC_ENDPOINT_BASE,
            "region": settings.REGION_NAME,
        }

    @classmethod
    def process_ingress_resources(cls, workspace):
        """
        Processes Kubernetes ingress resources and adds them to the workspace.
        
        Args:
            workspace (dict): The workspace dictionary to update
        """
        system = workspace["system"]
        add_ons = workspace["add_ons"]
        recipes = workspace["recipes"]
        
        # Define categorization rules for ingress resources
        ingress_categories = [
            {
                'keyword': 'corrino', 
                'target_dict': system, 
                'name_transform': lambda n: n.removesuffix('-ingress')
            },
            {
                'keyword': 'prometheus', 
                'target_dict': add_ons, 
                'name_transform': lambda n: n.removesuffix('-ingress')
            },
            {
                'keyword': 'mlflow', 
                'target_dict': add_ons, 
                'name_transform': lambda n: n.removesuffix('-ingress')
            },
            {
                'keyword': 'grafana', 
                'target_dict': add_ons, 
                'name_transform': lambda n: n.removesuffix('-ingress'),
                'extra_fields': {'username': 'admin', 'token': settings.ADDON_GRAFANA_TOKEN}
            },
            {
                'keyword': 'recipe', 
                'target_dict': recipes, 
                'name_transform': lambda n: n.removeprefix('recipe-').removesuffix('-ingress'),
                'add_labels': True
            }
        ]
        
        for ingress in KubernetesDao.get_ingress_list_all():
            # Extract metadata
            metadata = ingress.metadata
            labels = metadata.labels
            name = metadata.name
            spec = ingress.spec
            
            # Check for valid TLS configuration
            tls_list = spec.tls
            if tls_list is None:
                continue
                
            tls_entry = tls_list[0]
            if tls_entry is None or tls_entry.hosts is None:
                continue
            
            first_host = tls_entry.hosts[0]
            if first_host is None:
                continue
                
            # Create base entry
            entry = {
                'type': 'Ingress',
                'name': name,
                'public_endpoint': first_host
            }
            
            # Find matching category
            for config in ingress_categories:
                if config['keyword'] in name:
                    # Get the short name using the transform function
                    short_name = config['name_transform'](name)
                    
                    # Add extra fields if specified
                    if 'extra_fields' in config:
                        entry.update(config['extra_fields'])
                    
                    # Add to appropriate category dict
                    config['target_dict'][short_name] = entry
                    
                    # Special handling for recipes - add labels
                    if config.get('add_labels', False):
                        cls.add_corrino_labels(labels, entry)
                    
                    break

    @classmethod
    def process_service_resources(cls, workspace):
        """
        Processes Kubernetes service resources and adds them to the workspace.
        
        Args:
            workspace (dict): The workspace dictionary to update
        """
        system = workspace["system"]
        add_ons = workspace["add_ons"]
        recipes = workspace["recipes"]
        
        keda_add_on_list = {}
        
        # Define categorization configurations
        load_balancer_categories = [
            {
                'keyword': 'ingress-nginx-controller',
                'target_dict': system,
                'name_transform': lambda n: n  # Keep original name
            },
            {
                'keyword': 'recipe',
                'target_dict': recipes,
                'name_transform': lambda n: n.removeprefix('recipe-')
            }
        ]
        
        cluster_ip_categories = [
            {
                'keyword': 'kuberay',
                'target_dict': add_ons,
                'key': 'kuberay'  # Use static key
            },
            {
                'keyword': 'keda',
                'target_dict': keda_add_on_list,
                'key': lambda n: n  # Use service name as key
            }
        ]
        
        def process_load_balancer(service, name, namespace, spec):
            """Process a LoadBalancer type service."""
            entry = {
                'type': 'LoadBalancer',
                'name': name
            }
            
            # Get the public IP
            status = KubernetesDao.get_service_status(name, namespace)
            if status.status.load_balancer.ingress:
                entry['public_ip'] = status.status.load_balancer.ingress[0].ip
            
            # Find matching category
            for config in load_balancer_categories:
                if config['keyword'] in name:
                    short_name = config['name_transform'](name)
                    config['target_dict'][short_name] = entry
                    break
        
        def process_cluster_ip(service, name, namespace, spec):
            """Process a ClusterIP type service."""
            entry = {
                'type': 'ClusterIP',
                'name': name,
                'namespace': namespace
            }
            
            # Find matching category
            for config in cluster_ip_categories:
                if config['keyword'] in name:
                    # Determine the key to use
                    if 'key' in config:
                        if callable(config['key']):
                            key = config['key'](name)
                        else:
                            key = config['key']
                        config['target_dict'][key] = entry
                        break
        
        # Define mapping of service types to handler functions
        k8s_categories = {
            'LoadBalancer': process_load_balancer,
            'ClusterIP': process_cluster_ip
        }
        
        # Process all services
        for service in KubernetesDao.get_service_list_all():
            name = service.metadata.name
            namespace = service.metadata.namespace
            spec = service.spec
            k8s_type = spec.type
            
            process_func = k8s_categories.get(k8s_type)
            if process_func is None:
                continue
                
            process_func(service, name, namespace, spec)
        
        # Add keda services if any were found
        if keda_add_on_list:
            add_ons["keda"] = keda_add_on_list

    @classmethod
    def add_corrino_labels(cls, labels: dict, target: dict):
        """
        Adds Corrino labels to the target dictionary.
        
        Args:
            labels (dict): The labels dictionary
            target (dict): The target dictionary to add labels to
        """
        if labels is None or target is None:
            return

        for label, value in labels.items():
            if label.startswith(Digest.k8s_identity_label_deployment_slash):
                trimmed_label = label.removeprefix(Digest.k8s_identity_label_deployment_slash)
                target[trimmed_label] = value
