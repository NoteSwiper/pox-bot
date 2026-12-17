# TODO.md

## Next up

### 1. Atomic economy transactions

- [ ] Start with `EconomyService.purchase()` and move purchase logic out of the Discord cog.
- [ ] Check funds and update the wallet, inventory and transaction history in one database transaction.
- [ ] Protect concurrent purchases with row locks or conditional updates. Two purchases competing for the last item’s price should yield one success.
- [ ] Avoid mutating cached users during a transaction. Invalidate affected entries after commit.
- [ ] Test rollback after inventory or history writes fail. Verify the wallet, inventory, history and cache stay consistent.
- [ ] Apply the same pattern to `sell()`, `deposit()`, `withdraw()` and `claim_daily()`. Test simultaneous daily claims.

### 2. Background tasks

- [ ] Add `TaskSupervisor.spawn()`, `cancel()`, `snapshot()` and `shutdown()` with named tasks and exception reporting.
- [ ] Cancel tasks when their extension unloads. Test shutdown with active workers and a timeout.
- [ ] Add bounded retries with backoff for restartable tasks and report repeated failures.

### 3. Discord responses and localization

- [ ] Add `InteractionResponder.success()` and `error()` for initial replies, deferred interactions and follow-ups.
- [ ] Test ephemeral replies and localized errors before migrating more cogs.
- [ ] Bind locale and key prefix once per command with `TranslationContext`. Pilot it in `/economy buy`.

### 4. Global chat delivery

- [ ] Share a bounded `DeliveryQueue` across broadcasts so concurrent messages respect one worker limit.
- [ ] Preserve message order per destination and isolate slow destinations.
- [ ] Define queue capacity, maximum message age, retry limits, duplicate handling and shutdown behavior.
- [ ] Test simultaneous broadcasts, full queues and unavailable destinations. Measure queue wait time and delivery failures.

### 5. Statistics and rendering

- [ ] Extract `StatisticsService` for activity queries and `ChartRenderer` for image generation.
- [ ] Reuse daily aggregates for `/stats top_activedays`. Test empty periods, tied counts and timezone boundaries.
- [ ] Use hourly counts for `/stats active_pattern` and label periods with incomplete historical coverage.
- [ ] Keep wordclouds on demand. Limit concurrent rendering and avoid retaining raw messages for statistics.

## Done

### Discord commands and guilds

- [x] Add `/stats wordcloud`
- [x] Add `/stats active_pattern`
- [x] Track daily activity and graph it with `/stats activity` (`597f77e`)
- [x] Add `/coinflip`
- [x] Add `/channel slowmode`
- [x] Rename `mass_delete` to `purge` (`887b3bd`)
- [x] Add category navigation to `/help` and paginate guild member lists (`aa8096f`, `db179e8`)
- [x] Support custom join and leave messages and guild audit logs (`1e5df70`, `c053a31`)

### Global chat and moderation

- [x] Dispatch messages asynchronously across guilds and add status, whitelist and delivery controls (`28f2aeb`, `93901bd`)
- [x] Create, look up and review global chat moderation cases (`32364db`)
- [x] Filter emoji spam and unsafe names, block mass mentions and disable broadcast pings (`811dbb9`, `4b84694`, `c222edb`)
- [x] Add anti-join and anti-message filters and accept user IDs for global bans (`c0d6c88`, `416bcf3`, `8c1fd9e`)
- [x] Fix gaps in data deletion and retention (`a8357ac`)

### Integrations and localization

- [x] Add Roblox profile and avatar lookups, Akinator and Open Cloud commands (`2607daf`, `75d8387`, `0985555`)
- [x] Add P2PQuake reports and earthquake early warnings (`1a926b4`, `b61d39e`)
- [x] Download and cache Piper voices and show preparation progress (`27e0009`, `ee34829`)
- [x] Build language options from locale metadata and localize country names (`81c0867`, `453f6ba`)
- [x] Add Japanese command translations and a translation style guide (`09cef26`, `f6a103c`)

### Runtime and testing

- [x] Centralize resource loading and add CLI configuration commands (`53b4453`, `73d183b`)
- [x] Add memory and disk caches and avoid copying the entire cache for lookups (`5997562`, `e49d11d`)
- [x] Batch metric counters by target and retain pending updates (`9788efd`)
- [x] Bound logging queues, make memory tracing optional and return a failure code on startup errors (`d7c436c`, `0a3d874`)
- [x] Expand core unit tests and report coverage in CI (`ee60830`, `962c470`)

## Work In Progress

- [ ] Improve nMarkov dialogue memory
  - [ ] Prevent duplicate dialogue entries
  - [ ] Improve similarity scoring
  - [ ] Add a configurable confidence threshold
  - [ ] Improve bot mention stripping
  - [ ] Track response usage frequency
  - [ ] Add dialogue statistics to `/chatbot status`
  - [ ] Weight responses by recency and penalize repetition within a conversation.
  - [ ] Evaluate Japanese tokenization and near-duplicate matching against sample dialogues.
  - [ ] Separate guild memories and respect user learning preferences and deletion requests.
- [ ] Integrate Pygent into the AI chatbot runtime
  - [x] Add the Pygent-backed OpenRouter adapter
  - [x] Add the Pygent-backed Ollama adapter
  - [x] Keep the existing ChatbotCog interface
  - [x] Include Pygent in `uv.lock` (`456a39c`)
  - [x] Use `LLM_CONFIG__PROVIDER_TYPE` for provider selection
  - [x] Test OpenRouter response generation, conversation history and error handling in `tests/llm/test_openrouter_retry.py`
  - [ ] Add integration tests for the chatbot runtime with OpenRouter and Ollama
  - [ ] Replace the legacy AI provider dependencies

## Planned

### Statistics and community

- [ ] Add `/stats heatmap` and `/stats streak` using daily activity counts.
- [ ] Generate private monthly and yearly `/stats wrapped` cards using permitted data.
- [ ] Add `/stats compare`, `/stats trends` and `/stats peak` with selectable periods.
- [ ] Track channel rankings, guild growth and emoji counts where enabled. Apply retention and deletion settings.
- [ ] Build a server timeline of milestones, anniversaries and monthly recaps.
- [ ] Add an opt-in PoxBot Passport with `/profile customize`, badges, titles and collectible backgrounds.
- [ ] Add `AchievementService`, `/achievement list` and community quests with limits on repetitive activity.

### Economy

Build on the transaction work above before adding new balance-changing commands.

- [ ] Implement `EconomyService.transfer()` for `/economy pay` and add item gifts.
- [ ] Add `/economy profile`, `/economy leaderboard` and `/economy networth`.
- [ ] Add weekly rewards, daily quests and cosmetic purchases to spend earned currency.
- [ ] Require both players to confirm `/economy trade` and recheck ownership at settlement.
- [ ] Design crafting, marketplace listings and timed auctions with cancellation and expiry handling.
- [ ] Add `/economy rob <user>`
- [ ] Add `/economy invest`

### Global chat and moderation

- [ ] Link message reports from the Discord context menu to moderation cases. Add appeals and case timelines.
- [ ] Add personal ignore controls, temporary delivery pauses and per-guild cooldowns.
- [ ] Synchronize edits and deletions across destinations. Recheck edited content before relaying it.
- [ ] Extend reply tracking across guilds and test replies to deleted messages.
- [ ] Add themed rooms, preferred languages, localized rules and opt-in translation.
- [ ] Show aggregate delivery health and chat statistics without exposing message content.

### Chatbot and AI

- [ ] Add `/chatbot memory` and `/chatbot forget` for inspecting and removing personal memories.
- [ ] Configure personality, model and response language per guild. Keep emergency and moderation text clear.
- [ ] Add `/chatbot usage` and `/chatbot feedback` to track request costs and response quality.
- [ ] Limit `/chatbot summarize` to messages the requester can read and that privacy settings permit.
- [ ] Test AI and TTS provider timeouts and fallback behavior when optional providers are unavailable.

### TTS, audio and MIDI

- [ ] Plan the transition from standalone `/tts` to `/tts generate` and update localized help.
- [ ] Add `/tts voices` and `/tts preview` for browsing and sampling voices.
- [ ] Add `/tts voice_preset`
- [ ] Add `/tts dictionary add <word> <pronounce>`
- [ ] Add `/tts queue`, `/tts skip`, `/tts stop` and opt-in automatic reading.
- [ ] Add audio normalization, waveform images and spectrograms.
- [ ] Add MIDI metadata, transposition and piano roll rendering.

### Earthquake notifications

- [ ] Add regional subscriptions, report history, maps and intensity filters.
- [ ] Show the source, timestamp and revision on alerts. Handle duplicate, revised and cancelled reports.
- [ ] Add source health checks and clearly labeled test notifications. Test reconnects and replayed events.

### Utilities and fun

- [ ] Add `/detect compatibility <user1> <user2>`
- [ ] Add playful aura cards and an opt-in activity-based sleep estimate.
- [ ] Add persistent reminders, ranked polls and timezone comparisons.
- [ ] Add Minecraft skin previews and public Roblox profile comparisons.
- [ ] Add image palette extraction, pixelation and ASCII art.

### Performance and operations

- [ ] Benchmark event-loop latency, peak memory and worker wait times during chart, MIDI and TTS workloads.
- [ ] Add `get_or_load()` to coalesce concurrent cache misses. Test failures and invalidation during loads.
- [ ] Track cache hits, misses and evictions. Set memory budgets and expiration policies per cache.
- [ ] Review slow query plans and pool utilization before adding indexes or batching more writes.
- [ ] Use cursor pagination for large histories and test database operations on supported backends.
- [ ] Schedule retention cleanup and verify privacy deletion across aggregates, caches and new features.
- [ ] Add owner-only diagnostics for tasks, queues, cache usage, database health and providers. Exclude personal data and credentials.
- [ ] Test startup with optional integrations offline and keep unrelated commands available.

### Code style, tests and documentation

- [ ] Keep Discord cogs focused on input and responses. Move reusable rules into feature services and queries into repositories.
- [ ] Return typed results such as `PurchaseResult` and use domain errors such as `InsufficientBalanceError`.
- [ ] Document `get_*`, `require_*`, `get_or_create_*` and `fetch_*` conventions, including missing-record behavior.
- [ ] Validate translation keys and placeholder parity in CI. Check localized command descriptions and choices.
- [ ] Document `uv run pyright` for type checking and `uv run ruff format --check .` for formatting.
- [ ] Report coverage by feature and prioritize untested failure paths toward the project’s 80%+ goal.
- [ ] Generate command documentation and `file-structure.md` from the project. Check for drift in CI.
- [ ] Generate release notes from Conventional Commits.

## Longer-term projects and experiments

- [ ] Add Matrix support through a shared `ChatPlatform` interface for sending, editing and deleting messages. Start with help and preferences.
- [ ] Pilot opt-in Discord–Matrix rooms once identity mapping, moderation and deletion behavior are defined.
- [ ] Prototype a TypeScript dashboard for guild settings, welcome previews and statistics backed by Python services.
- [ ] Compare nMarkov, stored replies and opt-in LLM fallback using response quality, latency and request cost.
- [ ] Trial an internal `EventBus` for achievements and announcements after successful commits.
- [ ] Evaluate a feature registry for optional extensions and a provider registry for AI and TTS engines.
- [ ] Profile text matching and MIDI processing before trying Rust with PyO3 and maturin. Compare runtime, memory and packaging costs against Python.
