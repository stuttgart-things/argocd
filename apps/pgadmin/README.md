# apps/pgadmin

pgAdmin for the databases ordered as `PostgresDB` (crossplane-configurations,
`database/postgres-db`) in a cluster's shared CloudNativePG cluster. One
instance per cluster: Postgres is only reachable inside it.

`install/` is a plain chart, deployed straight to the target cluster.

## What a user sees

After the OIDC login: their own databases and those of their teams, nothing to
set up. The password comes from Vault and is typed for each connection,
pgAdmin stores none.

- **Who may sign in:** users with `oidc.userRole` or `oidc.adminRole` in the list
  claim `oidc.rolesClaim`. The role is set again at every login.
- **Which databases:** those whose `owner` is in the list claim
  `oidc.ownersClaim`, e.g. `user:default/<name>` or `group:default/<team>`.
- **Administrator** is a role in pgAdmin. It gives no access to Postgres and does
  not show other owners' databases.

Changes of roles and teams apply at the next login.

## How the entries get there

The container `sync-servers` lists the ConfigMaps `<cluster>-<database>-claim`
in the namespace of the Postgres cluster every `syncIntervalSeconds`, and adds,
moves or removes only what changed. Users keep their own settings for an
entry. It may list ConfigMaps there, no Secrets. If the API server is away, the
entries stay.

A database kept after its order was deleted (`Orphan`) keeps its ConfigMap and
therefore its entry.

## Needs on the target cluster

| | |
|---|---|
| Shared Postgres | `postgres-cluster` >= v0.3.0 with `serverCertificate`, connections use `sslmode=verify-full` |
| Trust bundle | ConfigMap `trustBundle.configMap` in the namespace, with the CA of Postgres and of the issuer |
| External Secrets | an entry `oidc.remoteKey` with `client_id` and `client_secret` |
| OIDC client | redirect URI `https://<hostname>/oauth2/authorize`, code flow with PKCE, claims in the ID token |
| Cilium | for the network policy: the gateway in; Postgres, DNS, issuer and API server out |

ZITADEL sends roles as a map, pgAdmin reads strings and lists. The action
`pgadminAccess` in stuttgart-things (`zitadel-portal-config/pgadmin.tf`) builds
both claims. It sees the teams only if `oidc.scopes` asks for the `:aud` scope of
the project with the team roles.

## Values

See [`install/values.yaml`](install/values.yaml). Always set: `hostname`,
`gateway`, `oidc.issuer`, `oidc.scopes`, `oidc.secretStore`, `oidc.remoteKey`.

## Emergency

There is no local login. With `kubectl`:

```bash
kubectl -n pgadmin exec deploy/pgadmin -c pgadmin -- /venv/bin/python3 /pgadmin4/setup.py get-users
```

The volume holds settings and saved queries. Without it pgAdmin starts empty and
the database entries come back by themselves.
