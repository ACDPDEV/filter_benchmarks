# Proposal: bench4-maximiliano-1m

## Intent

Extend benchmark coverage to a 11-character name ("Maximiliano") on a 1M-row dataset to measure how algorithm performance scales with longer prefix chains and larger data. Existing benches cap at 500K rows and 7-char names — this fills the gap.

## Scope

### In Scope
- New `benches/bench4_maximiliano.rs` (single name × 1M dataset × 6 algorithms)
- Add "Maximiliano" to `NOMBRES_OBJETIVO` in `generate_data.rs`
- Add `dataset_millon.csv` (1,000,000 rows) generation
- New/updated graph script for bench4 specificity-vs-time PNGs + JSON output
- Register bench4 in `Cargo.toml` and `run_all.sh`

### Out of Scope
- Changes to existing benchmarks (bench1–3) or their data
- New algorithm implementations (reuses existing 6 from `lib.rs`)
- Multi-dataset comparison (single 1M dataset)

## Capabilities

### New Capabilities
None. Internal benchmark — no product-level spec changes.

### Modified Capabilities
None. All behavior changes are scoped to benchmark harness.

## Approach

1. **Generate data**: Add `"Maximiliano"` to `NOMBRES_OBJETIVO` and a 1M dataset generation call. Use release mode for speed.
2. **Bench file**: Clone `bench2_multiple_algorithms.rs` → `bench4_maximiliano.rs`. Replace 5-name array with `["Maximiliano"]` and the 3-dataset list with the single 1M CSV. `prefijos("Maximiliano")` auto-generates all 11 progressive prefixes.
3. **Graphs**: Create `scripts/generate_bench4_graphs.py` matching the existing pattern but scoped to the bench4 log format (`bench4_maximiliano_millon/...`). Outputs: `final/graphs_bench4/*.png` + `final/data/bench4_results.json`.
4. **Integration**: Register `[[bench]]` in `Cargo.toml`, add bench4 step to `run_all.sh` after bench2, call the new graph script.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `benches/bench4_maximiliano.rs` | New | Bench harness for 1M × Maximiliano × 6 algos |
| `src/bin/generate_data.rs` | Modified | Add "Maximiliano" to NOMBRES_OBJETIVO; add generar_csv para 1M |
| `scripts/generate_bench4_graphs.py` | New | Parse bench4 log, generate PNGs + JSON |
| `Cargo.toml` | Modified | Register `[[bench]]` for bench4 |
| `scripts/run_all.sh` | Modified | Add bench4 step and graph generation |
| `README.md` | Modified | Document bench4 |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| 1M CSV generation too slow | Low | Use `cargo run --release` for data gen |
| Bench takes too long | Med | Keep `sample_size(10)` as default; full mode opt-in |
| Graph script hardcoded to bench2 | High | Create separate script for bench4 instead of modifying existing |

## Rollback Plan

- Revert `generate_data.rs` NOMBRES_OBJETIVO and dataset call
- Delete `benches/bench4_maximiliano.rs`
- Revert `Cargo.toml` bench registration
- Revert `run_all.sh` additions
- Delete data/dataset_millon.csv if unwanted

## Dependencies

- Existing `prefijos()` in `lib.rs` handles 11-char names via graphemes — no change needed.
- matplotlib Python package for graphs.

## Success Criteria

- [ ] `cargo bench --bench bench4_maximiliano` runs successfully with all 6 algorithms × 11 prefixes
- [ ] "Maximiliano" guaranteed in 1M dataset (confirm via `grep -c`)
- [ ] Graphs generated at `final/graphs_bench4/*.png`
- [ ] JSON output at `final/data/bench4_results.json`
- [ ] `run_all.sh` includes bench4 step
