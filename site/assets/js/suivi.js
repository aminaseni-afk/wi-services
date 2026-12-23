/* WI SERVICES : consentement aux cookies et suivi des demandes de devis (Google Ads).
   Rien n'est chargé depuis Google tant que le visiteur n'a pas cliqué sur « Tout accepter ».
   Les identifiants viennent de outils/suivi.json, le texte du bandeau de outils/modeles/bandeau-cookies.html. */
(function () {
  'use strict';

  var script = document.currentScript;
  var COMPTE = script.getAttribute('data-compte');
  var CONVERSION = script.getAttribute('data-conversion');
  var CLE = 'wi_cookies';
  var SIX_MOIS = 182 * 24 * 60 * 60 * 1000; // durée conseillée par la CNIL pour retenir le choix
  var bandeau = document.getElementById('bandeau-cookies');
  var ouvreur = null;
  var charge = false;

  function choix() {
    try {
      var c = JSON.parse(localStorage.getItem(CLE));
      return c && Date.now() - c.date < SIX_MOIS ? c.choix : null;
    } catch (e) {
      return null;
    }
  }

  function gtag() {
    window.dataLayer.push(arguments);
  }

  function charger() {
    if (charge) return;
    charge = true;
    window.dataLayer = window.dataLayer || [];
    gtag('consent', 'default', {
      ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied'
    });
    // Mesure des annonces seulement : la publicité personnalisée reste refusée.
    gtag('consent', 'update', { ad_storage: 'granted', ad_user_data: 'granted' });
    gtag('js', new Date());
    gtag('config', COMPTE);
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(COMPTE);
    document.head.appendChild(s);
    compterDevis();
  }

  // Une demande est comptée une seule fois : le formulaire vient d'être envoyé et la page Merci s'affiche.
  function compterDevis() {
    if (!/^\/merci(\/|$)/.test(location.pathname)) return;
    try {
      if (sessionStorage.getItem('wi_devis') !== '1') return;
      sessionStorage.removeItem('wi_devis');
    } catch (e) {
      return;
    }
    gtag('event', 'conversion', { send_to: CONVERSION });
  }

  function effacerCookiesGoogle() {
    var domaine = location.hostname.replace(/^www\./, '');
    document.cookie.split(';').forEach(function (c) {
      var nom = c.split('=')[0].trim();
      if (nom.indexOf('_gcl') !== 0) return;
      ['', '; domain=' + domaine, '; domain=' + location.hostname].forEach(function (d) {
        document.cookie = nom + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + d;
      });
    });
    try {
      Object.keys(localStorage).forEach(function (k) {
        if (k.indexOf('_gcl') === 0) localStorage.removeItem(k);
      });
      sessionStorage.removeItem('wi_devis');
    } catch (e) { /* stockage bloqué par le navigateur : rien à effacer */ }
  }

  function choisir(valeur) {
    try {
      localStorage.setItem(CLE, JSON.stringify({ choix: valeur, date: Date.now() }));
    } catch (e) { /* stockage bloqué : le choix vaut pour cette page */ }
    bandeau.hidden = true;
    if (ouvreur) ouvreur.focus();
    if (valeur === 'oui') {
      charger();
    } else {
      effacerCookiesGoogle();
      if (charge) location.reload(); // le code de Google déjà chargé disparaît avec la page
    }
  }

  bandeau.addEventListener('click', function (e) {
    var bouton = e.target.closest('[data-cookies]');
    if (bouton) choisir(bouton.getAttribute('data-cookies'));
  });

  document.querySelectorAll('[data-gerer-cookies]').forEach(function (bouton) {
    bouton.hidden = false;
    bouton.addEventListener('click', function () {
      ouvreur = bouton;
      bandeau.hidden = false;
      bandeau.focus();
    });
  });

  document.addEventListener('submit', function (e) {
    if (e.target.getAttribute('name') !== 'devis' || choix() !== 'oui') return;
    try { sessionStorage.setItem('wi_devis', '1'); } catch (err) { /* demande envoyée, mais non comptée */ }
  });

  if (choix() === 'oui') {
    charger();
  } else if (choix() === null) {
    bandeau.hidden = false;
  }
})();
