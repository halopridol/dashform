# dashform

Paperclip deployment using the pre-built Docker image.

## Quickstart

1. Copy the example env file and fill in the required values:

   ```sh
   cp .env.example .env
   ```

2. Generate a secret for `BETTER_AUTH_SECRET`:

   ```sh
   openssl rand -hex 32
   ```

3. Start the service:

   ```sh
   docker compose up -d
   ```

4. Open `http://localhost:3100` in your browser.

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `BETTER_AUTH_SECRET` | Yes | — | Random secret for auth. Generate with `openssl rand -hex 32` |
| `ANTHROPIC_API_KEY` | No | — | Enables Claude Code agent adapter |
| `OPENAI_API_KEY` | No | — | Enables Codex agent adapter |
| `PAPERCLIP_PORT` | No | `3100` | Host port to expose |
| `PAPERCLIP_PUBLIC_URL` | No | `http://localhost:3100` | External URL (set this if behind a proxy) |
| `PAPERCLIP_DATA_DIR` | No | `./data/paperclip` | Host path for persistent data |
| `USER_UID` / `USER_GID` | No | `1000` | Match your host UID/GID to avoid volume permission issues |

## Data persistence

All Paperclip data (embedded database, uploaded assets, agent workspaces) is stored in `./data/paperclip` by default. Override with `PAPERCLIP_DATA_DIR`.

## Image

`ghcr.io/paperclipai/paperclip:sha-d6b0678`
