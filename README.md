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

### Configure Make Defaults

Provide your standard release settings once so every Make target picks them up automatically:

```bash
cp config.example.mk config.mk
```

Then open `./config.mk` and set values for `HELM_RELEASE`, `KUBE_CONTEXT` to match your kube environment. The Makefile automatically includes this file (if present) on every run. When no override is supplied, `KUBE_CONTEXT` falls back to your current `kubectl` context.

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

2. **Generate Configuration:** This step creates a `config.yaml` file by embedding the contents of `spawner.py` into the `values.yaml` file.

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

4. **Clean Up Generated config.yaml File**

   ```bash
   make clean
   ```

### Notes

- Store your default `HELM_RELEASE`, `KUBE_CONTEXT` in `config.mk` (copied from `config.example.mk`) instead of editing the Makefile directly; command-line overrides still work for one-off changes.
- For troubleshooting, check the output of each command and consult your Kubernetes cluster logs as needed.

## JupyterHub Secret Explaination

By executing `make create-jhub-secret`, you basically run:

```sh
kubectl create secret generic jupyterhub-secret \
  --from-file=values.yaml=jupyterhub_secret.yaml \
  -n jupyterhub
```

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
