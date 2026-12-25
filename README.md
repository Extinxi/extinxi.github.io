# CV

My CV as one YAML file. From it, GitHub Actions builds a PDF (with [RenderCV](https://github.com/rendercv/rendercv)) and a small static website, and publishes both on GitHub Pages.

- `cv.yaml` is the single source of truth (RenderCV 2.8 format). It feeds the PDF and the website.
- `site.yaml` holds the website-only parts: "Now building", project pictures (files in `site/assets/`), the moving figures and the roadmap, which replaces the Education section on the website.
- `site/build.py` turns both into `site/dist/index.html`, using `site/style.css`. It needs only Python and PyYAML.
- `site/alive.js` draws the moving parts: the dotted figure in the header, the before/after slider, the 3D picture and the light on cards. Plain JavaScript, no libraries. Without it the page still shows all its text and pictures.
- `site/figures.py` draws the exploded view and the slider's example page from `site.yaml`. The exploded view, the reveals and the roadmap line are CSS only.
- Visitors who ask their system for less motion get a still page, and the header has a pause button.
- `profile-README.md` is the text for the GitHub profile repo (`Extinxi/Extinxi`).

## Update

1. Edit `cv.yaml` and/or `site.yaml`.
2. Push to `main`.
3. The workflow in `.github/workflows/build.yml` rebuilds the PDF and the site and deploys them.

Fields marked `TODO` are skipped on the website until they are filled in. In the repo settings, set Pages source to "GitHub Actions".

## Build locally

```
pip install "rendercv[full]" pyyaml
rendercv render cv.yaml
python site/build.py
```

The PDF lands in `rendercv_output/`, the site in `site/dist/` (open `site/dist/index.html`). Both folders are git-ignored.

## Privacy

This repo and the site are public. Never put a phone number, home address or birth date in `cv.yaml`. If an application needs them, add them to a local copy of the PDF only.
