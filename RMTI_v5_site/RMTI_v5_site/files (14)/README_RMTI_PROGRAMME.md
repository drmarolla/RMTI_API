# RMTI harmonised programme model (research prototype)

Not validated against outcomes. Not a medical device. The RMTI equation is unchanged: R = L x E x V x (1 - rho).

## Files and where they go

| File | Put it in | Purpose |
|---|---|---|
| `rmti_programme.py` | `rmti_python/oncology/` (next to `rmti_elasticity.py`) | The operators: incidence to L, stage shift and coverage to rho, modifiers, elasticity layer |
| `rmti_programme_data.json` | same folder as `rmti_programme.py` | Every cohort number with its citation. Edit this file, not the code |
| `test_rmti_programme.py` | `tests/` or next to the module | Guard rails (12 tests) |
| `prepare_media.py` | repo root or `tools/` | Mutes clips, joins them, writes cue times |

## Run

```
python test_rmti_programme.py        # 12 tests must pass
python rmti_programme.py             # prints the report
```

## Rules

1. One operator set for every cancer. E and V are held at 0.60 and 0.50 for all cancers until a measured value exists.
2. Every input is tagged D (from a cohort number), R (rubric choice) or S (scenario).
3. Missing evidence gives status `pending`. Nothing is guessed.
4. New biology or external factors go in `modifiers` in the JSON (a hazard ratio with its reference group and source). `adapt()` applies them and `explain_change()` attributes the change in R to L, E, V and rho with the elasticities.
5. Run the tests after every edit.

## Open items

- Breast: needs a peer-reviewed early- or late-stage share with versus without screening, and a current uptake figure.
- A consequence ladder C (stage-specific survival) for the EAL layer.
- Lung uptake of 16% is quoted by Sabakhtarishvili 2025 from an advocacy report. Replace with a peer-reviewed figure.
