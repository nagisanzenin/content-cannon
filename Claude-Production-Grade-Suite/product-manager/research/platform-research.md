# Platform API Research — Content Cannon

## Tier 1: Full Write API (Direct HTTP Adapters)

### Reddit
- **Library**: PRAW (Python Reddit API Wrapper)
- **Auth**: OAuth2 — register app at reddit.com/prefs/apps
- **Post**: `subreddit.submit(title, selftext=body)` or `url=link`
- **Rate limit**: 60 requests/minute
- **Content types**: Text post, link post, crosspost
- **Targeting**: Subreddit-specific (e.g., r/programming, r/SideProject, r/ClaudeAI)
- **Culture**: Anti-shill. Must provide genuine value. Self-promotion ratio 10:1. Titles must match subreddit norms.

### Dev.to
- **API**: REST — `POST https://dev.to/api/articles`
- **Auth**: API key (Settings → Extensions → DEV Community API Keys)
- **Post**: JSON body with `title`, `body_markdown`, `tags[]`, `published`, `canonical_url`
- **Rate limit**: Undocumented but moderate; add delays for batch
- **Limits**: Max 4 tags per article
- **Culture**: Developer-friendly, tutorial-focused. Tags like #opensource, #productivity, #ai are high-traffic.

### Twitter/X
- **API**: v2 — `POST /2/tweets`
- **Auth**: OAuth 1.0a (read+write) or OAuth 2.0 PKCE
- **Free tier**: 1,500 tweets/month, no read access
- **Content**: 280 chars (text), thread support via reply chains
- **Culture**: Short, punchy, thread-friendly. Hashtags optional. Links get de-prioritized in algorithm.

### LinkedIn
- **API**: REST — `POST /v2/ugcPosts` or `POST /v2/posts`
- **Auth**: OAuth 2.0 with `w_member_social` scope
- **Access**: Requires app creation + Marketing Developer Platform approval (~2 business days)
- **Content**: Text + optional link/image/video
- **Culture**: Professional tone, storytelling, "I built X and here's what I learned" format.

### Hashnode
- **API**: GraphQL at `https://api.hashnode.com`
- **Auth**: Personal Access Token
- **Post**: `createPublicationStory` mutation with `title`, `contentMarkdown`, `tags`
- **Culture**: Developer blog platform. Technical depth valued. Can cross-post with canonical URL.

### Medium
- **API**: REST — `POST /v1/users/{authorId}/posts`
- **Auth**: Integration token (legacy — no new tokens being issued since 2023)
- **Alternative**: Medium Import feature (import from URL with canonical)
- **Content**: HTML or Markdown body
- **Status**: Effectively deprecated for new integrations. Use import or browser automation.

## Tier 2: Browser Automation Required

### Hacker News
- **Submit URL**: `https://news.ycombinator.com/submit`
- **Auth**: Cookie-based session (username/password login)
- **Post types**: Link submission or text post (Ask HN, Show HN)
- **Culture**: Extremely anti-shill. "Show HN" format for launches. Titles must be factual, no hype. Comments matter more than the post.
- **Automation**: Playwright with session cookies

### Product Hunt
- **API**: GraphQL (read-only for third parties)
- **Submit**: Requires manual launch through producthunt.com/posts/new
- **Culture**: Launch-day focused. Maker comments, first comment matters. Visuals important.
- **Automation**: Playwright with session, or manual with prep content

### Lobsters
- **No API**: Invite-only community
- **Submit URL**: `https://lobste.rs/stories/new`
- **Auth**: Session-based, requires invitation
- **Culture**: Technical, curated. Quality over quantity. Anti-spam culture.
- **Automation**: Playwright if user has account

### IndieHackers
- **No API**: Community-based platform
- **Submit**: Through web interface
- **Culture**: Founder stories, build-in-public, revenue/growth metrics
- **Automation**: Playwright with session cookies
