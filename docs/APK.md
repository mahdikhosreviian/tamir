# Android APK / PWA

The frontend is an **installable PWA** (manifest + service worker + icons).
There is no APK in the repository yet: the web app is the product, and an APK
is a thin Trusted Web Activity (TWA) wrapper around the deployed HTTPS site.

## Option 1 — Install the PWA (no APK, works today)

Android Chrome:

1. Open `https://YOUR_DOMAIN/`.
2. Menu (⋮) → **Install app** (or **Add to Home screen**).
3. The app opens full-screen and keeps working offline (cached shell +
   `offline.html`).

iOS Safari: Share → **Add to Home Screen**.

Requirements (already implemented): HTTPS, `manifest.webmanifest`, 192/512
PNG icons, a maskable icon, and a registered service worker. If Chrome does not
show "Install app", open DevTools → Application → Manifest and fix the reported
issue.

> Build order: the PWA is ready **now**; the server must be live on the final
> HTTPS domain **before** generating an APK/IPA, because both wrap that URL.

## iOS (no APK)

- **PWA (recommended for this shop):** open the site in Safari → Share → **Add to
  Home Screen**. It uses the generated `apple-touch-icon` and manifest, opens
  full-screen, and is available immediately after deployment.
- **Native IPA:** requires macOS + Xcode + an Apple Developer account
  (99 USD/year) for TestFlight/App Store. **Windows cannot build or sign an
  IPA.** Options: a Mac, MacinCloud, or a cloud CI such as Codemagic. PWABuilder
  can generate the Xcode project, but archiving/signing still needs macOS.
- iOS PWAs have limitations (push notifications, some background features). If
  the shop needs those, a native app is required; otherwise Add to Home Screen
  is enough.

## Option 2 — TWA APK with PWABuilder (recommended)

TWA uses the real deployed origin, so login, CSRF, uploads and the API all work
exactly like the browser. No CORS changes are needed.

1. Finish the server deployment first: `https://YOUR_DOMAIN/` must load with a
   valid certificate.
2. Go to <https://www.pwabuilder.com>, enter `https://YOUR_DOMAIN/`, and choose
   **Package for stores → Android**.
3. Select **Trusted Web Activity** (not WebView). Set:
   - App name: `تعمیرگاه مدرن` (or the shop name)
   - Package ID: reverse-domain, e.g. `ir.tamirgah.app` (must be unique and
     must never change between releases)
   - Let PWABuilder **generate a signing key** (or upload your own).
4. Download the package. It contains the APK/AAB, `assetlinks.json`, and the
   signing key/passwords.
5. Put the generated `assetlinks.json` at
   `frontend/public/.well-known/assetlinks.json` (or copy it directly to
   `/srv/tamir/frontend/dist/.well-known/assetlinks.json`). You can also create
   it from the fingerprint:

   ```powershell
   powershell -ExecutionPolicy Bypass -File deploy\make-assetlinks.ps1 `
     -PackageName ir.tamirgah.app -Sha256 "AA:BB:CC:..."
   ```

   Then verify:

   ```bash
   curl -i https://YOUR_DOMAIN/.well-known/assetlinks.json
   ```

   It must return `200`, `Content-Type: application/json`, and the exact
   package name + SHA-256 fingerprint from the signing key.
6. Install the APK on an Android phone. The Chrome address bar must **not** be
   visible; login, photos and invoices must work.
7. Back up the signing key and its passwords **off the server**. Losing them
   means you cannot publish updates for the same package ID.
8. Iranian stores (Bazaar/Myket) accept the APK. Google Play needs the AAB and a
   Play Console account.

### Updating the app

- Bump `versionCode` (and `versionName`) for every release.
- Always sign with the same keystore.
- If you change the domain, update the TWA and `assetlinks.json`.
- Update the web app normally (frontend build + deploy); the APK does not need
  to be rebuilt for content/code changes, only for TWA metadata/version bumps.

## Option 3 — Bubblewrap CLI (developer route)

Requirements: Node 18+, JDK 17, Android SDK (Bubblewrap can download them).

```bash
npm install -g @bubblewrap/cli
bubblewrap init --manifest https://YOUR_DOMAIN/manifest.webmanifest
bubblewrap build
```

Bubblewrap prints the SHA-256 fingerprint for `assetlinks.json` and produces
`app-release-signed.apk` / `.aab`. Keep the generated `*.keystore` out of git
(it is covered by `.gitignore`).

## Notes

- Prefer TWA over a plain WebView wrapper. A WebView app has a different origin,
  which would require absolute API URLs plus CORS/CSRF changes.
- The device needs Chrome/Custom Tabs for TWA. Virtually all Android phones in
  Iran have it; the PWA install remains the fallback.
- The manifest icons live in `frontend/public/icons/`; regenerate with the
  design source if branding changes, then rebuild the frontend.
- Nginx returns `404` for missing `/.well-known/*` files (never the SPA HTML),
  which makes TWA verification failures obvious.
