# NorthStar Expediting Agent: submission

A procurement expediting assistant for NorthStar. It brings orders, schedules and supplier updates together, finds the orders that will land late, and drafts a message that a person approves. All data is mocked.

## Read in this order

| # | File | What it is | Time |
|---|---|---|---|
| 1 | `01-executive-summary.pdf` | Executive summary: the problem, one real example, value and cost, risks, the production plan (4 pages) | 5 min |
| 2 | `02-stop-rules-and-assumptions.pdf` | The three numbers that would make us stop, and the three assumptions it rests on | 2 min |
| 3 | `03-design-review.pdf` | Technical design: decisions, pipeline, evaluation, results, failure cases, path to production | 8 min |
| 4 | `04-story-page.html` | The same three parts as one interactive page (open in a browser) | |
| 5 | `05-app-screenshots/` | The five app screens, in case the live app is unavailable | |
| 6 | Demo video | 5 to 10 minute walkthrough of the working prototype | |

## Links

- Working app: https://northstar-expediting.vercel.app
- Code: https://github.com/hamzafer/northstar-expediting (start with `README.md`)

## Key numbers

- 43 of 44 late orders caught on a 100-email held-out test set, against 12 for the best rule without AI.
- About $0.004 to read an email.
- In the mock project: 7 of 33 orders need the expediter, holding $4.4M of equipment.
