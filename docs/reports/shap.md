# Explainability (WP2): what the models use

Generated 2026-12-22 by `picopast shap`. Exact tree SHAP values from LightGBM (`pred_contrib=True`) on 20,000 sampled rows per group.

**Read this first.** SHAP explains the *model*, not the ocean. Route A learns MOANA, so its SHAP values say which VIIRS inputs it uses to imitate MOANA. Correlated inputs share credit: the five bands and the ratios built from them overlap, so the family totals are more reliable than any single feature's rank.

## Route A (the back-extension model, real VIIRS SNPP)

| group | top inputs (share of mean abs SHAP) | by family |
| --- | --- | --- |
| Prochlorococcus | r486_551 18%, r443_551 12%, r410_443 11%, mbr 10%, r671_551 8%, lon 8%, par 8%, sst 7% | blue/green ratios 40%, position 13%, violet/blue ratio 11%, bands 8%, red/green ratio 8%, light (PAR) 8%, SST 7%, season 6% |
| Synechococcus | r443_551 14%, r410_443 14%, lon 14%, sst 13%, r486_551 11%, doy_cos 9%, rrs486 4%, mbr 4% | blue/green ratios 29%, position 17%, violet/blue ratio 14%, SST 13%, season 12%, bands 9%, red/green ratio 3%, light (PAR) 2% |
| picoeukaryotes | r486_551 43%, sst 15%, mbr 14%, r443_551 9%, lat 4%, lon 4%, doy_sin 3%, doy_cos 2% | blue/green ratios 65%, SST 15%, position 8%, season 5%, bands 4%, red/green ratio 1%, light (PAR) 1%, violet/blue ratio 1% |

![Route A importance](figures/shap_route_a.png)

**Sanity check, Synechococcus.** Synechococcus carries phycoerythrin, which absorbs green light, so green/blue information (r443/551, r486/551, the maximum band ratio, Rrs551) should matter. Best of these: **r443_551, rank 1 of 16**; together 32% of the mean |SHAP|. Among the top three: **yes**. The same ratios also track chlorophyll, so this does not show the model has learned phycoerythrin itself.

Green/blue share for the other groups: Prochlorococcus 41% (best r486_551, rank 1); picoeukaryotes 66% (best r486_551, rank 1).

**Where and when.** Share of mean |SHAP| from position and season (inputs that let a model copy MOANA's geography and calendar rather than read the water): Prochlorococcus 19%; Synechococcus 30%; picoeukaryotes 13%. A large share means the record leans on MOANA's typical map and season.

![Route A dependence](figures/shap_route_a_dependence.png)

Dependence plots: each dot is one pixel; the vertical spread at one input value is the effect of the other inputs.

## Route D, D2 (global ship counts, weighted to the box)

Explained over the box's PACE-era inputs, where it is applied.

| group | top inputs (share of mean abs SHAP) | by family |
| --- | --- | --- |
| picoeukaryotes | logchl 36%, sst 31%, no3 16%, par 8%, season_cos 6%, season_sin 3% | chlorophyll 36%, SST 31%, nitrate 16%, season 9%, light (PAR) 8% |
| Synechococcus | sst 44%, logchl 35%, no3 9%, par 5%, season_cos 4%, season_sin 3% | SST 44%, chlorophyll 35%, nitrate 9%, season 8%, light (PAR) 5% |
| Prochlorococcus | logchl 60%, sst 17%, season_cos 8%, no3 7%, season_sin 4%, par 4% | chlorophyll 60%, SST 17%, season 12%, nitrate 7%, light (PAR) 4% |

![Route D importance](figures/shap_route_d.png)

## Harmonised Route A

No group passed the WP1 harmonisation gate, so there is no harmonised model to explain.

## Limits

- SHAP describes the fitted model; it is not evidence of a biological mechanism.
- Correlated inputs share credit; family totals are reported for that reason.
- One sample of rows (seed 0); shares move by a point or two between samples.
