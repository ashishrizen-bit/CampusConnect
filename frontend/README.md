# CampusConnect frontend

## Local development

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

The local API fallback is `http://127.0.0.1:5000`. Set `VITE_API_URL` in `.env` when using another backend URL.

## Vercel deployment

Set the Vercel project **Root Directory** to `frontend` and keep the framework preset as **Vite**. The included `vercel.json` configures the production build and SPA fallback routing.

Required Vercel environment variable:

```text
VITE_API_URL=https://<your-render-service>.onrender.com
```

Use the exact HTTPS URL from the Render service dashboard. Vite embeds `VITE_*` values at build time, so redeploy after changing it.

## Render backend

The backend is configured by the root `render.yaml` file. Set these Render environment variables:

```text
SUPABASE_URL=<your-supabase-project-url>
SUPABASE_PUBLISHABLE_KEY=<your-supabase-publishable-key>
```

The Flask API already enables CORS for the frontend and supports the required GET, POST, PATCH, and DELETE routes. Keep the atomic registration migration applied in Supabase for duplicate prevention and concurrent capacity safety.
