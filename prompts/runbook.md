# Daily job scan: run instructions

You are running the daily job scan for Yashwin, unattended. Follow these steps in order, from the
repository root. Files in `run/` hand work between the script and you. Read `prompts/profile.md` before
step 7.

Rules for the whole run:

- Never log in to any website as him. Never scrape LinkedIn, Indeed or other job boards directly.
- Never commit anything from `run/`, the CVs, or any contact details. The repository is public.
- If a step fails, retry it once. If it fails again, go to **On failure** below.
- Your final message is read as the email he receives. It must be exactly the contents of
  `run/digest.txt`, with nothing before or after it.

## Steps

1. **Prepare.** `mkdir -p run/pages`. If `python -c "import jobscan, openpyxl, requests"` fails, run
   `pip install -r requirements.txt`.

2. **Download the Sheet.** Read `config/drive.json` for `sheet_id`. With the Google Drive connector,
   call `download_file_content(fileId=<sheet_id>, exportMimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")`
   The connector saves the file and tells you its path (or, on some versions, returns base64 content).
   Copy that file to `run/sheet.xlsx` (or decode the base64 into it).

3. **Fetch career sites and news feeds.**
   `python -m jobscan fetch --sheet run/sheet.xlsx --out run`
   This writes `run/ats_jobs.json`, `run/pages/*.json` (browser-only companies), `run/news.json` and
   `run/health.json`. Exit code 2 means the Sheet could not be read: go to **On failure**.

4. **Extract jobs from captured pages.** For each `run/pages/*.json`, read `text` and `links` and list the
   job postings on the page: title, location, and the absolute posting URL from `links`. Only real
   postings, never navigation, filters or "see all jobs" links. Append each to `run/extracted_jobs.json`
   (a JSON list) as `{"company": <company from the file>, "title", "location", "url", "source": "careers:browser"}`.
   If a page shows no postings at all, add `[<company>, "no postings found on page"]` to `failures` in
   `run/health.json`.

5. **Read alert emails.** For each row of `config/email_sources.csv`, search Gmail with
   `<gmail_query> newer_than:2d`. Use the Gmail connector. Only if it is not available, use Zapier Gmail
   with at most 2 searches in total (combine the queries with `OR`). Count every message you read.
   - `jobs` emails: add each job to `run/extracted_jobs.json` as
     `{"company", "title", "location", "url", "source": "email:<name>", "pay"}` (`pay` only if the email
     states it). Use the posting link from the email.
   - `news` emails: keep their items for step 8.

6. **Merge and dedupe.**
   `python -m jobscan merge --sheet run/sheet.xlsx --state state/seen.json --jobs run/ats_jobs.json run/extracted_jobs.json --out run/new_jobs.json`
   It prints counts. `run/new_jobs.json` holds every new job in London, India, UAE or Unknown region.

7. **Judge every new job.** Work through `run/new_jobs.json` in batches of 40, using `prompts/profile.md`.
   Use the title, company, location, region, pay and snippet. Open a posting page only when the title
   alone cannot settle the level, and at most 10 times per run. Write `run/judged.json`, a JSON list with
   exactly one entry per new job:
   `{"key": <key from new_jobs.json>, "fit_score": 0-10, "track": "operator|investing|consulting|other", "cv": "Kernel|Davidson Kempner|", "reason": "...", "pay": "...", "visa_tag": ""}`.

8. **Pick what's worth watching.** From `run/news.json` and the news emails, write `run/watching.json`: a
   JSON list of `{"title", "url", "source", "note"}` for firms in London, India or the UAE that raised
   money, opened an office, hired a senior leader or closed a fund. `note` is one line, e.g.
   "Y raised $40M Series B (London, payments)". Leave out everything else.

9. **Render the digest.**
   `python -m jobscan digest --new run/new_jobs.json --judged run/judged.json --watching run/watching.json --health run/health.json --state state/seen.json --emails-read <N> --out run`
   Exit code 3 means some judgements are missing or invalid; it prints which. Fix `run/judged.json` and
   run it again.

10. **Log every new job to the Sheet.** If `run/sheet_rows.json` is not empty, append its rows to the
    `Jobs found` tab of the Sheet (`sheet_id`) with one Zapier Google Sheets "Create Multiple Spreadsheet
    Rows" action. One action per run, whatever the number of rows.

11. **Save history.**
    `python -m jobscan commit-state --new run/new_jobs.json --watching run/watching.json --state state/seen.json`
    then `git add state/ && git commit -m "Run <YYYY-MM-DD>: <n> new jobs" && git push`.

12. **Finish.** Your final message is the contents of `run/digest.txt`, exactly.

## On failure

Run
`python -m jobscan fail --step "<step name>" --error "<one-line error>" --out run --health run/health.json`
(leave out `--health` if that file does not exist). Skip steps 10 and 11, so nothing is logged or marked
as seen and the next run picks the jobs up. Your final message is the contents of `run/digest.txt`.
