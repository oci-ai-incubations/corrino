from kubernetes import client, config


cf = config.load_kube_config()
k8s_client = client.ApiClient()
k8s_api = client.CoreV1Api(api_client=k8s_client)


def main():
    # config.load_incluster_config()
    # v1 = client.CoreV1Api()

    print("Listing pods with their IPs:")
    ret = k8s_api.list_pod_for_all_namespaces(watch=False)
    for i in ret.items:
        print(f"{i.status.pod_ip}\t{i.metadata.namespace}\t{i.metadata.name}")


if __name__ == "__main__":
    main()
