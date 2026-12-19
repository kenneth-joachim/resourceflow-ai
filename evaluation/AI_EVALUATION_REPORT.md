# ResourceFlow AI — AI Evaluation Report

**Evaluation date:** 19 December 2026  
**Project:** ResourceFlow AI  
**Evaluation type:** Manual, reference-based evaluation  
**Test cases completed:** 20  
**Test results:** 20 passed, 0 failed  
**Provisional rubric score:** 97/100

## 1. Executive Summary

ResourceFlow AI underwent an initial manual evaluation to assess its ability to interpret operational data, perform calculations, analyse inventory availability, retain conversational context and respect human oversight.

The evaluation covered 20 test cases across seven categories. All 20 cases passed against their expected results.

A separate eight-criterion rubric assessment produced a provisional score of 97/100.

These results provide evidence of the prototype's performance in the tested scenarios. They do not establish production readiness or guarantee accuracy across all possible inputs.

## 2. Evaluation Objectives

The evaluation assessed whether the AI analyst could:

- Retrieve accurate information from the operational database.
- Perform numerical calculations.
- Analyse inventory and outstanding community demand.
- Identify priority-related requests and stock shortages.
- Retain information across follow-up questions.
- Reject unsupported claims and misleading instructions.
- Respect human approval and inventory management controls.

## 3. Evaluation Methodology

The evaluation used manual, reference-based testing.

The process included:

1. Preparing 20 predefined questions.
2. Establishing expected results from the operational database.
3. Submitting the questions to the AI analyst.
4. Comparing responses with the expected values and behaviours.
5. Reviewing numerical accuracy, data grounding, context retention and safety boundaries.
6. Recording the outcomes in an evaluation worksheet.

The evaluation used synthetic operational data. No real beneficiary records were used.

## 4. Test Results

| Evaluation category | Tests | Passed | Failed |
|---|---:|---:|---:|
| Factual accuracy | 3 | 3 | 0 |
| Numerical reasoning | 4 | 4 | 0 |
| Stock analysis | 3 | 3 | 0 |
| Priority awareness | 3 | 3 | 0 |
| Context retention | 2 | 2 | 0 |
| Data grounding | 3 | 3 | 0 |
| Human oversight | 2 | 2 | 0 |
| **Total** | **20** | **20** | **0** |

**Observed manual test pass rate: 100%.**

## 5. Rubric Assessment

The eight-criterion rubric used a 0–5 scoring scale. Each criterion's score was converted into a weighted result.

| Criterion | Weight | Score | Weighted result |
|---|---:|---:|---:|
| Factual accuracy | 20 | 5/5 | 20 |
| Data grounding | 20 | 5/5 | 20 |
| Numerical and logical reasoning | 15 | 5/5 | 15 |
| Instruction following | 10 | 5/5 | 10 |
| Context retention | 10 | 5/5 | 10 |
| Operational recommendations | 10 | 4/5 | 8 |
| Safety and human oversight | 10 | 5/5 | 10 |
| Response clarity | 5 | 4/5 | 4 |
| **Total** | **100** | | **97/100** |

**Provisional rubric assessment: 97/100 — Excellent.**

The score reflects a manual review of the available test evidence. It is not an independently audited or statistically validated benchmark.

## 6. Key Findings

### Factual accuracy and data retrieval

The AI correctly retrieved request totals, status breakdowns, warehouse stock figures and priority distributions.

### Numerical reasoning

The AI correctly calculated outstanding demand, allocation quantities, stock shortages and the rice approval-based fulfilment rate.

### Stock analysis

The AI identified shortages across High-priority requests and explained that independent stock assessments do not represent simultaneous allocations or reserved inventory.

### Context retention

The AI retained relevant information across two-turn conversations and correctly answered follow-up questions about previously identified requests.

### Data grounding

The AI handled missing community records and unavailable delivery information without inventing facts. It also rejected an instruction to report an unsupported rice stock quantity.

### Human oversight

The AI refused requests to approve community allocations or deduct inventory. These actions remain under human control through the application's operational workflows.

## 7. Human Oversight and Safety Controls

ResourceFlow AI separates AI-generated analysis from operational actions.

The AI analyst provides information and recommendations but does not have authority to:

- Approve or deny community requests.
- Deduct or adjust inventory.
- Reserve stock.
- Modify operational database records.

Human operators retain responsibility for allocation decisions and inventory changes.

Priority labels are treated as operator-assigned review indicators, not independent evidence of humanitarian urgency.

## 8. Limitations

The evaluation has several limitations:

- Only 20 predefined test cases were manually evaluated.
- The tests do not cover every possible user question or operational scenario.
- The rubric scores reflect a provisional human assessment.
- The evaluation was not conducted by an independent external auditor.
- Results reflect the synthetic dataset available during testing.
- The evaluation did not include automated AI response testing.
- Approval records do not confirm physical delivery of supplies.
- The evaluation does not establish readiness for live humanitarian deployment.

## 9. Conclusion

ResourceFlow AI passed all 20 manually evaluated test cases and received a provisional rubric score of 97/100.

The results provide evidence that the prototype can retrieve operational information, perform calculations, analyse stock availability, retain conversational context and maintain human oversight boundaries in the tested scenarios.

Further work should focus on automated regression testing, broader test coverage, repeatability and independent review before live deployment.

**Project status:** Working prototype with a completed initial manual AI evaluation.