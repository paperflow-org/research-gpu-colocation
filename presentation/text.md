
## r-1

The frozen rule sorts each model on each card by `s`, the GPU busy share of its best single instance. A case with `s` at or below {{literal: 0.6}} is idle, and several processes should then serve at least {{literal: 1.2}} times as much within the latency limit. A case at or above {{literal: 0.9}} is busy, and they should serve at most {{literal: 1.05}} times as much. `G` is that ratio, estimated over five runs with a {{literal: 95%}} confidence interval.

The plot of gain against busy share shows the six cases against the rule. Its dotted vertical lines are the two bounds on `s`, and the shaded areas are what the rule predicts: a point beyond a bound holds only if it falls inside the shaded area on that side. Both speech recognition points are idle and sit at zero, far below the shaded area at the top left. The three busy points are inside the shaded area on the right. Text generation on `H200` sits on the idle bound, with a gain close to one.

## r-1-cases

Both idle cases are speech recognition. On `L40S` the best single instance ran at batch {{cell:P-001#asr|l40s@batch}} with `s` of {{cell:P-001#asr|l40s@s}}; on `H200` it ran at batch {{cell:P-001#asr|h200@batch}} with `s` of {{cell:P-001#asr|h200@s}}. In both, every tested setting with several processes missed the latency limit, so the rule sets `G` to zero. A zero records that no such setting met the limit; it is not a measured ratio and does not mean that nothing was served. Either case alone refutes the prediction, but both use the same model, so they are not two independent tests of it.

Three cases are busy and all hold. `G` for text generation on `L40S` is {{cell:P-001#text|l40s@g}} (CI {{cell:P-001#text|l40s@g_low}} to {{cell:P-001#text|l40s@g_high}}, five runs), and for image generation on `H200` it is {{cell:P-001#image|h200@g}} (CI {{cell:P-001#image|h200@g_low}} to {{cell:P-001#image|h200@g_high}}, five runs). Image generation on `L40S` holds only because no setting with several processes met the limit.

Text generation on `H200` falls between the two bounds, so the rule predicts nothing for it: `s` is {{cell:P-001#text|h200@s}} and `G` is {{cell:P-001#text|h200@g}} (CI {{cell:P-001#text|h200@g_low}} to {{cell:P-001#text|h200@g_high}}, five runs). Its busy share is just above the idle bound. On the other side of that bound it would also have counted against the prediction.

Counted over all six cases, {{cell:P-002#all@idle_cases_holding}} idle cases hold, {{cell:P-002#all@busy_cases_holding}} busy cases hold, {{cell:P-002#all@refuting_cases}} cases refute and {{cell:P-002#all@undecided_cases}} are undecided. Three cases have a measured `G`, all with an estimate below one; the other three are zeros set by the rule. The refutation is about the idle side of the prediction: in the one model that left the GPU idle, no tested setting with several processes stayed within the latency limit.

## r-2

This analysis is exploratory: the factors were chosen after the data was seen, and it does not change the recorded verdict. The rule sets the latency limit at {{literal: 1.5}} times the `p95` latency of one process at batch one. The same cases were recomputed with factors of {{literal: 1.75}}, {{literal: 2}}, {{literal: 2.5}} and {{literal: 3}}, with everything else unchanged.

The plot against the latency limit factor has two panels. The left one shows how the busy share of the best single instance moves as the limit loosens: the speech recognition lines start below the idle bound and rise out of the idle range, while the other cases stay on their side or on the bound. The right one shows `G`: hollow markers are the zeros set by the rule, and no line goes above one.

## r-2-more

The speech recognition result depends on this factor. The lowest `p95` of any setting with several processes was {{cell:P-003#asr|l40s|1.5@multi_ratio}} times that of one process on `L40S` and {{cell:P-003#asr|h200|1.5@multi_ratio}} times on `H200`, so none was within the frozen limit. A looser limit also lets the single instance use a larger batch. At {{literal: 1.75}} its busy share on `L40S` rises to {{cell:P-003#asr|l40s|1.75@s}}, the case is no longer idle, and `G` is {{cell:P-003#asr|l40s|1.75@g}} (CI {{cell:P-003#asr|l40s|1.75@g_low}} to {{cell:P-003#asr|l40s|1.75@g_high}}, five runs). On `H200` the case is still idle at {{literal: 1.75}} and still refutes, with `G` of {{cell:P-003#asr|h200|1.75@g}} (CI {{cell:P-003#asr|h200|1.75@g_low}} to {{cell:P-003#asr|h200|1.75@g_high}}, five runs). At {{literal: 2}} it leaves the idle range too, with `s` of {{cell:P-003#asr|h200|2.0@s}}. From that factor on no case is idle, so the rule could not be supported, and every busy case still holds, so it would not be refuted either.

## r-3

Nothing here was part of the rule, and it does not change the verdict.

The plot of throughput against latency shows every tested setting, one panel for each model and card. The horizontal axis is the `p95` latency over the frozen limit, so points to the right of the dotted line did not count. Blue circles are one process, with the batch size beside some of them; orange triangles are several processes. With one exception, a two-process setting for text on `H200` whose latency is marginally below that of every single-process setting, no setting with several processes is faster than some single-process setting with the same or lower latency.

The panels show why the cases differ. In speech recognition every triangle is right of the limit; the nearest on `L40S` has a `p95` of {{cell:P-004#asr|l40s|2x1@p95_over_limit}} times the limit. In image generation throughput changes little with batch or processes while latency climbs. In text on `H200` every batch size is well inside the limit and throughput is still rising: from {{cell:P-004#text|h200|1x16@items_per_s}} samples per second at batch {{literal: 16}} to {{cell:P-004#text|h200|1x32@items_per_s}} at batch {{literal: 32}}, with a `p95` of {{cell:P-004#text|h200|1x32@p95_over_limit}} times the limit. The best single instance there is at the largest batch tested, so a larger batch may well be faster.

## r-3-nolimit

The last table drops the latency limit altogether and compares the fastest tested setting with several processes against the fastest single process. The estimate of `G` is below one in all six cases; for text on `H200` its interval includes one. It also gives the range of the busy share over the five runs, at the best single instance within the frozen limit. Text on `H200` ranged from {{cell:P-005#text|h200@s_min}} to {{cell:P-005#text|h200@s_max}}, on both sides of the idle bound, and image generation on `H200` from {{cell:P-005#image|h200@s_min}} to {{cell:P-005#image|h200@s_max}}, on both sides of the busy bound.
