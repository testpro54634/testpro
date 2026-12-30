import http from "k6";
import { check, sleep } from "k6";
import { Counter, Rate, Trend } from "k6/metrics";

const failures = new Counter("bookesh_flow_failures");
const flowSuccess = new Rate("bookesh_flow_success");
const loginDuration = new Trend("bookesh_login_ms");
const startDuration = new Trend("bookesh_attempt_start_ms");
const answerDuration = new Trend("bookesh_answer_save_ms");
const submitDuration = new Trend("bookesh_submit_ms");

const base = (__ENV.BOOKESH_API_URL || "").replace(/\/$/, "");
const testId = __ENV.BOOKESH_TEST_ID || "";
const emailTemplate = __ENV.BOOKESH_TEST_EMAIL_TEMPLATE || "";
const password = __ENV.BOOKESH_TEST_PASSWORD || "";

export const options = {
  stages: [
    { duration: "3m", target: 100 },
    { duration: "3m", target: 500 },
    { duration: "4m", target: 1000 },
    { duration: "5m", target: 2500 },
    { duration: "5m", target: 5000 },
    { duration: "5m", target: 5000 },
    { duration: "3m", target: 0 },
  ],
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<1500"],
    bookesh_flow_success: ["rate>0.99"],
  },
};

function fail(name, response) {
  failures.add(1, { step: name });
  console.error(name + " failed: " + (response ? response.status : "no response"));
}

export default function () {
  if (!base || !testId || !emailTemplate.includes("{vu}") || !password) {
    throw new Error("Set BOOKESH_API_URL, BOOKESH_TEST_ID, BOOKESH_TEST_EMAIL_TEMPLATE (must contain {vu}) and BOOKESH_TEST_PASSWORD.");
  }
  const email = emailTemplate.replace("{vu}", String(__VU));
  let ok = true;

  const loginStart = Date.now();
  const login = http.post(base + "/auth/login", JSON.stringify({ email, password }), {
    headers: { "Content-Type": "application/json" },
    tags: { name: "POST /auth/login" },
  });
  loginDuration.add(Date.now() - loginStart);
  if (!check(login, { "login accepted": (r) => r.status === 200 })) {
    fail("login", login); flowSuccess.add(false); sleep(5); return;
  }

  while (true) {
    const startAt = Date.now();
    const started = http.post(base + "/tests/" + testId + "/attempts", null, {
      tags: { name: "POST /tests/:id/attempts" },
    });
    startDuration.add(Date.now() - startAt);
    if (!check(started, { "attempt started": (r) => r.status === 201 || r.status === 200 })) {
      fail("attempt_start", started); ok = false; flowSuccess.add(false); sleep(5); continue;
    }

    let attempt;
    try { attempt = started.json(); } catch (_) { attempt = null; }
    if (!attempt || !attempt.id || !Array.isArray(attempt.questions)) {
      fail("attempt_payload", started); ok = false; flowSuccess.add(false); sleep(5); continue;
    }

    let answersOk = true;
    for (const question of attempt.questions) {
      const choices = question.question && question.question.options;
      const selected = choices && choices.length ? [choices[0].id] : [];
      const answerAt = Date.now();
      const saved = http.put(
        base + "/attempts/" + attempt.id + "/answers/" + question.test_question_id,
        JSON.stringify({ selected_option_ids: selected, is_marked_for_review: false }),
        { headers: { "Content-Type": "application/json" }, tags: { name: "PUT /attempts/:id/answers/:question" } }
      );
      answerDuration.add(Date.now() - answerAt);
      if (!check(saved, { "answer saved": (r) => r.status === 200 })) {
        fail("answer_save", saved); answersOk = false;
      }
      sleep(0.2);
    }

    sleep(2);
    const submitAt = Date.now();
    const submitted = http.post(base + "/attempts/" + attempt.id + "/submit", null, {
      tags: { name: "POST /attempts/:id/submit" },
    });
    submitDuration.add(Date.now() - submitAt);
    const submitOk = check(submitted, { "attempt submitted": (r) => r.status === 200 });
    if (!submitOk) fail("submit", submitted);
    flowSuccess.add(answersOk && submitOk);
    sleep(3);
  }
}
