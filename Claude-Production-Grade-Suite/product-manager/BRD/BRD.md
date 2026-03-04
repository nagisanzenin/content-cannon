# Business Requirements Document (BRD)

## Product: Content Cannon

### 1. Executive Summary

Content Cannon is a fully local CLI tool that automates cross-platform content distribution. Given a topic (project, blog post, product launch), it researches the subject, generates platform-tailored content matching each site's culture and audience expectations, and mass-publishes across 10+ prominent developer/tech platforms. The system runs entirely on the user's machine — no cloud, no SaaS, no subscriptions.

The core differentiator is **culture-aware content generation** — each platform adapter understands the community's tone, formatting norms, anti-shill rules, and audience expectations, producing content that feels native rather than spammy.

### 2. Business Objectives

| Objective | Metric | Target |
|-----------|--------|--------|
| Platform coverage | Supported platforms | 10+ at launch |
| Content quality | Native-feeling posts per platform | >90% pass manual review |
| Time savings | Minutes from topic to all-platform publish | <5 minutes |
| Reach | Total potential audience across platforms | 50M+ combined |
| Adaptability | Support new platforms | <30 min to add adapter |

### 3. Functional Requirements

#### 3.1 Core Engine (P0)

**FR-001**: Accept a topic input via CLI — project URL, markdown file, or free-text description. Parse and extract key facts, features, and value propositions.

**FR-002**: Research the topic using web search and local file analysis to build a comprehensive knowledge base about the subject before generating content.

**FR-003**: Generate platform-specific content for each configured platform, respecting:
- Character/length limits
- Formatting conventions (Markdown, HTML, plain text, threads)
- Tone and voice (technical, casual, professional, storytelling)
- Anti-shill rules and self-promotion guidelines
- Tag/category conventions
- Title formatting norms

**FR-004**: Preview all generated content before publishing — show each platform's content in terminal with diff-style formatting.

**FR-005**: Publish to all configured platforms in a single command, with per-platform success/failure reporting.

**FR-006**: Support dry-run mode — generate and preview content without publishing.

#### 3.2 Platform Adapters (P0)

**FR-010**: API-based adapters for platforms with write APIs:
- Reddit (PRAW — text/link posts to configurable subreddits)
- Dev.to (REST — full articles with tags)
- Twitter/X (v2 — tweets and threads)
- LinkedIn (REST — professional posts)
- Hashnode (GraphQL — blog articles)
- Medium (legacy token or import — articles)

**FR-011**: Browser-based adapters for platforms without write APIs:
- Hacker News (Playwright — Show HN / link submissions)
- Product Hunt (Playwright — launch prep content)
- Lobsters (Playwright — link submissions)
- IndieHackers (Playwright — text posts)

**FR-012**: Each adapter implements a common interface:
```
Adapter.authenticate(credentials)
Adapter.generate_content(topic_knowledge, platform_config) -> Content
Adapter.preview(content) -> FormattedPreview
Adapter.publish(content) -> Result(success, url, error)
Adapter.validate_credentials() -> bool
```

**FR-013**: Platform configuration via YAML file:
```yaml
platforms:
  reddit:
    enabled: true
    subreddits: [programming, SideProject, ClaudeAI]
    post_type: text  # or link
  devto:
    enabled: true
    tags: [opensource, ai, productivity]
  twitter:
    enabled: true
    thread: true  # auto-thread if content > 280 chars
```

#### 3.3 Content Generation (P0)

**FR-020**: Use LLM (Claude API or local model via Ollama) to generate content. User configures which LLM provider to use.

**FR-021**: Culture profiles per platform — each adapter ships with a culture guide:
- Target audience description
- Tone examples (3-5 real examples of well-received posts)
- Anti-patterns (what gets downvoted/flagged)
- Formatting rules
- Optimal posting times (optional)

**FR-022**: Content templates per platform — structured prompts that produce platform-native content:
- Reddit: "Show HN"-style factual title + conversational body
- Dev.to: Tutorial/announcement with code blocks and tags
- Twitter: Hook tweet + thread with key points
- LinkedIn: Professional storytelling with bullet points
- Hashnode: Technical blog post with canonical URL
- HN: Minimal factual title + optional "Show HN" prefix

**FR-023**: Support for canonical URL — set the original source URL so cross-posted content links back.

#### 3.4 Credential Management (P1)

**FR-030**: Store platform credentials locally in encrypted file (not plain text).

**FR-031**: CLI commands to add/remove/verify credentials per platform:
```
content-cannon auth add reddit
content-cannon auth verify twitter
content-cannon auth list
```

**FR-032**: Support environment variables as credential source (for CI/automation).

#### 3.5 Campaign Management (P1)

**FR-040**: Save campaigns — a campaign is a topic + generated content + publish results. Stored locally in JSON/YAML.

**FR-041**: Re-run campaigns — regenerate content for specific platforms or republish failed platforms.

**FR-042**: Campaign history — view past campaigns with publish timestamps and URLs.

**FR-043**: Scheduling — queue a campaign for future publish (cron-based or daemon).

#### 3.6 Extensibility (P2)

**FR-050**: Plugin system for adding new platform adapters without modifying core code.

**FR-051**: Custom culture profiles — users can override or create platform culture guides.

**FR-052**: Hook system — pre-publish and post-publish hooks for custom workflows.

### 4. Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Runs locally | No cloud dependencies (except platform APIs and optional LLM API) |
| Startup time | < 2 seconds |
| Publish latency | < 30 seconds for all platforms (parallel) |
| Python version | 3.11+ |
| Dependencies | Minimal — no heavy frameworks |
| Security | Credentials encrypted at rest, never logged |
| Offline mode | Content generation works with local LLM (Ollama) |

### 5. User Stories

**US-001**: As a developer, I want to promote my new open-source project across all major platforms in under 5 minutes so I can maximize launch day reach.

**US-002**: As a content creator, I want each post tailored to the platform's culture so my content doesn't feel like spam and gets genuine engagement.

**US-003**: As a developer, I want to preview all generated content before publishing so I can review and tweak platform-specific messages.

**US-004**: As a developer, I want to add my API keys once and have them securely stored so I don't have to re-enter them every time.

**US-005**: As a developer, I want a dry-run mode so I can see what would be published without actually posting.

**US-006**: As a developer, I want to re-run a campaign for platforms that failed so I don't have to regenerate content for successful ones.

**US-007**: As a developer, I want to add new platforms by creating a simple adapter file so the tool grows with the ecosystem.

**US-008**: As a developer, I want the tool to work with local LLMs (Ollama) so I'm not dependent on cloud APIs for content generation.

**US-009**: As a developer, I want to configure which subreddits, tags, and settings per platform via a YAML config so I can customize targeting.

**US-010**: As a developer, I want to use this for any project/post — not just one specific topic — so it's a reusable tool in my workflow.

### 6. Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-001 | CLI accepts topic input (URL, file, or text) and generates platform-specific content for 10+ platforms |
| AC-002 | Each platform's content matches its culture profile (reviewed by human) |
| AC-003 | API adapters successfully publish to Reddit, Dev.to, Twitter, LinkedIn, Hashnode |
| AC-004 | Browser adapters successfully publish to Hacker News, Product Hunt (with valid session) |
| AC-005 | Credentials stored encrypted, never appear in logs or terminal output |
| AC-006 | Dry-run mode shows all content without publishing |
| AC-007 | Failed platform publishes can be retried without regenerating successful ones |
| AC-008 | New adapter can be added in <30 minutes following the plugin template |
| AC-009 | Works with both Claude API and local Ollama for content generation |
| AC-010 | All 10 platforms publish in parallel, total time <30 seconds |

### 7. Out of Scope (V1)

- Web UI or dashboard
- Analytics/engagement tracking after posting
- Auto-scheduling based on optimal posting times
- A/B testing of content variants per platform
- Image/video generation for posts
- Comment monitoring/reply automation

### 8. Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Platform API changes | Medium | High | Adapter pattern isolates changes |
| Rate limiting / bans | Medium | High | Configurable delays, dry-run default |
| Anti-shill detection | High | Medium | Culture-aware generation, human review step |
| Browser automation breakage | High | Medium | Playwright with retry, fallback to manual |
| Credential exposure | Low | Critical | Encryption at rest, env var support, no logging |
| LLM hallucination in content | Medium | Medium | Preview + human review before publish |

### 9. Success Metrics

- **Primary**: One command, all platforms published, <5 minutes total
- **Quality**: >90% of generated content passes human "would I post this?" review
- **Reliability**: >95% publish success rate across API adapters
- **Reusability**: Used for 3+ different topics/projects within first month
