# platforms/cicd

CI/CD platform bundle: `ApplicationSet`s on the management cluster that fan out CI/CD-adjacent catalog entries to every cluster labelled as a CI/CD target.

All ApplicationSets share one cluster selector — the ArgoCD cluster `Secret` must carry:

```
cicd-platform: "true"
```

Catalog entries rendered:

| ApplicationSet       | Catalog path                  | Workload namespace | Notes |
|---|---|---|---|
| `openebs-cicd`       | `infra/openebs/install`        | `openebs`          | Storage prerequisite — provisions `openebs-hostpath` and annotates it as the cluster default SC |
| `dapr-cicd`          | `cicd/dapr/install`            | `dapr-system`      | Dapr control-plane |
| `kro-cicd`           | `cicd/kro/install`             | `kro-system`       | kro (Kube Resource Orchestrator); inner sync uses `Replace=true` for CRDs |
| `argo-rollouts-cicd` | `cicd/argo-rollouts/install`   | `argo-rollouts`    | Progressive-delivery controller |
| `crossplane-cicd`    | `cicd/crossplane/install`      | `crossplane-system`| Crossplane core (chart `2.2.1`, args include `--enable-operations` for the alpha Operations / CronOperations / WatchOperations APIs). Providers installed via `crossplane-providers-cicd`; functions/configurations are separate charts under `cicd/crossplane/` — opt in per cluster via follow-up Applications |
| `crossplane-providers-cicd` | `cicd/crossplane/providers` | `crossplane-system`| Crossplane Providers (defaults: provider-helm, provider-kubernetes, provider-opentofu). Shares the `cicd-platform/crossplane` opt-out key with `crossplane-cicd` |
| `crossplane-provider-configs-cicd` | `cicd/crossplane/provider-configs` | `crossplane-system`| Crossplane ProviderConfigs (defaults: helm + kubernetes pointed at the local cluster via `InjectedIdentity`). Shares the `cicd-platform/crossplane` opt-out key with `crossplane-cicd` |
| `kargo-cicd`         | `cicd/kargo/install`           | `kargo`            | Kargo control-plane. `api.host` is derived from the cluster's `clusterbook.stuttgart-things.com/fqdn` annotation (→ `kargo.<fqdn>`) so install + HTTPRoute + cert + cookie-Host check line up |
| `kargo-httproute-cicd` | `cicd/kargo/httproute`       | `kargo`            | Gateway API `HTTPRoute` exposing the kargo API. **Additionally gated on** `clusterbook.stuttgart-things.com/allocation-ip` being present — only clusterbook-registered clusters have the `<cluster>-gateway` Gateway and `<cluster>-gateway-tls` wildcard cert this route consumes. Non-clusterbook clusters in the cicd platform get kargo installed but no HTTPRoute (bring your own Gateway) |
| `tekton-cicd`        | `cicd/tekton/operator`         | `tekton-operator`  | Tekton operator (control plane for the rest) |
| `tekton-config-cicd` | `cicd/tekton/config`           | `tekton-pipelines` | `TektonConfig` CR, profile `all` (Pipelines + Triggers + Dashboard + Chains + Results), dashboard **read-only** (the route has no authentication in front of it). Uniform across clusters today; per-cluster override via cluster-Secret annotation can be added when needed |
| `tekton-dashboard-httproute-cicd` | `cicd/tekton/dashboard-httproute` | `tekton-pipelines` | Gateway API `HTTPRoute` exposing `tekton-dashboard:9097` on `tekton.<cluster-fqdn>`. **Additionally gated on** `clusterbook.stuttgart-things.com/allocation-ip` — clusterbook clusters only (same reason as `kargo-httproute-cicd`) |
| `machinery-cicd` | `apps/machinery/install` | `machinery` | App-of-apps rendering the machinery resource dashboard + gRPC `ResourceService` (workload + config + RBAC + HTTPRoute + GRPCRoute) on `machinery.<cluster-fqdn>` / `machinery-grpc.<cluster-fqdn>`. **Additionally gated on** `clusterbook.stuttgart-things.com/allocation-ip` — needs the `<cluster>-gateway` Gateway and `<cluster>-gateway-tls` wildcard cert, so clusterbook clusters only |
| `crossplane-configs-flux-cicd` | `cicd/crossplane/configs` + `profiles/flux.yaml` | `crossplane-system` | **Opt-in** (`cicd-platform/crossplane-configs-flux: 'true'`): the flux-family `ghcr.io/stuttgart-things/crossplane/*` Configurations INSTEAD of the default list — `crossplane-configs-cicd` skips such a cluster. One family per cluster |
| `crossplane-cap-<cap>-cicd` (5 AppSets) | `cicd/crossplane/capabilities` | `crossplane-system` | **Opt-in** per capability (`cicd-platform/crossplane-cap-{vspherevm,proxmoxvm,ansible-run,packer,harvester-vm}: 'true'`). OCI charts `ghcr.io/stuttgart-things/charts/*` with ESO credentials; skipped where the old `cicd-platform/crossplane-{vspherevm,proxmoxvm,ansible}` label is set |
| `clusterbook-operator-cicd` | `apps/clusterbook-operator/install` | `clusterbook-system` | **Opt-in** (`cicd-platform/clusterbook-operator: 'true'`), and only on the cluster that hosts Argo CD — the one opt-in component here besides the two above and komoplane |
| `komoplane-cicd` | `cicd/komoplane/install` | `komoplane` | Read-only Crossplane UI (chart `0.1.8`) + HTTPRoute `komoplane.<fqdn>` when the clusterbook fqdn annotation exists. **Opt-in** (`cicd-platform/komoplane: 'true'`) because it has NO authentication; shares the `cicd-platform/crossplane` opt-out |
| `dapr-workflows-cicd` | `cicd/dapr-workflows/install` | `dapr-redis`, `backstage-workflows`, `cluster-build-watch` | **Opt-in** (`cicd-platform/dapr-workflows: 'true'`). App-of-apps: redis state store, ESO secrets from the store in annotation `cicd-platform.stuttgart-things.com/secret-store` (required), and per value label the backstage template-execution worker (`cicd-platform/template-execution`) and cluster-build-watch (`cicd-platform/cluster-build-watch`), each with its kro trigger RGD. Needs dapr + kro. See [`cicd/dapr-workflows`](../../cicd/dapr-workflows/README.md) |
| `harbor-cicd` | `cicd/harbor/install` | `harbor` | **Opt-in** (`cicd-platform/harbor: 'true'`), clusterbook clusters only. Official goharbor chart (not Bitnami, whose images are frozen) with HTTPRoute `harbor.<fqdn>`; every value an AppSecretProfile can generate, htpasswd built by ESO, token key by cert-manager — renders deterministically. See [`cicd/harbor`](../../cicd/harbor/README.md) |
| `zot-cicd` | `cicd/zot/install` | `zot` | **Opt-in** (`cicd-platform/zot: 'true'`), clusterbook clusters only. zot registry, HTTPRoute `zot.<fqdn>`, anonymous pull + htpasswd push. See [`cicd/zot`](../../cicd/zot/README.md) |
| `argo-workflows-cicd` | `cicd/argo-workflows/install` | `argo-workflows` | **Opt-in** (`cicd-platform/argo-workflows: 'true'`), clusterbook clusters only. argo-helm chart `2.0.13`, server UI on HTTPRoute `workflows.<fqdn>`, auth mode `client` (bearer token) unless annotation `cicd-platform.stuttgart-things.com/argo-workflows-auth-mode: server` -- no login at all, test clusters only. No artifact repository by default. See [`cicd/argo-workflows`](../../cicd/argo-workflows/README.md) |
| `argo-events-cicd` | `cicd/argo-events/install` | `argo-events` | **Opt-in** (`cicd-platform/argo-events: 'true'`). argo-helm chart `2.4.27`, CRDs + controller only -- EventBus/EventSources/Sensors are user content, no route. See [`cicd/argo-events`](../../cicd/argo-events/README.md) |
| `github-arc-cicd` | `cicd/github-arc/install` | `arc-systems`, `arc-runners` | **Opt-in** (`cicd-platform/github-arc: 'true'`), and only where `cicd-platform/crossplane` is not `'false'`. GitHub Actions runners via the crossplane-configurations packages `github-arc-controller` + `github-runner-set` (ARC `0.15.0`): Configurations, then a `GithubArcController` and one `GithubRunnerSet` per repository in annotation `cicd-platform.stuttgart-things.com/github-runner-repos` (comma-separated, `runs-on: ghr-<repo>-<cluster>`). PAT from the store in `github-arc-secret-store` (fallback `secret-store`, required), entry `github-arc-secret-key` (default `_github-arc`), property `github_token`. See [`cicd/github-arc`](../../cicd/github-arc/README.md) |

**Ordering:** `openebs-cicd` carries sync-wave `-10`, the others wave `0`. As noted in `platforms/network`, sync-wave on top-level Applications is informational (each ApplicationSet fires independently). Convergence on fresh clusters relies on each component's `syncPolicy.retry` — e.g. dapr scheduler PVCs stay `Pending` until OpenEBS installs the default StorageClass, then Argo re-syncs dapr.

`project: '{{ .name }}'` on every generated Application — the `AppProject` named after the cluster must exist first (see [`config/cluster-project`](../../config/cluster-project/), driven by the `cluster-projects` ApplicationSet on clusters labelled `auto-project=true`).

## Install

Bootstrap the platform itself (one-shot, on the management cluster):

```bash
kubectl apply -f platforms/cicd/application.yaml
```

That creates an `Application` named `cicd-platform` pointing at this directory. Argo renders the `kustomization.yaml` here, which applies the two ApplicationSets into the `argocd` namespace. They become active as soon as a cluster Secret is labelled `cicd-platform: "true"`.

Alternatively, apply the bundle directly without the outer Application:

```bash
kubectl apply -k https://github.com/stuttgart-things/argocd.git/platforms/cicd?ref=main
```

`application.yaml` is intentionally **not** listed in `kustomization.yaml` — the bootstrap Application must not manage itself.

## Per-cluster prerequisites

Some components need Secrets that can't live in Git. Create these on the target cluster **before** or **just after** enrolling it — missing ones leave the corresponding inner Application stuck in `ComparisonError` / `SyncFailed`.

### `kargo-admin` (required when enrolling kargo)

The upstream kargo chart refuses to render without an admin password hash + token signing key. This platform sets `api.secret.name: kargo-admin`, which tells the chart to suppress its own Secret template and consume an existing Secret by that name in the `kargo` namespace. You create that Secret per cluster.

**Keys the Secret must carry:**

| Key                              | Format                                                         |
|---|---|
| `ADMIN_ACCOUNT_PASSWORD_HASH`     | bcrypt, `$2a$` variant (NOT `$2y$`)                            |
| `ADMIN_ACCOUNT_TOKEN_SIGNING_KEY` | random, 32 chars                                                |

**Minimal recipe (kubectl against the target cluster):**

```bash
# bcrypt the admin password — use htpasswd, or python3 -c "import bcrypt; ..."
PASSWORD_HASH=$(htpasswd -bnBC 10 "" '<your-password>' | tr -d ':\n' | sed 's/$2y/$2a/')
TOKEN_SIGNING_KEY=$(openssl rand -base64 29 | tr -d '=+/' | head -c 32)

kubectl create namespace kargo --dry-run=client -o yaml | kubectl apply -f -
kubectl -n kargo create secret generic kargo-admin \
  --from-literal=ADMIN_ACCOUNT_PASSWORD_HASH="$PASSWORD_HASH" \
  --from-literal=ADMIN_ACCOUNT_TOKEN_SIGNING_KEY="$TOKEN_SIGNING_KEY"
```

Python bcrypt fallback if `htpasswd` isn't available:

```bash
PASSWORD_HASH=$(python3 -c 'import bcrypt; print(bcrypt.hashpw(b"<your-password>", bcrypt.gensalt(rounds=10)).decode().replace("$2b$","$2a$"))')
```

**For prod / multi-cluster fleets**, replace `kubectl` with External Secrets Operator (syncs from Vault / AWS / GCP Secret Manager), Argo CD Vault Plugin, or a SOPS-encrypted overlay — whichever your threat model calls for. The appset stays the same; only *how* `kargo-admin` gets onto the cluster changes.

**Rotation:** replace the Secret and `kubectl -n kargo rollout restart deploy kargo-api`. The Secret is only read at pod start.

### Kargo OIDC login (optional)

Off unless the cluster Secret carries an issuer. Kargo's clients are public
(PKCE), so the IDs are not secrets; they still come from Vault, through the
cluster's ClusterSecretStore, so no cluster-specific ID lives in git
(`cicd/kargo/install` `oidc.vault`, see `cicd/kargo/README.md`).

| Annotation on the cluster Secret | Default | Meaning |
|---|---|---|
| `cicd-platform.stuttgart-things.com/kargo-oidc-issuer` | *(empty = off)* | OIDC issuer, `https://…` without trailing slash |
| `cicd-platform.stuttgart-things.com/kargo-oidc-secret-store` | *(empty)* | ClusterSecretStore to read the client IDs through; required once an issuer is set |
| `cicd-platform.stuttgart-things.com/kargo-oidc-client-id-entry` | `<cluster>-kargo-oidc` | Vault entry with the web client's ID (property `client_id`) |
| `cicd-platform.stuttgart-things.com/kargo-oidc-cli-client-id-entry` | *(empty = no CLI client)* | Entry of a native client for `kargo login --sso --port <port>` |

Roles are mapped from the `argocd_roles` claim (`argocd-admin` → admin,
`argocd-reader` → viewer). The local admin (`kargo-admin`) stays as
break-glass. A changed client ID needs `kubectl -n kargo rollout restart deploy kargo-api`.

## Per-cluster opt-out

Default behaviour: labelling a cluster with `cicd-platform: "true"` enrols it in **all** three components. To skip a single component on a specific cluster, add a per-component label on that cluster's `Secret` in the `argocd` namespace:

| Label on the cluster Secret                    | Effect on that cluster |
|---|---|
| `cicd-platform/openebs: "false"`               | Skip `openebs-cicd`       |
| `cicd-platform/dapr: "false"`                  | Skip `dapr-cicd`          |
| `cicd-platform/kro: "false"`                   | Skip `kro-cicd`           |
| `cicd-platform/argo-rollouts: "false"`         | Skip `argo-rollouts-cicd` |
| `cicd-platform/crossplane: "false"`            | Skip `crossplane-cicd`, `crossplane-providers-cicd` **and** `crossplane-provider-configs-cicd` (shared key) |
| `cicd-platform/kargo: "false"`                 | Skip `kargo-cicd` **and** `kargo-httproute-cicd` (shared key) |
| `cicd-platform/tekton: "false"`                | Skip `tekton-cicd`, `tekton-config-cicd` **and** `tekton-dashboard-httproute-cicd` (shared key) |
| `cicd-platform/machinery: "false"`             | Skip `machinery-cicd` |

Semantics: each ApplicationSet selector is `cicd-platform=true` AND `cicd-platform/<component> NotIn ["false"]`. Absent label = included (default). Only the explicit string `"false"` opts out.

If the cluster is managed by `clusterbook-operator`, add the label to the `ClusterbookCluster` CR's `spec.labels` — the operator propagates it onto the Argo Secret on the next reconcile.

### Opt-out and teardown

The app-of-apps ApplicationSets here — `appset-crossplane`, `-kro`, `-tekton`, `-dapr`, `-kargo`, `-argo-rollouts`, `-openebs` — deliberately do **not** set `spec.syncPolicy.preserveResourcesOnDeletion`. What that flag preserves for an app-of-apps parent are child `Application` CRs, not workloads. Preserving them leaves orphans in the `argocd` namespace that outlive a deregistered cluster and then block its `proj-<cluster>` from finalizing (#324).

Without the flag the parent Application carries `resources-finalizer.argocd.argoproj.io`, so deleting it collects the child Application with it. That cascade never reaches the target cluster: the parent's own destination is `https://kubernetes.default.svc` / `argocd`, and the child Application renders no finalizer of its own — so the deletion stops at the `Application` CR and never touches CRDs, namespaces, StorageClasses or DaemonSets.

**What a cluster loses on opt-out is not the workloads but ArgoCD's management of them.** They keep running exactly as deployed; there is just no more self-heal, drift correction or upgrade. Clean-up stays manual: `kubectl delete ns <namespace>` (or equivalent) on the target cluster if you want the resources gone.

`appset-machinery.yaml` needed a second step. `apps/machinery/install` renders its five child Applications **with** a `resources-finalizer` — deliberately, because the same chart backs `platforms/machinery-pr-preview`, where a closed PR has to take its whole namespace with it. Dropping that finalizer outright would have broken preview teardown, so it became a chart value instead:

| Consumer | `cascadingDelete` | On delete |
|---|---|---|
| `platforms/machinery-pr-preview` | `true` (chart default) | Prunes the workloads — full teardown on PR close |
| `appset-machinery.yaml` (this platform) | `false` | Leaves the workloads, deletes only the `Application` |

With the finalizer gone from the children here, the flag could go too, and machinery now behaves like the other seven: an opt-out stops ArgoCD from managing it, and a teardown against a deregistered cluster has nothing left to prune, so nothing hangs in `Terminating`.

ApplicationSets that roll out workloads rather than Applications keep the flag, where it does what it says: `appset-crossplane-providers`, `-configs`, `-functions`, `-provider-configs`, `appset-crossplane-platform-baseline`, `appset-cxp-*`, `appset-tekton-config`, `appset-kargo-httproute`, `appset-tekton-dashboard-httproute`.

## Adding a catalog entry

1. Drop a new `appset-<name>.yaml` in this directory following the dapr/kro template (same cluster selector, path pointing at the new catalog entry's `install/` chart).
2. Add the filename to `kustomization.yaml`.
3. Commit — the `cicd-platform` Application self-heals and reconciles.

## Crossplane: baseline vs. capabilities

The crossplane management-cluster config is split along **two independent axes** so
that not every cxp cluster has to be identical:

- **env** (`env` label, e.g. `LabUL`) decides *which values* — endpoints, ESO
  stores, placement — via `vars/<env>.yaml`. This is the **configuration** axis,
  and it is *reusable*: every cluster in an env shares it.
- **capability** (a per-cluster opt-in label) decides *which components install at
  all* — vSphere provider config vs. ansible runtime vs. … This is the
  **selection** axis, driven by the cluster's *planned usage*.

Selection and configuration are kept separate: a label says *what* a cluster runs,
the env file says *how* it is configured for that env.

| ApplicationSet | Cluster selector | Monorepo source | Keyed by | Wave |
|---|---|---|---|---|
| `crossplane-platform-baseline-cicd` | `cicd-platform=true` AND `cicd-platform/crossplane != false` AND `cicd-platform/crossplane-baseline=true` (opt-**in**) | `crossplane/platform/baseline/*/vars/<env>.yaml` (Helm) | env | 0 |
| `crossplane-platform-<cap>-cicd` | `cicd-platform/crossplane-<cap>=true` (opt-**in**) | `crossplane/platform/capabilities/<cap>/vars/<env>.yaml` (Helm) | env | 1 |
| `crossplane-xrs-<cap>-cicd` | `cicd-platform/crossplane-<cap>=true` (opt-**in**) | `crossplane/xrs/<cap>/<env>/<cluster>/` (plain manifests) | **cluster** (grouped by env) | 2 |

A *capability* is one opt-in label (`cicd-platform/crossplane-<cap>`). Its platform
config (wave 1) is **env-keyed** — reusable across clusters in the env. Its XRs
(wave 2) are **cluster-keyed**, grouped by env — concrete instances belong to
exactly one cluster, so two clusters with the same capability in the same env each
own a separate `xrs/<cap>/<env>/<cluster>/` folder (no shared or duplicated
claims). The `<env>` level mirrors the platform tree and guards against misfiling:
a folder under the wrong env won't match the cluster. A cluster can hold a
capability with **no** XR folder: provider config installed, no instances declared
yet.

Capabilities are deliberately fine-grained — one concern each, so they compose:

| File | Capability | Label | XRs? |
|---|---|---|---|
| `appset-cxp-vspherevm.yaml` | build vSphere VMs (provider config + `NativeVsphereVM` XRs) | `cicd-platform/crossplane-vspherevm` | yes (cluster-keyed) |
| `appset-cxp-proxmoxvm.yaml` | build Proxmox VE VMs, native bpg (provider config + `NativeProxmoxVM` XRs) | `cicd-platform/crossplane-proxmoxvm` | yes (cluster-keyed) |
| `appset-cxp-ansible.yaml` | Ansible runtime (standalone; usable by other use cases) | `cicd-platform/crossplane-ansible` | no (platform-only) |

**Why per-capability appsets and not one wildcard with a dynamic label?** ArgoCD
`clusters` selectors only match *static* label keys, and a template can't skip an
app — so a component discovered dynamically from git can't be gated on a
dynamically-named label inside one appset. One appset per capability is the
idiomatic, implementable path (and mirrors every other `appset-*.yaml` here).

**Per-cluster Vault auth mount.** The ESO `ClusterSecretStore`s these charts
deploy authenticate via the cluster's *own* Vault k8s auth backend, named
`<cluster>-eso` — a **per-cluster** value that must not live in a per-env vars
file. The baseline and capability appsets inject it as a Helm parameter
(`vault.authMountPath` / `secretStore.authMountPath` = `{{ .name }}-eso`), which
overrides the vars-file fallback. This is what lets one `vars/<env>.yaml` safely
serve every cluster in the env.

### Monorepo layout this expects (`stuttgart-things` repo)

```
crossplane/
  platform/
    baseline/<chart>/vars/<env>.yaml      # opt-out, env-keyed (e.g. provider-kubeconfig)
    capabilities/<cap>/vars/<env>.yaml    # opt-in per capability, env-keyed (one chart per cap)
  xrs/
    <cap>/<env>/<cluster>/                 # plain manifests, opt-in per capability, CLUSTER-keyed (grouped by env)
```

> **Note:** the monorepo ships `labda` (dormant — no LabDA clusters yet) and
> `labul` (active) env content side by side; a cluster resolves only its own `env`
> label, so the two never interfere. A component with no `vars/<env>.yaml` for a
> cluster's env is simply skipped on that cluster (no error). XR folders are keyed
> by **owning cluster under its env** (e.g. `xrs/vspherevm/labul/test-k3s/`).

### Adding a capability

1. In the monorepo: add `crossplane/platform/capabilities/<cap>/` (a Helm chart
   with `vars/<env>.yaml`) and, if it has instances, `crossplane/xrs/<cap>/<env>/<cluster>/`.
2. Here: copy `appset-cxp-vspherevm.yaml` (platform + XRs) or `appset-cxp-ansible.yaml`
   (platform-only) → `appset-cxp-<cap>.yaml`, swap the label key + the monorepo
   paths, and add the file to `kustomization.yaml`.
3. Onboard a cluster: label its Secret `cicd-platform/crossplane-<cap>: "true"`
   (a use-case is just a preset of these labels applied at provisioning).

## Related

- [`cicd/dapr`](../../cicd/dapr/), [`cicd/kro`](../../cicd/kro/) — catalog entries rendered by these ApplicationSets.
- [`platforms/network`](../network/) — sibling platform bundle targeting clusterbook-registered classic clusters (different selector, different catalog entries).
