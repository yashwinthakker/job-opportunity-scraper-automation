# Job Scan — design

Date: 2026-12-21
Status: draft, all open questions answered, awaiting approval

## Intent

Yashwin is an LBS MBA (class of 2027) looking for a post-MBA role in London, India or Dubai.
Today the search is manual: LinkedIn, job boards, company career pages and the deal news that
signals hiring (FT, Sifted, PitchBook). The goal is to have that done once a day, so that
every morning he gets one ranked digest of roles worth applying to, each
with a reason it fits and which of his two CVs to send, plus a short "worth watching" list of
firms that just raised money or are expanding.

Success: he opens the digest, trusts it, and applies straight from it. He stops trawling the
sources himself.

## Candidate profile (what "fits" means)

- Background: BITS Pilani mechanical engineering with a minor in finance; UBS project manager
  (2020–22); MSCI quant research analyst then associate (2022–25), team lead, product launches
  with revenue impact; 2026 internships at Riva Money (strategy & ops, early-stage London fintech)
  and JSW Motors (AI strategy, Mumbai). CFA Level II. Python, SQL, AI agents. One founder stint.
  About 5 years pre-MBA experience.
- Two tracks, one CV each:
  - **Operator track — "Kernel CV"**: chief of staff, strategy & operations, business
    operations, business development, GTM, founder's office / CEO office, strategy roles at
    fintech, payments, AI, growth-stage startups and conglomerate strategy teams.
  - **Investing track — "Davidson Kempner CV"**: VC / PE / growth equity associate, hedge fund,
    quant or investment-strategy roles at asset managers, index/data firms, multi-asset funds.
- Also in scope: FP&A and financial analyst roles, only where the seniority fits a post-MBA hire;
  MBB and other strategy consulting post-MBA roles.
- Level: associate, senior associate, VP, manager, senior manager. Drop intern, graduate scheme,
  analyst-1 type roles and director-and-above. Exception: "Head of …" at small startups, which is
  often pitched at this level.
- Pay floors (all-in base where stated):
  - India: ₹60 lakh+ a year
  - London: £85k+ a year
  - Dubai/UAE: AED 35k+ a month (proposed by Claude as roughly the London floor after tax; he
    did not object)
  - Most postings hide pay. Reject only when stated pay is clearly below the floor. Otherwise
    judge by company and level and mark the job "pay not listed".
- Right to work: London roles that say "no sponsorship" are kept and tagged
  "no sponsorship: Graduate visa only" (he will normally be on the 2-year UK Graduate visa after
  LBS). Dubai/UAE: employer arranges the visa, no filter. India: no restriction assumed.
- Start date: keep everything. Do not filter out roles that want someone immediately.
- Geography: London (UK), India (any city, mainly Mumbai, Bengaluru, Delhi NCR), Dubai and the
  UAE (Abu Dhabi included).
- Both CVs are the source of truth for fit. They live in his Google Drive, not the repo (the repo
  is public and the CVs carry his phone number and email); the run reads them through the Google
  Drive connector.

## Goals

1. One run a day, at 08:00 Europe/London time (his decision; originally 08:00 and 20:00).
2. Each run covers: company career pages from his list; job and news alert emails in his Gmail;
   free news feeds.
3. Every new job in London, India or Dubai/UAE is judged against the profile above and gets:
   fit score, track and CV to send, one-line reason, pay if listed, location, source, apply link.
   Jobs outside those three regions are dropped; nothing else is.
4. One digest email per run listing **every** job that fits, with no cap, ranked by fit score.
5. **Every** new job in the three regions, fits and misfits alike, appended to a Google Sheet he
   can filter and track applications in (decided by him: "all jobs").
6. **Every** active company checked on **every** run, browser-only sites included (decided by
   him).
7. Never show the same job twice, across runs and across sources (the same role seen on LinkedIn
   alert and on the career page is one job).
8. He controls what is scanned by editing the Google Sheet, not by asking Claude.

## Non-goals

- Applying, filling forms, messaging recruiters, or tailoring CVs. (Could come later; not now.)
- Logging in anywhere as him: no LinkedIn, FT, Sifted, PitchBook or LBS 12twenty sign-in.
  12twenty sits behind LBS single sign-on, likely with two-factor approval, which an unattended
  run cannot complete, and school career portals usually restrict automated access. LinkedIn bans
  scraped accounts; FT and Sifted flag unusual logins; PitchBook (likely via LBS) forbids automated
  access and abuse could suspend the school's account. Their content reaches the scan only through
  the alert emails and newsletters he subscribes to.
- Scraping LinkedIn, Indeed or other job boards directly. Their alert emails are the channel.
- A dashboard or web app. Email + Sheet is the interface.

## Anti-goals (would make this a failure even if it technically runs)

- Silent failure: a source breaks and the digest looks normal. Every digest ends with a source
  health line (what was checked, what failed), and a run that fails outright must still email him
  that it failed.
- A digest he can't scan: no cap (his decision), so the digest must stay skimmable: ranked by fit,
  grouped into strong fits (full entry) and possible fits (one line each), with counts in the
  subject line.
- Repeats: the same job showing up again.
- Junior or low-pay noise dominating the digest. Misfits go to the Sheet only, never the digest.

## Approaches considered

- **A. Scheduled Claude run in the cloud (chosen).** A scheduled task starts a fresh Claude Code
  cloud session at each run time. A Python script does the mechanical work (fetch career pages
  and feeds, normalise, dedupe against history); Claude does the judgement (fit, level, pay, track)
  and writes the digest. Trade-off: uses Claude plan usage each run (kept small because only new
  items reach Claude); needs a repo and a dedicated cloud environment.
- **B. Plain script on GitHub Actions.** Free and dependable, but keyword matching can't judge
  seniority or fit ("Chief of Staff" at a 10-person startup vs a bank), and Gmail access would need
  his own OAuth setup. Rejected because judging fit is the hard part.
- **C. Zapier workflow.** Easy to see and edit, fine for email and RSS, weak at career pages, and
  two runs a day would exhaust Zapier task allowances. Rejected.

He picked A.

## How it works (decided)

### Pieces

1. **GitHub repo `yashwinthakker/job-opportunity-scraper-automation`** (public, his choice).
   Holds the fetch script, the profile/prompt the run follows, run state (seen jobs), and this
   design. Never the CVs, contact details or anything secret.
2. **Google Sheet "Job Scan"** (created by Claude through the Google Drive connector so it can
   be read reliably). Tabs:
   - `Companies`: name, careers URL, track (operator / investing / both), geography, priority,
     active (Y/N). Seeded by Claude with an initial list he prunes.
   - `Roles & keywords`: titles and keywords to look for; one row each.
   - `Never show me`: companies, titles or keywords to exclude.
   - `Jobs found`: one row per kept job (date found, company, title, location, track, CV, fit
     score, reason, pay, source, link, status). He edits `status` (applied / skip / interviewing).
3. **Cloud environment `job-scan`** (personal), separate from his Default environment, with
   **open (unrestricted) network access**, decided by him: career sites span hundreds of
   hostnames, more than the 20 exact hosts an approval card allows, and the environment holds no
   secrets. He switches it on in Settings. It also has a setup script that installs Python dependencies and the
   agent-browser CLI (pointing it at the preinstalled Chromium), and the repo attached.
4. **Scheduled task** firing daily at 08:00 Europe/London, starting a fresh session each time
   in the `job-scan` environment, with the Zapier and Google Drive connectors granted.

### One run

1. Read the Sheet (config tabs + existing `Jobs found` rows, including his status edits).
2. Fetch career pages for every active company:
   - Prefer the company's applicant-tracking-system feed when it has one (Greenhouse, Lever,
     Ashby, SmartRecruiters, Workday, etc.): structured JSON, reliable.
   - Fall back to agent-browser for custom career sites (e.g. McKinsey, BCG, Bain, large PE firms).
3. Read Gmail messages received since the last run from: LinkedIn job alerts, other job-board
   alerts (Indeed, eFinancialCareers, iimjobs, Bayt, GulfTalent, Naukrigulf, Welcome to the Jungle,
   Wellfound, Jack & Jill), and news (myFT digest, FT Due Diligence, Sifted newsletters, PitchBook
   saved-search alerts), and LBS Career Centre (12twenty) job-posting notification emails,
   forwarded from his LBS mailbox to Gmail if 12twenty can only send to the LBS address.
4. Read free news feeds for regions the newsletters don't cover (e.g. Entrackr, Inc42 for India;
   MAGNiTT/Wamda/Zawya for the Gulf) — exact list left to the builder.
5. Normalise every job to one shape; drop jobs already seen (repo state) or already in the Sheet.
6. Claude judges and annotates each new job in the three regions; fits go to the digest, every job
   goes to the Sheet.
7. Claude picks "worth watching" items from news: firms in his geographies that raised money,
   opened an office, hired a senior leader, or closed a fund.
8. Finish with the digest as the run's summary (delivered by the scheduled task's email
   notification); append all new jobs to `Jobs found`; commit updated
   state to the repo.

### Digest email

Subject: `Job scan — Mon 21 Dec, 08:00 — 7 strong, 18 possible (142 new jobs logged)`

```
STRONG FITS (full entry each, all of them)
1. Chief of Staff to CEO — Riva-like fintech, London — £95k
   Operator track · send Kernel CV · fit 9/10
   Why: early-stage payments, CEO-facing, ops + compliance build-out like your Riva work
   Apply: <link>          (source: company careers page)
...
POSSIBLE FITS (one line each, all of them)
- Associate, Growth Equity — X Capital, Mumbai — pay not listed — <link>
WORTH WATCHING
- Y raised $40M Series B (London, payments) — FT Due Diligence
SOURCES: 84 companies checked, 3 failed (Bain: page changed; …); 12 alert emails read.
```

### Who connects what (his one-time setup)

- GitHub repo: done (`yashwinthakker/job-opportunity-scraper-automation`, public).
- Connect Gmail and Google Sheets in Zapier (one click each, links provided).
- Approve the new cloud environment and its network access (approval card).
- Set up alerts to his Gmail (checklist provided): LinkedIn job alerts for each title × geography,
  eFinancialCareers, iimjobs, Bayt/GulfTalent, Indeed; myFT topics + daily digest, FT Due Diligence,
  Sifted newsletters, PitchBook saved-search alerts, 12twenty job-posting notifications (plus an
  Outlook rule forwarding them from his LBS mailbox to Gmail if needed).
- Prune the seeded company list in the Sheet.

## Calls made by Claude (he can override)

- Run times in Europe/London, so they follow UK daylight saving.
- Digest goes by email to his own Gmail; the Sheet is the tracker.
- Dubai pay floor AED 35k/month.
- Job history kept in the repo (free, reliable) as well as the Sheet, so dedupe doesn't depend on
  Zapier calls succeeding.
- Usage budget: the scheduled task runs on a mid-size model (Sonnet), not the largest one.
  Every company is checked every run (his decision), which costs noticeably more plan usage on
  browser-only sites. To keep that down: the script, not Claude, drives the browser where it can,
  and Claude only sees jobs the script has not seen before, in batches. If his plan runs short,
  the first lever is rotating browser-only sites across days; that is his call, not the builder's.
- Gmail route: if a native Gmail connector is available on claude.ai, prefer it (proper search,
  no Zapier task cost); otherwise Zapier Gmail, reading alerts with one search per sender group.
- Zapier budget (he is on Zapier Free: 100 tasks/month; each Zapier call costs one task from
  2027-01-05): with one run a day (~30 runs/month), up to 2 Gmail
  reads and 1 multi-row Sheet append per run, ~90/month in total. The digest is delivered by the
  scheduled task's built-in email notification, not by Zapier. If he later upgrades Zapier, the
  digest can be sent from his Gmail.

## Constraints

- The cloud container is wiped between runs: everything needed must come from the repo, the
  environment's setup script, or the connectors.
- The Google Drive connector can read Sheets and create files but cannot edit cell contents, so
  writing rows goes through Zapier Google Sheets.
- Zapier counts actions against his plan's task allowance; aim for a handful of Zapier actions per
  run (see the Zapier budget call above).
- No CV contact details or other personal data go to any service other than his own GitHub, Gmail
  and Google Drive.

## Left to the builder

- Script structure, language details, ATS detection per company, Workday/agent-browser handling.
- The exact JSON shape of a normalised job and of the state file.
- Dedupe key (e.g. normalised company + title + city, plus ATS job id where present).
- Fit-scoring rubric details within the profile above.
- The seeded company list (roughly 80–120 firms across the two tracks and three geographies,
  MBB included), which he then prunes.
- Which free news feeds to use.
- How the scheduled prompt is worded and how a failed run still emails him.
