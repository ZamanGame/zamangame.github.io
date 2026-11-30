/*
 * يخلي أزرار التحميل تابع آخر إصدار على GitHub.
 * بينده على GitHub API، ولو مفيش نت أو حصل خطأ، الروابط الثابتة اللي في الصفحة تفضل شغالة زي ما هي.
 * الزرار بيلاقي ملف ZamanGames-Windows-v<version>.zip بالاسم.
 * مفيش حجم صفري أو فاضي بيظهر أبدًا: لو الحجم مش معروف، مكانه بيختفي.
 */
(function () {
  'use strict';

  var API = 'https://api.github.com/repos/ZamanGame/zamangames-releases/releases/latest';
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

  getJson(API)
    .then(function (rel) {
      if (!rel || !rel.tag_name || !rel.assets) return;
      var version = String(rel.tag_name).replace(/^v/, '');
      if (!version) return;
      setText('.js-ver-hero', 'آخر إصدار: ' + version);
      setText('.js-ver', 'الإصدار ' + version);

      // الإصدار الواحد: ZamanGames-Windows-v1.0.0.zip (ملف مضغوط، مش ملف البصمة)
      var app = pick(rel.assets, /^ZamanGames-Windows-v[^/]*\.zip$/i);
      if (app) {
        setHrefs('a.js-dl', app.browser_download_url);
        setSize('.js-size', app.size);
        setText('.js-ver', 'الإصدار ' + version);
      }
    })
    .catch(function () { /* الروابط الثابتة في الصفحة تفضل شغالة */ });
  // Android updates live on a separate release channel. Never pick core archives.
  getJson('https://api.github.com/repos/ZamanGame/zaman-cores/releases?per_page=100')
    .then(function (releases) {
      if (!Array.isArray(releases)) return;
      var candidates = releases.filter(function (rel) {
        return !rel.draft && /^m[0-9]+-/.test(rel.tag_name || '') && pick(rel.assets || [], /^zamangames-[^/]+\.apk$/i);
      }).sort(function (a, b) { var av = pick(a.assets, /^zamangames-[^/]+\.apk$/i).name.match(/[0-9]+/g).map(Number); var bv = pick(b.assets, /^zamangames-[^/]+\.apk$/i).name.match(/[0-9]+/g).map(Number); for (var n = 0; n < Math.max(av.length, bv.length); n++) { var delta = (bv[n] || 0) - (av[n] || 0); if (delta) return delta; } return 0; });
      if (!candidates.length) return;
      var rel = candidates[0], app = pick(rel.assets, /^zamangames-[^/]+\.apk$/i);
      if (!/^https:\/\/github\.com\/ZamanGame\/zaman-cores\/releases\/download\//.test(app.browser_download_url || '')) return;
      setHrefs('a.js-android-dl', app.browser_download_url);
      setSize('.js-android-size', app.size);
      setText('.js-android-ver', app.name.replace(/^zamangames-/, '').replace(/\.apk$/i, '') + ' · ' + rel.tag_name.replace(/-[0-9]+\.[0-9]+\.[0-9]+.*$/, ''));
    }).catch(function () { /* Keep the verified static APK link. */ });

  // Linux (AppImage + tar.gz) and the converter: same idea, with the static links as the safe fallback.
  function getJson(url) {
    var key = 'zg:' + url, now = Date.now();
    try {
      var c = JSON.parse(sessionStorage.getItem(key) || 'null');
      if (c && now - c.t < 600000) return Promise.resolve(c.d);
    } catch (e) {}
    return fetch(url, { headers: { 'Accept': 'application/vnd.github+json' } })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (d) { try { if (d) sessionStorage.setItem(key, JSON.stringify({ t: now, d: d })); } catch (e) {} return d; });
  }
  function setHrefsAttr(selector, url) { setHrefs(selector, url); }
  var HOST = /^https:\/\/github\.com\/ZamanGame\/[A-Za-z0-9._-]+\/releases\/(download|tag)\//;
  getJson('https://api.github.com/repos/ZamanGame/zamangames-releases/releases?per_page=100').then(function (releases) {
    if (!Array.isArray(releases)) return;
    var rel = null;
    for (var i = 0; i < releases.length; i++) {
      var r = releases[i];
      if (!r.draft && /^linux-/.test(r.tag_name || '') && pick(r.assets || [], /\.AppImage$/i)) { rel = r; break; }
    }
    if (!rel) return;
    var img = pick(rel.assets, /\.AppImage$/i), tar = pick(rel.assets, /\.tar\.gz$/i);
    if (!HOST.test(img.browser_download_url || '')) return;
    setHrefs('a.js-linux-dl', img.browser_download_url);
    if (tar && HOST.test(tar.browser_download_url || '')) setHrefs('a.js-linux-tar', tar.browser_download_url);
    setHrefs('a.js-linux-page', rel.html_url);
    setText('.js-linux-ver', String(rel.tag_name).replace(/^linux-/, ''));
  }).catch(function () {});
  getJson('https://api.github.com/repos/ZamanGame/zamangames-converter-releases/releases/latest').then(function (rel) {
    if (!rel || !rel.tag_name) return;
    var z = pick(rel.assets || [], /^ZamanGamesConverter-portable-[^/]*\.zip$/i);
    if (!z || !HOST.test(z.browser_download_url || '')) return;
    setHrefs('a.js-conv-dl', z.browser_download_url);
    setHrefs('a.js-conv-page', rel.html_url);
    setText('.js-conv-ver', String(rel.tag_name).replace(/^v/, ''));
    setSize('.js-conv-size', z.size);
  }).catch(function () {});
})();
