# from api.control_plane.recipe import RecipeUtil
# from api.handlers.handler_exceptions import ControlPlaneError
# from api.sdk.k8s_client import KubernetesDao
# from utils import Cmd
# from utils.utils_yaml import YamlUtil
# import logging
# logger = logging.getLogger("corrino")
#
# # ------------------------------------------------
# # ------------------------------------------------
#
#
# class RecipeDeploymentHandler(object):
#     """
#     """
#
#     @classmethod
#     def handle_step(cls, cmd: Cmd):
#         cmd.add_log(f'{cls.__name__}')
#
#         """
#        CP entry point.
#         """
#
#         try:
#             cls.deploy_service_if_needed(cmd)
#             return cls.is_service_deployment_ready(cmd)
#
#         except Exception as ex:
#             cmd.log_error(str(ex))
#             raise ex
#
#     @classmethod
#     def deploy_service_if_needed(cls, cmd: Cmd):
#         """
#         """
#
#         deployment_name = cmd.get_data('k8s_deployment_name')
#
#         # if a deployment name exists, that signifies a prior deployment.
#         # if present, we have nothing to do here.
#
#         if deployment_name is not None:
#             cmd.add_log(f'Deployment / {deployment_name} / exists / skipping')
#             return
#
#         # generate the manifest
#
#         recipe = cmd.get_data("recipe")
#         template_name = recipe.get("k8s_template_name")
#         template_name = template_name if template_name else 'recipe_inferencing_service_template.yaml'
#
#         namespace = recipe.get("k8s_namespace")
#         namespace = namespace if namespace else 'default'
#
#         variables = RecipeUtil.assemble_variables(cmd=cmd)
#         yaml_manifest = RecipeUtil.generate_yaml(cmd=cmd, template_name=template_name, variables=variables)
#
#         logger.debug(yaml_manifest)
#
#         # TODO: save every yaml manifest to persistent storage (object storage or the database).
#         # FIXME: currently saving in a non-durable place for development.
#
#         recipe_canonical_name =  RecipeUtil.get_recipe_canonical_name(variables)
#         archive_filename =  f'recipe.{recipe_canonical_name}.{cmd.get_key()}.yaml'
#         YamlUtil.save_generated_yaml(archive_filename, yaml_manifest)
#
#         if cmd.get_data('control_plane_dry_run'):
#             cmd.add_log('control_plane_dry_run / skipping k8s apply')
#             return True
#
#         yaml_objects = YamlUtil.load_all_yaml(yaml_manifest)
#         result_list, error_list = KubernetesDao.create_from_yaml_objects(yaml_objects=yaml_objects)
#
#         if error_list:
#             logger.debug(error_list)
#
#             for error in error_list:
#                 message = str(error)
#                 cmd.log_error(message)
#             return False
#
#         logger.debug(result_list)
#         for result in result_list:
#
#             for k8s_object in result:
#                 kind =  k8s_object.kind
#                 metadata = k8s_object.metadata
#                 name = metadata.name
#                 namespace = metadata.namespace
#                 cmd.log_success(f'{kind} / {name} / commissioned')
#
#         cmd.add_data('k8s_deployment_name', variables.get('canonical_recipe_name'))
#         cmd.add_data('k8s_namespace', namespace)
#
#         return True
#
#
#
#     @classmethod
#     def is_service_deployment_ready(cls, cmd: Cmd):
#
#         deployment_name = cmd.get_data('k8s_deployment_name')
#         namespace = cmd.get_data('k8s_namespace')
#
#         if deployment_name is None:
#             return False
#
#         if cmd.get_data('control_plane_dry_run'):
#             cmd.add_log('control_plane_dry_run / skipping k8s get_deployment_status check')
#             return True
#
#         k8s_deployment, error = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
#         latest_status = k8s_deployment.status.conditions[0].status
#         latest_type = k8s_deployment.status.conditions[0].type
#         cmd.add_log(f'Deployment / readiness / {deployment_name} / status / {latest_type}')
#
#         return 'Available' == latest_type
#
#
# # ------------------------------------------------
# # ------------------------------------------------
#
#
# class RecipeFinetuningJobHandler(RecipeDeploymentHandler):
#     pass
#
#     #
#     # """
#     # """
#     #
#     # @classmethod
#     # def handle_step(cls, cmd: Cmd):
#     #     cmd.add_log(f'{cls.__name__} /')
#     #
#     #     """
#     #    CP entry point.
#     #     """
#     #
#     #     try:
#     #         cls.deploy_job_if_needed(cmd)
#     #         return cls.is_job_completed(cmd)
#     #
#     #     except Exception as ex:
#     #         cmd.log_error(str(ex))
#     #         raise ex
#     #
#     #
#     # @classmethod
#     # def deploy_job_if_needed(cls, cmd: Cmd):
#     #     """
#     #     """
#     #
#     #     deployment_name = cmd.get_data('recipe_job_deployment_name')
#     #     namespace = cmd.get_data('recipe_namespace')
#     #
#     #     # if a deployment name exists, that signifies a prior deployment.
#     #     # if present, nothing to do here.
#     #
#     #     if deployment_name is not None:
#     #         return
#     #
#     #     yaml_manifest = RecipeUtil.generate_finetuning_job_yaml(cmd=cmd)
#     #     logger.debug(yaml_manifest)
#     #
#     #     # TODO: save every yaml manifest to object storage or the database for sanity / compliance / debugging
#     #
#     #     response = KubernetesDao.create_from_yaml_objects(yaml_objects=[yaml_manifest])
#     #     deployment_name = response.deployment_name
#     #
#     #     cmd.add_data('recipe_job_deployment_name', deployment_name)
#     #     cmd.add_data('recipe_namespace', namespace)
#     #
#     #
#     # @classmethod
#     # def is_job_running(cls, cmd: Cmd):
#     #     deployment_name = cmd.get_data('recipe_job_deployment_name')
#     #     namespace = cmd.get_data('recipe_namespace')
#     #
#     #     if deployment_name is None:
#     #         return False
#     #
#     #     k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
#     #     return k8s_deployment_status.status == 'running'
#     #
#     #
#     # @classmethod
#     # def is_job_completed(cls, cmd: Cmd):
#     #     deployment_name = cmd.get_data('recipe_job_deployment_name')
#     #     namespace = cmd.get_data('recipe_namespace')
#     #
#     #     if deployment_name is None:
#     #         return False
#     #
#     #     k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
#     #     return k8s_deployment_status.status == 'completed'
#     #
#
# # ------------------------------------------------
# # ------------------------------------------------
#
#
# class RecipeFinetuningCleanupJobHandler(RecipeDeploymentHandler):
#     pass
#
#     # """
#     # """
#     #
#     # @classmethod
#     # def handle_step(cls, cmd: Cmd):
#     #     """
#     #    CP entry point.
#     #     """
#     #
#     #     cmd.add_log(f'{cls.__name__} /')
#     #
#     #     try:
#     #         if RecipeFinetuningJobHandler.is_job_running(cmd):
#     #             return
#     #
#     #         cls.deploy_cleanup_job_if_needed(cmd)
#     #         return cls.is_cleanup_job_deployment_completed(cmd)
#     #
#     #
#     #     except Exception as ex:
#     #         cmd.log_error(str(ex))
#     #         raise ex
#     #
#     #
#     # @classmethod
#     # def is_cleanup_job_running(cls, cmd: Cmd):
#     #     """
#     #     """
#     #
#     #     deployment_name = cmd.get_data('cleanup_job_deployment_name')
#     #     namespace = cmd.get_data('recipe_namespace')
#     #
#     #     if deployment_name is None:
#     #         return False
#     #
#     #     k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
#     #     return k8s_deployment_status.status == 'running'
#     #
#     #
#     # @classmethod
#     # def deploy_cleanup_job_if_needed(cls, cmd: Cmd):
#     #     """
#     #     """
#     #
#     #     # if the primary job has completed, there may be an output PVC we need to capture to object storage.
#     #     # if so, deploy the output capture job, and wait for it
#     #
#     #     deployment_name = cmd.get_data('cleanup_job_deployment_name')
#     #     namespace = cmd.get_data('recipe_namespace')
#     #
#     #     # if a deployment name exists, that signifies a prior deployment.
#     #     # if present, nothing to do here.
#     #
#     #     if deployment_name is not None:
#     #         return
#     #
#     #     yaml_manifest = RecipeUtil.generate_finetuning_cleanup_job_yaml(cmd=cmd)
#     #     logger.debug(yaml_manifest)
#     #
#     #     # TODO: save every yaml manifest to object storage or the database for sanity / compliance / debugging
#     #
#     #     response = KubernetesDao.create_from_yaml_objects(yaml_objects=[yaml_manifest])
#     #     deployment_name = response.deployment_name
#     #
#     #     cmd.add_data('cleanup_job_deployment_name', deployment_name)
#     #     cmd.add_data('recipe_namespace', namespace)
#     #
#     #
#     # @classmethod
#     # def is_cleanup_job_deployment_completed(cls, cmd: Cmd):
#     #     """
#     #     """
#     #
#     #     deployment_name = cmd.get_data('cleanup_job_deployment_name')
#     #     namespace = cmd.get_data('recipe_namespace')
#     #
#     #     if deployment_name is None:
#     #         return False
#     #
#     #     k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
#     #     return k8s_deployment_status.status == 'completed'
#
#
# # ------------------------------------------------
# # ------------------------------------------------
#
#
# class RecipeDecommissionHandler(object):
#     """
#     """
#
#     @classmethod
#     def handle_step(cls, cmd: Cmd):
#         """
#        CP entry point.
#         """
#
#         cmd.add_log(f'{cls.__name__}')
#
#         try:
#             if cls.is_deployment_available(cmd) is False:
#                 return True
#
#             return cls.delete_deployment_if_needed(cmd)
#
#         except Exception as ex:
#             cmd.log_error(str(ex))
#             raise ex
#
#
#     @classmethod
#     def delete_deployment_if_needed(cls, cmd: Cmd):
#
#         deployment_name = cmd.get_data('k8s_deployment_name')
#         namespace = cmd.get_data('k8s_namespace')
#
#         # if a deployment name exists, that signifies a prior deployment.
#         # if not present, nothing to do here.
#
#         if deployment_name is None:
#             return True
#
#         status_result, error = KubernetesDao.delete_deployment(name=deployment_name, namespace=namespace)
#
#         if error:
#             logger.debug(error)
#             cmd.log_error(str(error))
#             return False
#
#         logger.debug(status_result)
#         status = status_result.status
#
#         if 'Success' != status:
#             raise ControlPlaneError(f'unable to delete deployment / {status}')
#
#         cmd.log_success(f'Deployment / delete / {deployment_name} / decommissioned')
#         cmd.del_data('k8s_deployment_name')
#         cmd.del_data('k8s_namespace')
#         return True
#
#
#
#     @classmethod
#     def is_deployment_available(cls, cmd: Cmd):
#
#         deployment_name = cmd.get_data('k8s_deployment_name')
#         namespace = cmd.get_data('k8s_namespace')
#
#         if deployment_name is None:
#             return False
#
#         deployment, error = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
#
#         if error:
#             logger.debug(error)
#             if error.reason == 'Not found':
#                 return False
#             else:
#                 raise ControlPlaneError(f'unable to check deployment status / confirm availability')
#
#         logger.debug(deployment)
#         status = deployment.status.conditions[0].type
#
#         cmd.add_log(f'Deployment / status / {deployment_name} / {status}')
#         return 'Available' == status
#
#
