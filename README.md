# NDP Jupyterhub Kubernetes Deployment Doumentation

## Prerequisites

Ensure you have `kubectl` and `helm` installed and configured to interact with your Kubernetes cluster.

Nginx ingress controller is installed on your cluster; if not, you can follow [installation guide](https://github.com/sci-ndp/scidx-k8s-dev/tree/main/nginx-ingress-controller).

## Additional Resources

For more information on `kubectl` and `helm`, refer to the following resources:

- [kubectl Installation Guide](https://kubernetes.io/docs/tasks/tools/install-kubectl/)
- [kubectl Cheat Sheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/)
- [Helm Installation Guide](https://helm.sh/docs/intro/install/)
- [Helm Documentation](https://helm.sh/docs/intro/using_helm/)

## Deploying NDP JupyterHub on Kubernetes Cluster

There is a Makefile provided to simplify the deployment and management of JupyterHub on your Kubernetes cluster using Helm.

### Central Configuration (.env)

All cluster- and identity-specific knobs live in a single `.env` file that is consumed by the renderer and the Makefile.

1. Copy the template and keep your deployment-specific version local:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and replace the placeholder values. The most common fields to update are:
   - `PUBLIC_URL` + `HUB_BASE_URL`: where users reach JupyterHub.
   - `KEYCLOAK_BASE_URL`, `KEYCLOAK_REALM`, `OAUTH_ALLOWED_GROUPS`, `OAUTH_ADMIN_USERS`, `OAUTH_LOGOUT_CLIENT_ID`: Keycloak endpoints and access control rules.
   - `NAMESPACE`, `HUB_EXISTING_SECRET`, `HUB_DB_STORAGE_CLASS`, `SINGLEUSER_STORAGE_CLASS`, `INGRESS_CLASS_NAME`, `INGRESS_HOSTS`: Kubernetes namespace, secret name, and storage/ingress classes.
   - `CKAN_API_URL`, `WORKSPACE_API_URL`, `NDP_EXT_VERSION`, and the MLflow/S3 settings that the custom spawner uses.

   The `.env` file is git-ignored so it can safely contain cluster-specific tokens such as the proxy secret.

### Setting Up Keycloak Client Credentials

Create a local secret file from the template (kept out of git):

```bash
cp ./ndp-hub/jupyterhub_secret.yaml.template ./ndp-hub/jupyterhub_secret.yaml
```

Then open `./ndp-hub/jupyterhub_secret.yaml` and fill in the `client_id` and `client_secret` values provided by your NDP administrators: support@nationaldataplatform.org

#### Creating the JupyterHub Secret

Once the file is ready, apply the secret to your cluster:

```bash
make create-jhub-secret
```

This command will create a Kubernetes secret containing your Keycloak client credentials, which JupyterHub will use for authentication.

### Deployment Process

1. **Update Helm Chart Dependencies:** Fetch and update Helm chart dependencies listed in `Chart.yaml`.

   ```bash
   make update
   ```

2. **Generate Configuration:** Render the Helm values from the templates and your `.env`, producing `ndp-hub/values.yaml` (and the rendered `ndp-hub/spawner.py` for reference).

   ```bash
   make generate
   ```

3. **Deploy JupyterHub**
   Deploy or upgrade JupyterHub using Helm:

   ```bash
   make deploy
   ```

### Verify and Cleanup

1. **Check Deployment Status**

   ```bash
   make status
   ```

2. **Get Ingress Details**
   Retrieve the Ingress IP or hostname for accessing JupyterHub:

   ```bash
   make get-ingress
   ```

3. **Uninstall JupyterHub**
   Remove the JupyterHub deployment:

   ```bash
   make uninstall
   ```

4. **Clean Up Generated values.yaml File**

   ```bash
   make clean
   ```

### Notes

- Keep `.env` in sync with any updates to your Keycloak deployment or Kubernetes storage classes, and re-run `make generate` whenever you change it.
- Store your default `HELM_RELEASE`, `KUBE_CONTEXT` in `config.mk` (copied from `config.example.mk`) instead of editing the Makefile directly; command-line overrides still work for one-off changes.
- For troubleshooting, check the output of each command and consult your Kubernetes cluster logs as needed.

## JupyterHub Secret Explaination

By executing `make create-jhub-secret`, you basically run:

```sh
kubectl create secret generic <HUB_EXISTING_SECRET> \
  --from-file=values.yaml=jupyterhub_secret.yaml \
  -n <HUB_NAMESPACE>
```

Make sure `<HUB_EXISTING_SECRET>` and `<HUB_NAMESPACE>` match the values you configured in `.env`.

- The `--from-file=values.yaml=jupyterhub_secret.yaml` flag loads the contents of `jupyterhub_secret.yaml` into the secret under the key `values.yaml`.
- The resulting secret will look like:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: jupyterhub-secret
data:
  values.yaml: <base64-encoded contents of jupyterhub_secret.yaml>
```
