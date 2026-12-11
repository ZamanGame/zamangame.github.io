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
  var ALL = 'https://api.github.com/repos/ZamanGame/zamangames-releases/releases?per_page=100';
  function find(releases, tagRe, assetRe) {
    for (var i = 0; i < releases.length; i++) {
      var r = releases[i];
      if (!r.draft && tagRe.test(r.tag_name || '') && !/test|nightly|debug|rc/i.test(r.tag_name || '') && pick(r.assets || [], assetRe)) return r;
    }
    return null;
  }
  function vkey(tag) { return (String(tag).match(/[0-9]+/g) || []).map(Number); }
  function newest(releases, tagRe, assetRe) {
    var c = releases.filter(function (r) { return !r.draft && tagRe.test(r.tag_name || '') && !/test|nightly|debug|rc/i.test(r.tag_name || '') && pick(r.assets || [], assetRe); });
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
  function status(text){
    var el=document.getElementById('release-data-status');
    if(!el){el=document.createElement('p');el.id='release-data-status';el.style.cssText='font-size:12px;color:#aab8ce;margin:12px 0';el.setAttribute('role','status');var host=document.querySelector('#downloads .wrap')||document.querySelector('main')||document.body;host.insertBefore(el,host.firstChild);}
    el.textContent=text;
  }
  function liveReleases(page,all){
    return getJson(ALL+'&page='+page+'&fresh='+Date.now()).then(function(rows){
      if(!Array.isArray(rows))throw new Error('invalid releases');
      all=all.concat(rows);
      if(rows.length===100 && page<50)return liveReleases(page+1,all);
      if(rows.length===100)throw new Error('pagination limit');
      return all;
    });
  }
  // الطابع الزمني بيتكتب بإيدينا: سنة/شهر/يوم، وساعة 12 ساعة، وص/م محسوبة من ساعة القاهرة
  // نفسها (00:00–11:59 ص، 12:00–23:59 م)، مش من صيغة اللغة اللي المتصفح بيطلعها.
  function cairoStamp(date){
    var parts={};
    new Intl.DateTimeFormat('en-GB',{timeZone:'Africa/Cairo',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).formatToParts(date).forEach(function(p){parts[p.type]=p.value;});
    var h=parseInt(parts.hour,10)%24;
    var h12=h%12;if(h12===0)h12=12;
    return parts.year+'/'+parts.month+'/'+parts.day+'، '+h12+':'+parts.minute+':'+parts.second+(h<12?' ص':' م');
  }
  function refresh(){
    if(busy)return;busy=true;
    liveReleases(1,[]).then(function(releases){applyReleases(releases);status('آخر تحقق: '+cairoStamp(new Date()));}).catch(function(){
      return fetch('assets/releases.json?t='+Date.now(),{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error('snapshot unavailable');return r.json();}).then(function(data){
        if(!data.generated_at||!Array.isArray(data.releases))throw new Error('undated snapshot');
        applyReleases(data.releases);
        var date=new Date(data.generated_at);if(!isFinite(date.getTime()))throw new Error('invalid date');
        var formatted=cairoStamp(date);
        status((Date.now()-date.getTime()>900000?'تعذر التحقق من الأحدث. بيانات محفوظة بتاريخ: ':'بيانات محفوظة بتاريخ: ')+formatted);
      });
    }).catch(function(){status('تعذر التحقق من أحدث الإصدارات. الروابط المعروضة من آخر نشر للموقع.');}).finally(function(){busy=false;});
  }
  refresh();
  window.addEventListener('pageshow',refresh);
  document.addEventListener('visibilitychange',function(){if(!document.hidden)refresh();});
  setInterval(function(){if(!document.hidden)refresh();},60000);
})();
