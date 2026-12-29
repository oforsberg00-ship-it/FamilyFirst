// Gör butikslänkar till partnerlänkar i klickögonblicket, enligt partner.json.
// Sidan visar alltid den vanliga produktadressen (bra för Google). Utan mall ändras ingenting.
(function () {
  var mallar = null;
  var bas = (document.currentScript && document.currentScript.src || "").replace(/partner\.js.*$/, "");
  fetch(bas + "partner.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (j) { mallar = (j && j.butiker) || {}; }).catch(function () { mallar = {}; });
  function mall(href) {
    if (!mallar) return "";
    try { var h = new URL(href).hostname.replace(/^www\./, ""); } catch (e) { return ""; }
    for (var k in mallar) if (h === k || h.slice(-k.length - 1) === "." + k) return mallar[k].mall || "";
    return "";
  }
  function byt(e) {
    var a = e.target.closest && e.target.closest("a[href^='http']");
    if (!a || a.dataset.partner) return;
    // Bara länkar som är märkta Reklam på sidan. Källänkar till samma tillverkare lämnas orörda.
    if (getComputedStyle(a, "::after").content.indexOf("Reklam") < 0) return;
    var m = mall(a.href);
    if (!m) return;
    a.dataset.partner = "1";
    a.rel = "sponsored noopener";
    a.href = m.replace("{url}", encodeURIComponent(a.href));
  }
  document.addEventListener("mousedown", byt, true);
  document.addEventListener("touchstart", byt, { capture: true, passive: true });
  document.addEventListener("keydown", function (e) { if (e.key === "Enter") byt(e); }, true);
  document.addEventListener("click", byt, true);
})();
