# Verify the Pages tour independently of the app

**Inputs.** The [tour entry](../../public-demo/index.html), [interactions](../../public-demo/app.js), [styles](../../public-demo/styles.css) and [gallery](../../assets/gallery/) are assembled by the [Pages workflow](../../.github/workflows/deploy-public-demo.yml).

**Process.** Trace any changed URL from the rendered page, not from the repository tree. In the built artifact the gallery sits at `assets/gallery/` inside the site root. Keep the tour usable without the dashboard API.

**Outputs.** Edit the tracked tour or gallery assets. The workflow's upload directory is generated, not a second place to author the page. This contract lives outside the published tree.

**Check.** Run `node --check public-demo/app.js` from the repository root; reproduce the workflow's copy layout in a temporary directory, then test navigation and asset loads from that directory. Successful local checks are not a deployment receipt.
