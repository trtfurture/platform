# Private GitHub full-backup mirror

The application keeps its existing SQLite database and uploads directory. It does not ship a populated SQLite database in the source repository. On startup, if the runtime database is absent/empty, it can restore the newest verified full archive from a private GitHub Release. The application then creates complete snapshots (SQLite online backup + every uploaded file) and uploads them to the configured Release approximately once per minute. Three recent snapshots are retained.

## Render environment variables

- `GITHUB_BACKUP_TOKEN`: fine-grained PAT for the private backup repository.
- `GITHUB_BACKUP_REPOSITORY`: `OWNER/REPOSITORY`.
- `GITHUB_BACKUP_RELEASE_TAG`: defaults to `kenya-schools-live-backup`.

The token needs repository **Contents: Read and write** permission. Keep the repository private. Never commit the token.

## First deployment

1. Deploy this source with the GitHub variables configured. The application creates its normal empty schema if there is no remote snapshot yet.
2. Restore your current full Admin ZIP using the existing Admin restore function.
3. Allow the next successful mirror cycle and verify the Render log contains `SCHOOLS GitHub mirror verified`.
4. Do not consider the mirror established until a Release asset exists and its backup has been verified.

## Important consistency note

This is a periodic full-snapshot mirror, not synchronous per-transaction replication. The normal interval is about 60 seconds, so a sudden process/filesystem loss can lose changes made since the last confirmed GitHub upload. GitHub API failures are logged and retried; they are not silently reported as successful. A populated local database is never automatically overwritten on startup because row counts cannot prove that two databases contain the same records.

GitHub Release assets are used rather than ordinary Git files, avoiding Git's 100 MiB single-file limit. Keep the backup repository private and monitor its release assets and repository access.
