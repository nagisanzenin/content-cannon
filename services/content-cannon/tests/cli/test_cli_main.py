"""Unit tests for the main CLI entry point and subcommand registration.

Validates:
- CLI root group exists and accepts global options
- Version option prints version
- All subcommands are registered (fire, preview, auth, campaign, config, platforms)
- Global options (--verbose, --quiet, --no-color) are accepted
"""

from click.testing import CliRunner

from content_cannon.cli.main import cli


class TestCLIRoot:
    """Tests for the CLI root group."""

    def test_cli_help(self):
        """CLI should show help text."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Cross-platform content distribution" in result.output

    def test_cli_version(self):
        """--version should print the version."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "Content Cannon" in result.output

    def test_verbose_flag(self):
        """--verbose flag should be accepted."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--verbose", "--help"])
        assert result.exit_code == 0

    def test_quiet_flag(self):
        """--quiet flag should be accepted."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--quiet", "--help"])
        assert result.exit_code == 0

    def test_no_color_flag(self):
        """--no-color flag should be accepted."""
        runner = CliRunner()
        result = runner.invoke(cli, ["--no-color", "--help"])
        assert result.exit_code == 0


class TestSubcommandRegistration:
    """Tests for subcommand registration."""

    def test_fire_command_registered(self):
        """fire subcommand should be registered."""
        runner = CliRunner()
        result = runner.invoke(cli, ["fire", "--help"])
        assert result.exit_code == 0
        assert "Generate and publish" in result.output

    def test_preview_command_registered(self):
        """preview subcommand should be registered."""
        runner = CliRunner()
        result = runner.invoke(cli, ["preview", "--help"])
        assert result.exit_code == 0
        assert "Generate and preview" in result.output

    def test_auth_command_registered(self):
        """auth subcommand should be registered."""
        runner = CliRunner()
        result = runner.invoke(cli, ["auth", "--help"])
        assert result.exit_code == 0
        assert "Manage platform credentials" in result.output

    def test_campaign_command_registered(self):
        """campaign subcommand should be registered."""
        runner = CliRunner()
        result = runner.invoke(cli, ["campaign", "--help"])
        assert result.exit_code == 0
        assert "campaigns" in result.output.lower()

    def test_config_command_registered(self):
        """config subcommand should be registered."""
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "--help"])
        assert result.exit_code == 0
        assert "configuration" in result.output.lower()

    def test_platforms_command_registered(self):
        """platforms subcommand should be registered."""
        runner = CliRunner()
        result = runner.invoke(cli, ["platforms", "--help"])
        assert result.exit_code == 0
        assert "platform" in result.output.lower()


class TestFireCommandOptions:
    """Tests for fire command options."""

    def test_fire_help(self):
        """fire --help should show all options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["fire", "--help"])
        assert result.exit_code == 0
        assert "--dry-run" in result.output
        assert "--platforms" in result.output
        assert "--canonical-url" in result.output
        assert "--campaign-name" in result.output
        assert "--llm-provider" in result.output
        assert "--temperature" in result.output
        assert "--headed" in result.output

    def test_fire_requires_topic(self):
        """fire without topic should fail."""
        runner = CliRunner()
        result = runner.invoke(cli, ["fire"])
        assert result.exit_code != 0


class TestAuthSubcommands:
    """Tests for auth subcommands."""

    def test_auth_add_help(self):
        """auth add --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["auth", "add", "--help"])
        assert result.exit_code == 0
        assert "--all" in result.output

    def test_auth_verify_help(self):
        """auth verify --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["auth", "verify", "--help"])
        assert result.exit_code == 0

    def test_auth_list_help(self):
        """auth list --help should show help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["auth", "list", "--help"])
        assert result.exit_code == 0


class TestCampaignSubcommands:
    """Tests for campaign subcommands."""

    def test_campaign_list_help(self):
        """campaign list --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["campaign", "list", "--help"])
        assert result.exit_code == 0
        assert "--limit" in result.output
        assert "--status" in result.output

    def test_campaign_retry_help(self):
        """campaign retry --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["campaign", "retry", "--help"])
        assert result.exit_code == 0
        assert "--platform" in result.output
        assert "--regenerate" in result.output


class TestConfigSubcommands:
    """Tests for config subcommands."""

    def test_config_init_help(self):
        """config init --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "init", "--help"])
        assert result.exit_code == 0
        assert "--force" in result.output

    def test_config_show_help(self):
        """config show --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "show", "--help"])
        assert result.exit_code == 0
        assert "--format" in result.output


class TestPlatformsSubcommands:
    """Tests for platforms subcommands."""

    def test_platforms_list_help(self):
        """platforms list --help should show help."""
        runner = CliRunner()
        result = runner.invoke(cli, ["platforms", "list", "--help"])
        assert result.exit_code == 0

    def test_platforms_test_help(self):
        """platforms test --help should show options."""
        runner = CliRunner()
        result = runner.invoke(cli, ["platforms", "test", "--help"])
        assert result.exit_code == 0
        assert "--headed" in result.output
