# How to publish this repo (2 options)

## Option A — via the assistant (recommended)
1. Create an EMPTY public repo named `sard-video-pipeline` on https://github.com/new
   (no README, no .gitignore, no license — keep it empty).
2. Tell the assistant: "push it" — it will push all ~40 files in organized commits
   using the GitHub integration (push rights already granted; only repo-CREATION
   is outside the integration token scope).

## Option B — manual (30 seconds with a PAT)
```bash
cd sard-video-pipeline
git init -b main && git add -A && git commit -m "SARD Video Pipeline v1.0 — 4-stage style-mimic pipeline"
git remote add origin https://github.com/milessfly/sard-video-pipeline.git
git push -u origin main          # paste a PAT with repo scope when prompted
```

## Option C — GitHub web upload
Zip is provided; on github.com/new create the repo then "uploading an existing file".
