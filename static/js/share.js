/* Share row on highlight pages: "Copy link" and the device's own share menu.
   First-party and self-contained: no tracking, nothing loaded from elsewhere.
   Without this script the two buttons stay hidden and the network links still work. */
(function () {
  "use strict";
  var row = document.querySelector(".share");
  if (!row) return;
  var status = row.querySelector(".sh-status");
  var shareBtn = row.querySelector("[data-share]");
  var copyBtn = row.querySelector("[data-copy]");
  var url = copyBtn.getAttribute("data-copy");
  var timer;

  function say(text, keep) {
    clearTimeout(timer);
    status.textContent = text;
    if (!keep) timer = setTimeout(function () { status.textContent = ""; }, 4000);
  }

  function copyByTextarea() {
    var ta = document.createElement("textarea");
    ta.value = url;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function copied() { say("Link copied."); }
  function fallback() {
    if (copyByTextarea()) copied();
    else say("Copy failed. The link is " + url, true);   // stays, so it can be selected by hand
  }

  copyBtn.hidden = false;
  copyBtn.addEventListener("click", function () {
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(copied, fallback);
    else fallback();
  });

  if (typeof navigator.share === "function") {
    shareBtn.hidden = false;
    shareBtn.addEventListener("click", function () {
      navigator.share({ title: row.getAttribute("data-title"), text: row.getAttribute("data-text"), url: url })
        .catch(function (e) {
          if (!e || e.name !== "AbortError") say("The share menu didn't open. Use Copy link instead.");
        });
    });
  }
})();
