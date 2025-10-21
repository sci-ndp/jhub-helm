
"""Render Helm configuration from template files and a .env manifest."""

from pathlib import Path
from string import Template
import os

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
VALUES_TEMPLATE = BASE_DIR / "values.yaml.tpl"
SPAWNER_TEMPLATE = BASE_DIR / "spawner.py.tpl"
OUTPUTS = {
    "values": BASE_DIR / "values.yaml",
    "config": BASE_DIR / "config.yaml",
    "spawner": BASE_DIR / "spawner.py",
}

# Read and parse the .env file
def read_env() -> tuple[Path, dict[str, str]]:
    env_path = Path(os.getenv("ENV_FILE", ".env"))
    env_path = env_path if env_path.is_absolute() else (REPO_ROOT / env_path).resolve()
    if not env_path.exists():
        raise FileNotFoundError(
            f"Environment file '{env_path}' not found. Copy .env.example to {env_path.name} and customise it first."
        )
    data: dict[str, str] = {}
    for lineno, raw in enumerate(env_path.read_text().splitlines(), start=1):
        if not (line := raw.strip()) or line.startswith("#"):
            continue
        if "=" not in raw:
            raise ValueError(f"{env_path}:{lineno} is invalid. Use KEY=VALUE format.")
        key, _, value = raw.partition("=")
        data[key.strip()] = value.strip().strip("\"'")
    return env_path, data

# Helper functions for processing environment variables
def csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]

def yaml_inline(items: list[str]) -> str:
    return "[" + ", ".join(f'"{item}"' for item in items) + "]" if items else "[]"

def yaml_block(items: list[str], indent: int = 6) -> str:
    if not items:
        raise ValueError("INGRESS_HOSTS must be non-empty.")
    pad = " " * indent
    return "\n".join(f"{pad}- {item}" for item in items) + "\n"

def normalise_base(path: str) -> str:
    path = path.strip()
    if not path:
        return "/"
    if not path.startswith("/"):
        path = f"/{path}"
    return path.rstrip("/") or "/" # removes any trailing slashes

def indent(text: str, prefix: str = "        ") -> str:
    return "".join(prefix + line for line in text.splitlines(True))


# Sanity check for required environment variables
def require(env: dict[str, str], *keys: str) -> None:
    missing = [key for key in keys if not env.get(key)]
    if missing:
        raise ValueError(f"Missing required value(s) in environment file: {', '.join(missing)}")


def main() -> None:
    env_path, env = read_env()

    require(
        env,
        "PUBLIC_URL",
        "KEYCLOAK_BASE_URL",
        "KEYCLOAK_REALM",
        "OAUTH_LOGOUT_CLIENT_ID",
        "HUB_IMAGE_NAME",
        "HUB_IMAGE_TAG",
        "JUPYTERHUB_METRICS_API_KEY",
        "HUB_EXISTING_SECRET",
        "HUB_DB_STORAGE_CLASS",
        "SINGLEUSER_STORAGE_CLASS",
        "JUPYTERHUB_PROXY_SECRET_TOKEN",
        "USER_PERSISTENT_STORAGE_FOLDER",
        "INGRESS_CLASS_NAME",
        "INGRESS_HOSTS",
        "CKAN_API_URL",
        "WORKSPACE_API_URL",
        "NDP_EXT_VERSION",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "MLFLOW_S3_ENDPOINT_URL",
        "MLFLOW_TRACKING_URI",
        "MLFLOW_DEFAULT_USER_PASSWORD",
        "AWS_BUCKET_NAME",
        "REFRESH_EVERY_SECONDS",
    )

    public_url = env["PUBLIC_URL"].rstrip("/")
    hub_base = normalise_base(env.get("HUB_BASE_URL", ""))
    keycloak_base = env["KEYCLOAK_BASE_URL"].rstrip("/")
    keycloak_realm = env["KEYCLOAK_REALM"].strip("/")

    oauth_urls = {
        "OAUTH_CALLBACK_URL": f"{public_url}{hub_base}/hub/oauth_callback",
        "KEYCLOAK_AUTHORIZE_URL": f"{keycloak_base}/realms/{keycloak_realm}/protocol/openid-connect/auth",
        "KEYCLOAK_TOKEN_URL": f"{keycloak_base}/realms/{keycloak_realm}/protocol/openid-connect/token",
        "KEYCLOAK_USERDATA_URL": f"{keycloak_base}/realms/{keycloak_realm}/protocol/openid-connect/userinfo",
        "KEYCLOAK_LOGOUT_REDIRECT_URL": (
            f"{keycloak_base}/realms/{keycloak_realm}/protocol/openid-connect/logout"
            f"?post_logout_redirect_uri={public_url}{hub_base}&client_id={env['OAUTH_LOGOUT_CLIENT_ID']}"
        ),
    }

    ingress_hosts = csv(env["INGRESS_HOSTS"])
    allowed_groups = csv(env.get("OAUTH_ALLOWED_GROUPS", ""))
    admin_users = csv(env.get("OAUTH_ADMIN_USERS", ""))

    try:
        refresh_seconds = int(env["REFRESH_EVERY_SECONDS"])
    except ValueError as exc:
        raise ValueError("REFRESH_EVERY_SECONDS must be an integer.") from exc

    spawner_context = {
        "NAMESPACE": env.get("HUB_NAMESPACE", "ndp-jhub") or "ndp-jhub",
        "HUB_EXISTING_SECRET": env["HUB_EXISTING_SECRET"],
        "KEYCLOAK_BASE_URL": keycloak_base,
        "NDP_EXT_VERSION": env["NDP_EXT_VERSION"],
        "USER_PERSISTENT_STORAGE_FOLDER": env["USER_PERSISTENT_STORAGE_FOLDER"],
        "AWS_ACCESS_KEY_ID": env["AWS_ACCESS_KEY_ID"],
        "AWS_SECRET_ACCESS_KEY": env["AWS_SECRET_ACCESS_KEY"],
        "MLFLOW_S3_ENDPOINT_URL": env["MLFLOW_S3_ENDPOINT_URL"],
        "MLFLOW_TRACKING_URI": env["MLFLOW_TRACKING_URI"],
        "MLFLOW_DEFAULT_USER_PASSWORD": env["MLFLOW_DEFAULT_USER_PASSWORD"],
        "AWS_BUCKET_NAME": env["AWS_BUCKET_NAME"],
        "CKAN_API_URL": env["CKAN_API_URL"],
        "WORKSPACE_API_URL": env["WORKSPACE_API_URL"],
        "REFRESH_EVERY_SECONDS": str(refresh_seconds),
    }
    rendered_spawner = Template(SPAWNER_TEMPLATE.read_text()).substitute(spawner_context).rstrip("\n") + "\n"
    OUTPUTS["spawner"].write_text(rendered_spawner)

    values_context = {
        "HUB_IMAGE_NAME": env["HUB_IMAGE_NAME"],
        "HUB_IMAGE_TAG": env["HUB_IMAGE_TAG"],
        "JUPYTERHUB_METRICS_API_KEY": env["JUPYTERHUB_METRICS_API_KEY"],
        "HUB_EXISTING_SECRET": env["HUB_EXISTING_SECRET"],
        "HUB_BASE_URL": hub_base,
        "HUB_DB_STORAGE_CLASS": env["HUB_DB_STORAGE_CLASS"],
        "JUPYTERHUB_PROXY_SECRET_TOKEN": env["JUPYTERHUB_PROXY_SECRET_TOKEN"],
        "USER_PERSISTENT_STORAGE_FOLDER": env["USER_PERSISTENT_STORAGE_FOLDER"],
        "SINGLEUSER_STORAGE_CLASS": env["SINGLEUSER_STORAGE_CLASS"],
        "INGRESS_CLASS_NAME": env["INGRESS_CLASS_NAME"],
        "INGRESS_HOSTS_YAML": yaml_block(ingress_hosts),
        "INGRESS_PATH_SUFFIX": env.get("INGRESS_PATH_SUFFIX", ""),
        "INGRESS_EXTRA_PATH": hub_base or "/",
        "INGRESS_TLS_YAML": "[]",
        "SPAWNER_PY_EMBEDDED": indent(rendered_spawner), # write indented spawner.py content
        "OAUTH_ALLOWED_GROUPS_YAML": yaml_inline(allowed_groups),
        "OAUTH_ADMIN_USERS_YAML": yaml_inline(admin_users),
        **oauth_urls,
    }
    rendered_values = Template(VALUES_TEMPLATE.read_text()).substitute(values_context)
    for key in ("values", "config"):
        OUTPUTS[key].write_text(rendered_values)

    rel_env = env_path.relative_to(REPO_ROOT)
    rel_outputs = ", ".join(str(OUTPUTS[name].relative_to(REPO_ROOT)) for name in ("values", "config", "spawner"))
    print(f"Wrote {rel_outputs} using {rel_env}")


if __name__ == "__main__":
    main()
