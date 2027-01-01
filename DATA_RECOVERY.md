# Kenya Schools — SQLite and Render Free recovery contract

This project deliberately keeps the existing storage design: SQLite at
`storage/schools.sqlite`, uploads at `storage/uploads/`, Admin snapshots at
`storage/backups/`, and no paid Render disk or new database/storage provider.

## What the code now protects against

- There is one configured data directory. The app is pinned to the existing project `storage/` folder in production and no longer silently switches among `/var/data`, the checkout, and `/tmp`.
- When `storage/schools.sqlite` is missing or invalid, startup preserves the
  invalid file (if present) and tries the latest valid Admin full ZIP (including
  uploads), then a database-only Admin snapshot, then the checked-in
  `database.sqlite` seed. It also detects a valid-but-empty SQLite shell so it
  cannot mask the real recovery seed.
- If no valid database exists, startup fails closed. It will not silently create
  an empty application database.
- SQLite connections use full synchronous commits, foreign-key enforcement,
  a longer busy timeout, and a process-wide lock around writes and restores.
- A verified pre-migration SQLite snapshot is made once per release before
  schema changes run. Regular database snapshots are written to a temporary
  file, integrity-checked, foreign-key-checked, flushed, and atomically renamed.
  Automatic rotation no longer deletes older `schools-*.sqlite` snapshots.
- Full ZIP exports are validated before they are made available. Upload writes
  are staged and atomically renamed. Restore checks SQLite and foreign-key
  integrity before replacing the live DB.
- `render.yaml` uses the Free plan and declares no Render disk.

## Keep a backup that survives a Render Free rebuild/restart

Render Free does not provide persistent application-local filesystem storage.
The folders under `storage/` are still local to that service. Code cannot make
those same files survive a Render restart, spin-down or redeploy. The Admin
backup folder is not a separate durable location because it is on the same
filesystem.

The durable recovery snapshot for this no-new-storage design is the existing
GitHub project seed. After downloading **Admin → Full backup ZIP**, run this
from the project root on your computer:

```bash
python scripts/prepare_github_seed.py /path/to/kenya-schools-full-backup.zip
```

Then commit and push **both** `database.sqlite` and `seed_uploads/` together.
On a fresh Render Free instance, the app copies that verified seed to
`storage/schools.sqlite` and seeds missing upload files into `storage/uploads/`.

**Security:** the database can contain enquiries, messages, account data and
payment-related records. Only commit these seed files to a PRIVATE GitHub
repository. Never push a live database backup to a public repository.

## Important limit

This is a recovery workflow, not an automatic remote persistence service.
Records created after the last seed commit can still be lost when Render Free
recycles the local filesystem. Without a persistent filesystem or another
already-existing durable destination, there is no code-only way to guarantee
that every new write survives arbitrary Render restarts. Download and commit a
fresh full backup whenever new business data must be protected before the next
rebuild/restart.
