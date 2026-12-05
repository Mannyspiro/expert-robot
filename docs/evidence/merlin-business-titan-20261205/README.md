# Merlin business dashboard and Titan evidence — December 5, 2026

**Overall status: NOT QUALIFIED.** The dashboard has one outstanding browser
acceptance failure. The separate synthetic security lab passed its stated tests,
but it does not qualify Titan for business use or prove that Merlin activity is
protected.

This public record contains outcomes and limits. Titan implementation details,
raw traffic, secrets, fixture contents and private operational identifiers are
excluded at the user's request. The machine-readable record is
[results.json](results.json).

## Source and scope

The inspected source is [PR #239](https://github.com/Mannyspiro/expert-robot/pull/239),
commit `62adcae183a2974d116e2327152eb1f027ab2a5d`, tree
`6bdfef54ca15028d05609ef3ffb163da096e8e42`. This identifies the source reviewed;
it is not evidence of the current deployed runtime. Test data was synthetic.
No real business records were used.

## Recorded results

| Assessment | Observed outcome | Meaning |
| --- | --- | --- |
| Dashboard browser acceptance | **32 passed, 1 failed**, 0 skipped, 0 retries | Automatic refresh loses keyboard focus on an unchanged task action. The product defect remains open. |
| Dashboard source identity | All 33 receipts matched all 14 allowlisted source files | The results refer to the pinned source. |
| Dashboard standalone rerun | **32 passed, 1 failed** again | The separate runnable package reproduced the same outcome. |
| Existing business HTTP regressions | **6/6 passed** | Separate from the browser count. |
| Existing Titan model checks | **20/20 passed** | Structural behavior and evidence handling; executable production encryption was not demonstrated. |
| Separate experimental stream adapter | **22/22 scenarios passed** | Expected outcomes in a local synthetic lab. These are not deployed-Titan results. |
| Published known-answer checks | **3/3 passed** | Bounded conformance checks, not certification. |
| Lab regression checks after review | **4/4 passed** | The reviewed assertions were tightened and rerun. |
| Separate peer-identity baseline | **4/4 passed** | Valid delivery and intended rejection controls behaved as expected. This was not an integrated Titan deployment test. |

### Dashboard coverage

Responsive checks passed at 320, 375, 768 and 1440 CSS-pixel widths, along with
text resizing and mobile touch emulation. Creation, reminders, completion,
workspace isolation and persistence passed their executed cases. Persistence
included page reload, a fresh browser context and a clean process restart.
Five independent Phoenix time-conversion expectations passed, covering winter,
summer, transition dates and year rollover.

Three selected automated WCAG scans found zero violations and zero incomplete
checks. Separate best-practice checks identified missing landmark structure.
Keyboard creation, acknowledgement and completion passed, while automatic-refresh
focus retention failed. These results do not establish complete accessibility
conformance. The dashboard was actually exercised in local Chromium; other
browser engines, physical devices, crash recovery and backup restoration were
not tested. No dashboard fix is claimed here.

### Synthetic interception observations

The stream lab captured **154 sender records** and performed **252 bounded
wrong-key attempts during relay**, with **zero successful observer decryptions**.
The authorized receiver obtained all **6/6** expected synthetic records exactly.
The deliberately unprotected control exposed all **6/6** synthetic records,
confirming that the interceptor could observe recoverable traffic when protection
was absent. Rejected scenarios committed no records.

Tests covered alteration, replay, ordering, interrupted completion,
cross-context rejection and malformed inputs. Some failures were policy or input
rejections before cryptographic verification. The separate peer-identity baseline
rejected an untrusted peer and a wrong service identity before application data.
Its deliberately unverified control exposed its complete synthetic fixture.

These outcomes are limited experiments. Failed attack attempts do not prove
cryptographic security. The lab does not establish operating-system isolation
between its roles, deployed protection, operational custody, persistent replay
state, recovery or side-channel behavior. A separate agent reviewed the evidence
and assertions in the same workspace; this was not an external security audit
or certification.

The Titan browser observer remains **not run in the cloud browser**: the browser
could not reach the local observer, and further inspection was blocked by browser
policy. Its presentation change was not browser-verified. This limitation does
not negate the separately completed dashboard browser tests or local stream tests.

## Merlin research and usage

Merlin's public-literature retrieval completed with **four records**. Both saved
provider-response hash checks passed. Those checks establish evidence integrity,
not the truth of retrieved claims; claim verification remains **NOT_VERIFIED**.
The native model-critique job **failed**. Local review is not presented as a
successful Merlin model review.

The user's opening Avrea allowance was **100 runner-minutes for December 5,
2026, America/Phoenix**. This task started no Avrea jobs and used **0 minutes**,
with no outstanding reservations. Tracked remaining allowance is **100 minutes**
against that opening statement. This is not account-wide usage or billing
verification, and no Avrea usage webpage was read. No paid CI, deployment or
merge was performed for these tests.

## Required Titan policy and next acceptance checks

The user requires Titan protection for **business information and all Merlin
activity**. Read the [Titan activity policy](../../merlin/TITAN_ACTIVITY_POLICY.md)
before continuing related work. The requirement does not itself activate runtime
encryption. No globally enforced protected route was verified here. Workflows loading the
policy must stop protected real-content handling until a qualified route is
available; recording the policy does not change or verify hosted runtime
enforcement. Authorized synthetic qualification, public research and reporting
can continue within the recorded scope.

The next dashboard check is to preserve focus through automatic refresh and rerun
the affected acceptance cases on the changed revision. The next business-security
check is to verify the intended protected entry point against its exact deployed
implementation before real business content is processed.

`results.json` contains hashes identifying the separately retained source evidence.
Those hashes do not expose the evidence, prove its claims or make the omitted lab
implementation reproducible from this public summary. Future chats should retain
these scope boundaries and the failed dashboard verdict when citing the results.
