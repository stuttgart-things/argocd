# cicd/argo-workflows

[Argo Workflows](https://argoproj.github.io/workflows/) from the argo-helm chart
(`argo-workflows` **2.0.13**, app v4.1.5), as an opt-in cicd platform
(`platforms/cicd/appset-argo-workflows.yaml`, gate `cicd-platform/argo-workflows`).

| Application | Source | Renders |
|---|---|---|
| `<app>` | `argoproj.github.io/argo-helm/argo-workflows` | CRDs (pre-sync hook Job, server-side apply), workflow controller, server UI, HTTPRoute on `hostname` via `gateway` -> `argo-workflows-server:2746` |

Renders nothing without `hostname` (lint and the catalog probe use the defaults).

## Auth

`authMode` (upstream `server.authModes`):

- **`client`** (default): the UI asks for a bearer token and every API call runs
  with that token's RBAC. For a lab cluster the quickest token is the server's
  own ServiceAccount (cluster-wide workflow rights), minted by someone who
  already has cluster access:

  ```bash
  echo "Bearer $(kubectl -n argo-workflows create token argo-workflows-server --duration=8h)"
  ```

  Paste the whole line, `Bearer ` included, into the login page.
- **`server`**: every call runs as the server's ServiceAccount. **Anyone who
  reaches the hostname can read, submit and delete workflows in every
  namespace** -- acceptable only on a test cluster behind a lab-internal
  gateway. Per cluster via annotation
  `cicd-platform.stuttgart-things.com/argo-workflows-auth-mode: server`.

- **`sso`** (on with `sso.issuer`, see below): the login page offers SSO via
  OIDC next to the token login.

### SSO login (ZITADEL)

`sso.issuer` set → the server runs the OIDC code flow itself, so the client
is **confidential**. ID and secret come from the Secret `sso.secretName`
(`argo-workflows-sso`, keys `client-id` / `client-secret`) in the server's
namespace: from Vault through `secrets.*` (below) or made by hand. `authMode`
stays as the second mode (`client`, so `Bearer` tokens keep working);
`authMode: server` together with SSO is rejected.

```yaml
sso:
  issuer: https://zitadel.example     # no trailing slash
secrets:
  clusterSecretStoreName: vault-cicd
  vaultSecretName: <cluster>-argo-workflows-sso
catalog:
  targetRevision: <the revision install comes from>
```

In stuttgart-things the client sits in ZITADEL's **`argocd` project**, like
Kargo's: whoever may run Argo CD may run Argo Workflows. Groups come from the
list claim `sso.groupsClaim` (`argocd_roles`, added by the zitadel-config
roots' action -- ZITADEL's own roles claim is a map). Redirect URI:
`https://<hostname>/oauth2/callback`.

**RBAC.** For each entry of `sso.roles` the chart creates the ServiceAccount
`argo-workflows-sso-<name>` in the server's namespace, with the rule
`'<group>' in groups`, its token Secret `<sa>.service-account-token`, and
ClusterRoleBindings to `clusterRole` and to `argo-workflows-sso-pods` (read
pods, their logs and events, for the UI). The server acts as the matching
ServiceAccount with the highest `precedence`; a user with none of the groups
gets no access. Default:

| ZITADEL role | ServiceAccount | ClusterRole |
|---|---|---|
| `argocd-admin` | `argo-workflows-sso-admin` (precedence 1) | `argo-workflows-admin` |
| `argocd-reader` | `argo-workflows-sso-viewer` (precedence 0) | `argo-workflows-view` |

The objects go through the upstream chart's `extraObjects`; an
`extraValues.extraObjects` replaces them.

**CA.** `sso.caConfigMap` (`cluster-trust-bundle`, key `trust-bundle.pem`) is
mounted as `SSL_CERT_FILE`. It replaces the system roots, so it must contain
them -- trust-manager's bundle does. Empty = system roots.

## Values

| Value | Default | Notes |
|---|---|---|
| `project`, `destination.*` | `default`, in-cluster/`argo-workflows` | |
| `applicationName` | `argo-workflows-<sha8(server)>` | |
| `cascadingDelete` | `false` | opt-out stops managing instead of deleting |
| `chartVersion` | `2.0.13` | renovate-tracked |
| `hostname` | `""` | required to render |
| `gateway.{name,namespace}` | `""` / `default` | name required to render |
| `authMode` | `client` | `client` or `server`, see above |
| `artifactRepository` | `{}` | upstream `artifactRepository` (s3/gcs/azure); empty = no default artifact repository |
| `sso.issuer` | `""` | OIDC issuer; empty = no SSO. See *SSO login* |
| `sso.secretName` | `argo-workflows-sso` | Secret with `client-id` / `client-secret` |
| `sso.groupsClaim` | `argocd_roles` | list claim with the user's groups |
| `sso.scopes` | `[openid, profile, email]` | |
| `sso.caConfigMap` / `caKey` | `cluster-trust-bundle` / `trust-bundle.pem` | issuer CA as `SSL_CERT_FILE`; empty = system roots |
| `sso.roles` | admin / viewer | group → ServiceAccount → ClusterRole, see *SSO login* |
| `secrets.clusterSecretStoreName` | `""` | non-empty renders the sibling Application `<name>-secrets` from [`secrets/`](#secrets) |
| `secrets.vaultSecretName` | `""` | Vault entry with `client-id` / `client-secret`; required once a store is named |
| `catalog.repoURL` / `targetRevision` | this repo / `""` | where `secrets/` is read from; the revision is required once a store is named |
| `extraValues` | `{}` | deep-merged over the computed upstream values (e.g. `controller.workflowNamespaces`) |
| `syncPolicy` | automated, SSA, retry 5 | |

No artifact repository by default: workflows that pass artifacts need an
`artifactRepositoryRef` or an inline repository. Credentials stay Secret
references (`accessKeySecret` etc.) in the workflow namespace.

Workflows run as the `default` ServiceAccount of their namespace unless they set
`serviceAccountName`. Upstream binds the executor Role to a ServiceAccount
`argo-workflow` only in `controller.workflowNamespaces` (default `[default]`)
and does not create that ServiceAccount (`workflow.serviceAccount.create:
false`) -- set both through `extraValues`.

## secrets/

One `ExternalSecret`, `argo-workflows-sso` (keys `client-id`, `client-secret`,
from the Vault entry's properties of the same names), rendered as a sibling
Application by `install` (sync-wave `-10`, ahead of the server) -- not meant
to be consumed directly. The server reads the Secret at start: after a
rotation, restart `argo-workflows-server`.
