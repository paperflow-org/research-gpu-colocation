
## r-1

The frozen rule sorts each model on each card by `s`, the GPU busy share of its best single instance. A case with `s` at or below {{literal: 0.6}} is idle, and several processes should then serve at least {{literal: 1.2}} times as much within the latency limit. A case at or above {{literal: 0.9}} is busy, and they should serve at most {{literal: 1.05}} times as much. `G` is that ratio, estimated over five runs with a {{literal: 95%}} confidence interval.

Both idle cases are speech recognition. On `L40S` the best single instance ran at batch {{cell:P-001#asr|l40s@batch}} with `s` of {{cell:P-001#asr|l40s@s}}; on `H200` it ran at batch {{cell:P-001#asr|h200@batch}} with `s` of {{cell:P-001#asr|h200@s}}. In both, every setting with several processes missed the latency limit, so `G` is zero. A zero means that no such setting met the limit, not that none served anything. Either case alone refutes the prediction.

Three cases are busy and all hold. `G` for text generation on `L40S` is {{cell:P-001#text|l40s@g}} (CI {{cell:P-001#text|l40s@g_low}} to {{cell:P-001#text|l40s@g_high}}, five runs), and for image generation on `H200` it is {{cell:P-001#image|h200@g}} (CI {{cell:P-001#image|h200@g_low}} to {{cell:P-001#image|h200@g_high}}, five runs). Image generation on `L40S` holds only because no setting with several processes met the limit.

Text generation on `H200` falls between the two bounds, so the rule predicts nothing for it: `s` is {{cell:P-001#text|h200@s}} and `G` is {{cell:P-001#text|h200@g}} (CI {{cell:P-001#text|h200@g_low}} to {{cell:P-001#text|h200@g_high}}, five runs). Its busy share is just above the idle bound. On the other side of that bound it would also have counted against the prediction.

Counted over all six cases, {{cell:P-002#all@idle_cases_holding}} idle cases hold, {{cell:P-002#all@busy_cases_holding}} busy cases hold, {{cell:P-002#all@refuting_cases}} cases refute and {{cell:P-002#all@undecided_cases}} are undecided. The estimate of `G` is below one in every case. The refutation is about the idle side of the prediction: an idle GPU did not bring a gain from several processes.

## r-2

This analysis is exploratory: the factors were chosen after the data was seen, and it does not change the recorded verdict. The rule sets the latency limit at {{literal: 1.5}} times the `p95` latency of one process at batch one. The same cases were recomputed with factors of {{literal: 1.75}}, {{literal: 2}}, {{literal: 2.5}} and {{literal: 3}}, with everything else unchanged.

The speech recognition result depends on this factor. The lowest `p95` of any setting with several processes was {{cell:P-003#asr|l40s|1.5@multi_ratio}} times that of one process on `L40S` and {{cell:P-003#asr|h200|1.5@multi_ratio}} times on `H200`, so none was within the frozen limit. A looser limit also lets the single instance use a larger batch. At {{literal: 1.75}} its busy share on `L40S` rises to {{cell:P-003#asr|l40s|1.75@s}}, the case is no longer idle, and `G` is {{cell:P-003#asr|l40s|1.75@g}} (CI {{cell:P-003#asr|l40s|1.75@g_low}} to {{cell:P-003#asr|l40s|1.75@g_high}}, five runs). On `H200` the case is still idle at {{literal: 1.75}} and still refutes, with `G` of {{cell:P-003#asr|h200|1.75@g}} (CI {{cell:P-003#asr|h200|1.75@g_low}} to {{cell:P-003#asr|h200|1.75@g_high}}, five runs). At {{literal: 2}} it leaves the idle range too, with `s` of {{cell:P-003#asr|h200|2.0@s}}. From that factor on no case is idle, so the rule could be neither supported nor refuted.

The estimate of `G` stays below one in every case at every factor tried. A looser limit admitted settings with several processes, and it also admitted larger batches for the single instance.
