"""Keep pgAdmin's shared servers equal to the ordered databases.

Every ordered database has a ConfigMap <cluster>-<database>-claim with
`database` and `owner` (crossplane-configurations, postgres-db). Each becomes
one shared server in a group named after the owner. pgAdmin shows a user only
the groups in their owners claim.

Only differences are written: pgAdmin's own import replaces every server, and
users would lose their settings for it.
"""
import json
import os
import ssl
import sys
import time
import urllib.request

SUFFIX = '-claim'
CLUSTER = os.environ['POSTGRES_CLUSTER']
NAMESPACE = os.environ['POSTGRES_NAMESPACE']
SA = '/var/run/secrets/sync'
USER = os.environ['PGADMIN_DEFAULT_EMAIL']


def wanted():
    url = 'https://%s:%s/api/v1/namespaces/%s/configmaps' % (
        os.environ['KUBERNETES_SERVICE_HOST'],
        os.environ['KUBERNETES_SERVICE_PORT'], NAMESPACE)
    with open(SA + '/token') as f:
        req = urllib.request.Request(
            url, headers={'Authorization': 'Bearer ' + f.read().strip()})
    context = ssl.create_default_context(cafile=SA + '/ca.crt')
    with urllib.request.urlopen(req, context=context, timeout=20) as r:
        items = json.load(r)['items']
    return servers_from(items)


def servers_from(items):
    result = {}
    for item in items:
        name, data = item['metadata']['name'], item.get('data') or {}
        db, owner = data.get('database'), data.get('owner')
        if (name.startswith(CLUSTER + '-') and name.endswith(SUFFIX) and
                db and owner):
            result[db] = owner
    return result


def sync(servers):
    from pgadmin.model import db, Server, ServerGroup, SharedServer, User
    user = User.query.filter_by(username=USER, auth_source='internal').first()
    if user is None:
        raise RuntimeError('user %s does not exist yet' % USER)
    groups = {g.name: g for g in ServerGroup.query.filter_by(user_id=user.id)}
    have = {s.maintenance_db: s
            for s in Server.query.filter_by(user_id=user.id)}
    host = '%s-rw.%s.svc' % (CLUSTER, NAMESPACE)
    changes = []

    for name, server in have.items():
        if name not in servers:
            SharedServer.query.filter_by(osid=server.id).delete()
            db.session.delete(server)
            changes.append('- ' + name)

    for name, owner in servers.items():
        group = groups.get(owner)
        if group is None:
            group = groups[owner] = ServerGroup(user_id=user.id, name=owner)
            db.session.add(group)
            db.session.flush()
        server = have.get(name)
        if server is None:
            server = Server(user_id=user.id, maintenance_db=name)
            db.session.add(server)
            changes.append('+ %s (%s)' % (name, owner))
        elif server.servergroup_id != group.id:
            # A new owner: drop what the old one's users had of it.
            SharedServer.query.filter_by(osid=server.id).delete()
            changes.append('~ %s (%s)' % (name, owner))
        values = {
            'name': name, 'servergroup_id': group.id, 'host': host,
            'port': 5432, 'username': name, 'shared': True,
            'shared_username': name, 'db_res': name,
            'db_res_type': 'databases',
            # No sslrootcert: pgAdmin drops file paths for everyone but the
            # owner of the entry. PGSSLROOTCERT of the Deployment applies.
            'connection_params': {
                'sslmode': 'verify-full', 'connect_timeout': 10},
        }
        for key, value in values.items():
            if getattr(server, key) != value:
                setattr(server, key, value)

    db.session.commit()
    return changes


def main():
    sys.path.insert(0, '/pgadmin4')
    import config
    from pgadmin import create_app
    interval = int(os.environ['SYNC_INTERVAL_SECONDS'])
    while not os.path.exists(config.SQLITE_PATH):
        time.sleep(5)
    app = None
    while True:
        try:
            servers = wanted()
            app = app or create_app(config.APP_NAME + '-cli')
            with app.test_request_context():
                changes = sync(servers)
            for line in changes:
                print(line, flush=True)
            open('/tmp/synced', 'w').close()
        except Exception as e:
            # Keep what is there. Nobody loses an entry because the API server
            # was away.
            print('sync failed: %s' % e, file=sys.stderr, flush=True)
        time.sleep(interval)


if __name__ == '__main__':
    main()
