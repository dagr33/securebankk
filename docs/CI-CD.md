# CI and GitOps setup

The supplied GitHub Actions workflow runs backend checks against PostgreSQL 16,
compiles the frontend and validates the Helm chart. On a successful push to
`main`, it builds each container, scans the native image with Trivy and publishes
multi-platform AMD64/ARM64 images to GHCR with immutable commit-SHA tags.

## Repository

Create your own `securebank-devops` GitHub repository and push this folder.
The workflow uses its normal `GITHUB_TOKEN`; repository content permissions are
read-only and the image job has package-write permission. No access token is
included in source. Do not commit `.env`.

An example repository `dagr33/securebank-devops` produces:

- `ghcr.io/dagr33/securebank-devops-api:FULL_COMMIT_SHA`
- `ghcr.io/dagr33/securebank-devops-web:FULL_COMMIT_SHA`

These are examples, not an existing repository or a completed publication.

The workflow intentionally fails for fixable HIGH/CRITICAL vulnerabilities.
Update the affected base image or locked dependency and rerun the pipeline.
Both architectures are built for publication; the Trivy gate scans the native
AMD64 image, not a separate ARM64 image.

## Staging configuration

Copy `charts/securebank/values-staging.example.yaml` to `values-staging.yaml`.
Replace all example values with your registry, the exact successful CI commit
SHA, hostname and TLS Secret. Set `cookieSecure=true` only when the browser uses
HTTPS, and list that exact origin in `config.allowedOrigins`.

Create the namespace and DB Secret using your own generated `.env`:

```bash
kubectl --context securebank create namespace securebank-lab-staging --dry-run=client -o yaml | kubectl --context securebank apply -f -
kubectl --context securebank -n securebank-lab-staging create secret generic securebank-db --from-env-file=.env
```

If the GHCR packages are private, create a `ghcr-pull` image pull Secret in that
namespace using credentials with permission to read those packages. Keep those
credentials outside Git. For public packages, remove `imagePullSecrets` from the
staging override.

## Argo CD

Argo CD must already be installed in your cluster. Copy
`gitops/application.example.yaml`, change `repoURL` to your real Git repository
and ensure `values-staging.yaml` is committed before applying the Application.
For a private repository, configure its credentials in Argo CD separately.

The Application starts with manual sync. After checking a successful deployment,
you can enable automated sync in Argo CD. CI publishes images; CD follows the
image tag committed in Git. Updating the Helm image tag and committing it is the
explicit promotion step. No bot silently pushes deployment changes into `main`.

Official references:

- https://docs.github.com/actions
- https://docs.docker.com/build/ci/github-actions/
- https://argo-cd.readthedocs.io/en/stable/getting_started/
- https://helm.sh/docs/
