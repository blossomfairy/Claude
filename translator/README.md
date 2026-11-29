# Free Translator

Static web app: translates between 100+ languages. No server, account or API key. You can host it free on GitHub Pages.

## Translation engines
1. **On-device**: uses the browser's built-in Translator API (Chrome 138+ on desktop). Free and private, and it works offline once the language model is downloaded.
2. **Google Translate public endpoint** (`translate.googleapis.com`, `client=gtx`): used in other browsers. It has no key and no daily word cap. Long text is split into sentence-aligned chunks and sent 4 at a time. It is unofficial, so Google may rate-limit very heavy use.
3. **MyMemory**: a last-resort backup used only if Google fails. Its anonymous limit is about 5,000 words a day.

The input has no length limit. Up to 5,000 characters it translates as you type; for longer text, press **Translate**.

## Features
Auto-detects the source language, translates as you type, swaps languages, copies the result, reads text aloud (speech synthesis) and takes voice input (speech recognition, where the browser supports it). It also remembers your language choices.

## Deploy on GitHub Pages
1. Merge this folder and `.github/workflows/translator-pages.yml` into the repo's default branch.
2. Go to repo **Settings → Pages → Source** and select **GitHub Actions**.
3. The workflow deploys the site to `https://<user>.github.io/<repo>/`. You can also run it manually from the **Actions** tab.

## Run locally
`cd translator && python3 -m http.server 8000`, then open http://localhost:8000.
