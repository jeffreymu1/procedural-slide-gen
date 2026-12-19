# Racial disparities in automated speech recognition

[Koenecke et al., PNAS 117, 7684–7689 (2020)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7149386/) · [Study site](https://fairspeech.stanford.edu/) · [Authors’ analysis](https://github.com/stanford-policylab/asr-disparities/blob/master/src/analysis.html)

Word error rate counts substitutions, deletions and insertions per reference word, using the human transcript as the reference. The comparisons concern the systems tested in this paper. The recordings of Black speakers came from the eastern US and those of White speakers came from California. The design cannot fully separate regional and racial differences.

1. Figure 1, Results and Methods. The researchers matched 2,141 pairs of interview clips by speaker age, gender and clip duration. The clips span 19.8 hours from 73 Black and 42 White interviewees. Results reports average error rates across the five systems for Black and White speakers respectively of 35% and 19% overall, 41% and 21% for men, and 30% and 17% for women. The overall row includes both genders.
2. Figure 1. Checked all ten values in wer.json against the [analysis output](https://raw.githubusercontent.com/stanford-policylab/asr-disparities/master/src/analysis.html) under “Average Word Error Rate by ASR Service.” wer.json contains raw proportions. Multiply by 100 for percentages. The means across systems are 34.668968% and 18.615642%, consistent with the published 35% and 19%. One decimal place distinguishes Google and Amazon for Black speakers, 31.3% and 31.4%. These are descriptive differences.
3. Table 2 and accompanying text. The authors matched 206 utterances by word sequence, gender and approximate age. This subset tests whether differing word choices alone could explain the gap. The authors suggest acoustic modeling contributed. The estimates retain the paper’s whole percentage precision.

| System | Interview clips, Black | Interview clips, White | Identical phrases, Black | Identical phrases, White |
|---|---:|---:|---:|---:|
| Apple | 44.9% | 23.1% | 28% | 12% |
| IBM | 38.4% | 20.1% | 21% | 10% |
| Google | 31.3% | 18.6% | 17% | 11% |
| Amazon | 31.4% | 16.3% | 18% | 8% |
| Microsoft | 27.4% | 15.0% | 13% | 7% |
