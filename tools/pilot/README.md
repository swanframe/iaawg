# Pilot loop

Test the website pipeline end to end on a local WordPress, reset before every run, with a
full-page screenshot and automatic checks of every page. Used to compare a change with the
code before it (results in `_status.md`). Its data stays in `output/_pilot/` (gitignored):
WordPress credentials, the database snapshot, run reports and screenshots.

## One-time setup (Windows, XAMPP)

1. XAMPP with Apache and MySQL running. WordPress in `C:\xampp\htdocs\pilot`, database
   `db_pilot`, site URL `http://localhost/pilot`. Other paths: set `PILOT_WP_ROOT` and
   `PILOT_MYSQL` (path to `mysql.exe`).
2. Application passwords on a local site: add `define('WP_ENVIRONMENT_TYPE', 'local');` to
   `wp-config.php`. Permalinks: "Post name".
3. Theme Astra. Plugins, all active: Elementor, ElementsKit Lite (with its Header Footer
   module on), Smart Slider 3, Contact Form 7, and the four plugins in `wordpress-plugins/`.
4. Create an application password for an administrator, then write
   `output/_pilot/wp.json`:
   `{"wp_url": "http://localhost/pilot", "wp_username": "<admin>", "wp_app_password": "<app password>"}`
5. Take the snapshot every run starts from:
   `C:\xampp\mysql\bin\mysqldump.exe -u root db_pilot > output\_pilot\snapshot.sql`
6. API keys (OpenAI, Unsplash, Groq) come from the app's Settings page (`iaawg_settings.db`),
   as for a normal run.
7. Python packages from `requirements.txt` and `playwright install chromium`.

## Running

From the repo root, in Git Bash:

```bash
bash tools/pilot/run_cycle.sh <cycle> [options]   # aryaka, redis and splunk in turn
venv/Scripts/python.exe tools/pilot/summary.py <cycle> [<cycle> ...]   # table per cycle
venv/Scripts/python.exe tools/pilot/before_after.py <before_cycle> <after_cycle>
```

Options (passed to `pilot.py`):

- `--code <dir>`: run another version of the code, for example the baseline:
  `git worktree add ../iaawg-baseline 870ddd6`, then `--code ../iaawg-baseline`.
- `--redeploy`: deploy the saved output again, no LLM calls.
- `--from <cycle>`: replace `output/<brand>` with that cycle's saved output, then redeploy.
- `--no-activate`: do not activate the ElementsKit header/footer from the harness (the
  pipeline does it itself since this round; the baseline needs the harness to do it).
- `--no-home-extras`: turn off the Home product section and extra buttons.

Each run resets WordPress (database from the snapshot, uploads to the Recycle Bin), runs the
pipeline, and writes `output/_pilot/runs/<cycle>/<brand>/`: `pipeline.log` (with seconds
since start), one screenshot and text file per page, and `report.json` with the checks.
Splunk runs with the real-browser option because its site blocks headless browsers.
