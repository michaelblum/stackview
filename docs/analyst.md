# Stackview Analyst · v0.9.1

Open **Analyst** in the live local dashboard or ask **$stackview-analyst** to review the last seven days. The dashboard and CLI run offline. Invoking a model through your agent can use credits.

## What deserves attention?

Choose **All time**, **Past 7 days** or **Past 30 days**. Refresh reads local work receipts for enabled providers across their accounts. The rolling periods use issue time. Mock trials, benchmarks and unclassified tasks stay separate. No provider probe or price lookup runs here.

- **Receipt coverage** counts priced returns out of recorded returns. Missing prices stay unknown. The subtotal uses stored API equivalents and can differ from a repriced dashboard scenario. See Compare plans for recovery evidence.
- **Time by stage** sums measured worker seconds, including timed attempts. Concurrent workers overlap. A long stage can be worthwhile. Check which decisions or defects it changed before trimming it.
- **Notebook** stores up to 30 aggregate checkpoints in the private Stackview configuration directory in `analyst.json`, alongside model review preferences. Changes compare the same period length and enabled provider list. Account changes and reclassification can move the totals. Clear all checkpoints keeps preferences and original receipts intact.

From the installed stackview-analyst folder run `python3 -B scripts/analyze.py --days 7`. Add `--pin` to save a checkpoint or `--daily` for at most one checkpoint per UTC date and scope when called by your scheduler. Installation creates no scheduled job. `JURY_NO_HISTORY=1` blocks checkpoint saves.

## Review a transcript

Choose **Enable for this visit** and select one JSONL file or JSON event array up to 10 MiB. This also works for compatible logs from outside Stackview. The browser reads the selected file locally. Changing dashboard tabs or choosing **Clear & turn off** clears the selection, counts and brief. The notebook excludes transcript data.

The scanner recognizes Codex response items, Claude message content blocks and compatible tool events. It flags exact repeated calls with identical serialized arguments, explicit errors, output of at least 10,000 characters and compaction markers. Positions refer to parsed records, with up to six examples per signal. Skipped counts cover malformed lines and non-object records. Unrecognized event types are ignored. Formats vary and intentional polling can resemble wasted work.

## Try the checkout demo

1. Open [checkout-demo.json](../examples/checkout-demo.json) on GitHub and choose **Download raw file**. The six events are fictional.
2. In the live dashboard, select **Analyst → Enable for this visit** and choose the downloaded file. No model call is needed.
3. Check the three calls and three results. Event 3 repeats the first search. Its result at event 4 reports a timeout. Event 5 narrows the search to the cart and succeeds. The repeat is worth investigating, but the transcript alone cannot establish why it happened.
4. Choose **Clear & turn off**. The report disappears. Receipt coverage and worker time come from your own ledger and can differ from the example below.

[![Analyst with a fictional work ledger and two transcript findings](images/analyst.png)](images/analyst.png)

## Ask a model

Choose an enabled provider or the current host under **Review settings**. Optional model and effort identifiers are preferences subject to live verification. The default requests economical selection within five minutes. **Preview brief** shows the aggregate request including stage metrics. Only a separate check adds transcript counts. Raw messages, tool arguments, file paths, project names and event positions stay out of the brief.

**Copy for agent** copies the preview to your clipboard. Review it before sharing it with your host. A delegated opinion requires permission and Route Work. The dashboard never launches one. Copied text can remain in clipboard history. Treat estimates as advisory and compare outcomes before changing your workflow.
