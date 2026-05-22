# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from oci.core.models import InstanceAgentPluginConfigDetails, InstanceConfigurationLaunchInstanceAgentConfigDetails


class InstanceAgentConfigBuilder:
    """Builder pattern to manage plugins for compute instances."""

    def __init__(self):
        self._plugins = []
        self._monitoring_disabled = False
        self._management_disabled = False
        self._all_disabled = False

    def disable_all_plugins(self, disable: bool = True):
        self._all_disabled = disable
        return self

    def disable_management(self, disable: bool = True):
        self._management_disabled = disable
        return self

    def disable_monitoring(self, disable: bool = True):
        self._monitoring_disabled = disable
        return self

    def add_plugin(self, name: str, state: str = "ENABLED"):
        """Adds or disables plugins in instance. Possible states are:
        ENABLED: turn the plugin on
        DISABLED: turn the plugin off
        By default, plugins are off.
        """
        self._plugins.append(InstanceAgentPluginConfigDetails(name=name, desired_state=state))
        return self

    def build(self) -> InstanceConfigurationLaunchInstanceAgentConfigDetails:
        """The final configuration with the constructed state."""
        return InstanceConfigurationLaunchInstanceAgentConfigDetails(
            is_monitoring_disabled=self._monitoring_disabled,
            is_management_disabled=self._management_disabled,
            are_all_plugins_disabled=self._all_disabled,
            plugins_config=self._plugins,
        )
