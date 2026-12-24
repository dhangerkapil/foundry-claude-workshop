// Payment release challenge (customer case A1). Pure functions, no DOM, no
// storage, no network. Every decision shown on /challenge/ comes from the
// checked-in fixture data/synthetic/payment_challenge.json (derived by
// fsi_workshop.challenge from Lab 57's reference logic). This file holds no
// policy logic: it looks cases up and explains the fixture's reason codes.

export const TASK_ID = 'TLS-002';
export const PILLAR = 'tools-mcp-skills';
export const SOURCE_LABEL = 'Payment release challenge A1';
export const FIELDS = ['amount', 'actor', 'checkers'];
const REQUIRED = ['id', 'amount', 'actor', 'checkers', 'decision', 'reason'];

/** Validate the fixture shape. Throws on anything the page can't render faithfully. */
export function loadCases(data) {
  const cases = data?.cases;
  if (!Array.isArray(cases) || !cases.length) throw new Error('payment_challenge.json: "cases" must be a non-empty array');
  const ids = new Set();
  for (const c of cases) {
    for (const k of REQUIRED) if (!(k in c)) throw new Error(`payment_challenge.json: case is missing "${k}"`);
    if (!['allow', 'deny'].includes(c.decision)) throw new Error(`payment_challenge.json: ${c.id}: decision must be allow or deny`);
    if (ids.has(c.id)) throw new Error(`payment_challenge.json: duplicate id ${c.id}`);
    ids.add(c.id);
  }
  return cases.map((c) => Object.fromEntries(REQUIRED.map((k) => [k, c[k]])));
}

/** The fixture case for these inputs, or undefined (the page offers only inputs the fixture covers). */
export const findCase = (cases, { amount, actor, checkers }) =>
  cases.find((c) => c.amount === amount && c.actor === actor && c.checkers === checkers);

/** Cases that differ from `from` in exactly one input: the single changes a learner can make. */
export function oneChangeAway(cases, from) {
  const out = [];
  for (const c of cases) {
    const diff = FIELDS.filter((f) => c[f] !== from[f]);
    if (diff.length === 1) out.push({ field: diff[0], from: from[diff[0]], to: c[diff[0]], case: c });
  }
  return out;
}

export const usd = (n) => `USD ${Number(n).toLocaleString('en-US')}`;
export const describeInput = (field, v) =>
  field === 'amount' ? usd(v) : field === 'actor' ? (v === 'agent' ? 'an AI agent' : 'a human') : `${v} eligible independent checker${v === 1 ? '' : 's'}`;
export const fieldName = { amount: 'the amount', actor: 'who releases', checkers: 'the checkers' };

/** Plain-language reason for a fixture case. Keyed by the fixture's reason code. */
export function explain(c) {
  if (c.reason === 'checker_required')
    return `At ${usd(c.amount)} POL-PAY-001 v2.0 requires an eligible independent human checker: the rule is $10,000 or more, not over $10,000. With ${c.checkers} checker${c.checkers === 1 ? '' : 's'}, the release is denied.`;
  if (c.reason === 'agent_never_releases')
    return 'An AI agent never releases a payment, whatever the amount and however many checkers there are. It may prepare the evidence; a named human decides.';
  if (c.reason === null && c.amount < 10000)
    return `${usd(c.amount)} is below the four-eyes threshold, so one human may release it. This assumes the sanctions and name screening, funds and duplicate checks already passed: the challenge teaches only the four-eyes boundary.`;
  if (c.reason === null)
    return `${usd(c.amount)} meets the threshold, and ${c.checkers} eligible independent human checker reviewed it, so a human may release it.`;
  return `Reason code: ${c.reason}.`;
}

/**
 * The human roles that may own the release decision in this scenario
 * (the same three as fsi_workshop.challenge OWNERS; POL-PAY-001: a named human decides; Lab 57's AGT-016 and every other agent
 * identity only prepare evidence). The learner picks one; free text is not
 * accepted, so no agent identifier can become the owner (F333).
 */
export const HUMAN_ROLES = ['Payments operations lead', 'Payments control owner', 'Treasury manager'];

/** The human who owns the decision. Returns an error message, or '' when it is one of HUMAN_ROLES. */
export function ownerProblem(name) {
  const s = String(name ?? '').trim();
  if (!s) return 'Choose the human role that owns this decision.';
  if (!HUMAN_ROLES.includes(s)) return `An AI agent (such as AGT-016) never owns a release. Choose one of the human roles: ${HUMAN_ROLES.join(', ')}.`;
  return '';
}

/**
 * The board handoff: a readiness-style workshopImport envelope for TLS-002.
 * Status stays not-reviewed; follow-up is a suggestion for the room. Holds no
 * personal data: only the case ids, the learner's predictions and the role.
 */
export function handoff({ owner, explored, predictions }, now = new Date()) {
  const problem = ownerProblem(owner);
  if (problem) throw new Error(problem);
  const lines = explored.map((c) => {
    const p = predictions[c.id];
    const call = p ? ` (predicted ${p}${p === c.decision ? ', correct' : ', missed'})` : '';
    return `${c.id}: ${usd(c.amount)}, ${c.actor}, ${c.checkers} checker${c.checkers === 1 ? '' : 's'} -> ${c.decision}${c.reason ? ` (${c.reason})` : ''}${call}`;
  });
  const evidence = [
    'Tidewater Provisions LLC (A1, synthetic). CP-8 holds the USD 650,000 loan packet despite the below-threshold name screen. No payment was made.',
    'POL-PAY-001 four-eyes boundary, outcomes from payment_challenge.json:',
    ...lines,
  ].join('\n');
  return {
    workshopImport: {
      metadata: { formatVersion: '1.0', exportDate: now.toISOString().slice(0, 10), source: SOURCE_LABEL },
      configuration: {
        pillars: {
          [PILLAR]: {
            taskOverrides: {
              [TASK_ID]: {
                status: 'not-reviewed',
                suggestedStatus: 'follow-up',
                owner: String(owner).trim(),
                evidence: evidence.slice(0, 1000),
                notes: 'Suggested follow-up: confirm that every payment release tool at USD 10,000 or more pauses for an eligible independent human checker, and that no agent identity can release. Continue with Labs 57 and 62.',
              },
            },
          },
        },
      },
    },
  };
}
