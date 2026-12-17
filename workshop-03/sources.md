# Sources

Credential check (December 16, 2026): `pulls/check_key.py` found no exact CENSUS_API_KEY matches in tracked or non-ignored untracked files, staged contents, or full commit history reachable through all refs and reflogs; Git still ignores `.env`.

## Think first

Fill in each blank yourself, in plain words, before you look at the
request. Your agent leaves this section alone.

Section 2, the Census API. The request must name:

- the dataset and year: American Community Survey (ACS), 5-year estimates, most recent available year.
- the fields: Total population and median household income.
- the places: 	All 58 counties in California.
- who is asking: Census API key identifies the requester.

Section 3, the USAFacts connector. You expect the request to name:

- the source: Bureau of Labor Statistics (BLS).
- the places: California and the United States.
- the years: Last 24 months (approximately 2024–2026).

## Template

Leave this template as it is. Each source note is a copy of it, added
under "Source notes".

1. Which method did the pull use?
2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?
3. Why did this method fit this data?
4. Did the rows pass through your agent on the way to the file?
5. What did you compare to check the data, and what were the two
   values?

## Source notes

### Census API — California counties

1. Which method did the pull use?

   The Census Data API, called from the Python script
   [census_counties.py](pulls/census_counties.py) using the `.venv` virtual environment.

2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?

   Source: U.S. Census Bureau, 2020–2024 American Community Survey (ACS)
   5-year Detailed Tables (API year: 2024). Dataset URL:
   https://api.census.gov/data/2024/acs/acs5

   Source note date: December 16, 2026. The local CSV's last-modified date
   is also December 16, 2026; this is file metadata, not an independently
   recorded request timestamp.

   The request selects county name (`NAME`), total population (`B01003_001E`),
   and median household income (`B19013_001E`) for every county in California
   (`for=county:*&in=state:06`). Exact request with the credential redacted:

   ```text
   https://api.census.gov/data/2024/acs/acs5?get=NAME,B01003_001E,B19013_001E&for=county:*&in=state:06&key=KEY
   ```

   `KEY` is a placeholder. To repeat the pull from the repository root,
   run the following command; the script loads the credential internally:

   ```powershell
   & .\.venv\Scripts\python.exe .\workshop-03\pulls\census_counties.py
   ```

   Output: [census_counties.csv](data/census_counties.csv), including a `year` column.

3. Why did this method fit this data?
Direct access to structured Census data through Python.
4. Did the rows pass through your agent on the way to the file?
No. The manually run Python script saved the data directly to the CSV.
5. What did you compare to check the data, and what were the two values?
Los Angeles County's 2024 median household income: CSV $90,112; Census website $90,112. Exact match.

### USAFacts connector - BLS unemployment rates

1. Which method did the pull use?

   The USAFacts connector, using only its Bureau of Labor Statistics (BLS)
   source (`source_id: bls`) and `getSeriesData` tool.

2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?

   Publisher (as returned by the connector): U.S. Bureau of Labor Statistics.
   Source: monthly, seasonally adjusted unemployment rates from Local Area
   Unemployment Statistics for California (`LASST060000000000003`) and
   Labor Force Statistics from the Current Population Survey for the
   United States (`LNS14000000`).

   Public URL returned by the connector:
   [BLS series results](https://data.bls.gov/pdq/SurveyOutputServlet?series_id=LASST060000000000003&series_id=LNS14000000&years_option=specific_years&from_year=2024&to_year=2026).
   Connector citation access date: `2026-12-17`. Publication and ingestion
   dates were both returned as `null`.

   Exact USAFacts `call_source_tool` request:

   ```json
   {
     "source_id": "bls",
     "tool_name": "getSeriesData",
     "arguments": {
       "seriesid": ["LASST060000000000003", "LNS14000000"],
       "startyear": "2024",
       "endyear": "2026",
       "catalog": true,
       "annualaverage": false
     }
   }
   ```

   To reproduce the saved window, retain monthly observations from December
   2024 through November 2026 inclusive (the last 24 completed calendar
   months at the time of this request). Preserve returned values and
   footnotes without filling gaps. Output:
   [usafacts_unemployment.csv](data/usafacts_unemployment.csv).

   Connector disclaimer: This product uses the Bureau of Labor Statistics
   (BLS) Data API but is not endorsed or certified by BLS. BLS.gov cannot
   vouch for the data or analyses derived from these data after the data
   have been retrieved from BLS.gov.

3. Why did this method fit this data?
USAFacts provides direct access to BLS unemployment data.
4. Did the rows pass through your agent on the way to the file?
Yes. Codex received the data through the connector and saved it to the CSV.
5. What did you compare to check the data, and what were the two
   values?
All 22 available California rates matched. December 2024 was 5.4% in both sources. October 2025 was missing due to a lapse in government funding, and November 2026 was not available.

### Firecrawl scrape - largest public companies

1. Which method did the pull use?

   Firecrawl's `mcp__firecrawl__firecrawl_scrape` tool, requesting HTML.
   The tool reported `creditsUsed: 1`.

2. What is the source, its URL, the date, and the exact request that
   would repeat the pull?

   Source: Wikipedia, "List of largest companies in the United States by
   revenue," first table: "List of the largest public / publicly traded
   companies." The section describes the 2025 ranking, mostly for fiscal
   year 2024, according to the Fortune 500 list.

   URL: https://en.wikipedia.org/wiki/List_of_largest_companies_in_the_United_States_by_revenue

   Source note date: December 16, 2026. Firecrawl returned cached content
   (`cacheState: hit`) with `cachedAt: 2026-12-16T18:37:58.941Z`.
   This is the cache timestamp, not a confirmed live-fetch timestamp.

   Exact arguments used for `mcp__firecrawl__firecrawl_scrape`:

   ```json
   {
     "url": "https://en.wikipedia.org/wiki/List_of_largest_companies_in_the_United_States_by_revenue",
     "formats": ["html"],
     "onlyMainContent": true,
     "domainTools": false,
     "objective": "Save the largest public companies table as CSV preserving the page values."
   }
   ```

   Saved HTML: [largest_companies_firecrawl.html](data/largest_companies_firecrawl.html).
   Conversion script: [largest_companies.py](pulls/largest_companies.py).
   Output: [largest_companies.csv](data/largest_companies.csv).
   To regenerate the CSV from the saved HTML, run from the repository root:

   ```powershell
   & .\.venv\Scripts\python.exe .\workshop-03\pulls\largest_companies.py
   ```

   The script extracts the first table, keeps values as text, collapses HTML
   layout whitespace, and retains image alternative text for growth direction.
   A new scrape may return a changed page; the saved HTML preserves this pull.

3. Why did this method fit this data?
Firecrawl can extract the table directly from Wikipedia without manually copying the data.
4. Did the rows pass through your agent on the way to the file?
The scraped HTML was saved, and a Python script converted it into a CSV without Codex retyping the rows.
5. What did you compare to check the data, and what were the two
   values?
Apple's 2024 revenue was $391,035 million in both the CSV and Apple's 2026 Form 10-K.
## A source I checked

I need healthcare facility locations to help CVS choose its next clinic location. I found hospital data on Data.gov, but I would use the D.C. Primary Care Facility CSV because it is more relevant. One limitation is that the data may be outdated.
## Which method first
For CVS, I would collect data on existing healthcare facilities in Washington, D.C., to help identify potential locations for a new clinic. I would use the D.C. Primary Care Facility dataset because it provides information about existing primary care centers. My first method would be downloading the CSV file directly because the data is already organized and does not require web scraping. This method would save time and reduce errors from manually copying information. To verify the data, I would compare clinic names and addresses with official websites and check when the dataset was last updated. One limitation is that the dataset may be outdated and may not include newer clinics. I would also consider population size and healthcare demand before making a final decision. Private patient records, personal information, and API keys should not be shared with an AI agent because they contain sensitive or confidential information that needs protection.
