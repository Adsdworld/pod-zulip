# pod-zulip

[Zulip](https://github.com/zulip/zulip) built from the sources of this repository and deployed by Flux in the
Kubernetes of [pod-gitlab-ce](https://github.com/Adsdworld/pod-gitlab-ce).

## Deploy

In the `.env` of the stack:

```
FLUX_REPOS=https://github.com/Adsdworld/pod-zulip.git//.00-pod/k8s?ref=custom/13.5
```

Then `docker compose up -d`. Zulip answers on `https://pod-zulip.<owner>.apps.k3s.$DOMAIN`, in the namespace `adsdworld-pod-zulip`.
The passwords of its services are generated in the cluster at the first installation.

## Create the organization

On the server, once the pod `zulip-0` is ready:

```bash
docker compose exec k3s-1 kubectl -n adsdworld-pod-zulip exec zulip-0 -c zulip -- \
  runuser -u zulip -- /home/zulip/deployments/current/manage.py generate_realm_creation_link
```

## Branches

| Branch | Content |
|---|---|
| `upstream/13.5` | the tag `13.5` of Zulip, untouched |
| `custom/13.5` | the same, with our changes and `.00-pod/` |

A push on `custom/13.5` builds `ghcr.io/adsdworld/pod-zulip:custom-13.5` with
[docker-zulip](https://github.com/zulip/docker-zulip). The pod takes the new image when it is recreated.

## What does not exist yet

No outgoing email, no sign-in with GitLab, no backups.
