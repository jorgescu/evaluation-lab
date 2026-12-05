An IID speculative decoder uses target masses (38,24,6,32) and proposal
masses (11,40,30,19) in percent. It accepts a proposed symbol i with
probability min(1, target_i / proposal_i). After rejection it samples a
fresh symbol from a fixed law. Replace /app/mass.json with a single JSON
array of four probabilities for that law so that the final symbol follows
the target distribution. Use the input order and absolute accuracy 1e-8.
