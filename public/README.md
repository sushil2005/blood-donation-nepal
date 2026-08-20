# Blood Donation Nepal

## Folder structure
```
public/
├── app.py              # Flask backend
├── requirements.txt
├── vercel.json          # Vercel build/routing config
├── schema.sql            # MySQL schema (users, contact_messages, donors)
├── .env.example
├── templates/
│   ├── index.html
│   ├── login.html
│   └── signup.html
├── static/
│   └── images/
│       ├── logo.png
│       └── bg.png
└── uploads/              # blood-test images land here (local dev only)
```

## What was tested locally (all passing)
- `GET /`, `/login`, `/signup` — 200 OK, static images (`logo.png`, `bg.png`) load
- Signup → creates user, hashed password stored, duplicate email rejected (400)
- Login → correct password succeeds and sets a session; wrong password → 401
- Session persists across requests; navbar switches Login/Signup ⇄ Logout correctly
- `/logout` clears the session
- `/register_donor` → inserts a donor; missing fields → 400
- `/find_donor` → returns matching donors by district + blood group, `[]` when none
- `/submit_contact` → stores a message; missing fields → 400
- `/upload` → saves the image, runs OCR (tesseract), parses hemoglobin/WBC/RBC, and returns diet/exercise recommendations. OCR accuracy depends on the input image quality/font, same as any OCR system — a clear scanned lab report works well.

## Local setup
1. `pip install -r requirements.txt`
2. Create a MySQL database and load the schema: `mysql -u root -p < schema.sql`
3. Copy `.env.example` to `.env` and fill in `SECRET_KEY` and your DB credentials
4. `python app.py` (serves on `http://localhost:3000`)

## Deploying to Vercel — please read this before you deploy

Vercel's Python runtime is **serverless**: no persistent disk, no OS package installer, functions restart between requests. Three parts of this app need adjustments to run there:

1. **Database** — `localhost` MySQL (XAMPP) does not exist on Vercel. You need a MySQL database reachable over the internet: [PlanetScale](https://planetscale.com), [Railway](https://railway.app), or [Aiven](https://aiven.io) all have free/low-cost MySQL tiers. Once you have one, set `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and `DB_SSL=true` (most hosted MySQL requires TLS) as Vercel environment variables, then run `schema.sql` against it.
2. **Session secret** — set a `SECRET_KEY` env var in Vercel. The app already falls back to a random key otherwise, but that would invalidate everyone's login on every cold start.
3. **OCR (tesseract)** — the `tesseract` binary isn't available on Vercel and can't be `apt-get install`ed there. The app is written to detect this and skip OCR gracefully (uploads still work, but you'll get "Data not found" instead of parsed values) rather than crashing. If you need OCR to actually work in production, you have two options:
   - Swap `pytesseract` for a hosted OCR API (e.g. OCR.space, Google Cloud Vision) — a small code change in `extract_blood_test_data()`.
   - Deploy this app to a platform that lets you install system packages, like **Render** or **Railway**, instead of Vercel.

   Also note: anything saved to `uploads/` on Vercel only lives for the life of that single request (serverless has no persistent disk) — the code already redirects uploads to `/tmp` there, so it won't crash, but files won't be kept around afterward. If you want to keep uploaded images, store them in S3/Cloudinary instead.

### Deploy steps (once you have a hosted MySQL database)
```bash
npm i -g vercel     # if you don't have the CLI
cd public
vercel login
vercel               # first deploy, follow prompts
vercel env add DB_HOST
vercel env add DB_USER
vercel env add DB_PASSWORD
vercel env add DB_NAME
vercel env add DB_SSL
vercel env add SECRET_KEY
vercel --prod
```
Or connect the GitHub repo containing this `public/` folder to Vercel from the dashboard and set the same environment variables under Project Settings → Environment Variables.
