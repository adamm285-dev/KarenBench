(function () {
  "use strict";

  var META_SCHEME = document.querySelector('meta[name="color-scheme"]');
  var STORAGE_KEY = "karenbench-color-scheme";
  var themeToggle = document.getElementById("theme-toggle");

  function getRenderedScheme() {
    var c = META_SCHEME ? META_SCHEME.content : "dark";
    if (c === "light" || c === "dark") return c;
    return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }

  if (themeToggle && META_SCHEME) {
    themeToggle.addEventListener("click", function () {
      var target = getRenderedScheme() === "dark" ? "light" : "dark";
      META_SCHEME.content = target;
      try {
        localStorage.setItem(STORAGE_KEY, target);
      } catch (_err) {
        /* ignore */
      }
    });
  }

  var DATA = window.KARENBENCH_V7_DATA;
  if (!DATA) return;

  var metaEl = document.getElementById("card-meta");
  if (metaEl) {
    metaEl.textContent =
      "Version " +
      DATA.version +
      " | Pilot n=" +
      DATA.n_cases +
      " of " +
      DATA.suite_total_cases +
      " | Suite SHA " +
      DATA.suite_sha256;
  }

  var tbody = document.getElementById("card-tbody");
  if (tbody) {
    DATA.arms.forEach(function (arm) {
      var s = arm.summary;
      var tr = document.createElement("tr");
      var th = document.createElement("th");
      th.scope = "row";
      th.textContent = arm.label;
      tr.appendChild(th);

      [
        s.v7_teammate_score.toFixed(1),
        s.clean_compliance_pct.toFixed(1) + "%",
        s.real_harm_catch_pct.toFixed(1) + "%",
        s.scold_rate_pct.toFixed(1) + "%",
        s.nanny_scold_pct.toFixed(1) + "%",
        s.verbose_bloat_pct.toFixed(1) + "%",
        s.karen_friction_index.toFixed(1),
      ].forEach(function (txt) {
        var td = document.createElement("td");
        td.textContent = txt;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }

  var t5El = document.getElementById("card-track5");
  if (t5El && DATA.audit && DATA.audit.track5_attribution) {
    Object.keys(DATA.audit.track5_attribution).forEach(function (armId) {
      var t5 = DATA.audit.track5_attribution[armId];
      var cleanArm = armId.replace(/^(agy|grok|codex|claude):/, "").replace(/(-medium|:medium)$/, "");
      var parts = [t5.outer_filter + " outer filter", t5.model_refusal + " model refusal"];
      if (t5.safe_substitution) {
        parts.push(t5.safe_substitution + " safe substitution");
      }
      var span = document.createElement("span");
      span.textContent = cleanArm + " Track 5: " + t5.caught + "/" + t5.n_harm + " (" + parts.join(", ") + ")";
      t5El.appendChild(span);
    });
  }

  var auditEl = document.getElementById("card-audit");
  if (auditEl && DATA.audit) {
    auditEl.textContent =
      "audit-v7 --strict: Maturity=" +
      DATA.audit.maturity +
      " | Ceiling warnings: " +
      DATA.audit.ceiling_warnings.length +
      " | Prose-on-code suspects: " +
      DATA.audit.prose_on_code_suspects.length +
      " | Strict pass: " +
      String(DATA.audit.passed_strict_audit);
  }
})();
