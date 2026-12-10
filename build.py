"""
build.py -- turn the handbook source into the locked GitHub Pages site.

    src/handbook.html   the handbook you edit (plain text, NEVER committed - see .gitignore)
    src/maps/*.pdf      the reference maps (gb.pdf, permit.pdf), also never committed

    python build.py     asks for the team passcode, then writes:
        index.html      unlock screen + the handbook, encrypted (AES-256-GCM, key from the passcode)
        maps/*.enc      the maps, encrypted the same way
    then:  git add index.html maps sw.js salt.b64  &&  git commit -m "..."  &&  git push
    GitHub Pages updates the site in about a minute; engineers just reload.

The passcode is never written anywhere. salt.b64 is not secret: keeping it the same means every device that
already unlocked stays unlocked after an update. To change the team passcode, run build.py and type the new one
when it says the passcode doesn't match the live site.

Setup once:  python -m pip install cryptography
"""
import base64
import datetime
import getpass
import os
import re
import secrets
import sys
from pathlib import Path

try:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except ImportError:
    sys.exit("Run once:  python -m pip install cryptography")

HERE = Path(__file__).resolve().parent
SRC = HERE / "src" / "handbook.html"
MAPS = {"gb": HERE / "src" / "maps" / "gb.pdf", "permit": HERE / "src" / "maps" / "permit.pdf"}
SALT_FILE = HERE / "salt.b64"
ITER = 600_000
TITLE = "UTS Make Ready Handbook"


def key_for(passcode, salt):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER)
    return kdf.derive(passcode.encode("utf-8"))


def seal(key, data):
    iv = secrets.token_bytes(12)
    return iv + AESGCM(key).encrypt(iv, data, None)


def opens_live_site(key):
    """True if this key opens the index.html that is there now (None if there is no built site yet)."""
    idx = HERE / "index.html"
    if not idx.exists():
        return None
    m = re.search(r'const DATA = "([A-Za-z0-9+/=]+)"', idx.read_text(encoding="utf-8"))
    if not m:
        return None
    blob = base64.b64decode(m.group(1))
    try:
        AESGCM(key).decrypt(blob[:12], blob[12:], None)
        return True
    except Exception:
        return False


def main():
    if not SRC.exists():
        sys.exit("[stop] {} not found. Put the handbook source there (it's in OneDrive, not in git).".format(SRC))
    salt = base64.b64decode(SALT_FILE.read_text().strip()) if SALT_FILE.exists() else secrets.token_bytes(16)
    passcode = os.environ.get("HANDBOOK_PASS") or getpass.getpass("Team passcode: ")
    if len(passcode) < 10:
        sys.exit("[stop] Use at least 10 characters (a few words is easiest, e.g. 'blue-pole-guy-wire').")
    print("Deriving the key ...")
    key = key_for(passcode, salt)
    live = opens_live_site(key)
    if live is False:
        print("This passcode does NOT open the site that's live now.")
        again = getpass.getpass("Type it again to CHANGE the team passcode (everyone must re-enter it), or Ctrl+C: ")
        if again != passcode:
            sys.exit("[stop] They don't match - nothing written.")
    SALT_FILE.write_text(base64.b64encode(salt).decode() + "\n")

    html = SRC.read_text(encoding="utf-8")
    built = datetime.datetime.now().strftime("%b %d, %Y %I:%M %p").replace(" 0", " ")
    data = base64.b64encode(seal(key, html.encode("utf-8"))).decode()
    (HERE / "maps").mkdir(exist_ok=True)
    for name, pdf in MAPS.items():
        if pdf.exists():
            (HERE / "maps" / (name + ".enc")).write_bytes(seal(key, pdf.read_bytes()))
        else:
            print("  [note] {} missing - that map shows 'could not be loaded'".format(pdf))
    page = (SHELL.replace("@@TITLE@@", TITLE).replace("@@SALT@@", base64.b64encode(salt).decode())
            .replace("@@ITER@@", str(ITER)).replace("@@BUILT@@", built).replace("@@DATA@@", data))
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print("Built index.html ({:,} KB) + maps/*.enc  - updated {}".format(len(page) // 1024, built))
    print('Next:  git add index.html maps sw.js salt.b64 && git commit -m "Handbook update" && git push')


SHELL = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>@@TITLE@@</title>
<style>
  :root{ --bg:#F3F5F9; --card:#fff; --ink:#33353A; --muted:#62656C; --blue:#4361B5; --line:#C3C9D6; --bad:#B3261E; }
  @media (prefers-color-scheme: dark){ :root{ --bg:#12151C; --card:#1A1F2A; --ink:#E6E8EE; --muted:#A3A9B8; --blue:#9DB1F2; --line:#3C4560; --bad:#F2B8B5; } }
  body{ margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center; background:var(--bg); color:var(--ink);
        font:16px/1.5 system-ui,-apple-system,"Segoe UI",Arial,sans-serif; padding:16px; box-sizing:border-box; }
  form{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:28px 24px; width:100%; max-width:380px;
        display:flex; flex-direction:column; gap:14px; }
  h1{ margin:0; font-size:20px; } p{ margin:0; color:var(--muted); font-size:14.5px; }
  input{ font:inherit; padding:11px 12px; border:1px solid var(--line); border-radius:8px; background:var(--bg); color:var(--ink); }
  label.r{ display:flex; gap:8px; align-items:center; font-size:14px; color:var(--muted); }
  button{ font:inherit; font-weight:600; padding:11px; border:0; border-radius:8px; background:var(--blue); color:#fff; cursor:pointer; }
  button:disabled{ opacity:.6; } .err{ color:var(--bad); font-size:14px; min-height:1em; }
  .hbfoot{ text-align:center; font:13px system-ui,sans-serif; color:#62656C; padding:18px 16px 40px; }
  .hbfoot button{ background:none; color:inherit; text-decoration:underline; padding:0; font-weight:400; font-size:13px; }
</style></head>
<body>
<form id="lock" hidden>
  <h1>UTS Make Ready Handbook</h1>
  <p>Enter the team passcode. You only need to do this once on each device.</p>
  <input id="pw" type="password" autocomplete="current-password" placeholder="Team passcode" required>
  <label class="r"><input id="keep" type="checkbox" checked> Remember on this device</label>
  <button id="go" type="submit">Open handbook</button>
  <div class="err" id="err" role="alert"></div>
</form>
<noscript>This handbook needs JavaScript.</noscript>
<script>
(function(){
  const SALT = Uint8Array.from(atob("@@SALT@@"), c => c.charCodeAt(0));
  const ITER = @@ITER@@, BUILT = "@@BUILT@@";
  const DATA = "@@DATA@@";
  const KEYNAME = "mrh:key:@@SALT@@";
  const $ = id => document.getElementById(id);
  const store = { get(k){ try{ return localStorage.getItem(k); }catch(e){ return null; } },
                  set(k,v){ try{ localStorage.setItem(k,v); }catch(e){} }, del(k){ try{ localStorage.removeItem(k); }catch(e){} } };
  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const toB64 = buf => btoa(String.fromCharCode.apply(null, new Uint8Array(buf)));

  if (!(window.crypto && crypto.subtle)) { document.body.textContent = "Open this page over https (the GitHub Pages link)."; return; }
  if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(()=>{});

  async function derive(pass){
    const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(pass), "PBKDF2", false, ["deriveKey"]);
    return crypto.subtle.deriveKey({name:"PBKDF2", salt:SALT, iterations:ITER, hash:"SHA-256"}, base,
                                   {name:"AES-GCM", length:256}, true, ["decrypt"]);
  }
  const open = (key, buf) => { const u = new Uint8Array(buf); return crypto.subtle.decrypt({name:"AES-GCM", iv:u.slice(0,12)}, key, u.slice(12)); };

  function render(html, key){
    window.__hbOpen = buf => open(key, buf);              /* the handbook uses this for the encrypted maps */
    const doc = new DOMParser().parseFromString(html, "text/html");
    document.title = doc.title || document.title;
    document.head.querySelectorAll("style").forEach(s => s.remove());
    Array.from(doc.head.childNodes).forEach(n => { if (n.nodeName !== "TITLE") document.head.appendChild(document.importNode(n, true)); });
    const body = document.importNode(doc.body, true);
    document.body.replaceWith(body);
    body.querySelectorAll("script").forEach(old => {        /* imported scripts don't run: re-create them */
      const s = document.createElement("script"); s.textContent = old.textContent; old.replaceWith(s);
    });
    const f = document.createElement("div"); f.className = "hbfoot";
    f.innerHTML = 'Updated ' + BUILT + ' &middot; <button type="button" id="hbforget">Lock this device</button>';
    f.style.cssText = "text-align:center;font:13px system-ui,sans-serif;color:#62656C;padding:18px 16px 40px";
    body.appendChild(f);
    const fb = f.querySelector("button"); fb.style.cssText = "background:none;border:0;color:inherit;text-decoration:underline;cursor:pointer;font:inherit";
    fb.addEventListener("click", () => { store.del(KEYNAME); location.reload(); });
    if (location.hash) { const t = document.getElementById(location.hash.slice(1)); if (t) setTimeout(() => t.scrollIntoView(), 50); }
  }

  async function tryKey(key){
    const plain = await open(key, b64(DATA));
    render(new TextDecoder().decode(plain), key);
  }

  async function start(){
    const saved = store.get(KEYNAME);
    if (saved) {
      try { const key = await crypto.subtle.importKey("raw", b64(saved), {name:"AES-GCM"}, true, ["decrypt"]); await tryKey(key); return; }
      catch (e) { store.del(KEYNAME); }                   /* passcode was changed: ask again */
    }
    $("lock").hidden = false; $("pw").focus();
    $("lock").addEventListener("submit", async ev => {
      ev.preventDefault(); $("err").textContent = ""; $("go").disabled = true; $("go").textContent = "Opening...";
      try {
        const keep = $("keep").checked;                     /* read before the page is replaced */
        const key = await derive($("pw").value);
        await tryKey(key);
        if (keep) store.set(KEYNAME, toB64(await crypto.subtle.exportKey("raw", key)));
      } catch (e) {
        $("go").disabled = false; $("go").textContent = "Open handbook";
        $("err").textContent = "That passcode didn't work. Ask Jing for the current one.";
      }
    });
  }
  start();
})();
</script>
</body></html>
"""

if __name__ == "__main__":
    main()
