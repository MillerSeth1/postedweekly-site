/* Posted Weekly share buttons (added Dec 25, 2026).
   Copy link, the native Share button (only where navigator.share exists), and
   GA4 "share" events. No third-party code. */
(function () {
  var rows = [].slice.call(document.querySelectorAll("[data-share]"));
  if (!rows.length) return;
  var canNative = typeof navigator.share === "function";

  function track(row, method) {
    if (typeof window.gtag === "function") {
      window.gtag("event", "share", {
        method: method,
        content_type: row.getAttribute("data-share-type"),
        item_id: row.getAttribute("data-share-id")
      });
    }
  }

  function say(row, msg) {
    var s = row.querySelector(".share-status");
    if (!s) return;
    s.textContent = msg;
    clearTimeout(s._t);
    s._t = setTimeout(function () { s.textContent = ""; }, 3000);
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok ? Promise.resolve() : Promise.reject(new Error("copy failed"));
  }

  function copyLink(text) {
    if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () { return fallbackCopy(text); });
    }
    return fallbackCopy(text);
  }

  rows.forEach(function (row) {
    var url = row.getAttribute("data-share-url");
    var title = row.getAttribute("data-share-title");
    var native = row.querySelector(".share-btn-native");
    if (native && canNative) native.hidden = false;

    row.addEventListener("click", function (ev) {
      var btn = ev.target.closest ? ev.target.closest("[data-share-method]") : null;
      if (!btn || !row.contains(btn)) return;
      var method = btn.getAttribute("data-share-method");
      if (method === "copy") {
        copyLink(url).then(function () {
          say(row, "Link copied");
          track(row, "copy");
        }, function () {
          say(row, "Copy failed. Copy it from the address bar.");
        });
      } else if (method === "native") {
        track(row, "native");
        navigator.share({ title: title, url: url }).catch(function () {});
      } else {
        track(row, method);
      }
    });
  });
})();
