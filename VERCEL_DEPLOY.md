# Deploy Humwork Handoff Console To Vercel

## Project Shape

- `public/` contains the static frontend served by Vercel.
- `api/*.py` contains Vercel Python Functions.
- `humwork_server.py` contains shared routing, redaction, eval, and handoff logic.
- `vercel.json` configures function duration, static asset caching, and SPA-style rewrites.

## Environment Variables

Set these in Vercel Project Settings, not in the repo:

```text
HUMWORK_USE_LLM=1
AZURE_OPENAI_ENDPOINT=https://chipix-resource.services.ai.azure.com/openai/v1
AZURE_OPENAI_DEPLOYMENT=DeepSeek-V4-Flash
AZURE_OPENAI_API_KEY=your-key
```

The demo still works without the key for high-risk handoff flows because those use the fast deterministic quality gate. Low-risk direct model attempts need the key.

## Deploy

```powershell
npm i -g vercel
vercel
vercel --prod
```

## Smoke Tests After Deploy

- Open `/`.
- Click `Load test case`.
- Click `Send`.
- Expected result: the run resolves, selects Maya Chen, shows an Expert Packet, and redacts the fake email/API key.
- Visit `/api/evals`; expected JSON: `passed` equals `total`.
