/* ==========================================================================
   Ray AI Studio — app.js
   Renders the dashboard from data/live-status.json (falls back to
   assets/js/fallback.js when the file cannot be read).
   ========================================================================== */
(function () {
  "use strict";

  var DATA = window.RAY_STUDIO_FALLBACK || null;
  var WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"];
  var state = {
    selected: "alpi",
    fetched: false,
    fetchFailed: false,
    toastTimer: 0
  };

  var $ = function (sel, root) {
    return (root || document).querySelector(sel);
  };

  function h(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function pad(n) {
    return n < 10 ? "0" + n : String(n);
  }

  /* ---------- KST time helpers ---------- */
  var kstFormatter = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Seoul",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    weekday: "short",
    hour12: false
  });

  function kstParts(date) {
    var out = {};
    kstFormatter.formatToParts(date).forEach(function (p) {
      out[p.type] = p.value;
    });
    var wd = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 }[out.weekday];
    var hour = parseInt(out.hour, 10) % 24;
    return {
      y: parseInt(out.year, 10),
      m: parseInt(out.month, 10),
      d: parseInt(out.day, 10),
      h: hour,
      mi: parseInt(out.minute, 10),
      s: parseInt(out.second, 10),
      wd: wd,
      wall: Date.UTC(parseInt(out.year, 10), parseInt(out.month, 10) - 1, parseInt(out.day, 10), hour, parseInt(out.minute, 10), parseInt(out.second, 10))
    };
  }

  function kstNow() {
    return kstParts(new Date());
  }

  function wallOfDate(date) {
    var p = kstParts(date);
    return p.wall;
  }

  function wallFromISO(iso) {
    var ms = Date.parse(iso);
    if (isNaN(ms)) return NaN;
    return wallOfDate(new Date(ms));
  }

  function fmtClock(d) {
    var p = kstParts(d);
    return pad(p.h) + ":" + pad(p.mi) + ":" + pad(p.s);
  }

  function wallLabel(wall, withWeekday) {
    var d = new Date(wall);
    var base = pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate());
    if (withWeekday) base += " (" + WEEKDAYS[d.getUTCDay()] + ")";
    return base + " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes());
  }

  function fmtGenerated(iso) {
    var wall = wallFromISO(iso);
    if (isNaN(wall)) return "—";
    var d = new Date(wall);
    return pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()) + " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes());
  }

  function relativeFrom(iso) {
    var ms = Date.parse(iso);
    if (isNaN(ms)) return "";
    var diff = Date.now() - ms;
    if (diff < 0) return "방금";
    var min = Math.floor(diff / 60000);
    if (min < 1) return "방금";
    if (min < 60) return min + "분 전";
    var hr = Math.floor(min / 60);
    if (hr < 24) return hr + "시간 전";
    return Math.floor(hr / 24) + "일 전";
  }

  function nextWeekly(days, time, now) {
    var parts = time.split(":");
    var hh = parseInt(parts[0], 10);
    var mm = parseInt(parts[1], 10);
    for (var i = 0; i < 8; i++) {
      var day = new Date(Date.UTC(now.y, now.m - 1, now.d + i));
      if (days.indexOf(day.getUTCDay()) === -1) continue;
      var target = Date.UTC(now.y, now.m - 1, now.d + i, hh, mm, 0);
      if (target > now.wall + 999) return target;
    }
    return null;
  }

  function scheduleTarget(entry, now) {
    if (entry.type === "weekly") return nextWeekly(entry.days, entry.time, now);
    return wallFromISO(entry.at);
  }

  function duration(ms) {
    if (ms < 0) ms = 0;
    var total = Math.floor(ms / 1000);
    var d = Math.floor(total / 86400);
    var hh = Math.floor((total % 86400) / 3600);
    var mm = Math.floor((total % 3600) / 60);
    var ss = total % 60;
    return (d > 0 ? d + "일 " : "") + pad(hh) + ":" + pad(mm) + ":" + pad(ss);
  }

  /* ---------- theme ---------- */
  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    var btn = $("#theme-toggle");
    if (btn) {
      var isLight = theme === "light";
      btn.setAttribute("aria-pressed", isLight ? "true" : "false");
      btn.setAttribute("aria-label", isLight ? "어두운 화면으로 전환" : "밝은 화면으로 전환");
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "light" ? "#eef3ec" : "#060b09");
    try {
      localStorage.setItem("ray-studio-theme", theme);
    } catch (e) {}
  }

  function initTheme() {
    var current = document.documentElement.dataset.theme || "dark";
    applyTheme(current);
    var btn = $("#theme-toggle");
    if (btn) {
      btn.addEventListener("click", function () {
        applyTheme(document.documentElement.dataset.theme === "light" ? "dark" : "light");
      });
    }
  }

  /* ---------- toast + copy ---------- */
  function toast(message) {
    var el = $("#toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("is-show");
    window.clearTimeout(state.toastTimer);
    state.toastTimer = window.setTimeout(function () {
      el.classList.remove("is-show");
    }, 2600);
  }

  function copyText(text, done) {
    var finish = function (ok) {
      if (ok) {
        toast(done || "문구가 복사되었습니다 · 채팅에 붙여넣어 주세요");
      } else {
        toast("복사하지 못했습니다. 문구를 직접 선택해 주세요.");
      }
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () {
        finish(true);
      }).catch(function () {
        fallbackCopy(text, finish);
      });
    } else {
      fallbackCopy(text, finish);
    }
  }

  function fallbackCopy(text, finish) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-1000px";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(ta);
      finish(ok);
    } catch (e) {
      finish(false);
    }
  }

  /* ---------- render: header ---------- */
  function renderHeader(data) {
    var sub = $("#brand-sub");
    if (sub && data.subtitle) sub.textContent = data.subtitle;

    var generated = $("#generated-at");
    if (generated) {
      generated.textContent = "기준 " + fmtGenerated(data.generated_at) + " KST · " + relativeFrom(data.generated_at);
    }

    var sceneDate = $("#scene-date");
    if (sceneDate) {
      var wall = wallFromISO(data.generated_at);
      if (!isNaN(wall)) {
        var d = new Date(wall);
        sceneDate.textContent = pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate());
      }
    }

    var sceneNote = $("#scene-note");
    if (sceneNote) sceneNote.textContent = "데이터 기준 " + fmtGenerated(data.generated_at) + " KST";

    var summaryMeta = $("#summary-meta");
    if (summaryMeta) summaryMeta.textContent = fmtGenerated(data.generated_at) + " KST 기준";

    var fv = $("#footer-version");
    if (fv) fv.textContent = (data.title || "Ray AI Studio") + " v" + (data.version || "1.0.0");
    var fg = $("#footer-generated");
    if (fg) fg.textContent = "데이터 기준 " + fmtGenerated(data.generated_at) + " KST (" + relativeFrom(data.generated_at) + ")";
    var fd = $("#footer-disclosure");
    if (fd && data.notes && data.notes.disclosure) fd.textContent = data.notes.disclosure;
    var fs = $("#footer-source");
    if (fs && data.notes) fs.textContent = (data.notes.source || "") + " · " + (data.notes.next_update || "");

    renderPills(data);
  }

  function renderPills(data) {
    var wrap = $("#status-pills");
    if (!wrap) return;
    wrap.replaceChildren();

    (data.summary || []).forEach(function (item) {
      var pill = h("span", "pill" + (item.tone ? " pill--" + item.tone : ""));
      pill.appendChild(h("i", "dot"));
      pill.appendChild(document.createTextNode(item.label + " "));
      pill.appendChild(h("strong", null, item.value));
      wrap.appendChild(pill);
    });

    var next = nextSchedule(data);
    if (next) {
      var p = h("span", "pill pill--next");
      p.appendChild(h("i", "dot"));
      p.appendChild(document.createTextNode("다음 "));
      p.appendChild(h("strong", null, next.entry.label));
      var time = h("time");
      time.id = "pill-next";
      time.textContent = duration(next.remaining);
      p.appendChild(time);
      wrap.appendChild(p);
    }

    var datePill = h("span", "pill");
    var now = kstNow();
    datePill.textContent = now.m + "월 " + now.d + "일 (" + WEEKDAYS[now.wd] + ")";
    wrap.appendChild(datePill);
  }

  function nextSchedule(data) {
    var now = kstNow();
    var best = null;
    (data.schedule || []).forEach(function (entry) {
      var target = scheduleTarget(entry, now);
      if (target === null || isNaN(target)) return;
      var remaining = target - now.wall;
      if (remaining <= 0) return;
      if (!best || remaining < best.remaining) best = { entry: entry, remaining: remaining };
    });
    return best;
  }

  function updateNextPill() {
    if (!DATA) return;
    var next = nextSchedule(DATA);
    var el = $("#pill-next");
    if (!el) return;
    if (!next) {
      el.textContent = "—";
      return;
    }
    el.textContent = duration(next.remaining);
  }

  /* ---------- render: scene ---------- */
  function renderScene(data) {
    var figures = $("#figures");
    var booths = $("#booths");
    if (!figures || !booths) return;
    figures.replaceChildren();
    booths.replaceChildren();

    (data.entities || []).forEach(function (entity) {
      if (entity.type === "figure") {
        figures.appendChild(buildFigure(entity));
      } else {
        booths.appendChild(buildBooth(entity));
      }
    });

    selectEntity(state.selected, true);
  }

  function buildFigure(entity) {
    var btn = h("button", "figure");
    btn.type = "button";
    btn.dataset.id = entity.id;
    btn.dataset.select = entity.id;
    btn.setAttribute("aria-label", entity.name + " · " + entity.role + " 상세 보기");
    if (entity.id === "alpi") btn.setAttribute("aria-describedby", "panel");

    var media = h("span", "figure__media");
    var img = h("img");
    img.src = entity.image;
    img.alt = entity.name + " 캐릭터";
    img.loading = entity.id === "alpi" ? "eager" : "lazy";
    img.decoding = "async";
    media.appendChild(img);

    if (entity.status) {
      var now = h("span", "figure__now t-" + (entity.status_tone || "green"));
      now.appendChild(h("i"));
      now.appendChild(document.createTextNode(entity.status));
      media.appendChild(now);
    }

    btn.appendChild(media);

    var plate = h("span", "figure__plate");
    if (entity.badge && entity.badge !== entity.name) plate.appendChild(h("span", "figure__badge", entity.badge));
    plate.appendChild(h("span", "figure__name", entity.name));
    plate.appendChild(h("span", "figure__role", entity.role));
    btn.appendChild(plate);

    return btn;
  }

  function buildBooth(entity) {
    var btn = h("button", "booth");
    btn.type = "button";
    btn.dataset.id = entity.id;
    btn.dataset.select = entity.id;
    btn.setAttribute("aria-label", entity.name + " · " + entity.role + " 상세 보기");
    btn.appendChild(h("span", "booth__icon", entity.icon || "•"));
    btn.appendChild(h("span", "booth__label", entity.name));
    var st = h("span", "booth__status");
    st.appendChild(h("i", "t-" + (entity.status_tone || "green")));
    st.appendChild(document.createTextNode(entity.status || ""));
    btn.appendChild(st);
    return btn;
  }

  function selectEntity(id, initial) {
    var entity = (DATA.entities || []).filter(function (e) { return e.id === id; })[0];
    if (!entity) return;
    state.selected = id;
    document.querySelectorAll("[data-select]").forEach(function (el) {
      var active = el.dataset.id === id;
      el.classList.toggle("is-active", active);
      el.setAttribute("aria-pressed", active ? "true" : "false");
    });
    renderPanel(entity);
    if (!initial && window.matchMedia("(max-width: 960px)").matches) {
      var panel = $("#panel");
      if (panel) panel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  /* ---------- render: detail panel ---------- */
  function renderPanel(entity) {
    var panel = $("#panel");
    if (!panel) return;
    panel.replaceChildren();
    panel.scrollTop = 0;

    var head = h("div", "panel__head");
    head.appendChild(h("span", "panel__eyebrow", "Detail"));
    if (entity.status) {
      head.appendChild(h("span", "chip chip--" + (entity.status_tone || "muted"), entity.status));
    }
    panel.appendChild(head);

    panel.appendChild(h("h2", "panel__title", entity.name));
    panel.appendChild(h("p", "panel__role", entity.role));
    panel.appendChild(h("p", "panel__tag", entity.tag || ""));

    if (entity.stats && entity.stats.length) {
      var stats = h("div", "panel__stats");
      entity.stats.forEach(function (s) {
        var box = h("div", "panel__stat");
        box.appendChild(h("span", null, s.label));
        box.appendChild(h("strong", null, s.value));
        stats.appendChild(box);
      });
      panel.appendChild(stats);
    }

    if (entity.items && entity.items.length) {
      var sub = h("div", "panel__subhead");
      sub.appendChild(h("span", null, "지금"));
      sub.appendChild(h("span", null, entity.items.length + "건"));
      panel.appendChild(sub);

      var list = h("ul", "panel__items");
      entity.items.forEach(function (item) {
        var li = h("li", "panel__item");
        var main = h("div", "panel__item-main");
        main.appendChild(h("span", "panel__item-title", item.title));
        if (item.meta) main.appendChild(h("span", "panel__item-meta", item.meta));
        li.appendChild(main);
        if (item.badge) li.appendChild(h("span", "chip chip--" + (item.tone || "muted"), item.badge));
        list.appendChild(li);
      });
      panel.appendChild(list);
    }

    if (entity.actions && entity.actions.length) {
      var actions = h("div", "panel__actions");
      entity.actions.forEach(function (action, i) {
        if (action.type === "link") {
          var a = h("a", "btn" + (i === 0 ? " btn--primary" : " btn--ghost"), action.label);
          a.href = action.value;
          a.target = "_blank";
          a.rel = "noopener";
          actions.appendChild(a);
          return;
        }
        var btn = h("button", "btn" + (i === 0 ? " btn--primary" : " btn--ghost"), action.label);
        btn.type = "button";
        btn.addEventListener("click", function () {
          if (action.type === "copy") {
            copyText(action.value);
          } else if (action.type === "scroll") {
            scrollToId(action.value);
          } else if (action.type === "miniapp") {
            toast("Pickle 앱에서 열립니다 · 앱이 설치된 휴대폰에서 눌러 주세요");
            window.location.href = action.value;
          }
        });
        actions.appendChild(btn);
      });
      panel.appendChild(actions);
    }

    var foot = h("p", "panel__foot", "Ray AI Studio 실시간 요약 · " + fmtGenerated(DATA.generated_at) + " KST 기준");
    panel.appendChild(foot);
  }

  /* ---------- render: shortcuts ---------- */
  function renderShortcuts(data) {
    var strip = $("#shortcuts");
    if (!strip) return;
    strip.replaceChildren();
    (data.shortcuts || []).forEach(function (sc) {
      var a = h("a", "shortcut");
      a.href = sc.href;
      if (sc.external) {
        a.target = "_blank";
        a.rel = "noopener";
      }
      a.appendChild(h("span", "shortcut__icon", sc.icon || "•"));
      var text = h("span", "shortcut__text");
      text.appendChild(h("strong", null, sc.label));
      text.appendChild(h("span", null, sc.sub || ""));
      a.appendChild(text);
      strip.appendChild(a);
    });
  }

  /* ---------- render: summary ---------- */
  function renderSummary(data) {
    var grid = $("#summary-grid");
    if (!grid) return;
    grid.replaceChildren();
    (data.summary || []).forEach(function (item) {
      var btn = h("button", "summary-card");
      btn.type = "button";
      btn.dataset.tone = item.tone || "green";
      btn.setAttribute("aria-label", item.label + " " + item.value + " · " + item.sub + " · 관련 항목으로 이동");

      var label = h("span", "summary-card__label");
      label.appendChild(h("i"));
      label.appendChild(document.createTextNode(item.label));
      btn.appendChild(label);
      btn.appendChild(h("span", "summary-card__value", item.value));
      btn.appendChild(h("span", "summary-card__sub", item.sub));
      btn.appendChild(h("span", "summary-card__arrow", "→"));

      btn.addEventListener("click", function () {
        scrollToId(item.target);
      });
      grid.appendChild(btn);
    });
  }

  /* ---------- render: team ---------- */
  function renderTeam(data) {
    var grid = $("#team-grid");
    if (!grid) return;
    grid.replaceChildren();

    (data.entities || []).forEach(function (entity) {
      if (entity.type !== "figure") return;
      var card = h("button", "team-card");
      card.type = "button";
      card.dataset.id = entity.id;
      card.dataset.select = entity.id;
      card.dataset.tone = entity.status_tone || "green";
      card.setAttribute("aria-label", entity.name + " · " + entity.role + " 상세 보기");

      var media = h("span", "team-card__media");
      if (entity.image) {
        var img = h("img");
        img.src = entity.image;
        img.alt = entity.name + " 캐릭터";
        img.loading = "lazy";
        img.decoding = "async";
        media.appendChild(img);
      }
      card.appendChild(media);

      var body = h("span", "team-card__body");
      if (entity.badge) body.appendChild(h("span", "team-card__badge", entity.badge));
      body.appendChild(h("span", "team-card__name", entity.name));
      body.appendChild(h("span", "team-card__role", entity.role));
      var chip = h("span", "chip chip--" + (entity.status_tone || "green"), entity.status || "");
      body.appendChild(chip);
      if (entity.tag) body.appendChild(h("span", "team-card__tag", entity.tag));
      body.appendChild(h("span", "team-card__more", "상세 보기 →"));
      card.appendChild(body);

      grid.appendChild(card);
    });
  }

  /* ---------- render: queue ---------- */
  function renderQueue(data) {
    var grid = $("#queue-grid");
    if (!grid) return;
    grid.replaceChildren();

    (data.queue || []).forEach(function (item) {
      var card = h("article", "queue-card");
      card.dataset.stage = item.stage_key || "waiting";
      card.dataset.priority = String(item.priority || "");

      var top = h("div", "queue-card__top");
      top.appendChild(h("span", "queue-card__prio", item.priority + "순위"));
      top.appendChild(h("span", "chip chip--" + toneOfStage(item.stage_key), item.stage));
      card.appendChild(top);

      card.appendChild(h("h3", null, item.title));

      var meta = h("div", "queue-card__meta");
      meta.appendChild(h("span", null, item.kind));
      meta.appendChild(h("span", "sep", "·"));
      meta.appendChild(h("span", null, item.channel));
      card.appendChild(meta);

      card.appendChild(h("p", "queue-card__note", item.note || ""));

      var progress = h("div", "progress");
      var bar = h("div", "progress__bar");
      var fill = h("span", "progress__fill");
      var indeterminate = item.progress === null || item.progress === undefined;
      if (indeterminate) {
        fill.classList.add("is-indeterminate");
      } else {
        fill.style.setProperty("--p", (item.progress || 0) + "%");
      }
      bar.appendChild(fill);
      progress.appendChild(bar);
      var plabel = h("div", "progress__label");
      plabel.appendChild(h("span", null, item.due_label || ""));
      plabel.appendChild(h("span", null, indeterminate ? "진행 중" : (item.progress || 0) + "%"));
      progress.appendChild(plabel);
      card.appendChild(progress);

      var foot = h("div", "queue-card__foot");
      var owner = h("span", "queue-card__owner");
      owner.appendChild(document.createTextNode("담당 "));
      owner.appendChild(h("b", null, item.owner || "코덱스"));
      foot.appendChild(owner);

      var actions = h("div", "queue-card__actions");
      var approve = h("button", "btn btn--sm btn--primary", "승인 문구 복사");
      approve.type = "button";
      approve.addEventListener("click", function () {
        copyText(item.approve_text, "승인 문구가 복사되었습니다 · 채팅에 붙여넣어 주세요");
      });
      actions.appendChild(approve);
      foot.appendChild(actions);
      card.appendChild(foot);

      grid.appendChild(card);
    });

    if (data.upload_plan) grid.appendChild(buildUploadPlan(data.upload_plan));
  }

  function buildUploadPlan(plan) {
    var card = h("article", "queue-card queue-card--plan");
    var top = h("div", "queue-card__top");
    top.appendChild(h("span", "queue-card__prio", "오늘"));
    top.appendChild(h("span", "chip chip--muted", plan.channel || ""));
    card.appendChild(top);
    card.appendChild(h("h3", null, plan.title));

    var list = h("ol", "plan-steps");
    (plan.steps || []).forEach(function (step) {
      var li = h("li");
      li.appendChild(h("span", "plan-time", step.time));
      li.appendChild(h("span", null, step.label));
      list.appendChild(li);
    });
    card.appendChild(list);
    card.appendChild(h("p", "queue-card__note", plan.note || ""));
    return card;
  }

  function toneOfStage(stage) {
    if (stage === "working") return "green";
    if (stage === "ready") return "gold";
    if (stage === "received") return "blue";
    return "muted";
  }

  /* ---------- render: decisions ---------- */
  function renderDecisions(data) {
    var grid = $("#decision-grid");
    if (!grid) return;
    grid.replaceChildren();

    (data.decisions || []).forEach(function (decision) {
      var card = h("article", "decision-card");
      card.dataset.tone = decision.tone || "green";
      card.appendChild(h("h3", null, decision.title));
      card.appendChild(h("p", null, decision.desc));

      var meta = h("div", "decision-card__meta");
      meta.appendChild(h("span", "chip chip--" + (decision.tone || "green"), decision.meta));
      card.appendChild(meta);

      var options = h("div", "decision-card__options");
      (decision.options || []).forEach(function (option, i) {
        var btn = h("button", "btn btn--sm" + (i === 0 ? " btn--primary" : " btn--ghost"), option);
        btn.type = "button";
        btn.addEventListener("click", function () {
          copyText(
            "[결정] " + decision.title + " → " + option,
            "결정 문구가 복사되었습니다 · 채팅에 붙여넣어 주세요"
          );
        });
        options.appendChild(btn);
      });
      card.appendChild(options);
      grid.appendChild(card);
    });
  }

  /* ---------- render: schedule ---------- */
  function renderSchedule(data) {
    var grid = $("#schedule-grid");
    if (!grid) return;
    grid.replaceChildren();

    (data.schedule || []).forEach(function (entry) {
      var card = h("article", "schedule-card");
      card.dataset.id = entry.id;
      card.dataset.tone = entry.tone || "green";

      var top = h("div", "schedule-card__top");
      top.appendChild(h("h3", null, entry.label));
      top.appendChild(h("span", "schedule-card__owner", entry.owner || ""));
      card.appendChild(top);

      var count = h("span", "count");
      count.dataset.count = entry.id;
      count.appendChild(document.createTextNode("--:--:--"));
      card.appendChild(count);

      var at = h("span", "schedule-card__at");
      at.dataset.at = entry.id;
      at.textContent = "—";
      card.appendChild(at);

      card.appendChild(h("span", "schedule-card__note", entry.note || ""));
      grid.appendChild(card);
    });

    updateCountdowns();
  }

  function updateCountdowns() {
    if (!DATA) return;
    var now = kstNow();
    (DATA.schedule || []).forEach(function (entry) {
      var card = document.querySelector('.schedule-card[data-id="' + entry.id + '"]');
      if (!card) return;
      var count = card.querySelector("[data-count]");
      var at = card.querySelector("[data-at]");
      var target = scheduleTarget(entry, now);
      if (target === null || isNaN(target)) return;
      var remaining = target - now.wall;

      if (entry.type === "once" && remaining <= 0) {
        card.classList.add("is-past");
        count.replaceChildren(document.createTextNode("지난 일정"));
        var small = h("small", null, " · 확인 필요");
        count.appendChild(small);
        at.textContent = wallLabel(target, true) + " KST";
        return;
      }

      card.classList.remove("is-past");
      count.replaceChildren(document.createTextNode(duration(remaining)));
      count.appendChild(h("small", null, "남음"));
      at.textContent = (entry.type === "weekly" ? "다음 " : "") + wallLabel(target, true) + " KST";
    });
    updateNextPill();
  }

  /* ---------- render: pipeline ---------- */
  function renderPipeline(data) {
    var grid = $("#pipeline-grid");
    if (!grid) return;
    grid.replaceChildren();
    (data.pipeline || []).forEach(function (step) {
      var card = h("article", "step");
      card.dataset.state = step.state || "next";
      card.appendChild(h("span", "step__num", String(step.step)));
      card.appendChild(h("h3", null, step.title));
      card.appendChild(h("p", null, step.desc));
      card.appendChild(h("span", "step__owner", step.owner));
      grid.appendChild(card);
    });
  }

  /* ---------- helpers ---------- */
  function scrollToId(id) {
    if (!id) return;
    var el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderAll(data) {
    DATA = data;
    renderHeader(data);
    renderScene(data);
    renderShortcuts(data);
    renderSummary(data);
    renderTeam(data);
    renderQueue(data);
    renderDecisions(data);
    renderSchedule(data);
    renderPipeline(data);
  }

  /* ---------- data loading ---------- */
  function loadData(manual) {
    var badge = $("#live-badge");
    return fetch("data/live-status.json?ts=" + Date.now(), { cache: "no-store" })
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then(function (json) {
        state.fetched = true;
        state.fetchFailed = false;
        renderAll(json);
        var ageHours = (Date.now() - Date.parse(json.generated_at)) / 3600000;
        setBadge(ageHours > 12 ? "stale" : "live");
        if (manual) toast("최신 live-status.json을 다시 읽었습니다");
      })
      .catch(function () {
        state.fetchFailed = true;
        setBadge("fallback");
        if (manual) toast("데이터 파일을 읽지 못했습니다 · 내장 스냅샷을 표시합니다");
      });
  }

  function setBadge(mode) {
    var badge = $("#live-badge");
    if (!badge) return;
    var label = badge.querySelector("b");
    if (mode === "live") {
      badge.dataset.state = "live";
      label.textContent = "LIVE";
      badge.title = "data/live-status.json을 읽었습니다";
    } else if (mode === "fallback") {
      badge.dataset.state = "fallback";
      label.textContent = "SNAPSHOT";
      badge.title = "데이터 파일을 읽지 못해 내장 스냅샷을 표시합니다";
    } else if (mode === "stale") {
      badge.dataset.state = "fallback";
      label.textContent = "SNAPSHOT";
      badge.title = "마지막 생성 후 12시간이 지난 스냅샷입니다";
    } else {
      badge.dataset.state = "loading";
      label.textContent = "LOADING";
    }
  }

  /* ---------- events ---------- */
  function bindEvents() {
    document.addEventListener("click", function (event) {
      var selectEl = event.target.closest("[data-select]");
      if (selectEl) {
        event.preventDefault();
        selectEntity(selectEl.dataset.id);
      }
    });

    var refresh = $("#refresh-btn");
    if (refresh) {
      refresh.addEventListener("click", function () {
        loadData(true);
      });
    }
  }

  /* ---------- boot ---------- */
  function syncTopbarHeight() {
    var bar = document.querySelector(".topbar");
    if (!bar) return;
    var height = Math.round(bar.getBoundingClientRect().height);
    if (height > 0) document.documentElement.style.setProperty("--topbar-h", height + "px");
  }

  function boot() {
    initTheme();
    bindEvents();
    syncTopbarHeight();
    window.addEventListener("resize", syncTopbarHeight);
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(syncTopbarHeight).catch(function () {});
    }

    if (!DATA) {
      var panel = $("#panel");
      if (panel) {
        panel.appendChild(h("h2", "panel__title", "데이터를 읽지 못했습니다"));
        panel.appendChild(h("p", "panel__tag", "assets/js/fallback.js 또는 data/live-status.json이 필요합니다."));
      }
      setBadge("fallback");
      return;
    }

    renderAll(DATA);
    setBadge("loading");
    loadData(false);

    window.setInterval(function () {
      var clock = $("#kst-clock");
      if (clock) clock.textContent = fmtClock(new Date()) + " KST";
      updateCountdowns();
      var gen = $("#generated-at");
      if (gen && DATA) gen.textContent = "기준 " + fmtGenerated(DATA.generated_at) + " KST · " + relativeFrom(DATA.generated_at);
    }, 1000);

  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
