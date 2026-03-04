"""Base template and documentation for plugin developers.

# How to Create a Content Cannon Plugin

1. Create a new Python package (or a single file).
2. Subclass either `APIAdapter` or `BrowserAdapter` from `content_cannon.adapters.base`.
3. Implement all required abstract methods.
4. Export the class as `Adapter` in your module.
5. Register via entry_points in your pyproject.toml:

```toml
[project.entry-points."content_cannon.adapters"]
my_platform = "my_package.adapter:Adapter"
```

## Example Plugin

```python
from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult

class Adapter(APIAdapter):
    platform_name = "my_platform"
    display_name = "My Platform"

    async def authenticate(self, credentials):
        self._token = credentials["api_key"]

    async def validate_credentials(self):
        return self._token is not None

    async def publish(self, content):
        # Your publishing logic here
        return PublishResult(
            platform_name=self.platform_name,
            success=True,
            post_url="https://myplatform.com/posts/123",
        )

    def preview(self, content):
        return f"Title: {content.title}\\n{content.body[:200]}"
```

## Culture Profile

Create a YAML file at `culture_profiles/my_platform.yaml` with platform-specific
writing guidelines. See existing profiles for the schema.
"""
