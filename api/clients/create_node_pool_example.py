# This is an automatically generated code sample.
# To make this code sample work in your Oracle Cloud tenancy,
# please replace the values for any parameters whose current values do not fit
# your use case (such as resource IDs, strings containing ‘EXAMPLE’ or ‘unique_id’, and
# boolean, number, and enum parameters with values not fitting your use case).

import oci

# Create a default config using DEFAULT profile in default location
# Refer to
# https://docs.cloud.oracle.com/en-us/iaas/Content/API/Concepts/sdkconfig.htm#SDK_and_CLI_Configuration_File
# for more info
config = oci.config.from_file()


# Initialize service client with default config file
container_engine_client = oci.container_engine.ContainerEngineClient(config)


# Send the request to service, some parameters are not required, see API
# doc for more info
create_node_pool_response = container_engine_client.create_node_pool(
    create_node_pool_details=oci.container_engine.models.CreateNodePoolDetails(
        compartment_id="ocid1.test.oc1..<unique_ID>EXAMPLE-compartmentId-Value",
        cluster_id="ocid1.test.oc1..<unique_ID>EXAMPLE-clusterId-Value",
        name="EXAMPLE-name-Value",
        node_shape="EXAMPLE-nodeShape-Value",
        kubernetes_version="EXAMPLE-kubernetesVersion-Value",
        node_metadata={
            'EXAMPLE_KEY_SpHjf': 'EXAMPLE_VALUE_MeLAlWV3LqOJ0FcSE5hf'},
        node_image_name="EXAMPLE-nodeImageName-Value",
        node_source_details=oci.container_engine.models.NodeSourceViaImageDetails(
            source_type="IMAGE",
            image_id="ocid1.test.oc1..<unique_ID>EXAMPLE-imageId-Value",
            boot_volume_size_in_gbs=968),
        node_shape_config=oci.container_engine.models.CreateNodeShapeConfigDetails(
            ocpus=312.24786,
            memory_in_gbs=5594.3667),
        initial_node_labels=[
            oci.container_engine.models.KeyValue(
                key="EXAMPLE-key-Value",
                value="EXAMPLE-value-Value")],
        ssh_public_key="EXAMPLE-sshPublicKey-Value",
        quantity_per_subnet=260,
        subnet_ids=["EXAMPLE--Value"],
        node_config_details=oci.container_engine.models.CreateNodePoolNodeConfigDetails(
            size=363,
            placement_configs=[
                oci.container_engine.models.NodePoolPlacementConfigDetails(
                    availability_domain="EXAMPLE-availabilityDomain-Value",
                    subnet_id="ocid1.test.oc1..<unique_ID>EXAMPLE-subnetId-Value",
                    capacity_reservation_id="ocid1.test.oc1..<unique_ID>EXAMPLE-capacityReservationId-Value",
                    preemptible_node_config=oci.container_engine.models.PreemptibleNodeConfigDetails(
                                            preemption_action=oci.container_engine.models.TerminatePreemptionAction(
                                                type="TERMINATE",
                                                is_preserve_boot_volume=False)),
                    fault_domains=["EXAMPLE--Value"])],
            nsg_ids=["EXAMPLE--Value"],
            kms_key_id="ocid1.test.oc1..<unique_ID>EXAMPLE-kmsKeyId-Value",
            is_pv_encryption_in_transit_enabled=False,
            freeform_tags={
                'EXAMPLE_KEY_pdwLD': 'EXAMPLE_VALUE_tsnqvlPNd9DgAllkiPoD'},
            defined_tags={
                'EXAMPLE_KEY_jj8ZU': {
                    'EXAMPLE_KEY_hS2vC': 'EXAMPLE--Value'}},
            node_pool_pod_network_option_details=oci.container_engine.models.OciVcnIpNativeNodePoolPodNetworkOptionDetails(
                cni_type="OCI_VCN_IP_NATIVE",
                pod_subnet_ids=["EXAMPLE--Value"],
                max_pods_per_node=42,
                pod_nsg_ids=["EXAMPLE--Value"])),
        freeform_tags={
            'EXAMPLE_KEY_YjWm7': 'EXAMPLE_VALUE_yVMgkeEqbs3IxXosaMAO'},
        defined_tags={
            'EXAMPLE_KEY_6bVvM': {
                'EXAMPLE_KEY_8x05Y': 'EXAMPLE--Value'}},
        node_eviction_node_pool_settings=oci.container_engine.models.NodeEvictionNodePoolSettings(
            eviction_grace_duration="EXAMPLE-evictionGraceDuration-Value",
            is_force_delete_after_grace_duration=False),
        node_pool_cycling_details=oci.container_engine.models.NodePoolCyclingDetails(
            maximum_unavailable="EXAMPLE-maximumUnavailable-Value",
            maximum_surge="EXAMPLE-maximumSurge-Value",
            is_node_cycling_enabled=False)),
    opc_retry_token="EXAMPLE-opcRetryToken-Value",
    opc_request_id="NMT1HMZ2YPO3NV8OWJ7J<unique_ID>")

# Get the data from response
print(create_node_pool_response.headers)
