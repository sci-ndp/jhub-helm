jupyterhub:
  hub:
    image:
      name: ${HUB_IMAGE_NAME}
      tag: "${HUB_IMAGE_TAG}"
    extraEnv:
      JUPYTERHUB_METRICS_API_KEY: "${JUPYTERHUB_METRICS_API_KEY}"
    existingSecret: "${HUB_EXISTING_SECRET}"
    config:
      GenericOAuthenticator:
        oauth_callback_url: "${OAUTH_CALLBACK_URL}"
        authorize_url: "${KEYCLOAK_AUTHORIZE_URL}"
        token_url: "${KEYCLOAK_TOKEN_URL}"
        userdata_url: "${KEYCLOAK_USERDATA_URL}"
        logout_redirect_url: "${KEYCLOAK_LOGOUT_REDIRECT_URL}"
        username_claim: preferred_username
        userdata_params:
          state: state
        allow_all: False
        allowed_groups: ${OAUTH_ALLOWED_GROUPS_YAML}
        auto_login: True
        enable_auth_state: True
        admin_users: ${OAUTH_ADMIN_USERS_YAML}
        scope:
          - openid
      JupyterHub:
        authenticator_class: generic-oauth
    baseUrl: "${HUB_BASE_URL}"
    service:
      type: ClusterIP
      annotations: {}
      ports:
        nodePort:
      loadBalancerIP:
    deploymentStrategy:
      type: Recreate
    db:
      type: sqlite-pvc
      pvc:
        accessModes:
          - ReadWriteOnce
        storage: 10Gi
        storageClassName: "${HUB_DB_STORAGE_CLASS}"
    resources:
      limits:
        cpu: "2"
        memory: 1Gi
      requests:
        cpu: 100m
        memory: 512Mi
    networkPolicy:
      enabled: false
    # Extra Configurations
    extraConfig:

      default.py: |
${SPAWNER_PY_EMBEDDED}

  proxy:
    secretToken: "${JUPYTERHUB_PROXY_SECRET_TOKEN}"
    service:
      type: ClusterIP
    chp:
      resources:
        limits:
          cpu: "2"
          memory: 1Gi
        requests:
          cpu: 200m
          memory: 512Mi

  singleuser:
    uid: 1000
    fsGid: 100
    allowPrivilegeEscalation: true
    extraPodConfig:
      securityContext:
          fsGroupChangePolicy: "OnRootMismatch"
    cloudMetadata:
      blockWithIptables: false
    networkPolicy:
      enabled: false
    initContainers:
    - name: volume-permissions
      image: busybox
      command: ["sh", "-c", "chmod 777 -R /home/jovyan/work/${USER_PERSISTENT_STORAGE_FOLDER}"]
      volumeMounts:
        - mountPath: /home/jovyan/work/${USER_PERSISTENT_STORAGE_FOLDER}
          name: volume-{username}
    storage:
      extraLabels: {}
      capacity: 1Gi
      homeMountPath: /home/jovyan/work/${USER_PERSISTENT_STORAGE_FOLDER}
      dynamic:
        storageClass: "${SINGLEUSER_STORAGE_CLASS}"
        pvcNameTemplate: claim-{username}
        volumeNameTemplate: volume-{username}
        storageAccessModes: [ReadWriteOnce]

    startTimeout: 1200
    cpu:
      limit: 2
      guarantee: 1
    memory:
      limit: 4G
      guarantee: 4G
    extraResource:
      limits: {}
      guarantees: {}
    cmd: jupyterhub-singleuser
    defaultUrl: "/lab"

  scheduling:
    userScheduler:
      enabled: false
    userPlaceholder:
      enabled: false
  # prePuller relates to the hook|continuous-image-puller DaemonsSets
  prePuller:
    hook:
      enabled: false
    continuous:
      enabled: false

  ingress:
    enabled: true
    ingressClassName: "${INGRESS_CLASS_NAME}"
    hosts:
${INGRESS_HOSTS_YAML}
    pathSuffix: "${INGRESS_PATH_SUFFIX}"
    extraPaths:
      - path: "${INGRESS_EXTRA_PATH}"
        pathType: Prefix
        backend:
          service:
            name: proxy-public
            port:
              name: http
    tls: ${INGRESS_TLS_YAML}

  cull:
    enabled: true
    users: false
    removeNamedServers: false
    timeout: 3600
    every: 600
    concurrency: 10
    maxAge: 0
