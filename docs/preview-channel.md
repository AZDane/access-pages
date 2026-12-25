# Home Assistant App preview channel

The preview channel lets an owner test a source feature branch against real
Home Assistant entities before merging that feature into `main`.

1. Keep the feature on a pushed `codex/*` branch with a new numeric version in
   `homeassistant-app/config.yaml`. Open a pull request to `main` and let its
   normal read-only checks run.
2. Dispatch **Publish Home Assistant App** on that feature branch with the
   matching version and `channel: preview`. The workflow runs the same image
   validation, architecture tests, and signing as a stable release, but writes
   only to `ghcr.io/azdane/access-pages-app-preview`. It never updates the
   stable `latest` tag.
3. Put the matching version in the `next` branch of
   `AZDane/access-pages-app`, with its `image` set to the preview image. Home
   Assistant users add `https://github.com/AZDane/access-pages-app#next` to
   their App Store repositories and install **Access Pages Preview**.
4. Test the real device behavior. Once it is accepted, merge the source PR
   after required checks and conversations are clear, publish the same version
   through the stable release workflow, and synchronize the public App Store
   `main` branch as usual.

The preview app uses its own repository branch and app slug. Its pages,
invitations, installation identity, and settings are separate from the stable
app. The local guest HTTPS port defaults to disabled in both; if enabled,
assign distinct host ports before running both apps.
