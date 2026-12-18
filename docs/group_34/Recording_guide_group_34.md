# Group 34 · 15-minute recording

Use the submitted PDF as the basis. The **01_Presentation.ipynb** file shows the same first 13 slides in VS Code. Its cells contain only slides, so no kernel is needed. Click a cell once in command mode and use the down arrow for the next slide. If your window is too short, zoom out. Alternatively open **Slides.md** and press **Ctrl+Shift+V** for a continuous preview.

Keep **01_Final_Analysis.ipynb** in a second tab. It already contains the outputs. Before recording, use the notebook outline to find §4 and §7. Show only the relevant output, then return to the slides. Keep this guide outside the capture area. Close the terminal, hide notifications and turn off the microphone while recording the screen if you will add narration later. Do a short test to check readable text and audio synchronisation.

The following speaking roles are a suggestion. Use the questions as cues and explain the evidence in your own words. Time the handovers. The last three PDF pages document the assessment evidence and can stay outside the spoken presentation.

## 00:00–05:00 · Colin Horat

| Time | Show | Speaking cues |
|---|---|---|
| 00:00–00:35 | 1 · Title | Introduce the three speakers. Preview the question, collection, comparisons and conclusions. |
| 00:35–01:30 | 2 · Passenger example | What happens when a three-minute transfer shrinks to one minute? Explain what a passenger sees and why a live estimate differs from a completed trip. State both research questions. |
| 01:30–02:35 | 3 · Sources | Explain the team's OJP requests and ten-minute SwissMetNet readings. We chose eight hubs for comparisons across different parts of Switzerland with a rail and a local stop at each. Show why 293 transport and 292 weather snapshots are possible. The transport pilot came first. |
| 02:35–03:55 | 4 · Selection | Use one journey to explain why repeated snapshots would distort the sample. Keep one estimate closest to ten minutes. Explain the 109-row reduction, city and UTC time constraints, and the 1,370 unmatched departures retained. Mention the independent SQLite and DuckDB checks. |
| 03:55–05:00 | 5 · Map | Explain marker size and colour. Compare Lausanne with Bern. Different mode mixes may explain part of the gap. Hand over with “Do those differences also appear when we compare the same modes at different times?” |

## 05:00–10:00 · Nils Fleisch

| Time | Show | Speaking cues |
|---|---|---|
| 05:00–06:15 | 6 · Evening peak, then §4 | Point to the bus and rail rows. For 20 seconds show the hourly chart below the period table in §4. Explain the hourly sample sizes and avoid attributing the pattern to congestion. Return to slide 7. |
| 06:15–07:20 | 7 · Five-minute delays | Explain the gap between median and mean. Buses reach five minutes in 1.85% of observations, rail in 1.05%, trams in 0.64%. Explain why a small p-value and a small association can coexist. Kruskal–Wallis also found differences in ranks by mode and hub. |
| 07:20–08:35 | 8 · Rainfall | Use one sensor reading shared by ten departures as an example of repeated data. Explain the 1,883 groups, the near-zero pooled correlation and the weak positive association after subtracting city means. A wet/dry p-value of 0.715 leaves the difference uncertain. |
| 08:35–10:00 | 9 · Model selection | Explain why dates stay together. Compare linear regression, random forest, gradient boosting and the global median across three expanding windows. Explain MAE in minutes. Introduce the grouped median as a stronger comparison. Hand over with “How much error did the more complex model actually save on later dates?” |

## 10:00–15:00 · Dejan Rajkovic

| Time | Show | Speaking cues |
|---|---|---|
| 10:00–11:45 | 10 · Errors, then §7 | Explain 0.5757 minutes as about 34.5 seconds of average absolute error. The gain over the grouped median is only 0.45 seconds. The negative R² shows sensitivity to large misses. Show the two printed MAE savings in §7 for 20 seconds. Explain the matched forest comparison. Weather raised MAE by 1.77 seconds. Its 95% paired interval is about +0.40 to +3.09 seconds, based on 2,000 resamples of just 16 dates. |
| 11:45–12:35 | 11 · Clusters | Why standardise inputs? Explain silhouette and the overlap visible in the PCA projection. The windier cluster also has higher delay. Including delay in the clustering prevents an independent test of wind effects. |
| 12:35–13:50 | 12 · AI reflection | Discuss how ChatGPT and Codex helped with code, output checks and slides. Explain the incorrect stop reference, the five lost timestamps, why passing tests missed them and how row totals and new tests exposed the issue. Mention your own experience honestly. |
| 13:50–15:00 | 13 · Answer | Return to the passenger. A hub, mode and time give context for a typical estimate. The grouped median comes close to the best MAE. Reliable disruption alerts need observed trip outcomes, more coverage and verified weather availability. End on the takeaway. |

## Delivery check

- Export the screen recording with narration as **video_recording_group_34.mp4**. Check the final duration, sound, captions if used, and the Moodle file-size limit.
- Submit **presentation_group_34.pdf**, **materials_group_34.zip** and the MP4 once per group. The PDF includes the appendix, screenshots, source excerpts and repository URL.
- **results_group_34.zip** is the separate hand-off for your teammate. Its contents are already inside the materials archive.
- Avoid refreshing the data before recording. The PDF, notebook and archive refer to the 17 December 2026 snapshot. The submitted ZIP contains the full run including databases and fitted models.
