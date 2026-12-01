# infra/k10

Catalog entries for [Veeam Kasten K10](https://docs.kasten.io/): Kubernetes-native
backup/restore with a dashboard.

## Layout

```
infra/k10/
├── install/            app-of-apps: renders Application "k10" → charts.kasten.io/k10
│                       (+ "<name>-httproute"         when httpRoute.enabled)
│                       (+ "<name>-location-profile"  when locationProfile.enabled, sync-wave 5)
├── httproute/          plain chart: Gateway API HTTPRoute for the dashboard (/ → /k10/)
├── location-profile/   plain chart: S3 Location Profile + optional ExternalSecret for its credentials
└── README.md
```

## install/

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: k10
  namespace: argocd
spec:
  project: my-cluster
  source:
    repoURL: https://github.com/stuttgart-things/argocd.git
    targetRevision: main
    path: infra/k10/install
    helm:
      values: |
        project: my-cluster
        destination:
          server: https://<cluster-api>:6443
          namespace: kasten-io
        clusterName: my-cluster
        httpRoute:
          enabled: true
          hostname: k10.my-cluster.example.com
          gateway: { name: cilium-gateway, namespace: default }
        locationProfile:
          enabled: true
          bucket: k10
          endpoint: https://minio.example.com
          externalSecret:
            secretStore: { kind: ClusterSecretStore, name: openbao-cluster }
            remoteKey: k10
  destination:
    server: https://kubernetes.default.svc
    namespace: argocd
  syncPolicy:
    automated: { prune: true, selfHeal: true }
    syncOptions: [CreateNamespace=true, ServerSideApply=true]
```

Dashboard: `https://<hostname>/k10/`. With the default token auth, log in with
the token of a ServiceAccount bound to K10's roles. The chart (9.x) creates none
for people -- `k10-k10` from older Kasten docs does not exist:

```bash
kubectl -n kasten-io create serviceaccount k10-dashboard
kubectl create clusterrolebinding k10-dashboard-admin --clusterrole=k10-admin --serviceaccount=kasten-io:k10-dashboard
kubectl -n kasten-io create rolebinding k10-dashboard-ns-admin --role=k10-ns-admin --serviceaccount=kasten-io:k10-dashboard
kubectl -n kasten-io create token k10-dashboard --duration=24h
```

### install values reference

| Key | Default | Purpose |
|---|---|---|
| `applicationName` | `k10-<hash of server>` | Name of the rendered Application; children get `-httproute` / `-location-profile` |
| `project` | `default` | AppProject for all rendered Applications |
| `destination.server` / `namespace` | in-cluster / `kasten-io` | Target cluster + namespace (Profile and Secret live there too) |
| `catalog.repoURL` / `targetRevision` | this repo / `HEAD` | Where the children load their charts from |
| `chartVersion` | `9.0.12` | Upstream K10 chart (renovate-managed) |
| `clusterName` | `""` | Cluster name in the dashboard |
| `eula.accept` / `company` / `email` | `false` / `""` / `""` | Accept the EULA up front; with `accept: true` the schema requires company and email |
| `auth.tokenAuth.enabled` | `true` | Token login. Off with no other auth mode = an open dashboard. OIDC via `extraValues.auth.oidcAuth` |
| `caCertConfigMap.name` / `key` | `""` / `trust-bundle.pem` | CA bundle for an S3 endpoint with a lab cert. The ConfigMap must exist, or the pods do not start |
| `httpRoute.enabled` / `hostname` / `gateway` | `false` / `""` / `cilium-gateway`@`default` | HTTPRoute child; `hostname` required when enabled |
| `locationProfile.enabled` | `false` | Location Profile child |
| `locationProfile.name` / `bucket` / `endpoint` / `region` / `skipSSLVerify` | `s3` / — / — / `us-east-1` / `false` | Profile fields; bucket + endpoint required when enabled |
| `locationProfile.secretName` | `k10-s3-secret` | Secret (type `secrets.kanister.io/aws`) the Profile references |
| `locationProfile.externalSecret.enabled` | `true` | Materialise that Secret via ESO; off = provide it out of band |
| `locationProfile.externalSecret.secretStore.kind` / `name` | `ClusterSecretStore` / `""` | Store; `name` required when enabled |
| `locationProfile.externalSecret.remoteKey` | `k10` | Entry NAME under the store's mount (schema refuses `/data/`) |
| `locationProfile.externalSecret.accessKeyProperty` / `secretKeyProperty` | `access_key` / `secret_key` | Properties in the entry |
| `extraValues` | `{}` | Deep-merged into the upstream `valuesObject` |
| `syncPolicy` | automated + retry (10×, up to 5m) | Applied to all rendered Applications |

## Location Profile and StorageRepository

- The Profile CRD (`config.kio.kasten.io`) is not in the chart; K10 creates it
  at runtime. The Profile therefore carries
  `SkipDryRunOnMissingResource=true`, sits in its own Application at sync-wave 5,
  and the retry applies it once K10 is up.
- **StorageRepositories** (`repositories.kio.kasten.io`, aggregated API) are
  created by K10 from the Profile on the first backup/export. The API cannot
  create them, so they are not declared.
- K10 validates a Profile asynchronously. A Synced/Healthy Application does not
  mean the bucket is reachable. Check it with:

  ```bash
  kubectl get profiles.config.kio.kasten.io -n kasten-io          # VALIDATION Success|Failed
  kubectl get storagerepositories.repositories.kio.kasten.io -n kasten-io
  ```

## Related

- Flux equivalent: [`stuttgart-things/flux` — `infra/k10`](https://github.com/stuttgart-things/flux/tree/main/infra/k10)
  (base + `components/httproute` + `components/location-profile`).
- `infra/external-secrets` must be installed first if you use the ExternalSecret.
