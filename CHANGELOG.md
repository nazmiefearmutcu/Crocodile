# Changelog

All notable changes to the **Crocodile** project — published as **Crypcodile** through 0.1.x — will be documented in this file. This project follows [Semantic Versioning](https://semver.org/).

---

## [0.6.0] - 2026-11-29

Every market's tables can be filled now, open or closed: a derived tape where no publisher states one, real tops of book for US and European shares, and the regular session of every exchange.

### Added

- **A tape and a side where no publisher states them (`crocodile.core.tape`, `crocodile.equity.universal.live.tape`).** `bar_prints` turns a session's one-minute bars into one print per minute that traded (the minute's volume at its close, stamped with the bar's start) and infers each print's side by the tick rule on consecutive closes; `TickRule` is the same inference for a stream, and `session_range_profile` spreads a session known only by its figures over its own range, peaking at its typical price. `bar_print_records` turns derived prints into `Trade` records. The arithmetic lives in `crocodile.core.tape`, which loads no data source.
- **Cboe's own books for US and European shares (`crocodile.equity.universal.live.sources.cboe_books`).** `CboeUsLive` (`cboe_bzx`) reads the BZX symbol file and `CboeEuropeLive` (`cboe_europe`) the CXE and BXE files: each is one keyless CSV of every symbol the book traded or quoted that day, with the best bid and ask and their sizes, the last trade and the volume. They answer for Nasdaq and NYSE listings and for London, Paris, Amsterdam, Brussels, Lisbon, Xetra, SIX, Milan, Madrid, Stockholm, Copenhagen, Helsinki, Oslo, Dublin and Vienna, ahead of the last-price sources and behind an exchange's own top of book. London prices are in pence (`price_scale` 2).
- **Aquis, Malta, Barbados and Dar es Salaam.** The Aquis Stock Exchange is read from Yahoo's `.AQ` chart: one-minute bars and a last price (`src/crocodile/equity/universal/live/data/yahoo_extra.csv`). The Malta Stock Exchange's price strip (34 equities), the Barbados Stock Exchange's ticker (21 securities with their volume) and the Dar es Salaam Stock Exchange's ticker strip (31 securities) are boards (`site_borza_malta`, `site_bse_barbados`, `site_dse_tanzania`).
- **Boards that are not tables.** The site engine reads a new `html_items` format: a list of row elements selected by CSS, each field addressed by a CSS selector inside the row (or `selector@attribute`). A selector that matches nothing in a row is a missing value, never a neighbour's.
- **TradingView for Tel Aviv and Johannesburg.** The grammar maps `TASE` to XTAE and `JSE` to XJSE (`grammar_tradingview.csv`, 87 rows), so both markets have a second keyless source after Yahoo's chart, for live snapshots and daily bars. Their pages quote agorot (`ILA`) and cents (`ZAC`), the scale each market already quotes in (`quote_scale` 2); the conformance test accepts a minor-unit sample only at that scale. Probes recorded 2026-11-30 (`tests/core/markets/fixtures/tradingview_probe/israel.json`, `rsa.json`).
- **Kuwaiti fils (`KWF`).** Boursa Kuwait is quoted in fils, a thousandth of a dinar, by both publishers that cover it (Yahoo's chart meta and TradingView's scanner, measured 2026-11-30). `parse_quote_unit("KWF")` is KWD at scale 3, XKUW's `quote_scale` is 3 (a curated, measured value in `exchanges.csv`; the column accepts 0, 2 or 3), and TradingView's `KSE` code maps to XKUW, so Kuwait has a second source and its prices a currency (NBK at 873 is KWD 0.873). Accepted by the owner on 2026-11-30.
- **`ExchangeInfo.open_local`.** `exchanges.csv` gains an `open_local` column: the start of each exchange's regular session in its own zone.
- **`LiveSnapshot.last_known`.** The last price, or the previous close when nothing traded this session.
- **Provenance bases.** `minute_bar_print` is DERIVED (a minute's volume as one print, scored `min(1, 60 / interval_s)`); `session_range_profile` is SYNTHETIC (scored `min(1, bars / 390)`).

### Changed

- **Every exchange states its regular session.** The 104 rows without a library calendar used to open at local midnight and close at 23:00 when the table had no time, so a market with unknown hours looked open all night. All 172 exchanges now carry an opening and a closing time: 13 measured from Yahoo's chart answer on 2026-11-29 (`open_local:measured`), one from the exchange's own calendar and 90 compiled from published hours (`curated`, the weakest class, which a measurement replaces). 68 of the 172 exchanges have a library calendar, as before.
- **A board that states only the previous close is the chain's last resort.** `LiveFeed.poll` returns such an answer when no source of the market's chain has a last price or a book, so a market read before its open (or a listing that did not trade) still says where it last traded; `last` stays `None` and `LiveSnapshot.last_known` gives the close. `LiveSnapshot.is_empty` is unchanged, so a chain still moves on to a source with a last price.
- **51 boards.** `sites.json` holds three more boards (Malta, Barbados and Dar es Salaam).
- **Coverage re-measured** on 2026-11-30 08:40 UTC (`docs/live-coverage.md`): 134 of the 172 markets answered with a price (130 in 0.5.0), 16 with a top of book and 10 with a multi-level book; `docs/live-coverage-gaps.md` lists the 32 markets still without a source.
- **Package version 0.6.0** (`pyproject.toml` and `crocodile.__version__`; the latter still said 0.5.0 until 2026-11-30).

### Fixed

- **Hong Kong codes reached only one publisher.** `700`, `0700` and `00700` are one listing, but Yahoo's chart answers only `0700.HK` and TradingView's scanner only `HKEX:700`, so a code typed without Yahoo's padding had no minute bars. `hk_code` (`crocodile.equity.universal.live.base`) spells the code for each source.
- **Nordic class shares reached only one publisher.** Stockholm, Copenhagen, Helsinki and Iceland write a share class after a space (`VOLV B`); Yahoo answers only `VOLV-B.ST` and TradingView only `OMXSTO:VOLV_B`, and Crocodile itself holds both `VOLV-B` (the Yahoo grammar) and `VOLV_B` (the TradingView universe). `nordic_class` spells the class for each source, so any of the four spellings reaches both (measured 2026-11-30 with VOLV-B and NOVO-B).
- **Laos and Cayman boards answered nothing.** The Lao Securities Exchange rebuilt its site and its old `api-server` path answers 404; the board now reads the site's own anonymous read path (`/api/live/api/stock/trading`), with the symbol, ISIN, last price and volume. The Cayman Islands Stock Exchange serves its JSON ticker as `text/html`, which the board engine took for a bot wall; a JSON board whose body opens with an object or an array is now read as the payload (an HTML page is still a wall).
- **Six markets traded Sunday to Thursday but were treated as Monday to Friday.** Iraq, Algiers, the Maldives, Libya, Muscat and Nepal now have a Friday-Saturday weekend (`weekend:curated`).

### Compatibility and limits

- **The allow-list is unchanged:** 172 exchanges, of which 68 of the 172 exchanges have a library calendar.
- **A derived print is not a trade the exchange reported.** A `minute_bar_print` record stands for a whole minute of trading at its close; the number of trades, their prices and the true aggressor sides are lost, and the tick rule's side is an inference. A `session_range_profile` is a model of where a session traded, not an observation.
- **Cboe's book is a venue's book.** Its quotes and prints are Cboe's own, a fraction of each market's consolidated trading; outside the session its quotes are zero and the snapshot is a last price only. Cboe's CDN refreshes the files at most every 30 seconds.
- **Curated hours are compiled, not measured.** Ninety exchanges' sessions come from published hours without a live citation; a lunch break is not modelled, and holidays outside the library calendars remain unknown.
- **Still without a keyless source:** 32 of the 167 markets open by default (Berlin's Yahoo suffix no longer answers; Mauritius names its companies in its price table only by abbreviations that do not match its symbol list unambiguously; Jamaica answers a browser but refuses the engine's own User-Agent with a 403; Trinidad, Ukraine, Armenia and Namibia are behind bot walls; Mongolia and Spotlight fill their boards with JavaScript from endpoints not found; the rest did not answer or have no price page).

---

## [0.5.0] - 2026-11-15

Release notes: [docs/release-notes-0.5.0.md](docs/release-notes-0.5.0.md). Measured coverage: [docs/live-coverage.md](docs/live-coverage.md).

### Added

- **Live market state (`crocodile.equity.universal.live`).** Equities gain what a crypto venue gives for free: what a listing is doing now. `LiveFeed.poll` asks the sources of a listing's market, deepest view first, and returns one `LiveSnapshot`: the last trade, the session's open, high, low and volume, the resting bid and ask levels the publisher exposes, and its recent prints. `LiveFeed.poll_many` batches a watch list, `LiveFeed.board` lists a whole market, and `snapshot_records` turns a snapshot into canonical records.
- **Order books for equities.** A snapshot with sized levels becomes a `BookSnapshot` whose `BookSnapshot.depth` is the number of levels the publisher exposed, a `Quote` when both sides of the top of book carry a size, and a `Trade` per published print. Ten markets answer with a multi-level book: Taiwan and Taipei Exchange (5 levels), Shanghai, Shenzhen and Beijing (5), Korea (5), India NSE (5), Ho Chi Minh and Hanoi (3) and Xetra (10). Sixteen more answer with a top of book.
- **Sixteen dedicated live sources.** The exchange's own service where one answers a plain request (`twse_mis`, `sse_yunhq`, `szse`, `boerse_frankfurt`, `tradegate`, `sgx`, `six`, `asx`, `b3`, `tmx`), aggregators where none does (`naver`, `groww`, `vps`, `tencent`), and `tradingview` and `yahoo_chart` as the last-price floor of every market their grammars cover.
- **Declarative market boards (`crocodile.equity.universal.live.sites`).** One request that answers for a whole market, read from data: `src/crocodile/equity/universal/live/data/sites.json` holds 48 boards (JSON, CSV, XML and HTML tables, including pages that omit their end tags), each with the date it was last seen answering. They are most of the 39 markets that had no source at all and now answer, among them Warsaw, Dubai, Qatar, Colombo, Lima, Lagos, Zagreb, Ljubljana, Astana, Cboe Europe and the Cboe-listed US securities.
- **Futures, options, currencies, indices and bonds (`crocodile.equity.universal.live.assets`).** The instruments a crypto venue lists beside its spot pairs, for the rest of the world. `AssetFeed.board` lists one derivatives venue's contracts, the currency pairs of the composite feed, the indices or the government bonds in one request; `AssetFeed.quotes` reads any mix of tickers; `AssetFeed.option_series` lists the series of an underlying (each contract family and expiry, with its size) and `AssetFeed.option_chain` returns the listed options of an underlying, or of one series, as `OptionsChain` records with the bid, ask, theoretical price, implied volatility and greeks the scanner states (an answer the scanner cut short raises instead of passing for the chain); `AssetFeed.minute_bars` returns today's one-minute bars where Yahoo spells the instrument. `asset_records` turns a futures row into a `DerivativeTicker` and, when the row states one, an `OpenInterest`, and an index row into an `IndexValue`. Measured on 2026-11-12: 52,421 futures contracts on 52 derivatives venues (among them Eurex, CME, ICE, NSE and Borsa Istanbul's VIOP), 4,000 composite currency pairs, 1,163 government bonds and yields, 188 indices. `src/crocodile/equity/universal/live/data/asset_venues.csv` records the count per venue with its date.
- **Whole option chains from the publishers themselves (`crocodile.equity.universal.live.chains`).** `PublishedChains.cboe` reads Cboe's delayed file for a US share, ETF or index (`AAPL`, `BRK.B`, `_SPX`), `PublishedChains.bybit` every Bybit option of one base coin and `PublishedChains.deribit` Deribit's option book summary, each in one keyless request. A `PublishedChain` keeps the contract family of every contract (`SPX` and `SPXW` are never merged), lists its series and returns one series' `OptionsChain` records. Cboe and Bybit state what the scanner chain does not: bid and ask sizes, the last trade, volume and open interest. Measured on 2026-11-12: Apple 3,396 contracts in 24 series, the S&P 500 31,016 in 62, Bybit BTC 712, Deribit BTC 936. Cboe's file ran fifteen minutes behind the market.
- **Eurex minute bars from the publisher's own trade files (`crocodile.equity.universal.live.eurex_delayed`, `event_time_bars`, `intraday_store`).** Deutsche Boerse publishes every Eurex trade in delayed minute files (fifteen minutes behind). `EurexDelayedSource` reads the file list and the files with plain requests, at most one download every 2.5 s, and `IntradayStore` keeps the raw files (2 GiB cap) and the trades of the December 2026 DAX and Euro-Bund futures in SQLite. A minute bar is built from the trades in exact decimals; a trade the publisher states twice counts once, and two different statements of one trade both stay out and mark the minute incomplete. A replaced file replaces its contribution in one transaction. Missing minutes are not filled. The publisher's free terms restrict commercial use.
- **Provenance bases.** `polled_book_snapshot`, `polled_last_print` and `scanner_snapshot` are NATIVE; `volume_delta_print` is DERIVED.
- **Per-market source chains.** `crocodile.equity.universal.live.registry.sources_for` orders a market's sources by depth, then official before aggregator, then real time before delayed. `crocodile.equity.universal.live.registry.coverage` reports every market's declared tier.
- **Live coverage measurement.** `scripts/measure_live_coverage.py` polls one listing per market and writes the table in `docs/live-coverage.md`. The test suite never runs it.

### Changed

- **`HttpRequest` can post a form.** The one socket path of the universal sources (`crocodile.equity.universal.http`) accepts `application/x-www-form-urlencoded` fields, for publishers whose own pages post one. It still sends no cookie, Referer or Origin and follows no redirect.
- **Yahoo reaches fifteen more markets for live reads.** `src/crocodile/equity/universal/live/data/yahoo_extra.csv` lists suffixes verified by a chart answer that named the exchange (Kuwait, Qatar, Dubai, Iceland, the Baltic exchanges, TSX Venture, CSE, Cboe Canada and others). The daily-history grammar is unchanged.
- **Package version 0.5.0.** `.gitignore` now keeps the live layer's data files in the wheel.

### Fixed

- None. Nothing that 0.4.0 shipped changes behaviour.

### Compatibility and limits

- **Coverage is measured, not promised.** The allow-list still holds 172 exchanges, and 68 of the 172 exchanges have a library calendar. On 2026-11-12 the live layer answered with a price for 130 of the 167 markets that are open by default (one more has a board that did not answer that poll); 5 stay closed under sanctions, and 36 have no keyless source: their boards are behind a bot wall, published only as spreadsheet or PDF files, keyed by company name with no ticker, unreachable, or the exchange has ceased trading. Each is listed in `docs/live-coverage.md`, and `docs/live-coverage-gaps.md` records what answered.
- **A polled book is a sample.** Records carry `prov_basis` `polled_book_snapshot`: every price and size was published, but orders that rest and cancel between two polls are never seen, and the ladder is only as deep as the publisher shows. A `Trade` built from a publisher's last print has `Side.UNKNOWN` unless the publisher states the side.
- **Delay is the publisher's.** A snapshot carries the delay its publisher declares (Zurich, Sao Paulo and Toronto 15 minutes, Sydney 20, and the delay TradingView reports per row). It is never used to shift a timestamp.
- **Walls are recorded.** A source that answers with a consent page, a bot challenge, a 401, a 403 or a geo block rests for fifteen minutes and the chain moves on. Nothing is retried around it.
- **Terms of use.** The aggregator sources are grey sources with usage class `internal`, as Yahoo and TradingView already were; the exchanges' own services are `display`. Redistribution is the user's responsibility.
- **The lake is not written by a live read.** `LiveFeed` returns records to its caller. Collecting them into the lake on a schedule is not part of this release.
- **Futures, options, currencies, indices and bonds come from one aggregator.** Every row is TradingView's scanner (usage class `internal`, basis `scanner_snapshot`) and carries the delay the scanner states for it; a futures row of a delayed venue is a delayed row. The scanner publishes no resting size for these instruments, so none of them has an order book, a `Quote` or a tape: a currency pair's bid and ask are prices without sizes. Option greeks, implied volatility and the theoretical price are the scanner's model, and option volume and open interest are not published. One-minute bars exist only where Yahoo spells the instrument: currency pairs, continuous contracts of the US venues, and the 20 indices verified in `src/crocodile/equity/universal/live/data/yahoo_index_map.csv`; a Eurex or VIOP contract and a bond yield have none. A price or yield that is not positive is read as no price. Options are listed for US shares and indices, NSE and Borsa Istanbul underlyings; the scanner listed none for the Xetra, London, Tokyo, Hong Kong, Eurex and CME underlyings probed on 2026-11-12. Deribit's summary states no size and no greeks, and quotes premiums in the coin. Corporate bonds are not covered.

## [0.4.0] - 2026-11-12

### Added

- **Source symbol grammars.** Per-source grammars (`SuffixGrammar`, `PrefixGrammar`) translate a source's symbols to and from canonical `{local}@{MIC}` listing symbols. The 0.3.3 market reference layer is otherwise unchanged.
- **Calendar capability.** A new `calendar` capability returns the sessions of an exchange from `calendar_for(mic)` with UTC open and close and the calendar quality per date. Its crypto half is always open.
- **Listing master.** `ListingMaster` keeps issuers, instruments and listings in SQLite at `<data_dir>/reference/listings.sqlite`. Listings are unique on `(mic, local_symbol)`. `ListingMaster.upsert` merges each `ListingObservation`, records symbol aliases with validity windows, and records listing events for currency, status and alias changes.
- **Universal sources (`crocodile.equity.universal`).** `yahoo_chart` (daily history, dividends, splits, and intraday bars within Yahoo's windows for selected listings), `tradingview` (universe and end-of-day snapshot), and the official directories `nasdaqtrader`, `nse_india`, `asx` and `twse`. Reads choose one daily bar per session from a per-(MIC, channel) source order through `resolve_daily_bars`. An orchestrator drives them: the operator commands `universe-sync` and `schedule` run it, and `collect` and `backfill` route to it with `--sources universal`.
- **Market dimensions on the surfaces.** `--mic` and `--country` on `markets`, `universe`, `collect` and `backfill`, and `--mic` on `calendar`. `markets --asset-class equity` reports every exchange with its calendar quality, sources, usage classes, sanctions flag and known listings.
- **Provenance bases.** `session_snapshot` (DERIVED, TradingView end-of-day bars whose session comes from the calendar) and `listing_directory` (NATIVE) are registered. Yahoo chart daily bars reuse the `native` basis.
- **Rate budget and dead letters.** `crocodile.core.ratelimit.budget` gives one token bucket per source and host per event loop. Equity dead letters persist in `<data_dir>/dlq/<source>.sqlite`, and a universal run drains them into `state/runs/<run_id>-dlq.json` under the lake root.
- **Live measurement script.** `scripts/measure_global_equity.py` runs a budgeted live measurement and writes JSON and Markdown. The test suite never runs it.

### Changed

- **The deprecated names are gone (breaking).** The `crypcodile` and `stockodile` import packages and console scripts, deprecated since 0.3.0, are removed. Import from `crocodile` and run `crocodile`. Settings spelled `CRYPCODILE_*` or `STOCKODILE_*` are no longer read; spell them `CROCODILE_*`. Messages that named the old products (the `[ml]` install hint, the market-listing hint and the census page) now say Crocodile.
- **Record schema, additive.** Fifteen new nullable fields: `OHLCV.currency`, `OHLCV.price_scale`, `OHLCV.adjustment`, `Trade.currency`, `Trade.price_scale`, `Quote.currency`, `Quote.price_scale`, `CorporateAction.currency`, `CorporateAction.price_scale`, `Instrument.mic`, `Instrument.segment_mic`, `Instrument.isin`, `Instrument.country`, `Instrument.currency` and `Instrument.price_scale`. The Parquet family schemas widen in step. A record whose currency disagrees with its listing's (`check_currency_consistent`) goes to the dead-letter queue, not the lake.
- **Enum additions.** `PriceAdjustment` is new, with `NONE`, `SPLIT` and `SPLIT_DIVIDEND`. `SecurityType` gains `ETN`, `GDR`, `FUND`, `BOND`, `CERTIFICATE`, `STRUCTURED` and `INDEX`, and `FundPeriod` gains `H1` and `H2`.
- **`SecurityMaster` holds US listings only.** Tiingo rows labelled with a non-US exchange are skipped and counted in the log. An upsert that would move a ticker to another exchange raises `ListingConflictError` instead of overwriting.
- **Providers declare their markets.** `Provider.supported_mics` is `None` for a provider that declares no markets. US-only sources declare the US MICs, as `msn_money` does.
- **Scheduler.** `PullTask.calendar` gives each task its exchange calendar, and `None` keeps the US Eastern clock. The logical date is the exchange-local session date, and a task is due 45 minutes after its session closes. Failure counts persist across restarts. After three failures a date is recorded as a gap and the watermark advances. Catch-up takes up to five dates per tick.
- **`markets --asset-class equity` lists the exchange table.** It replaces the venue labels that were merged from SEC, Tiingo and OpenFIGI, and it needs neither the network nor a SEC user agent.

### Fixed

- **Yahoo daily bars landed one day early east of UTC.** The legacy `yahoo` provider took the UTC date of exchange-local midnight for `OHLCV.source_ts` and `CorporateAction.ex_date`. Both now use the exchange-local session date, anchored at UTC midnight. Fixtures pin THYAO.IS, 7203.T, 2330.TW and BHP.AX; the US case is pinned by a synthetic New York frame.
- **Yahoo fundamentals claimed USD.** `Fundamental.unit` was hard-coded to `"USD"`. It now comes from Yahoo's `financialCurrency`, and a statement without one is refused.
- **Google Finance resolved symbols against the wrong market.** Candidates resolve by the listing's MIC, `$` prices resolve by the listing's currency, and times without a zone are placed in the listing's exchange time zone instead of the host's.
- **A failing scheduled date could hold its task.** Failure counts now persist across restarts, and a date that reaches `max_failures` is recorded as a gap so the watermark advances.

### Compatibility and limits

- Lakes written by 0.3.x read the new columns as `NULL` through the record API. Through SQL they read `NULL` only when the queried range also holds a part written after this change. SQL that names a new column over a range holding only 0.3.x parts fails with a binder error naming the column, rather than inventing a value. `NULL` means unknown and never means USD.
- Surface changes: `universe` takes its source as `--source` (write `crocodile universe --source binance`). `backfill` gains `--sources` beside `--source`, and still requires `--channel`, `--start-ns` and `--end-ns`. Every `--mic` and `--country` option either filters its result or is refused; none is ignored.
- `SchedulerStateStore` gains five abstract methods (`get_failure`, `record_failure`, `clear_failure`, `record_gap` and `gaps`); a store written outside this repository must implement them.
- `collect` and `backfill` write under `CROCODILE_DATA_DIR` (default `data`), even when `--data-dir` is given. `universe-sync` and `schedule` write under `--data-dir` when it is given (listing master, sink and scheduler state), which departs from the rule that `--data-dir` reaches only the Catalog. `universe` reads the listing master, and `markets` reads the listing master and its coverage state, from `--data-dir` when it is given and from `CROCODILE_DATA_DIR` otherwise. `--data-dir` changes which lake the other data reads look in.
- `require_currency` accepts only codes on the current ISO 4217 list, so a withdrawn code such as `BGN` is refused, and the listing master cannot record a listing's pre-switch currency. A US listing that moves exchange, or a listing whose ISIN changes, raises `ListingConflictError` until an explicit move operation exists.
- The in-house US calendar treats 2027-12-31 as a holiday and the `exchange_calendars` XNYS calendar does not; the cross-check lists that difference instead of fixing it.
- The library schedules for XSHG, XBOM and XSES end at 2026-12-31. After that date `calendar_for` answers with the weekday fallback for those MICs, and `quality_for(date)` reports the degradation per date. Their holidays after that date are unknown until the library is upgraded.
- **Existing Yahoo daily rows are not rewritten.** A fresh backfill writes each `yahoo` daily row again at its corrected `source_ts`. US rows keep their date, but move from 04:00 or 05:00 UTC to 00:00 UTC; rows from exchanges east of UTC move one day later, and so do their ex-dates. Queries across the change see both versions of a session, so rebuild the affected `source=yahoo` partitions before you query across it.
- The legacy `yahoo` provider still takes and writes Yahoo's suffixed symbols (`THYAO.IS`), while `yahoo_chart` writes `THYAO@XIST`. These are separate series in the lake, and a query must name the one it means.
- Prices keep the source's unit. Rows with `price_scale = 2` (pence, ZAc, ILA) hold 100 times the major unit; divide by `10 ** price_scale`. This release has no converted view.
- The declared source order is applied at read time only to `{local}@{MIC}` listing symbols: `resolve_daily_bars` and the listing branch of the `price_leg` ohlcv arm serve them, while US bare tickers keep the capture-time read path unchanged.
- `yahoo_chart` maps Yahoo's `instrumentType` to a `SecurityType` but stores it nowhere. It declares no `instrument` channel, so listing types come from the official directories and TradingView.
- Grey sources are on by default. Yahoo's terms, as the research reviewed them, prohibit automated access, and TradingView's terms have not been reviewed. Records keep their source, access controls are never bypassed, and redistribution is the user's responsibility.
- Exchanges in `RU`, `BY`, `IR`, `SY` and `KP` stay closed unless `CROCODILE_ALLOW_SANCTIONED_MARKETS` names their country. The list is data, not legal advice.
- 68 of the 172 exchanges have a library calendar. The rest use a weekday fallback without holidays, where a missing day is `no_data`, not a gap. TradingView end-of-day bars carry the `session_snapshot` basis, which is DERIVED.
- Yahoo needs one request per listing, so whole-universe backfills run for a long time at the shared budget. They resume per listing. Yahoo intraday is limited to Yahoo's windows and to listings you select.
- Code that read Tiingo's non-US rows from `SecurityMaster` must now read the listing master.
- Measured live on 2026-11-11 with `scripts/measure_global_equity.py` (12 countries, 74 of 250 requests, no refusals). Listings and Yahoo daily bars were both found in 8 of the 12 countries (TR, GB, JP, IN, BR, VN, AU and US). The shortfalls are these. Yahoo returned 404 for the three DE sample symbols. NG and KE returned no bars, because no history source served them in that run. ZA's universe sync returned 0 listings, because no universe source is bound for XJSE.
- Pence and cents quotes have no live evidence yet: no measured listing was quoted in a minor unit, so the minor-unit scaling is verified by tests only.
- The universe listing count reached the 1000-row bound in JP, BR, VN, IN and AU, so those counts are incomplete. Universe reads in DE, GB and US were incomplete for a cause the measurement did not record.
- Six bars fall on dates the calendar does not list as sessions: TR 2023-02-08, when BIST was closed after the earthquake, and IN 2025-02-01, a special Saturday budget session that the calendar does not know.
- Eight Yahoo exchange names are not in the evidence table (LSE, SAO, VSE, STU, NGM, NCM, NYQ and PCX). Their bars are still written; the names are logged and not mapped.
- Most library calendars have no fixed end date. For those, `calendar_for` answers with the weekday fallback for dates more than about one year after the process imports the library, and `quality_for(date)` reports the degradation per date. A process that runs longer loses holiday knowledge for those MICs.
- Daily reads may mix split-adjusted (Yahoo) and unadjusted (TradingView) rows for one listing when Yahoo lacks a session that TradingView has. A split inside such a series can then show as a level break of ten times or more. This release does not refuse such a read.
- Upgrading from 0.3.x: replace `import crypcodile` / `import stockodile` with `crocodile` imports, the `crypcodile` / `stockodile` commands with `crocodile`, and rename any `CRYPCODILE_*` or `STOCKODILE_*` setting to `CROCODILE_*`; the old spellings are now ignored, not refused. Lakes are unaffected: readers still accept the pre-0.3 `exchange=` and `provider=` partition keys, and `core.store.migrate.migrate_lake` renames them. `CrypcodileClient`, `StockodileClient` and the `STOCKODILE_PROXIES` / `STOCKODILE_API_KEYS` proxy and key-pool settings keep their names.
- MSN Money stays US-only, and Stooq is not part of the universal layer.
- Verified on Windows with UTF-8 mode: 6,144 tests in 319 files, with no new failure against the pre-branch baseline. Three conformance checks need `.venv/bin/python`, and the every-capability surface sweep cannot run on Windows.

## [0.3.3] - 2026-11-09

### Added

- `crocodile.core.markets`: a market reference layer for 172 operating exchanges in 129 countries and territories. It packages an ISO 10383 MIC snapshot (2,889 rows), 165 ISO 4217 currencies, a per-exchange allow-list (time zone, currency, quote scale, weekend, close, research tier) and the sanctions list. Every data file is checked against `MANIFEST.json` hashes and regenerated by `scripts/build_markets_reference.py` (`--check` verifies).
- Quote-unit parsing with exact conversion to the major unit for minor-unit quotes (GBp/GBX, ZAc, ILA).
- Canonical listing symbols `SYMBOL@MIC` (for example `THYAO@XIST`). Bare US tickers stay unchanged. Control, format and surrogate characters are refused.
- Exchange trading calendars behind one protocol:
  - 68 exchanges use `exchange_calendars` 4.13.2. Four of them use the calendar of a sibling venue that shares their trading days and close: Shenzhen and Beijing use Shanghai, CSE uses Toronto, NGM uses Stockholm.
  - The other exchanges use a weekday fallback that knows the weekend but not holidays.
  - The existing US calendar is available as an in-house calendar.
  - `quality_for(d)` reports per date which kind answered.
- Sourced Friday-Saturday weekends for Qatar, Kuwait, Bahrain, Jordan, Chittagong, Palestine and Khartoum, Thursday-Friday for Tehran, and confirmed Monday-Friday trading for Dubai and Abu Dhabi.
- Source usage classes (redistribution, display, internal) for labelling data by what a source's terms allow.
- Sanctioned markets (RU, BY, IR, SY, KP) are closed by default; `CROCODILE_ALLOW_SANCTIONED_MARKETS` opens them. An unparsed allow-list string is refused instead of being matched by substring.
- [Global market coverage](docs/global-markets.md) lists every exchange with its currency, calendar, weekend evidence and access tier.

### Compatibility and limits

- This release adds reference data and calendars only. It does not yet collect prices from the new exchanges, and existing US equity and crypto collection is unchanged.
- New dependency: `exchange-calendars` 4.13.2 (Apache-2.0), with `korean-lunar-calendar` and `pyluach`. pandas is locked, not pinned, at 3.0.3. With pandas 3.1.x, exchange_calendars 4.13.2 cannot build ASEX, XBEL, XBSE or XCYS.
- The library calendars for XSHG, XBOM and XSES end on 2026-12-31; XSHE and BJSE share XSHG's calendar and end with it. Library calendars without a fixed end cover one year past import. Beyond that date they answer with the weekday fallback, and `quality_for` says so.
- 81 exchanges still assume a Saturday-Sunday weekend without a source. Oman, Iraq, Algeria, Libya, Maldives, Syria and Nepal could not be sourced. NSE India uses the weekday fallback because identical BSE holidays could not be confirmed.
- Verified on Windows with UTF-8 mode. The conformance suite passes except three baseline checks that need `.venv/bin/python`.

## [0.3.2] - 2026-10-15

### Fixed

- Async Yahoo retries move session reset and cookie/crumb clearing into workers. Intraday candle conversion also runs in a worker, preserving values, timestamps, fields and row order.
- Yahoo session use, reset and close share ownership across Crocodile clients, preventing cleanup from closing a session another coordinated call is using.
- Cancellation drains an active Yahoo worker before releasing session ownership or closing the client.

### Compatibility and limits

- Yahoo requests sharing ownership serialize; concurrent requests may take longer. Retry attempts and backoff are unchanged.
- Cancellation cannot stop a blocking network call or lock wait. Cleanup waits for the worker to finish.

## [0.3.1] - 2026-10-12
### Added
- Native public books for Bitfinex, Kraken and dYdX v4, plus Coinbase Advanced and Bybit fast/full modes. Kraken authenticated L3 and Bitfinex visible orders can be summed into L2 with derived provenance. Source, product, endpoint mode and quantity units remain explicit.
- Bounded raw capture and offline replay for supported native sources, including recorded receive clocks, REST anchors, instrument metadata and book application decisions. Required capture failures reach the caller; credentials are excluded from the journal.
- Optional Binance Spot SBE and authenticated Deribit raw subscriptions. JSON and anonymous Deribit `100ms` remain the defaults; explicit authenticated modes fail visibly instead of falling back.
- OKX archive listing, byte-limited resumable downloads, SHA-256 manifests and audited source-time replay for supported 400/5000-level tar/NDJSON files. Other archive candidates retain their unaudited status.
- Finite-grid synthetic L2 estimates with causal information cutoffs, separate retrospective revisions, solver budgets, residuals and feasible bounds. Estimates do not restore missing source events or hidden liquidity.
- FINRA short-volume/short-interest backfill, ATS weekly-summary transforms, and SEC fails-to-deliver fetch/analytics helpers.

### Fixed
- FINRA short-volume and short-interest analytics bind symbols and timestamp filters as query parameters and reject non-integer timestamps.
- Dark-pool participant shares are calculated within the matching week and symbol.
- Base installations can build the CLI and run offline lending/transfer helpers without the optional on-chain dependencies. Pool readers report the `crocodile[onchain]` install command when Web3 is absent.
- Preserve inbound frame timing and snapshot anchors, validate buffered depth ranges, and reject public book values that cannot fit the canonical float representation before publishing them.

### Compatibility and limits
- Deprecated `crypcodile` and `stockodile` imports and commands remain available until 0.4. Raw replay is a library API; the existing Parquet replay command keeps its semantics.
- Published feed intervals do not guarantee 30 unique book changes per second. Raw admission, written bytes and fsynced data are separate; storage stalls can exceed the one-second fsync target.
- Python 3.12 or later is required. If Windows selects cp1254 for redirected table-query output, use `PYTHONUTF8=1` to make Python emit UTF-8.
- See [0.3.1 release notes](docs/release-notes-0.3.1.md) and [native book usage](docs/free-l2-sources.md) for mode identities, coverage and access requirements.

## [0.3.0] - 2026-07-27
### Changed
- **One package.** `crypcodile` and `stockodile` are now `crocodile`, laid out as `crocodile.core` (everything both asset classes share), `crocodile.crypto`, `crocodile.equity` and `crocodile.contrib.evasion`. Both old import paths keep working for one minor version through deprecation shims, and both old commands (`crypcodile`, `stockodile`) still run — now printing a deprecation notice naming their replacement. Everything old is removed in 0.4.
- **Stockodile was a drifted fork of Crypcodile, not an independent sibling**, so this release is deduplication rather than integration. The proof was in its own source: a Binance depth-diff state machine in an equities library, a 1 630-line Base L2 connector for Uniswap and Aerodrome, five on-chain record types, and an MCP tool calling `funding_apr` — perpetual funding, in equities — against a method that did not exist.
- **One partition key.** Crypto lakes wrote `exchange={venue}/`, equity lakes `provider={name}/`; both are now `source={name}/`. Readers accept all three for one minor version and warn once per legacy prefix; `crocodile migrate-lake` renames the directories without reading a single Parquet byte. Because the key lives in the directory name, migration cannot lose data — and because it cannot rewrite files, the sink now keeps each family's file schema frozen rather than widening one schema over both.
- **One order book, one replay, one sink, one rate limiter.** The shared pipeline is promoted into `core` and reconciled where the two forks had diverged, with each decision settled on which side a test actually pinned rather than on which fork was older.

### Fixed
- **`replay` had no total order.** Records tying on `(local_ts, source_ts, seq)` came back in whatever order the streams were passed in. The tie-break is now origin and symbol, appended so nothing already decided can change. For an engine whose claim is determinism, this was a bug rather than a preference.
- **`OrderBook` dispatched on Python class**, so an equity snapshot fell through to the delta branch and was dropped in silence. It now dispatches on the channel tag both families share, and raises on a record that is neither.
- **`OrderBook.apply_batch` gap-checked only the first delta**, accepting a jump from 103 to 105 inside one batch and rebuilding a book that had silently lost 104. Every delta is checked now.
- **Book levels were keyed on the raw float**, so `100.1` arriving as `100.10000000000001` opened a second level at the same price and a later removal at the clean value left the ghost behind. Prices are rounded to 8 decimals.
- **A redelivered sequence is no longer treated as a gap** when the delta is byte-identical to the one already applied — venues replay their last message on reconnect, and a resync recovered nothing. Content differing under the same sequence number still raises.
- **The sink discarded the whole payload of three channels** — `limit_order_fill`, `balance_correction` and `por_update` had no schema entry, so their parts held nothing but the common header. Unknown fields now raise instead of being dropped.
- **A `finally` clause destroyed the buffer it was written to protect**: a row missing a partition column raised during grouping and raised the same error again from the `finally`, replacing the original exception and skipping the restore. One malformed row took the whole channel with it.
- **`to_row` overwrote business dates with the partition date** — `ShortVolume.date` and `MacroSeries.date` are settlement days, not capture days. Any record field colliding with a computed partition column is moved aside first.
- **`ms_to_ns` and `us_to_ns` disagreed between the forks**: one truncated to whole milliseconds before scaling, the other kept the fraction. `ms_to_ns(2.5)` was 2 000 000 on one side and 2 500 000 on the other. The precision-keeping form wins; no crypto expectation covered the difference.
- **`update` never took the `uv` path.** It called `os.getenv("VIRTUAL_ENV")` with `os` unimported, inside a bare `except Exception: pass` — the `NameError` was swallowed on every run, in every environment.
- **`TokenBucketLimiter` no longer talks itself out of its own backoff.** The old limiter counted spare API keys and shortened its wait when one was free; key rotation now lives behind the opt-in `crocodile.contrib.evasion` and the bucket paces requests and nothing else.
- **`DeadLetterQueue` lost every record it was handed** from the equity providers, which called an `async put` without awaiting it. One queue now serves both call styles and keeps equity's `max_size` cap and SQLite mirror.

### Added
- `crocodile migrate-lake` — idempotent, refuses to merge two partitions into one, and reports what it renamed.
- A populated public API: `import crocodile` now exports `Catalog`, `Record`, `Settings`, `Provenance`, `Capability`, `AssetClass` and the error hierarchy. Both source repos shipped an empty `__init__`.
- A Phase 1 exit gate (`tests/conformance/test_phase1_exit.py`) that checks the merge actually happened — no module still imports the old packages, the old distributions carry nothing but a deprecation notice, every name in `__all__` resolves, no exception escapes the root, and the inherited lint debt of the two legacy surfaces is capped by a ratchet that only ever moves down.

### Notes
- `mypy --strict` covers the whole package and is clean; the two legacy surfaces are exempted by an explicit override that names them, carries the count it inherited, and is documented to shrink module by module rather than grow.
- On-disk state paths (`~/.crypcodile/`, `STOCKODILE_HOME`) are deliberately **not** renamed. Moving them is a migration, not a rename, and doing it silently would orphan a running deployment's cache and sync state.

## [0.1.047] - 2026-07-19
### Added
- **Multi-symbol WebSocket — one socket per whole exchange**: `CCXTConnector`'s ccxt.pro path now prefers the multi-symbol subscriptions (`watchTradesForSymbols` / `watchOrderBookForSymbols` / `watchTickers`, supported on 34–54 of the 78 WS venues) so the *entire* requested symbol list streams over a **single** WebSocket per channel instead of one task per symbol. Venues without the multi-symbol variant fall back to per-symbol `watch*`; channels with no WS support fall back to polling. Verified live: 15 symbols → one socket → trades from 12 distinct symbols in 12 s.
- **CoinGecko connector — the whole coin universe**: new native `coingecko` connector pulls CoinGecko's full paginated coin list (~17k coins by market cap, keyless public API) and emits a genuine 24 h OHLCV candle per coin — reconstructing `open` from the 24 h change, using the API's 24 h high/low — so "the entire crypto market" includes the long-tail assets no single CEX lists, not just the venues. `client.py` fetch helpers are reused by `census`.
- **`census` command — the whole market, quantified**: `crypcodile census` concurrently measures three axes — market counts across the major venues (ccxt `load_markets`, by kind), the coin universe + total market cap + BTC/ETH dominance + 24 h movers (CoinGecko), and total value locked across every chain (DeFiLlama) — prints a terminal summary and writes a self-contained, theme-aware `census.html` dashboard (and optional `--json`). Every figure is live from keyless public feeds; the render module (`crypcodile.census`) is pure and unit-tested against a fixture.

### Changed
- **`market` extra now also powers the census** venue enumeration; CoinGecko/DeFiLlama need no key. Version 0.1.046 → 0.1.047.
- **Ruff**: `census.py` is exempt from `E501` (per-file-ignore) — it embeds a self-contained HTML/CSS dashboard template whose markup lines legitimately exceed 100 cols.

## [0.1.046] - 2026-07-19
### Added
- **Universal ccxt connector — the whole crypto market behind one class**: new `crypcodile.exchanges.ccxt_universal.CCXTConnector` wraps the entire [ccxt](https://github.com/ccxt/ccxt) unified API (104 REST venues / 78 WebSocket venues as of ccxt 4.5), turning Crypcodile's nine native connectors into **100+ reachable exchanges**. It is poll-first (`fetch_trades` / `fetch_order_book` / `fetch_ticker` / `fetch_ohlcv` / `fetch_funding_rate` work on essentially every venue) with an opt-in ccxt.pro WebSocket path (`use_ws`) per (symbol, channel) where the venue advertises the matching `watch*` capability. Every venue normalizes into the exact same `Trade` / `BookSnapshot` / `BookTicker` / `DerivativeTicker` / `Funding` / `OHLCV` records the native connectors emit, so the Parquet lake, replay, analytics, FlowMap and MCP surfaces treat a ccxt venue identically. Installed via the new `[market]` extra (`pip install 'crypcodile[market]'`); folded into `[full]`.
- **Pure ccxt→Record transforms** (`ccxt_universal/normalize.py`): synchronous, network-free mappings from ccxt unified dicts to canonical records, hardened against real shape gotchas found by live-probing Kraken / KuCoin / MEXC — three-element order-book levels (`[price, amount, timestamp]`), `None` timestamps, missing bid/ask, contract-vs-spot detection (ccxt `swap` → `Kind.PERPETUAL`), option `optionType` → `C`/`P`. 21 unit tests pin the fixtures.
- **`collect-market` CLI command — the "entire market" switch**: instead of naming symbols you name a *slice of the market* and Crypcodile resolves the concrete symbols from the live universe. `--top N` streams the N highest-24h-volume symbols per exchange; `--all` streams every matching symbol (bounded by `--limit`). Scope with `--quote` / `--kind`; multi-exchange via comma/repeat; `--use-ws`, `--poll-interval`, `--book-depth`, `--duration-seconds`, `--max-reconnects` supported. Reuses the existing `collect_live` + `ParquetSink` pipeline (proven end-to-end: real Kraken trades landing in the lake and queryable via `catalog`).
- **`universe` CLI command + `crypcodile.instruments.universe` module**: enumerate or volume-rank the tradable set of any venue (native or ccxt). `top_symbols_by_volume(exchange, n, quote=, kinds=)` ranks by 24h quote volume via ccxt `fetch_tickers` (falls back to enumeration order with a logged warning when a venue lacks `fetchTickers` or is native-only — never silently mistaken for liquidity order); `exchange_instruments` + `filter_instruments` enumerate/filter by kind/quote/base.
- **`markets` CLI command**: lists every reachable venue in two tiers — native connectors and ccxt venues (with a `(native override)` tag where a name exists in both) — plus the total count.
- **Factory ccxt routing**: `make_connector` now falls through to the universal connector for any ccxt exchange id (native names keep precedence and route to the higher-fidelity hand-written connector). New helpers `list_ccxt_exchanges` / `list_all_exchanges` / `is_ccxt_exchange`; `list_exchanges` stays native-only for backward compatibility. Missing-ccxt raises an actionable `pip install 'crypcodile[market]'` hint.

### Fixed
- **README Analytics section restored**: the README rewrite in 0.1.045 dropped the `## Analytics` section that `test_task66_gate.py` still gates on (`funding_apr` / `iv_surface` snippet markers); re-added with accurate `crypcodile.analytics.funding.funding_apr` / `crypcodile.analytics.volsurface.iv_surface` examples. Suite is green again (three previously-failing gate tests).

## [0.1.045] - 2026-07-14
### Fixed
- **FlowMap residual bug-hunt**: env-gated SSL bootstrap for the embedded visualizer; certifi CA default plus `session.wait_closed()` connector drain in `AiohttpWsTransport` (no pending-task/thread leak when the event loop closes); `compute_hist_target_bw` / `compute_hist_vis_rows` pure helpers so history is never binned with buffer width 1 (`target_bw >= 64`); `CRYPCODILE_SHELL=1` so `flowmap` launched from the interactive shell does not block-join.
- **Embedded FlowMap window cleanup**: large dead-code / duplication removal; hardened `test_flowmap_window` around the new helpers; new `test_flowmap_gui_cua` live GUI check that soft-skips when `cua-driver` is unavailable.
### Merged
- Reconciled the FlowMap visualizer branch with the Technical Analysis Indicators engine branch (both forked from 0.1.042); both feature sets now coexist.

- Folds in the discovery / catalog / analytics CLI+REST+MCP surfaces from the ralph continuous-dev line (previously drafted under 0.1.044); its sections follow.

### Added
- **data-coverage exchange filter**: Optional `exchange` on `CrypcodileClient.data_coverage(symbol, channel=, exchange=)` and all surfaces — CLI `data-coverage --exchange`, REST `GET /api/v1/data-coverage?exchange=`, MCP `data_coverage` tool arg. Empty/whitespace → no filter (parity with inventory / catalog-inventory / list_symbols). Narrows inventory before exact-symbol match.
- **CLI catalog-inventory**: `crypcodile catalog-inventory` prints full lake inventory coverage rows (exchange/channel/symbol/min_ts/max_ts/row_count) with optional `--channel` / `--exchange` filters (empty/whitespace → no filter). Empty lake or no match → `No inventory.` (exit 0). Parity with REST `GET /api/v1/catalog/inventory` and MCP `inventory_snapshot`; heavier than `catalog-symbols` (coverage table, not symbol strings only). Distinct from unfiltered `catalog --symbols`.
- **CLI catalog-stats / MCP catalog_stats**: `crypcodile catalog-stats` prints per-channel row counts via filesystem `list_channels` + lightweight `COUNT(*)` (`client.query`); query failure for a channel reports `-1`. Empty lake → `channel_count: 0` / `row_counts: (none)`. MCP `catalog_stats` returns `{row_counts, channel_count}` (TOOLS + tools/call + capabilities `mcp_tools_hint`). Parity with REST `GET /api/v1/catalog/stats`; avoids heavy inventory aggregation.
- **API catalog stats discovery**: `GET /api/v1/catalog/stats` returns per-channel row counts via filesystem `list_channels` + lightweight `COUNT(*)` per channel (`client.query`); query failure for a channel reports `-1` (empty partition / missing view). Response `{row_counts, channel_count}`; empty lake → `{}` / `0`. Avoids heavy inventory aggregation. Listed in capabilities.
- **CLI list-exchanges / MCP list_registered_exchanges**: `crypcodile list-exchanges` prints sorted factory connector names via `factory.list_exchanges` (no lake; one per line). MCP `list_registered_exchanges` mirrors REST `GET /api/v1/exchanges` for agents (TOOLS + tools/call + capabilities `mcp_tools_hint`). Distinct from lake on-disk `catalog-exchanges` / `list_exchanges_on_disk` (hive `exchange=` partitions). Top-level `crypcodile --help` Commands panel lists `list-exchanges` (module docstring Commands list + registration test).
- **CLI search --exchange docs + tests**: `crypcodile search` already accepted optional `--exchange` (and `--channel`); module/help docstrings, usage example, and README now document it. Empty/whitespace filters strip to no filter at the CLI (parity with `catalog-symbols`). New CLI tests cover exchange filter hit/miss and strip behaviour.
- **CLI resolve-symbols / data-coverage**: `crypcodile resolve-symbols <comma-separated>` wraps `client.resolve_symbols` with optional `--channel` and `--ambiguous=error|first|all` (empty/whitespace channel → no filter; blank ambiguous → `error`; ValueError → exit 1 with message; success → one canonical symbol per line). `crypcodile data-coverage --symbol` prints inventory coverage rows for an exact symbol match with optional `--channel` (empty lake / no match → `No coverage.`; exit 0). Parity with REST `/api/v1/resolve-symbols` + `/api/v1/data-coverage` and MCP tools.
- **MCP resolve_symbols tool**: `resolve_symbols` wraps `CrypcodileClient.resolve_symbols` for free-form → canonical catalog symbol resolution over MCP (list or comma-separated input; optional `channel` / `ambiguous=error|first|all`; empty input → `[]`; no match / ambiguous / invalid mode → `{error: ...}`; listed in capabilities `mcp_tools_hint`). Mirrors REST `GET /api/v1/resolve-symbols`.
- **CLI catalog-dates / catalog-symbols / catalog-exchanges**: `crypcodile catalog-dates --channel` lists hive `date=` partitions via `client.list_dates`; `catalog-symbols` lists distinct inventory symbols with optional `--channel` / `--exchange` (empty/whitespace → no filter); `catalog-exchanges` lists on-disk hive `exchange=` partitions via `client.list_exchanges_on_disk`. Empty results print `No dates.` / `No symbols.` / `No exchanges.` and exit 0 — parity with REST/MCP discovery surfaces.
- **MCP list_symbols tool**: `list_symbols` wraps inventory distinct symbols with optional `channel` / `exchange` filters (empty/whitespace → no filter; empty lake → `[]`; listed in capabilities `mcp_tools_hint`). Lighter than `inventory_snapshot`; mirrors REST `GET /api/v1/catalog/symbols`.
- **API catalog symbols discovery**: `GET /api/v1/catalog/symbols?channel=&exchange=` returns sorted distinct inventory symbols (lighter than full inventory rows; empty/whitespace filters → no filter; empty lake → `[]`; listed in capabilities).
- **MCP search_symbols exchange filter**: `search_symbols` accepts optional `exchange` (alongside existing `channel` / `limit`) and forwards it to `client.search_symbols` — parity with REST/CLI/Catalog.
- **API catalog/search channel + exchange filters**: `GET /api/v1/catalog/search` accepts optional `channel` and `exchange` query params (empty/whitespace → no filter; values stripped) and forwards them to `client.search_symbols` — parity with CLI `search` / `Catalog.search_symbols`.
- **CLI catalog-summary**: `crypcodile catalog-summary` prints one-shot lake discovery via client `list_channels` + `list_exchanges_on_disk` (channel/exchange counts and lists; empty lake → zero counts / `(none)`). Mirrors REST `GET /api/v1/catalog/summary` and MCP `catalog_summary`.
- **MCP catalog_summary tool**: `catalog_summary` wraps `list_channels` + `list_exchanges_on_disk` with counts, returning `{channels, exchanges_on_disk, exchange_count, channel_count}` (empty lake → empty lists + zero counts; listed in capabilities `mcp_tools_hint`). Mirrors REST `GET /api/v1/catalog/summary` for agents without HTTP.
- **API catalog summary discovery**: `GET /api/v1/catalog/summary` returns `{channels, exchanges_on_disk, exchange_count, channel_count}` in one call for agent discovery (empty lake → empty lists + zero counts; listed in capabilities). Combines `list_channels` + `list_exchanges_on_disk`.
- **MCP list_exchanges_on_disk tool**: `list_exchanges_on_disk` wraps `CrypcodileClient.list_exchanges_on_disk` for hive `exchange=` partition discovery over MCP (empty lake → `[]`; listed in capabilities `mcp_tools_hint`). Distinct from factory connector registry.
- **API catalog exchanges discovery**: `GET /api/v1/catalog/exchanges` lists distinct hive `exchange=` partitions present on disk (sorted; empty lake → `[]`). Wired through `Catalog.list_exchanges_on_disk` / `CrypcodileClient.list_exchanges_on_disk` and listed in capabilities. Distinct from `GET /api/v1/exchanges` (factory registry of registered connectors).
- **MCP list_dates tool**: `list_dates` wraps `CrypcodileClient.list_dates(channel)` for hive `date=` partition discovery over MCP (strip empty channel → `[]`; listed in capabilities `mcp_tools_hint`).
- **Shared `crypcodile.util.json_safe`**: `json_safe_float` / `json_safe_records` extracted once and re-exported by `api_server` and `mcp_server` (dedupe of prior private copies).

### Changed
- **Client list_symbols DRY**: `CrypcodileClient.list_symbols(channel=, exchange=)` returns sorted distinct inventory symbols (empty/whitespace filters → no filter; empty lake / no match → `[]`). REST `GET /api/v1/catalog/symbols`, MCP `list_symbols`, and CLI `catalog-symbols` all delegate to this single method (one contract, no duplicated inventory→unique-symbol logic).
- **Client data_coverage DRY**: `CrypcodileClient.data_coverage(symbol, channel=, exchange=)` returns inventory coverage rows for an exact symbol match (empty/whitespace symbol → empty DF; empty/whitespace channel/exchange → no filter). REST `GET /api/v1/data-coverage`, MCP `data_coverage`, and CLI `data-coverage` all delegate to this single method (one contract, no duplicated inventory filter logic).
- **Client catalog_stats DRY**: `CrypcodileClient.catalog_stats()` returns `{row_counts, channel_count}` via `list_channels` + lightweight `COUNT(*)` per channel (double-quote SQL escape; query failure → `-1`). REST `GET /api/v1/catalog/stats`, MCP `catalog_stats`, and CLI `catalog-stats` all delegate to this single method (one contract, no duplicated COUNT logic).
- **Client catalog_summary DRY**: `CrypcodileClient.catalog_summary()` returns `{channels, exchanges_on_disk, exchange_count, channel_count}` (composes `list_channels` + `list_exchanges_on_disk`). REST `GET /api/v1/catalog/summary`, MCP `catalog_summary`, and CLI `catalog-summary` all delegate to this single method (one contract, no duplicated count logic).
- **CLI catalog uses filesystem list_channels**: `crypcodile catalog` discovers channels via client `list_channels` (hive walk) so empty partition dirs appear with `0` rows; `catalog --symbols` remains inventory-backed (parquet/views only) and still works when empty partitions coexist with real data.
- **Catalog.list_channels filesystem discovery**: walks hive `exchange=*/channel=*` without requiring DuckDB view registration, so empty partition dirs (no parquet yet) still appear in channel listings; `_refresh_views` skips empty / relative `channel=` suffixes.
- **Hive partition suffix safety**: shared `_is_safe_hive_suffix` rejects path separators, null/control bytes, glob metacharacters (`* ? [ ]`), relative (`.`, `..`), empty, and leading/trailing whitespace suffixes in `list_channels`, `list_exchanges_on_disk`, `list_dates`, and `_refresh_views`. Channel dirs are resolve-checked under the lake root (symlink escape defence).

### Fixed
- **Catalog empty-partition view registration**: `_create_view` skips channels with no `part-*.parquet` (and swallows race failures) so `Catalog` / client construction no longer raises DuckDB "No files found" when hive `channel=` dirs exist without data — unblocks CLI `catalog` / `catalog --symbols` with filesystem `list_channels`.
- **MCP list[dict] DF JSON safety**: `_json_safe_records` on MCP handlers that return DataFrame row dicts (OFI, slippage, whale alerts, vol suite, basis trio, indicators, depth, sequencer latency, open interest, discovery search/coverage/inventory, MEV sandwiches, smart-money, label-transfers) plus inline `query_market_data` / `get_funding_apr` tools/call paths — NaN/±Inf floats encode as JSON `null` (parity with REST).
- **API POST row-list JSON safety**: `_json_safe_records` applied to `POST /api/v1/simulate-price-impact`, `/smart-money`, and `/label-transfers` so NaN/±Inf floats in returned row dicts encode as JSON `null` (matches lake DF and pure-float REST boundaries).
- **API/MCP pure float JSON safety**: non-finite floats from pure offline analytics are mapped to JSON `null` via `_json_safe_float` at REST/MCP boundaries — covers `chaos-score` (±Inf inputs → NaN score), `peg-deviation` (Inf/NaN price), `funding-predict` (Inf/NaN history), `gas-vol` (undefined correlations), and the prior `lending-stress` zero-debt health-factor case. Prevents Starlette `ValueError: Out of range float values are not JSON compliant`.
- **API/MCP lending-stress JSON safety**: zero-debt health factors (`float('inf')` in pure analytics) are returned as JSON `null` at the REST and MCP boundaries so Starlette/JSON-RPC encoding no longer raises `ValueError: Out of range float values are not JSON compliant`.

### Changed
- **API capabilities discovery lists expanded**: `GET /api/v1/capabilities` `rest` now covers free routes previously missing from the short list (`status`, `capabilities`, `catalog/scan`, `perp-basis`, `spot-future-basis`, whale/slippage/vol suite, base-risk pure endpoints, `funding-predict`, `simulate-price-impact`, etc.); `mcp_tools_hint` aligned with major MCP tools including `get_onchain_price` / `get_base_market_data`. Paid/admin routes still omitted.

### Added
- **API catalog dates discovery**: `GET /api/v1/catalog/dates?channel=` lists distinct hive `date=` partitions for a channel from the filesystem (sorted; empty channel/lake → `[]`; path-safe). Wired through `Catalog.list_dates` / `CrypcodileClient.list_dates` and listed in capabilities.
- **API capabilities endpoint**: `GET /api/v1/capabilities` — free agent discovery returning `{rest, mcp_tools_hint}` hardcoded lists of free REST routes (METHOD + path) and MCP tool names (no payment, no lake; defensive list copies).
- **API ready probe**: `GET /api/v1/ready` — k8s-style readiness (same body as `/api/v1/health`; HTTP **200** when `ok`, **503** when lake unavailable). Prometheus remains at `GET /metrics`.
- **API label-transfers endpoint**: `POST /api/v1/label-transfers` body `{transfers, watchlist, known_only?, min_usd?}` wrapping pure offline `label_transfer_addresses` (+ optional `filter_transfers_by_usd`); empty transfers → `[]`; empty watchlist still returns unlabeled rows; negative `min_usd` → 400.
- **API gas-vol / mev-sandwich / smart-money endpoints**: `POST /api/v1/gas-vol`, `/mev-sandwich`, `/smart-money` pure JSON offline analytics (no lake, no payment).
- **API funding-predict endpoint**: `GET /api/v1/funding-predict` with comma-separated `rates` and optional `window_size` wrapping pure offline `predict_next_funding` (no payment, no lake; empty/invalid rates or window → 400).
- **API health/status endpoints**: `GET /api/v1/health` and alias `GET /api/v1/status` — free lightweight probe returning `ok`, `crypcodile.__version__`, and `lake_channels` count (no payment). Empty lake is still `ok`; `list_channels` failure reports `ok: false` with `lake_unavailable`.
- **API version endpoint**: `GET /api/v1/version` — free meta probe returning `{version}` only (no payment, no lake).
- **API exchanges endpoint**: `GET /api/v1/exchanges` — free listing of sorted registered exchange connector names via `list_exchanges()` (no payment, no lake).
- **API resolve-symbols endpoint**: `GET /api/v1/resolve-symbols` with comma-separated `symbols`, optional `channel`, and `ambiguous=error|first|all` wrapping `CrypcodileClient.resolve_symbols` (list of canonical symbols on success; ambiguous/no-match → 400; no payment).
- **API spot-future-basis endpoint**: `GET /api/v1/spot-future-basis` with `future`/`spot`/`start`/`end`/`limit` wrapping `CrypcodileClient.spot_future_basis` (trade ASOF join; hard row limit 10000; no payment).
- **API perp-basis endpoint**: `GET /api/v1/perp-basis` with `symbol`/`start`/`end`/`limit` wrapping `CrypcodileClient.perp_basis` (mark–index basis; hard row limit 10000; no payment). Skipped bulk `/api/v1/export` lake dump in favor of this bounded analytics surface.
- **MCP get_spot_future_basis tool**: Spot–future basis via ASOF join over MCP (`future_symbol`/`spot_symbol`/`start`/`end`; optional `expiry_ns` for `annualized_pct`). Completes the basis trio with `get_perp_basis` and `get_spot_perp_basis`.
- **MCP label_transfers tool**: Pure offline transfer labeling via `label_transfer_addresses` (`transfers` + `watchlist`; optional `min_usd` / `known_only`).
- **API data-coverage endpoint**: `GET /api/v1/data-coverage` with `symbol` + optional `channel` wrapping inventory filter for per-symbol coverage (read-only, no payment; same contract as MCP `data_coverage`).
- **API open-interest endpoint**: `GET /api/v1/open-interest` with optional symbols, time range, and row limit (read-only lake HTTP surface for OI aggregation).
- **API funding-apr endpoint**: `GET /api/v1/funding-apr` REST endpoint for funding APR analytics.
- **API indicators endpoint**: `GET /api/v1/indicators` wrapping `get_indicators` (symbol/start/end/interval/indicator/period; hard row limit 10000; unknown indicator → 400).
- **API OFI endpoint**: `GET /api/v1/ofi` wrapping `calculate_ofi` (symbol/start/end/interval; hard row limit 10000; invalid interval → 400).
- **API whale-alerts endpoint**: `GET /api/v1/whale-alerts` wrapping `track_whale_alerts` (symbol/start/end/min_usd; hard row limit 10000; negative min_usd → 400).
- **API slippage endpoint**: `GET /api/v1/slippage` wrapping `estimate_slippage` (query: symbol, side, size; validation errors → 400).
- **API spot-perp basis endpoint**: `GET /api/v1/basis` with `spot` + `perp` query params wrapping `spot_perp_basis` (bounded rows, no payment).
- **API vol-skew endpoint**: `GET /api/v1/vol-skew` with `underlying`, `expiry_ns`, `at`, `rate`, `limit` wrapping `CrypcodileClient.vol_skew` (hard row limit 10000).
- **API risk-reversal endpoint**: `GET /api/v1/risk-reversal` with `underlying`, `expiry_ns`, `at`, `rate`, `target_delta` wrapping `vol_skew` then `risk_reversal_butterfly` (returns `risk_reversal` / `butterfly`, nulls when empty).
- **API lending-stress endpoint**: `GET /api/v1/lending-stress` pure query params matching CLI (`collateral_usd`, `debt_usd`, `liquidation_threshold`, `haircut_pct`) wrapping `lending_stress_test`.
- **API base risk analytics endpoints**: `GET /api/v1/liquidity-depth`, `/sequencer-latency`, `/chaos-score`, `/peg-deviation` (lake + pure risk metrics, no payment).
- **API iv-surface and term-structure endpoints**: `GET /api/v1/iv-surface` and `GET /api/v1/term-structure` wrapping client options analytics (hard row limit 10000).
- **MCP MEV sandwich detection tool**: Expose MEV sandwich detection over MCP.
- **MCP chaos-score tool**: Base risk / chaos scoring available as an MCP tool.
- **MCP get_peg_deviation tool**: Pure `peg_deviation_from_price` over MCP (`price` required; optional `threshold`/`target`; no data lake).
- **MCP get_lending_stress tool**: Pure numeric lending health-factor stress test over MCP (wraps `lending_stress_test`).
- **Derive poll connector factory registration**: Register the Derive poll connector in the exchange factory registry.
- **Catalog inventory and ranked symbol search**: Store-layer inventory listing and ranked symbol search over the data catalog.
- **Search system (client, CLI, MCP)**: Client `resolve_symbols`, CLI search, and MCP discovery tools for symbol resolution.
- **MCP analytics tools**: Exposed slippage, OFI, whale alerts, IV surface, and term-structure tools over MCP.
- **MCP vol-skew tool**: Added `get_vol_skew` analytics tool on the MCP server.
- **MCP basis analytics tools**: Exposed basis analytics tools over MCP.
- **MCP liquidity-depth and sequencer-latency tools**: Liquidity-depth and sequencer-latency analytics available as MCP tools.
- **Client/MCP indicators surface**: Technical analysis indicators exposed via client API and MCP.
- **CLI vol-skew and risk-reversal**: New `vol-skew` and risk-reversal commands for options skew analytics.
- **CLI base risk analytics**: Exposed base risk analytics commands on the CLI.
- **CLI liquidity-depth command**: Liquidity-depth analytics command on the CLI.
- **CLI sequencer-latency command**: Sequencer-latency analytics command on the CLI.
- **CLI lending-stress command**: Expose pure `lending_stress_test` as `crypcodile lending-stress` with collateral/debt/threshold/haircut options.
- **CLI collect duration and max-reconnects**: Collect accepts duration and max-reconnects options for bounded runs and reconnect caps.
- **Public `list_exchanges`**: Factory-registry-backed public exchange listing for CLI/API consumers.
- **API lake catalog list and search**: Lake catalog list and search endpoints on the API.
- **API lake catalog scan**: Wire `GET /api/v1/catalog/scan` to client scan with a hard row limit (10000).
- **API lake catalog inventory**: Lake catalog inventory endpoint on the API.
- **API bounded read-only SQL query**: Bounded read-only SQL / lake query endpoint for safe HTTP reads.
- **MCP funding prediction tool**: Funding-rate prediction analytics available as an MCP tool.
- **CLI funding-predict command**: Offline `funding-predict` CLI via rates or file (XGBoost when trainable, rolling-mean fallback).
- **CLI multi-exchange collect**: Collect across multiple exchanges in a single CLI invocation.
- **Superchain connector factory registration**: Register the superchain on-chain connector in the exchange factory registry.
- **Dead-letter queue drain on collect stop**: Drain the ingest dead-letter queue when collect stops and emit a stop report.
- **Book resync bridge (Binance)**: On depth sequence gaps, buffer live deltas, REST re-fetch `/depth`, and emit snapshot plus post-snapshot deltas via `OrderBookSync` + `BookResyncBridge`.
- **Book resync bridge (OKX)**: On `books` `seqId`/`prevSeqId` gaps, buffer live deltas, REST re-fetch `/market/books`, and emit snapshot plus post-snapshot deltas via `OkxOrderBookSync` + `BookResyncBridge` (WS snapshot bootstrap preferred; register after successful bootstrap).
- **Shared book-sync helpers**: Extracted `SyncResult`, `BookSyncMachine` protocol, and buffer filter for multi-venue resync.
- **Smart-money / whale-transfer CLI**: CLI surface for smart-money and whale-transfer analytics.
- **CLI backfill command**: Historical REST backfill command with client-side backfill orchestration.
- **CLI chaos-score command**: New `chaos-score` command for base risk / chaos scoring.
- **CLI spot-perp basis mode**: True spot–perp basis via `--spot X --perp Y` (ASOF join of spot vs perp mark); keep `--perp` alone as mark/index and `--future`/`--spot` as spot–future.

### Fixed
- **Blank watchlist address keys**: `normalize_watchlist` and `label_transfer_addresses` drop blank/whitespace address keys and never treat missing/empty transfer sides as labeled (prevents phantom `is_known` from `""` keys).
- **OI symbol filter literal match**: `aggregate_open_interest` uses Polars `str.contains(..., literal=True)` so dots/parens in filter tokens are not regex metacharacters (e.g. `BTC.USDT` no longer matches `BTCXUSDT`); empty/whitespace filter tokens are ignored instead of matching every symbol via `contains("")`.
- **resolve_symbols empty channel**: Empty / whitespace `channel` is treated as no filter (was falsely resolving nothing via inventory filter on unregistered `""`).
- **Catalog inventory empty channel/exchange**: Empty or whitespace `channel`/`exchange` inventory filters are treated as no filter (same contract as `resolve_symbols`), so `channel=""` no longer falsely empties inventory/search.
- **Option expiry parse (OKX/Bybit)**: When the instrument registry has no entry (or no expiry), option normalizers parse the `DDMMMYY` date token from the symbol into midnight-UTC nanoseconds, matching Binance/Deribit behavior.
- **Derive options timestamps in nanoseconds**: Store Derive options `local_ts` / `expiry` in nanoseconds UTC (schema convention); convert on-chain expiry seconds and compute `t_years` from ns.
- **Aave health factor zero**: Treat Aave HF raw `0` as a real zero health factor (underwater), not infinity; only max `uint256` means “no debt” / infinite HF.
- **Catalog search non-positive limit**: `Catalog.search_symbols` returns empty schema for `limit < 1` instead of Polars ``head(-n)`` (which drops the last *n* rows).
- **Atomic parquet compact**: Compact uses rename-before-delete; in-flight work is awaited on stop; compact executor is awaited across start/stop cancel paths.
- **Atomic parquet part writes**: Parquet part files written via temp path then atomic rename for crash-safe durability.
- **Parquet sink buffer durability**: Drop sink buffer only after durable write; re-buffer rows when a flush is cancelled.
- **Multi-partition rebuffer**: After a partial multi-partition flush, re-buffer only partitions that were not durably written.
- **Partition path sanitization**: Sanitize parquet partition path components; validate catalog scan limits and escape channel IDs.
- **API payment CAS and sim defaults**: Compare-and-swap payment spend before serve; disable simulation by default; lock admin behind admin key.
- **Atomic fail-loud payment DB persistence**: Payment DB writes are atomic and fail loudly on persistence errors.
- **Pending-only paid transitions**: Enforce pending-only transitions to paid for verify and simulate payment flows.
- **MCP stdin EOF**: Exit cleanly on stdin EOF without hanging the executor.
- **Polars min_samples**: Update analytics from deprecated `min_periods` to `min_samples`.
- **WebSocket connect session leak**: Close the aiohttp session when WebSocket connect fails.
- **Binance book bridge bootstrap**: Register the book resync bridge only after a successful bootstrap.
- **Whitespace-only catalog search**: Treat whitespace-only search queries as empty.
- **Portal Python backend detection**: Detect the Python API backend via catalog/channels and metrics first; fall back to free `GET /api/v1/ready` 200 (Python readiness), then `GET /api/v1/health` 200, then admin payments including FastAPI JSON 404 when `ADMIN_API_KEY` is unset.
- **Payment refund on serve failure**: Restore paid status when market-data serve fails after payment CAS spend.
- **Multi-symbol OI exchange overwrite**: Keep multi-symbol open interest without clobbering exchange identity across symbols.
- **Read-only SQL query hardening**: Harden the bounded read-only SQL / lake query API endpoint.
- **Superchain identity and recovery state**: Fix superchain connector identity and per-exchange recovery state isolation.
- **Seen logs cursor advances**: Persist on-chain seen logs together with cursor advances so restarts do not reprocess.
- **IV fit without underlying price**: Skip IV surface fit when underlying price is missing instead of failing the fit path.
- **Gas–vol correlation asof align**: ASOF-align gas and vol series before correlation so mismatched timestamps do not skew results.
- **Null OI samples in aggregation**: Skip null open-interest samples during OI aggregation.

### Changed
- **CLI symbol resolution**: Resolve symbols via `client.resolve_symbols` for consistent catalog-backed lookup.
- **Bybit book resync deferred**: Shared book-sync helpers land for multi-venue use; Bybit `BookResyncBridge` wiring deferred (REST `u` aligns with `orderbook.1000` while the connector uses `orderbook.50`; recovery remains re-snapshot/re-subscribe).
- **Exchange list alignment**: Align CLI exchange lists with the factory registry.
- **CLI exchange lists via registry**: Collect help and interactive suggestions include `derive` and `superchain` via `list_exchanges()`.
- **Search docs**: Document search and discovery commands in the README.
- **REST API endpoint matrix**: README documents a brief `/api/v1/*` matrix covering ops/meta, catalog/discovery, market-data, query, derivatives, microstructure, options, and Base/risk routes.

## [0.1.044] - 2026-07-04
### Changed
- **High-Performance GUI Event Loop**: Resolved infinite paint loops in the PyQt6 visualizer caused by auto-range updates triggering recursive signal feedback. Added an update guard flag (`_updating_plots`) and disabled auto-range.
- **Throttled Updates**: Decreased QTimer frame update rate to 100ms for lightweight CPU execution (CPU consumption reduced from 199% to 0.6%).
- **Resilient Struct Ingestion**: Patched `msgspec.Struct` event property access in live WebSocket queue handlers to avoid `AttributeError` exceptions.
- **Unbounded Memory Protection**: Added order book depth dictionary trimming to retain only the top 200 bid/ask levels, preventing memory and CPU load leaks.
- **Blocked GUI Process**: Added `gui_process.join()` in the CLI launcher to prevent immediate parent interpreter shutdown and thread pool failures.

## [0.1.043] - 2026-07-09
### Added
- **Technical Analysis Indicators Engine**: Implemented SMA, EMA, RSI, MACD, and Bollinger Bands calculated using high-performance Polars operations.
- **CLI Subcommand (`indicators` command)**: Added a command to compute and display technical analysis indicators from resampled OHLCV bar data.
- **Client Resampling Interface**: Added the `resample` method to `CrypcodileClient`.
- **Unit Testing**: Implemented complete testing coverage for indicator calculations and CLI commands.
### Changed
- **Resilient Symbol Resolution**: Fixed perpetual symbol resolution in `basis` and the interactive visualizer commands when the database catalog is empty or lacks registered symbols.
- **Context-Aware Mapping**: Improved `resolve_input_symbols` to differentiate derivative-only channels (like `derivative_ticker` and `funding`) from spot channels, resolving `btcusdt` to `binance-usdm:BTCUSDT` for derivatives and `binance-spot:BTCUSDT` for spot.
- **Expanded Venue Support**: Normalized raw symbols for `binance-usdm` and `bybit` to support standard derivatives conventions.

## [0.1.042] - 2026-06-23
### Added
- **Base L2 Ecosystem Integrations**: Integrated asset registry, DEX pool event listeners, OP stack standardization, L1/L2 gas schemas, resilient async web3 client, BNS resolution, Farcaster sentiment correlation, smart wallet tagging, and Seamless/Aave lending logs.
- **Advanced On-Chain Ingest Engine**: Rust log decoder, dynamic basescan/sourcify ABI registry caching, node recovery rollback buffers, and MEV sandwich filter.
- **Advanced Analytics & Modeling**: Options Greeks solver, Lyra options chain builder, GMX/Synthetix position tracker, Open Interest aggregator, basis analyzer, and XGBoost funding rate predictor.

## [0.1.041] - 2026-06-20
### Added
- **Execution Slippage Estimator (`slippage` command)**: Added a command to walk bid/ask depth levels and compute Expected Execution Price (VWAP), Absolute Slippage (USD), and Percentage Slippage (%) from book snapshots.
- **Order Flow Imbalance (`ofi` command)**: Introduced a command calculating time-binned Order Flow Imbalance (OFI) metrics from historical bids/asks changes.
- **Whale Alerts Tracker (`whale-alerts` command)**: Added a tracker to filter and display trades and liquidations exceeding a USD threshold.
- **CLI & Shell Integration**: Integrated all three commands into the interactive `crypcodile shell` with symbol autocomplete support.
- **Unit Testing**: Implemented complete testing coverage for the new commands under `tests/analytics/test_analytics_new.py`.

## [0.1.040] - 2026-06-20
### Added
- **PyQt6 Bookmap Visualizer**: Introduced a high-performance native macOS graphical window showcasing log-scale order book depth heatmap, cumulative volume delta, vertical L2 depth profile sidebar, and volume-weighted trade bubble overlays.
- **Visual CLI Command & Shell Integration**: Integrated `bookmap` command to the main Crypcodile CLI and interactive prompt shell, running non-blocking background visual processes using multiprocessing and thread-safe WebSocket connections.
- **GUI and CLI Unit Testing**: Added automated unit tests under `tests/test_bookmap.py` and `tests/gui/test_bookmap_window.py` verifying data ingestion, layout integrity, and GUI event loop execution.

## [0.1.039] - 2026-06-18
### Changed
- **Query piped multiline**: Enabled non-interactive queries to read from stdin.
- **Non-interactive prompt bypass**: Added check to exit 1 if required parameters are missing in non-interactive environment.
- **Shell on non-TTY**: Enabled fallback to standard Python `input()` on non-TTY.
- **Shell subcommand exit resilience**: Allowed click.exceptions.Exit to be handled gracefully without crashing the shell.
- **Sparkline verification**: Filtered non-finite floats out from make_sparkline input.
- **Param selector validation**: Enhanced wizard checks for digit index selection and custom string selection.
- **Upgrade output capture**: Captured pip upgrade output and printed details on failure.
- **Semantic version comparison**: Used packaging.version.Version with try-except fallback.
- **Basis mutual exclusivity**: Enforced mutually exclusive options and implicit mode configuration for basis command.
- **Exception wrapping**: Wrapped client query and funding_apr to show clean error messages without DuckDB tracebacks.
- **Pruned option scans**: Optimized distinct scans by checking latest date partition directory first.
- **Safe timestamp formatting**: Wrapped options snapshot datetime conversion in try-except to avoid corrupt metadata crashes.
- **Uvicorn import check**: Handled missing uvicorn library with clean error in API server fallback.
- **Empty DataFrame export**: Built schema-rich empty Polars DataFrame based on msgspec fields for empty exports.

## [0.1.038] - 2026-06-18
### Changed
- **Premium UI/UX Design**: Overhauled dashboard look with glowing ambiance backdrops, Plus Jakarta Sans typography, and sleek card hovers.
- **SSE Connection Resilience**: Resolved infinite "Awaiting Price Feed Ticks" spinner when backend is offline by providing local simulation ticks fallback.
- **Transaction Debugger Fix**: Fixed missing payment_id in SSE verification payloads, enabling block confirmation steps to successfully complete (turn green).

## [0.1.037] - 2026-06-18
### Changed
- **Unified API Portal**: Integrated Node.js Express dashboard with Python FastAPI backend, serving identical static templates.
- **SSE Tick Feeds**: Added `/api/events` price tick support on python server.
- **Glassmorphic Design**: Overhauled stylesheet to adopt premium visuals, Outfit/Inter typography, and hover micro-animations.
- **E2E Compatibility**: Ensured full test compatibility for 117 E2E UI assertions.

## [0.1.013] - 2026-06-16
### Changed
- **Logo Mascot Design**: Updated the crocodile mascot logo to use a new, friendly side-profile design with scaled ridges.

---

## [0.1.012] - 2026-06-16
### Changed
- Release updates.

---

## [0.1.011] - 2026-06-16
### Changed
- Release updates.

---

## [0.1.010] - 2026-06-16
### Fixed
- **Logo Presentation**: Suppressed logo display on the `update` command screen.

---

## [0.1.009] - 2026-06-16
### Added
- **CLI Logo Display**: Configured the shaded crocodile logo to always be displayed when running the CLI interactively in TTY terminal environments. The logo output is routed to `sys.stderr` to keep command pipelining and data redirection of `stdout` clean and unpolluted.

---

## [0.1.008] - 2026-06-16
### Changed
- **Logo Mascot Refinement**: Updated the installer logo to use a premium, custom-shaded ASCII art representation of a crocodile as provided.

---

## [0.1.007] - 2026-06-16
### Changed
- **Mascot Styling**: Redesigned the crocodile logo to be a friendly, cute, cartoon-like chubby crocodile, removing all aggressive features and completely eliminating any resemblance to a weapon.

---

## [0.1.006] - 2026-06-16
### Changed
- **Logo Mascot Refinement**: Replaced the previous crocodile ASCII art with a clearer, more distinct horizontal crocodile design (featuring ridges, claws, and open jaws) to prevent any visual resemblance to a weapon.

---

## [0.1.005] - 2026-06-16
### Changed
- **Visual Theme & Logo**: Redesigned the installer branding to use a premium dark green theme. Integrated a crocodile ASCII art mascot above the text logo in the installation scripts.

---

## [0.1.004] - 2026-06-16
### Changed
- **Clean Installer Output**: Refactored `install.sh` and `install.ps1` to adopt a clean, minimal layout with a progress status checklist. All verbose terminal installation logs are redirected to a temporary file and only shown in case of a step failure.

---

## [0.1.003] - 2026-06-16
### Changed
- **CLI Update Presentation**: Cleaned up the `update` command output to show a minimal, premium status progress indicator and hide verbose pip installation logs from the user.

---

## [0.1.002] - 2026-06-16
### Added
- **Smart Update Verification**: The `crypcodile update` command now performs a remote version check against GitHub tags before downloading, warning users if they are already on the latest version. Included a `--force` flag to force reinstallation.

---

## [0.1.001] - 2026-06-16
### Added
- **`update` command**: Added the `crypcodile update` command to upgrade the CLI globally inside its virtual environment directly from GitHub.

### Changed
- **CLI Behavior**: Changed default behavior to show the help menu instead of printing "Missing command" when no subcommand is provided.
- **Dynamic Versioning**: Centralized versioning around package `__version__` across CLI, MCP, and API servers.

---

## [0.1.0] - 2026-06-15
### Added
- **Base L2 On-Chain Integration**: Fully integrated live polling and swap event decoding for **Aerodrome Finance** (Base's largest DEX) and **Uniswap V3 on Base**.
- **Model Context Protocol (MCP) Server**: Exposes standard AI-agent tools including `get_base_market_data` to fetch live price, reserves, and 1-hour volume.
- **Interactive Farcaster Frame**: Added an example Farcaster Frame server at `examples/farcaster_frame.py` for direct, interactive analytics inside Farcaster client feeds.
- **Streamlit Live Dashboard**: Added a premium frontend dashboard at `examples/base_dashboard.py` showcasing real-time pool metrics and price charts.
- **x402 Micropayment Protocol**: Added FastAPI endpoints gated by USDC transaction log verification on Base mainnet.

### Fixed
- Fixed critical race conditions in custom pools IPC disk IO using `asyncio.to_thread` for non-blocking file locking.
- Resolved head-of-line blocking in the polling loop by making RPC queries run concurrently.
- Fixed Streamlit `unsafe_allow_html` keyword argument naming.

---

## [0.0.9] - 2026-05-28
### Added
- **DuckDB Optimization**: Fine-tuned query engine for sub-millisecond execution times over historical Parquet files.
- **Multi-threaded IPC Dict**: Moved heavy file I/O operations out of the main asyncio event loop.
- **Ecosystem Integration**: Early beta integration with custom Telegram bots and Discord tickers.

### Changed
- Refactored options IV surface calculations for improved numerical stability under high volatility conditions.

---

## [0.0.5] - 2026-05-04
### Added
- **Centralized Exchanges (CEX)**: Added live WebSocket support and REST backfill connectors for **Bybit**, **OKX**, and **Coinbase**.
- **Schema Expansion**: Added standardized structs for `Liquidation` and `OpenInterest` channels.
- Comprehensive integration test suites checking exchange normalizer coverage.

---

## [0.0.2] - 2026-04-18
### Added
- **Parquet Storage Engine**: Implemented hive-partitioned zstd compression storage layer.
- **K-Way Merge Replay**: Reconstruct orderbook states deterministically from combined snapshot and delta files.

---

## [0.0.1] - 2026-04-04
### Added
- Initial prototype release.
- Core async WebSocket connector skeleton and standard `Record` schemas (`Trade`, `BookSnapshot`, `BookDelta`, `BookTicker`).
- Base connector for Deribit options and Binance spot/futures.
