Current evaluation configuration
1. Azure score to IELTS band mapping (very strict)
The mapping in azure_band_mapping.py converts Azure scores (0-100) to IELTS bands:
Azure Score → IELTS Band40-49      → 5.050-59      → 5.560-69      → 6.0  ⚠️ Requires 60+ for Band 670-79      → 7.0  ⚠️ Requires 70+ for Band 780-89      → 7.590-94      → 8.595-100     → 9.0
Issue: This requires 60+ for Band 6 and 70+ for Band 7, which may be too strict relative to typical Azure scores.
2. Multi-metric weighting (can lower scores)
The system combines multiple Azure metrics with weights:
Pronunciation: 50% pronunciation + 30% accuracy + 20% prosody
Grammar: 70% grammar + 30% accuracy
Fluency: 70% fluency + 30% topic
Vocabulary: 80% vocabulary + 20% topic
If any component is low, the weighted average pulls the band down.
3. Length penalties (very strict)
Part 2 minimum requirements:
200 words or 120 seconds (2 minutes)
Penalties:
<20% of minimum → cap at Band 2.0, 30-50% penalty
<40% of minimum → cap at Band 3.0, 50% penalty
<50% of minimum → cap at Band 4.0, 40% penalty
<80% of minimum → 10-25% penalty
4. Rubric-based adjustments (additional penalties)
From ielts_rubric_analysis.py:
Repetition >10% → -15% to fluency
Self-correction frequent → -6% to -12% to fluency
Low sentence complexity → -8% to grammar
5. Comparison with IELTS descriptors
Looking at your IELTS descriptors:
Band 6: "Willing to speak at length but may lose coherence at times due to repetition, self-correction or hesitation"
Band 7: "Can talk at length without much effort or loss of coherence"
The current system may be too strict because:
Azure scores may be lower than expected
The 60+ threshold for Band 6 is high
Length penalties are severe
Multiple penalties stack
Recommended adjustments
Lower the mapping thresholds:
50-59 → 6.0 (instead of 5.5)
60-69 → 6.5 (instead of 6.0)
70-79 → 7.0 (keep)
80-89 → 7.5 (keep)
Relax length requirements:
Part 2: 150 words or 90 seconds (instead of 200/120)
Reduce penalty severity:
Make penalties less aggressive, especially for length
Adjust weighting:
Reduce the impact of lower-scoring metrics
Should I show specific code changes to implement these adjustments?