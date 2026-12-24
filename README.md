# Harbour Guard Lab

A Grade 8 cybersecurity classroom lab. Students practise ethical choices, scam spotting, password habits, simple historical codes, link checking, privacy, safer device habits, and a short junior-analyst case.

The **Red Team Range** adds a dummy training site, Harbour Bites. Students review that pretend shop site for planted weaknesses — plain-http sign-in, a password left in plain sight, an out-of-date page, an open staff page, and a form that asks for too much — then write a short report for the shop owner.

Both parts teach careful judgement. They do not include attack tools, and the range is never for real accounts, school networks, other people, or any website a teacher did not provide.

## Open the lab

From this folder:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8000`. The Red Team Range is at `http://127.0.0.1:8000/range/`.

You can also open `index.html` directly in a browser. Progress is saved only in the browser on that device.

## Range rules for students

1. Practise only inside this lab, or on a system you own or have clear written permission to use.
2. Do not try a lesson on a classmate, a school network, a game account, or any website that was not given for class.
3. Do not type a real password into the lab.
4. If something online feels wrong, stop and tell a trusted adult.

## For teachers

The eight missions match a first cybersecurity unit:

1. Rules of the Range — permission and unknown devices
2. Phishing Detective — sender, pressure, and secret requests
3. Password Workshop — practice passphrases and reuse
4. Secret Codes — a classroom shift cipher
5. Link Spotter — matching a claimed site to its address
6. Privacy Choices — oversharing and consent
7. Safer Habits — updates, public Wi-Fi, and screen lock
8. Junior Analyst Case — checking a suspicious request

Use the lab as guided practice. Keep any further technical work inside a teacher-controlled classroom environment.
