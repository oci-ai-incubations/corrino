# Corrino Control Plane Specification


---


* Overview	
* Target Capabilities	
* Terminology	
* Control Plane Requirements	
* Design Considerations	
* POC / Critical Path Stories	
* Q & A	
* References	
* Components Diagram	
* IAM	
* OKE	
* Security	
* Networking	
* Corrino Service	
* Observability	



## Corrino Control Plane (CP) Architecture

Overview

The Corrino Project will create the infrastructure and automation as needed to support Customer exploration of LLM open-source.  Key elements of the project include a simple way to deploy different LLM models across a host of hardware platforms in order to evaluate model performance and fitness per Customer use case.

Target Capabilities

LLM Inferencing is the primary first capability.  Model fine-tuning is also a secondary goal which is expected to require only incremental work to support once everything else is in place.
Customers will have data privacy / sensitivity concerns that determine the shape of the deliverable.  Customers need to have the ability to clone / fork the CP and Model Recipe code base as it will exist within their tenancies.  Therefore, expectations are that this work will be published from an Oracle sanctioned repositority at some point.  We will keep that in mind as we proceed.

## Terminology

Recipes

Customers will want to deploy many combinations of Large Language Models and Hardware for testing and comparison.  A key design element therefore is the specification of a simple Recipe deployment concept.  A specification for a Recipe in JSON will be made available to the CP indicating which LLM Model and supporting infrastructure needs to be to deployed as well as the hardware platform and scale.

Templates

Templates are simply editable Recipes.  Configuration files are exposed to the Customer via Corrino Service where they can be edited.  Validation is performed prior to Recipe deployment.

Activities

The CP will maintain a summary log of activities that can be shown to Customers in terms of actions requested and system responses that occur or are in progress as the action is carried out.  

## Control Plane Requirements

Corrino will be organized in a Control Plane (CP) / Data Plane (DP) architecture.  Both planes will reside within OCI OKE clusters, with the CP taking responsibility for handling Kubernetes object (Pod, Ingress, etc) scheduling of Recipe software.  Deployed in Customer tenancies.

Compute Shapes

Promotion of Ampere shapes is of course a major objective of Corrino.  For the initial MVP, we will focus on A10 VM shapes as the primary host type.  A100 BMs can be added later.  A1 will also be in the mix.  

Sharing OKE Node Pools Across Recipes

In terms of OKE clusters, Recipes will share Node Pools.  BM Compute shapes are quite costly and so cannot be bound to a single Recipe.  CP will dynamically manage Node Pools by provisioning them within a running Cluster and then subsequently scheduling (deploying) Recipes to run therein.  Node Pool and Recipe deployment mix will be managed orthogonally.
(Amar) Single worker pool would be better for BM.  H100 machine for example.  Node Pools need to be shared between Recipes.  (Carl) Agreed.  Good points about A1 and A10 and each shape needs a separate pool.  Updated this note.

Autoscaling

(Amar) Autoscaling is at the Pod Level. (Carl) Agreed.

REST API

The CP will expose a REST API that supports a Responsive Front-End client.  Prospective REST API Contract:
•	List Recipe Definitions
•	CRUD a Instance Definition
•	Deploy a Recipe Instance
•	Get Recipe Current Status
•	Get Recipe Activity Logs
•	Decommission a Recipe Instance

(Grant) CP needs to persist everything. The Front-end has no persistence tier. (Carl) Agreed.  Object Storage will do this for us nicely!  However, because the CP may not exist, the Front-end will need to interact with Object Storage directly.

## Design Considerations

CP Interactions with OKE Control Plane

When dealing with any K8s environment, there are several tools that can come into play.  The first is the provisioning activities which use the OCI CLI or API.  The second is the scheduling tasks which use another CLI called kubectl.  Third, there are often tools such Helm Charts that may need to be accommodated by the CP.
(Carl) I have personally seen issues in getting automations that use Kubernetes APIs to work.  However, we should be able to containerize the kubectl and oci CLIs such that they are available as proxies.(Amar) Start with the OKE API if possibleI.  (Carl) Agree to look again.  The kubctl will be more resilient to changes.  Let’s see if we can leverage it are the primary path and then fall back if it fails. (Amar) ok good point on resilience to API changes.
(Grant) cloudinit.sh – do we need? (Carl) Best to avoid this if we can.  When in K8s world, just use the K8s contracts.  Most use cases are well-covered by the happy path.  If we need to fall back to cloudinit we can do it.

K8s Operator vs Daemon Controller

Given that the CP itself is executing as a Pod in the OKE Cluster it is expected to manage, the K8s Operator pattern comes to mind as an option.  However, the CP as currently defined will act more as a controller daemon service as needed to expose a REST API.   At this time, the Operator pattern appears to not be a viable option.
(Amar) Skip the Operator Pattern for sure.  (Carl) 100% agree.

State Persistence

The CP will expose lifecycle operations to its clients.  These will include Recipe CRUD, deployments etc., that will take some time to provision, schedule, quiesse, and deprovision.  Additionally, running Recipes will need to be monitored, started, stopped, restarted and so on.  Finally, The CP fronts the persistence store for Corrino Service (front end).  All of this requires a careful selection of durable store strategy.  

The options are:

* RDBMS service (Oracle, Postgres, MySQL).  That option would add more moving parts, but may be required at some point.
* Persistent Volumes.  Persistent volumes are generally not viable for this pattern.  The CP may need to scale to multiple Pods, which will create a PV PVC claims issue.  A PV can only be reliably bound to one Pod at a time.  Also PVs are far to easily destroyed which can lead to critical data loss (upset customers).
* Object Storage.  Object Storage is very cost-efficient, but has the eventual consistency problem.  Object Storage can work if done carefully.  I’ve had good luck with this approach.
* FSS.  This is quite costly but essentially creates a shared file system that the CP Pod(s) can use.

(All Agreed) We have elected to use Object Storage.  

Workspace Bucket

The Workspace will require a Bucket as the store point. With Object Storage, the Front End has the ability to directly upload files which will be required before a Workspace is created.
 
Bootstrap Workspace Using DevOps

Corrino Service needs to be able to create a Workspace in a Customer Tenancy.  That will be accomplished via use of DevOps Pipelines deployed in Customer Tenancy.  An open-source repository will be available containing this code.

Load Balancer

The assumption is that an existing OKE Cluster will be in place with a Load Balancer.  We plan to use the OCI native Ingress Controller which would allow the CP to direct traffic routing within the cluster.  One expressed interest is in round-robin A/B Test types of scenarios.  The Ingress Controller should make that possible.

Key Management

Customers have sensitive external API keys needed for use with open-source models.  Therefore, we are assuming that K8s secrets will not suffice and that an OCI Vault will be required.
(Sowmya) Hugging Face keys, not exposed.  OpenAI also.  (Carl) Agreed.  Vault is indicated.  

## Observability

We will need Observability support for the Recipes that integrates well with OCI Observability.  There are a lot of options here.  Prometheus and Grafana has been brought up.  Scope for observability should be limited to adding in proper instrumentation only in my view.  
There are other projects that can Stand Up a Prometheus and Grafana Stack in OKE or elsewhere … we should not reinvent that. For example, Operators exist for Prometheus and many other services.  
Also, it is my experience that Customers already standardized on some Observability tooling, so we should stick to instrumentation and defer presentation and analytics to downstream integrations with 3rd party tools.
(Amar) See exporter NVIDIA wants us to support called DCGM Exporter.  (Carl) Ok.

## CICD

Use DevOps and Resource Manager as needed to deploy CP and Models.  The CICD Pipeline needs to execute in the Customer Tenancy.

Build (Stage)
* Build CP container image and push to OCIR.
* Build Client container image and push to OCIR.
* Build Recipe container images and push to OCIR.

Provision (Stage)
* TF to use existing Compartment.
* TF to use existing OKE Cluster (Workspace) or create one
* TF to assure Policies + Dynamic Groups to enable Instance Principals / OKE Work Identity Principals.
* TF to assure Network pathways are open for Client, CP.

Deploy (Stage)
* Initially deploy CP to OKE Cluster if not running.
* Otherwise, signal CP that new software is potentially available for Recipes.


## POC / Critical Path Stories

CP has the ability to control OKE cluster as needed to effectively manage Recipe Instance lifecycle.
CP can manipulate self-managed nodes in a node pool.
CP has a durable storage that is fully vetted to work well for envisioned customer use cases. (Decision made)

## Q & A

Corrino Service
This diagram seems to infer an ancillary tenancy relationship with a fully managed OCI Corrino Service.  Is that a correct interpretation?  If so, we can accommodate this.  See Private Endpoint Pattern reference below.
(All) – Agreed that this is the case.  Corrino Service will be exposed on the OCI Console.  Therefore, it has to follow the pattern of OKE / GoldenGate etc., adjacent tenancy pattern.

 

# References

Components Diagram

 
IAM

User Principal, Instance Principal or Workload Identity Principal
https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengsettingupnativeingresscontroller-prereqs.htm#contengsettingupnativeingresscontroller-auth

OKE

Helm Charts

https://blogs.oracle.com/cloud-infrastructure/post/use-helm-with-oci-devops-to-deploy-to-oke-clusters
https://docs.oracle.com/en-us/iaas/Content/devops/using/deploy-helmchart.htm

Operators

https://kubernetes.io/docs/concepts/extend-kubernetes/operator/
https://www.cncf.io/blog/2022/06/15/kubernetes-operators-what-are-they-some-examples/
https://spacelift.io/blog/kubernetes-operator#why-use-operators
https://spacelift.io/blog/prometheus-operator

Autoscaling

https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengusingclusterautoscaler.htm
https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/cloudprovider/oci/README.md

Self-Managed Nodes

https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengworkingwithselfmanagednodes.htm

CLI / Container Engine for Kubernetes (CE)

https://docs.oracle.com/en-us/iaas/tools/oci-cli/3.40.0/oci_cli_docs/cmdref/ce.html

CLI / Node Pools

https://docs.oracle.com/en-us/iaas/tools/oci-cli/3.40.0/oci_cli_docs/cmdref/ce/node-pool.html

CLI / Virtual Node Pools

https://docs.oracle.com/en-us/iaas/tools/oci-cli/3.40.0/oci_cli_docs/cmdref/ce/virtual-node-pool.html

Container / Image for Kubectl 

https://stackoverflow.com/questions/51717471/how-to-install-kubectl-in-kubernetes-container-through-docker-image

Container / Image for OCI CLI

https://github.com/CarlDownsOracle/oci-cross-tenancy-proxy
This sample supports subprocess calls to OCI CLI.

Security

Vaults

https://docs.oracle.com/en-us/iaas/Content/KeyManagement/home.htm

OKE Secrets

https://kubernetes.io/docs/concepts/configuration/secret/
(Carl) - Use vaults for customer secrets.

Networking

OKE Load Balancer

https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengcreatingloadbalancer.htm

OCI Native Ingress Controller

https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengsettingupnativeingresscontroller.htm

Corrino Service

Managed OCI Tenancy with Private Endpoint Pattern
https://www.oracle.com/cloud/networking/private-endpoint
 
https://docs.oracle.com/en/cloud/paas/goldengate-service/rrrrj/index.html#GUID-CD0AB8A0-7CF1-43E6-A8F2-CA863E6BF405

 
Use of adjacent tenancy model similar to how GoldenGate Service works.

Observability

DCGM Logs Exporter for Prometheus

https://catalog.ngc.nvidia.com/orgs/nvidia/teams/k8s/containers/dcgm-exporter

