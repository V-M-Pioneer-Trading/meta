# Data moves to MongoDB Atlas one service at a time, signed in as the host's AWS role

The production host has under 2 GiB of memory and already ran several database engines, so a new service was not to add another. market-service, new and empty, was the first on a MongoDB Atlas free cluster (meta#387, meta#478); each service gets its own database, and it signs in as the host's AWS role (`MONGODB-AWS`), so there is no password to keep. agent-service and navigation-service are to follow; auth-service stays on SQLite and automation-service on Postgres (meta#570).

## Considered Options

1. A database user with a password in SSM. Lost: a secret to keep and rotate.
2. Moving every service. Lost: auth-service holds the vault and must keep working while Atlas is unreachable, and automation-service's event log alone does not fit the free tier's 512 MB.
3. **Atlas with the host's role, one service at a time (chosen).**

## Consequences

Every container on the host can use the role, so databases are separated by name, not by credentials. The free tier has no backups. A service whose data is on Atlas loses it for as long as Atlas is unreachable.

Source: meta#387
Source: meta#478
Source: meta#570
