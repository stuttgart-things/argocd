# cicd/argo-cd

A cluster's **own** Argo CD, installed by the central one
([stuttgart-things#5364](https://github.com/stuttgart-things/stuttgart-things/issues/5364)).
The central Argo CD keeps delivering the platform; the local one runs what its
root Application points at, typically Kargo stages, whose `argocd-update` step
needs Argo CD in the same cluster.

On Flux clusters the same Argo CD comes from flux `cicd/platform/components/argo-cd`
(+ `argo-cd-oidc`); this is the counterpart for clusters without Flux
(ClusterStack). Both pin the same argo-helm chart version.

## Layout

```
cicd/argo-cd/
├── install/    app-of-apps — Application "argo-cd" (argo-helm OCI chart, wave 0),
│               plus the siblings below
├── secrets/    argocd-secret, OIDC Secret, repo-creds from Vault via ESO; rendered BY install (wave -10)
├── root/       the local Argo CD's root Application, created in the cluster's
│               argocd namespace; rendered BY install (wave 10)
├── httproute/  plain Helm chart — Gateway API HTTPRoute to argocd-server:80
└── README.md
```

Consumers: `platforms/cicd/appset-argo-cd.yaml` and
`appset-argo-cd-httproute.yaml`, opt-in with the cluster label
`cicd-platform/argocd: "true"`.

## install/ values

| Value | Default | Meaning |
|---|---|---|
| `project` | `default` | AppProject (central Argo CD) of the rendered Applications |
| `applicationName` | `argo-cd-<sha8(server)>` | name of the rendered Applications (siblings get `-secrets`, `-root`) |
| `destination.server` / `.namespace` | in-cluster / `argocd` | the cluster that gets its own Argo CD |
| `chartVersion` | `10.20.4` | argo-helm `argo-cd` (renovate) |
| `hostname` | `argocd.example.com` | `global.domain` and `url`; redirect URI is `https://<hostname>/auth/callback` |
| `installationID` | `""` | argocd-cm `installationID`. Set it: the central Argo CD manages resources on the same cluster |
| `adminEnabled` | `true` | local `admin`. The AppSet sets `false` (ZITADEL only, break-glass = kubectl) |
| `oidc.issuer` | `""` | ZITADEL issuer; empty = no OIDC |
| `oidc.name` | `Zitadel` | login button |
| `oidc.secretName` | `argocd-oidc-zitadel` | Secret with `clientID`, `clientSecret`, referenced as `$<name>:clientID` / `:clientSecret` (Argo CD resolves references in the whole `oidc.config`) |
| `oidc.rolesClaim` | `argocd_roles` | RBAC scope (list claim from the ZITADEL action) |
| `oidc.adminRole` / `.readonlyRole` | `argocd-admin` / `argocd-reader` | mapped to `role:admin` / `role:readonly`; `policy.default` is empty |
| `oidc.caConfigMap` / `.caKey` | `cluster-trust-bundle` / `trust-bundle.pem` | CA for the issuer (`SSL_CERT_FILE` on argocd-server); empty = system roots |
| `secrets.clusterSecretStoreName` | `""` | ClusterSecretStore; empty = no `secrets` sibling |
| `secrets.serverVaultSecretName` | `""` | Vault entry with `serverSecretKey` → `argocd-secret` (`server.secretkey`); set together with a store, the upstream chart no longer creates `argocd-secret` |
| `secrets.oidcVaultSecretName` | `""` | Vault entry with `client_id`, `client_secret` (ZitadelOidcClient) → `oidc.secretName` |
| `secrets.repoCredsSecretStoreName`, `secrets.repoCredsVaultSecretName` | `""` | shared Vault entry with `gitToken` (read-only GitHub PAT) → repo-creds `repo-creds-github` for `secrets.repoCredsUrl` (default `https://github.com/stuttgart-things`); both empty = public repos only |
| `root.name` | `root` | root Application in the local Argo CD |
| `root.repoURL` / `.targetRevision` / `.path` | `""` / `main` / `""` | what the local Argo CD runs (directory, recursive); empty path = no root |
| `catalog.repoURL` / `.targetRevision` | this repo / `""` | where `secrets/` and `root/` are read from; required once either is on |
| `extraValues` | `{}` | deep-merged into the upstream values |
| `syncPolicy` | automated | of every rendered Application |

Notifications and Dex are off; the ApplicationSet controller stays on.

## Cluster annotations read by the AppSet

| Annotation (`cicd-platform.stuttgart-things.com/…`) | From | Effect |
|---|---|---|
| `argocd-secret-store`, `argocd-secret-key` | derived by the ClusterStack (AppSecretProfile `argocd`, mount `cicd`) | `secrets` sibling, behind the gate label `cicd-platform.stuttgart-things.com/secrets-config` |
| `shared-argocd-git-secret-store`, `shared-argocd-git-secret-key` | derived by the ClusterStack (AppSecretProfile `argocd`, key `gitToken: {shared: argocd-git}`) | repo-creds for the GitHub org, so the root Application can read a private repo |
| `argocd-oidc-issuer` | the order | OIDC on; Vault entry `<argocd-secret-key>-oidc` |
| `argocd-root-path`, `argocd-root-repo` | the order | root Application; repo defaults to stuttgart-things/stuttgart-things |
