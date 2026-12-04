kind: new
reason: direct request: a new user's example project should come with its previews rendered

A new example project (project.init_project with copy_example) copies a bundled render store, if the build has one,
into the project's render-store folder (example_renders.seed). `python -m slidemage.example_renders build <out>`
makes that folder at packaging time: it compiles deck slidemage-manual (Instructor view, English) in a fresh copy of the
example as the app does and keeps the slides of that compile (BackgroundRenderer.ingest_compile), renders the others,
among them those that need their deck, through the background renderer's own batches, headless, and leaves the store
without work/, tmp/ and trash-*. The compile's PDF and record stay in the temporary project, not in the store.
So that such renders count as current in any folder and for any user, the render key's configuration (environment
values, latexmkrc files) and the inventory evidence (search folders and file places) name the project folder as
`<project>`, the framework folders beside it as `<project>/../latex` and `<project>/../SlideMage/latex`, and the home
folder as `~` (render_evidence._named); tool paths stay as they are. render_evidence.inventory_state takes the project
root. render_key.RENDER_SCHEMA is 4. Tests: test_render_key.py (a moved project and home keep a render current),
test_bundled_copies.py (init_project copies the bundled renders).
The release workflow renders it once on Linux (job example-renders) and every build bundles it as slidemage_template/example-renders; where the TeX differs from that machine's, the previews show as outdated until they render again.

NEW: A new example project shows its slide previews at once, without waiting for them to render.
- A new example project comes with the previews of its manual already rendered.
- Existing projects render their previews once more after this update, because the way they are recognised changed.
