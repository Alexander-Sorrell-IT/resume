# Alexander Sorrell — Resume Repository & Cloudflare Pages Site

Private repository under `BastionFold` housing the canonical resume `.docx` sources and automated static site builder for **Cloudflare Pages**.

## Resume Profiles & Tabs

1. **All Public (`Alexander_Sorrell_Resume_Public_All.docx`)**
   - **38 public repos · 170k lines · 3,342 tests**
   - Consolidated public view across both accounts.
2. **Alexander-Sorrell-IT (`Alexander_Sorrell_Resume_Alexander_Sorrell_IT.docx`)**
   - **33 repos · 156k lines · 3,168 tests**
   - Focus on core verification architectures, Starreckon, and deterministic evaluation harnesses.
3. **matrixbuilderops (`Alexander_Sorrell_Resume_matrixbuilderops.docx`)**
   - **5 repos · 13.8k lines · 174 tests**
   - Focus on autonomous agent fleets, Endless Watch, and runtime systems.
4. **All Repos Master Dossier (`Alexander_Sorrell_Resume_All_Repos.docx`)**
   - **119 repos · 786k lines · 6,150 tests**
   - Full masterwork dossier (public + private).

## How Updates Work

The résumé is served from three places that must always match:

| Site | Source |
|---|---|
| alexander-sorrell-resume.pages.dev | this repo, `_site/` |
| alexander-sorrell-it.github.io/resume | this repo, `docs/` |
| bastion-fold-site.workers.dev/get-to-know-us/resume | the separate `BastionFold/website` repo |

Publish with the script, not a plain `git push`:

```bash
python3 publish_resumes.py --sync-only    # publish content changes
python3 publish_resumes.py --telemetry    # also refresh download numbers
python3 verify_sync.py --live             # check the three live sites
```

It rebuilds everything, pushes both repositories, deploys both Cloudflare sites and fails if
the live sites differ. `.githooks/pre-push` blocks a push from this repo while the Bastion Fold
copy is behind; enable it once per clone with `git config core.hooksPath .githooks`.

## Local Preview

```bash
cd /media/phantomcore/AI_DRIVE/websites/resume
python3 build.py
python3 -m http.server 8085 --directory _site
```
Open [http://localhost:8085](http://localhost:8085) to view.
