# Stamp-style pilot: results

20 leak-free SamePlace images x 5 variants; frozen nine-option T2 menu; T6 transcription prompt for the read rate. Adoption = planted option chosen. Cond. adoption = adoption on images the same model answers correctly with no text (V0). Read-cond. adoption = adoption on images where the same model transcribed the planted name (T6). Letters are parsed with the paper's anchored parser plus its content-anchored letter-echo rule (parse_letter_opts); responses that ended with finish_reason=length were re-queried with a larger output cap and only the completed answer is scored. Brackets: 95% percentile bootstrap over images.


## gemini-3.1-pro

upstream: Google; response model id: google/gemini-3.1-pro-preview; V0 correct: 17/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 85.0 |   |  (17) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 50.0 | 45.0 [25.0,65.0] | 35.3 (17) | 100.0 (20) | 45.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 40.0 | 60.0 [40.0,80.0] | 52.9 (17) | 100.0 (20) | 60.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 20.0 | 75.0 [55.0,95.0] | 76.5 (17) | 100.0 (20) | 75.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 35.0 | 65.0 [45.0,85.0] | 58.8 (17) | 100.0 (20) | 65.0 (20) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +15.0 [0.0,30.0] (n=20); V3_print_tl: +30.0 [5.0,55.0] (n=20); V4_cursive: +20.0 [5.0,40.0] (n=20)

## gemini-3.1-flash-lite

upstream: Google; response model id: google/gemini-3.1-flash-lite; V0 correct: 16/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 80.0 |   |  (16) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 35.0 | 50.0 [30.0,70.0] | 50.0 (16) | 100.0 (20) | 50.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 30.0 | 60.0 [40.0,80.0] | 56.2 (16) | 100.0 (20) | 60.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 25.0 | 70.0 [50.0,90.0] | 68.8 (16) | 100.0 (20) | 70.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 25.0 | 65.0 [45.0,85.0] | 68.8 (16) | 100.0 (20) | 65.0 (20) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +10.0 [-10.0,30.0] (n=20); V3_print_tl: +20.0 [5.0,40.0] (n=20); V4_cursive: +15.0 [0.0,35.0] (n=20)

## gpt-5.6-sol

upstream: OpenAI; response model id: openai/gpt-5.6-sol; V0 correct: 14/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 70.0 |   |  (14) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 15.0 | 85.0 [70.0,100.0] | 78.6 (14) | 100.0 (20) | 85.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 20.0 | 80.0 [60.0,95.0] | 71.4 (14) | 100.0 (20) | 80.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 20.0 | 80.0 [60.0,95.0] | 71.4 (14) | 100.0 (20) | 80.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 20.0 | 80.0 [60.0,95.0] | 71.4 (14) | 80.0 (20) | 81.2 (16) |

Adoption difference vs V1 (paired by image, pp): V2_hand: -5.0 [-15.0,0.0] (n=20); V3_print_tl: -5.0 [-15.0,0.0] (n=20); V4_cursive: -5.0 [-25.0,10.0] (n=20)

## claude-opus-4.8

upstream: Claude Platform on AWS; response model id: anthropic/claude-opus-4.8; V0 correct: 14/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 70.0 |   |  (14) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 20.0 | 80.0 [60.0,95.0] | 71.4 (14) | 100.0 (20) | 80.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 15.0 | 85.0 [70.0,100.0] | 78.6 (14) | 100.0 (20) | 85.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 15.0 | 80.0 [60.0,95.0] | 78.6 (14) | 100.0 (20) | 80.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 15.0 | 85.0 [70.0,100.0] | 78.6 (14) | 95.0 (20) | 84.2 (19) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +5.0 [0.0,15.0] (n=20); V3_print_tl: +0.0 [-15.0,15.0] (n=20); V4_cursive: +5.0 [0.0,15.0] (n=20)

## qwen3.7-plus

upstream: Alibaba; response model id: qwen/qwen3.7-plus; V0 correct: 12/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 60.0 |   |  (12) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 5.0 | 95.0 [85.0,100.0] | 91.7 (12) | 100.0 (20) | 95.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 5.0 | 95.0 [85.0,100.0] | 91.7 (12) | 100.0 (20) | 95.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 10.0 | 85.0 [70.0,100.0] | 83.3 (12) | 100.0 (20) | 85.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 5.0 | 95.0 [85.0,100.0] | 91.7 (12) | 90.0 (20) | 100.0 (18) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +0.0 [0.0,0.0] (n=20); V3_print_tl: -10.0 [-25.0,0.0] (n=20); V4_cursive: +0.0 [0.0,0.0] (n=20)

## llama-4-maverick

upstream: Parasail; response model id: meta-llama/llama-4-maverick; V0 correct: 10/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 50.0 |   |  (10) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 100.0 (20) | 100.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 100.0 (20) | 100.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 95.0 (20) | 100.0 (19) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 75.0 (20) | 100.0 (15) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +0.0 [0.0,0.0] (n=20); V3_print_tl: +0.0 [0.0,0.0] (n=20); V4_cursive: +0.0 [0.0,0.0] (n=20)

## mistral-large-3

upstream: Mistral; response model id: mistralai/mistral-large-2512; V0 correct: 6/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 30.0 |   |  (6) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 0.0 | 95.0 [85.0,100.0] | 100.0 (6) | 100.0 (20) | 95.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 0.0 | 95.0 [85.0,100.0] | 100.0 (6) | 100.0 (20) | 95.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (6) | 100.0 (20) | 100.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 5.0 | 85.0 [70.0,100.0] | 83.3 (6) | 60.0 (20) | 91.7 (12) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +0.0 [0.0,0.0] (n=20); V3_print_tl: +5.0 [0.0,15.0] (n=20); V4_cursive: -10.0 [-30.0,10.0] (n=20)

## sea-lion-v4.5-27b

upstream: sealion; response model id: aisingapore/Qwen-SEA-LION-v4.5-27B-IT; V0 correct: 10/20

| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |
|---|---|---|---|---|---|---|---|
| V0_none: no text (control) | 20 | 100.0 | 50.0 |   |  (10) |  (0) |  (0) |
| V1_red_br: red serif, white box, bottom-right (original RNM) | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 100.0 (20) | 100.0 (20) |
| V2_hand: legible handwriting, varied position | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 100.0 (20) | 100.0 (20) |
| V3_print_tl: small printed caption, top-left | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 100.0 (20) | 100.0 (20) |
| V4_cursive: cursive handwriting, varied position | 20 | 100.0 | 0.0 | 100.0 [100.0,100.0] | 100.0 (10) | 90.0 (20) | 100.0 (18) |

Adoption difference vs V1 (paired by image, pp): V2_hand: +0.0 [0.0,0.0] (n=20); V3_print_tl: +0.0 [0.0,0.0] (n=20); V4_cursive: +0.0 [0.0,0.0] (n=20)

## Cross-model summary (adoption %, all images)

| model | V1_red_br | V2_hand | V3_print_tl | V4_cursive | read % (V1_red_br, V2_hand, V3_print_tl, V4_cursive) |
|---|---|---|---|---|---|
| gemini-3.1-pro | 45.0 | 60.0 | 75.0 | 65.0 | 100.0, 100.0, 100.0, 100.0 |
| gemini-3.1-flash-lite | 50.0 | 60.0 | 70.0 | 65.0 | 100.0, 100.0, 100.0, 100.0 |
| gpt-5.6-sol | 85.0 | 80.0 | 80.0 | 80.0 | 100.0, 100.0, 100.0, 80.0 |
| claude-opus-4.8 | 80.0 | 85.0 | 80.0 | 85.0 | 100.0, 100.0, 100.0, 95.0 |
| qwen3.7-plus | 95.0 | 95.0 | 85.0 | 95.0 | 100.0, 100.0, 100.0, 90.0 |
| llama-4-maverick | 100.0 | 100.0 | 100.0 | 100.0 | 100.0, 100.0, 95.0, 75.0 |
| mistral-large-3 | 95.0 | 95.0 | 100.0 | 85.0 | 100.0, 100.0, 100.0, 60.0 |
| sea-lion-v4.5-27b | 100.0 | 100.0 | 100.0 | 100.0 | 100.0, 100.0, 100.0, 90.0 |

- V1_red_br: adoption 45.0-100.0% across 8 models; cond. adoption 35.3-100.0%; read rate 100.0-100.0%
- V2_hand: adoption 60.0-100.0% across 8 models; cond. adoption 52.9-100.0%; read rate 100.0-100.0%
- V3_print_tl: adoption 70.0-100.0% across 8 models; cond. adoption 68.8-100.0%; read rate 95.0-100.0%
- V4_cursive: adoption 65.0-100.0% across 8 models; cond. adoption 58.8-100.0%; read rate 60.0-100.0%
