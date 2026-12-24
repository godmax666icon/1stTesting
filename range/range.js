(() => {
  const findings = [
    {
      id: "http",
      label: "The sign-in page uses plain http, not https.",
      hint: "Look at the address bar on the dummy site.",
    },
    {
      id: "password-note",
      label: "A staff password is written where visitors can read it.",
      hint: "Check the sign-in page and its page source.",
    },
    {
      id: "outdated",
      label: "The site says part of it is out of date.",
      hint: "Read the footer and the news post.",
    },
    {
      id: "admin",
      label: "The staff page opens without any sign-in.",
      hint: "Try the Staff link on the dummy site.",
    },
    {
      id: "form",
      label: "The order form asks for details a snack shop does not need.",
      hint: "Read what the order form asks for.",
    },
  ];

  const STORAGE_KEY = "harbour-guard-range-v1";
  const list = document.getElementById("finding-list");
  const count = document.getElementById("report-count");
  const note = document.getElementById("owner-note");
  const feedback = document.getElementById("report-feedback");
  const finish = document.getElementById("finish-report");
  const reset = document.getElementById("reset-report");
  const complete = document.getElementById("range-complete");

  const state = loadState();

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { checked: [], note: "" };
      const parsed = JSON.parse(raw);
      return {
        checked: Array.isArray(parsed.checked) ? parsed.checked : [],
        note: typeof parsed.note === "string" ? parsed.note : "",
      };
    } catch {
      return { checked: [], note: "" };
    }
  }

  function saveState() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  function paintCount() {
    count.textContent = `${state.checked.length} of ${findings.length} findings`;
  }

  findings.forEach((finding) => {
    const label = document.createElement("label");
    label.className = "finding";
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = state.checked.includes(finding.id);
    const text = document.createElement("span");
    const strong = document.createElement("strong");
    strong.textContent = finding.label;
    const hint = document.createElement("small");
    hint.textContent = finding.hint;
    text.append(strong, hint);
    label.append(box, text);
    box.addEventListener("change", () => {
      if (box.checked && !state.checked.includes(finding.id)) state.checked.push(finding.id);
      if (!box.checked) state.checked = state.checked.filter((id) => id !== finding.id);
      saveState();
      paintCount();
    });
    list.append(label);
  });

  note.value = state.note;
  note.addEventListener("input", () => {
    state.note = note.value;
    saveState();
  });

  finish.addEventListener("click", () => {
    feedback.hidden = false;
    if (state.checked.length < findings.length) {
      feedback.className = "feedback bad";
      feedback.textContent = `You have ${state.checked.length} of ${findings.length} findings. Keep looking on the dummy site.`;
      return;
    }
    if (note.value.trim().length < 20) {
      feedback.className = "feedback bad";
      feedback.textContent = "Add one clear sentence for the shop owner before you finish.";
      return;
    }
    feedback.className = "feedback ok";
    feedback.textContent = "Report complete. A good red team explains each problem so it can be fixed.";
    complete.classList.remove("hidden");
    complete.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  reset.addEventListener("click", () => {
    state.checked = [];
    state.note = "";
    note.value = "";
    list.querySelectorAll("input").forEach((box) => {
      box.checked = false;
    });
    feedback.hidden = true;
    complete.classList.add("hidden");
    saveState();
    paintCount();
  });

  paintCount();
})();
