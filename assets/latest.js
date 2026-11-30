/*
 * يخلي أزرار التحميل تابع آخر إصدار على GitHub.
 * بينده على GitHub API، ولو مفيش نت أو حصل خطأ، الروابط الثابتة اللي في الصفحة تفضل شغالة زي ما هي.
 * الزرار بيلاقي ملف ZamanGames-Windows-v<version>.zip بالاسم.
 * مفيش حجم صفري أو فاضي بيظهر أبدًا: لو الحجم مش معروف، مكانه بيختفي.
 */
(function () {
  'use strict';

  function sizeLabel(bytes) {
    if (!bytes || !(bytes > 0)) return '';
    var mb = Math.round(bytes / 1000000);
    if (!(mb > 0)) return '';
    return String(mb) + ' ميجا';
  }

  function setText(selector, text) {
    if (!text) return;
    document.querySelectorAll(selector).forEach(function (el) { el.textContent = text; });
  }

  function setSize(selector, bytes) {
    var label = selector === '.js-android-size' && bytes > 0 ? String(Math.round(bytes / 100000) / 10) + ' ميجا' : sizeLabel(bytes);
    document.querySelectorAll(selector).forEach(function (el) {
      var wrap = el.closest('.dl-size') || el;
      if (label) {
        el.textContent = label;
        wrap.style.display = '';
      } else {
        wrap.style.display = 'none';
      }
    });
  }

  function setHrefs(selector, url) {
    if (!url) return;
    document.querySelectorAll(selector).forEach(function (el) { el.href = url; });
  }

  function pick(assets, re) {
    for (var i = 0; i < assets.length; i++) {
      if (re.test(assets[i].name || '')) return assets[i];
    }
    return null;
  }

  function getJson(url) {
    return fetch(url, {cache:'no-store', headers:{'Accept':'application/vnd.github+json'}})
      .then(function(r){if(!r.ok) throw new Error('release source unavailable'); return r.json();});
  }
  function setHrefsAttr(selector, url) { setHrefs(selector, url); }
  var HOST = /^https:\/\/github\.com\/ZamanGame\/[A-Za-z0-9._-]+\/releases\/(download|tag)\//;
  // Everything now lives in ONE repo (zamangames-releases), told apart by tag prefix:
  //   v1.0.x = Windows, android-* = Android, linux-* = Linux, converter-* = converter.
  // The old repos (zaman-cores, zamangames-converter-releases) stay untouched for apps already installed.
  var ALL = 'https://api.github.com/repos/ZamanGame/zamangames-releases/releases?per_page=100';
  function find(releases, tagRe, assetRe) {
    for (var i = 0; i < releases.length; i++) {
      var r = releases[i];
      if (!r.draft && tagRe.test(r.tag_name || '') && pick(r.assets || [], assetRe)) return r;
    }
    return null;
  }
  function vkey(tag) { return (String(tag).match(/[0-9]+/g) || []).map(Number); }
  function newest(releases, tagRe, assetRe) {
    var c = releases.filter(function (r) { return !r.draft && tagRe.test(r.tag_name || '') && pick(r.assets || [], assetRe); });
    c.sort(function (a, b) { var x = vkey(a.tag_name), y = vkey(b.tag_name); for (var n = 0; n < Math.max(x.length, y.length); n++) { var d = (y[n] || 0) - (x[n] || 0); if (d) return d; } return 0; });
    return c[0] || null;
  }
  function applyReleases(releases) {
    if (!Array.isArray(releases)) return;
    // Windows
    var rel = newest(releases, /^v[0-9]/, /^ZamanGames-Windows-v[^/]*\.zip$/i);
    if (rel) {
      var version = String(rel.tag_name).replace(/^v/, '');
      var app = pick(rel.assets, /^ZamanGames-Windows-v[^/]*\.zip$/i);
      setText('.js-ver-hero', 'آخر إصدار: ' + version);
      setText('.js-win-ver', version);
      setText('.js-ver', 'الإصدار ' + version);
      if (app && HOST.test(app.browser_download_url || '')) {
        setHrefs('a.js-dl', app.browser_download_url);
        setSize('.js-size', app.size);
      }
    }
    // Android
    var ar = newest(releases, /^android-[0-9]/, /^zamangames-[^/]+\.apk$/i);
    if (ar) {
      var apk = pick(ar.assets, /^zamangames-[^/]+\.apk$/i);
      if (HOST.test(apk.browser_download_url || '')) {
        setHrefs('a.js-android-dl', apk.browser_download_url);
        setSize('.js-android-size', apk.size);
        setText('.js-android-ver', apk.name.replace(/^zamangames-/, '').replace(/\.apk$/i, ''));
      }
    }
    // Linux
    var lr = newest(releases, /^linux-/, /\.AppImage$/i);
    if (lr) {
      var img = pick(lr.assets, /\.AppImage$/i), tar = pick(lr.assets, /\.tar\.gz$/i);
      if (HOST.test(img.browser_download_url || '')) {
        setHrefs('a.js-linux-dl', img.browser_download_url);
        setSize('.js-linux-size', img.size);
        if(tar) setSize('.js-linux-tar-size', tar.size);
        if (tar && HOST.test(tar.browser_download_url || '')) setHrefs('a.js-linux-tar', tar.browser_download_url);
        setHrefs('a.js-linux-page', lr.html_url);
        setText('.js-linux-ver', String(lr.tag_name).replace(/^linux-/, ''));
      }
    }
    // Converter
    var cr = newest(releases, /^converter-[0-9]/, /^ZamanGamesConverter-portable-[^/]*\.zip$/i);
    if (cr) {
      var z = pick(cr.assets, /^ZamanGamesConverter-portable-[^/]*\.zip$/i);
      if (HOST.test(z.browser_download_url || '')) {
        setHrefs('a.js-conv-dl', z.browser_download_url);
        setHrefs('a.js-conv-page', cr.html_url);
        setText('.js-conv-ver', String(cr.tag_name).replace(/^converter-/, ''));
        setSize('.js-conv-size', z.size);
      }
    }
  }
  var busy=false;
  function refresh(){
    if(busy) return; busy=true;
    getJson(ALL + '&fresh=' + Date.now()).catch(function(){
      return fetch('assets/releases.json?t='+Date.now(),{cache:'no-store'}).then(function(r){if(!r.ok) throw new Error('snapshot unavailable');return r.json();});
    }).then(function(releases){applyReleases(releases);}).catch(function(){ /* Keep last verified links. */ }).finally(function(){busy=false;});
  }
  refresh();
  window.addEventListener('pageshow',refresh);
  document.addEventListener('visibilitychange',function(){if(!document.hidden)refresh();});
  setInterval(function(){if(!document.hidden)refresh();},60000);

})();
