# Method lenses — evaluate by epistemic tradition

[source: hci-paper-writing references/method-lenses.md, extended with simulation and measurement lenses]

Select the lens that matches how the paper can legitimately know what it claims.
Never apply one tradition's criteria to another. This single rule prevents most
unfair reviews.

## Qualitative inquiry
Check sampling logic, context, researcher positionality where relevant, data
generation, analytic procedure, reflexivity, negative/deviant cases, evidentiary
excerpts, and transferability. Do not reduce rigor to sample size or inter-rater
agreement when those are inappropriate.

## Quantitative / experimental work
Check construct validity, power or precision rationale, conditions, assignment,
confounds, exclusions, model assumptions, uncertainty, effect magnitude,
multiplicity, and practical meaning. Statistical significance alone does not
establish contribution significance.

## Design research / Research-through-Design
Check framing of the design situation, process transparency, material specificity,
intermediate knowledge, reflection, situatedness, alternatives considered, and
how the artifact produces knowledge. Do not demand a controlled experiment unless
claims require causal comparison.

## Systems and interaction techniques
Check the new capability, task and user context, system boundary, implementation
detail proportional to the claim, comparison choice, feasibility, latency or
reliability when interaction depends on it, and ecological use value.

## Field, deployment, and CSCW work
Check institutional and social context, stakeholder relationships, duration,
infrastructure, appropriation, breakdowns, power, coordination, and temporal
change. Do not treat deployment logs as self-explanatory evidence.

## Mixed methods
Check why methods are combined, where integration occurs, how disagreements are
handled, and whether combined evidence supports a claim neither method alone could.

## Simulation / multi-agent systems (UAV mainline)
Check the simulator's fidelity to the claimed phenomenon, the independence of the
evaluation metric from the generating process, and whether the metric has an
**independent Ground Truth** computed by the same quantity. Check seeds,
replicates, parameter sweeps, and whether the claimed improvement is an artifact
of the simulator's own assumptions. See `mainline-routing.md` for the GT hard gate.

## Measurement studies (general / security / infrastructure)
Check cohort and baseline construction (year/severity/composition matching),
construct validity of the flag being measured, rival explanations and their
resolution, join/time-alignment procedures, and API failures or coverage loss in
the data pipeline. A clean fork (A excludes, B includes) is a finding only after
composition-based rival explanations are tested, not merely asserted.

## Reviews, taxonomies, and conceptual frameworks
Check search and selection boundary, unit of analysis, category definitions,
ambiguous cases, and how synthesis goes beyond organizing examples. A research
gap must be supported within the declared coverage; a category's rarity is not
itself an opportunity. Check whether apparent co-occurrence follows from how
categories were defined rather than an independent finding.

## LLM-integrated / human-AI systems
Check what the LLM contributes beyond a standard pipeline, how human-AI
interaction is measured, disclosure of model versions and prompts where relevant,
and whether claims about human behavior are grounded in user evidence rather than
model output.
