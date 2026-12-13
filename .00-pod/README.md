# pod-zulip

[Zulip](https://github.com/zulip/zulip) built from the sources of this repository and deployed by Flux in the
Kubernetes of [pod-gitlab-ce](https://github.com/Adsdworld/pod-gitlab-ce).

## Deploy

In the `.env` of the stack:

```
FLUX_REPOS=https://github.com/Adsdworld/pod-zulip.git//.00-pod/k8s?ref=custom/13.5&oidc=/complete/oidc/
```

Then `docker compose up -d`. Zulip answers on `https://pod-zulip.<owner>.apps.k3s.$DOMAIN`, in the namespace `adsdworld-pod-zulip`.
The passwords of its services are generated in the cluster at the first installation.

## Create the organization

On the server, once the pod `zulip-0` is ready:

```bash
docker compose exec k3s-1 kubectl -n adsdworld-pod-zulip exec zulip-0 -c zulip -- \
  runuser -u zulip -- /home/zulip/deployments/current/manage.py generate_realm_creation_link
```

## Sign in with GitLab

With `oidc=/complete/oidc/` the stack makes the GitLab application and puts its identifiers in the Secret `stack-oidc`:
the sign-in page offers GitLab only, without password nor sign-up link, and a GitLab user who is invited, or any of them if the organization asks for no invitation, gets an account
at the first sign-in. Create the organization with the
email of your GitLab account to be its owner. Without the option, only the sign-in with an email is offered. A change of these settings takes effect when the pod
`zulip-0` is recreated.

## One organization for each group

With `groups=zulip:80` in `FLUX_REPOS`, the organization `<name>` answers on `zulip.<name>.apps.k3s.$DOMAIN`, once the
group is listed in the volume `apphosts` of the stack. Until GitLab creates them, an organization is created with
`manage.py create_realm <name> <email> <full name> --string-id <name>`.

With `provision=/api/pod/organizations`, GitLab creates these organizations itself, with a secret of the stack.

The members of a group enter its organization without invitation, its owners as organization owners, and blocking or removing a GitLab account deactivates its Zulip accounts.

## Branches

| Branch | Content |
|---|---|
| `upstream/13.5` | the tag `13.5` of Zulip, untouched |
| `custom/13.5` | the same, with our changes and `.00-pod/` |

A push on `custom/13.5` builds `ghcr.io/adsdworld/pod-zulip:custom-13.5` with
[docker-zulip](https://github.com/zulip/docker-zulip). The pod takes the new image when it is recreated.

## What does not exist yet

No outgoing email, no backups.
