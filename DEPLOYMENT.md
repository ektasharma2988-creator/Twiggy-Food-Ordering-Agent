# Twiggy deployment guide

## 1. Frontend

Set `VITE_API_BASE_URL` to the public deployed backend HTTPS origin:

```text
VITE_API_BASE_URL=https://your-twiggy-api.example.com
```

Build and serve:

```powershell
cd frontend
npm install
npm run build
npm run preview
```

Deploy `frontend/dist` to Vercel, Netlify or a static host. `vercel.json` provides SPA history rewrites.

## 2. Backend

Required environment variables:

- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM=HS256`
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60`
- `CORS_ORIGINS=https://your-frontend.example.com`
- `TWIGGY_API_URL=https://your-public-api.example.com`
- `GEMINI_API_KEY` optionally

Start:

```powershell
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $env:PORT
```

SQLite may be used for one instance and development. PostgreSQL is recommended for multi-instance production. Persist SQLite storage if SQLite is selected.

## 3. Remote MCP

Deploy a separate process/service or combined service route with:

```text
MCP_TRANSPORT=streamable-http
MCP_HOST=0.0.0.0
MCP_PORT=8011
TWIGGY_API_URL=https://your-public-api.example.com
```

Public MCP URL:

```text
https://your-mcp.example.com/mcp
```

The MCP endpoint requires an evaluation/customer JWT in `Authorization: Bearer <token>`.

## 4. Judge setup

1. Call `POST /api/eval/token` with a JSON profile.
2. Copy only the `token` value.
3. Configure MCP Inspector or an MCP-compatible VS Code client.
4. Transport: `Streamable HTTP`.
5. URL: deployed public `/mcp`.
6. Custom header: `Authorization: Bearer <token>`.
7. Connect and open Tools.

Judges will not see MCP tools by opening `/mcp` in a normal browser. It is not a web UI.

## 5. Deployment files

- `Dockerfile`
- `docker-compose.yml`
- `Procfile`
- `render.yaml`
- `railway.json`
- `vercel.json`
- `.env.example`
- `frontend/.env.example`

These are templates; hosted platform values and public URLs must be supplied.

## 6. Before going live

- Use a Postgres `DATABASE_URL`, or mount a persistent disk for SQLite. Otherwise accounts and orders are lost on redeploy.
- Set `CORS_ORIGINS` to the frontend URL, without a trailing slash.
- Set `VITE_API_BASE_URL` before building the frontend; it is baked into the build.
- A new database is filled with 120 restaurants and 3,000 sample dishes on first start.
- `POST /api/eval/token` and `POST /genie/chat` need no login. Protect or remove them for a real public service.
- Payments are not integrated: placing an order only records it.

## 7. Regional menus

Menus come from `backend/app/data/regional_menus.txt`. On first start they replace the dishes of an untouched sample catalogue (SQLite is backed up first; affected cart items are removed and unconfirmed previews expire). Dish details are illustrative sample data.
