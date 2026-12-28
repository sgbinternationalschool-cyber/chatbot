// Turns reports/api-test-results.json (vitest) and reports/e2e-results.json (browser smoke test)
// into reports/TEST_REPORT.md. States plainly what was NOT tested.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
const d = JSON.parse(readFileSync('reports/api-test-results.json', 'utf8'));
const e2e = existsSync('reports/e2e-results.json') ? JSON.parse(readFileSync('reports/e2e-results.json', 'utf8')) : null;
const GROUPS = {
  'part12.test.ts': 'Part 12 – required test cases (normal, academic, confidential, prompt-injection, sensitive, eligibility, transport, pickup, existing parents, false promises, DeepJyoti/Reggio)',
  'language.test.ts': 'Language detection & restricted-topic detection',
  'conversation.test.ts': 'AI engine: school info in 6 language forms, confidentiality, prompt injection, ERP, leads, learning loop',
  'knowledge.test.ts': 'Knowledge base: prospectus ingestion, uploads, approval, versions, conflicts, Pending Knowledge',
  'crm-admin.test.ts': 'Phases 6–8 – CRM, follow-ups, notifications, import, analytics, settings, retention & privacy erase',
  'channels.test.ts': 'Phase 9 – Website chat API and Meta WhatsApp Cloud API module (simulated Meta payloads)',
  'web-security.test.ts': 'Phases 5/9 – Dashboard & widget delivery, security headers, origin checks, widget behaviour',
  'db-isolation.test.ts': 'Security – database-level confidentiality and content rules',
  'auth-rbac.test.ts': 'Security – authentication, sessions, roles, CSRF, rate limits, audit',
  'erp.test.ts': 'Mock ERP identification and data minimisation',
  'claude-provider.test.ts': 'Claude integration (stubbed network) and API-key handling',
  'phone.test.ts': 'Phone number normalisation',
};
const order = Object.keys(GROUPS);
const files = d.testResults
  .map((f) => ({ name: f.name.split('/tests/')[1], tests: f.assertionResults }))
  .sort((a, b) => (order.indexOf(a.name) + 1 || 99) - (order.indexOf(b.name) + 1 || 99));
const lines = [
  '# Automated test report',
  '',
  `API tests run: ${new Date(d.startTime).toISOString().replace('T', ' ').slice(0, 16)} UTC · **${d.numPassedTests} passed · ${d.numFailedTests} failed** · ${d.numTotalTests} total`,
  e2e ? `Browser (UI) smoke test run: ${e2e.at} · **${e2e.passed} passed · ${e2e.failed} failed** (Chromium via Playwright; screenshots in reports/e2e/)` : 'Browser (UI) smoke test: not run in this report.',
  '',
  '## What these tests do NOT cover',
  '',
  '- **Live Claude answers – NOT tested.** No Anthropic API key was configured; tests use the offline provider and a stubbed Claude network. Answer quality and multilingual fluency with Claude must be tested after adding the key.',
  '- **Docker – NOT tested.** The Docker image could not be built here (Docker Hub was not reachable from the build environment).',
  '- **Real Meta WhatsApp – NOT tested.** The webhook, signature check, queue, retries, templates and 24-hour window are tested with simulated Meta payloads and a fake transport; no message was sent to a real phone.',
  '- **Real Edusprint ERP – NOT connected.** All ERP behaviour uses the mock ERP.',
  '- **Production hosting, HTTPS, backups, load – NOT tested.**',
  '',
  'Knowledge used by tests: the real prospectus and school-confirmed items, approved through the approval workflow **inside the disposable test database only**. Nothing is approved in the working database.',
  '',
  '| Area | Passed | Failed |',
  '|---|---:|---:|',
];
for (const f of files) {
  const p = f.tests.filter((t) => t.status === 'passed').length;
  lines.push(`| ${GROUPS[f.name] ?? f.name} | ${p} | ${f.tests.length - p} |`);
}
if (e2e) lines.push(`| Browser smoke test – dashboard + website widget (desktop and phone) | ${e2e.passed} | ${e2e.failed} |`);
if (e2e) {
  lines.push('', '## Browser smoke test – dashboard + website widget', '_scripts/e2e/smoke.py_', '');
  for (const r of e2e.results) lines.push(`- ${r.status === 'passed' ? '✅' : '❌'} ${r.name}${r.error ? ` – ${r.error}` : ''}`);
}
for (const f of files) {
  lines.push('', `## ${GROUPS[f.name] ?? f.name}`, `_${f.name}_`, '');
  for (const t of f.tests) lines.push(`- ${t.status === 'passed' ? '✅' : '❌'} ${[...t.ancestorTitles, t.title].join(' › ')}`);
}
writeFileSync('reports/TEST_REPORT.md', lines.join('\n') + '\n');
console.log(`reports/TEST_REPORT.md written: ${d.numPassedTests}/${d.numTotalTests} API tests passed${e2e ? `, ${e2e.passed}/${e2e.passed + e2e.failed} browser checks` : ''}`);
