# CV

My CV as one YAML file. From it, GitHub Actions builds a PDF (with [RenderCV](https://github.com/rendercv/rendercv)) and a small static website, and publishes both on GitHub Pages.

- `cv.yaml` is the single source of truth (RenderCV 2.8 format). It feeds the PDF and the website.
- `site.yaml` holds the website-only parts: "Now building", the parts of each project's drawing, the course badges (which replace the course list from `cv.yaml` on the website) and the roadmap (which replaces the Education section).
- `site/build.py` turns both into `site/dist/index.html`, using `site/style.css`. It needs only Python and PyYAML.
- `site/figures.py` makes the drawings from `site.yaml`: the bubbles in the header and the exploded view on each project. They are SVG, and all movement is CSS.
- `site/alive.js` is only the light that follows the pointer along a box's border.
- Visitors who ask their system for less motion get a still page.
- The design has one idea: smooth, round boxes in black and grey, with a drawing for each project instead of screenshots. Colour only appears in the course badges.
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
