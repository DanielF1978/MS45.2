/* Pick the primary browser language unless the visitor has explicitly chosen one. */
function chooseWikiLanguage(browserLanguage, stored, requested) {
  const valid = value => value === 'de' || value === 'en';
  if (valid(requested)) return requested;
  if (valid(stored)) return stored;
  return /^de(?:[-_]|$)/i.test(browserLanguage || '') ? 'de' : 'en';
}
(() => {
  let stored = null;
  try { stored = localStorage.getItem('ms45-wiki-language'); } catch (_) {}
  const requested = new URLSearchParams(location.search).get('lang');
  document.documentElement.lang = chooseWikiLanguage(navigator.language || (navigator.languages || [])[0], stored, requested);
})();
