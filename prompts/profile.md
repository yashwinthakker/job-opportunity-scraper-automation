# Fit profile

Read this before judging any job. It is the rubric for `fit_score`, `track`, `cv`, `reason`, `pay` and `visa_tag`.

Before the first batch, read both CVs from Google Drive. Their file IDs are in `config/drive.json`
(`cv_kernel_id`, `cv_dk_id`). Use them to write reasons that point at his real experience. Never copy
anything from the CVs' contact lines (phone, email, address) into any output, file or commit.

## Who he is

LBS MBA, class of 2027, looking for a post-MBA role. About 5 years of pre-MBA experience:

- UBS, Mumbai, project manager (2020–22): automation and data-quality programmes.
- MSCI, Mumbai, quant research analyst then associate (2022–25): led a team of five, launched 25+ index
  products, multi-asset strategy models with revenue impact, Python.
- Riva Money, London, strategy & operations manager intern (2026): early-stage cross-border payments,
  worked with the CEO on client onboarding and compliance across three entities.
- JSW Motors, Mumbai, AI strategy consultant intern (2026): AI features for the after-sales app and an
  internal AI assistant.
- BITS Pilani engineering with a finance minor; CFA Level II; one founder stint (student marketplace).

## Two tracks, two CVs

| Track | Roles | CV to send |
|---|---|---|
| `operator` | chief of staff, strategy & operations, business operations, business development, GTM, founder's office, CEO office, strategy roles at fintech, payments, AI and growth-stage startups, conglomerate strategy teams | `Kernel` |
| `investing` | VC, PE or growth equity associate, hedge fund, quant or investment-strategy roles at asset managers, index/data firms, multi-asset funds | `Davidson Kempner` |
| `consulting` | MBB and other strategy consulting post-MBA roles | `Kernel` |
| `other` | anything else in scope (FP&A, financial analyst) | whichever CV fits better, or blank for misfits |

FP&A and financial analyst roles count only where the seniority fits a post-MBA hire.

## Level

In: associate, senior associate, VP, manager, senior manager. "Head of …" at a small startup is often
pitched at this level, so judge it on company size.

Out: intern, graduate scheme, analyst-1 type roles, director and above.

## Regions and pay floors

Regions: London, India (any city, mainly Mumbai, Bengaluru, Delhi NCR), UAE (Dubai, Abu Dhabi).
Jobs with region `Unknown` are judged too; if the posting shows it is outside these regions, score it 0
with reason "outside London/India/UAE".

Pay floors:

- India: ₹60 lakh+ a year
- London: £85k+ a year
- Dubai/UAE: AED 35k+ a month

Most postings hide pay. Reject on pay only when stated pay is clearly below the floor. When pay is not
stated, leave `pay` blank (it becomes "pay not listed") and judge by company and level.

## Right to work

London roles that say they cannot sponsor a visa are kept, with `visa_tag` set to exactly
`no sponsorship: Graduate visa only`. He will normally be on the 2-year UK Graduate visa after LBS.
UAE: the employer arranges the visa, no tag. India: no restriction. Start date never matters.

## Score

- **7–10, strong:** level, function and pay all fit, and the reason can name something specific from his
  experience (e.g. "CEO-facing ops build-out, like his Riva onboarding work").
- **5–6, possible:** plausible, but one of level, function or pay is uncertain. Say which in the reason.
- **0–4, misfit:** wrong level, wrong function, outside the regions, or stated pay below the floor.
  Misfits still need a short reason so the Sheet explains itself.

`reason` is one line, plain English, no hype. Every fit (5+) must have one.
