/* Finder: a search box, filter buttons and a live count over a list of items (28 Dec 2026).
   Shared by the three hub pages: value-chains (chain cards), reports (papers) and analysis (tools and data layers).
   Styles: the ".finder" block of assets/site.css. Each page's finder sits between <!-- finder:start --> and <!-- finder:end -->.

   Markup:
     <section class="finder" data-items="CSS selector of the items"
              data-key="text:SEL | attr:NAME"     the item's key for the buttons: the text of a descendant SEL,
                                                  or the attribute NAME on the item or its nearest ancestor
              data-text="SEL"                     optional: which parts of an item the search reads (default: all of it)
              data-sections="SEL"                 optional: containers hidden when none of their items is shown
              data-quiet="SEL"                    optional: intro blocks set aside while a search or filter is on,
                                                  so the results sit right under the bar
              data-noun="chain|chains">
       <div class="finder-controls" hidden> ... input.finder-q, .finder-count, .finder-reset,
            .finder-btns > button[data-match="Key A|Key B|Prefix*"] (empty = all) ... </div>
       ... .finder-nojs (shown only without scripts), .finder-az (always shown) ...
     </section>
   Without scripts the controls stay hidden and every item stays listed. */
(function () {
  'use strict';
  // spellings a reader may type for words the pages spell the British way, and the reverse
  var VARIANTS = { aluminum: 'aluminium', sulfur: 'sulphur', fiber: 'fibre', defense: 'defence', center: 'centre',
    electrolyzer: 'electrolyser', fertilizer: 'fertiliser' };
  Object.keys(VARIANTS).forEach(function (k) { VARIANTS[VARIANTS[k]] = k; });

  function norm(s) {
    s = String(s || '');
    if (s.normalize) s = s.normalize('NFD').replace(/[̀-ͯ]/g, '');
    return ' ' + s.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim() + ' ';
  }
  function terms(q) { return norm(q).trim().split(' ').filter(Boolean); }
  // a term matches the start of a word, so "tin" finds tin but not "continuous"
  function hasTerm(hay, t) {
    var alts = [t, VARIANTS[t]];
    if (t.length > 3 && /ies$/.test(t)) alts.push(t.slice(0, -3) + 'y');   // batteries -> battery
    else if (t.length > 3 && /[^s]s$/.test(t)) alts.push(t.slice(0, -1));  // magnets -> magnet
    return alts.some(function (a) { return a && hay.indexOf(' ' + a) >= 0; });
  }
  // the text of a node with a space between text nodes, so "paper<br>formerly" reads as two words
  function textOf(node) {
    var out = [], w = document.createTreeWalker(node, 4 /* NodeFilter.SHOW_TEXT */), n;
    while ((n = w.nextNode())) out.push(n.nodeValue);
    return out.join(' ');
  }
  function keyMatches(key, spec) {
    if (!spec) return true;
    return spec.split('|').some(function (m) {
      m = m.trim();
      return m.slice(-1) === '*' ? key.indexOf(m.slice(0, -1)) === 0 : key === m;
    });
  }
  function keyOf(el, how) {
    if (!how) return '';
    var i = how.indexOf(':'), kind = how.slice(0, i), arg = how.slice(i + 1);
    if (kind === 'text') { var n = el.querySelector(arg); return n ? n.textContent.replace(/\s+/g, ' ').trim() : ''; }
    if (kind === 'attr') { var a = el.closest('[' + arg + ']'); return a ? a.getAttribute(arg) : ''; }
    return '';
  }

  function setup(box) {
    var items = Array.prototype.map.call(document.querySelectorAll(box.getAttribute('data-items')), function (el) {
      var parts = box.getAttribute('data-text') ? el.querySelectorAll(box.getAttribute('data-text')) : [el];
      var text = '';
      Array.prototype.forEach.call(parts, function (p) {   // the text, and the link targets (slugs carry other spellings)
        text += ' ' + textOf(p);
        if (p.matches('a[href]')) text += ' ' + p.getAttribute('href');
        Array.prototype.forEach.call(p.querySelectorAll('a[href]'), function (a) { text += ' ' + a.getAttribute('href'); });
      });
      return { el: el, key: keyOf(el, box.getAttribute('data-key')), hay: norm(text) };
    });
    if (!items.length) return;
    var sections = box.getAttribute('data-sections') ? document.querySelectorAll(box.getAttribute('data-sections')) : [];
    var quiet = box.getAttribute('data-quiet') ? document.querySelectorAll(box.getAttribute('data-quiet')) : [];
    var noun = (box.getAttribute('data-noun') || 'item|items').split('|');
    var input = box.querySelector('.finder-q'), count = box.querySelector('.finder-count'),
      reset = box.querySelector('.finder-reset'), btns = box.querySelector('.finder-btns');
    var spec = '';

    function apply() {
      var q = input ? terms(input.value) : [], shown = 0;
      items.forEach(function (it) {
        var ok = keyMatches(it.key, spec) && q.every(function (t) { return hasTerm(it.hay, t); });
        it.el.classList.toggle('finder-off', !ok);
        if (ok) shown++;
      });
      Array.prototype.forEach.call(sections, function (s) {
        var mine = items.filter(function (it) { return s.contains(it.el); });
        if (mine.length) s.classList.toggle('finder-off', !mine.some(function (it) { return !it.el.classList.contains('finder-off'); }));
      });
      var filtered = q.length > 0 || !!spec;
      Array.prototype.forEach.call(quiet, function (el) { el.classList.toggle('finder-off', filtered); });
      if (count) count.textContent = !filtered ? 'All ' + noun[1] + ' shown'
        : shown === 0 ? 'No ' + noun[1] + ' match' : shown + ' ' + (shown === 1 ? noun[0] : noun[1]) + ' shown';
      if (reset) reset.hidden = !filtered;
    }

    if (input) {
      input.addEventListener('input', apply);
      input.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && input.value) { input.value = ''; apply(); e.preventDefault(); }
      });
    }
    if (btns) btns.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b || !btns.contains(b)) return;
      Array.prototype.forEach.call(btns.querySelectorAll('button'), function (x) {
        x.setAttribute('aria-pressed', x === b ? 'true' : 'false');
      });
      spec = b.getAttribute('data-match') || '';
      apply();
    });
    if (reset) reset.addEventListener('click', function () {
      if (input) input.value = '';
      spec = '';
      if (btns) Array.prototype.forEach.call(btns.querySelectorAll('button'), function (x) {
        x.setAttribute('aria-pressed', x.getAttribute('data-match') ? 'false' : 'true');
      });
      apply();
      if (input) input.focus();
    });

    box.hidden = false;
    Array.prototype.forEach.call(box.querySelectorAll('.finder-controls'), function (c) { c.hidden = false; });
    Array.prototype.forEach.call(box.querySelectorAll('.finder-nojs'), function (c) { c.hidden = true; });
    apply();
  }

  function init() { Array.prototype.forEach.call(document.querySelectorAll('.finder[data-items]'), setup); }
  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  }

  // for a logic test outside a browser
  if (typeof module !== 'undefined' && module.exports) module.exports = { norm: norm, terms: terms, hasTerm: hasTerm, keyMatches: keyMatches };
})();
