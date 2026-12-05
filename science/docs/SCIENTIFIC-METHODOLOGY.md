# What the six studies test

All inputs are generated locally. design.py fixes the question, rule, stopping point, parameter grid and limitations. Seeds 7, 19 and 43 each run the first two listed settings. Data use default_rng(seed), method randomness uses SeedSequence([seed, 1]). Training uses no benchmark data. The artifact hashes a canonical JSON input recipe and sampled arrays. Label functions and constant dimensions are part of the source. A fresh process repeats every successful measurement.

| Study | Mechanism and control | Scope |
|---|---|---|
| Speculative decoding | A proposal i contributes min(pᵢ,qᵢ) marginal mass. The normalized positive deficit supplies the rest. One bonus target draw follows a fully accepted block if room remains. | IID only. The union of two-sided Hoeffding bounds over four symbols gives radius √(log(8/0.01)/(2n)) for n=4096. Coverage applies per run. Passing it is a consistency check, never proof by sampling. |
| Linear attention | φ(x)=1+ELU(x). Accumulate S=φ(K)ᵀV and z=sum φ(K). Normalize φ(Q)S rowwise by φ(Q)z. Compare against explicit positive-kernel weights and max-shifted scaled softmax. | Fixed width 8. Score storage grows quadratically with length. State storage is constant at fixed width. Input, output and validation arrays still allocate memory. Kernel equivalence excludes softmax. |
| Placement | Degree-first greedy, legal random permutations and annealing with occupied-cell swaps. Compare incumbent cost against both baselines. | Unit blocks, distinct cells and two-pin nets. Random search and annealing get the same candidate count. The greedy warm start and different random streams affect the comparison. |
| Grokking | Full-batch AdamW on ordered modular addition pairs. Update both biases and weights. Log every 20 updates. Compare train and held-out accuracy, loss, parameter norm and hidden RMS displacement. | No ordered duplicate crosses the split. Symmetry can leak related examples. The 600-step horizon bounds any negative finding. |
| Interventions | Select maximum and minimum training mean margin effects before examining held-out examples. Flip one input feature, restore a hidden neuron, remove it on clean data, then restore all units. | Lowest-salience control, no randomized causal claim outside the model. The labels remain those of the clean input. |
| Heat operator | Sample sine coefficients. Solve heat flow analytically and with forward Euler centered differences at diffusion number 0.2048. Fit only the readout of a fixed nonlinear feature layer. | Time 0.02, zero Dirichlet boundary. Bands 1–3 and 4–6. Error fields show one example per band. RMSE and relative L2 use all 32 fields per band. A very small exact field makes relative error important. |

## Interpretation

Methods return states and measurements. A different host-side verifier checks invariants before and after packaging. Fresh-process replay shares implementation and is vulnerable to common-mode bugs. A verified outcome may support or challenge the stated hypothesis. A future experiment is a proposed revision, never a completed discovery.

Effect sizes are differences in the original metric units against the default setting, paired by seed. Changes in context length change the generated tensors. Three seeds justify descriptive sample SD here, without a population confidence interval. Pareto flags compare one metric and worker CPU seconds within a method. They are unstable for tiny noisy jobs. No configuration is selected as universally optimal.

Timing covers the named Python loops or NumPy operators. Attention and heat evaluation report the median of five calls after one warm-up. Decode uses a single sequential direct-draw comparator. Counts are logical verification batches, with no neural forward calls. Worker CPU and peak RSS include interpreter setup up to the measurement point. Wall time covers the method and manifest validation. Energy is unknown.
