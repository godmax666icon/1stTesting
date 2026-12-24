(() => {
  const STORAGE_KEY = "harbour-guard-lab-v1";

  const missions = [
    {
      id: "ethics",
      number: 1,
      title: "Rules of the Range",
      summary: "Decide what a junior defender may do, and when to stop and ask.",
      badge: "Permission badge",
      steps: [
        {
          type: "choice",
          prompt: "A friend says, “Try my game password and see if it still works. I forgot it.” They did not ask you to sign in. What should you do?",
          options: [
            { id: "try", label: "Try it, since you are only checking", correct: false },
            { id: "refuse", label: "Say no. You need clear permission before using someone else’s account", correct: true },
            { id: "quiet", label: "Try it if you promise not to change anything", correct: false },
          ],
          explain: "Curiosity is useful. Using another person’s account without permission is not practice. It is access they did not allow.",
        },
        {
          type: "choice",
          prompt: "In class, your teacher opens a practice website made for today’s lesson. What is allowed?",
          options: [
            { id: "lesson", label: "Only the activities the teacher set on that practice site", correct: true },
            { id: "wifi", label: "Scanning the school Wi-Fi, because you are learning cybersecurity", correct: false },
            { id: "phone", label: "Trying the same ideas on a classmate’s phone", correct: false },
          ],
          explain: "A lesson gives permission for a set place and a set task. School networks, classmates, and real accounts are outside that permission.",
        },
        {
          type: "choice",
          prompt: "You find a USB stick in the corridor. What is the safe action?",
          options: [
            { id: "plug", label: "Plug it in to see whose files are on it", correct: false },
            { id: "office", label: "Hand it to a teacher or the school office", correct: true },
            { id: "home", label: "Take it home and open it on your own computer", correct: false },
          ],
          explain: "Unknown devices can carry harmful files. The safe move is to give the stick to an adult who can handle it.",
        },
      ],
    },
    {
      id: "phishing",
      number: 2,
      title: "Phishing Detective",
      summary: "Read messages the way a careful student would, and name the warning signs.",
      badge: "Inbox badge",
      steps: [
        {
          type: "phish",
          from: "library@harbour-school.example",
          subject: "Your book is due Friday",
          body: "Hi Alex, The Hidden Door is due on Friday. You can renew it from the school library page you already use. No password is needed in this email.",
          answer: "safe",
          flags: ["known-sender", "no-rush", "no-secret"],
          explain: "This message uses a known school address, gives a normal deadline, and does not ask for a password or a surprise download.",
        },
        {
          type: "phish",
          from: "library@harbour-schoo1.example",
          subject: "URGENT: account locked in 1 hour",
          body: "Your library account will be deleted. Open http://harbour-schoo1.example/login and type your school password now.",
          answer: "suspicious",
          flags: ["lookalike", "rush", "asks-secret"],
          explain: "The address swaps the letter l for the number 1. The message rushes you and asks for a password. A real school notice would not do that.",
        },
        {
          type: "phish",
          from: "Mum",
          subject: "Dinner",
          body: "I will be late. Heat the soup. Love, Mum",
          answer: "safe",
          flags: ["known-sender", "no-rush", "no-secret"],
          explain: "This is an ordinary family message. It asks for soup, not for money, codes, or passwords.",
        },
        {
          type: "phish",
          from: "prizes@win-big.example",
          subject: "You won a new phone!!!",
          body: "Congratulations! Send your home address and a photo of a parent’s bank card to claim your prize today.",
          answer: "suspicious",
          flags: ["too-good", "asks-secret", "rush"],
          explain: "Unexpected prizes, requests for identity documents, and “today only” pressure are classic scam signs.",
        },
        {
          type: "phish",
          from: "it-support@harbour-schoo1.example",
          subject: "Verify your mailbox",
          body: "We saw a login from another country. Open the attached file Verify.html and sign in to keep your account.",
          answer: "suspicious",
          flags: ["lookalike", "attachment", "asks-secret"],
          explain: "Lookalike support addresses and surprise attachments are a common way to steal a sign-in. Ask a teacher or the real school IT office instead.",
        },
      ],
    },
    {
      id: "passwords",
      number: 3,
      title: "Password Workshop",
      summary: "Build a practice passphrase and learn why reuse puts every account at risk.",
      badge: "Key badge",
      steps: [
        {
          type: "passphrase",
          prompt: "Type a practice passphrase with at least four words. Do not use a real password.",
          explain: "Length and separate words make a passphrase harder to guess than a short, familiar password. A password manager can remember long phrases for you.",
        },
        {
          type: "choice",
          prompt: "Why is reusing one password on many sites risky?",
          options: [
            { id: "slow", label: "It makes the computer slower", correct: false },
            { id: "spread", label: "If one site leaks it, the same password may open your other accounts", correct: true },
            { id: "fine", label: "It is fine if the password looks complicated", correct: false },
          ],
          explain: "A leak at one service can become a leak everywhere you reused that password. Unique passphrases keep the damage small.",
        },
        {
          type: "choice",
          prompt: "Where should a student keep account passwords?",
          options: [
            { id: "chat", label: "In a class group chat, so friends can help", correct: false },
            { id: "sticky", label: "On a sticky note on the classroom computer", correct: false },
            { id: "manager", label: "In a password manager, or with a trusted adult if the school asks for that", correct: true },
          ],
          explain: "Passwords are secrets. Chat messages and shared notes are easy for the wrong person to see.",
        },
      ],
    },
    {
      id: "codes",
      number: 4,
      title: "Secret Codes",
      summary: "Use a classroom shift cipher, then decode a note meant for your team.",
      badge: "Cipher badge",
      steps: [
        {
          type: "cipher",
          prompt: "Type a short class message, then move the shift. This is a puzzle from history class, not the protection banks use.",
          explain: "A shift cipher only hides a message from a casual glance. Modern apps use much stronger protection, and they keep the key secret.",
        },
        {
          type: "decode",
          prompt: "Your teammate sent KHOOR FODVV with a shift of 3. Decode it.",
          answer: "HELLO CLASS",
          explain: "Each letter moved three places forward, so you move three places back. H becomes K, E becomes H, and so on.",
        },
      ],
    },
    {
      id: "links",
      number: 5,
      title: "Link Spotter",
      summary: "Check whether a web address matches the site it claims to be.",
      badge: "Address badge",
      steps: [
        {
          type: "link",
          claimed: "Harbour School portal",
          url: "https://harbour-school.example/login",
          answer: "match",
          explain: "The site name in the address is harbour-school.example, which matches the school portal.",
        },
        {
          type: "link",
          claimed: "Harbour School portal",
          url: "https://harbour-schoo1.example/login",
          answer: "lookalike",
          explain: "schoo1 uses the number 1 in place of the letter l. Small spelling changes are easy to miss when you are in a hurry.",
        },
        {
          type: "link",
          claimed: "Harbour School portal",
          url: "https://harbour-school.example.login-check.example/session",
          answer: "lookalike",
          explain: "The real site name is the part just before the first single slash after https://. Here that name is login-check.example, not the school.",
        },
        {
          type: "link",
          claimed: "Class video page",
          url: "https://stream.example/watch/harbour-news",
          answer: "match",
          explain: "The address belongs to stream.example, which is the class video site named in the lesson.",
        },
      ],
    },
    {
      id: "privacy",
      number: 6,
      title: "Privacy Choices",
      summary: "Choose what is safe to share, and what should stay private.",
      badge: "Privacy badge",
      steps: [
        {
          type: "choice",
          prompt: "A new game asks for your full name, school, home address, and a photo of your student card before you can play. What is the best choice?",
          options: [
            { id: "give", label: "Give everything so you can start playing", correct: false },
            { id: "stop", label: "Stop, and ask a trusted adult before sharing identity details", correct: true },
            { id: "partial", label: "Share the student card only, because the game asked nicely", correct: false },
          ],
          explain: "A game does not need your home address or student card. Extra personal details can be copied and misused.",
        },
        {
          type: "choice",
          prompt: "A classmate asks you to post a photo of another student who did not agree to it. What should you do?",
          options: [
            { id: "post", label: "Post it if the photo is funny", correct: false },
            { id: "ask", label: "Do not post it. People get to decide how their photo is shared", correct: true },
            { id: "private", label: "Post it on a private story, because fewer people will see it", correct: false },
          ],
          explain: "Consent matters online too. A private story can still be saved and passed on.",
        },
        {
          type: "choice",
          prompt: "You need help with a school account. What information is safe to send to a teacher through the official school channel?",
          options: [
            { id: "password", label: "Your password, so they can sign in for you", correct: false },
            { id: "username", label: "Your username and a description of the problem", correct: true },
            { id: "codes", label: "The one-time code that just arrived on your phone", correct: false },
          ],
          explain: "Teachers and real support staff can help with a username and the problem. Passwords and one-time codes should stay with you.",
        },
      ],
    },
    {
      id: "habits",
      number: 7,
      title: "Safer Habits",
      summary: "Pick the everyday habits that keep a device and an account in good shape.",
      badge: "Habit badge",
      steps: [
        {
          type: "choice",
          prompt: "Your tablet says a system update is ready. What is the safer habit?",
          options: [
            { id: "ignore", label: "Ignore updates, because they interrupt games", correct: false },
            { id: "install", label: "Install updates from the device’s official settings, with an adult if needed", correct: true },
            { id: "popup", label: "Install any update offered by a random pop-up on a website", correct: false },
          ],
          explain: "Official updates fix problems that attackers already know about. Pop-up “updates” on random sites are a common trick.",
        },
        {
          type: "choice",
          prompt: "You need to check a bank or school payment page on café Wi-Fi. What is the safer choice?",
          options: [
            { id: "cafe", label: "Use the café Wi-Fi, because lots of people are there", correct: false },
            { id: "wait", label: "Wait for a trusted network, or ask an adult, before signing in to a sensitive account", correct: true },
            { id: "share", label: "Ask a stranger for their hotspot password and then sign in", correct: false },
          ],
          explain: "Public networks are shared with strangers. Sensitive sign-ins belong on a network you trust.",
        },
        {
          type: "choice",
          prompt: "You leave your laptop on a library table for a minute. What habit helps most?",
          options: [
            { id: "lock", label: "Lock the screen before you stand up", correct: true },
            { id: "open", label: "Leave it open so nobody thinks it is abandoned", correct: false },
            { id: "note", label: "Leave a note with your password in case you forget it", correct: false },
          ],
          explain: "A locked screen stops someone nearby from reading messages or opening your accounts.",
        },
      ],
    },
    {
      id: "analyst",
      number: 8,
      title: "Junior Analyst Case",
      summary: "Help Sam handle a strange message without making the situation worse.",
      badge: "Analyst badge",
      steps: [
        {
          type: "case",
          story: "Sam is on the school football team. A message arrives: “Coach here. My phone died. Send me the team login so I can post the new time.” The sender name looks right, but the account is new.",
          prompt: "What is the first warning sign?",
          options: [
            { id: "sport", label: "The message is about football", correct: false },
            { id: "login", label: "It asks for a login, and the account is new", correct: true },
            { id: "time", label: "It mentions a new practice time", correct: false },
          ],
          explain: "A coach who needs to share a time can do that without collecting the team password. A new account plus a request for a login is a warning.",
        },
        {
          type: "case",
          story: "Sam is unsure. The message says, “Do this in the next five minutes or you are off the team.”",
          prompt: "What should Sam do next?",
          options: [
            { id: "send", label: "Send the login quickly, to be safe", correct: false },
            { id: "check", label: "Stop, and check with the real coach or a trusted adult through a known channel", correct: true },
            { id: "reply", label: "Reply with a hint about the password", correct: false },
          ],
          explain: "Pressure is a tactic. Checking with a known person, through a channel you already trust, is the defender’s move.",
        },
        {
          type: "case",
          story: "The real coach says they never sent that message. Sam still has the chat open.",
          prompt: "What should Sam avoid doing?",
          options: [
            { id: "report", label: "Showing the message to the coach and a parent or teacher", correct: false },
            { id: "forward", label: "Forwarding the login “just to test” whether the stranger is real", correct: true },
            { id: "save", label: "Keeping a screenshot for the adult who is helping", correct: false },
          ],
          explain: "Testing a stranger with a real login can hand over the account. Report the message, and leave the secret alone.",
        },
      ],
    },
  ];

  const flagLabels = {
    "known-sender": "Sender looks familiar",
    "no-rush": "No rush or threat",
    "no-secret": "Does not ask for a secret",
    lookalike: "Lookalike address",
    rush: "Rush or threat",
    "asks-secret": "Asks for a password or private detail",
    "too-good": "Unexpected prize",
    attachment: "Surprise attachment",
  };

  const state = loadState();
  const homeView = document.getElementById("home-view");
  const missionView = document.getElementById("mission-view");
  const certificateView = document.getElementById("certificate-view");
  const missionGrid = document.getElementById("mission-grid");
  const progressLabel = document.getElementById("progress-label");
  const continueButton = document.getElementById("continue-button");
  const resetButton = document.getElementById("reset-button");

  let activeMissionId = null;
  let stepIndex = 0;
  let stepSolved = false;

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { completed: [], studentName: "" };
      const parsed = JSON.parse(raw);
      return {
        completed: Array.isArray(parsed.completed) ? parsed.completed : [],
        studentName: typeof parsed.studentName === "string" ? parsed.studentName : "",
      };
    } catch {
      return { completed: [], studentName: "" };
    }
  }

  function saveState() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  function completedCount() {
    return missions.filter((mission) => state.completed.includes(mission.id)).length;
  }

  function nextMission() {
    return missions.find((mission) => !state.completed.includes(mission.id)) || null;
  }

  function setFeedback(node, kind, text) {
    node.className = `feedback ${kind}`;
    node.textContent = text;
  }

  function showView(name) {
    homeView.classList.toggle("hidden", name !== "home");
    missionView.classList.toggle("hidden", name !== "mission");
    certificateView.classList.toggle("hidden", name !== "certificate");
  }

  function renderHome() {
    const done = completedCount();
    progressLabel.textContent = `${done} of ${missions.length} missions complete`;
    const upcoming = nextMission();
    continueButton.textContent = upcoming
      ? done === 0
        ? "Start mission 1"
        : `Continue mission ${upcoming.number}`
      : "View certificate";

    missionGrid.replaceChildren();
    missions.forEach((mission) => {
      const doneMission = state.completed.includes(mission.id);
      const button = document.createElement("button");
      button.type = "button";
      button.className = "mission-card";
      button.innerHTML = `
        <div class="mission-card-top">
          <p class="mission-kicker">Mission ${mission.number}</p>
          <span class="badge ${doneMission ? "done" : ""}">${doneMission ? "Complete" : "Open"}</span>
        </div>
        <h4></h4>
        <p class="mission-summary"></p>
      `;
      button.querySelector("h4").textContent = mission.title;
      button.querySelector(".mission-summary").textContent = mission.summary;
      button.addEventListener("click", () => openMission(mission.id));
      missionGrid.append(button);
    });
  }

  function openMission(id) {
    activeMissionId = id;
    stepIndex = 0;
    stepSolved = false;
    showView("mission");
    renderMission();
    missionView.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function currentMission() {
    return missions.find((mission) => mission.id === activeMissionId);
  }

  function renderMission() {
    const mission = currentMission();
    const step = mission.steps[stepIndex];
    missionView.replaceChildren();

    const panel = document.createElement("article");
    panel.className = "mission-panel";

    const toolbar = document.createElement("div");
    toolbar.className = "mission-toolbar";
    const back = document.createElement("button");
    back.type = "button";
    back.className = "ghost-button";
    back.textContent = "Back to missions";
    back.addEventListener("click", () => {
      showView("home");
      renderHome();
    });
    const badge = document.createElement("span");
    badge.className = `badge ${state.completed.includes(mission.id) ? "done" : ""}`;
    badge.textContent = state.completed.includes(mission.id) ? mission.badge : `Step ${stepIndex + 1} of ${mission.steps.length}`;
    toolbar.append(back, badge);

    const kicker = document.createElement("p");
    kicker.className = "mission-kicker";
    kicker.textContent = `Mission ${mission.number}`;
    const title = document.createElement("h2");
    title.textContent = mission.title;
    const summary = document.createElement("p");
    summary.className = "lede";
    summary.textContent = mission.summary;

    const pips = document.createElement("div");
    pips.className = "step-pips";
    pips.setAttribute("aria-hidden", "true");
    mission.steps.forEach((_, index) => {
      const pip = document.createElement("span");
      if (index < stepIndex || (index === stepIndex && stepSolved)) pip.classList.add("done");
      pips.append(pip);
    });

    const activity = document.createElement("div");
    activity.className = "activity-card";
    renderStep(activity, step);

    panel.append(toolbar, kicker, title, summary, pips, activity);
    missionView.append(panel);
  }

  function addPrompt(container, text) {
    const prompt = document.createElement("p");
    prompt.textContent = text;
    container.append(prompt);
  }

  function addActions(container) {
    const actions = document.createElement("div");
    actions.className = "mission-actions";
    container.append(actions);
    return actions;
  }

  function addFeedback(container) {
    const feedback = document.createElement("div");
    feedback.className = "feedback";
    feedback.hidden = true;
    container.append(feedback);
    return feedback;
  }

  function markSolved(feedback, explain) {
    stepSolved = true;
    feedback.hidden = false;
    setFeedback(feedback, "ok", explain);
    const next = document.createElement("button");
    next.type = "button";
    next.className = "primary-button";
    const mission = currentMission();
    const last = stepIndex === mission.steps.length - 1;
    next.textContent = last ? "Finish mission" : "Next step";
    next.addEventListener("click", advanceStep);
    feedback.after(next);
  }

  function advanceStep() {
    const mission = currentMission();
    if (stepIndex < mission.steps.length - 1) {
      stepIndex += 1;
      stepSolved = false;
      renderMission();
      return;
    }
    if (!state.completed.includes(mission.id)) {
      state.completed.push(mission.id);
      saveState();
    }
    if (completedCount() === missions.length) {
      renderCertificate();
      showView("certificate");
      return;
    }
    showView("home");
    renderHome();
  }

  function renderChoiceStep(container, step, story) {
    if (story) {
      const card = document.createElement("div");
      card.className = "case-step";
      const heading = document.createElement("h4");
      heading.textContent = "Case notes";
      const body = document.createElement("p");
      body.textContent = story;
      card.append(heading, body);
      container.append(card);
    }
    addPrompt(container, step.prompt);
    const row = document.createElement("div");
    row.className = "choice-row";
    const feedback = addFeedback(container);
    step.options.forEach((option) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "choice-button";
      button.textContent = option.label;
      button.addEventListener("click", () => {
        if (stepSolved) return;
        row.querySelectorAll("button").forEach((item) => item.classList.remove("is-selected"));
        button.classList.add("is-selected");
        feedback.hidden = false;
        if (option.correct) {
          markSolved(feedback, step.explain);
        } else {
          setFeedback(feedback, "bad", "Not yet. Read the situation again and choose the safer action.");
        }
      });
      row.append(button);
    });
    container.append(row);
    container.append(feedback);
  }

  function renderPhishStep(container, step) {
    const mail = document.createElement("div");
    mail.className = "mail";
    const meta = document.createElement("p");
    meta.className = "mail-meta";
    meta.textContent = `From: ${step.from}`;
    const subject = document.createElement("h4");
    subject.textContent = step.subject;
    const body = document.createElement("p");
    body.textContent = step.body;
    mail.append(meta, subject, body);
    container.append(mail);

    addPrompt(container, "Is this message safe or suspicious?");
    const verdictRow = document.createElement("div");
    verdictRow.className = "choice-row";
    let verdict = "";
    ["safe", "suspicious"].forEach((value) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "choice-button";
      button.textContent = value === "safe" ? "Safe" : "Suspicious";
      button.addEventListener("click", () => {
        if (stepSolved) return;
        verdict = value;
        verdictRow.querySelectorAll("button").forEach((item) => item.classList.remove("is-selected"));
        button.classList.add("is-selected");
      });
      verdictRow.append(button);
    });
    container.append(verdictRow);

    addPrompt(container, "Select every clue that fits this message.");
    const flagRow = document.createElement("div");
    flagRow.className = "flag-row";
    const selected = new Set();
    step.flags.concat(step.answer === "safe" ? ["lookalike", "rush"] : ["known-sender", "no-secret"]).forEach((flag) => {
      if ([...flagRow.querySelectorAll("button")].some((button) => button.dataset.flag === flag)) return;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "flag-button";
      button.dataset.flag = flag;
      button.textContent = flagLabels[flag];
      button.addEventListener("click", () => {
        if (stepSolved) return;
        if (selected.has(flag)) {
          selected.delete(flag);
          button.classList.remove("is-selected");
        } else {
          selected.add(flag);
          button.classList.add("is-selected");
        }
      });
      flagRow.append(button);
    });
    container.append(flagRow);

    const actions = addActions(container);
    const check = document.createElement("button");
    check.type = "button";
    check.className = "primary-button";
    check.textContent = "Check answer";
    actions.append(check);
    const feedback = addFeedback(container);

    check.addEventListener("click", () => {
      if (stepSolved) return;
      const expected = new Set(step.flags);
      const sameFlags = selected.size === expected.size && [...expected].every((flag) => selected.has(flag));
      feedback.hidden = false;
      if (verdict === step.answer && sameFlags) {
        markSolved(feedback, step.explain);
      } else {
        setFeedback(feedback, "bad", "Not yet. Check the sender, the pressure, and whether the message asks for a secret.");
      }
    });
  }

  function scorePassphrase(value) {
    const words = value.trim().split(/\s+/).filter(Boolean);
    let score = 0;
    if (value.trim().length >= 16) score += 1;
    if (words.length >= 4) score += 2;
    if (words.length >= 5) score += 1;
    if (/[A-Z]/.test(value) && /[a-z]/.test(value)) score += 1;
    if (/\d/.test(value) || /[^A-Za-z0-9\s]/.test(value)) score += 1;
    if (/password|1234|qwerty/i.test(value)) score = Math.min(score, 1);
    return { score, words: words.length };
  }

  function renderPassphraseStep(container, step) {
    addPrompt(container, step.prompt);
    const field = document.createElement("label");
    field.className = "field";
    field.textContent = "Practice passphrase";
    const input = document.createElement("input");
    input.type = "text";
    input.autocomplete = "off";
    input.spellcheck = false;
    input.placeholder = "river lantern maple orbit";
    field.append(input);
    container.append(field);

    const meter = document.createElement("div");
    meter.className = "meter";
    const fill = document.createElement("span");
    meter.append(fill);
    container.append(meter);
    const hint = document.createElement("p");
    hint.className = "hint";
    hint.textContent = "Aim for four or more words. This meter is only a classroom guide.";
    container.append(hint);

    const actions = addActions(container);
    const check = document.createElement("button");
    check.type = "button";
    check.className = "primary-button";
    check.textContent = "Check passphrase";
    actions.append(check);
    const feedback = addFeedback(container);

    function paint() {
      const { score } = scorePassphrase(input.value);
      const width = Math.min(100, score * 16);
      fill.style.width = `${width}%`;
      meter.className = `meter ${score >= 5 ? "strong" : score >= 3 ? "fair" : ""}`;
    }
    input.addEventListener("input", paint);

    check.addEventListener("click", () => {
      if (stepSolved) return;
      const result = scorePassphrase(input.value);
      feedback.hidden = false;
      if (result.words >= 4 && result.score >= 3) {
        markSolved(feedback, step.explain);
      } else {
        setFeedback(feedback, "bad", "Use at least four words, and avoid common passwords or the lab name.");
      }
    });
  }

  function shiftText(text, amount) {
    return [...text]
      .map((char) => {
        const code = char.charCodeAt(0);
        if (code >= 65 && code <= 90) return String.fromCharCode(((code - 65 + amount + 26) % 26) + 65);
        if (code >= 97 && code <= 122) return String.fromCharCode(((code - 97 + amount + 26) % 26) + 97);
        return char;
      })
      .join("");
  }

  function renderCipherStep(container, step) {
    addPrompt(container, step.prompt);
    const field = document.createElement("label");
    field.className = "field";
    field.textContent = "Class message";
    const input = document.createElement("textarea");
    input.rows = 3;
    input.placeholder = "Meet at the library after science.";
    field.append(input);
    container.append(field);

    const shiftField = document.createElement("label");
    shiftField.className = "field";
    const shiftLabel = document.createElement("span");
    shiftLabel.textContent = "Shift: 3";
    const shift = document.createElement("input");
    shift.type = "range";
    shift.min = "1";
    shift.max = "25";
    shift.value = "3";
    shift.setAttribute("aria-label", "Cipher shift");
    shiftField.append(shiftLabel, shift);
    container.append(shiftField);

    const output = document.createElement("div");
    output.className = "code-output";
    output.textContent = "Your encoded message will appear here.";
    container.append(output);

    function paint() {
      const message = input.value.trim() || "Meet at the library after science.";
      shiftLabel.textContent = `Shift: ${shift.value}`;
      output.textContent = shiftText(message, Number(shift.value));
    }
    input.addEventListener("input", paint);
    shift.addEventListener("input", paint);
    paint();

    const actions = addActions(container);
    const done = document.createElement("button");
    done.type = "button";
    done.className = "primary-button";
    done.textContent = "I encoded a message";
    actions.append(done);
    const feedback = addFeedback(container);
    done.addEventListener("click", () => {
      if (stepSolved) return;
      if (input.value.trim().length < 8) {
        feedback.hidden = false;
        setFeedback(feedback, "bad", "Type a short class message of at least eight characters, then encode it.");
        return;
      }
      feedback.hidden = false;
      markSolved(feedback, step.explain);
    });
  }

  function renderDecodeStep(container, step) {
    addPrompt(container, step.prompt);
    const field = document.createElement("label");
    field.className = "field";
    field.textContent = "Decoded message";
    const input = document.createElement("input");
    input.type = "text";
    input.autocomplete = "off";
    field.append(input);
    container.append(field);
    const actions = addActions(container);
    const check = document.createElement("button");
    check.type = "button";
    check.className = "primary-button";
    check.textContent = "Check decode";
    actions.append(check);
    const feedback = addFeedback(container);
    check.addEventListener("click", () => {
      if (stepSolved) return;
      const guess = input.value.trim().replace(/\s+/g, " ").toUpperCase();
      feedback.hidden = false;
      if (guess === step.answer) {
        markSolved(feedback, step.explain);
      } else {
        setFeedback(feedback, "bad", "Not yet. Move each letter back by 3. K becomes H.");
      }
    });
  }

  function renderLinkStep(container, step) {
    const card = document.createElement("div");
    card.className = "link-card";
    const claimed = document.createElement("p");
    claimed.className = "mail-meta";
    claimed.textContent = `Claimed site: ${step.claimed}`;
    const heading = document.createElement("h4");
    heading.textContent = "Address to check";
    const url = document.createElement("p");
    url.textContent = step.url;
    card.append(claimed, heading, url);
    container.append(card);
    addPrompt(container, "Does this address match the claimed site?");

    const row = document.createElement("div");
    row.className = "choice-row";
    const feedback = addFeedback(container);
    [
      { id: "match", label: "Match" },
      { id: "lookalike", label: "Lookalike" },
    ].forEach((option) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "choice-button";
      button.textContent = option.label;
      button.addEventListener("click", () => {
        if (stepSolved) return;
        row.querySelectorAll("button").forEach((item) => item.classList.remove("is-selected"));
        button.classList.add("is-selected");
        feedback.hidden = false;
        if (option.id === step.answer) {
          markSolved(feedback, step.explain);
        } else {
          setFeedback(feedback, "bad", "Look again at the site name, especially spelling and the part before the first slash.");
        }
      });
      row.append(button);
    });
    container.append(row, feedback);
  }

  function renderStep(container, step) {
    if (step.type === "choice") renderChoiceStep(container, step);
    if (step.type === "case") renderChoiceStep(container, step, step.story);
    if (step.type === "phish") renderPhishStep(container, step);
    if (step.type === "passphrase") renderPassphraseStep(container, step);
    if (step.type === "cipher") renderCipherStep(container, step);
    if (step.type === "decode") renderDecodeStep(container, step);
    if (step.type === "link") renderLinkStep(container, step);
  }

  function renderCertificate() {
    certificateView.replaceChildren();
    const card = document.createElement("article");
    card.className = "certificate";
    const kicker = document.createElement("p");
    kicker.className = "eyebrow";
    kicker.textContent = "Harbour Guard Lab";
    const title = document.createElement("h2");
    title.id = "certificate-title";
    title.textContent = "Junior defender certificate";
    const copy = document.createElement("p");
    copy.className = "lede";
    copy.textContent = "You finished every mission: permission, scam spotting, passphrases, classroom codes, link checks, privacy, safer habits, and the junior analyst case.";

    const field = document.createElement("label");
    field.className = "field";
    field.textContent = "First name for the certificate";
    const input = document.createElement("input");
    input.type = "text";
    input.maxLength = 40;
    input.value = state.studentName;
    field.append(input);

    const nameLine = document.createElement("p");
    nameLine.textContent = state.studentName ? `Awarded to ${state.studentName}` : "Add a first name if you want it on the certificate.";

    const actions = document.createElement("div");
    actions.className = "mission-actions";
    actions.style.justifyContent = "center";
    const save = document.createElement("button");
    save.type = "button";
    save.className = "primary-button";
    save.textContent = "Save name";
    save.addEventListener("click", () => {
      state.studentName = input.value.trim();
      saveState();
      nameLine.textContent = state.studentName ? `Awarded to ${state.studentName}` : "Add a first name if you want it on the certificate.";
    });
    const home = document.createElement("button");
    home.type = "button";
    home.className = "secondary-button";
    home.textContent = "Back to missions";
    home.addEventListener("click", () => {
      showView("home");
      renderHome();
    });
    actions.append(save, home);
    card.append(kicker, title, copy, field, nameLine, actions);
    certificateView.append(card);
    renderHome();
  }

  continueButton.addEventListener("click", () => {
    const upcoming = nextMission();
    if (!upcoming) {
      renderCertificate();
      showView("certificate");
      return;
    }
    openMission(upcoming.id);
  });

  resetButton.addEventListener("click", () => {
    state.completed = [];
    state.studentName = "";
    saveState();
    activeMissionId = null;
    showView("home");
    renderHome();
  });

  renderHome();
})();
