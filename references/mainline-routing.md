# Mainline routing — default lenses, hard gates, venue tiers

[source: user's standing research-mainline rules (2026-12-04/05) + hci-paper-writing method-lenses + paper-review.skill venue framing]

Detect which of the user's research mainlines the paper belongs to. This decides
the default method lens, the reviewer panel composition, and which hard gates
apply. **If none match, use the general empirical/measurement path — do not force
a mainline fit.**

## Detection cues

| Mainline | Cues in title/abstract/methods |
|---|---|
| Eye-tracking | eye tracker, gaze, fixation, saccade, pupil, webcam eye tracking, gaze-based |
| Gig economy | gig worker, rider, courier, platform work, algorithmic management, dispatch, fairness pay |
| UAV swarm simulation | UAV, drone, swarm, multi-agent simulation, formation control,仿真, 集群 |
| General measurement | census, measurement study, dataset, infrastructure, KEV/EPSS/CVE, deployment logs, no human-subject interaction |

## Eye-tracking (technology-driven)

**Mindset**: we have the eye-tracking technology; find an innovative analysis or
application that existing public datasets can validate.

- Default lens: quantitative/experimental, plus the specific eye-tracking
  construct checks (calibration procedure, fixation/saccade thresholds, metric
  operationalization, sampling rate and its limits).
- Priority concern axis: `mechanistic-vs-correlative` — flag any correlation
  reified as causation.
- Reviewer panel: Methods/Experimental + Statistics + one domain reader.
- Check: is the "new" analysis actually new, and can a public dataset verify it?

## Gig economy (application-driven + new metric)

**Mindset**: the gig economy is an application area; find algorithms, data, or
techniques that improve some aspect of it, with a metric that answers "which
dimension got better, and what prior work never considered".

- Default lens: field/CSCW or quantitative, depending on evidence.
- Metric innovation is the core contribution; a new metric must name the
  dimension it improves and the prior blind spot it addresses.
- Reviewer panel: Contribution + Method/Filed + one practitioner/venue reader.
- Check: does the metric have construct validity, and does the paper show the
  improvement it claims rather than asserting it?

## UAV swarm simulation (metric-driven + independent ground truth)

**Mindset**: find a new metric that validates a simulation algorithm making the
swarm better on some dimension. Metric innovation first — do not compete on
algorithm performance; an off-the-shelf algorithm is fine. The metric MUST have
an independent Ground Truth that can compute the same quantity.

- **Hard gate**: if the proposed metric has no independent GT (e.g. SWOISE,
  WorldPop, U2UData+, SwarmBox, UAV-CAS) that computes the same quantity, refuse
  to review on those terms — mark it "circular reasoning, does not pass gate".
- The paper must be able to write ΔS (the improvement in the metric) against
  that GT. No GT means no ΔS means no valid contribution.
- Default lens: simulation/multi-agent. Check simulator fidelity and whether the
  improvement is an artifact of the simulator's own assumptions.

## General empirical / measurement (no mainline match)

- Default lens: measurement study lens (cohort/baseline construction, rival
  explanations, construct validity, data-pipeline coverage).
- Reviewer panel: Contribution + Methods/Measurement + one venue/domain reader.
- No additional hard gate beyond the global constraints.

## Venue tier rules (hard constraint #2)

- CCF-A / CCF-B conferences and journals: unrestricted.
- CCF-C: **journals only** (JISA / SCN / HCC / SQJ / IJSEKE). Never recommend a
  CCF-C conference as primary or secondary.
- Always verify the current venue CFP at run time; cite the official page and
  access date. If official guidance is unavailable, mark venue claims unverified.
