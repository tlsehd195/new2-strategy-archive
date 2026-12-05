# 소스 감사 표 2026-11-10 (ADR 0070)

- 대상: 190개 파일 (INVENTORIED였던 run/*.py 112개 + 핵심 모듈 12개)
- 검토자: 읽기 전용 독립 검토 에이전트. 각 행은 검토자의 주장이다.
  `spot_checked`가 참인 행만 작성자가 직접 다시 읽어 확인했다.
- 모든 행에서 lines_read = lines_total(파일 전체를 읽음).
- ADR 0078: 각 행은 검토한 파일 판본(`reviewed_against`: 표 작성 커밋의 sha256)에 묶인다.
  그 뒤 바뀐 파일은 `검토 후 변경`에 표시되며, 그 행의 수준은 검토한 판본에만 해당한다 (현재 22개).

## 감사 수준별 개수

| 수준 | 개수 |
|---|---|
| FULL_SOURCE_REVIEW | 34 |
| LOGIC_TRACED | 86 |
| TESTED | 70 |
| INVENTORIED | 0 |
| NOT_REVIEWED | 0 |
| BLOCKED | 0 |

## 위험 판정 개수

| 항목 | NONE_FOUND | POSSIBLE | CONFIRMED | UNKNOWN |
|---|---|---|---|---|
| leakage_risk | 164 | 21 | 5 | 0 |
| cost_risk | 129 | 55 | 6 | 0 |
| backtest_error_risk | 104 | 68 | 18 | 0 |

## CONFIRMED 발견(전부)

- `alt_funding_r2_diag.py` backtest_error_risk [작성자 확인]: CONFIRMED: OOS is a subset of the selection sample (L179-183, L238-239); OOS is run only for symbols that have a passing cell (L231-236) while PASS needs oos_pos_of_4>=3 (L257), unreachable unless both symbols pass; L242 takes only the first matching span's net16; two-sided Holm pass (L228).
- `c4_premium_spike_diag.py` leakage_risk: CONFIRMED: 'OOS' segment is the last 40% of the same span on which the Holm-passing cells were selected, so it is not out-of-sample (selection overlaps test) (cells chosen on the full span L161-165, re-scored on cut=s+0.6*(e-s)..e L204-213). Main signal path is causal: rolling stats shift(1) (L52-53), entry at next kline open (L90), forward return is the label; funding z in family_precheck uses prior 90 only (L256-258).
- `c5_quarterly_curve_diag.py` backtest_error_risk: CONFIRMED: the 'OOS' is the last 40% of the SAME spans on which the Holm-passing cells were selected (L212-243, L363, L378-380) - not out of sample. POSSIBLE: hourly signals with holds up to 48 bars overlap, handled only by valid_n=n/h (L189-202); p_ctrl uses 100 sign flips (resolution 0.01).
- `c9_dvol_diag.py` leakage_risk: CONFIRMED: 'OOS' segment is the last 40% of the same span on which the Holm-passing cells were selected, so it is not out-of-sample (selection overlaps test) (L178, L194-196, L222-230). Main path is causal under one unverified assumption: DVOL ts_ms is the bar-open day (L93 maps day D bars to z of D-1, 00:00 bar skipped L102); z uses prior L days only (L57-62); locked days and any window touching them are NaN (L55-59). Forward open-to-open return is the label.
- `c9_dvol_diag.py` cost_risk: CONFIRMED: flat 12/16/20bp only; funding is not charged although holds run 1-7 days (h=96/288/672 -> 3 to 21 settlements) (L28, L139-143)
- `f1_cme_gap_diag.py` backtest_error_risk: CONFIRMED: 'OOS' = last 40% of the same spans used to select the Holm-passing configs (L194-210). POSSIBLE: G100 events are a subset of G50 (dependent cells); L93 is a no-op statement.
- `f2x6_engine_crosscheck.py` backtest_error_risk: CONFIRMED: one daily signal is traded on every 15m bar of the day (L75-92, up to 96 trades per day per cell) and the only correction is valid_n=n/h (L125); for h=4 this still counts ~24 'independent' observations per single daily reading, so t/p/Holm are overstated. Two-sided pass at L140.
- `f2x6_fng_diag.py` leakage_risk: CONFIRMED: 'OOS' segment is the last 40% of the same span on which the Holm-passing cells were selected, so it is not out-of-sample (selection overlaps test) (L141, L156-158, L180-190). Also POSSIBLE on the main path: the index value stamped day D 00:00 UTC is traded at 00:15 the same day (L25, L76) — relies on the publisher having released it within 15 minutes, and the history file is a later download, not point-in-time. Thresholds are fixed constants; forward return is the label.
- `f2x6_fng_diag.py` cost_risk: CONFIRMED: flat 12/16/20bp only; no funding although holds run 1-7 days (L21, L101-106)
- `f2x6_fng_extreme_diag.py` backtest_error_risk: CONFIRMED: one daily value drives up to 96 trades per day per h, all same sign (L73-92), and extreme days cluster; t-stat treats n/h as independent observations (L98, L104, L109-111) e.g. h=4 -> 24 'independent' trades per day from a single signal: overlapping/clustered trades counted as independent, p-values overstated. Also family_precheck appends (fgv,fzv) even when fgv is NaN (L261-263) -> spearman NaN; k['close'] used without numeric conversion (L224).
- `kp_diag.py` backtest_error_risk: CONFIRMED: (1) Holm family = only cells with n>=5 (L138, L175-181) although the prereg family is 32 -> anti-conservative correction; (2) markdown writer crashes with TypeError/KeyError for any cell with 1<=n<5 because gross_mean_bp is None and win_rate missing (L154 vs L206-208). POSSIBLE: 'OOS' = last 40% of the same span (L145-150); sig_days is incremented identically to sig_bars (L117-118).
- `l1_engine_crosscheck.py` backtest_error_risk: CONFIRMED: the Holm/p section is broken dead code: L88-95 builds an unused list and an unused adjustment, then L97-107 sets every p to None or 1.0, so every p_holm written to the JSON is 1.0 by construction. Verdict PASS is hard-coded False (L110), so no false positive results, but the p fields are meaningless.
- `liquid_search_dev.py` backtest_error_risk [작성자 확인]: CONFIRMED: crosscheck() is called for 'ZECUSDT' (L881) which is not in this file's TRANCHE_A (L67) -> KeyError after the full search unless --crosscheck 0; the evidence README says it was run with --crosscheck 0 and engine_crosscheck is [] in the evidence JSON, so the fast path was never checked against the engine for this universe. Also universe picked by cost over the same 2021-01..2023-09 period as S1 from currently listed symbols (L66-67, survivorship POSSIBLE); output file name still strong_search_dev.json (L920).
- `n2_maker_exec_diag.py` backtest_error_risk: CONFIRMED: adverse-selection metric as_bp subtracts the unconditional mean of ONE sign group (sgn of the first event, L254-256) from fills of both signs -> as_bp wrong for mixed long/short cells (diagnostic column only). POSSIBLE: a gap-through open fills at the bar open, better than the limit (L129, L132) - optimistic price improvement; fill requires strict trade-through (conservative) but ignores queue position; 'first60/last40' gates G-N3/G-N4 are subsets of the Holm sample and G-N4 is implied by G-N3 (L268-276); t-test is on filled trades only with vn=n/48 (L175-179).
- `run/discovery/funding_cost.py` cost_risk: CONFIRMED: l.148-154: when NO funding row falls in the window the hold is flagged incomplete only if it is longer than 1.5*interval+60s (12h01m for 8h). Demonstrated: rows at t0 and t0+16h (the t0+8h settlement row missing), long held (t0+1h, t0+12h] -> returns funding_ret=0, n_events=0, complete=True, gaps=[]; a real 8h settlement was crossed and is charged nothing. Same result with an empty funding table and an 11h hold. A correct rule would compare exit with the last known settlement before entry (as the n>0 exit-boundary rule at l.185-187 does with tolerance 1.0x). CONFIRMED
- `run/discovery/portfolio_sim.py` cost_risk: CONFIRMED: l.79-81 uses funding_cost() which returns only funding_ret and drops the `complete` fail-closed flag that funding_cost.py's docstring says the caller must honour -> holds with missing funding rows are charged 0; l.65-68 a missing funding file silently sets funding to 0 for the whole symbol. Fees via E.cost_vec (not verifiable, absent). CONFIRMED
- `run/discovery/portfolio_sim.py` backtest_error_risk: CONFIRMED: l.102-116: day_ret only has keys for days with at least one exit, yet mean/sd are annualised with sqrt(365) -> Sharpe/Sortino overstated for sparse strategies (e.g. 20 exit-days in a year are treated as 20 consecutive days). l.99-102 sums raw bp of up to MAX_SLOTS positions per day with no 1/slots weighting, so net_bp_total/MDD are sums of per-trade bp, not portfolio return. l.72-73 cost-rejected events are dropped before l.123 n_total, so skip_rate excludes them. l.118 Sortino divides by count of negative days only. Dead code l.69-70,75-76,107.
- `x10_calendar_diag.py` backtest_error_risk: CONFIRMED: 'OOS' = last 40% of the same spans on which the passing cells were selected (L187-217, L167-171). POSSIBLE: PASS can be triggered by a Holm-significant NEGATIVE cell if three same-config cells are positive (two-sided p, L153-163); sessions fixed in UTC ignore DST (declared in MD L241).
- `x12_engine_crosscheck.py` backtest_error_risk: CONFIRMED: report label error: 'net_positive_cells' counts only cells that both pass Holm and have net>0 (L144-145) but is printed as 'engine net-positive cells N/96' (L168, L171-172), so the net-positive count is understated. Trades are per-bar and overlapping, tested with valid_n=n/h (L128).
- `x1_external_momentum_diag.py` leakage_risk: CONFIRMED: 'OOS' segment is the last 40% of the same span on which the Holm-passing cells were selected, so it is not out-of-sample (selection overlaps test) (L169, L182-192). Main path is causal assuming the Yahoo timestamp is the bar open: z from prior 720 observations shift(1) (L50-51), entry at the kline open one hour after the bar open (L92-93); forward return is the label. family_precheck pairs z of the bar opening at t with the ETH return over [t, t+1h] (L247-256) and labels it 'fwd ret' — that is a same-hour correlation, not a forward one (informational output only).
- `x1r_reverify_diag.py` backtest_error_risk: CONFIRMED: G3 'OOS' is the last 40% of the same Config A span on which G1 selected the cells (L164-190, L307-309). CONFIRMED (reporting): seg_info signal_bars uses q of the last asset only (L136). POSSIBLE: TypeError if a cell has no trades (L267 total_bp None; L364 formatting None); hourly signals with 48-bar holds overlap, corrected by valid_n=n/48 (conservative since events are 4 bars apart).
- `x4f3_engine_crosscheck.py` backtest_error_risk: CONFIRMED: fail-closed trades are silently DROPPED from the mean (L42-43) with no counter, unlike the other cross-checks which null the cell -> survivorship toward liquid bars and n reported (L45) is the pre-drop count. POSSIBLE: no significance test at all; max() on empty list raises if no cell has trades (L56).
- `x4f3_pair_spread_diag.py` backtest_error_risk: CONFIRMED: OOS sample is a subset of the selection sample (L283-300); PASS (L279) ignores OOS; two-sided Holm pass admits significantly negative cells (L121, L269); consecutive signal bars all trade (L70-103), corrected only by valid_n=n/h.
- `x5_engine_crosscheck.py` cost_risk: CONFIRMED: no funding term anywhere although holds are 96/288/672 bars = 1/3/7 days (3-21 funding settlements) (L18, L97); cost = inlined copy of CandleCostModel constants (fee 5bp+half-spread 2bp+0.1*sqrt(participation)), not an import; participation uses quote volume of the entry/exit bar itself, i.e. volume not yet known at the open fill (L27-35). CONFIRMED
- `x5_stable_supply_diag.py` leakage_risk: CONFIRMED: 'OOS' segment is the last 40% of the same span on which the Holm-passing cells were selected, so it is not out-of-sample (selection overlaps test) (L231, L246-248, L144-153). Also POSSIBLE on the main path: the supply value stamped day D 00:00 UTC is traded at 00:15 the same day (L26, L95); the history is a later download from an aggregator that restates past values, so it is not point-in-time. z itself uses prior 90 observations shift(1) (L50-51); forward return is the label.
- `x5_stable_supply_diag.py` cost_risk: CONFIRMED: flat 12/16/20bp only; no funding although holds run 1-7 days (L21, L122-125)
- `x7_listing_events_diag.py` backtest_error_risk: CONFIRMED: OOS sample is a subset of the selection sample (L280-294); PASS (L268) ignores OOS; two-sided Holm pass (L133, L258); valid_n=n/h.
- `x8_taker_flow_diag.py` backtest_error_risk: CONFIRMED: 'OOS' = last 40% of the same spans used for Holm selection (L200-232, L180-184); it also drops the e_ms bound check (L225) which is harmless on the span subset. POSSIBLE: rolling windows are row-based across any time gaps; every bar with |z|>=thr trades, overlap handled by valid_n=n/h only (L105-118); B90 nested in B80; PASS can be triggered by a significantly negative cell (two-sided p, L166-176).
- `x9_ticket_size_diag.py` backtest_error_risk: CONFIRMED: OOS sample is a subset of the selection sample (L206-232); PASS (L176) ignores OOS; two-sided Holm pass (L116-118, L166); header comment (L2, L4) and the written MD title/signal text (L274-275) describe X8 taker flow, so the report file mislabels what was computed.

## POSSIBLE 발견(전부)

- `a1_engine_crosscheck.py` cost_risk: POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volume of the entry bar and exit bar (volume not known at the open where the fill is assumed); no funding term for holds up to 12h; a cell's net is set to None if ANY trade is fail-closed (L111,L122-130,L139-141) POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL q
- `a1_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every bar with |z|>=thr is a trade, overlapping holds; corrected only by valid_n=n/h (L134); B80 cells contain B90 trades (nested, not independent); cells with any fail-closed trade get p=1 in Holm (L144). fc_entry_part (L92) is dead code.
- `alt_download.py` backtest_error_risk: POSSIBLE: data integrity: no CHECKSUM verification; header promises a microsecond-timestamp fix (L4) but the code only logs a sample ts (L53-55) and writes raw rows; kline header row is stripped only if the first line starts with OPEN_TIME/KLINE (L48-49), funding headers are kept
- `alt_funding_diag.py` backtest_error_risk: POSSIBLE: verdict does not implement the stated 'OOS >=4/8' criterion (L229 oos_pos=0 is dead code, PASS at L237 uses config_pos only, text at L263 claims OOS); Holm pass at L224 is two-sided so a significantly negative cell qualifies; valid_n=n/h (L138,154) is an ad hoc deflation.
- `alt_funding_engine_crosscheck.py` cost_risk: POSSIBLE: cost = inlined copy of CandleCostModel constants (fee 5bp+half-spread 2bp+0.1*sqrt(participation)), not an import; participation uses quote volume of the entry/exit bar itself, i.e. volume not yet known at the open fill (entry/exit qv collected with the trade; fail-closed drops trades by that same-bar volume). Funding carry IS included (sign -d*rate, correct). L24-30, L127, L133-134. POS
- `alt_funding_engine_crosscheck.py` backtest_error_risk: POSSIBLE: trades above the participation cap are silently excluded from the mean using same-bar volume (selection on information not known at fill); every extreme settlement opens a trade with h up to 96 bars (overlap), corrected only by t on n/h; verdict PASS=False is hard-coded, not computed (L133-134 exclusion, L140 t, L169 hard-coded verdict). SPANS end 2026-10-01 for all alts (L15).
- `alt_funding_r2_diag.py` leakage_risk: POSSIBLE: signal timing is clean (prior-90 z L67-75, entry after settlement L108), but the 'OOS' sample is the last 40% of the SAME span on which the Holm-passing cell was selected (L179-183, L237-243), so it is in-sample, not out-of-sample. POSSIBLE: signal timing is clean (prior-90 z L67-75, entry after settlement L108), but the 'OOS' sample is the last 40% of the SAME span on which the Holm-pas
- `alt_funding_r2_engine_crosscheck.py` cost_risk: POSSIBLE: cost = inlined copy of CandleCostModel constants (fee 5bp+half-spread 2bp+0.1*sqrt(participation)), not an import; participation uses quote volume of the entry/exit bar itself, i.e. volume not yet known at the open fill (entry/exit qv collected with the trade; fail-closed drops trades by that same-bar volume). Funding carry IS included (sign -d*rate, correct). L23-29, L117, L122-123. POS
- `alt_funding_r2_engine_crosscheck.py` backtest_error_risk: POSSIBLE: trades above the participation cap are silently excluded from the mean using same-bar volume (selection on information not known at fill); every extreme settlement opens a trade with h up to 96 bars (overlap), corrected only by t on n/h; verdict PASS=False is hard-coded, not computed (L122-123, L129, L157 hard-coded verdict).
- `broad_universe_fetch.py` backtest_error_risk: POSSIBLE: survivorship: list_symbols() L98-115 enumerates symbols present in the archive listing today (delisted symbols are normally retained by the archive, not verified here); bar2345/m15 rows parsed without schema check beyond r[0].isdigit(); us-timestamp files (2025+) are not normalised here (L151 minute-of-day test assumes ms)
- `c1_basis_momentum_diag.py` leakage_risk: POSSIBLE: Signal causal: z = (d_t - rolling(960).mean().shift(1))/std.shift(1) (L56-57), signal bar t close -> entry open t+1 (L96-97), exit open t+1+h (L113). BUT 'OOS' = last 40% of each span, but the (cell) combos sent to it are chosen by Holm on the FULL span that contains that 40% (selection on test data); runs only if a cell passes (L171, L186-188, L212). Forward open-to-open return is a lab
- `c1_basis_momentum_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20 bp only; no funding although holds up to 48 bars (12 h) cross funding stamps; no size-dependent impact (L22, L127-130). POSSIBLE
- `c1_basis_momentum_diag.py` backtest_error_risk: POSSIBLE: every qualifying 15m bar opens a trade for each h (L94-114): heavily overlapping, corrected only by valid_n=n/h (L119, L130); lag is positional d[L:]=b[L:]-b[:-L] (L54) so premium-row gaps make the lookback longer than L bars; p_ctrl from only 100 sign draws
- `c1_engine_crosscheck.py` cost_risk: POSSIBLE: funding payments not included for holds up to 48 bars/12h (L103-104, L136); hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume (L26-36); a cell with any fail-closed trade gets net=None instead of a partial figure (L133-143)
- `c1_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every qualifying bar opens a trade, so trades overlap heavily; handled only by the heuristic valid_n=n/h with sd of overlapping returns (L137-140); cost enters the t-stat as a constant mean (no per-trade net)
- `c3_coinbase_premium_diag.py` leakage_risk: POSSIBLE: Signal causal: rolling(L,min_periods=L).mean/std .shift(1) (L59-60) on closes of bar t, entry perp open t+1 (L93-94), lock window masked to NaN before z (L156-159). BUT 'OOS' = last 40% of each span, but the (cell) combos sent to it are chosen by Holm on the FULL span that contains that 40% (selection on test data); runs only if a cell passes (L192, L207-209, L236). Quantiles at L168 are
- `c3_coinbase_premium_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20 bp only; no funding although holds up to 48 bars (12 h) cross funding stamps; no size-dependent impact (L26, L121-124). POSSIBLE
- `c3_coinbase_premium_diag.py` backtest_error_risk: POSSIBLE: overlapping per-bar trades corrected only by n/h (L113, L124); rolling window counts rows of the inner-joined series, so venue gaps stretch the window in time (L146-147, L59); assumes Coinbase candle timestamps are seconds and bar-aligned (L33)
- `c3_download_binance.py` leakage_risk: POSSIBLE: data-governance, not signal leakage: SPOT is downloaded for the full 2021-04..2026-09 range including the perp lock windows (L65-67); perp months inside locks are skipped by plan (L80-82). c3 diag masks lock bars to NaN, so use is blocked downstream, but locked-period spot prices sit on disk. POSSIBLE
- `c3_download_binance.py` backtest_error_risk: POSSIBLE: no CHECKSUM verification; dl() returns (0,b'') after retries and the month is only logged as no-data (L73-78), leaving silent gaps; os.makedirs at import (L9)
- `c3_download_coinbase.py` backtest_error_risk: POSSIBLE (data gaps): failed chunks are logged but never retried and the CSV is still written (L50-56, L59-63); epoch from time.mktime - time.timezone (L32-33) is off by 1h on a host in DST.
- `c3_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L27,
- `c3_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every signal bar opens a trade so trades overlap; only correction is valid_n=n/h; p is two-sided on (mean-cost) so a significantly NEGATIVE cell is also listed as 'Holm pass'. Lines L87-104, L148-151, L163.
- `c4_engine_crosscheck.py` cost_risk: POSSIBLE: no funding for holds up to 12h; hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume (L24-34); cell voided if any trade fail-closed (L130-140)
- `c4_engine_crosscheck.py` backtest_error_risk: POSSIBLE: per-bar overlapping trades, significance via heuristic valid_n=n/h (L134-137)
- `c4_premium_spike_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20bp only, no funding for holds up to 12h (L21, L119-123)
- `c4_premium_spike_diag.py` backtest_error_risk: POSSIBLE: overlapping per-bar trades tested with valid_n=n/h (L112-125); random control re-seeds the same RNG per cell (L127)
- `c5_download_archive.py` backtest_error_risk: POSSIBLE: any failed month (not only 404) is silently skipped (L55-57) and the CSV is still written; because existing files are skipped on rerun (L48-51) a partial contract file is never repaired -> silent data holes feeding c5_quarterly_curve_diag / l1_expiry_diag.
- `c5_download_data.py` backtest_error_risk: POSSIBLE: on a mid-download failure the loop breaks (L89-91, L118-120) and the partial rows are still written (L99-101, L126-128); reruns skip existing files (L81-83, L110-112) -> truncated files persist. Log line says '200 OK' even after a FAIL break (L103). Spot with zero rows raises IndexError at L129.
- `c5_download_spot_parallel.py` backtest_error_risk: POSSIBLE (data gaps): on a mid-run failure the partial rows are still written (L44-54) and the next run skips the file because it exists (L35-37), so a truncated file is silently treated as complete; rows[0] raises IndexError if nothing was fetched (L55).
- `c5_engine_crosscheck.py` cost_risk: POSSIBLE: cost = inlined copy of CandleCostModel constants (fee 5bp+half-spread 2bp+0.1*sqrt(participation)), not an import; participation uses quote volume of the entry/exit bar itself, i.e. volume not yet known at the open fill (L30-38, L162, L188). No funding for holds up to 12 h. POSSIBLE
- `c5_engine_crosscheck.py` backtest_error_risk: POSSIBLE: a cell with ANY fail-closed trade gets no engine net at all (L192-202) and enters Holm as p=1.0 (L205); hourly signals with h up to 48 bars overlap, corrected by n/h only (L196); rolling(720) counts finite rows so gaps stretch the window
- `c5_quarterly_curve_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp round trip only (L27, L197-200); no funding for holds up to 12h; no participation/impact. POSSIBLE: flat 12/16/20bp round trip only (L27, L197-200); no funding for holds up to 12h; no participation/impact.
- `c7_cross_venue_spread_diag.py` leakage_risk: POSSIBLE: Signal causal: level_z shift(1) (L51-52) on closes of bar t, entry Binance open t+1 (L85-86), lock bars NaN-masked (L147-150). BUT 'OOS' = last 40% of each span, but the (cell) combos sent to it are chosen by Holm on the FULL span that contains that 40% (selection on test data); runs only if a cell passes (L181, L197-199, L227). Checked: shift(-k), bfill, center=True, iloc[i+k], full-sam
- `c7_cross_venue_spread_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20 bp only; no funding although holds up to 48 bars (12 h) cross funding stamps; no size-dependent impact (L27, L113-116); second-venue leg is not traded, so no hedge cost, but also the 'normalisation' P&L is single-leg directional. POSSIBLE
- `c7_cross_venue_spread_diag.py` backtest_error_risk: POSSIBLE: load_klines converts only open_time/open/qv to numeric (L43-44) yet main uses kl['close'] (L139, L145): if any monthly csv has a header row the column is object dtype and np.log fails/misbehaves; overlapping per-bar trades corrected by n/h only (L105, L116); inner-join gaps stretch row-based windows
- `c7_download_venues.py` backtest_error_risk: POSSIBLE (data gaps): a failed Bybit window is skipped after 2 tries (L53-57) and logged; OKX stops after 40 failures (L113-115) leaving partial history; unfinished OKX candles are excluded (L121).
- `c7_engine_crosscheck.py` cost_risk: POSSIBLE: cost = inlined copy of CandleCostModel constants (fee 5bp+half-spread 2bp+0.1*sqrt(participation)), not an import; participation uses quote volume of the entry/exit bar itself, i.e. volume not yet known at the open fill (L31-39, L98, L137). No funding. POSSIBLE
- `c7_engine_crosscheck.py` backtest_error_risk: POSSIBLE: same 'close' dtype fragility (load_klines L54-56 vs use L112); cells with any fail-closed trade get no net and p=1.0 (L141-151, L154); overlap corrected by n/h only (L145)
- `c9_dvol_diag.py` backtest_error_risk: POSSIBLE: one daily signal opens up to 95 trades per day with 1-7 day holds; independence handled only by valid_n=n/h (L131-144); lock-window fail-closed leaves ETH span2 with almost no valid z (L90 window needs 90 clean days)
- `c9_engine_crosscheck.py` leakage_risk: POSSIBLE: bars of UTC day D use z keyed D-1 (L88-92) and the 00:00 bar is skipped (L97); causal only if ts_ms of the DVOL daily row is the day START and its close is the 24:00 UTC value - the builder of c9_dvol_*_1d.csv is not in this file, not verifiable here. z window dv[i-L:i] excludes i (L62-70); lock-window rows blanked. POSSIBLE: bars of UTC day D use z keyed D-1 (L88-92) and the 00:00 bar i
- `c9_engine_crosscheck.py` cost_risk: POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volume of the entry bar and exit bar (volume not known at the open where the fill is assumed); no funding term for holds up to 7 days (h=672); a cell's net is set to None if ANY trade is fail-closed (L113,L139-154) POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL
- `c9_engine_crosscheck.py` backtest_error_risk: POSSIBLE: ~95 entries per day all carry the same daily signal; valid_n=n/h (L148) is the only overlap correction; verdict 'holm_pass_cells' is two-sided and does NOT require net>0 (L163), so a significantly negative cell is listed as passing. Header says contrarian ('역발상', L172) but code is long on z>=thr (L103) - label/sign not reconcilable from this file alone.
- `c9_inspect.py` backtest_error_risk: POSSIBLE: post-hoc inspection of hand-picked cells (L90/B90/h672, L11-36) after results were known; fine as a viewer, not as selection evidence
- `compare_selection_dev.py` backtest_error_risk: POSSIBLE: sr_ann fills days with no entry as 0 between first and last day and sums series across keys (L29-40) — a different statistic from the engine's own; block() raises KeyError if a status id is missing from specs (L65)
- `download_missing_data.py` leakage_risk: POSSIBLE: data-governance: the stated purpose includes downloading BTC 2024-04..05 and ETH 2026-05..08, which the header itself calls inside the locked TEST window (L6-8); the loop fetches every month 2021-04..2026-09 for all symbols with no lock exclusion (L50-51, L453). No signal code. POSSIBLE
- `download_missing_data.py` backtest_error_risk: POSSIBLE: --dry-run only skips the vision loop (L454-455); the REST step still runs, writes files and can move existing files to backup (L468-476); no CHECKSUM verification of zips; existing CSV is replaced if rows < 50% floor (L273-279); REST funding interval is inferred and defaulted to 8 (L410-415)
- `evalue_v3_block.py` backtest_error_risk: POSSIBLE: dev_bundle_series mutates the module global strong_search_dev.SEGMENTS (L69), a side effect on other importers in the same process; freeze passes --dev-data-dir=None to RunnerDataProvider if omitted (L151, L179); correctness of the block P&L depends on evalue_v3.slot_value_path/apply_stop, outside this file
- `f1_cme_gap_diag.py` leakage_risk: POSSIBLE: signal instant is derived from the daily bar stamp with FIXED offsets (Sunday stamp +18h, Monday stamp -6h; L58-63) and the gap uses that bar's OPEN (L68). CME reopen is 17:00 CT, which is 22:00 or 23:00 UTC depending on DST, while Yahoo daily stamps follow exchange-local midnight; if the stamp convention/DST does not match, entry (first 15m bar >= sig_ms, L94) can precede the moment the
- `f1_cme_gap_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp only (L22, L120-123); no funding (h up to 12h), no weekend-liquidity impact. POSSIBLE: flat 12/16/20bp only (L22, L120-123); no funding (h up to 12h), no weekend-liquidity impact.
- `f1_engine_crosscheck.py` leakage_risk: POSSIBLE: gap = first post-weekend daily OPEN vs Friday close (L69); signal time is derived from the daily stamp (+18 h if Sunday, -6 h if Monday, L65-66) and entry is the first 15m bar with open_time >= that instant, at its OPEN (L91-93, L101). The CME reopening print and the entry fill are at the same instant (zero latency), and the vendor's daily 'open'/stamp convention and DST are not verified
- `f1_engine_crosscheck.py` cost_risk: POSSIBLE: cost = inlined copy of CandleCostModel constants (fee 5bp+half-spread 2bp+0.1*sqrt(participation)), not an import; participation uses quote volume of the entry/exit bar itself, i.e. volume not yet known at the open fill (L27-35, L102). No funding for holds up to 12 h. POSSIBLE
- `f1_engine_crosscheck.py` backtest_error_risk: POSSIBLE: t uses sqrt(n) with ~weekly events (fine, no overlap, L137) but G100 is a subset of G50 and both enter Holm as separate cells; cells with any fail-closed trade get p=1.0 (L132-145)
- `f2x6_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L26,
- `f2x6_fng_diag.py` backtest_error_risk: POSSIBLE: multi-day holds from consecutive signal days overlap; handled by valid_n=n/max(1,h//96) (L94) with sd of overlapping returns
- `f2x6_fng_extreme_diag.py` leakage_risk: POSSIBLE: Signal causal: bars of UTC day D use the F&G value stamped D-1 (L68-69), entry next bar open (L79, L91). BUT 'OOS' = last 40% of each span, but the (cell) combos sent to it are chosen by Holm on the FULL span that contains that 40% (selection on test data); runs only if a cell passes (L145, L160-162, L189). Checked: shift(-k), bfill, center=True, iloc[i+k], full-sample normalisation, ent
- `f2x6_fng_extreme_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20 bp only; no funding although holds up to 48 bars (12 h) cross funding stamps; no size-dependent impact (L23, L106-109). POSSIBLE
- `fr_crosscheck_engine_cost.py` cost_risk: POSSIBLE: funding itself is not booked: h=48 (12h) crosses the next settlement at +8h (L99-105); for this contrarian rule the omitted leg is usually income, so net is likely understated; hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume (L28-39)
- `fr_crosscheck_engine_cost.py` backtest_error_risk: POSSIBLE: valid_n=n/h (L144) is applied to event signals 32 bars apart: for h=4/16 trades do not overlap, so t is deflated by 2-4x (conservative error); for h=48 consecutive events do overlap
- `fr_extreme_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp; funding not booked for h=48 holds crossing the +8h settlement (L99-106) — likely omitted income for this contrarian rule
- `fr_extreme_diag.py` backtest_error_risk: POSSIBLE: valid_n=n/h (L111, L117, L123) applied to non-overlapping 8-hourly events for h=4/16 deflates t (conservative); gap bars fail-closed
- `fr_supplementary.py` cost_risk: POSSIBLE: no cost at all (descriptive; states no decision rule). POSSIBLE: no cost at all (descriptive; states no decision rule).
- `fr_supplementary.py` backtest_error_risk: POSSIBLE: h48 (12h) forward windows overlap 8h settlement spacing, Pearson p-value treats pairs as independent (L36); printed '유효n = n//H' (L37) is not a valid effective-n formula for 8h-spaced events.
- `iw1_statistic_dev.py` backtest_error_risk: POSSIBLE: pooled /= len(data) (L48) divides by all symbols including ones with no events (equal-weight by design); per-event stats (hit rate, mean) pool overlapping events across symbols as one sample (L47, L49-54); DEV-only numbers on externally chosen candidates must not be read as validation
- `kp_diag.py` leakage_risk: POSSIBLE: day-S bars use z of day S-1 (L88-93), 00:00 bar skipped (L104), entry open of next bar (L120); z window kp[i-L:i] excludes i (L53-61). Causality depends on how kp_series_1d.csv labels its day (Upbit/Bithumb daily candles and FX are KST-based); builder not in this file, so whether 'day D' is complete by D+1 00:15 UTC is unverified. Full-sample percentiles (L63-66) are descriptive only. PO
- `kp_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp subtracted from the mean only (L140-141); the t-test/p_raw tests GROSS mean vs 0 (L143-144), so Holm significance is not net of cost; no funding for 12h holds. POSSIBLE: flat 12/16/20bp subtracted from the mean only (L140-141); the t-test/p_raw tests GROSS mean vs 0 (L143-144), so Holm significance is not net of cost; no funding for 12h holds.
- `kp_download.py` backtest_error_risk: POSSIBLE (data gaps): a failed month/day is only logged (L63-68, L72-77) and the series is written with holes (gap_jumps recorded); no retry.
- `kp_download_binance.py` backtest_error_risk: POSSIBLE: every fetch error is swallowed into LOG (L27-37) and the series is written with holes; only a 'gap_jumps' count is logged. A header row in a zip would break astype('int64') (L41).
- `kp_engine_crosscheck.py` cost_risk: POSSIBLE: no funding for holds up to 12h; fail-closed trades are dropped from the net mean instead of voiding the cell (L126-128) — inconsistent with c1/c4 and biased toward liquid bars; hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume
- `kp_engine_crosscheck.py` backtest_error_risk: POSSIBLE: Holm and t-test are on gross returns, not net (L132-135, L154-155), so 'holm_passing_n' says nothing about profitability after cost; cells with fewer than 5 trades are silently left out of the family (L120, L152)
- `l1_engine_crosscheck.py` cost_risk: POSSIBLE: no funding for holds up to 12h; cell voided if any trade fail-closed (L80-86); hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume
- `l1_expiry_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp (L22, L151-154); no funding; the MD itself notes engine cost ~33-37bp (L239). POSSIBLE: flat 12/16/20bp (L22, L151-154); no funding; the MD itself notes engine cost ~33-37bp (L239).
- `l1_expiry_diag.py` backtest_error_risk: POSSIBLE: valid_n=n/h (L143, L149) is applied to quarterly, non-overlapping events -> t-stat deflated by sqrt(h) and df forced to 1 (over-conservative, not anti-conservative); with ~5 events per span the test has no power (declared in header L4). W=4 and W=24 cells share the same events.
- `l3_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L26,
- `l3_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every signal bar opens a trade so trades overlap; only correction is valid_n=n/h; p is two-sided on (mean-cost) so a significantly NEGATIVE cell is also listed as 'Holm pass'. RV z is highly persistent so consecutive bars repeat one episode. Lines L83-101, L134, L149.
- `liquid_search_dev.py` leakage_risk: POSSIBLE: Track A clean - z features use shift(1) priors (L191-198, L221-225), decide at close t, enter open t+1, exit open t+1+H (L315-343), forbidden windows refused (L78-92), all choices made on S1 and S2 only reported. Track B: the L-day return signal uses the same day-open price that is the fill price (L653-658 with L639-648) and fund_last includes a settlement stamped exactly at the day open
- `liquid_search_dev.py` cost_risk: POSSIBLE: Track A charges fee+spread+impact on prior-bar volume, funding with correct sign, fail-closed over max participation (L306-343). Track B has no max-participation refusal and replaces missing volume by a flat 100bp side cost (L645-647). POSSIBLE: Track A charges fee+spread+impact on prior-bar volume, funding with correct sign, fail-closed over max participation (L306-343). Track B has no 
- `lowliq_cost_calibration.py` cost_risk: POSSIBLE: 10-point OLS extrapolated to unmeasured symbols; intercept raised to cover every sample (L56), slope>0 refused (L54), volume clipped to [10k, max] (L61) so symbols thinner than 10k USDT/15m are charged as if at 10k; fee fixed 5bp (L39). Labelled an unverified estimate (L89). POSSIBLE: 10-point OLS extrapolated to unmeasured symbols; intercept raised to cover every sample (L56), slope>0 r
- `maker_entry_reeval.py` cost_risk: POSSIBLE: (1) ratios are max over symbols of C/taker from one simulation cell QUEUE|120s at 0.5s latency (L25-26, L33-47) and scale the published side cost - result is only as good as that estimate; (2) ctx() averages entry and exit scale and multiplies fee, half-spread AND impact coefficient by it (L149-152) - exact only for symmetric rows, which are the only ones scored (R9_ROWS, L162); (3) fast
- `maker_entry_reeval.py` backtest_error_risk: POSSIBLE: monkeypatches FS.COST_ROWS and FS.make_cost_fns at runtime (L75, L93); the tool's own 'flag'/pass rules then act on substituted rows (documented in row_note L106-108). fill_rate_at_worst index expression (L47) is correct but opaque.
- `n2_engine_crosscheck.py` cost_risk: POSSIBLE: maker fee 2bp on entry and engine taker cost on exit using the exit bar's own volume (L134, L138); no funding over the 12h hold; no queue-position model. POSSIBLE: maker fee 2bp on entry and engine taker cost on exit using the exit bar's own volume (L134, L138); no funding over the 12h hold; no queue-position model.
- `n2_engine_crosscheck.py` backtest_error_risk: POSSIBLE: when a later bar opens through the limit the fill is booked at that open, better than the limit price (L113), which is optimistic for a resting order; touch must be strict trade-through (L104-105, conservative); taker_baseline has no gap/span/bounds check (L155-156) unlike run_cell; hourly events with a 48-bar hold overlap and no significance is computed; None arithmetic at L197-198 if a
- `n2_maker_exec_diag.py` cost_risk: POSSIBLE: entry maker fee 2bp, exit engine taker side using the full qv of the exit bar (L138-142); no funding over the 12h hold; no cost/penalty for the unfilled fraction beyond multiplying by fill rate (L168). POSSIBLE: entry maker fee 2bp, exit engine taker side using the full qv of the exit bar (L138-142); no funding over the 12h hold; no cost/penalty for the unfilled fraction beyond multiplyi
- `null_power_report.py` backtest_error_risk: POSSIBLE: 'caught' threshold thr95 is the p95 of best SR in group 'null_day' and raises KeyError if that group is absent (L95); verdict labels depend on p95/median vs the MEAN of the per-run formula values (L49-51) - a coarse rule; REAL_S1_BEST is a hardcoded constant (L15) that can drift from strong_search_dev.json.
- `okx_real_cost.py` cost_risk: POSSIBLE: cost = price P&L - realized_pnl (L15-18) is right only if realized_pnl_usdt is net of fees and funding; if the export is gross of fees the cost is understated. fee_bp/funding_bp/resid assume both are positive costs (L21-27); OKX exports fees as negative numbers, which would flip the residual.
- `okx_real_cost.py` backtest_error_risk: POSSIBLE: quantity = notional/entry assumes linear USDT contracts and a single entry price (L14); partial fills at several prices are not handled
- `power_audit_ledger.py` cost_risk: POSSIBLE: counterfactual net' = gross - c*cost - funding (L97) is arithmetic, not a re-evaluation (stated in docstring); `or 0.0` turns a missing cost/funding metric into zero silently (L91) POSSIBLE
- `power_audit_ledger.py` backtest_error_risk: POSSIBLE: event sd is backed out assuming t = mean/sd*sqrt(n) (L94) - wrong if the engine t is clustered/HAC; daily sd backed out as per_day_net/(sr/sqrt(365)) (L104-105) can be negative or ill-defined when net and SR differ in sign and pooled-mean != net*n/ndays; hard-coded 4.55 DEV years (L153); MIN 30 per-symbol and t>=1.0 screen re-implemented by hand (L168-169)
- `power_audit_synthetic.py` backtest_error_risk: POSSIBLE (model limits, declared): gates are hand-copied constants from promotion_v3.json (L56-60) and can drift from the engine; StepM replaced by K=1/Bonferroni bounds; iid t4 events with constant edge make every power an upper bound; DEV folds use a common axis of 4.55y so BTC events only populate the first folds (L127-131).
- `run/discovery/data_fetch.py` backtest_error_risk: POSSIBLE: (1) l.155-162 the CHECKSUM is fetched from the same host/base URL as the archive, so it proves transport integrity only, not authenticity (matters with --base-url / NEW2_DATA_BASE_URL). (2) l.190-201 provenance is appended after the atomic rename; a crash in between leaves a data file with no provenance line and later runs skip it as present (l.222). (3) l.173-176 an existing differing f
- `run/discovery/execution_sim.py` cost_risk: POSSIBLE: All parameters are stated ASSUMPTIONS, none calibrated (l.44-45: maintenance_margin 0.4%, liquidation_fee 1.25%). l.126-127 liquidation loss charges half of cost_bp as entry cost (assumes a symmetric cost split). l.130 partial fills scale a net_bp whose impact cost was computed for the full order (conservative). Margin erosion by funding/fees before liquidation is not modelled (l.77 uses
- `run/discovery/funding_cost.py` backtest_error_risk: POSSIBLE: Sign convention verified by reading and self-test (l.218: -direction*sum; r>0 long pays). Interval-switch boundaries may raise false `complete=False` (acknowledged l.123) - conservative. Rate is applied to entry notional, not mark-price notional at settlement (approximation, not stated).
- `run/discovery/generation.py` backtest_error_risk: POSSIBLE: Statistical limits stated by the module itself (l.34-43): BH validity rests on PRDS, an unverified ASSUMPTION for heavily overlapping candidates; re-testing the same generation under a new context opens a new family with no cross-family FDR control. l.317-318: an ERROR dev record is not an outcome, so an errored candidate is re-evaluated and its later record becomes the 'first' one. Mino
- `run/discovery/newlisting_collect.py` leakage_risk [수정: ADR 0070]: POSSIBLE: Data is point-in-time only for symbols detected after the baseline. `--track-recent-days` symbols (l.131-135) are backfilled from onboardDate (l.185, l.204-205) after the fact and only carry late_start=true in listing_events.jsonl/state.json - the kline and trade rows themselves have no flag, so an analysis that reads only listing_klines_*/listing_trades_* would treat backfilled history 
- `run/discovery/newlisting_collect.py` backtest_error_risk [수정: ADR 0070]: POSSIBLE: (1) Doc/code mismatch: docstring l.19-20 says a PENDING_TRADING symbol 'is only watched until it opens', but no line checks `status` (grep PENDING: docstring only); a pending symbol is sampled every 30 s (age<0 -> l.278 max(age,0)), and if depth is refused each call counts as a failure (l.277) so 30 in a row end the run with TOO_MANY_FAILURES (l.280-282) before the listing opens - depend
- `run/discovery/paper.py` backtest_error_risk: POSSIBLE: (1) l.49 the 'once' rule is per (strategy, context); a new context (new cost/code/data identity) lets the same post-locked bars be replayed again - repeated looks at the paper data; mitigated because the replay can only FAIL, never PASS (l.93-99). (2) l.60 warm-up is 1 bar: indicators start cold at the first paper bar, so early events may be missing or differ from a run with history. (3)
- `run/discovery/public_market_collect.py` cost_risk: POSSIBLE: l.118-119: every symbol of a tick is stamped with the tick-start time t0, not its own request time; with retries (2+4+8 s per request, 3 requests per symbol) later symbols' fetched_at_ms can be tens of seconds early, which distorts any book-staleness or latency measure built on fetched_at_ms (depth E/T exchange times are stored and should be used instead). Book is top-50 of limit 100 onl
- `run/discovery/repro_bundle.py` backtest_error_risk [수정: ADR 0070]: POSSIBLE: l.175-183 verify_rerun for kind=dev compares only three counts, the status histogram and context_id; the bundle's ledger sha256 values (l.147-148) are never compared. Scenario: a re-run under the same context where candidate A now passes the screen and candidate B now fails gives equal counts -> `reproduced: true`. For kind=independent_validation the record_sha256 comparison (l.171) is e
- `run/discovery/store.py` backtest_error_risk [수정: ADR 0070]: POSSIBLE: (1) l.147-152 pop_ready removes the item and saves the queue BEFORE store.set(PENDING); a crash (or an illegal-transition exception) between the two leaves the candidate REVERIFY_PENDING with no queue item, and reconcile (l.276-322) never re-queues a REVERIFY_PENDING candidate that has no item - it would stay unevaluated unless the runner handles it elsewhere (not checked). (2) l.197-214
- `strong_search_dev.py` leakage_risk: POSSIBLE: Track B only: past_ret uses the day's 00:00 open (L647-649) and the position is traded at that same open (L631, L640), i.e. zero latency between signal price and fill. Track A is causal: z features use shift(1) windows (L185-190, L213-217), decision at close t, entry open t+1 (L307-317), cost from the prior bar's volume (L320), forward return is the label. Selection is on S1 only; S2 is 
- `strong_search_dev.py` cost_risk: POSSIBLE: Track A books fee+spread+impact per side and funding in (entry, exit] with the correct sign (L329-334). Track B: no participation cap (L637-639), missing volume charged a flat 100bp, the final position is never closed (no exit cost), missing returns set to 0 while the weight stays on (L640).
- `strong_search_dev.py` backtest_error_risk: POSSIBLE: Track A events are non-overlapping per symbol piece (L335) but the same rule runs on six correlated symbols and is pooled by day; DSR/PBO use the daily pooled series, which is the right unit. The engine cross-check covers only the first piece of BTC and ZEC for the top N cards (L872-874).
- `x10_calendar_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp (L22, L101-104); no funding although the 12h hold from 00:00 and 13:30 crosses funding settlements, and a long-only rule pays funding systematically. POSSIBLE: flat 12/16/20bp (L22, L101-104); no funding although the 12h hold from 00:00 and 13:30 crosses funding settlements, and a long-only rule pays funding systematically.
- `x10_engine_crosscheck.py` cost_risk: POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volume of the entry bar and exit bar (volume not known at the open where the fill is assumed); no funding term for holds up to 12h; a cell's net is set to None if ANY trade is fail-closed (L76,L102-117) POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volum
- `x10_engine_crosscheck.py` backtest_error_risk: POSSIBLE: 'holm_pass_cells' is two-sided and does not require net>0 (L126); cells with any fail-closed trade get p=1.
- `x12_engine_crosscheck.py` cost_risk: POSSIBLE: no funding for holds up to 12h; cell voided if any trade fail-closed (L122-135); hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume
- `x12_family_precheck.py` backtest_error_risk: POSSIBLE: parameters differ from the scripts it is meant to pre-check: z window is 288 here (L72) vs 960 in x12_engine_crosscheck; funding z window 640 settlements is labelled '~90 days' (L89) but 640 x 8h is about 213 days (90 days = 270)
- `x1_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L22,
- `x1_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every signal bar opens a trade so trades overlap; only correction is valid_n=n/h; p is two-sided on (mean-cost) so a significantly NEGATIVE cell is also listed as 'Holm pass'. Lines L92-107, L145, L160.
- `x1_external_momentum_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp, no funding for holds up to 12h (L19, L120-123)
- `x1_external_momentum_diag.py` backtest_error_risk: POSSIBLE: hourly signals: valid_n=n/h deflates h=4 cells whose trades do not overlap (conservative) and under-corrects nothing else; PASS needs both ES and NQ positive, which are near-duplicates (L172-178)
- `x1r_engine_crosscheck.py` leakage_risk: POSSIBLE: bar timing is causal (L64-65 shift, L96-97 entry at tt+1h), but the direction is the reverse of X1 (L101-102) and config R re-tests it on the same ETH span X1 was measured on (L24), so R is in-sample for the sign choice; A/C/B use other symbols/spans. POSSIBLE: bar timing is causal (L64-65 shift, L96-97 entry at tt+1h), but the direction is the reverse of X1 (L101-102) and config R re-te
- `x1r_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L30,
- `x1r_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every signal bar opens a trade so trades overlap; only correction is valid_n=n/h; p is two-sided on (mean-cost) so a significantly NEGATIVE cell is also listed as 'Holm pass'. Holm is applied per config over 4 cells (L168-172), not over the 16-cell family. Lines L94-108, L161.
- `x1r_reverify_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp (L21, L149-152); no funding for 12h holds; gate G2a depends on engine-cost numbers read from another script's output file and silently counts 0 if that file is missing (broad except, L276-285, L292-296). POSSIBLE: flat 12/16/20bp (L21, L149-152); no funding for 12h holds; gate G2a depends on engine-cost numbers read from another script's output file and silently counts 0 
- `x2_engine_crosscheck.py` cost_risk: POSSIBLE: fail-closed trades are silently dropped from the net mean (L41-43) while n still counts all trades (L45); no funding; hand-copied CandleCostModel constants (fee 5bp, half-spread 2bp, impact 0.1*sqrt(part), cap 5%), not imported from the engine, so can drift; participation uses the entry/exit bar's own full quote volume
- `x2_engine_crosscheck.py` backtest_error_risk: POSSIBLE: no significance test at all — the summary ranks cells by mean net and reports the best one (L55-66), a selection-biased figure; valid_n=n/h is written but unused; md line formats best_bp with :.2f and raises TypeError when no cell has trades (L73)
- `x2_macro_events_diag.py` leakage_risk: POSSIBLE: Signal causal: reaction R = open[t0] -> close[t0+W-1] (L71), entry open[t0+W] (L72, L85), t0 must be a bar opening exactly at the release ts (L59-60). BUT 'OOS' = last 40% of each span, but the (cell) combos sent to it are chosen by Holm on the FULL span that contains that 40% (selection on test data); runs only if a cell passes (L237, L252-262). Event calendar has manual schedule_overri
- `x2_macro_events_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20 bp only; no funding although holds up to 48 bars (12 h) cross funding stamps; no size-dependent impact (L23, L100-101); release-minute spreads/slippage are far above a flat 16 bp assumption and entry is 15-60 min after a macro print. POSSIBLE
- `x2_macro_events_diag.py` backtest_error_risk: POSSIBLE: valid_n = n/h is applied although events are weeks apart and do not overlap (L92, L98, L103-105): t is deflated (conservative), and the script itself notes PASS is structurally impossible (L164); p_ctrl randomises sign of |r| (L110-111)
- `x2_prep_events.py` backtest_error_risk: POSSIBLE: every statement PDF date is stamped 14:00 ET (L24), wrong for any unscheduled statement; one CPI date dropped and two moved by hard-coded rules (L40-54).
- `x3_basis_collapse_diag.py` leakage_risk: POSSIBLE: Signal causal: delta z with rolling(960).mean/std .shift(1) (L56-57), signal bar t -> entry open t+1 (L97-98), exit open t+1+h (L103, L108). BUT 'OOS' = last 40% of each span, but the (cell) combos sent to it are chosen by Holm on the FULL span that contains that 40% (selection on test data); runs only if a cell passes (L166, L182-184, L206). Checked: shift(-k), bfill, center=True, iloc[
- `x3_basis_collapse_diag.py` cost_risk: POSSIBLE: flat round-trip 12/16/20 bp only; no funding although holds up to 48 bars (12 h) cross funding stamps; no size-dependent impact (L21, L122-123). POSSIBLE
- `x3_basis_collapse_diag.py` backtest_error_risk: POSSIBLE: long-only reversal with no drift control other than the sign-flip/follow rows (L128-134): unconditional market drift over the span is in total_bp; overlapping per-bar trades corrected by n/h only (L114, L125); positional lag d[16:]=b[16:]-b[:-16] (L54) ignores premium-row gaps
- `x3_engine_crosscheck.py` cost_risk: POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volume of the entry bar and exit bar (volume not known at the open where the fill is assumed); no funding term for holds up to 12h; a cell's net is set to None if ANY trade is fail-closed (L102,L127-142) POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volu
- `x3_engine_crosscheck.py` backtest_error_risk: POSSIBLE: the 16-bar lag and rolling windows are row-based and ignore time gaps in the premium file (L63-67); every qualifying bar trades (overlap corrected by valid_n=n/h, L136); 'holm_pass_cells' two-sided without net>0 (L151); B90 nested in B80.
- `x4f3_engine_crosscheck.py` cost_risk: POSSIBLE: per-trade engine cost from qv pairs supplied by the diag (L39-43); no funding; single-leg cost only per (leg) cell. POSSIBLE: per-trade engine cost from qv pairs supplied by the diag (L39-43); no funding; single-leg cost only per (leg) cell.
- `x4f3_pair_spread_diag.py` leakage_risk: POSSIBLE: signal timing is causal - rolling mean/std include the current closed bar but nothing later (L50-53), entry at next bar open (L74-76, L88), forward label L101; full-sample funding z (L175) is used only in an informational Spearman. But the 'OOS' is the last 40% of the same span the passing cell was selected on (L283-300, L312-341). POSSIBLE: signal timing is causal - rolling mean/std inc
- `x4f3_pair_spread_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp only (L22); no funding for holds up to 12h; single leg so no hedge cost. POSSIBLE: flat 12/16/20bp only (L22); no funding for holds up to 12h; single leg so no hedge cost.
- `x5_engine_crosscheck.py` leakage_risk: POSSIBLE: z causal in index terms (rolling(90).shift(1), L50-51) but the supply value stamped day_ms (00:00 UTC of day D) is traded at D 00:15 (entry at t+ENTRY_OFFSET, L23, L86-87); whether the vendor's value dated D is a start-of-day snapshot or an end-of-day/backfilled figure is not established in code - if end-of-day, this is a 1-day look-ahead. History is a later download, so revisions are po
- `x5_engine_crosscheck.py` backtest_error_risk: POSSIBLE: daily signals with multi-day holds overlap; corrected by vn = n/(h//96) only (L129); cells with any fail-closed trade get no net and p=1.0 (L125-134)
- `x5_stable_supply_diag.py` backtest_error_risk: POSSIBLE: overlapping multi-day holds handled by valid_n=n/max(1,h//96) (L114); L=30 signals are strongly autocorrelated across days
- `x7_download_announcements.py` backtest_error_risk: POSSIBLE: on a failed page the loop breaks and a PARTIAL article list is saved (L55-57, L86-87) - recorded in the log but the output file has the same name as a complete run; delisted/removed announcements are absent (survivorship of the catalog).
- `x7_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L13,
- `x7_engine_crosscheck.py` backtest_error_risk: POSSIBLE: no significance computed; events deduped at 4h but h=48 (12h) holds overlap; long-only fixed, verdict PASS hard-coded False (L84).
- `x7_listing_events_diag.py` leakage_risk: POSSIBLE: timing causal - entry at first bar open at or after releaseDate (L65-74), 4h dedup keeps the first (L54-59); depends on releaseDate being the original publication time. The 'OOS' is the last 40% of the selection span (L272-294). F&G precheck uses a full-sample mean, informational only (L174). POSSIBLE: timing causal - entry at first bar open at or after releaseDate (L65-74), 4h dedup kee
- `x7_listing_events_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp only (L24); no funding. POSSIBLE: flat 12/16/20bp only (L24); no funding.
- `x8_engine_crosscheck.py` cost_risk: POSSIBLE: engine constants hand-copied (FEE 5bp, half-spread 2bp, impact 0.1, max participation 5%) from src/cointrader/backtest/costs.py which is not in this repo (parity unverifiable); participation uses the entry/exit bar's OWN quote volume (kqv[ei], kqv[xi]) which is not known at the open; no funding charged for holds up to 12h; one fail-closed trade sets the whole cell net to None. Lines L26,
- `x8_engine_crosscheck.py` backtest_error_risk: POSSIBLE: every signal bar opens a trade so trades overlap; only correction is valid_n=n/h; p is two-sided on (mean-cost) so a significantly NEGATIVE cell is also listed as 'Holm pass'. Lines L76-92, L127, L142.
- `x8_taker_flow_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp (L23, L113-116); no funding; no impact. POSSIBLE: flat 12/16/20bp (L23, L113-116); no funding; no impact.
- `x9_engine_crosscheck.py` cost_risk: POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volume of the entry bar and exit bar (volume not known at the open where the fill is assumed); no funding term for holds up to 12h; a cell's net is set to None if ANY trade is fail-closed (L92,L118-133) POSSIBLE: engine-formula cost fee5+half-spread2+0.1*sqrt(order/qv) per side uses the FULL quote volum
- `x9_engine_crosscheck.py` backtest_error_risk: POSSIBLE: 'holm_pass_cells' two-sided without net>0 (L142); overlap corrected by valid_n=n/h only (L127); column 'n' is not passed through to_numeric (L43) and relies on implicit cast (L51); row-based windows ignore gaps.
- `x9_ticket_size_diag.py` leakage_risk: POSSIBLE: signal causal - trailing sums (L44-46), baseline shifted by 1 (L48-49), built inside the span, entry next open (L85), forward label L99. But the 'OOS' is the last 40% of the selection span (L200-232). POSSIBLE: signal causal - trailing sums (L44-46), baseline shifted by 1 (L48-49), built inside the span, entry next open (L85), forward label L99. But the 'OOS' is the last 40% of the selec
- `x9_ticket_size_diag.py` cost_risk: POSSIBLE: flat 12/16/20bp only (L23); no funding. POSSIBLE: flat 12/16/20bp only (L23); no funding.

## 파일별 수준

| 파일 | 수준 | 줄 | 누수 | 비용 | 백테스트 | 작성자 확인 | 검토 후 변경 |
|---|---|---|---|---|---|---|---|
| `a1_engine_crosscheck.py` | LOGIC_TRACED | 185 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `a1_family_precheck.py` | LOGIC_TRACED | 129 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `alt_download.py` | FULL_SOURCE_REVIEW | 62 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `alt_download_r2.py` | FULL_SOURCE_REVIEW | 61 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `alt_funding_diag.py` | LOGIC_TRACED | 271 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `alt_funding_engine_crosscheck.py` | LOGIC_TRACED | 185 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `alt_funding_r2_diag.py` | LOGIC_TRACED | 295 | POSSIBLE | NONE_FOUND | CONFIRMED | 예 |  |
| `alt_funding_r2_engine_crosscheck.py` | LOGIC_TRACED | 173 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `alt_funding_r2_precheck.py` | LOGIC_TRACED | 78 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `broad_universe_fetch.py` | FULL_SOURCE_REVIEW | 204 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `c1_basis_momentum_diag.py` | LOGIC_TRACED | 310 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `c1_engine_crosscheck.py` | LOGIC_TRACED | 189 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `c3_coinbase_premium_diag.py` | LOGIC_TRACED | 366 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `c3_download_binance.py` | FULL_SOURCE_REVIEW | 104 | POSSIBLE | NONE_FOUND | POSSIBLE |  |  |
| `c3_download_coinbase.py` | FULL_SOURCE_REVIEW | 79 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `c3_engine_crosscheck.py` | LOGIC_TRACED | 199 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `c4_engine_crosscheck.py` | LOGIC_TRACED | 185 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `c4_premium_spike_diag.py` | LOGIC_TRACED | 314 | CONFIRMED | POSSIBLE | POSSIBLE |  |  |
| `c5_download_archive.py` | FULL_SOURCE_REVIEW | 81 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `c5_download_data.py` | FULL_SOURCE_REVIEW | 134 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `c5_download_spot_parallel.py` | FULL_SOURCE_REVIEW | 56 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `c5_engine_crosscheck.py` | LOGIC_TRACED | 247 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `c5_quarterly_curve_diag.py` | LOGIC_TRACED | 398 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `c7_cross_venue_spread_diag.py` | LOGIC_TRACED | 388 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `c7_download_venues.py` | FULL_SOURCE_REVIEW | 152 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `c7_engine_crosscheck.py` | LOGIC_TRACED | 200 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `c7_probe_data.py` | FULL_SOURCE_REVIEW | 127 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `c9_download_dvol.py` | FULL_SOURCE_REVIEW | 91 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `c9_dvol_diag.py` | LOGIC_TRACED | 365 | CONFIRMED | CONFIRMED | POSSIBLE |  |  |
| `c9_engine_crosscheck.py` | FULL_SOURCE_REVIEW | 203 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `c9_inspect.py` | FULL_SOURCE_REVIEW | 37 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `compare_selection_dev.py` | FULL_SOURCE_REVIEW | 107 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `download_missing_data.py` | FULL_SOURCE_REVIEW | 486 | POSSIBLE | NONE_FOUND | POSSIBLE |  |  |
| `evalue_v3_block.py` | FULL_SOURCE_REVIEW | 233 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `f1_cme_gap_diag.py` | FULL_SOURCE_REVIEW | 264 | POSSIBLE | POSSIBLE | CONFIRMED |  |  |
| `f1_engine_crosscheck.py` | LOGIC_TRACED | 182 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `f2x6_engine_crosscheck.py` | LOGIC_TRACED | 176 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `f2x6_fng_diag.py` | LOGIC_TRACED | 270 | CONFIRMED | CONFIRMED | POSSIBLE |  |  |
| `f2x6_fng_extreme_diag.py` | LOGIC_TRACED | 322 | POSSIBLE | POSSIBLE | CONFIRMED |  |  |
| `fng_refresh_check.py` | FULL_SOURCE_REVIEW | 36 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `fr_crosscheck_engine_cost.py` | LOGIC_TRACED | 198 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `fr_extreme_diag.py` | LOGIC_TRACED | 213 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `fr_supplementary.py` | LOGIC_TRACED | 47 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `iw1_statistic_dev.py` | LOGIC_TRACED | 78 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `kp_diag.py` | FULL_SOURCE_REVIEW | 218 | POSSIBLE | POSSIBLE | CONFIRMED |  |  |
| `kp_download.py` | FULL_SOURCE_REVIEW | 98 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `kp_download_binance.py` | FULL_SOURCE_REVIEW | 57 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `kp_engine_crosscheck.py` | LOGIC_TRACED | 176 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `l1_engine_crosscheck.py` | FULL_SOURCE_REVIEW | 139 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `l1_expiry_diag.py` | LOGIC_TRACED | 312 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `l3_engine_crosscheck.py` | LOGIC_TRACED | 185 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `liquid_search_dev.py` | FULL_SOURCE_REVIEW | 927 | POSSIBLE | POSSIBLE | CONFIRMED | 예 |  |
| `lowliq_cost_calibration.py` | TESTED | 113 | NONE_FOUND | POSSIBLE | NONE_FOUND |  |  |
| `maker_entry_reeval.py` | FULL_SOURCE_REVIEW | 194 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `n2_engine_crosscheck.py` | LOGIC_TRACED | 240 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `n2_maker_exec_diag.py` | LOGIC_TRACED | 389 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `null_power_report.py` | FULL_SOURCE_REVIEW | 106 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `okx_real_cost.py` | FULL_SOURCE_REVIEW | 55 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `p3_probe2.py` | FULL_SOURCE_REVIEW | 58 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `p3_probe_liquidation.py` | FULL_SOURCE_REVIEW | 78 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `power_audit_ledger.py` | LOGIC_TRACED | 193 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `power_audit_synthetic.py` | TESTED | 339 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `run/discovery/data_fetch.py` | TESTED | 258 | NONE_FOUND | NONE_FOUND | POSSIBLE |  | 예 (현재 281줄) |
| `run/discovery/execution_sim.py` | TESTED | 131 | NONE_FOUND | POSSIBLE | NONE_FOUND |  |  |
| `run/discovery/funding_cost.py` | LOGIC_TRACED | 326 | NONE_FOUND | CONFIRMED | POSSIBLE |  | 예 (현재 327줄) |
| `run/discovery/generation.py` | TESTED | 478 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `run/discovery/handoff.py` | TESTED | 103 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 148줄) |
| `run/discovery/newlisting_collect.py` | TESTED | 323 | POSSIBLE | NONE_FOUND | POSSIBLE | 예 | 예 (현재 349줄) |
| `run/discovery/ops.py` | TESTED | 235 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 257줄) |
| `run/discovery/paper.py` | TESTED | 106 | NONE_FOUND | NONE_FOUND | POSSIBLE |  | 예 (현재 126줄) |
| `run/discovery/portfolio_sim.py` | FULL_SOURCE_REVIEW | 162 | NONE_FOUND | CONFIRMED | CONFIRMED |  | 예 (현재 182줄) |
| `run/discovery/public_market_collect.py` | TESTED | 164 | NONE_FOUND | POSSIBLE | NONE_FOUND |  |  |
| `run/discovery/repro_bundle.py` | TESTED | 207 | NONE_FOUND | NONE_FOUND | POSSIBLE | 예 | 예 (현재 215줄) |
| `run/discovery/store.py` | TESTED | 323 | NONE_FOUND | NONE_FOUND | POSSIBLE | 예 | 예 (현재 364줄) |
| `strong_search_dev.py` | TESTED | 919 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `test_alpha101.py` | TESTED | 115 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_broad_universe.py` | TESTED | 79 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_bundle_regime.py` | TESTED | 43 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_candidate_regime.py` | TESTED | 48 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_cross_section_v2.py` | TESTED | 111 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 132줄) |
| `test_dev_window_guard.py` | TESTED | 50 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_evalue_v3.py` | TESTED | 30 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_evalue_walkforward.py` | TESTED | 115 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_fast_short.py` | TESTED | 132 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_forward_v2_entry_bar.py` | TESTED | 36 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_gold_dev.py` | TESTED | 65 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_hilo_intraday.py` | TESTED | 129 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_hilo_volume.py` | TESTED | 108 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_independent_check.py` | TESTED | 61 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_independent_samples.py` | TESTED | 33 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_maker_entry.py` | TESTED | 96 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_maker_rescore.py` | TESTED | 43 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_null_power.py` | TESTED | 91 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_okx_tendency.py` | TESTED | 141 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_pdf_check.py` | TESTED | 127 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_power_audit.py` | TESTED | 47 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_residual_signals.py` | TESTED | 96 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_stepm_block_sim.py` | TESTED | 37 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_structural_search.py` | TESTED | 83 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_unsup_regime.py` | TESTED | 55 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_wide_universe.py` | TESTED | 152 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `x10_calendar_diag.py` | LOGIC_TRACED | 283 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `x10_engine_crosscheck.py` | LOGIC_TRACED | 162 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x12_engine_crosscheck.py` | LOGIC_TRACED | 179 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `x12_family_precheck.py` | FULL_SOURCE_REVIEW | 124 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `x1_engine_crosscheck.py` | LOGIC_TRACED | 191 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x1_external_momentum_diag.py` | LOGIC_TRACED | 294 | CONFIRMED | POSSIBLE | POSSIBLE |  |  |
| `x1r_engine_crosscheck.py` | LOGIC_TRACED | 210 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `x1r_reverify_diag.py` | LOGIC_TRACED | 382 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `x2_engine_crosscheck.py` | FULL_SOURCE_REVIEW | 89 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x2_macro_events_diag.py` | LOGIC_TRACED | 281 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `x2_prep_events.py` | FULL_SOURCE_REVIEW | 73 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `x3_basis_collapse_diag.py` | LOGIC_TRACED | 303 | POSSIBLE | POSSIBLE | POSSIBLE |  |  |
| `x3_engine_crosscheck.py` | LOGIC_TRACED | 184 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x4f3_engine_crosscheck.py` | FULL_SOURCE_REVIEW | 72 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `x4f3_pair_spread_diag.py` | LOGIC_TRACED | 344 | POSSIBLE | POSSIBLE | CONFIRMED |  |  |
| `x5_engine_crosscheck.py` | LOGIC_TRACED | 159 | POSSIBLE | CONFIRMED | POSSIBLE |  |  |
| `x5_stable_supply_diag.py` | LOGIC_TRACED | 307 | CONFIRMED | CONFIRMED | POSSIBLE |  |  |
| `x7_download_announcements.py` | FULL_SOURCE_REVIEW | 91 | NONE_FOUND | NONE_FOUND | POSSIBLE |  |  |
| `x7_engine_crosscheck.py` | LOGIC_TRACED | 113 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x7_listing_events_diag.py` | LOGIC_TRACED | 310 | POSSIBLE | POSSIBLE | CONFIRMED |  |  |
| `x8_engine_crosscheck.py` | LOGIC_TRACED | 178 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x8_taker_flow_diag.py` | LOGIC_TRACED | 307 | NONE_FOUND | POSSIBLE | CONFIRMED |  |  |
| `x9_engine_crosscheck.py` | LOGIC_TRACED | 178 | NONE_FOUND | POSSIBLE | POSSIBLE |  |  |
| `x9_ticket_size_diag.py` | LOGIC_TRACED | 316 | POSSIBLE | POSSIBLE | CONFIRMED |  |  |
| `dca_extreme_dev.py` | LOGIC_TRACED | 418 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 422줄) |
| `dca_extreme_prepare.py` | LOGIC_TRACED | 85 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_dca_extreme.py` | TESTED | 128 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `dca_stop_dev.py` | LOGIC_TRACED | 364 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 364줄) |
| `test_dca_stop.py` | TESTED | 128 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `dca_limit_dev.py` | LOGIC_TRACED | 327 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 327줄) |
| `dca_winners_analysis.py` | LOGIC_TRACED | 230 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_dca_limit.py` | TESTED | 107 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `dca_struct_dev.py` | LOGIC_TRACED | 352 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 352줄) |
| `test_dca_struct.py` | TESTED | 85 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `winloss_catalog.py` | TESTED | 318 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `winloss_combo_dev.py` | LOGIC_TRACED | 403 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_winloss_combo.py` | TESTED | 79 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `maker_lowloss_dev.py` | LOGIC_TRACED | 709 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_maker_lowloss.py` | TESTED | 113 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `lowfreq_nonprice_dev.py` | LOGIC_TRACED | 455 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 465줄) |
| `test_lowfreq_nonprice.py` | TESTED | 102 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `h4_retest_dev.py` | LOGIC_TRACED | 327 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_h4_retest.py` | TESTED | 114 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r1_dev.py` | LOGIC_TRACED | 527 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 547줄) |
| `test_newsrc_r1.py` | TESTED | 70 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_engine.py` | LOGIC_TRACED | 241 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 294줄) |
| `newsrc_r2_dev.py` | LOGIC_TRACED | 133 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r2.py` | TESTED | 57 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r3_dev.py` | LOGIC_TRACED | 156 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r3.py` | TESTED | 52 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r4_dev.py` | LOGIC_TRACED | 189 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r4.py` | TESTED | 41 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r5_dev.py` | LOGIC_TRACED | 223 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r5.py` | TESTED | 45 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r6_dev.py` | LOGIC_TRACED | 183 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r6.py` | TESTED | 49 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r7_dev.py` | LOGIC_TRACED | 126 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r7.py` | TESTED | 24 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r8_dev.py` | LOGIC_TRACED | 112 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r8.py` | TESTED | 36 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r9_dev.py` | LOGIC_TRACED | 107 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r9.py` | TESTED | 28 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r10_dev.py` | LOGIC_TRACED | 98 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r10.py` | TESTED | 33 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r11_dev.py` | LOGIC_TRACED | 133 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 137줄) |
| `test_newsrc_r11.py` | TESTED | 50 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r12_dev.py` | LOGIC_TRACED | 103 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r12.py` | TESTED | 53 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r13_dev.py` | LOGIC_TRACED | 119 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r13.py` | TESTED | 51 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `newsrc_r14_dev.py` | LOGIC_TRACED | 157 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 160줄) |
| `test_newsrc_r14.py` | TESTED | 44 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `confirm_iw0.py` | LOGIC_TRACED | 225 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_confirm_iw0.py` | TESTED | 67 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `forward_nearmiss.py` | LOGIC_TRACED | 246 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 333줄) |
| `test_forward_nearmiss.py` | TESTED | 85 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 291줄) |
| `ml_combo_r15b_dev.py` | LOGIC_TRACED | 238 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  | 예 (현재 238줄) |
| `newsrc_r15_dev.py` | LOGIC_TRACED | 172 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_ml_combo_r15b.py` | TESTED | 60 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_newsrc_r15.py` | TESTED | 66 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_traders_r15d.py` | TESTED | 58 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_valentini_vp_r15c.py` | TESTED | 69 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `traders_r15d_dev.py` | LOGIC_TRACED | 160 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `valentini_vp_r15c_dev.py` | LOGIC_TRACED | 211 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `valentini_of_dev.py` | LOGIC_TRACED | 579 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `aggtrades_minute_build.py` | LOGIC_TRACED | 254 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_valentini_of_dev.py` | TESTED | 108 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `williams_lw_dev.py` | LOGIC_TRACED | 412 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
| `test_williams_lw.py` | TESTED | 120 | NONE_FOUND | NONE_FOUND | NONE_FOUND |  |  |
