"""Default configuration generation."""

DEFAULT_CONFIG_YAML = """\
# Content Cannon Configuration
# Location: ~/.content-cannon/config.yaml
# Documentation: content-cannon config show

# LLM Provider
llm:
  provider: claude
  model: claude-sonnet-4-20250514
  temperature: 0.7
  max_tokens: 4096
  ollama_host: http://localhost:11434

# Publishing Behavior
publishing:
  parallel: true
  max_browser_concurrency: 2
  confirm_before_publish: true
  save_campaigns: true
  headed_browser: false

# Data directory
data_dir: ~/.content-cannon

# Platform Configuration
platforms:
  reddit:
    enabled: true
    settings:
      subreddits:
        - programming
        - SideProject
      post_type: text
    delay_seconds: 2.0

  devto:
    enabled: true
    settings:
      tags:
        - opensource
        - productivity
        - python
      published: true
    canonical_url_enabled: true

  twitter:
    enabled: true
    settings:
      thread: true
      include_hashtags: false
      include_link: true

  linkedin:
    enabled: true
    settings:
      visibility: PUBLIC

  hashnode:
    enabled: true
    settings:
      enable_table_of_contents: true
    canonical_url_enabled: true

  medium:
    enabled: false
    settings:
      publish_status: draft
      tags:
        - programming
        - software-development

  hn:
    enabled: true
    settings:
      submission_type: show

  producthunt:
    enabled: false
    settings:
      tagline_max_length: 60

  lobsters:
    enabled: false
    settings:
      tags: []

  indiehackers:
    enabled: false
    settings: {}
"""


def generate_default_config_yaml() -> str:
    """Return the default configuration YAML string."""
    return DEFAULT_CONFIG_YAML
