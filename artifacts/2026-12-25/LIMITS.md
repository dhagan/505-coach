# Limits and settings

Every number that shapes an answer, copied from `config/`. The ones the owner set, or that come from the regatta's top three, are in [top-three-limits.md](plan/validation/top-three-limits.md). The debrief says "proposed" beside the rest.

## Analysis

| Setting | Value |
|---|---|
| `subject_sail` | "USA 9252" |
| `overall_cohort_size` | 15 |
| `race_cohort_size` | 15 |
| `individual_reference_sail` | null |

## Conditions

| Setting | Value |
|---|---|
| `maximum_report_gap_s` | 180 |
| `steady_change_kn` | 2 |
| `station_fleet_difference_deg` | 30 |
| `maximum_mark_gap_s` | 300 |
| `side_offset_share` | 0.25 |
| `side_gap_kn` | 0.1 |
| `grid_reach_diagonals` | 0.75 |

## Courseside

| Setting | Value |
|---|---|
| `middle_m` | 50 |
| `minimum_support` | 0.95 |
| `minimum_boats` | 20 |
| `permutations` | 2000 |
| `clear_probability` | 0.05 |
| `long_tack_share` | 0.55 |
| `minimum_group` | 3 |

## Debrief errors

| Setting | Value |
|---|---|
| `minimum_group` | 3 |
| `top_boats` | 10 |
| `late_behind_pin_lengths` | 2 |
| `slow_share` | 0.1 |
| `early_tack_lengths` | 20 |
| `extra_turns` | 1 |
| `extra_tacks` | 3 |
| `extra_gybes` | 1 |
| `corner_share` | 0.25 |
| `angle_deg` | 2 |
| `progress_mps` | 0.1 |
| `errors` | 2 |
| `minimum_blocks` | 5 |
| `after_mark_s` | 60 |
| `wide_in_lengths` | 3 |
| `wide_out_lengths` | 2 |
| `slow_out_share` | 0.1 |
| `rounding_s` | 2 |
| `slow_tack_lengths` | 1.2 |
| `slow_gybe_lengths` | 3 |
| `tack_noise_m` | 4 |
| `gybe_noise_m` | 10 |
| `minimum_other_turns` | 3 |

## Fleet wind

| Setting | Value |
|---|---|
| `window_s` | 120 |
| `minimum_steps_per_tack` | 30 |
| `minimum_boats_per_tack` | 5 |
| `minimum_speed_kn` | 2.0 |
| `side_clearance_deg` | 15.0 |
| `maximum_upwind_deg` | 70.0 |
| `passes` | 2 |
| `maximum_station_age_s` | 300 |

## Gate

| Setting | Value |
|---|---|
| `analysis_opening_offset_s` | -60 |
| `opening_sensitivity_offsets_s` | [-90, -75, -60, -45, -30, 0, 15] |
| `guard_track_name` | "PIN" |
| `first_mark_name` | "Mark 1" |
| `committee_track_name` | "Committee Vessel" |
| `guard_match_window_s` | 180 |
| `guard_match_sample_s` | 3 |
| `guard_match_distance_m` | 20 |
| `guard_match_min_fraction` | 0.8 |
| `guard_match_min_coverage` | 0.9 |
| `max_boat_gap_s` | 10 |
| `max_mark_gap_s` | 6 |
| `slow_search_after_s` | 60 |
| `slow_window_s` | 20 |
| `slow_speed_mps` | 1.5 |
| `return_window_s` | 15 |
| `return_speed_mps` | 3 |
| `minimum_gate_length_m` | 15 |
| `minimum_crossing_speed_mps` | 0.5 |
| `endpoint_margin_m` | 2 |
| `primary_opening_mode` | "tracked_limit_passage" |
| `limit_track_name` | "Committee Vessel" |
| `passage_search_start_s` | -120 |
| `passage_search_end_s` | 30 |
| `passage_max_distance_m` | 20 |
| `passage_departure_window_s` | 30 |
| `passage_min_departure_m` | 35 |

## Gatechoice

| Setting | Value |
|---|---|
| `approach_m` | 100 |
| `levels_m` | [50, 100, 200, 300] |
| `primary_level_m` | 100 |
| `rounding_window_s` | 120 |
| `mark_tolerance_m` | 5 |
| `minimum_turn_deg` | 45 |
| `minimum_gate_m` | 15 |
| `wind_error_deg` | 3 |
| `early_tack_s` | 60 |
| `match_time_s` | 30 |
| `match_place_m` | 60 |
| `minimum_pairs` | 10 |
| `permutations` | 2000 |
| `clear_probability` | 0.05 |
| `minimum_group` | 3 |

## Gybes

| Setting | Value |
|---|---|
| `middle_m` | 50 |
| `minimum_support` | 0.95 |
| `minimum_boats` | 20 |
| `permutations` | 2000 |
| `clear_probability` | 0.05 |
| `long_gybe_share` | 0.55 |
| `minimum_group` | 3 |

## Habits

| Setting | Value |
|---|---|
| `group_size_minimum` | 5 |
| `chance_limit` | 0.05 |
| `minimum_turns` | 3 |
| `minimum_roundings` | 2 |

## Heldspeed

| Setting | Value |
|---|---|
| `block_s` | 30 |
| `block_minimum_support_s` | 15 |
| `minimum_matched_s` | 60 |
| `minimum_peers` | 3 |
| `minimum_fade_mps` | 0.1 |
| `minimum_fade_in_errors` | 3.5 |
| `minimum_blocks` | 3 |
| `minimum_edges` | 3 |
| `minimum_group` | 3 |

## Inversion

| Setting | Value |
|---|---|
| `leaders_needed` | 5 |
| `places_below_average` | 10 |

## Laylines

| Setting | Value |
|---|---|
| `short_overstand_lengths` | 6 |
| `minimum_tack_residual_s` | 60 |
| `minimum_layline_spread_deg` | 2 |
| `shift_minimum_distance_m` | 100 |

## Ledger

| Setting | Value |
|---|---|
| `minimum_group` | 5 |
| `clear_errors` | 2 |

## Legs

| Setting | Value |
|---|---|
| `mark_passage_radius_m` | 60 |
| `same_passage_window_s` | 60 |
| `line_endpoint_tolerance_m` | 15 |
| `minimum_line_length_m` | 15 |
| `minimum_crossing_speed_mps` | 0.5 |
| `earliest_share` | 0.6 |
| `latest_share` | 1.75 |
| `minimum_fleet` | 10 |

## Maneuvers

| Setting | Value |
|---|---|
| `minimum_course_speed_mps` | 0.5 |
| `slow_hold_s` | 6 |
| `turn_rate_deg_s` | 3 |
| `rounding_turn_rate_deg_s` | 1.5 |
| `turn_rate_edges` | 3 |
| `same_turn_gap_s` | 6 |
| `steady_window_s` | 12 |
| `execution_margin_fraction` | 0.1 |
| `minimum_turn_deg` | 40 |
| `minimum_rounding_turn_deg` | 20 |
| `minimum_side_deg` | 15 |
| `maximum_side_deg` | 90 |
| `full_limits_separation_deg` | 75 |
| `narrow_hold_lengths` | 10 |
| `narrow_held_share` | 0.8 |
| `narrow_weaker_side_deg` | 5 |
| `loop_rotation_deg` | 270 |
| `entry_window_s` | 12 |
| `recovery_limit_s` | 45 |
| `recovery_speed_fraction` | 0.95 |
| `recovery_course_tolerance_deg` | 30 |
| `recovery_minimum_support_s` | 30 |
| `rounding_window_s` | 15 |
| `composite_rounding_s` | 30 |
| `reference_minimum_boats` | 5 |
| `reference_mode_halfwidth_deg` | 20 |
| `reference_mode_separation_deg` | 50 |
| `reference_minimum_mode_share` | 0.15 |
| `reference_minimum_total_share` | 0.7 |
| `reference_opposed_tolerance_deg` | 30 |
| `reference_minimum_speed_ratio` | 1.25 |

## Places

| Setting | Value |
|---|---|
| `steps` | 10 |
| `minimum_boats` | 10 |
| `minimum_group` | 3 |

## Recurring

| Setting | Value |
|---|---|
| `minimum_days` | 2 |
| `minimum_events` | 3 |
| `practice_maximum` | 2 |
| `rejected_topics` | [] |

## Result

| Setting | Value |
|---|---|
| `rounding_resolution_s` | 2 |
| `progress_call_errors` | 1 |

## Roundings

| Setting | Value |
|---|---|
| `before_turn_s` | 9 |
| `after_turn_s` | 15 |
| `benchmark_s` | 30 |
| `minimum_benchmark_s` | 15 |
| `slowest_s` | 6 |
| `slowest_minimum_edges` | 2 |
| `width_search_s` | 45 |
| `width_limit_m` | 60 |
| `noise_window_s` | 20 |
| `minimum_noise_samples` | 30 |
| `minimum_group` | 3 |

## Shifts

| Setting | Value |
|---|---|
| `minimum_header_s` | 15 |
| `minimum_drift_deg` | 4 |
| `drift_share` | 0.8 |
| `minimum_spells` | 5 |
| `minimum_group` | 3 |

## Start

| Setting | Value |
|---|---|
| `guard_track_name` | "PIN" |
| `after_s` | [30, 60, 120] |
| `neighbour_window_s` | 15 |
| `minimum_neighbours` | 3 |
| `settle_s` | 15 |
| `speed_window_s` | 10 |
| `minimum_group` | 3 |
| `shadow_lengths` | 6 |
| `shadow_side_lengths` | 1 |
| `shadow_spread` | 0.15 |
| `shadow_tilt_deg` | 15 |
| `backwind_lengths` | 3 |
| `bad_air_lengths` | 5 |
| `bad_air_from_s` | 120 |
| `bad_air_look_s` | 300 |
| `tack_away_lengths` | 10 |

## Straightline

| Setting | Value |
|---|---|
| `block_s` | 60 |
| `block_minimum_support_s` | 30 |
| `minimum_peers` | 3 |
| `minimum_blocks_per_side` | 5 |
| `minimum_tacks_per_side` | 3 |
| `minimum_gap_mps` | 0.1 |
| `minimum_gap_in_errors` | 3.5 |

## Tacks

| Setting | Value |
|---|---|
| `minimum_side_deg` | 15 |
| `maximum_side_deg` | 90 |
| `full_limits_separation_deg` | 75 |
| `minimum_tack_s` | 12 |
| `shift_step_s` | 60 |
| `shift_window_s` | 120 |
| `shift_minimum_boats_per_side` | 5 |
| `shift_minimum_boat_support_s` | 15 |
| `shift_minimum_points` | 8 |
| `shift_minimum_agreement` | 0.5 |
| `header_threshold_deg` | 2 |
| `own_course_minimum_s` | 30 |

## Targets

| Setting | Value |
|---|---|
| `leaders` | 15 |
| `quantile` | 0.9 |
| `wind_bands_kn` | [6, 9, 12, 15, 18] |
| `wind_band_half_width_kn` | 1.5 |
| `maximum_station_age_s` | 300 |
| `maximum_step_s` | 10 |
| `angle_range_deg` | [25, 175] |
| `angle_zones` | [[40, 60, 1, 2.0], [130, 175, 2, 2.0]] |
| `coarse_step_deg` | 5 |
| `coarse_half_width_deg` | 2.5 |
| `minimum_seconds` | 15.0 |
| `minimum_steps` | 3 |
| `minimum_boats` | 3 |
| `upwind_fit_deg` | [40.0, 75.0] |
| `downwind_fit_deg` | [110.0, 175.0] |
| `lead_minimum_stretch_s` | 45.0 |
| `lead_angle_deg` | [25.0, 70.0] |
| `upwind_search_deg` | [45.0, 55.0] |
| `pays_minimum_vmg_kn` | 0.02 |
| `minimum_event_races` | 3 |
| `side_gap_kn` | 0.8 |
| `block_s` | 60 |
| `block_minimum_s` | 30 |
| `upwind_sailing_deg` | [25.0, 70.0] |
| `downwind_sailing_deg` | [110.0, 180.0] |
| `minimum_peers` | 3 |
| `minimum_tacks` | 3 |
| `minimum_gap_in_errors` | 2 |
| `minimum_angle_skill` | 0.05 |
| `minimum_wind_share` | 0.25 |

## Timesplit

| Setting | Value |
|---|---|
| `minimum_coverage` | 0.98 |
| `minimum_group` | 5 |
| `clear_errors` | 2 |

## Topcone

| Setting | Value |
|---|---|
| `distances_m` | [300, 400] |
| `middle_deg` | 5 |
| `minimum_support` | 0.95 |
| `minimum_group` | 3 |

## Turncost

| Setting | Value |
|---|---|
| `before_turn_s` | 9 |
| `after_turn_s` | 21 |
| `benchmark_s` | 30 |
| `minimum_benchmark_s` | 15 |
| `minimum_group` | 3 |

## Windcheck

| Setting | Value |
|---|---|
| `minimum_reports` | 4 |
| `minimum_change_deg` | 4 |
| `agreeing_share` | 0.5 |
| `minimum_stations` | 3 |
