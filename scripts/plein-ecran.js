// Plein écran pour toutes les visualisations du site : un bouton sur chaque figure (canevas, graphique SVG, carte).
// La figure passe en plein écran avec sa légende ; ses canevas prennent la place libre et la page les redessine
// (on signale un redimensionnement). Là où le navigateur refuse le vrai plein écran (page intégrée), la figure occupe
// toute la fenêtre. Échap pour sortir.
(() => {
  const vus = new Set();
  const conteneur = el => el.closest('figure, .vue, .chart-panel, .panel, .carte, .sim, .scene, .plateau') || el.parentElement;
  const cibles = [...document.querySelectorAll('canvas, svg')].filter(el => {
    if (el.closest('nav, aside, button, .site-nav, .som')) return false;
    const r = el.getBoundingClientRect();
    // un canevas caché au chargement (onglet, détails) garde son bouton ; une bande (frise d'un lecteur) n'en a pas
    if (el.tagName === 'CANVAS') return (r.width === 0 && r.height === 0) || r.height >= 100;
    return r.width > 220 && r.height > 140;
  });
  const vrai = () => document.fullscreenElement || document.webkitFullscreenElement;
  const actif = () => vrai() || document.querySelector('.pe-plein');
  const signale = () => {
    const a = actif();
    document.querySelectorAll('.pe-b').forEach(b => b.setAttribute('aria-label', b.parentElement === a ? 'Quitter le plein écran' : 'Afficher en plein écran'));
    document.documentElement.classList.toggle('pe-bloque', !!document.querySelector('.pe-plein'));
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  };
  const fenetre = (c, oui) => { c.classList.toggle('pe-plein', oui); signale(); };
  const ouvre = c => {
    const f = c.requestFullscreen || c.webkitRequestFullscreen;
    if (!f || !(document.fullscreenEnabled || document.webkitFullscreenEnabled)) return fenetre(c, true);
    try { const p = f.call(c); if (p && p.catch) p.catch(() => fenetre(c, true)); } catch (_) { fenetre(c, true); }
  };
  const ferme = () => {
    if (vrai()) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    document.querySelectorAll('.pe-plein').forEach(c => fenetre(c, false));
  };
  for (const el of cibles) {
    const c = conteneur(el); if (!c || vus.has(c) || [...vus].some(v => v.contains(c))) continue; vus.add(c);
    c.classList.add('pe-zone');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'pe-b'; b.title = 'Plein écran (Échap pour sortir)'; b.setAttribute('aria-label', 'Afficher en plein écran');
    b.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M1 6V1h5M10 1h5v5M15 10v5h-5M6 15H1v-5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';
    b.addEventListener('click', () => { if (actif() === c) ferme(); else { ferme(); ouvre(c); } });
    c.appendChild(b);
  }
  document.addEventListener('fullscreenchange', signale); document.addEventListener('webkitfullscreenchange', signale);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.querySelector('.pe-plein')) ferme(); });
})();
