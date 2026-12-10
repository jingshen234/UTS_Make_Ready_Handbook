# UTS Make Ready Handbook

Live site: `https://jingshen234.github.io/<this repo>/` (GitHub Pages, branch `main`, folder `/`).

The handbook is **encrypted**. The repo and the site only hold `index.html` + `maps/*.enc`, which are unreadable
without the team passcode. Engineers type the passcode once per device ("Remember on this device"); after that the
link opens straight to the handbook, and every update shows up on the next reload. **Lock this device** at the
bottom of the page forgets it.

## Update the handbook (Jing)

1. Edit `src/handbook.html` (and `src/maps/gb.pdf`, `src/maps/permit.pdf` if a map changes).
   `src/` is **never committed** (.gitignore). Keep a copy in OneDrive - it's the only readable source.
2. `python build.py` → type the team passcode.
3. `git add index.html maps sw.js salt.b64` → `git commit -m "Handbook: <what changed>"` → `git push`.
4. About a minute later the site has the change ("Updated …" at the bottom of the page shows the build time).

First time on a computer: `python -m pip install cryptography`.

## Change the team passcode

Run `python build.py` with the new passcode. It says the passcode doesn't match the live site, asks you to type
it again, then rebuilds. Everyone gets the passcode screen once and types the new one.

## Notes

- Use a passphrase of a few words (10+ characters). The encryption is only as strong as the passcode.
- Never commit `src/`, the PDFs, or the passcode. `git status` should never list them.
- Works offline after the first visit (`sw.js` keeps the last copy; online it always fetches the newest).
