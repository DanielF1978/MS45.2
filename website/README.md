# MS45.2 Wiki
Static bilingual documentation, generated from both repository READMEs and technical pages. Open `index.html` at the repository root in an extracted checkout. The wiki is ready for static hosting but does not publish itself.

German browser language selects DE, all others EN. The DE/EN control overrides and remembers the selection. Search, navigation and contents run locally with no external service.

Build: `python3 website/build.py` (Python 3 and Pandoc). Test language selection: `node website/test_language.js`. The detailed interactive bench guide remains German; the English wiki contains the English getting-started instructions and technical pages. Existing tuner images are referenced unchanged.

To update content, edit the READMEs and paired technical pages, then regenerate the root index. 
