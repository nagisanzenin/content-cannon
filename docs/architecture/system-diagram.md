# System Diagrams — Content Cannon

## 1. High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CONTENT CANNON                              │
│                                                                     │
│  ┌──────────┐    ┌──────────────┐    ┌────────────────────────────┐ │
│  │          │    │              │    │     ADAPTER LAYER          │ │
│  │   CLI    │───>│    CORE      │───>│                            │ │
│  │  Layer   │    │   ENGINE     │    │  ┌──────────────────────┐  │ │
│  │          │    │              │    │  │    API ADAPTERS       │  │ │
│  │ - fire   │    │ - Topic      │    │  │                      │  │ │
│  │ - preview│    │   Parser     │    │  │  Reddit   (PRAW)     │  │ │
│  │ - auth   │    │ - Content    │    │  │  Dev.to   (REST)     │  │ │
│  │ - config │    │   Generator  │    │  │  Twitter  (REST v2)  │  │ │
│  │ - campgn │    │ - Publisher  │    │  │  LinkedIn (REST)     │  │ │
│  │ - platfm │    │ - Campaign   │    │  │  Hashnode (GraphQL)  │  │ │
│  │          │    │   Manager    │    │  │  Medium   (REST)     │  │ │
│  └──────────┘    └──────┬───────┘    │  └──────────────────────┘  │ │
│       │                 │            │                            │ │
│       │                 │            │  ┌──────────────────────┐  │ │
│       │                 │            │  │  BROWSER ADAPTERS    │  │ │
│       │                 │            │  │                      │  │ │
│       │                 │            │  │  HN         (PW)     │  │ │
│       │                 │            │  │  ProductHunt(PW)     │  │ │
│       │                 │            │  │  Lobsters   (PW)     │  │ │
│       │                 │            │  │  IndieHack  (PW)     │  │ │
│       │                 │            │  └──────────────────────┘  │ │
│       │                 │            │                            │ │
│       │                 │            │  ┌──────────────────────┐  │ │
│       │                 │            │  │  PLUGIN ADAPTERS     │  │ │
│       │                 │            │  │  (entry_points)      │  │ │
│       │                 │            │  └──────────────────────┘  │ │
│       │                 │            └────────────────────────────┘ │
│       │                 │                                          │
│  ┌────▼─────┐    ┌──────▼───────┐    ┌────────────────────────┐    │
│  │          │    │              │    │                        │    │
│  │  AUTH    │    │     LLM      │    │   CONFIG & STATE       │    │
│  │ MODULE   │    │   PROVIDER   │    │                        │    │
│  │          │    │              │    │  config.yaml           │    │
│  │ Fernet   │    │ ┌──────────┐ │    │  culture_profiles/     │    │
│  │ encrypt  │    │ │ Claude   │ │    │  templates/            │    │
│  │          │    │ │ API      │ │    │  campaigns/*.json      │    │
│  │ creds.enc│    │ ├──────────┤ │    │  credentials.enc       │    │
│  │ env vars │    │ │ Ollama   │ │    │                        │    │
│  │          │    │ │ (local)  │ │    │                        │    │
│  └──────────┘    │ └──────────┘ │    └────────────────────────┘    │
│                  └──────────────┘                                   │
└─────────────────────────────────────────────────────────────────────┘

PW = Playwright
```

---

## 2. Content Generation Flow

```
    INPUT                    PROCESSING                        OUTPUT
    ─────                    ──────────                        ──────

┌──────────┐
│  Topic   │    ┌────────────────────┐
│  Input   │───>│  TOPIC PARSER      │
│          │    │                    │    ┌────────────────┐
│ - URL    │    │  Extract:          │───>│ TopicKnowledge │
│ - File   │    │  - key facts       │    │                │
│ - Text   │    │  - features        │    │ - facts[]      │
│          │    │  - value props     │    │ - features[]   │
└──────────┘    │  - target audience │    │ - value_props[]│
                └────────────────────┘    │ - audience     │
                         │                │ - urls[]       │
                         │ (uses LLM)     └───────┬────────┘
                         ▼                        │
                ┌────────────────────┐            │
                │  LLM PROVIDER      │            │
                │                    │            │
                │  System Prompt:    │            │
                │  "Extract key      │            │
                │   facts from..."   │            │
                └────────────────────┘            │
                                                  │
                                                  ▼
         ┌────────────────────────────────────────────────────────┐
         │              CONTENT GENERATOR (per platform)          │
         │                                                        │
         │  For each enabled platform:                            │
         │                                                        │
         │  ┌──────────────┐  ┌────────────────┐  ┌───────────┐  │
         │  │ Culture      │  │ Content        │  │ Platform  │  │
         │  │ Profile      │  │ Template       │  │ Config    │  │
         │  │              │  │                │  │           │  │
         │  │ - tone       │  │ - structure    │  │ - tags    │  │
         │  │ - examples   │  │ - format rules │  │ - limits  │  │
         │  │ - anti-      │  │ - char limits  │  │ - targets │  │
         │  │   patterns   │  │ - sections     │  │           │  │
         │  └──────┬───────┘  └───────┬────────┘  └─────┬─────┘  │
         │         │                  │                  │         │
         │         └──────────────────┼──────────────────┘         │
         │                           │                             │
         │                           ▼                             │
         │                  ┌─────────────────┐                    │
         │                  │   LLM PROVIDER  │                    │
         │                  │                 │                    │
         │                  │  System: culture│                    │
         │                  │  + template     │                    │
         │                  │                 │                    │
         │                  │  User: topic    │                    │
         │                  │  knowledge +    │                    │
         │                  │  platform config│                    │
         │                  └────────┬────────┘                    │
         │                           │                             │
         │                           ▼                             │
         │                  ┌─────────────────┐                    │
         │                  │ GeneratedContent│                    │
         │                  │                 │                    │
         │                  │ - title         │                    │
         │                  │ - body          │                    │
         │                  │ - tags[]        │                    │
         │                  │ - metadata{}    │                    │
         │                  │ - format        │                    │
         │                  └─────────────────┘                    │
         └────────────────────────────────────────────────────────┘

         Result: dict[platform_name, GeneratedContent]
         (one GeneratedContent per enabled platform)
```

---

## 3. Publishing Flow

```
┌───────────────────────┐
│   PUBLISH ENGINE      │
│                       │
│   Input:              │
│   - adapters[]        │
│   - contents{}        │
│   - campaign_id       │
└───────────┬───────────┘
            │
            │  asyncio.gather()
            │
            ├──────────────────────────────────────────────────┐
            │                                                  │
    ┌───────▼───────┐  ┌──────────────┐  ┌──────────────┐     │
    │  API POOL     │  │  API POOL    │  │  API POOL    │     │
    │  (unbounded)  │  │  (unbounded) │  │  (unbounded) │     │
    │               │  │              │  │              │     │
    │  Reddit       │  │  Dev.to      │  │  Twitter     │     │
    │  ┌─────────┐  │  │  ┌────────┐  │  │  ┌────────┐  │     │
    │  │ auth()  │  │  │  │ auth() │  │  │  │ auth() │  │     │
    │  │ publish│  │  │  │publish │  │  │  │publish │  │     │
    │  └────┬────┘  │  │  └───┬────┘  │  │  └───┬────┘  │     │
    │       │       │  │      │       │  │      │       │     │
    └───────┼───────┘  └──────┼───────┘  └──────┼───────┘     │
            │                 │                 │              │
            │                 │                 │              │
    ┌───────▼─────────────────▼─────────────────▼──────┐       │
    │              RESULTS COLLECTOR                    │       │
    │                                                   │       │
    │   LinkedIn ──────► PublishResult(ok, url)         │       │
    │   Hashnode ──────► PublishResult(ok, url)         │       │
    │   Medium ────────► PublishResult(ok, url)         │       │
    └───────────────────────────┬───────────────────────┘       │
                                │                              │
            ┌───────────────────┼──────────────────────────────┘
            │                   │
    ┌───────▼───────┐           │
    │ BROWSER POOL  │           │
    │ (semaphore=2) │           │
    │               │           │
    │  ┌──────────┐ │           │
    │  │ Slot 1:  │ │           │
    │  │ HN       │ │           │
    │  │ then     │ │           │
    │  │ Lobsters │ │           │
    │  ├──────────┤ │           │
    │  │ Slot 2:  │ │           │
    │  │ PH       │ │           │
    │  │ then     │ │           │
    │  │ IndieH   │ │           │
    │  └────┬─────┘ │           │
    │       │       │           │
    └───────┼───────┘           │
            │                   │
            ▼                   ▼
    ┌───────────────────────────────────┐
    │        CAMPAIGN RECORD            │
    │                                   │
    │  campaign_id: "abc123"            │
    │  topic: "My New Project"          │
    │  results:                         │
    │    reddit:    {ok, url, 2.3s}     │
    │    devto:     {ok, url, 1.8s}     │
    │    twitter:   {ok, url, 1.2s}     │
    │    linkedin:  {ok, url, 2.1s}     │
    │    hashnode:  {ok, url, 1.5s}     │
    │    medium:    {ok, url, 2.0s}     │
    │    hn:        {ok, url, 4.5s}     │
    │    ph:        {FAIL, err, 8.2s}   │
    │    lobsters:  {ok, url, 3.8s}     │
    │    indiehack: {ok, url, 5.1s}     │
    │                                   │
    │  Saved to: campaigns/abc123.json  │
    └───────────────────────────────────┘
```

---

## 4. Credential Management Flow

```
                    ┌─────────────────────────────────┐
                    │     CREDENTIAL SOURCES           │
                    │                                  │
                    │  Priority (highest to lowest):   │
                    │                                  │
                    │  1. Environment Variables         │
                    │     CC_REDDIT_CLIENT_ID          │
                    │     CC_REDDIT_CLIENT_SECRET      │
                    │     CC_TWITTER_API_KEY           │
                    │     ...                          │
                    │                                  │
                    │  2. Encrypted Store              │
                    │     ~/.content-cannon/           │
                    │       credentials.enc            │
                    │                                  │
                    └────────────────┬────────────────┘
                                     │
                                     ▼
┌───────────────────────────────────────────────────────────────┐
│                    CREDENTIAL STORE                           │
│                                                               │
│   ┌──────────────────────────────────────────────────────┐    │
│   │  config init                                         │    │
│   │                                                      │    │
│   │  1. Generate Fernet key (32 bytes, URL-safe base64)  │    │
│   │  2. Write to ~/.content-cannon/master.key (0600)     │    │
│   │  3. Create empty credentials.enc                     │    │
│   └──────────────────────────────────────────────────────┘    │
│                                                               │
│   ┌──────────────────────────────────────────────────────┐    │
│   │  auth add <platform>                                 │    │
│   │                                                      │    │
│   │  1. Prompt for platform-specific fields               │    │
│   │     (interactive, masked input)                       │    │
│   │                                                      │    │
│   │     Reddit: client_id, client_secret,                │    │
│   │             username, password                        │    │
│   │     Dev.to: api_key                                  │    │
│   │     Twitter: api_key, api_secret,                    │    │
│   │              access_token, access_secret             │    │
│   │     LinkedIn: access_token                           │    │
│   │     Hashnode: api_token                              │    │
│   │     Medium: integration_token                        │    │
│   │     HN: username, password                           │    │
│   │     PH: email, password                              │    │
│   │     Lobsters: email, password                        │    │
│   │     IndieHackers: email, password                    │    │
│   │                                                      │    │
│   │  2. Read master.key                                  │    │
│   │  3. Decrypt existing credentials.enc                 │    │
│   │  4. Merge new credentials                            │    │
│   │  5. Re-encrypt and write credentials.enc (0600)      │    │
│   └──────────────────────────────────────────────────────┘    │
│                                                               │
│   ┌──────────────────────────────────────────────────────┐    │
│   │  auth verify <platform>                              │    │
│   │                                                      │    │
│   │  1. Load credentials (env vars > encrypted store)    │    │
│   │  2. Instantiate platform adapter                     │    │
│   │  3. Call adapter.validate_credentials()              │    │
│   │  4. Report: "Reddit: valid" or "Reddit: INVALID      │    │
│   │     (401 Unauthorized)"                              │    │
│   └──────────────────────────────────────────────────────┘    │
│                                                               │
│   ┌──────────────────────────────────────────────────────┐    │
│   │  RUNTIME CREDENTIAL RESOLUTION                       │    │
│   │                                                      │    │
│   │  def resolve(platform, field):                       │    │
│   │      env_key = f"CC_{platform}_{field}".upper()      │    │
│   │      if env_key in os.environ:                       │    │
│   │          return os.environ[env_key]                   │    │
│   │      store = decrypt(credentials.enc)                │    │
│   │      return store[platform][field]                    │    │
│   │                                                      │    │
│   │  NOTE: credentials NEVER appear in:                  │    │
│   │  - Log output                                        │    │
│   │  - Terminal display                                  │    │
│   │  - Campaign JSON files                               │    │
│   │  - Error messages                                    │    │
│   └──────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────┘

File System Layout:

~/.content-cannon/
├── master.key          (0600)  Fernet key, 44 bytes base64
├── credentials.enc     (0600)  Encrypted JSON blob
├── config.yaml         (0644)  User configuration
├── campaigns/                  Campaign state files
│   ├── 2026-03-04_abc123.json
│   └── ...
└── browser_state/              Playwright persistent contexts
    ├── hn/
    ├── producthunt/
    ├── lobsters/
    └── indiehackers/
```

---

## 5. Plugin Loading Flow

```
                        APPLICATION STARTUP
                              │
                              ▼
                ┌─────────────────────────────┐
                │    ADAPTER REGISTRY          │
                │    AdapterRegistry.init()    │
                └──────────────┬──────────────┘
                               │
                ┌──────────────┼──────────────┐
                │              │              │
                ▼              ▼              ▼
     ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐
     │  STEP 1:     │  │  STEP 2:     │  │  STEP 3:         │
     │  Scan API    │  │  Scan Browser│  │  Load Entry      │
     │  Adapters    │  │  Adapters    │  │  Points          │
     │              │  │              │  │                  │
     │  adapters/   │  │  adapters/   │  │  group:          │
     │    api/      │  │    browser/  │  │  content_cannon  │
     │              │  │              │  │  .adapters       │
     └──────┬───────┘  └──────┬───────┘  └────────┬─────────┘
            │                 │                   │
            ▼                 ▼                   ▼
     ┌──────────────────────────────────────────────────────┐
     │  For each module found:                              │
     │                                                      │
     │  1. Import the module                                │
     │  2. Check for 'Adapter' attribute                    │
     │  3. Verify Adapter is subclass of BaseAdapter        │
     │  4. Read Adapter.platform_name                       │
     │  5. Register in _adapters dict                       │
     │                                                      │
     │  If conflict (duplicate platform_name):              │
     │    Plugin overrides built-in (last-write-wins)       │
     │    Log warning: "Plugin X overrides built-in Y"      │
     └──────────────────────────┬───────────────────────────┘
                                │
                                ▼
     ┌──────────────────────────────────────────────────────┐
     │  ADAPTER REGISTRY (populated)                        │
     │                                                      │
     │  {                                                   │
     │    "reddit":       RedditAdapter,                    │
     │    "devto":        DevtoAdapter,                     │
     │    "twitter":      TwitterAdapter,                   │
     │    "linkedin":     LinkedInAdapter,                  │
     │    "hashnode":     HashnodeAdapter,                  │
     │    "medium":       MediumAdapter,                    │
     │    "hn":           HackerNewsAdapter,                │
     │    "producthunt":  ProductHuntAdapter,               │
     │    "lobsters":     LobstersAdapter,                  │
     │    "indiehackers": IndieHackersAdapter,              │
     │    "myplatform":   MyPluginAdapter,     # plugin     │
     │  }                                                   │
     └──────────────────────────────────────────────────────┘

     ┌──────────────────────────────────────────────────────┐
     │  USAGE                                               │
     │                                                      │
     │  # Get all enabled adapters for a fire command       │
     │  for name, cls in AdapterRegistry.all().items():     │
     │      if config.platforms[name].enabled:              │
     │          adapter = cls()                              │
     │          await adapter.authenticate(creds[name])     │
     │          adapters.append(adapter)                     │
     │                                                      │
     │  # Get a specific adapter                            │
     │  cls = AdapterRegistry.get("reddit")                │
     │  adapter = cls()                                     │
     └──────────────────────────────────────────────────────┘


PLUGIN DEVELOPER WORKFLOW
─────────────────────────

1. Create a new Python package:

   my-cc-mastodon/
   ├── pyproject.toml
   └── src/my_cc_mastodon/
       ├── __init__.py
       └── adapter.py

2. Implement the adapter:

   # adapter.py
   from content_cannon.adapters.base import APIAdapter

   class Adapter(APIAdapter):
       platform_name = "mastodon"
       # ... implement abstract methods ...

3. Register via entry_points in pyproject.toml:

   [project.entry-points."content_cannon.adapters"]
   mastodon = "my_cc_mastodon.adapter:Adapter"

4. Add culture profile:

   culture_profiles/mastodon.yaml

5. Install:

   pip install my-cc-mastodon

6. Verify:

   content-cannon platforms list
   # Shows: mastodon (plugin) ✓
```

---

## 6. Request Lifecycle — Complete `fire` Command

```
content-cannon fire "My Awesome Project" --platforms=reddit,devto,hn --dry-run

    │
    ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 1. CLI PARSING (Click)                                              │
│    - Parse topic: "My Awesome Project"                               │
│    - Parse platforms: ["reddit", "devto", "hn"]                      │
│    - Parse flags: dry_run=True                                       │
│    - Load config: ~/.content-cannon/config.yaml                      │
│    - Validate: all requested platforms exist and are configured      │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 2. CREDENTIAL LOADING                                               │
│    - Resolve credentials for each platform (env vars > store)        │
│    - Instantiate adapters                                            │
│    - Call authenticate() on each                                     │
│    - Skip auth for dry-run? No — still validate credentials          │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 3. TOPIC PARSING                                                    │
│    - Input: "My Awesome Project"                                     │
│    - If URL: fetch page, extract content                             │
│    - If file path: read file                                         │
│    - Send to LLM with extraction prompt                              │
│    - Output: TopicKnowledge(facts, features, value_props, audience)  │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 4. CONTENT GENERATION (parallel per platform)                       │
│    - For each platform:                                              │
│      - Load culture_profile (YAML)                                   │
│      - Load content_template (YAML)                                  │
│      - Load platform_config (from config.yaml)                       │
│      - Build LLM prompt: system(culture+template) + user(topic)     │
│      - Call LLM provider.generate()                                  │
│      - Parse response into GeneratedContent                          │
│    - Output: dict[platform_name, GeneratedContent]                   │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 5. PREVIEW (always shown)                                           │
│    - For each platform:                                              │
│      - Call adapter.preview(content) -> Rich Panel                   │
│      - Display in terminal with syntax highlighting                  │
│    - Show character counts, tag lists, metadata                      │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
                             ┌─────┴─────┐
                             │ dry_run?  │
                             └─────┬─────┘
                            yes/   │   \no
                           /       │    \
                          ▼        │     ▼
                  ┌────────────┐   │   ┌────────────────────────────┐
                  │ "Dry run   │   │   │ 6. PUBLISH (parallel)     │
                  │  complete. │   │   │    asyncio.gather()        │
                  │  No posts  │   │   │    API: unbounded          │
                  │  created." │   │   │    Browser: semaphore(2)   │
                  └────────────┘   │   │                            │
                                   │   │    Each adapter.publish()  │
                                   │   │    -> PublishResult         │
                                   │   └────────────┬───────────────┘
                                   │                │
                                   │                ▼
                                   │   ┌────────────────────────────┐
                                   │   │ 7. RESULTS                │
                                   │   │    - Display results table │
                                   │   │    - Save campaign JSON    │
                                   │   │    - Show retry command    │
                                   │   │      for any failures      │
                                   │   └────────────────────────────┘
                                   │
                                   ▼
                          ┌────────────────┐
                          │ 8. CAMPAIGN    │
                          │    SAVE        │
                          │                │
                          │  campaigns/    │
                          │  <id>.json     │
                          │                │
                          │  Includes:     │
                          │  - topic       │
                          │  - all content │
                          │  - all results │
                          │  - timestamps  │
                          └────────────────┘
```

---

## 7. Data Flow Summary

```
                    PERSISTENT STORAGE
                    ──────────────────

  ~/.content-cannon/
  │
  ├── config.yaml ──────────────► PlatformConfig (Pydantic)
  │                                LLMConfig (Pydantic)
  │
  ├── master.key ───────────────► Fernet key (bytes)
  │
  ├── credentials.enc ──────────► Credentials (dict)
  │                                Decrypt → JSON → dict[platform, fields]
  │
  ├── campaigns/
  │   └── *.json ───────────────► Campaign (Pydantic)
  │                                TopicKnowledge + GeneratedContent[] + PublishResult[]
  │
  └── browser_state/
      └── <platform>/ ──────────► Playwright StorageState (cookies, localStorage)

  culture_profiles/
  └── <platform>.yaml ──────────► CultureProfile (Pydantic)

  templates/
  └── <platform>.yaml ──────────► ContentTemplate (prompt structure)
```
