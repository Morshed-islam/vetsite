(function () {
  // Mobile nav
  var toggle = document.querySelector(".nav-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var nav = document.querySelector(".nav");
      var header = document.querySelector(".header");
      if (nav && header) nav.style.top = Math.max(0, header.getBoundingClientRect().bottom) + "px";
      var open = document.body.classList.toggle("nav-open");
      toggle.setAttribute("aria-expanded", open);
      toggle.querySelector("i").className = open ? "bi bi-x-lg" : "bi bi-list";
    });
  }
  document.querySelectorAll(".dd > button").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      if (window.innerWidth <= 1200) {
        e.preventDefault();
        var dd = btn.parentElement;
        dd.classList.toggle("open");
        btn.setAttribute("aria-expanded", dd.classList.contains("open"));
      }
    });
  });

  // Reveal on scroll
  var els = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
      });
    }, { threshold: 0.12 });
    els.forEach(function (el) { io.observe(el); });
  } else {
    els.forEach(function (el) { el.classList.add("in"); });
  }

  // Count-up stats
  var bn = "০১২৩৪৫৬৭৮৯";
  function toBn(n) { return String(n).replace(/\d/g, function (d) { return bn[d]; }); }
  document.querySelectorAll("[data-count]").forEach(function (el) {
    var target = parseInt(el.getAttribute("data-count"), 10) || 0;
    var suffix = el.getAttribute("data-suffix") || "";
    var run = function () {
      var start = null;
      var step = function (t) {
        if (!start) start = t;
        var p = Math.min((t - start) / 1400, 1);
        var v = Math.floor(target * (1 - Math.pow(1 - p, 3)));
        el.textContent = toBn(v.toLocaleString("en-US")) + suffix;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    if ("IntersectionObserver" in window) {
      var o = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { run(); o.disconnect(); } });
      o.observe(el);
    } else { run(); }
  });

  // Copy buttons
  document.querySelectorAll("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      var txt = b.getAttribute("data-copy");
      var done = function () { var o = b.textContent; b.textContent = "কপি হয়েছে ✓"; setTimeout(function () { b.textContent = o; }, 1500); };
      if (navigator.clipboard) { navigator.clipboard.writeText(txt).then(done, done); } else { done(); }
    });
  });

  // Booking form: live price preview
  var form = document.getElementById("booking-form");
  if (form) {
    var prices = JSON.parse(document.getElementById("price-data").textContent);
    var svc = form.querySelector("[name=service]");
    var crs = form.querySelector("[name=course]");
    var out = document.getElementById("amount-preview");
    var label = document.getElementById("item-preview");
    var update = function () {
      var amount = null, name = "—";
      if (crs && crs.value && prices.courses[crs.value]) {
        amount = prices.courses[crs.value].price; name = prices.courses[crs.value].name;
      } else if (svc && svc.value && prices.services[svc.value]) {
        amount = prices.services[svc.value].price; name = prices.services[svc.value].name;
      }
      label.textContent = name;
      out.textContent = amount === null ? "—" : (amount > 0 ? "৳" + toBn(amount.toLocaleString("en-US")) : "আলোচনা সাপেক্ষে");
    };
    [svc, crs].forEach(function (el) { if (el) el.addEventListener("change", update); });
    update();
  }
})();
