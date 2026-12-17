# Release evidence for 0.2.0 on 17 December 2026

The [validation report](../../WORKSHOP-VALIDATION-REPORT.md) lists all 62
notebooks and the limits of each delivery claim. Reviewers accepted 59.
Usage evidence remains incomplete for 50 and 52. The storage prerequisite
prevented execution of 39. The release candidate remains unpublished.

## Reconcile a result

1. Use the commit, UTC date and receipt reference in the results table.
   Each selected attempt used a committed candidate. Historical failures
   remain in the private record.
2. For 01 to 04, find the named directory under
   `.artifacts/t24/phase2/attempts/`. For 05 to 62, open
   `.artifacts/t24/phase2/live/NN.json` and follow `attempt_dir`.
   For 53 and 62, use the later `.artifacts/t111/NN/` receipt, outcome,
   usage and cleanup files. The original attempts retain their outcomes.
3. Compare the Git blob at the cited commit with the source SHA-256 in
   `receipt.json`. Check the executed file against `evidence_sha256`, then
   compare its code cells with the committed notebook. Check the signed-off
   outcome separately from the runner exit. The wrapper can exit nonzero
   while it waits for assessment. Notebook 49 has a separate lead decision.
4. The private reconciliation in `.artifacts/t24/phase2/release-1217/`
   holds the row mapping, hashes, output check, inventory and probe receipts.
   Keep raw output, account identifiers, transcripts and deployment data
   out of the public repository.
5. For the post-run wording update, compare each published notebook to
   `8b6c4f7` with only Markdown source text removed. All 345 code cells and
   the remaining notebook fields match. The comparison in
   `.artifacts/t24/f298/notebook-comparison.json` separately checks the
   61 execution records. Against those originals, 01 to 36 match exactly
   after newline normalization, 37, 38 and 40 to 61 have prose edits only,
   and 62 has the previously documented offline code change. The updated
   Content Understanding prerequisite message changes no model selection
   or request logic. No notebook was executed again for these edits.

## What the checks covered

| Check | Record | Scope |
| --- | --- | --- |
| Notebook evidence | J884 | Matched 61 executed notebooks to their Git blobs and checked outputs, cell completion and reviews. The independent path comparison resolved every published path. The isolated output checker had only the saved outputs and checker script, so its path discovery alone could not locate the source tree. |
| Execution and cost | T101, J876, J878 | All 55 ledger entries for 30 to 62, including the two later accepted attempts. The total is USD 0.74779331. Previous attempts and unpriced service meters remain visible. |
| Python | J684, J888 | The original three locked installations and 17 December checks of the updated code and catalog. The 3.13 report generator ran on a clean export. The other two used the lead's full gate script. |
| Site | J685, J890 | The lockfile and package manifest matched the clean install. Both site editions and all 32 site unit tests ran. |
| Browser | J883, J887 | The earlier J685 customer build passed 15 desktop checks. One page timed out, then browser connections timed out. Remaining desktop and mobile checks are unverified. |
| Dependencies | J641, J691 | The audited Python requirements and site lockfile still match. The npm audit reports six moderate advisories affecting Astro and its dependencies. Recheck compatible fixes and rerun the site suite before publication. |
| Inventory | J880 | [Read-only group, resource and deployment listings](../delivery/cleanup.md#inventory-on-17-december-2026). No deletion or policy change. The dated project-object checks remain separate. |

## Refresh of observations older than 14 days

Eleven earlier entries needed new evidence using a 3 December 2026 cutoff.
The [compatibility matrix](../compatibility.md) distinguishes the scope of
each observation. Claude model calls used version 2 on Azure. A probe of a
related operation cannot establish an untested feature.

| Capability | Date in December | Observation |
| --- | --- | --- |
| `token-counting` | 16 | Notebook 21 matched 1,698 counted input tokens to the response usage. |
| `effort` | 16 | Notebook 18 compared all three 5.5 models at low effort. Only Haiku ran the full effort sweep. |
| `sampling-controls-current-models` | 16 | Notebook 04 observed the SDK error and all four service refusals. |
| `prompt-caching` | 16 | Notebook 20 read the stable prefix. The one-hour request hit the existing cache. |
| `prompt-cache-invalidation` | 16 | A one-character edit triggered a fresh write in notebook 20. |
| `agent-skills-api` | 17 | J886 received HTTP 200 for the read-only Anthropic Skills list API. No package was created. The old 500 has ambiguous attribution. The [Foundry project upload](../delivery/skills-prerequisites.md) is a separate operation. |
| `foundry-hosted-agent-code-deployment` | 17 | Notebook 36 invoked both existing hosted containers. It skipped the optional deployment cell. A fresh deployment remains untested. |
| `agent-sdk-query-entry-point` | 17 | Notebook 30 completed both native sessions on Opus. |
| `agent-sdk-cost-usage-reporting` | 17 | The two sessions reported cold and warm usage with 14,996 cache tokens. |
| `foundry-responses-api-claude` | 17 | Notebook 34 completed four new-surface runs. Legacy creation succeeded and the legacy run failed. The GPT contrast was recorded earlier. |
| `foundry-hosted-agent-claude-agent-sdk` | 17 | Container logs for 36 recorded a six-turn session and the SDK total. Individual token counts were unavailable. |
