# Execution Plan

**Project:** Content Cannon — Local Content Distribution System
**Estimated Phases:** 10 of 12 (skip Frontend, include Data Scientist)

## Domain Research Summary

### Platforms with Write APIs (Direct HTTP adapters)
- **Reddit**: PRAW library, `subreddit.submit()`, 60 req/min, OAuth2 app registration
- **Dev.to**: REST `POST /api/articles`, API key auth, max 4 tags, markdown body
- **Twitter/X**: Free tier 1,500 tweets/month, OAuth 1.0a, read+write permissions
- **LinkedIn**: OAuth 2.0, `w_member_social` scope, limited basic access
- **Hashnode**: GraphQL API at `api.hashnode.com`, token auth, publish articles
- **Medium**: Integration token (legacy — no new tokens issued); Medium Import is fallback

### Platforms Requiring Browser Automation
- **Hacker News**: Read-only API, no submit endpoint → Playwright/Selenium
- **Product Hunt**: GraphQL read-only by default, write requires special access → browser
- **Lobsters**: No public API, invite-only → browser automation
- **IndieHackers**: No API → browser automation

## Pipeline Configuration
- [x] Phase 1: Product Manager — REQUIRED
- [x] Phase 2: Solution Architect — REQUIRED
- [x] Phase 3a: Software Engineer — REQUIRED
- [ ] Phase 3b: Frontend Engineer — SKIP (CLI tool, no UI)
- [x] Phase 4: QA Engineer — REQUIRED
- [x] Phase 5a: Security Engineer — REQUIRED (credential management critical)
- [x] Phase 5b: Code Reviewer — REQUIRED
- [x] Phase 6: DevOps — REQUIRED (Docker for local deployment)
- [x] Phase 7: SRE — REQUIRED (rate limiting, retry logic)
- [x] Phase 7b: Data Scientist — YES (LLM-powered content generation)
- [x] Phase 8: Technical Writer — REQUIRED
- [x] Phase 9: Skill Maker — RECOMMENDED

## Parallelization
- Phase 3a only (no frontend)
- Phases 5a + 5b can run in parallel

## Approval Gates (User Input Required)
1. After Phase 1: BRD approval
2. After Phase 2: Architecture approval
3. After Phase 7: Production readiness approval

## Everything Else: Fully Autonomous
