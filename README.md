# FirmMatch

FirmMatch takes a messy list of Indian company names and finds the official record for each one.

## The problem

The same company gets typed many ways: `icici bank ltd`, `ICICI Bank Limited.`, `M/s ICICI Bank`.
That makes lists hard to merge, count or check. FirmMatch compares each name with official
records from [GLEIF](https://www.gleif.org/), the body behind the Legal Entity Identifier (LEI),
and returns the official name, address, status and a match score.

When it isn't sure, it says `needs_review` and lists the closest candidates instead of guessing.

## How it works

```mermaid
flowchart LR
    G[GLEIF public API] -->|extract| R[raw records]
    R -->|clean and validate| C[clean records]
    R -->|fails a check| X[rejects with reasons]
    C -->|upsert by LEI| M[(MongoDB)]
    U[CSV of messy names] --> A[POST /match]
    M --> A
    A --> O[matched / needs_review / no_match]
```

1. **Extract** (`extract.py`): downloads 10,000 companies, with timeouts and retries.
2. **Transform** (`names.py`, `models.py`, `transform.py`): puts names in one standard form and checks every
   record, including the LEI's check digits. Rejects are saved with a reason.
3. **Load** (`load.py`): one document per LEI, enforced by a unique index, so re-runs add no duplicates.
4. **Match** (`match.py`, `api.py`): scores names from 0 to 100, ignoring word order.
   - 90 or more is `matched`, 70 to 90 is `needs_review`, and below 70 is `no_match`.
   - A high score still goes to review if two companies fit or the numbers in the names differ.
   - Repeated names are merged into one result.

## How to run

You need Docker. Everything else runs inside it.

```
git clone https://github.com/K-Arora-10/firmmatch
cd firmmatch
docker compose up -d --build
docker compose run --rm api python -m firmmatch.pipeline
```

The last command downloads and loads the companies. Then open http://localhost:8000/docs and upload
a CSV to `/match`, or use the command line (on Windows PowerShell, type `curl.exe`):

```
curl -F "file=@samples/names.csv" http://localhost:8000/match
```

The CSV needs a column called `company_name`, `company` or `name`.

Run the tests, or the accuracy check:

```
docker compose run --rm api python -m pytest
docker compose run --rm api python -m firmmatch.evaluate
```

### Daily refresh with Airflow (optional)

```
docker compose --profile airflow up -d --build
```

This runs extract, transform and load once a day (midnight UTC) while the container is running, plus
once shortly after you first start it. Watch it at http://localhost:8080. The workflow is in
[`dags/firmmatch_daily.py`](dags/firmmatch_daily.py).

## Sample input and output

[`samples/names.csv`](samples/names.csv):

```
company_name
icici bank ltd
ICICI Bank Limited.
Bharat Petrolium Corp Ltd
Anand Exports
Sharma Rocket Bakery
```

What came back (the API returns JSON, shown here as a table):

| Input | Result | Score | Official name | Status | Address |
|---|---|---|---|---|---|
| icici bank ltd, ICICI Bank Limited. | matched | 100 | ICICI BANK LIMITED | ACTIVE | ICICI Bank Tower, Near Chakli Circle, Old Padra Road, Vadodara |
| Bharat Petrolium Corp Ltd | matched | 96.4 | BHARAT PETROLEUM CORPORATION LIMITED | ACTIVE | Bharat Bhawan, Ballard Estate, Mumbai |
| Anand Exports | needs_review | 100 | two companies have this exact name (Surat and Agra) | | |
| Sharma Rocket Bakery | no_match | | | | |

## Results

From my runs on 28 December 2026.

| Pipeline | |
|---|---|
| Records downloaded | 10,000 in 49 seconds |
| Kept / rejected | 9,992 / 8 (GLEIF gives their status as "NULL") |
| Added on first load / second load | 9,992 / 0 |
| Scheduled Airflow run, start to finish | 78 seconds, 0 duplicates added |

Accuracy on the 50 names in [`labels/names.csv`](labels/names.csv):

| | 36 names in the data | 14 names not in the data |
|---|---|---|
| Handled correctly without help | 26 | 7 |
| Sent to review | 10 | 7 |
| Wrong | 0 | 0 |

So **33 of 50 were fully automatic and correct**, 17 needed a person, and all 26 automatic matches were right.

**About the labels:** the companies were picked at random. Claude (an AI assistant) wrote the messy
spellings and suggested the answers, and I checked all 50 before the matcher ran on them. Nothing
was tuned afterwards. Fifty names is a small test, so treat these numbers as a rough guide.

## Known limits

- It knows 10,000 of the 319,083 Indian companies GLEIF lists: the ones registered earliest
  (2012 to August 2018). Many real companies will come back as `no_match`.
- Words split differently score low, such as `jyoti cot spin` for `JYOTI COTSPIN`. In 4 of the 10 reviews
  of known companies, the right one was not among the candidates shown.
- The API has no login, so it only listens on your own computer.

Built with help from Claude Code. Company data comes from GLEIF.
