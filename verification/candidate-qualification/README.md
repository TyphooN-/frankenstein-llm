# Phase-four candidate qualification

The current phase-four queue contains Gemma-4 Heretic and FLUX.2-klein-4B.
`gate_candidate_policy.py` checks installed file sizes, earlier-queue claims
(if any), vector-index separation and privilege restrictions. It neither hashes
model weights nor runs inference. A passing report does not admit a model.

- Gemma-4 Heretic text and vision are reader-only; neither receives a tools payload.
- FLUX.2-klein-4B needs a successful real workflow before promotion.
- Retired UI-Mate, WeMM, Qwen3-ASR and Qwen3-Coder-Next are not active
  candidates. No archived verdict grants control or execution authority.
  The separate WeMM review and runtime lock are historical references, not
  dependencies of the phase-four gate. Tests use inert files for code review.
- The router alias tests check explicit privilege coverage independently of
  the download queue. They do not promote any model or measure performance.

Run lightweight checks:

    python3 -m unittest discover -s verification/candidate-qualification -p 'test*.py'
    python3 verification/candidate-qualification/gate_candidate_policy.py

The second command publishes ignored runtime evidence under `evidence/`.
