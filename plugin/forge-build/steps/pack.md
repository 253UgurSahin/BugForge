# forge-build: pack

An optional part of `/forge-build`, only when the user asks for Docker. The ground rules, the levels and "show the result" live in its
`SKILL.md` and in `../forge/rules.md` (section 9: show the result; section 10: levels; the tables
are in `../forge/levels.md`): read them first. This part has no level. It changes how the app runs,
not what it shows, so of section 9 it does the first step and the last: it says which address
serves the app before and after, and hands that over at the checkpoint.

Reads `forge-work/plan.md` and the app. Writes into one folder, `docker/`: `Dockerfile`,
`docker-compose.yml`, `README.md` and, for laravel and static, `nginx.conf`. Outside it only `.dockerignore`
and the names the containers need in `.env.example`. A project that already has its
own Docker files keeps them where they are: work on those, and make no second set.

## What the templates give you

The templates sit in this skill's own `templates/` folder (in the skill pack, not the project's),
one folder per profile. Each was built and run with a real app (laravel with a prebuilt copy of
the `docker-php-ext-install` step: watch that step in its first build). They have: base images
pinned to major.minor, multi-stage builds, a non-root user in every image that runs, healthchecks,
`restart: unless-stopped`, the database on a named volume with no published port, secrets only
from `.env` through `env_file`, the app on `127.0.0.1` only (port `APP_PORT` in `.env`, default
8080), migrations on every start, mailpit for development mail (only with `COMPOSE_PROFILES=dev`
in `.env`), and a run guide for that profile. Compose commands run from the project folder, as
`docker compose -f docker/docker-compose.yml --env-file .env ...`.

| profile | services | health URL |
| --- | --- | --- |
| laravel | `web` (nginx) -> `app` (PHP-FPM) -> `db` (MariaDB), `worker` (queue) | `/up` |
| django | `app` (gunicorn + WhiteNoise) -> `db` (PostgreSQL; MariaDB in comments) | `/healthz` |
| next | `app` (Node, standalone build) -> `db` (PostgreSQL) | `/api/health` |
| static | `web` (nginx with the Vite build, SPA fallback) | `/` |

## Steps

1. **Check the start.** Read `Profile:` and `PWA:` in `forge-work/plan.md`. No plan.md (the user
   called this skill on its own): run `python3 ../forge-check/detect.py .`, propose the profile it
   names in plain words and let the user confirm it. It says `none`: tell the user and ask, using
   `../forge-plan/profiles.md`. `forge-work/security.md` must say `Verdict: PASS`; if it does not,
   run /forge-check secure first and go on only after its PASS. Note what serves the user's local
   address now (a dev server, an older stack on port 8080) and from which branch
   (`git branch --show-current`): the checkpoint says what serves it after.
2. **Copy the templates** (`Profile: other` has none: write the files yourself) from this skill's
   `templates/<profile>/` (a full path from this skill's base directory) into `docker/`:

   | template | becomes |
   | --- | --- |
   | `Dockerfile`, `docker-compose.yml`, `nginx.conf` (laravel and static) | `docker/`, the same names |
   | `dockerignore` | `.dockerignore`, in the project root: Docker and Podman both read it there |
   | `RUN.md` | `docker/README.md` |
   | `env.example` | its names added to `.env.example` |

   When a file exists, compare it with the
   template: keep the project's deliberate changes, add what the template has and the file lacks.
   Never overwrite without looking. Leave an existing `.env` alone: it holds the user's secrets.
3. **Fit them to the app.**
   - `name: app` at the top of `docker-compose.yml`: the app's own short lowercase name, since
     containers and volumes are named after it and two apps called `app` would share data.
   - The health URL from the table exists and answers 200 without a login.
   - `composer.lock` and `package-lock.json` (or `requirements.txt` with pinned versions) are
     committed: the images install from them.
   - Every environment variable the app reads at run time is in `.env.example` with a fake value,
     and every name in it is one the app or `docker-compose.yml` reads (`APP_PORT`). Build values
     (static `VITE_`, next `NEXT_PUBLIC_`) go in `.env.production`. No payments in plan.md: delete
     the Stripe lines. Secrets never go in the Dockerfile or the compose file.
   - laravel: `DB_CONNECTION=mariadb`; behind a proxy the app trusts it (`trustProxies` in
     `bootstrap/app.php`); the CSP in `nginx.conf` allows what the app loads, nothing more.
     `VITE_` values are build args like `VITE_APP_NAME`, the same in each service that builds.
   - django: the `config.wsgi` module in the Dockerfile is the project's; settings.py reads the
     names in `.env.example` and loads with only `DJANGO_SECRET_KEY` set (collectstatic runs at
     build time); `STATIC_ROOT = BASE_DIR / "staticfiles"` with WhiteNoise; `requirements.txt`
     has gunicorn, whitenoise and `psycopg[binary]`. MariaDB: swap in the commented lines.
     Behind the proxy: `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")` and
     `SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG`. The proxy redirects to HTTPS, so
     leave `SECURE_SSL_REDIRECT` off (silence `security.W008` with that reason); turned on, it needs
     `SECURE_REDIRECT_EXEMPT = [r"^healthz$"]` or the healthcheck is redirected and fails.
   - next: `output: "standalone"` in next.config; a `public/` and a `drizzle/` folder; migrations
     run from `instrumentation.ts` when the server starts:

     ```ts
     export async function register() {
       if (process.env.NEXT_RUNTIME === "nodejs") {
         const { migrate } = await import("drizzle-orm/node-postgres/migrator");
         const { db } = await import("./lib/db");
         await migrate(db, { migrationsFolder: "drizzle" });
       }
     }
     ```
   - static: Vite builds to `dist/`. A multi-page site without a router: the `try_files` line
     in `docker/nginx.conf` has a comment with the version to use.
   - `PWA: yes`: the files go where `../forge-plan/profiles.md` says. The laravel and static
     `nginx.conf` already serve `/sw.js` and the manifest uncached, the manifest with its type.
   - A scheduled job in plan.md's Actions table: a service with the same build, a `command:`, `env_file: .env`
     and `restart: unless-stopped`, like the laravel `worker`.
   - `docker/README.md`: fill in every `{{...}}`: the app's name; `{{app}}`, a short lowercase name for its
     backup folder; `{{First account}}`, how the first admin or owner account is made (django:
     `dc exec app python manage.py createsuperuser`); `{{Stripe webhook events}}`, the
     webhook URL path and the events the app handles. Delete what the app does not have (no
     payments: the Stripe line). A service you added goes in its logs and restore lines.
4. **Check the files.** `python3 ../forge-build/packcheck.py .` must exit 0 (nothing high or
   critical); it runs `../forge-build/composecheck.py` for the compose file. Fix medium and low
   findings too, or tell the user why one stays. A finding the user decides to keep gets
   `forge:allow` and the reason in a comment (in a Dockerfile: on the line above), never without
   their OK. Exit 2 means it could not read or check a file: fix that and run it again.
5. **Build and run it.** No `.env` yet: `cp .env.example .env` and set the development values (the
   comments in it say which). The `python3` line below gives every `change-me` (and laravel's empty
   `APP_KEY`) a new value without printing it; on a filled-in `.env` it changes nothing.

   ```sh
   python3 -c 'import base64, re, secrets
   text = re.sub("change-me", lambda m: secrets.token_hex(24), open(".env").read())
   key = "APP_KEY=base64:" + base64.b64encode(secrets.token_bytes(32)).decode()
   open(".env", "w").write(re.sub("(?m)^APP_KEY=$", lambda m: key, text))'
   alias dc='docker compose -f docker/docker-compose.yml --env-file .env'
   dc up -d --build --wait
   dc ps
   curl -fsS -o /dev/null -w '%{http_code}\n' http://localhost:8080/up   # the profile's health URL, on APP_PORT
   ```

   `python3 ../forge/envcheck.py` says which of Docker and Podman this machine has. With Podman
   write `podman` for `docker` and leave out `--wait` (`podman-compose` does not know it): run
   `dc ps` until the services are healthy. Neither installed, or not running: say so, leave the
   files as written and do not claim they were built.

   Every service `healthy` (the laravel worker: `running`) and the health URL gives 200. Then:
   - No secrets in the image (laravel, django, next): `dc exec app sh -c 'test ! -e .env &&
     test ! -e .npmrc && test ! -e auth.json && test ! -e forge-work && echo clean'`.
   - The headers: `python3 ../forge-check/headers.py http://localhost:8080/` (a passive check
     of your own container). laravel and static get them from `docker/nginx.conf`; django and next set
     them in the app (Django: the CSP middleware with `SECURE_CSP`; Next.js: `headers()` in
     next.config). Fix medium findings there.
   - Run the database backup commands from `docker/README.md` once. A failed dump still writes a small file,
     so check it: `gunzip -c ~/backups/<app>/db-*.sql.gz | grep -c 'CREATE TABLE'` prints more
     than 0. Then delete the file. Backups go outside the project, never into git or an image.
   - `dc down` when done. It keeps the data; `down -v` would delete it.

   A failure in the container files is fixed here. One in the app is a bug: it goes into
   `forge-work/bugs.md` and through the fix loop of /forge-check test (a failing test first), then back here.
   Never make the setup weaker to get it running: no root user, no published database port, no
   secret in the compose file.
6. **Commit.** Only on the work branch: `python3 ../forge/gitguard.py .` must exit 0.
   `python3 ../forge-check/secretscan.py .` must exit 0 first (the git-ignored `.env` is only a
   low note; a high one means git does not ignore it: fix `.gitignore`). Commit
   `pack: container setup (<profile>)`. Never commit `.env`.

## Output

In `docker/`: `Dockerfile`, `docker-compose.yml`, `README.md`, and `nginx.conf` for laravel and static; in the
root `.dockerignore`, and their names in `.env.example`. packcheck.py exits 0 and the stack ran healthy.

## Checkpoint

Tell the user in at most 5 plain lines: what runs (the services), that it started healthy and
answered on http://localhost:8080 (or the `APP_PORT` in `.env`) and how to start it again
(the command in `docker/README.md`), the branch it was built from, the
packcheck result (and the verdict of /forge-check secure when Step 1 ran it), and that `docker/README.md` explains
starting it, backups, updates and HTTPS on their own machine or server. Putting it online is their
step: forge never touches a server. Then wait for the user's go.

## Next

Done: pack is not a phase of /forge.
