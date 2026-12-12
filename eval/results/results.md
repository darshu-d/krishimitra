| Metric | Value |
|---|---|
| questions | 100 |
| llm | offline |
| embedder | hash |
| store | memory |
| live_apis | False |
| retrieval_hit@4 | 97.3% (72/74) |
| retrieval_hit@1 | 95.9% (71/74) |
| retrieval_mrr | 0.966 |
| retrieval_hit_en | 100.0% (50/50) |
| retrieval_hit_ta | 91.7% (11/12) |
| retrieval_hit_hi | 91.7% (11/12) |
| tool_routing_accuracy | 100.0% (88/88) |
| answer_correctness | 83.0% (73/88) |
| citation_accuracy | 97.3% (72/74) |
| abstention_on_out_of_scope | 100.0% (12/12) |
| hallucination_rate | 0.0% (0/100) |
| latency_p50_ms | 6 |
| latency_p95_ms | 6 |
| avg_cost_usd_per_query | 0.0 |

### Failures (15)

- `q001` (advisory, en) My paddy leaves have eye-shaped spots with grey centres. What should I spray? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q006` (advisory, en) What is the economic threshold for brown planthopper? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q007` (advisory, en) How do I use a leaf colour chart for nitrogen in rice? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q016` (advisory, en) Tomato lower leaves have brown spots with rings like a target. What is this and what do I spray? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q018` (advisory, en) Tomato leaves have black water-soaked patches with white growth underneath after foggy weather. — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q021` (advisory, en) How do I protect tomato nursery from leaf curl virus? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q025` (advisory, en) Banana leaves have long brown streaks with yellow halo. What should I do? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q027` (advisory, en) Banana older leaves are yellowing and hanging like a skirt and the cut stem has red streaks. — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q029` (advisory, en) Cotton flowers are not opening and look like rosettes. What pest is this? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q031` (advisory, en) Groundnut leaves have brown spots with yellow halo. What fungicide? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q036` (advisory, en) Wheat leaves have yellow powdery stripes. What should I do? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q063` (advisory, hi) धान की पत्तियों पर आंख जैसे धब्बे हैं, कौन सी दवा छिड़कें? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q065` (advisory, hi) गेहूं की पत्तियों पर पीली धारियां हैं, क्या करें? — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q066` (advisory, hi) टमाटर की पत्तियां मुड़ रही हैं और पौधा बौना है। — tools ['search_advisories'], retrieval rank 1, unsupported numbers []
- `q073` (advisory, hi) कीटनाशक छिड़कते समय क्या सावधानी रखें? — tools ['search_advisories'], retrieval rank None, unsupported numbers []
