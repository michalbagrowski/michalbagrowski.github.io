/* Cookie consent and Google Analytics. build_site.py inlines this file at the
   end of <body> and fills in the Google tag ID (TAG_ID below).

   Nothing is requested from Google Analytics until the visitor accepts
   (Consent Mode, basic setup). The choice is kept in localStorage for 12
   months; "Cookie settings" at the bottom of the page reopens the bar. */
(function () {
  'use strict';

  var TAG_ID = '__GA_TAG_ID__';
  var STORAGE_KEY = 'analytics-consent';
  var MAX_AGE_MS = 365 * 24 * 60 * 60 * 1000;

  var bar = document.getElementById('consent-bar');
  var settings = document.getElementById('consent-settings');
  var acceptButton = document.getElementById('consent-accept');
  var declineButton = document.getElementById('consent-decline');
  var openButton = document.getElementById('consent-open');
  var tagLoaded = false;
  var openedFromSettings = false;

  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }

  // Returns 'granted', 'denied', or null when there is no valid stored choice.
  function storedChoice() {
    try {
      var parts = (window.localStorage.getItem(STORAGE_KEY) || '').split('|');
      var age = Date.now() - Number(parts[1]);
      if ((parts[0] === 'granted' || parts[0] === 'denied') && age >= 0 && age < MAX_AGE_MS) {
        return parts[0];
      }
    } catch (error) { /* Storage is blocked: ask again on every visit. */ }
    return null;
  }

  function storeChoice(value) {
    try {
      window.localStorage.setItem(STORAGE_KEY, value + '|' + Date.now());
    } catch (error) { /* Storage is blocked: the choice lasts for this page view. */ }
  }

  function loadTag() {
    window['ga-disable-' + TAG_ID] = false;
    gtag('consent', 'update', { analytics_storage: 'granted' });
    if (tagLoaded) { return; }
    tagLoaded = true;
    gtag('js', new Date());
    var script = document.createElement('script');
    script.async = true;
    script.src = 'https://www.googletagmanager.com/gtm.js?id=' + TAG_ID;
    document.head.appendChild(script);
  }

  function deleteAnalyticsCookies() {
    var labels = window.location.hostname.split('.');
    var scopes = [''];
    for (var i = 0; i < labels.length - 1; i += 1) {
      scopes.push('; domain=.' + labels.slice(i).join('.'));
    }
    document.cookie.split(';').forEach(function (pair) {
      var name = pair.split('=')[0].trim();
      if (name === '_ga' || name.indexOf('_ga_') === 0) {
        scopes.forEach(function (scope) {
          document.cookie = name + '=; Max-Age=0; path=/' + scope;
        });
      }
    });
  }

  function stopTag() {
    window['ga-disable-' + TAG_ID] = true;
    if (tagLoaded) { gtag('consent', 'update', { analytics_storage: 'denied' }); }
    deleteAnalyticsCookies();
  }

  function showBar(fromSettings) {
    openedFromSettings = fromSettings;
    bar.hidden = false;
    if (fromSettings) { declineButton.focus(); }
  }

  function choose(value) {
    choice = value;
    storeChoice(value);
    bar.hidden = true;
    if (value === 'granted') { loadTag(); } else { stopTag(); }
    if (openedFromSettings) { openButton.focus(); }
  }

  // Consent Mode v2 defaults: everything is denied until the visitor accepts.
  // The advertising signals stay denied; this site uses Analytics only.
  gtag('consent', 'default', {
    ad_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied',
    analytics_storage: 'denied'
  });

  var choice = storedChoice();
  settings.hidden = false;
  if (choice === 'granted') {
    loadTag();
  } else if (choice === null) {
    showBar(false);
  }

  acceptButton.addEventListener('click', function () { choose('granted'); });
  declineButton.addEventListener('click', function () { choose('denied'); });
  openButton.addEventListener('click', function () { showBar(true); });

  // The contact links are the conversions on this page. GA4 does not track
  // mailto: and tel: clicks by itself, so report them as contact_click.
  document.addEventListener('click', function (event) {
    if (choice !== 'granted' || !event.target.closest) { return; }
    var link = event.target.closest('a[href^="mailto:"], a[href^="tel:"]');
    if (!link) { return; }
    var method = link.protocol === 'tel:' ? 'phone' : 'email';
    var text = (link.textContent || '').replace(/\s+/g, ' ').trim();
    // Report the button label, never the address or the number itself.
    if (/@|\d{3}/.test(text)) { text = method === 'phone' ? 'phone number' : 'email address'; }
    gtag('event', 'contact_click', { method: method, link_text: text.slice(0, 100) });
  });
})();
