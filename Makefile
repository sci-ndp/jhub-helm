# Makefile for managing JupyterHub deployment on Kubernetes using Helm
#
# This Makefile provides targets to:
# - Update Helm chart dependencies
# - Create and delete Kubernetes namespaces and secrets
# - Generate configuration files
# - Deploy, uninstall, and check the status of the JupyterHub Helm release
# - Retrieve Ingress information for accessing JupyterHub
#
# Variables are defined for the Helm release name, Kubernetes context, namespace, and values file.
# Each target automates a specific part of the deployment workflow.


# Variables
HELM_RELEASE := ndp-jhub # Name of the Helm release
KUBE_CONTEXT := microk8s-202 # Kubernetes cluster context
NAMESPACE := ndp-jhub
VALUES_FILE := config.yaml

.PHONY: update create-ns create-jhub-secret delete-jhub-secret generate clean deploy uninstall status get-ingress

# Updates Helm chart dependencies by downloading them into the charts/ directory
update:
	helm dependency update ndp-hub

# Create namespace if it does not exist
create-ns:
	@echo "Creating namespace $(NAMESPACE) if it does not exist..."
	kubectl get namespace $(NAMESPACE) >/dev/null 2>&1 || kubectl create namespace $(NAMESPACE)

# Create a kubernetes secret for keycloak client_id and client_secret
create-jhub-secret: create-ns
	@echo "Creating JupyterHub secret in namespace $(NAMESPACE)..."
	kubectl create secret generic jupyterhub-secret \
		--from-file=values.yaml=ndp-hub/jupyterhub_secret.yaml \
		--namespace $(NAMESPACE)

# Delete the kubernetes secret for keycloak client_id and client_secret
delete-jhub-secret:
	@echo "Deleting JupyterHub secret in namespace $(NAMESPACE)..."
	kubectl delete secret jupyterhub-secret --namespace $(NAMESPACE) || true

# Generate the config.yaml file by embedding spawner.py into values.yaml
generate:
	@echo "Generating $(VALUES_FILE)..."
	cd ndp-hub && python generate_config.py

# Clean up generated config.yaml files
clean:
	@echo "Cleaning up generated files..."
	cd ndp-hub && rm -f $(VALUES_FILE)

# Deploy the Helm chart
deploy: clean generate
	@echo "Deploying $(HELM_RELEASE) to $(NAMESPACE)..."
	helm upgrade --cleanup-on-fail \
		--install $(HELM_RELEASE) ./ndp-hub \
		--namespace $(NAMESPACE) \
		--create-namespace \
		--values ndp-hub/$(VALUES_FILE)

# Uninstall the Helm chart
uninstall:
	@echo "Uninstalling $(HELM_RELEASE) from $(NAMESPACE)..."
	helm uninstall $(HELM_RELEASE) \
		--kube-context $(KUBE_CONTEXT) \
		--namespace $(NAMESPACE)

# Check the status of the Helm release
status:
	@echo "Checking status of $(HELM_RELEASE) in $(NAMESPACE)..."
	helm status $(HELM_RELEASE) \
		--kube-context $(KUBE_CONTEXT) \
		--namespace $(NAMESPACE)

# Get the Ingress IP for accessing JupyterHub
get-ingress:
	@echo "Fetching Ingress details for $(HELM_RELEASE) ..."
	@kubectl get ingress -n $(NAMESPACE) -o wide
